# Lleva al centro del pad cada extremo de pista que solo toca el pad con la punta redondeada.
# La validacion en Altium CAMtastic encontro 92 de esos extremos (el ruteador de grilla termina la pista
# en el nodo vecino al pad): uniones de 34 um de solape y cuellos de 0,19 mm, que los DFM de fabrica
# marcan como antenas. Se agrega un tramo del extremo al centro del pad, con el mismo ancho, capa y red;
# el resto del cobre no cambia. Corre sobre la placa ya ruteada; despues hay que pasar drc.py
# (rellena las zonas y guarda), verificar_aislamiento.py y fabricar.py.
# Uso (Python de KiCad): python centrar_pistas.py
import math
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT  # noqa: E402

ruta = os.path.join(ROOT, 'disparo', 'disparo.kicad_pcb')
b = pcbnew.LoadBoard(ruta)
pads = [p for fp in b.GetFootprints() for p in fp.Pads()]
pistas = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']


def sobre_otra_pista(e, t):
    """El extremo e cae sobre el cuerpo de otra pista de la misma red y capa."""
    for o in pistas:
        if o is t or o.GetLayer() != t.GetLayer() or o.GetNetCode() != t.GetNetCode():
            continue
        if o.HitTest(e, 0):
            return True
    return False


def sobre_via(e, t):
    for v in vias:
        if v.GetNetCode() == t.GetNetCode() and math.hypot(e.x - v.GetPosition().x, e.y - v.GetPosition().y) <= v.GetWidth(pcbnew.F_Cu) / 2:
            return True
    return False


agregadas = []
claves = set()
for t in pistas:
    for e in (t.GetStart(), t.GetEnd()):
        capa = t.GetLayer()
        dentro = [p for p in pads if p.IsOnLayer(capa) and p.HitTest(e, 0)]
        if dentro:
            continue                       # el eje del extremo ya esta dentro de un pad
        if sobre_via(e, t) or sobre_otra_pista(e, t):
            continue
        toca = [p for p in pads if p.IsOnLayer(capa) and p.GetNetCode() == t.GetNetCode()
                and p.HitTest(e, int(t.GetWidth() / 2))]
        if not toca:
            continue                       # termina en un relleno: no es una union a pad
        p = min(toca, key=lambda q: math.hypot(e.x - q.GetPosition().x, e.y - q.GetPosition().y))
        c = p.GetPosition()
        k = (capa, e.x, e.y, c.x, c.y)
        if k in claves:
            continue
        claves.add(k)
        n = pcbnew.PCB_TRACK(b)
        n.SetStart(pcbnew.VECTOR2I(e.x, e.y))
        n.SetEnd(pcbnew.VECTOR2I(c.x, c.y))
        n.SetWidth(t.GetWidth())
        n.SetLayer(capa)
        n.SetNet(t.GetNet())
        b.Add(n)
        agregadas.append((p.GetParentFootprint().GetReference() + '.' + p.GetNumber(), pcbnew.LayerName(capa),
                          round(t.GetWidth() / 1e6, 2), round(math.hypot(e.x - c.x, e.y - c.y) / 1e6, 3)))
b.Save(ruta)
print('tramos agregados:', len(agregadas))
for a in agregadas:
    print('  ', a)
