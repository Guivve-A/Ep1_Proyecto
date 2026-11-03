# Lleva la placa YA ruteada y validada a la Rev 1.1 sin regenerarla (el cobre no cambia):
#  - rotulo de revision, cajetin y leyenda de cableado al Mawdsley's (rotulos_revision);
#  - campo Especificacion de J1, J2 y U1 con la pieza comprada (SPEC de common.py).
# Los taladros se aplican antes con aplicar_taladros.py. Se puede correr mas de una vez.
# Uso (Python de KiCad): python aplicar_rev11.py
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
import kipcb  # noqa: E402
from common import REV, ROOT, SPEC  # noqa: E402
from disparo_place import LEYENDA, rotulos_revision  # noqa: E402


class PlacaRuteada(kipcb.Board):
    """Board de kipcb sobre una placa ya existente (mismo origen que la generacion)."""

    def __init__(self, board, origin=(100.0, 60.0)):
        self.board = board
        self.ox, self.oy = origin
        self.fps = {fp.GetReference(): fp for fp in board.GetFootprints()}


QUITADOS = []    # Remove() le pasa el objeto a Python: guardar la referencia evita que se libere

ruta = os.path.join(ROOT, 'disparo', 'disparo.kicad_pcb')
b = pcbnew.LoadBoard(ruta)
textos = [d for d in b.GetDrawings() if isinstance(d, pcbnew.PCB_TEXT)]
for t in textos:
    if t.GetText().startswith('ESPOL FIEC - Rev '):
        t.SetText(f'ESPOL FIEC - Rev {REV} - 2026')
        print('rotulo:', t.GetText())
for t in textos:
    if t.GetText() in LEYENDA:      # leyenda de una corrida anterior
        b.Remove(t)
        QUITADOS.append(t)
rotulos_revision(PlacaRuteada(b))
print('leyenda:', ' | '.join(LEYENDA))
for ref, k in (('J1', 'SCREW'), ('J2', 'SCREW'), ('U1', 'REG')):
    b.FindFootprintByReference(ref).SetField('Especificacion', SPEC[k])
# valores cambiados por la verificacion de peor caso con las hojas de datos (calculos.py, 2026-10-31):
# R4 fija el umbral del crowbar (5,46 a 5,94 V) y D5 fija el bus en la falla de 220 V (< 35 V del 7805)
for ref, valor in (('R4', '12.7k 1%'), ('D5', '1.5KE30A')):
    fp = b.FindFootprintByReference(ref)
    print('valor %s: %s -> %s' % (ref, fp.GetValue(), valor))
    fp.SetValue(valor)
print('cajetin:', b.GetTitleBlock().GetTitle(), b.GetTitleBlock().GetRevision(), b.GetTitleBlock().GetDate())
b.Save(ruta)
print('guardado', ruta)
