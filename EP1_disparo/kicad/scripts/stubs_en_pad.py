# Busca tramos de pista redundantes: los dos extremos caen dentro del MISMO pad y los extremos que no son el centro
# del pad no tocan ninguna via ni ninguna pista de esa capa que salga del pad. No llevan corriente (el pad pasante ya
# une las capas) y Altium los marca como antenas (regla Net Antennae). Solo lectura salvo con --quitar.
# Uso: "C:/Program Files/KiCad/10.0/bin/python.exe" stubs_en_pad.py disparo [--quitar]
import json
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT  # noqa: E402

QUITADOS = []  # referencias vivas a lo quitado (SWIG: si el proxy se recolecta, KiCad se cae)


def main(prj, quitar):
    ruta = os.path.join(ROOT, prj, prj + '.kicad_pcb')
    b = pcbnew.LoadBoard(ruta)
    pads = [p for fp in b.GetFootprints() for p in fp.Pads()]
    pistas = [t for t in b.GetTracks() if t.GetClass() == 'PCB_TRACK']
    vias = [t for t in b.GetTracks() if t.GetClass() == 'PCB_VIA']
    mm = lambda v: (round(pcbnew.ToMM(v.x), 3), round(pcbnew.ToMM(v.y), 3))

    def pad_de(p, capa):
        for k, pad in enumerate(pads):
            if pad.IsOnLayer(capa) and pad.HitTest(p, 0):
                return k
        return None

    # candidatos: pistas con los dos extremos dentro del mismo pad
    cand = {}
    for i, t in enumerate(pistas):
        ka, kz = pad_de(t.GetStart(), t.GetLayer()), pad_de(t.GetEnd(), t.GetLayer())
        if ka is not None and ka == kz:
            cand[i] = ka

    def toca(t, p):
        return t.GetStart() == p or t.GetEnd() == p or t.HitTest(p, 0)

    halla = []
    for i, k in cand.items():
        t = pistas[i]
        capa = t.GetLayer()
        centro = pads[k].GetPosition()
        sueltos = [p for p in (t.GetStart(), t.GetEnd()) if p != centro]
        libre = True
        for p in sueltos:
            if any(toca(v, p) for v in vias):
                libre = False
            # otra pista de la capa en ese punto que no sea a su vez un tramo dentro del mismo pad
            if any(j != i and pistas[j].GetLayer() == capa and toca(pistas[j], p) and cand.get(j) != k
                   for j in range(len(pistas))):
                libre = False
        if libre:
            pad = pads[k]
            halla.append({'i': i, 'pad': pad.GetParentFootprint().GetReference() + '.' + pad.GetNumber(),
                          'capa': b.GetLayerName(capa), 'red': t.GetNetname(), 'de': mm(t.GetStart()),
                          'a': mm(t.GetEnd()), 'ancho_mm': round(pcbnew.ToMM(t.GetWidth()), 3),
                          'pad_mm': [round(pcbnew.ToMM(pad.GetSize(capa).x), 3),
                                     round(pcbnew.ToMM(pad.GetSize(capa).y), 3)]})
    print(json.dumps({'pistas': len(pistas), 'dentro_de_un_pad': len(cand), 'tramos_redundantes': len(halla),
                      'detalle': halla}, indent=1))
    if quitar and halla:
        for h in halla:
            t = pistas[h['i']]
            QUITADOS.append(t)
            b.Remove(t)
        b.BuildConnectivity()
        pcbnew.SaveBoard(ruta, b)
        print('quitados', len(halla))


if __name__ == '__main__':
    main(sys.argv[1], '--quitar' in sys.argv)
