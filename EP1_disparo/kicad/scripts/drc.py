# Corre el DRC de KiCad (con relleno de zonas y paridad con el esquematico) y resume el resultado.
import json
import os
import subprocess
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, CLI  # noqa: E402

prj = sys.argv[1]
d = os.path.join(ROOT, prj)
rpt = os.path.join(d, prj + '_drc.json')
subprocess.run([CLI, 'pcb', 'drc', '--format', 'json', '--severity-all', '--schematic-parity', '--refill-zones',
                '--save-board', '-o', rpt, os.path.join(d, prj + '.kicad_pcb')], capture_output=True)
r = json.load(open(rpt, encoding='utf-8'))
n = int(sys.argv[2]) if len(sys.argv) > 2 else 15
for key in ('violations', 'unconnected_items', 'schematic_parity'):
    v = r.get(key, [])
    print(f'{key}: {len(v)}', dict(Counter((x["severity"], x["type"]) for x in v)))
    for x in v[:n]:
        print('   ', x['type'], '|', x['description'][:90], '|', ' ; '.join(i['description'][:60] for i in x['items']))
