# Renderiza dos Gerber con pygerber (0,05 mm/px) y compara pixel a pixel, alineando por el
# origen (x min, y max). Separa las diferencias de borde (a <= TOL px de un contorno del
# original: rasterizado de arcos) de las diferencias de fondo, que serian geometria distinta.
# Uso: python comparar_render.py <original.gbr> <copia.gbr>
import os
import shutil
import sys
import tempfile

import numpy as np
from PIL import Image
from pygerber.gerberx3.api.v2 import GerberFile

DPMM = 20
TOL = int(sys.argv[3]) if len(sys.argv) > 3 else 2  # px (0,05 mm c/u)


def render(path, tmp):
    p = os.path.join(tmp, os.path.basename(path) + str(abs(hash(path))))
    shutil.copy(path, p)
    pf = GerberFile.from_file(p).parse()
    info = pf.get_info()
    png = p + ".png"
    pf.render_raster(png, dpmm=DPMM)
    a = np.asarray(Image.open(png).convert("L")) > 10
    return a, (float(info.min_x_mm), float(info.max_y_mm))


def desplazar(m, dy, dx):
    r = np.zeros_like(m)
    H, W = m.shape
    r[max(dy, 0):H + min(dy, 0), max(dx, 0):W + min(dx, 0)] = \
        m[max(-dy, 0):H + min(-dy, 0), max(-dx, 0):W + min(-dx, 0)]
    return r


tmp = tempfile.mkdtemp()
a, oa = render(sys.argv[1], tmp)
b, ob = render(sys.argv[2], tmp)
print("tamano", a.shape, b.shape, "origen", oa, ob)
if oa != ob:
    print("DIFERENTES (origen)")
    sys.exit(1)
H, W = max(a.shape[0], b.shape[0]), max(a.shape[1], b.shape[1])
A = np.zeros((H, W), bool)
B = np.zeros((H, W), bool)
A[:a.shape[0], :a.shape[1]] = a
B[:b.shape[0], :b.shape[1]] = b
dif = A != B
borde = np.zeros_like(A)
for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
    borde |= A != desplazar(A, dy, dx)
cerca = borde.copy()
for _ in range(TOL):
    c = cerca.copy()
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        c |= desplazar(cerca, dy, dx)
    cerca = c
fondo = dif & ~cerca
print("pixeles de cobre:", int(A.sum()), "| distintos:", int(dif.sum()),
      "(agregados", int((B & ~A).sum()), ", quitados", int((A & ~B).sum()), ")")
print("distintos lejos de un borde (> %d px = %.2f mm):" % (TOL, TOL / DPMM), int(fondo.sum()))
if dif.sum() == 0:
    print("IGUALES")
elif fondo.sum() == 0:
    print("IGUALES salvo rasterizado de borde (<= %.2f mm)" % (TOL / DPMM))
else:
    ys, xs = np.nonzero(fondo)
    print("DIFERENTES; primer pixel de fondo en mm:", oa[0] + xs[0] / DPMM, oa[1] - ys[0] / DPMM)
    sys.exit(1)
