# Verifica un esquematico: exporta el netlist con kicad-cli, lo compara con el netlist esperado
# y corre el ERC. Uso: python check.py banda
import importlib
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
from sexpr import parse, find, findall  # noqa: E402
from common import ROOT, CLI  # noqa: E402

prj = sys.argv[1]
variant = sys.argv[2] if len(sys.argv) > 2 else None
mod = importlib.import_module(prj + '_sch')
sch = mod.build(variant) if variant else mod.build()
d = os.path.dirname(sch)
name = os.path.splitext(os.path.basename(sch))[0]
net = os.path.join(d, name + '.net')
subprocess.run([CLI, 'sch', 'export', 'netlist', '--format', 'kicadsexpr', '-o', net, sch], check=True,
               capture_output=True)
tree = parse(open(net, encoding='utf-8').read())
got = {}
for n in findall(find(tree, 'nets'), 'net'):
    netname = str(find(n, 'name')[1])      # no reutilizar 'name': es el nombre del proyecto para el reporte ERC
    nodes = frozenset(f"{find(x, 'ref')[1]}.{find(x, 'pin')[1]}" for x in findall(n, 'node'))
    got[nodes] = netname
exp = set()
src = [set(v) for v in mod.EXP.values()] if getattr(mod, 'EXP', None) else mod.EXPECTED
for e in src:
    exp.add(frozenset(x for x in e if '.' in x))
allpins = set().union(*got.keys())
exp_pins = set().union(*exp)
bad = False
for g, gname in got.items():
    if len(g) > 1 and g not in exp:
        print('NET SOBRANTE/DISTINTA:', gname, sorted(g)); bad = True
for e in exp:
    if e not in got:
        print('NET ESPERADA NO ENCONTRADA:', sorted(e)); bad = True
single = sorted(p for g in got if len(g) == 1 for p in g if p not in exp_pins)
print('pines sin conexion (una sola terminal):', single)
print('NETLIST OK' if not bad else 'NETLIST CON DIFERENCIAS')
rpt = os.path.join(d, name + '_erc.json')
subprocess.run([CLI, 'sch', 'erc', '--format', 'json', '--severity-all', '-o', rpt, sch], capture_output=True)
r = json.load(open(rpt, encoding='utf-8'))
viol = [v for sh in r.get('sheets', []) for v in sh.get('violations', [])]
from collections import Counter
print('ERC:', len(viol), 'violaciones', Counter((v['severity'], v['type']) for v in viol))
for v in viol[:40]:
    print('  ', v['severity'], v['type'], '|', v['description'], '|',
          '; '.join(i.get('description', '') for i in v.get('items', [])))
