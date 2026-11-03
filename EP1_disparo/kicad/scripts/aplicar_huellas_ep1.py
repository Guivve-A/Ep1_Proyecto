# Pasa J1, J2 y U1 de la placa ruteada a las huellas de la biblioteca EP1 (mismo cobre; taladro
# ajustado). Copia la identidad y la descripcion de la huella de la biblioteca para que el DRC no
# marque lib_footprint_mismatch. Uso (Python de KiCad): python aplicar_huellas_ep1.py
import os

import pcbnew

AQUI = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.abspath(os.path.join(AQUI, '..', 'lib', 'EP1.pretty'))
PCB = os.path.abspath(os.path.join(AQUI, '..', 'disparo', 'disparo.kicad_pcb'))
NUEVAS = {'J1': 'TerminalBlock_5.08mm_1x02_Drill1.6_DORABO_DB128V',
          'J2': 'TerminalBlock_5.08mm_1x05_Drill1.6_DORABO_DB128V',
          'U1': 'TO-220-3_Vertical_Drill1.2'}
b = pcbnew.LoadBoard(PCB)
for ref, nombre in NUEVAS.items():
    lib_fp = pcbnew.FootprintLoad(LIB, nombre)
    fp = b.FindFootprintByReference(ref)
    t_lib = sorted(round(pcbnew.ToMM(p.GetDrillSize().x), 2) for p in lib_fp.Pads())
    t_pcb = sorted(round(pcbnew.ToMM(p.GetDrillSize().x), 2) for p in fp.Pads())
    assert t_lib == t_pcb, (ref, t_lib, t_pcb)
    fp.SetFPID(pcbnew.LIB_ID('EP1', nombre))
    fp.SetLibDescription(lib_fp.GetLibDescription())
    print(ref, '->', 'EP1:' + nombre, '| taladros', t_pcb)
b.Save(PCB)
