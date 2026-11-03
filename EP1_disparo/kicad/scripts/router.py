# Autorouter de grilla para placas THT de 2 capas (A* con penalizacion de curvas, vias y capa inferior;
# arbol de Steiner por crecimiento; ripeo y re-ruteo de redes bloqueantes).
# Pensado para placas analogicas pequenas: la capa inferior queda casi libre para el plano de GND.
import heapq
import math

import numpy as np
import pcbnew

G = 0.254                       # paso de grilla (mm), divide exactamente 2,54
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]   # (dx, dy)
SQ2 = math.sqrt(2.0)


def disk(r):
    n = int(math.ceil(r / G))
    return [(dy, dx) for dy in range(-n, n + 1) for dx in range(-n, n + 1) if math.hypot(dx, dy) * G <= r]


def dilate(mask, offs):
    out = np.zeros_like(mask)
    ny, nx = mask.shape
    for dy, dx in offs:
        ys, yd = (slice(0, ny - dy), slice(dy, ny)) if dy >= 0 else (slice(-dy, ny), slice(0, ny + dy))
        xs, xd = (slice(0, nx - dx), slice(dx, nx)) if dx >= 0 else (slice(-dx, nx), slice(0, nx + dx))
        out[yd, xd] |= mask[ys, xs]
    return out


class Router:
    def __init__(self, b, classes, net_class, edge=0.5, layer_cost=(1.0, 1.8), via_cost=3.0,
                 bend45=0.35, bend90=1.2, via=(0.8, 0.4)):
        """classes: {nombre: (ancho, holgura)}; net_class: funcion red -> clase."""
        self.b = b
        self.classes, self.net_class = classes, net_class
        self.nx = int(round(b.w / G)) + 1
        self.ny = int(round(b.h / G)) + 1
        self.layer_cost, self.via_cost = layer_cost, via_cost
        self.bend45, self.bend90 = bend45, bend90
        self.via_d, self.via_drill = via
        self.names = [n for n in b.nets]
        self.nid = {n: i + 1 for i, n in enumerate(self.names)}
        self.cls_of = {self.nid[n]: net_class(n) for n in self.names}
        self.own = np.zeros((2, self.ny, self.nx), dtype=np.int32)
        self.fixed = np.zeros((2, self.ny, self.nx), dtype=np.int32)   # pads y obstaculos
        self.routed = {}          # net -> dict(segs=[(L, (x,y),(x,y))], vias=[(x,y)], cells=[(L,iy,ix)])
        yy, xx = np.mgrid[0:self.ny, 0:self.nx]
        self.X, self.Y = xx * G, yy * G
        # borde de placa: franja de 'edge' mm como obstaculo fijo en ambas capas
        e = (self.X < edge) | (self.Y < edge) | (self.X > b.w - edge) | (self.Y > b.h - edge)
        self.fixed[:, e] = -1
        self.pads = []            # (net_id, x, y, ref, num)
        self._raster_pads()
        self.own[:] = self.fixed
        self.keep = {}            # net_id -> mascara (ny, nx) de celdas prohibidas (p. ej., barrera de aislamiento)

    def set_keepout(self, names, mask):
        """Prohibe a las redes 'names' las celdas de 'mask' (ambas capas), salvo sus propios pads."""
        for n in names:
            if n in self.nid:
                self.keep[self.nid[n]] = mask

    # ------------------------------------------------------------------ rasterizado
    def _cells_in_poly(self, poly, bbox, infl=G * 0.5):
        l, t, r, bt = bbox
        i0, i1 = max(0, int((l - infl) / G) - 1), min(self.nx - 1, int((r + infl) / G) + 1)
        j0, j1 = max(0, int((t - infl) / G) - 1), min(self.ny - 1, int((bt + infl) / G) + 1)
        cells = []
        for j in range(j0, j1 + 1):
            for i in range(i0, i1 + 1):
                p = pcbnew.VECTOR2I(pcbnew.FromMM(self.b.ox + i * G), pcbnew.FromMM(self.b.oy + j * G))
                if poly.Contains(p, -1, pcbnew.FromMM(infl)):
                    cells.append((j, i))
        return cells

    def _raster_pads(self):
        for ref, fp in self.b.fps.items():
            for pad in fp.Pads():
                net = pad.GetNetname()
                nid = self.nid.get(net, -1) if net else -1
                pos = pad.GetPosition()
                x, y = pcbnew.ToMM(pos.x) - self.b.ox, pcbnew.ToMM(pos.y) - self.b.oy
                for L, lay in enumerate((pcbnew.F_Cu, pcbnew.B_Cu)):
                    if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                        r = pcbnew.ToMM(pad.GetDrillSize().x) / 2
                        m = (self.X - x) ** 2 + (self.Y - y) ** 2 <= (r + 0.3) ** 2
                        self.fixed[L][m] = -1
                        continue
                    if not pad.IsOnLayer(lay):
                        continue
                    poly = pad.GetEffectivePolygon(lay, pcbnew.ERROR_INSIDE)
                    bb = pad.GetBoundingBox()
                    box = (pcbnew.ToMM(bb.GetLeft()) - self.b.ox, pcbnew.ToMM(bb.GetTop()) - self.b.oy,
                           pcbnew.ToMM(bb.GetRight()) - self.b.ox, pcbnew.ToMM(bb.GetBottom()) - self.b.oy)
                    for j, i in self._cells_in_poly(poly, box):
                        self.fixed[L, j, i] = nid
                if nid > 0:
                    self.pads.append((nid, x, y, ref, pad.GetNumber()))

    def _raster_track(self, L, a, b, hw, nid, out):
        (x1, y1), (x2, y2) = a, b
        r = hw + G * 0.5
        i0, i1 = max(0, int((min(x1, x2) - r) / G)), min(self.nx - 1, int((max(x1, x2) + r) / G) + 1)
        j0, j1 = max(0, int((min(y1, y2) - r) / G)), min(self.ny - 1, int((max(y1, y2) + r) / G) + 1)
        X, Y = self.X[j0:j1 + 1, i0:i1 + 1], self.Y[j0:j1 + 1, i0:i1 + 1]
        dx, dy = x2 - x1, y2 - y1
        ll = dx * dx + dy * dy
        t = np.zeros_like(X) if ll == 0 else np.clip(((X - x1) * dx + (Y - y1) * dy) / ll, 0, 1)
        d2 = (X - x1 - t * dx) ** 2 + (Y - y1 - t * dy) ** 2
        m = d2 <= r * r
        js, is_ = np.nonzero(m)
        for j, i in zip(js + j0, is_ + i0):
            if self.own[L, j, i] == 0:
                self.own[L, j, i] = nid
                out.append((L, j, i))

    def _raster_via(self, x, y, nid, out):
        r = self.via_d / 2 + G * 0.5
        m = (self.X - x) ** 2 + (self.Y - y) ** 2 <= r * r
        js, is_ = np.nonzero(m)
        for L in (0, 1):
            for j, i in zip(js, is_):
                if self.own[L, j, i] == 0:
                    self.own[L, j, i] = nid
                    out.append((L, j, i))

    # ------------------------------------------------------------------ mapas de costo
    def _forbidden(self, nid):
        cls = self.cls_of[nid]
        hw = self.classes[cls][0] / 2
        forb = np.zeros((2, self.ny, self.nx), dtype=bool)
        vforb = np.zeros((2, self.ny, self.nx), dtype=bool)
        for L in (0, 1):
            o = self.own[L]
            foreign = (o != 0) & (o != nid)
            edge = o == -1
            for ocls, (ow, ocl) in self.classes.items():
                ids = [k for k, c in self.cls_of.items() if c == ocls and k != nid]
                m = foreign & np.isin(o, ids)
                cl = max(self.classes[cls][1], ocl)
                forb[L] |= dilate(m, disk(hw + cl + 0.06))
                vforb[L] |= dilate(m, disk(self.via_d / 2 + cl + 0.12))
            forb[L] |= dilate(edge, disk(hw + 0.03))
            vforb[L] |= dilate(edge, disk(self.via_d / 2 + 0.3))
            if nid in self.keep:
                k = self.keep[nid] & (self.fixed[L] != nid)
                forb[L] |= k
                vforb[L] |= dilate(self.keep[nid], disk(self.via_d / 2))
        return forb, vforb

    # ------------------------------------------------------------------ busqueda
    def _astar(self, nid, sources, targets, forb, vforb, own_pad_cells, window=None, penalty=None):
        ny, nx = self.ny, self.nx
        tset = set(targets)
        tx = np.array([t[2] for t in targets])
        ty = np.array([t[1] for t in targets])
        big = 1e18
        best = {}
        heap = []
        for s in sources:
            key = (s[0], s[1], s[2], 8)
            best[key] = 0.0
            h = G * float(np.min(np.maximum(np.abs(tx - s[2]), np.abs(ty - s[1])) + (SQ2 - 1) *
                                np.minimum(np.abs(tx - s[2]), np.abs(ty - s[1]))))
            heapq.heappush(heap, (h, 0.0, key, None))
        parent = {}
        lc = self.layer_cost
        x0 = y0 = 0
        x1, y1 = nx - 1, ny - 1
        if window:
            x0, y0, x1, y1 = window
        tmin_x, tmax_x = tx.min(), tx.max()
        tmin_y, tmax_y = ty.min(), ty.max()

        def hfun(y, x):
            ddx = 0 if tmin_x <= x <= tmax_x else min(abs(x - tmin_x), abs(x - tmax_x))
            ddy = 0 if tmin_y <= y <= tmax_y else min(abs(y - tmin_y), abs(y - tmax_y))
            return G * (max(ddx, ddy) + (SQ2 - 1) * min(ddx, ddy))

        expanded = 0
        while heap:
            f, gc, key, par = heapq.heappop(heap)
            if key in parent:
                continue
            parent[key] = par
            L, y, x, d = key
            if (L, y, x) in tset:
                path = []
                k = key
                while k is not None:
                    path.append(k[:3])
                    k = parent[k]
                return path[::-1]
            expanded += 1
            if expanded > 400000:
                return None
            for nd, (dx, dy) in enumerate(DIRS):
                if d != 8:
                    turn = min((nd - d) % 8, (d - nd) % 8)
                    if turn > 2:
                        continue
                    bc = 0.0 if turn == 0 else (self.bend45 if turn == 1 else self.bend90)
                else:
                    bc = 0.0
                xx, yy = x + dx, y + dy
                if xx < x0 or yy < y0 or xx > x1 or yy > y1:
                    continue
                if forb[L, yy, xx]:
                    continue
                if dx and dy and (forb[L, y, xx] and forb[L, yy, x]):
                    continue
                step = G * (SQ2 if dx and dy else 1.0) * lc[L] + bc
                if penalty is not None:
                    step += penalty[L, yy, xx]
                nk = (L, yy, xx, nd)
                ng = gc + step
                if ng < best.get(nk, big):
                    best[nk] = ng
                    heapq.heappush(heap, (ng + hfun(yy, xx), ng, nk, key))
            # cambio de capa: gratis dentro de un pad propio (THT), con costo de via en otro lugar
            L2 = 1 - L
            if (y, x) in own_pad_cells:
                cost = 0.0
            elif not vforb[0, y, x] and not vforb[1, y, x]:
                cost = self.via_cost
            else:
                cost = None
            if cost is not None and not forb[L2, y, x]:
                nk = (L2, y, x, 8)
                ng = gc + cost
                if ng < best.get(nk, big):
                    best[nk] = ng
                    heapq.heappush(heap, (ng + hfun(y, x), ng, nk, key))
        return None

    # ------------------------------------------------------------------ ruteo de una red
    def route_net(self, name, penalty=None, partial=False):
        """partial=True: si un pad no encuentra camino se salta y se sigue con el resto (se usa para
        el arbol de GND, que respalda a los planos). Devuelve la lista de pads saltados en self.skipped."""
        self.skipped = []
        nid = self.nid[name]
        cls = self.cls_of[nid]
        hw = self.classes[cls][0] / 2
        pads = [p for p in self.pads if p[0] == nid]
        if len(pads) < 2:
            return True
        forb, vforb = self._forbidden(nid)
        own_pad_cells = set()
        for L in (0, 1):
            js, is_ = np.nonzero(self.fixed[L] == nid)
            own_pad_cells |= set(zip(js.tolist(), is_.tolist()))

        def snap(x, y):
            return int(round(y / G)), int(round(x / G))

        rec = dict(segs=[], vias=[], cells=[])
        first = pads[0]
        tree_pts = [(first[1], first[2])]
        sources = []
        for L in (0, 1):
            j, i = snap(first[1], first[2])
            sources.append((L, j, i))
        pad_xy = {}
        for p in pads:
            pad_xy[snap(p[1], p[2])] = (p[1], p[2])
        remaining = pads[1:]
        while remaining:
            # pad mas cercano al arbol actual
            k = min(range(len(remaining)), key=lambda q: min(math.dist((remaining[q][1], remaining[q][2]), t)
                                                           for t in tree_pts))
            tgt = remaining.pop(k)
            j, i = snap(tgt[1], tgt[2])
            targets = [(0, j, i), (1, j, i)]
            # ventana alrededor de fuentes y destino
            xs = [s[2] for s in sources] + [i]
            ys = [s[1] for s in sources] + [j]
            path = None
            for margin in (40, 120, 10000):
                win = (max(0, min(xs) - margin), max(0, min(ys) - margin),
                       min(self.nx - 1, max(xs) + margin), min(self.ny - 1, max(ys) + margin))
                # las celdas fuente/destino deben ser transitables aunque el mapa diga lo contrario
                f2 = forb.copy()
                for (L, jj, ii) in sources + targets:
                    f2[L, jj, ii] = False
                path = self._astar(nid, sources, targets, f2, vforb, own_pad_cells, win, penalty)
                if path:
                    break
            if not path:
                if partial:
                    self.skipped.append(tgt)
                    continue
                self._commit(name, rec)
                return False
            self._emit(path, pad_xy, hw, nid, rec, own_pad_cells)
            for (L, jj, ii) in path:
                sources.append((L, jj, ii))
                tree_pts.append((ii * G, jj * G))
            sources.append((0, j, i))
            sources.append((1, j, i))
        self._commit(name, rec)
        return not self.skipped

    def _emit(self, path, pad_xy, hw, nid, rec, own_pad_cells=()):
        """Convierte la ruta de grilla en segmentos (fusionando tramos colineales) y vias."""
        pts = []
        for (L, j, i) in path:
            pts.append((L, i * G, j * G, (j, i)))
        runs = []
        cur = [pts[0]]
        for p in pts[1:]:
            if p[0] != cur[-1][0]:
                runs.append(cur)
                if p[3] not in pad_xy and p[3] not in own_pad_cells:
                    rec['vias'].append((p[1], p[2]))
                    self._raster_via(p[1], p[2], nid, rec['cells'])
                cur = [p]
            else:
                cur.append(p)
        runs.append(cur)
        for run in runs:
            if len(run) < 2:
                continue
            L = run[0][0]
            xy = [(p[1], p[2]) for p in run]
            # extremos exactos en el centro de los pads
            if run[0][3] in pad_xy:
                xy[0] = pad_xy[run[0][3]]
            if run[-1][3] in pad_xy:
                xy[-1] = pad_xy[run[-1][3]]
            simp = [xy[0]]
            for k in range(1, len(xy) - 1):
                a, b, c = simp[-1], xy[k], xy[k + 1]
                d1 = (round((b[0] - a[0]) / G), round((b[1] - a[1]) / G))
                d2 = (round((c[0] - b[0]) / G), round((c[1] - b[1]) / G))
                if d1[0] * d2[1] - d1[1] * d2[0] != 0 or (d1[0] * d2[0] + d1[1] * d2[1]) < 0:
                    simp.append(b)
            simp.append(xy[-1])
            for a, c in zip(simp, simp[1:]):
                if math.dist(a, c) < 1e-6:
                    continue
                rec['segs'].append((L, a, c))
                self._raster_track(L, a, c, hw, nid, rec['cells'])

    def _commit(self, name, rec):
        old = self.routed.get(name)
        if old:
            old['segs'] += rec['segs']
            old['vias'] += rec['vias']
            old['cells'] += rec['cells']
        else:
            self.routed[name] = rec

    def ripup(self, name):
        rec = self.routed.pop(name, None)
        if not rec:
            return
        for (L, j, i) in rec['cells']:
            if self.own[L, j, i] == self.nid[name]:
                self.own[L, j, i] = 0

    def blockers(self, name):
        """Redes cuya geometria atraviesa la ruta 'ideal' (ruteando con penalizacion en vez de bloqueo)."""
        nid = self.nid[name]
        routable = (self.own > 0) & (self.own != nid) & (self.fixed == 0)
        pen = np.where(routable, 2.0, 0.0)
        saved = self.own.copy()
        self.own[routable] = 0
        ok = self.route_net(name, penalty=pen)
        rec = self.routed.pop(name, {'cells': []})
        hit = set()
        for (L, j, i) in rec['cells']:
            v = saved[L, j, i]
            if v > 0 and v != nid:
                hit.add(self.names[v - 1])
            for dj in (-2, -1, 0, 1, 2):
                for di in (-2, -1, 0, 1, 2):
                    jj, ii = j + dj, i + di
                    if 0 <= jj < self.ny and 0 <= ii < self.nx:
                        v = saved[L, jj, ii]
                        if v > 0 and v != nid and self.fixed[L, jj, ii] == 0:
                            hit.add(self.names[v - 1])
        self.own = saved
        return hit if ok else set()

    def run(self, order, max_rip=40, log=print, protect=()):
        """protect: redes que nunca se arrancan (rieles de alimentacion ya ruteados)."""
        queue = list(order)
        rips = {}
        failed = []
        while queue:
            n = queue.pop(0)
            if n in self.routed:
                continue
            if self.route_net(n):
                continue
            self.ripup(n)
            blk = self.blockers(n)
            blk = [x for x in blk if x in self.routed and rips.get(x, 0) < 4 and x not in protect]
            if not blk or sum(rips.values()) > max_rip:
                log(f'  sin ruta: {n}')
                failed.append(n)
                continue
            log(f'  {n}: ripeo {sorted(blk)}')
            for x in blk:
                self.ripup(x)
                rips[x] = rips.get(x, 0) + 1
            if self.route_net(n):
                queue = [x for x in blk] + queue
            else:
                self.ripup(n)
                failed.append(n)
                queue = [x for x in blk] + queue
                log(f'  sin ruta tras ripeo: {n}')
        return failed

    def to_board(self):
        for name, rec in self.routed.items():
            w = self.classes[self.cls_of[self.nid[name]]][0]
            for L, a, c in rec['segs']:
                self.b.track(a, c, name, w, pcbnew.F_Cu if L == 0 else pcbnew.B_Cu)
            for (x, y) in rec['vias']:
                self.b.via((x, y), name, self.via_d, self.via_drill)


def stitch(r, net='GND', spacing=12.0, margin=3.0):
    """Vias de costura entre los planos de GND superior e inferior en una reticula regular."""
    nid = r.nid[net]
    _, vforb = r._forbidden(nid)
    # evita tambien pads propios (la via no debe caer sobre un pad THT)
    ownpad = np.stack([dilate(r.fixed[L] == nid, disk(1.0)) for L in (0, 1)])   # separacion agujero-agujero
    step = int(round(spacing / G))
    m = int(round(margin / G))
    out = []
    for j in range(m, r.ny - m, step):
        for i in range(m, r.nx - m, step):
            best = None
            for dj in range(-step // 3, step // 3 + 1):
                for di in range(-step // 3, step // 3 + 1):
                    jj, ii = j + dj, i + di
                    if not (0 <= jj < r.ny and 0 <= ii < r.nx):
                        continue
                    if vforb[0, jj, ii] or vforb[1, jj, ii] or ownpad[0, jj, ii]:
                        continue
                    d = dj * dj + di * di
                    if best is None or d < best[0]:
                        best = (d, jj, ii)
            if best:
                _, jj, ii = best
                x, y = ii * G, jj * G
                out.append((x, y))
                cells = []
                r._raster_via(x, y, nid, cells)
                _, vforb = r._forbidden(nid) if len(out) % 8 == 0 else (None, vforb)
                # marca localmente para que la siguiente no quede encima
                for L in (0, 1):
                    for (_, cj, ci) in cells:
                        vforb[L, max(0, cj - 4):cj + 5, max(0, ci - 4):ci + 5] = True
    for (x, y) in out:
        r.b.via((x, y), net, r.via_d, r.via_drill)
    return out
