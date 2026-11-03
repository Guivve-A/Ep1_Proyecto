# Imprime pads (relativos al pad 1) y courtyard de las huellas usadas, para planear la colocacion.
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from common import FP  # noqa: E402

FPDIR = r"C:/Program Files/KiCad/10.0/share/kicad/footprints"
for key in ('NANO', 'SCREW2', 'SCREW5', 'TO220', 'DIP4', 'DIP8', 'DIP16', 'KK2', 'KK4', 'TRIM', 'CP13', 'CP5', 'PTC',
            'DO201', 'DO15', 'D41', 'D35', 'R', 'R05', 'CC', 'LED3', 'TO92', 'JMP', 'TP', 'HOLE'):
    lib, name = FP[key].split(':')
    fp = pcbnew.FootprintLoad(os.path.join(FPDIR, lib + '.pretty'), name)
    pads = sorted(fp.Pads(), key=lambda p: (len(p.GetNumber()), p.GetNumber()))
    p1 = pads[0].GetPosition()
    rel = [(p.GetNumber(), round(pcbnew.ToMM(p.GetPosition().x - p1.x), 2), round(pcbnew.ToMM(p.GetPosition().y - p1.y), 2),
            round(pcbnew.ToMM(p.GetSize().x), 2), round(pcbnew.ToMM(p.GetDrillSize().x), 2)) for p in pads]
    cy = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    bb = [round(pcbnew.ToMM(v), 2) for v in (cy.GetLeft() - p1.x, cy.GetTop() - p1.y, cy.GetRight() - p1.x, cy.GetBottom() - p1.y)]
    extra = ''
    if key == 'NANO':
        for it in fp.GraphicalItems():
            if it.GetLayer() in (pcbnew.F_SilkS, pcbnew.F_Fab) and hasattr(it, 'GetText'):
                extra += ' texto:' + it.GetText()
        extra += ' pads: ' + str([(r[0], r[1], r[2]) for r in rel if r[0] in ('1', '15', '16', '30')])
        rel = rel[:2]
    print(key, name, '| courtyard rel pad1', bb, '| pads', rel[:6], extra)
