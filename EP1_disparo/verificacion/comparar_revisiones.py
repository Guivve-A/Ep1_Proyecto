# Compara dos paquetes de fabricacion (ZIP de Gerber + Excellon) de revisiones distintas:
#  - Gerber: igualdad del contenido sin las lineas de fecha y de version del programa y, si el texto
#    difiere, render de las dos versiones con pygerber (0,05 mm/px) y conteo de pixeles distintos;
#  - Excellon: agujero por agujero (posicion y diametro), para listar exactamente que cambio.
# Uso: python comparar_revisiones.py <zip_viejo> <zip_nuevo> [salida.json]
import json
import os
import re
import shutil
import sys
import tempfile
import zipfile

import numpy as np
from PIL import Image
from pygerber.gerberx3.api.v2 import GerberFile

DPMM = 20

# fecha, programa y ProjectId (este ultimo lleva la revision del cajetin)
CABECERA = re.compile(r'^(%TF\.CreationDate|%TF\.ProjectId|G04 Created by|%TF\.GenerationSoftware|G04 #@! TF\.CreationDate'
                      r'|G04 #@! TF\.GenerationSoftware|; DRILL file|; FORMAT|; #@! TF\.CreationDate'
                      r'|; #@! TF\.GenerationSoftware)')


def gerber_sin_cabecera(txt):
    return [ln for ln in txt.splitlines() if not CABECERA.match(ln)]


def agujeros(txt):
    """Excellon de KiCad (metrico decimal): devuelve {(x, y): diametro} y los ruteos (ranuras)."""
    herr, actual, holes, rutas = {}, None, {}, []
    for ln in txt.splitlines():
        m = re.match(r'^T(\d+)C([\d.]+)', ln)
        if m:
            herr[m.group(1)] = float(m.group(2))
            continue
        m = re.match(r'^T(\d+)$', ln)
        if m:
            actual = herr.get(m.group(1))
            continue
        m = re.match(r'^X(-?[\d.]+)Y(-?[\d.]+)$', ln)
        if m and actual is not None:
            holes[(round(float(m.group(1)), 3), round(float(m.group(2)), 3))] = actual
        elif ln.startswith(('G00', 'G01', 'M15', 'M16')):
            rutas.append((actual, ln))
    return holes, rutas


def render(datos, tmp, nombre):
    p = os.path.join(tmp, nombre)
    with open(p, 'wb') as f:
        f.write(datos)
    pf = GerberFile.from_file(p).parse()
    info = pf.get_info()
    pf.render_raster(p + '.png', dpmm=DPMM)
    return np.asarray(Image.open(p + '.png').convert('L')) > 10, (float(info.min_x_mm), float(info.max_y_mm))


def pixeles(da, db):
    """Pixeles distintos entre los renders de dos Gerber (mismo origen)."""
    tmp = tempfile.mkdtemp()
    try:
        a, oa = render(da, tmp, 'a.gbr')
        b, ob = render(db, tmp, 'b.gbr')
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if oa != ob:
        return {'mismo_origen': False}
    H, W = max(a.shape[0], b.shape[0]), max(a.shape[1], b.shape[1])
    A, B = np.zeros((H, W), bool), np.zeros((H, W), bool)
    A[:a.shape[0], :a.shape[1]] = a
    B[:b.shape[0], :b.shape[1]] = b
    return {'mismo_origen': True, 'pixeles_viejo': int(A.sum()), 'agregados': int((B & ~A).sum()),
            'quitados': int((A & ~B).sum())}


def comparar(z1, z2):
    a, b = zipfile.ZipFile(z1), zipfile.ZipFile(z2)
    na, nb = set(a.namelist()), set(b.namelist())
    res = {'solo_en_viejo': sorted(na - nb), 'solo_en_nuevo': sorted(nb - na), 'resolucion_mm': 1 / DPMM,
           'archivos': {}}
    for n in sorted(na & nb):
        ta, tb = a.read(n).decode('utf-8', 'replace'), b.read(n).decode('utf-8', 'replace')
        if n.lower().endswith('.drl'):
            ha, ra = agujeros(ta)
            hb, rb = agujeros(tb)
            cambios = sorted((k, ha.get(k), hb.get(k)) for k in set(ha) | set(hb) if ha.get(k) != hb.get(k))
            res['archivos'][n] = {
                'agujeros_viejo': len(ha), 'agujeros_nuevo': len(hb), 'ruteos_iguales': ra == rb,
                'cambios': [{'x': k[0], 'y': k[1], 'viejo_mm': d0, 'nuevo_mm': d1} for k, d0, d1 in cambios]}
        elif n.lower().endswith('.gbrjob'):
            res['archivos'][n] = {'igual_sin_cabecera': gerber_sin_cabecera(ta) == gerber_sin_cabecera(tb)}
        else:
            igual = gerber_sin_cabecera(ta) == gerber_sin_cabecera(tb)
            res['archivos'][n] = {'igual_sin_cabecera': igual}
            if not igual:
                res['archivos'][n]['render'] = pixeles(a.read(n), b.read(n))
    return res


if __name__ == '__main__':
    r = comparar(sys.argv[1], sys.argv[2])
    txt = json.dumps(r, indent=1, ensure_ascii=False)
    if len(sys.argv) > 3:
        with open(sys.argv[3], 'w', encoding='utf-8') as f:
            f.write(txt)
    print(txt)
