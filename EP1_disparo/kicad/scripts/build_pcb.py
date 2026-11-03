# Construye el PCB de una placa a partir del netlist y de su tabla de colocacion.
# Uso (Python de KiCad):  python build_pcb.py banda [--route] [--render]
import importlib
import math
import os
import subprocess
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from kipcb import Board  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
CLI = r"C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"
SCRATCH = os.environ.get('VUM_SCRATCH', os.path.join(ROOT, 'salidas', 'tmp'))


GRID = 0.254


def snap(p):
    return (round(p[0] / GRID) * GRID, round(p[1] / GRID) * GRID)


def apply_placement(b, place):
    for ref, spec in place.items():
        kind = spec[0]
        if kind == '2p':
            p1 = snap(spec[1])
            b.place2(ref, p1, (p1[0] + spec[2][0] - spec[1][0], p1[1] + spec[2][1] - spec[1][1]))
        elif kind == 'dir':
            _, anchor, at, pad, d = spec
            b.place(ref, snap(at), anchor=anchor, dir_pad=pad, direction=d)
        elif kind == 'at':
            b.place(ref, snap(spec[1]), rot=spec[2], anchor=None)
        else:
            raise ValueError(spec)
    missing = set(b.fps) - set(place)
    if missing:
        print('SIN COLOCAR:', sorted(missing))


def courtyard(fp):
    cy = fp.GetCourtyard(pcbnew.F_CrtYd)
    if cy.OutlineCount() == 0:
        cy = fp.GetCourtyard(pcbnew.B_CrtYd)
    return cy


def check_overlaps(b):
    refs = sorted(b.fps)
    bad = []
    polys = {r: courtyard(b.fps[r]) for r in refs}
    for i, a in enumerate(refs):
        for c in refs[i + 1:]:
            pa, pc = polys[a], polys[c]
            if pa.OutlineCount() == 0 or pc.OutlineCount() == 0:
                continue
            if not pa.BBox().Intersects(pc.BBox()):
                continue
            x = pcbnew.SHAPE_POLY_SET(pa)
            x.BooleanIntersection(pc)
            if x.OutlineCount() and x.Area() > pcbnew.FromMM(0.01) ** 2:
                bad.append((a, c, round(x.Area() / 1e12, 2)))
    for r in refs:
        bb = polys[r].BBox()
        l, t = pcbnew.ToMM(bb.GetLeft()) - b.ox, pcbnew.ToMM(bb.GetTop()) - b.oy
        rr, bt = pcbnew.ToMM(bb.GetRight()) - b.ox, pcbnew.ToMM(bb.GetBottom()) - b.oy
        if l < 0.3 or t < 0.3 or rr > b.w - 0.3 or bt > b.h - 0.3:
            bad.append((r, 'BORDE', (round(l, 1), round(t, 1), round(rr, 1), round(bt, 1))))
    return bad


def ratsnest(b, layer=pcbnew.User_1):
    """Dibuja el arbol de expansion minima de cada red (menos GND) para evaluar la colocacion."""
    total = 0.0
    for name, nodes in b.nets.items():
        if name == 'GND' or len(nodes) < 2:
            continue
        pts = [b.pad_xy(r, p) for r, p in nodes]
        inside, rest = [pts[0]], pts[1:]
        while rest:
            d, i, j = min((math.dist(inside[i], rest[j]), i, j) for i in range(len(inside)) for j in range(len(rest)))
            b.line(inside[i], rest[j], layer=layer, w=0.1)
            total += d
            inside.append(rest.pop(j))
    return total


def render(b, name, layers="F.Cu,B.Cu,F.Silkscreen,F.Fab,F.Courtyard,Edge.Cuts,User.1"):
    pdf = os.path.join(SCRATCH, name + '.pdf')
    subprocess.run([CLI, 'pcb', 'export', 'pdf', '--layers', layers, '--mode-single', '-o', pdf, b.path],
                   capture_output=True)
    return pdf


CLASSES = {'Default': (0.3, 0.2), 'POWER': (0.6, 0.25)}


def net_class(n):
    return 'POWER' if '12V' in n else 'Default'


def route(b, mod=None):
    import time
    from router import Router
    global CLASSES, net_class
    if mod is not None and hasattr(mod, 'CLASSES'):
        CLASSES, net_class = mod.CLASSES, mod.net_class
    t0 = time.time()
    r = Router(b, CLASSES, net_class)
    if mod is not None and hasattr(mod, 'setup_router'):
        mod.setup_router(r)
    nets = [n for n, nodes in b.nets.items() if n != 'GND' and len(nodes) > 1]

    def hpwl(n):
        pts = [b.pad_xy(rf, p) for rf, p in b.nets[n]]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return (max(xs) - min(xs)) + (max(ys) - min(ys))
    power = sorted([n for n in nets if net_class(n) == 'POWER'], key=hpwl)
    rail = sorted([n for n in nets if net_class(n) == 'RAIL'], key=hpwl, reverse=True)
    sig = sorted([n for n in nets if net_class(n) not in ('POWER', 'RAIL')], key=hpwl)
    failed = r.run(rail + power + sig, protect=set(rail))
    if getattr(mod, 'ROUTE_GND', False) and 'GND' in r.nid:
        # arbol de GND al final, sin arrancar nada: garantiza continuidad aunque el relleno quede en islas
        r.route_net('GND', partial=True)
        print(f'arbol GND: {len(r.skipped)} pads sin pista (quedan al plano)')
    r.to_board()
    nseg = sum(len(v['segs']) for v in r.routed.values())
    nvia = sum(len(v['vias']) for v in r.routed.values())
    print(f'ruteo: {len(r.routed)} redes, {nseg} segmentos, {nvia} vias, fallidas {failed}, '
          f'{time.time() - t0:.0f} s')
    from router import stitch
    sv = stitch(r)
    print(f'vias de costura GND: {len(sv)}')
    if mod is not None and hasattr(mod, 'zones'):
        mod.zones(b)
    else:
        b.zone('GND', pcbnew.B_Cu, clearance=0.3, priority=0)
        b.zone('GND', pcbnew.F_Cu, clearance=0.3, priority=0)
    return r


# Board.Remove() le pasa el objeto a Python: si su proxy se recolecta, el item se libera mientras la
# conectividad todavia lo apunta y la placa se corrompe (acceso invalido mas tarde, en cualquier llamada).
# Por eso los items quitados se guardan aqui hasta el final del proceso.
_QUITADOS = []


def quitar_item(board, item):
    board.Remove(item)
    _QUITADOS.append(item)


def zonas(board):
    """Zonas de la placa con su tipo (Zones() a veces devuelve objetos SWIG sin tipo tras editar la placa)."""
    return [board.GetArea(i) for i in range(board.GetAreaCount())]


def prune_vias(b, net='GND'):
    """Quita las vias de la red que no tocan pistas y no caen dentro del relleno en las dos capas
    (vias de costura que quedaron en islas eliminadas): el DRC las marca como colgantes."""
    tracks = [t for t in b.board.GetTracks() if t.GetNetname() == net and t.Type() == pcbnew.PCB_TRACE_T]
    zones = [z for z in zonas(b.board) if not z.GetIsRuleArea() and z.GetNetname() == net]
    # OJO: SWIG crea un objeto Python nuevo en cada llamada, asi que 'is' / 'in' no identifican items. Tampoco
    # usar it.m_Uuid: el acceso al miembro corrompe la memoria de la placa (cae mas tarde en GetFootprints).
    # Se identifican por su indice en esta lista.
    vias = [v for v in b.board.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetname() == net]
    quitar = set()
    vistas = []
    for k, v in enumerate(vias):
        pos = v.GetPosition()
        toca = any(t.GetStart() == pos or t.GetEnd() == pos for t in tracks)
        # via encima de otra ya conservada (costura sobre una via del arbol de GND): sobra, salvo que sea
        # el extremo de una pista y la otra no este exactamente en el mismo punto
        if any((w - pos).EuclideanNorm() < pcbnew.FromMM(1.0) and (not toca or w == pos) for w in vistas):
            quitar.add(k)
            continue
        if not toca:
            capas = sum(1 for L in (pcbnew.F_Cu, pcbnew.B_Cu)
                        if any(z.IsOnLayer(L) and z.HitTestFilledArea(L, pos) for z in zones))
            if capas < 2:
                quitar.add(k)
                continue
        vistas.append(pos)
    for k in sorted(quitar):
        quitar_item(b.board, vias[k])
    b.board.BuildConnectivity()
    return len(quitar)


def rescue_islands(b, net='GND', radius=8.0, step=0.25, max_tries=60, via_d=0.8, via_drill=0.4):
    """Pads de la red que quedaron en una isla de relleno (cluster de conectividad menor que el principal):
    busca cerca del pad un punto donde la via quepa dentro del relleno en las dos capas, la agrega, rellena y
    la conserva solo si el pad pasa al cluster principal. Devuelve (vias agregadas, pads que siguen aislados)."""
    import math
    agregadas = 0

    def clusters():
        # {'U3.29': (x, y)} de los pads fuera del cluster principal (claves de texto: ver nota de SWIG arriba)
        b.board.BuildConnectivity()
        c = b.board.GetConnectivity()
        size, pos = {}, {}
        for fp in b.board.GetFootprints():
            for p in fp.Pads():
                if p.GetNetname() == net:
                    k = f'{fp.GetReference()}.{p.GetNumber()}'
                    size[k] = len(c.GetConnectedItems(p))
                    pos[k] = (pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y))
        big = max(size.values())
        return {k: pos[k] for k in size if size[k] < big}

    def cabe(x, y):
        zones = [z for z in zonas(b.board) if not z.GetIsRuleArea() and z.GetNetname() == net]
        r = via_d / 2 + 0.15
        pts = [(x, y)] + [(x + r * math.cos(a * math.pi / 4), y + r * math.sin(a * math.pi / 4)) for a in range(8)]
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            for px, py in pts:
                v = pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py))
                if not any(z.IsOnLayer(L) and z.HitTestFilledArea(L, v) for z in zones):
                    return False
        # agujero a agujero >= 0,5 mm con todo pad o via
        for fp in b.board.GetFootprints():
            for p in fp.Pads():
                q = p.GetPosition()
                dr = pcbnew.ToMM(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2
                if math.hypot(pcbnew.ToMM(q.x) - x, pcbnew.ToMM(q.y) - y) < dr + via_drill / 2 + 0.6:
                    return False
        for w in b.board.GetTracks():
            if w.Type() == pcbnew.PCB_VIA_T:
                q = w.GetPosition()
                if math.hypot(pcbnew.ToMM(q.x) - x, pcbnew.ToMM(q.y) - y) < via_d + 0.3:
                    return False
        return True

    huerfanos = clusters()
    intentados = set()
    while huerfanos:
        p = next((h for h in huerfanos if h not in intentados), None)
        if p is None:
            break
        intentados.add(p)
        cx, cy = huerfanos[p]
        n = int(radius / step)
        cands = sorted(((cx + i * step, cy + j * step) for i in range(-n, n + 1) for j in range(-n, n + 1)
                        if 0 < math.hypot(i, j) * step <= radius), key=lambda q: math.hypot(q[0] - cx, q[1] - cy))
        tries = 0
        for x, y in cands:
            if tries >= max_tries:
                break
            if not cabe(x, y):
                continue
            tries += 1
            v = pcbnew.PCB_VIA(b.board)
            v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
            v.SetWidth(pcbnew.FromMM(via_d))
            v.SetDrill(pcbnew.FromMM(via_drill))
            v.SetViaType(pcbnew.VIATYPE_THROUGH)
            v.SetNet(b.netinfo[net])
            b.board.Add(v)
            b.fill_zones()
            nuevos = clusters()
            if p not in nuevos:
                agregadas += 1
                huerfanos = nuevos
                break
            quitar_item(b.board, v)
        else:
            b.fill_zones()
    b.fill_zones()
    return agregadas, sorted(clusters())


def main():
    prj = sys.argv[1]
    mod = importlib.import_module(prj + '_place')
    os.makedirs(SCRATCH, exist_ok=True)
    path = os.path.join(ROOT, prj, prj + '.kicad_pcb')
    b = Board(path)
    b.load(os.path.join(ROOT, prj, prj + '.net'))
    b.outline(mod.W, mod.H, r=2.0)
    apply_placement(b, mod.PLACE)
    bad = check_overlaps(b)
    print('SOLAPES / BORDE:', bad if bad else 'ninguno')
    if '--rats' in sys.argv:
        print(f'longitud de ratsnest (sin GND): {ratsnest(b):.0f} mm')
    if '--route' in sys.argv:
        route(b, mod)
    if hasattr(mod, 'art'):
        mod.art(b)
    from silk import place_fields
    failed = place_fields(b, getattr(mod, 'PREFER', None))
    print('designadores sin lugar libre:', failed if failed else 'ninguno')
    if '--route' in sys.argv:
        b.fill_zones()
        n = prune_vias(b)
        print(f'vias de costura sin relleno en ambas capas o duplicadas (eliminadas): {n}')
        if n:
            b.fill_zones()
        na, quedan = rescue_islands(b)
        print(f'islas de GND rescatadas con via: {na}; pads de GND aun aislados: {quedan if quedan else "ninguno"}')
    b.save()
    if '--render' in sys.argv:
        print('vista:', render(b, prj + '_place'))
    return b


if __name__ == '__main__':
    main()
