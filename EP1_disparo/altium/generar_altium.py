# Convierte kicad_export.json (placa de KiCad) en archivos de ordenes para los scripts de Altium:
#   placa_ep1.txt  -> generar_ep1.pas (PcbDoc)
#   huellas_ep1.txt -> biblioteca_ep1.pas (PcbLib, una huella por patron)
# Unidades de Altium: TCoord entero, 1 mil = 10000 -> 1 nm = 1/2,54 TCoord. Eje Y hacia arriba.
# La esquina inferior izquierda de la placa (KiCad x=100 mm, y=160 mm) va a (1000 mil, 1000 mil) de Altium.
# Angulos en milesimas de grado. Campos separados por '|'.
# Uso: python generar_altium.py
import json
import math
import os

AQUI = os.path.dirname(os.path.abspath(__file__))
X0_KI, Y0_KI = 100_000_000, 160_000_000      # esquina inferior izquierda de la placa en KiCad (nm)
OFF = 25_400_000                             # 1000 mil en nm
CAPA = {'F.Cu': 'T', 'B.Cu': 'B', 'F.Silkscreen': 'TO', 'B.Silkscreen': 'BO', 'F.Fab': 'M13',
        'F.Courtyard': 'M15'}


def C(nm):
    return int(round(nm / 2.54))


def P(v):
    """Punto absoluto de KiCad (nm, y abajo) -> TCoord de Altium (y arriba)."""
    return C(v[0] - X0_KI + OFF), C(Y0_KI - v[1] + OFF)


def L(v):
    """Vector local de KiCad (y abajo) -> vector local de Altium (y arriba)."""
    return C(v[0]), -C(v[1])


def mdeg(a):
    return int(round((a % 360.0) * 1000)) % 360000


def ang(cx, cy, x, y):
    return math.degrees(math.atan2(y - cy, x - cx)) % 360.0


def arco(c, a, m, b):
    """Arco por inicio a, medio m y fin b (ya en ejes de Altium) -> (a1, a2) antihorario en milesimas."""
    aa, am, ab = ang(*c, *a), ang(*c, *m), ang(*c, *b)
    ccw = (am - aa) % 360.0 < (ab - aa) % 360.0      # del inicio al fin pasando por el medio en sentido antihorario
    return (mdeg(aa), mdeg(ab)) if ccw else (mdeg(ab), mdeg(aa))


def forma_pad(p):
    s = p['shape']
    if s in ('circle', 'oval'):
        return 'R', 0
    if s == 'rect':
        return 'S', 0
    if s == 'roundrect':
        return 'RR', int(round(p['rr_ratio'] * 200))     # % del semilado menor
    raise SystemExit('forma de pad no soportada: ' + s)


def primitivas(f, base):
    """Pads y graficos de una huella en coordenadas canonicas sumadas a 'base' (origen del componente)."""
    bx, by = base
    out = []
    for p in f['pads']:
        sh, cr = forma_pad(p)
        if p['drill_shape'] != 'circle':
            raise SystemExit('taladro no circular: %s.%s' % (f['ref'], p['num']))
        lx, ly = L(p['local'])
        out.append('PAD|%s|%d|%d|%s|%d|%d|%d|%d|%d|%d|%s' % (
            p['num'], bx + lx, by + ly, sh, C(p['size'][0]), C(p['size'][1]), cr, C(p['drill'][0]),
            0 if p['attr'] == 'npth' else 1, mdeg(p['local_rot']), p['net']))
    for g in f['graphics']:
        capa = CAPA.get(g['layer'])
        if capa is None:
            continue
        w = C(g['width'])
        q = lambda v: (bx + L(v)[0], by + L(v)[1])  # noqa: E731
        if g['type'] == 'line':
            out.append('CTRK|%s|%d|%d|%d|%d|%d' % (capa, *q(g['a']), *q(g['b']), w))
        elif g['type'] == 'arc':
            c, a, m, b = q(g['c']), q(g['a']), q(g['m']), q(g['b'])
            a1, a2 = arco(c, a, m, b)
            out.append('CARC|%s|%d|%d|%d|%d|%d|%d' % (capa, *c, C(g['r']), a1, a2, w))
        elif g['type'] == 'circle':
            out.append('CARC|%s|%d|%d|%d|0|360000|%d' % (capa, *q(g['c']), C(g['r']), w))
        elif g['type'] == 'poly':
            pts = [q(v) for v in g['pts']]
            if g['filled']:
                out.append('CREG|%s|%d|%s' % (capa, len(pts), '|'.join('%d|%d' % xy for xy in pts)))
                if w > 0:
                    for i in range(len(pts)):
                        out.append('CTRK|%s|%d|%d|%d|%d|%d' % (capa, *pts[i], *pts[(i + 1) % len(pts)], w))
            else:
                for i in range(len(pts)):
                    out.append('CTRK|%s|%d|%d|%d|%d|%d' % (capa, *pts[i], *pts[(i + 1) % len(pts)], w))
        else:
            raise SystemExit('grafico no soportado: %s' % g['type'])
    return out


def texto(t, orden):
    """Texto con su caja de KiCad: el script de Altium lo alinea por el centro o por el borde segun hj."""
    x, y, w, h = t['bbox_abs']
    cx, cy = P((x + w / 2, y + h / 2))
    izq, _ = P((x, y))
    der, _ = P((x + w, y))
    return '%s|%s|%s|%d|%d|%d|%d|%d|%d|%d|%s|%d|%d' % (
        orden, CAPA[t['layer']], t['text'], cx, cy, C(t['h']), C(t['thick']), mdeg(t['angle']),
        1 if t['mirror'] else 0, 1 if t['visible'] else 0, t['hj'] if abs(t['angle']) < 1e-6 else 'center', izq, der)


def lazos(items):
    """Une segmentos y arcos de Edge.Cuts en lazos cerrados (por extremos exactos en nm)."""
    pend = list(items)
    res = []
    while pend:
        lazo = [pend.pop(0)]
        ini, fin = tuple(lazo[0]['a']), tuple(lazo[0]['b'])
        while fin != ini:
            for i, it in enumerate(pend):
                if tuple(it['a']) == fin:
                    lazo.append(pend.pop(i))
                    fin = tuple(it['b'])
                    break
                if tuple(it['b']) == fin:
                    it = dict(it, a=it['b'], b=it['a'])
                    pend.pop(i)
                    lazo.append(it)
                    fin = tuple(it['b'])
                    break
            else:
                raise SystemExit('Edge.Cuts no cierra')
        res.append(lazo)
    return res


def muestrear(lazo, paso_deg=5.0):
    """Lazo -> lista de puntos de Altium (arcos muestreados cada <= paso_deg; error de cuerda < 1 um en r=0,75)."""
    pts = []
    for it in lazo:
        a = P(it['a'])
        pts.append(a)
        if it['type'] == 'arc':
            c, b, m = P(it['c']), P(it['b']), P(it['m'])
            r = math.hypot(a[0] - c[0], a[1] - c[1])
            aa, am, ab = ang(*c, *a), ang(*c, *m), ang(*c, *b)
            ccw = (am - aa) % 360.0 < (ab - aa) % 360.0
            barrido = (ab - aa) % 360.0 if ccw else -((aa - ab) % 360.0)
            n = max(2, int(math.ceil(abs(barrido) / paso_deg)))
            for k in range(1, n):
                t = math.radians(aa + barrido * k / n)
                pts.append((int(round(c[0] + r * math.cos(t))), int(round(c[1] + r * math.sin(t)))))
    return pts


def area(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) / 2


def contorno_exterior(lazo):
    """Lazo exterior -> segmentos de BoardOutline (L: vertice; A: vertice inicial + centro, radio y angulos)."""
    pts = muestrear(lazo)
    if area(pts) < 0:      # recorrer en sentido antihorario
        lazo = [dict(it, a=it['b'], b=it['a']) for it in reversed(lazo)]
    out = []
    for it in lazo:
        a = P(it['a'])
        if it['type'] == 'line':
            out.append('OSEG|L|%d|%d' % a)
        else:
            c, m, b = P(it['c']), P(it['m']), P(it['b'])
            aa, am, ab = ang(*c, *a), ang(*c, *m), ang(*c, *b)
            if not (am - aa) % 360.0 < (ab - aa) % 360.0:
                raise SystemExit('arco del contorno en sentido horario: no soportado')
            out.append('OSEG|A|%d|%d|%d|%d|%d|%d|%d' % (*a, *c, C(it['r']), mdeg(aa), mdeg(ab)))
    return out


def clases(redes):
    """Clases de red de KiCad (patrones del .kicad_pro) mas ISO (redes del lado aislado, verificar_aislamiento)."""
    import fnmatch
    pro = json.load(open(os.path.join(AQUI, '..', 'kicad', 'disparo', 'disparo.kicad_pro'), encoding='utf-8'))
    out = {}
    for n in redes:
        for pt in pro['net_settings']['netclass_patterns']:
            if fnmatch.fnmatchcase(n, pt['pattern']):
                out.setdefault(pt['netclass'], []).append(n)
                break
    ais = json.load(open(os.path.join(AQUI, '..', 'kicad', 'disparo', 'disparo_aislamiento.json'), encoding='utf-8'))
    out['ISO'] = [n for n in ais['redes_aisladas'] if n in redes]
    return out


def main():
    d = json.load(open(os.path.join(AQUI, 'kicad_export.json'), encoding='utf-8'))
    L1 = ['# EP1 Rev %s: placa generada desde KiCad (%s)' % (d['cajetin']['rev'], os.path.basename(d['fuente']))]
    L1.append('ORIGEN|%d|%d' % (C(OFF), C(OFF)))
    for n in d['nets']:
        L1.append('NET|' + n)
    for nombre, redes in clases(d['nets']).items():
        L1.append('CLASS|%s|%d|%s' % (nombre, len(redes), '|'.join(redes)))
    # contorno y recortes de placa
    lz = lazos(d['edge_cuts'])
    lz.sort(key=lambda z: -abs(area(muestrear(z))))
    L1.append('OUTLINE|%d' % len(lz[0]))
    L1 += contorno_exterior(lz[0])
    for z in lz[1:]:
        pts = muestrear(z)
        L1.append('BCUT|%d|%s' % (len(pts), '|'.join('%d|%d' % p for p in pts)))
    # componentes
    for f in d['footprints']:
        X, Y = P(f['pos'])
        L1.append('COMP|%s|%s|%d|%d|%s|%s' % (f['ref'], f['pattern'], X, Y, f['value'], f['description'].replace('|', '/')))
        L1 += primitivas(f, (X, Y))
        L1.append('ROT|%d' % (int(round((f['rot'] % 360.0) * 1e6)) % 360_000_000))   # millonesimas de grado
        L1.append(texto(f['ref_text'], 'NAME'))
        for t in f['texts']:
            if t['layer'] in ('F.Silkscreen', 'B.Silkscreen'):
                L1.append(texto(t, 'CTXT'))
        L1.append('ENDCOMP')
    for t in d['tracks']:
        L1.append('TRK|%s|%d|%d|%d|%d|%d|%s' % (CAPA[t['layer']], *P(t['a']), *P(t['b']), C(t['w']), t['net']))
    for v in d['vias']:
        L1.append('VIA|%d|%d|%d|%d|%s|%d' % (*P(v['pos']), C(v['d']), C(v['drill']), v['net'], 1 if v['tented'] else 0))
    for z in d['zones']:
        for capa in z['layers']:
            pts = [P(v) for v in z['outline'][0]]
            L1.append('POLY|%s|%s|%d|%d|%s' % (CAPA[capa], z['net'], C(z['min_width']), len(pts),
                                                '|'.join('%d|%d' % p for p in pts)))
    for r in d['rule_areas']:
        if r['no_fill']:
            for capa in r['layers']:
                pts = [P(v) for v in r['outline'][0]]
                L1.append('PCUT|%s|%s|%d|%s' % (CAPA[capa], r['name'], len(pts), '|'.join('%d|%d' % p for p in pts)))
    for g in d['drawings']:
        capa = CAPA[g['layer']]
        w = C(g['width'])
        if g['type'] == 'line':
            L1.append('STRK|%s|%d|%d|%d|%d|%d' % (capa, *P(g['a']), *P(g['b']), w))
        elif g['type'] == 'poly':
            pts = [P(v) for v in g['pts']]
            for i in range(len(pts)):
                L1.append('STRK|%s|%d|%d|%d|%d|%d' % (capa, *pts[i], *pts[(i + 1) % len(pts)], w))
        else:
            raise SystemExit('dibujo no soportado: ' + g['type'])
    for t in d['texts']:
        L1.append(texto(t, 'TXT'))
    L1.append('FIN')
    with open(os.path.join(AQUI, 'placa_ep1.txt'), 'w', encoding='cp1252', newline='\r\n') as fh:
        fh.write('\n'.join(L1) + '\n')
    # biblioteca: una huella por patron, en coordenadas canonicas alrededor de (0,0)
    L2 = ['# EP1: huellas para la biblioteca de Altium']
    vistos = set()
    for f in d['footprints']:
        if f['pattern'] in vistos:
            continue
        vistos.add(f['pattern'])
        L2.append('FP|%s|%s' % (f['pattern'], f['description'].replace('|', '/')))
        L2 += [s.rsplit('|', 1)[0] + '|' if s.startswith('PAD|') else s for s in primitivas(f, (0, 0))]
        L2.append('ENDFP')
    L2.append('FIN')
    with open(os.path.join(AQUI, 'huellas_ep1.txt'), 'w', encoding='cp1252', newline='\r\n') as fh:
        fh.write('\n'.join(L2) + '\n')
    print('placa_ep1.txt: %d lineas | huellas_ep1.txt: %d lineas, %d huellas' % (len(L1), len(L2), len(vistos)))


if __name__ == '__main__':
    main()
