# Diagnostico: rutea una sola red sobre la placa sin otras pistas y reporta que pads no alcanza.
# Uso (Python de KiCad): python debug_red.py disparo +5V
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from kipcb import Board  # noqa: E402
import build_pcb  # noqa: E402
from router import Router, G  # noqa: E402

prj, net = sys.argv[1], sys.argv[2]
mod = importlib.import_module(prj + '_place')
ROOT = build_pcb.ROOT
b = Board(os.path.join(os.environ.get('TEMP', '.'), '_debug.kicad_pcb'))
b.load(os.path.join(ROOT, prj, prj + '.net'))
b.outline(mod.W, mod.H, r=2.0)
build_pcb.apply_placement(b, mod.PLACE)
r = Router(b, mod.CLASSES, mod.net_class)
mod.setup_router(r)
nid = r.nid[net]
pads = [p for p in r.pads if p[0] == nid]
print('pads de', net, ':', [(p[3], p[4], round(p[1], 2), round(p[2], 2)) for p in pads])
forb, vforb = r._forbidden(nid)
# un pad es alcanzable si alguna celda propia no esta prohibida en alguna capa
import numpy as np
for p in pads:
    _, x, y, ref, num = p
    j, i = int(round(y / G)), int(round(x / G))
    ok = [not forb[L, j, i] for L in (0, 1)]
    print(f'  {ref}.{num} ({x:.2f},{y:.2f}): centro libre F={ok[0]} B={ok[1]}')
print('ruta completa:', r.route_net(net))
