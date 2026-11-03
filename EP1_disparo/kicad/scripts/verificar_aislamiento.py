# Verifica la barrera de aislamiento en el PCB terminado: distancia minima (en el plano) entre el cobre
# del lado NO aislado y el del lado AISLADO. Considera pistas, vias, pads y rellenos en ambas capas.
# Los unicos elementos que cruzan son los PC817 (U5-U8): su separacion interna se reporta aparte.
# Uso (Python de KiCad): python verificar_aislamiento.py disparo
import json
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT  # noqa: E402

prj = sys.argv[1] if len(sys.argv) > 1 else 'disparo'
b = pcbnew.LoadBoard(os.path.join(ROOT, prj, prj + '.kicad_pcb'))
XO = 95.0
ox, oy = 100.0, 60.0
OPTOS = {'U5', 'U6', 'U7', 'U8'}

# redes aisladas: todas sus pads a la derecha de la barrera
pads_by_net = {}
for fp in b.GetFootprints():
    for p in fp.Pads():
        pads_by_net.setdefault(p.GetNetname(), []).append(pcbnew.ToMM(p.GetPosition().x) - ox)
iso = {n for n, xs in pads_by_net.items() if n and min(xs) > XO}


def polys(item_filter):
    """Poligonos de cobre (SHAPE_POLY_SET) por grupo y capa."""
    out = {True: {pcbnew.F_Cu: pcbnew.SHAPE_POLY_SET(), pcbnew.B_Cu: pcbnew.SHAPE_POLY_SET()},
           False: {pcbnew.F_Cu: pcbnew.SHAPE_POLY_SET(), pcbnew.B_Cu: pcbnew.SHAPE_POLY_SET()}}
    for t in b.GetTracks():
        g = t.GetNetname() in iso
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if t.IsOnLayer(L):
                t.TransformShapeToPolygon(out[g][L], L, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
    tapa = pcbnew.SHAPE_POLY_SET()   # cobre de los pads de los PC817: la pista que llega a un pad queda
    for fp in b.GetFootprints():       # debajo de el y no es un camino aparte a traves de la barrera
        if fp.GetReference() in OPTOS and not item_filter:
            for p in fp.Pads():
                p.TransformShapeToPolygon(tapa, pcbnew.F_Cu, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_OUTSIDE)
            continue
        for p in fp.Pads():
            if not p.GetNetname():
                continue
            g = p.GetNetname() in iso
            for L in (pcbnew.F_Cu, pcbnew.B_Cu):
                if p.IsOnLayer(L):
                    p.TransformShapeToPolygon(out[g][L], L, 0, pcbnew.FromMM(0.005), pcbnew.ERROR_INSIDE)
    for z in b.Zones():
        if z.GetIsRuleArea():
            continue
        g = z.GetNetname() in iso
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if z.IsOnLayer(L) and z.HasFilledPolysForLayer(L):
                out[g][L].BooleanAdd(z.GetFilledPolysList(L))
    if tapa.OutlineCount():
        for g in (True, False):
            for L in (pcbnew.F_Cu, pcbnew.B_Cu):
                out[g][L].BooleanSubtract(tapa)
    return out


def min_dist(a, c):
    """Distancia minima entre dos SHAPE_POLY_SET (muestreo de vertices + aristas)."""
    best = float('inf')          # distancias al cuadrado en nm^2: 1e9 seria solo 0,03 mm
    if a.OutlineCount() == 0 or c.OutlineCount() == 0:
        return best
    a.Simplify(); c.Simplify()
    # distancia de cada vertice de a al contorno de c y viceversa
    for s, t in ((a, c), (c, a)):
        for i in range(s.OutlineCount()):
            ol = s.Outline(i)
            for k in range(ol.PointCount()):
                p = ol.CPoint(k)
                d = t.SquaredDistance(p)
                best = min(best, d)
    return pcbnew.ToMM(int(best ** 0.5)) if best < float('inf') else float('inf')


P = polys(item_filter=False)
res = {}
for L, name in ((pcbnew.F_Cu, 'F.Cu'), (pcbnew.B_Cu, 'B.Cu')):
    res[name] = round(min_dist(P[False][L], P[True][L]), 3)
# separacion interna de cada optoacoplador (pads de entrada vs salida)
opto = {}
for fp in b.GetFootprints():
    if fp.GetReference() in OPTOS:
        ins = [p for p in fp.Pads() if p.GetNumber() in ('1', '2')]
        outs = [p for p in fp.Pads() if p.GetNumber() in ('3', '4')]
        d = min(pcbnew.ToMM((a.GetPosition() - c.GetPosition()).EuclideanNorm()) - pcbnew.ToMM(a.GetSize().x) / 2
                - pcbnew.ToMM(c.GetSize().x) / 2 for a in ins for c in outs)
        opto[fp.GetReference()] = round(d, 2)
# ranuras en Edge.Cuts dentro de la placa (cada ranura = 2 arcos; las 4 esquinas redondeadas son arcos)
arcs = sum(1 for d in b.GetDrawings() if d.GetLayer() == pcbnew.Edge_Cuts and d.GetShape() == pcbnew.SHAPE_T_ARC)
ranuras = (arcs - 4) // 2
# anillo sin cobre alrededor de los agujeros de montaje (la cabeza del tornillo M3 mide 5,5 mm)
todo = pcbnew.SHAPE_POLY_SET()
for g in (True, False):
    for L in (pcbnew.F_Cu, pcbnew.B_Cu):
        todo.BooleanAdd(P[g][L])
P2 = polys(item_filter=True)   # incluye los pads de los PC817
for L in (pcbnew.F_Cu, pcbnew.B_Cu):
    for g in (True, False):
        todo.BooleanAdd(P2[g][L])
todo.Simplify()
agujeros = {}
for fp in b.GetFootprints():
    if fp.GetReference().startswith('H'):
        agujeros[fp.GetReference()] = round(pcbnew.ToMM(int(todo.SquaredDistance(fp.GetPosition()) ** 0.5)), 2)
# Criterio: las zonas van de x < 91 a x > 99 (8 mm); descontando el semiancho de las pistas que salen de los
# pads del PC817 quedan >= 7,6 mm por construccion. Se exige 7,5 mm: mas que los 6,02 mm entre pads del
# propio PC817, que sigue siendo el eslabon mas debil (con ranura).
CRITERIO = 7.5
cumple_barrera = min(res.values()) >= CRITERIO
R_CABEZA_M3 = 2.75            # cabeza de un tornillo M3 (5,5 mm): con 0,5 mm de margen no toca cobre
cumple_agujeros = min(agujeros.values()) >= R_CABEZA_M3 + 0.5
r = dict(redes_aisladas=sorted(iso), distancia_minima_mm=res, separacion_pads_opto_mm=opto, ranuras=ranuras,
         criterio_mm=CRITERIO, cobre_mas_cercano_a_agujero_mm=agujeros, criterio_agujero_mm=R_CABEZA_M3 + 0.5,
         cumple=cumple_barrera and cumple_agujeros and ranuras == 4)
print(json.dumps(r, indent=1, ensure_ascii=False))
json.dump(r, open(os.path.join(ROOT, prj, prj + '_aislamiento.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
