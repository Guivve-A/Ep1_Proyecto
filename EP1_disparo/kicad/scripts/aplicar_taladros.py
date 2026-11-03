# Aplica TALADROS (disparo_place.py) a la placa YA ruteada y validada, sin regenerarla:
# solo cambia el diametro de taladro de esos pads; el cobre queda identico.
# Uso (Python de KiCad): python aplicar_taladros.py
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT  # noqa: E402
from disparo_place import TALADROS  # noqa: E402

ruta = os.path.join(ROOT, 'disparo', 'disparo.kicad_pcb')
b = pcbnew.LoadBoard(ruta)
for ref, d in TALADROS.items():
    fp = b.FindFootprintByReference(ref)
    for p in fp.Pads():
        antes = pcbnew.ToMM(p.GetDrillSize().x)
        p.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(d), pcbnew.FromMM(d)))
        print(f'{ref}.{p.GetNumber()}: taladro {antes:.2f} -> {d:.2f} mm (pad {pcbnew.ToMM(p.GetSize(pcbnew.F_Cu).x):.2f} mm)')
b.Save(ruta)
print('guardado', ruta)
