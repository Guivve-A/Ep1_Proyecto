# Crea la biblioteca de huellas propia del proyecto (kicad/lib/EP1.pretty) con las huellas de KiCad
# a las que solo se les cambia el taladro para que entren las piezas compradas (ver TALADROS en
# disparo_place.py y los motivos alli). Tambien escribe el fp-lib-table del proyecto.
# Uso (Python de KiCad): python crear_lib_ep1.py
import os

import pcbnew

KI = r'C:\Program Files\KiCad\10.0\share\kicad\footprints'
AQUI = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.abspath(os.path.join(AQUI, '..', 'lib', 'EP1.pretty'))

# (biblioteca original, huella original, nombre nuevo, taladro mm)
HUELLAS = [
    ('TerminalBlock_Phoenix', 'TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal',
     'TerminalBlock_5.08mm_1x02_Drill1.6_DORABO_DB128V', 1.6),
    ('TerminalBlock_Phoenix', 'TerminalBlock_Phoenix_MKDS-1,5-5-5.08_1x05_P5.08mm_Horizontal',
     'TerminalBlock_5.08mm_1x05_Drill1.6_DORABO_DB128V', 1.6),
    ('Package_TO_SOT_THT', 'TO-220-3_Vertical', 'TO-220-3_Vertical_Drill1.2', 1.2),
]


def main():
    os.makedirs(LIB, exist_ok=True)
    for lib, nombre, nuevo, d in HUELLAS:
        fp = pcbnew.FootprintLoad(os.path.join(KI, lib + '.pretty'), nombre)
        for p in fp.Pads():
            if p.GetDrillSize().x > 0:
                p.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(d), pcbnew.FromMM(d)))
        fp.SetFPID(pcbnew.LIB_ID('EP1', nuevo))
        fp.SetLibDescription(fp.GetLibDescription() + f' | EP1: taladro {d} mm para la pieza comprada')
        pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP).FootprintSave(LIB, fp)
        print('guardada', nuevo)
    tabla = os.path.join(AQUI, '..', 'disparo', 'fp-lib-table')
    with open(tabla, 'w', encoding='utf-8') as f:
        f.write('(fp_lib_table\n  (version 7)\n'
                '  (lib (name "EP1")(type "KiCad")(uri "${KIPRJMOD}/../lib/EP1.pretty")(options "")'
                '(descr "Huellas propias de EP1 (taladros ajustados a las piezas compradas)"))\n)\n')
    print('fp-lib-table escrito')


if __name__ == '__main__':
    main()
