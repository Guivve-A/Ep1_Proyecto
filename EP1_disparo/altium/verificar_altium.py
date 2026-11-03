# Compara el reporte que escribe el generador de Altium (pruebas/reporte_altium.txt) contra la placa
# de KiCad (kicad_export.json): cada pad por designador y numero, con posicion, red, taladro, tamano,
# forma, rotacion y metalizado. Tambien cuenta los poligonos vertidos.
# Uso: python verificar_altium.py [reporte.txt]
import json
import os
import sys

from generar_altium import C, P, mdeg

AQUI = os.path.dirname(os.path.abspath(__file__))
REP = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, 'pruebas', 'reporte_altium.txt')
FORMA = {'circle': 1, 'oval': 1, 'rect': 2, 'roundrect': 9}   # eRounded, eRectangular, eRoundedRectangular
TOL = 10        # TCoord (25 nm): redondeo al pasar a enteros y rotacion en punto flotante


def main():
    d = json.load(open(os.path.join(AQUI, 'kicad_export.json'), encoding='utf-8'))
    esperado = {}
    for f in d['footprints']:
        for p in f['pads']:
            esperado[(f['ref'], p['num'])] = p
    vistos, errores, polis = set(), [], []
    dmax = 0
    for ln in open(REP, encoding='cp1252'):
        c = ln.rstrip('\r\n').split('|')
        if c[0] == 'POLY':
            polis.append(c[1:])
            continue
        if c[0] != 'PAD':
            continue
        ref, num, red = c[1], c[2], c[3]
        x, y, agujero, sx, sy, forma = (int(v) for v in c[4:10])
        rot, plated = float(c[10].replace(',', '.')), c[11]
        k = (ref, num)
        if k in vistos:
            errores.append('pad repetido %s.%s' % k)
        vistos.add(k)
        p = esperado.get(k)
        if p is None:
            errores.append('pad que no existe en KiCad: %s.%s' % k)
            continue
        ex, ey = P(p['abs'])
        dmax = max(dmax, abs(x - ex), abs(y - ey))
        if abs(x - ex) > TOL or abs(y - ey) > TOL:
            errores.append('%s.%s posicion %d,%d esperada %d,%d' % (ref, num, x, y, ex, ey))
        if red != p['net']:
            errores.append('%s.%s red %r esperada %r' % (ref, num, red, p['net']))
        if abs(agujero - C(p['drill'][0])) > 1:
            errores.append('%s.%s agujero %d esperado %d' % (ref, num, agujero, C(p['drill'][0])))
        if abs(sx - C(p['size'][0])) > 1 or abs(sy - C(p['size'][1])) > 1:
            errores.append('%s.%s tamano %dx%d esperado %dx%d' % (ref, num, sx, sy, C(p['size'][0]), C(p['size'][1])))
        if forma != FORMA[p['shape']]:
            errores.append('%s.%s forma %d esperada %d' % (ref, num, forma, FORMA[p['shape']]))
        if abs((rot - p['abs_rot'] + 180) % 360 - 180) > 0.01:
            errores.append('%s.%s rotacion %.3f esperada %.3f' % (ref, num, rot, p['abs_rot']))
        if (plated in ('True', '-1', 'Verdadero')) != (p['attr'] != 'npth'):
            errores.append('%s.%s metalizado %s, KiCad %s' % (ref, num, plated, p['attr']))
    faltan = sorted(set(esperado) - vistos)
    for k in faltan:
        errores.append('falta el pad %s.%s' % k)
    # textos de serigrafia: centro (o borde, si estan alineados a la izquierda o derecha) contra la caja de KiCad
    objetivo = []
    for t in d['texts']:
        if t['visible']:
            objetivo.append(('', t))
    for f in d['footprints']:
        if f['ref_text']['visible']:
            objetivo.append((f['ref'], f['ref_text']))
        for t in f['texts']:
            if t['layer'] in ('F.Silkscreen', 'B.Silkscreen') and t['visible']:
                objetivo.append((f['ref'], t))
    txt_alt = [ln.rstrip('\r\n').split('|') for ln in open(REP, encoding='cp1252') if ln.startswith('TXT|')]
    usados = set()
    dtxt = 0
    for comp, t in objetivo:
        x, y, w, h = t['bbox_abs']
        cx, cy = P((x + w / 2, y + h / 2))
        izq, _ = P((x, y))
        der, _ = P((x + w, y))
        cand = [i for i, a in enumerate(txt_alt) if a[1] == t['text'] and i not in usados and (a[2] == comp or comp == '')]
        if not cand:
            errores.append('falta el texto %r (%s)' % (t['text'], comp or 'placa'))
            continue
        i = min(cand, key=lambda k: abs(int(txt_alt[k][4]) - cx) + abs(int(txt_alt[k][5]) - cy))
        usados.add(i)
        a = txt_alt[i]
        ax, ay, al, ar = int(a[4]), int(a[5]), int(a[6]), int(a[7])
        hj = t['hj'] if abs(t['angle']) < 1e-6 else 'center'
        dx = (al - izq) if hj == 'left' else (ar - der) if hj == 'right' else (ax - cx)
        dv = max(abs(dx), abs(ay - cy))
        dtxt = max(dtxt, dv)
        if dv > 2000:        # 0,05 mm
            errores.append('texto %r (%s) desplazado %.3f mm' % (t['text'], comp or 'placa', dv * 2.54e-6))
    print('textos visibles en KiCad', len(objetivo), '| en Altium', len(txt_alt), '| desviacion maxima',
          round(dtxt * 2.54e-6, 4), 'mm')
    print('pads KiCad', len(esperado), '| pads Altium', len(vistos), '| desviacion maxima de posicion',
          dmax, 'TCoord =', round(dmax * 2.54, 1), 'nm')
    for pz in polis:
        print('poligono', pz)
    print('errores:', len(errores))
    for e in errores[:40]:
        print('  ', e)
    return 1 if errores else 0


if __name__ == '__main__':
    sys.exit(main())
