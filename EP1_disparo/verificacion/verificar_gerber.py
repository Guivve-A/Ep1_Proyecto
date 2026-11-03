# Verificacion INDEPENDIENTE de los archivos de fabricacion (sin KiCad):
# reconstruye la conectividad del cobre a partir de los Gerber y los taladros y la compara con el
# netlist IPC-D-356. Detecta circuitos abiertos y cortos en lo que realmente recibe la fabrica.
# Uso: python verificar_gerber.py <zip_de_fabricacion> <netlist.ipc> [salida.json]
# La autoprueba (siempre corre) dana el cobre a proposito (un corto y un corte) y exige que el
# verificador los detecte; si no los detecta, el resultado no vale.
import json
import re
import sys
import tempfile
import zipfile
from collections import defaultdict

import numpy as np
from PIL import Image, ImageDraw
from pygerber.gerberx3.api.v2 import GerberFile

DPMM = 20                      # 0,05 mm por pixel; la separacion minima del diseno es 0,2 mm = 4 px


def render(path):
    """Capa de cobre a una matriz booleana y su origen en mm (x min, y max)."""
    pf = GerberFile.from_file(path).parse()
    info = pf.get_info()
    png = path + '.png'
    pf.render_raster(png, dpmm=DPMM)
    a = np.asarray(Image.open(png).convert('L')) > 10
    return a, float(info.min_x_mm), float(info.max_y_mm)


def etiquetar(mask):
    """Componentes conexas (4-vecindad) por corridas y union-find. Devuelve matriz de etiquetas."""
    H, W = mask.shape
    padre = [0]

    def raiz(i):
        while padre[i] != i:
            padre[i] = padre[padre[i]]
            i = padre[i]
        return i

    prev, runs = [], []
    for y in range(H):
        d = np.diff(np.concatenate(([0], mask[y].view(np.int8), [0])))
        ini, fin = np.where(d == 1)[0], np.where(d == -1)[0]
        act, j = [], 0
        for a, b in zip(ini, fin):
            lab = len(padre)
            padre.append(lab)
            while j < len(prev) and prev[j][1] <= a:
                j += 1
            k = j
            while k < len(prev) and prev[k][0] < b:
                ra, rb = raiz(lab), raiz(prev[k][2])
                if ra != rb:
                    padre[max(ra, rb)] = min(ra, rb)
                k += 1
            act.append((a, b, lab))
            runs.append((y, a, b, lab))
        prev = act
    out = np.zeros(mask.shape, np.int32)
    for y, a, b, lab in runs:
        out[y, a:b] = raiz(lab)
    return out


def taladros(texto):
    """Excellon de KiCad (metrico, decimal). Lista de (x, y, diametro)."""
    tools, cur, out = {}, None, []
    for ln in texto.splitlines():
        m = re.match(r'^T(\d+)C([\d.]+)', ln)
        if m:
            tools[m.group(1)] = float(m.group(2))
            continue
        m = re.match(r'^T(\d+)$', ln)
        if m:
            cur = m.group(1)
            continue
        m = re.match(r'^X(-?[\d.]+)Y(-?[\d.]+)', ln)
        if m and cur:
            out.append((float(m.group(1)), float(m.group(2)), tools[cur]))
    return out


def ipc356(texto):
    alias, pts = {}, []
    for ln in texto.splitlines():
        m = re.match(r'^P\s+(NNAME\d+)\s+(.+)$', ln)
        if m:
            alias[m.group(1)] = m.group(2).strip()
            continue
        if ln[:3] in ('317', '327'):
            net = ln[3:17].strip()
            net = alias.get(net, net)
            ref = ln[20:32].strip()
            m = re.search(r'X([+-]\d+)Y([+-]\d+)', ln)
            # coordenadas en 0,0001 in -> mm (x 0,00254)
            pts.append((net, ref, int(m.group(1)) * 0.00254, int(m.group(2)) * 0.00254, ln[:3]))
    return pts


def sin_red(n):
    return n.lower().startswith(('n/c', 'unconnected'))


class Placa:
    def __init__(self, zp, ipc_path):
        tmp = tempfile.mkdtemp()
        with zipfile.ZipFile(zp) as z:
            z.extractall(tmp)
            nombres = z.namelist()
        busca = lambda suf: [n for n in nombres if n.endswith(suf)][0]
        capas = {'F': render(tmp + '/' + busca('F_Cu.gtl')), 'B': render(tmp + '/' + busca('B_Cu.gbl'))}
        self.x0 = min(c[1] for c in capas.values())
        self.y1 = max(c[2] for c in capas.values())
        self.W = max(int(round((c[1] - self.x0) * DPMM)) + c[0].shape[1] for c in capas.values())
        self.H = max(int(round((self.y1 - c[2]) * DPMM)) + c[0].shape[0] for c in capas.values())
        self.mask = {}
        for nom, (a, mx, my) in capas.items():
            m = np.zeros((self.H, self.W), bool)
            ox, oy = int(round((mx - self.x0) * DPMM)), int(round((self.y1 - my) * DPMM))
            m[oy:oy + a.shape[0], ox:ox + a.shape[1]] = a
            self.mask[nom] = m
        self.holes = taladros(open(tmp + '/' + busca('-PTH.drl'), encoding='utf-8').read())
        self.pts = ipc356(open(ipc_path, encoding='utf-8', errors='replace').read())

    def px(self, x, y):
        return int(round((self.y1 - y) * DPMM)), int(round((x - self.x0) * DPMM))

    def analizar(self, mask):
        lab = {k: etiquetar(v) for k, v in mask.items()}
        off = int(lab['F'].max()) + 1
        padre = {}

        def raiz(i):
            padre.setdefault(i, i)
            while padre[i] != i:
                padre[i] = padre[padre[i]]
                i = padre[i]
            return i

        def etiqueta_en(nom, x, y, r_mm=0.0):
            cy, cx = self.px(x, y)
            cand = [(cy, cx)]
            if r_mm > 0:
                rr = r_mm * DPMM
                cand += [(int(cy + rr * np.sin(t)), int(cx + rr * np.cos(t))) for t in np.linspace(0, 2 * np.pi, 16, endpoint=False)]
            for yy, xx in cand:
                if 0 <= yy < self.H and 0 <= xx < self.W and lab[nom][yy, xx]:
                    return int(lab[nom][yy, xx]) + (off if nom == 'B' else 0)
            return None

        sin_cobre = []
        for x, y, d in self.holes:                       # cada agujero metalizado une F y B
            lf, lb = etiqueta_en('F', x, y, d / 2 + 0.1), etiqueta_en('B', x, y, d / 2 + 0.1)
            if lf is None or lb is None:
                sin_cobre.append((x, y, d))
            else:
                ra, rb = raiz(lf), raiz(lb)
                if ra != rb:
                    padre[max(ra, rb)] = min(ra, rb)
        comp_red, red_comp, fuera = defaultdict(set), defaultdict(set), []
        for net, ref, x, y, tipo in self.pts:
            l = etiqueta_en('F', x, y, 0.3) or etiqueta_en('B', x, y, 0.3)
            if l is None:
                fuera.append((net, ref, round(x, 3), round(y, 3)))
                continue
            c = raiz(l)
            red_comp[net].add(c)
            if not sin_red(net):
                comp_red[c].add(net)
        return {
            'agujeros_sin_cobre_en_alguna_capa': sin_cobre,
            'puntos_fuera_del_cobre': fuera,
            'redes_abiertas': {n: len(c) for n, c in red_comp.items() if len(c) > 1 and not sin_red(n)},
            'cortos_entre_redes': [sorted(n) for n in comp_red.values() if len(n) > 1],
            'redes': len(red_comp),
        }

    def autoprueba(self):
        """Dana el cobre a proposito: un puente entre dos redes distintas y un corte de lado a lado."""
        # corto: los dos puntos mas cercanos de redes distintas, unidos con una pista de 0,3 mm en F
        cand = [(n, x, y) for n, r, x, y, t in self.pts if not sin_red(n)]
        mejor = None
        for i in range(len(cand)):
            for j in range(i + 1, len(cand)):
                if cand[i][0] != cand[j][0]:
                    d = (cand[i][1] - cand[j][1]) ** 2 + (cand[i][2] - cand[j][2]) ** 2
                    if mejor is None or d < mejor[0]:
                        mejor = (d, cand[i], cand[j])
        _, a, b = mejor
        img = Image.fromarray(self.mask['F'].astype(np.uint8) * 255)
        (ya, xa), (yb, xb) = self.px(a[1], a[2]), self.px(b[1], b[2])
        ImageDraw.Draw(img).line([(xa, ya), (xb, yb)], fill=255, width=int(0.3 * DPMM))
        m_corto = {'F': np.asarray(img) > 0, 'B': self.mask['B']}
        r_corto = self.analizar(m_corto)
        # abierto: franja vertical sin cobre en ambas capas, a la mitad del lado no aislado (x = 145 mm)
        m_abierto = {k: v.copy() for k, v in self.mask.items()}
        cx = self.px(145.0, 0)[1]
        for v in m_abierto.values():
            v[:, cx:cx + int(0.5 * DPMM)] = False
        r_abierto = self.analizar(m_abierto)
        return {
            'corto_inyectado_entre': [a[0], b[0]],
            'corto_detectado': any(set([a[0], b[0]]) <= set(c) for c in r_corto['cortos_entre_redes']),
            'abierto_inyectado': 'franja de 0,5 mm en x = 145 mm, ambas capas',
            'redes_abiertas_detectadas': len(r_abierto['redes_abiertas']),
        }


def main():
    placa = Placa(sys.argv[1], sys.argv[2])
    r = placa.analizar(placa.mask)
    r.update({
        'agujeros_metalizados_drill': len(placa.holes),
        'puntos_ipc356_pasantes': sum(1 for p in placa.pts if p[4] == '317'),
        'puntos_ipc356_smd': sum(1 for p in placa.pts if p[4] == '327'),
        'resolucion_mm': 1 / DPMM,
    })
    ap = placa.autoprueba()
    r['autoprueba'] = ap
    limpio = not (r['agujeros_sin_cobre_en_alguna_capa'] or r['puntos_fuera_del_cobre'] or r['redes_abiertas']
                  or r['cortos_entre_redes'])
    sensible = ap['corto_detectado'] and ap['redes_abiertas_detectadas'] > 0
    r['veredicto'] = ('OK' if limpio else 'REVISAR') + (' (autoprueba superada)' if sensible else ' (AUTOPRUEBA FALLIDA: el verificador no es confiable)')
    print(json.dumps(r, indent=1, ensure_ascii=False))
    if len(sys.argv) > 3:
        json.dump(r, open(sys.argv[3], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
