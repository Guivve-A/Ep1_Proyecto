# Exporta los esquematicos a PDF con fondo de grilla al estilo Proteus (crema con cuadricula),
# una hoja por placa: preamplificador, banda G, banda M, banda A (y la hoja de fabricacion de banda).
import os
import subprocess
import sys

import fitz

sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, CLI  # noqa: E402

OUT = os.path.join(ROOT, 'salidas', 'esquematicos')
MM = 72 / 25.4
BG = (0.937, 0.929, 0.882)        # crema de la hoja
MINOR = (0.878, 0.870, 0.820)     # cuadricula fina (2,54 mm)
MAJOR = (0.800, 0.792, 0.745)     # cuadricula gruesa (12,7 mm)

SHEETS = [
    ('disparo', os.path.join(ROOT, 'disparo', 'disparo.kicad_sch'), 'Tarjeta de disparo EP1'),
]


def proteus_page(src_pdf, dst_pdf):
    src = fitz.open(src_pdf)
    out = fitz.open()
    for sp in src:
        r = sp.rect
        p = out.new_page(width=r.width, height=r.height)
        p.draw_rect(r, color=None, fill=BG, overlay=False)
        step = 2.54 * MM
        n = 0
        x = 0.0
        while x <= r.width:
            p.draw_line((x, 0), (x, r.height), color=MAJOR if n % 5 == 0 else MINOR, width=0.35 if n % 5 == 0 else 0.2)
            x += step
            n += 1
        n = 0
        y = 0.0
        while y <= r.height:
            p.draw_line((0, y), (r.width, y), color=MAJOR if n % 5 == 0 else MINOR, width=0.35 if n % 5 == 0 else 0.2)
            y += step
            n += 1
        p.show_pdf_page(r, src, sp.number)
    out.save(dst_pdf, garbage=3, deflate=True)


def main():
    os.makedirs(OUT, exist_ok=True)
    merged = fitz.open()
    for name, sch, title in SHEETS:
        raw = os.path.join(OUT, f'_{name}_raw.pdf')
        subprocess.run([CLI, 'sch', 'export', 'pdf', '--no-background-color', '-o', raw, sch], capture_output=True)
        dst = os.path.join(OUT, f'{name}_esquematico.pdf')
        proteus_page(raw, dst)
        os.remove(raw)
        d = fitz.open(dst)
        merged.insert_pdf(d)
        merged.set_toc(merged.get_toc() + [[1, title, merged.page_count]])
        print('hoja:', os.path.relpath(dst, ROOT))
    merged.save(os.path.join(OUT, 'esquematicos_todas_las_placas.pdf'), garbage=3, deflate=True)


if __name__ == '__main__':
    main()
