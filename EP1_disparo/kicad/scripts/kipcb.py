# Construccion de PCB con la API de Python de KiCad 10 (pcbnew).
# Se ejecuta con el Python que trae KiCad: "C:/Program Files/KiCad/10.0/bin/python.exe".
import math
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from sexpr import parse, find, findall  # noqa: E402

FPDIR = r"C:/Program Files/KiCad/10.0/share/kicad/footprints"
LOCAL_FP = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "lib", "Vumetro.pretty"))
MM = pcbnew.FromMM


def V(x, y):
    return pcbnew.VECTOR2I(MM(x), MM(y))


def read_netlist(path):
    """Componentes {ref: dict(value, footprint, tstamp, fields)} y redes {nombre: [(ref, pin)]}."""
    t = parse(open(path, encoding='utf-8').read())
    comps = {}
    for c in findall(find(t, 'components'), 'comp'):
        ref = str(find(c, 'ref')[1])
        fields = {}
        fl = find(c, 'fields')
        if fl:
            for f in findall(fl, 'field'):
                nm = find(f, 'name')
                fields[str(nm[1])] = str(f[-1]) if not isinstance(f[-1], list) else ''
        ts = find(c, 'tstamps')
        comps[ref] = dict(value=str(find(c, 'value')[1]), footprint=str(find(c, 'footprint')[1]),
                          tstamp=str(ts[1]) if ts else '', fields=fields)
    nets = {}
    for n in findall(find(t, 'nets'), 'net'):
        name = str(find(n, 'name')[1])
        nets[name] = [(str(find(x, 'ref')[1]), str(find(x, 'pin')[1])) for x in findall(n, 'node')]
    return comps, nets


class Board:
    def __init__(self, path, origin=(100.0, 60.0)):
        self.path = path
        self.board = pcbnew.NewBoard(path)
        self.ox, self.oy = origin
        self.fps = {}
        self.netinfo = {}

    # coordenadas relativas al vertice superior izquierdo de la placa
    def P(self, x, y):
        return V(self.ox + x, self.oy + y)

    def load(self, netlist):
        comps, nets = read_netlist(netlist)
        for ref, c in comps.items():
            lib, name = c['footprint'].split(':')
            libdir = LOCAL_FP if lib == 'Vumetro' else os.path.join(FPDIR, lib + '.pretty')
            fp = pcbnew.FootprintLoad(libdir, name)
            if fp is None:
                raise RuntimeError(f'footprint {c["footprint"]} no encontrado')
            fp.SetReference(ref)
            fp.SetValue(c['value'])
            fp.SetFPID(pcbnew.LIB_ID(lib, name))
            if c['tstamp']:
                fp.SetPath(pcbnew.KIID_PATH('/' + c['tstamp']))
            for k, v in c['fields'].items():
                if k not in ('Footprint', 'Datasheet', 'Description', 'Reference', 'Value') and v:
                    fp.SetField(k, v)
                    f = fp.GetField(k)
                    f.SetVisible(False)
                    f.SetLayer(pcbnew.F_Fab)
            # algunas huellas (jack) traen lineas propias en Edge.Cuts: el contorno lo define la placa
            for it in list(fp.GraphicalItems()):
                if it.GetLayer() == pcbnew.Edge_Cuts:
                    fp.Remove(it)
            fp.SetExcludedFromBOM(ref.startswith(('TP', 'H')))
            self.board.Add(fp)
            self.fps[ref] = fp
        for name, nodes in nets.items():
            ni = pcbnew.NETINFO_ITEM(self.board, name)
            self.board.Add(ni)
            self.netinfo[name] = ni
            for ref, pin in nodes:
                for pad in self.fps[ref].Pads():
                    if pad.GetNumber() == pin:
                        pad.SetNet(ni)
        self.nets = nets
        return comps, nets

    # ------------------------------------------------------------------ colocacion
    def pad(self, ref, num):
        for p in self.fps[ref].Pads():
            if p.GetNumber() == str(num):
                return p
        raise KeyError(f'{ref}.{num}')

    def pad_xy(self, ref, num):
        p = self.pad(ref, num).GetPosition()
        return (pcbnew.ToMM(p.x) - self.ox, pcbnew.ToMM(p.y) - self.oy)

    def place(self, ref, at, rot=0.0, anchor='1', dir_pad=None, direction=None, flip=False):
        """Coloca la huella para que el pad 'anchor' quede en 'at'. Si se da dir_pad y direction,
        la rotacion se calcula para que el vector anchor->dir_pad apunte en esa direccion."""
        fp = self.fps[ref]
        fp.SetOrientationDegrees(0)
        fp.SetPosition(V(0, 0))
        if dir_pad is not None:
            a = self.pad(ref, anchor).GetPosition()
            b = self.pad(ref, dir_pad).GetPosition()
            nat = math.degrees(math.atan2(-(b.y - a.y), b.x - a.x))       # angulo nativo (y arriba)
            want = math.degrees(math.atan2(-direction[1], direction[0]))
            rot = want - nat
        fp.SetOrientationDegrees(rot % 360)
        if anchor is None:
            fp.SetPosition(self.P(*at))
        else:
            a = self.pad(ref, anchor).GetPosition()
            pos = fp.GetPosition()
            fp.SetPosition(V(self.ox + at[0] - pcbnew.ToMM(a.x - pos.x), self.oy + at[1] - pcbnew.ToMM(a.y - pos.y)))
        if flip:
            fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)

    def place2(self, ref, p1, p2):
        """Pieza de dos pads: pad 1 en p1 y pad 2 sobre la recta hacia p2 (se usa el paso real)."""
        d = (p2[0] - p1[0], p2[1] - p1[1])
        self.place(ref, p1, anchor='1', dir_pad='2', direction=d)

    # ------------------------------------------------------------------ mecanica y serigrafia
    def outline(self, w, h, r=2.0):
        """Contorno rectangular con esquinas redondeadas en Edge.Cuts."""
        seg = [((r, 0), (w - r, 0)), ((w, r), (w, h - r)), ((w - r, h), (r, h)), ((0, h - r), (0, r))]
        for a, b in seg:
            s = pcbnew.PCB_SHAPE(self.board)
            s.SetShape(pcbnew.SHAPE_T_SEGMENT)
            s.SetStart(self.P(*a))
            s.SetEnd(self.P(*b))
            s.SetLayer(pcbnew.Edge_Cuts)
            s.SetWidth(MM(0.1))
            self.board.Add(s)
        for cx, cy, a0 in [(r, r, 180), (w - r, r, 270), (w - r, h - r, 0), (r, h - r, 90)]:
            s = pcbnew.PCB_SHAPE(self.board)
            s.SetShape(pcbnew.SHAPE_T_ARC)
            s.SetCenter(self.P(cx, cy))
            s.SetStart(self.P(cx + r * math.cos(math.radians(a0)), cy + r * math.sin(math.radians(a0))))
            s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(90, pcbnew.DEGREES_T), True)
            s.SetLayer(pcbnew.Edge_Cuts)
            s.SetWidth(MM(0.1))
            self.board.Add(s)
        self.w, self.h = w, h

    def text(self, s, at, size=1.0, layer=pcbnew.F_SilkS, thick=None, bold=False, rot=0, justify=None,
             knockout=False):
        t = pcbnew.PCB_TEXT(self.board)
        t.SetText(s)
        t.SetPosition(self.P(*at))
        t.SetLayer(layer)
        t.SetTextSize(V(size, size))
        t.SetTextThickness(MM(thick if thick else max(0.15, size * 0.15)))
        t.SetBold(bold)
        if rot:
            t.SetTextAngleDegrees(rot)
        if justify == 'left':
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
        elif justify == 'right':
            t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
        if layer in (pcbnew.B_SilkS, pcbnew.B_Cu):
            t.SetMirrored(True)
        if knockout:
            t.SetIsKnockout(True)
        self.board.Add(t)
        return t

    def line(self, a, b, layer=pcbnew.F_SilkS, w=0.15):
        s = pcbnew.PCB_SHAPE(self.board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(self.P(*a))
        s.SetEnd(self.P(*b))
        s.SetLayer(layer)
        s.SetWidth(MM(w))
        self.board.Add(s)

    def rect(self, a, b, layer=pcbnew.F_SilkS, w=0.15, fill=False):
        s = pcbnew.PCB_SHAPE(self.board)
        s.SetShape(pcbnew.SHAPE_T_RECT)
        s.SetStart(self.P(*a))
        s.SetEnd(self.P(*b))
        s.SetLayer(layer)
        s.SetWidth(MM(w))
        s.SetFilled(fill)
        self.board.Add(s)

    # ------------------------------------------------------------------ cobre
    def track(self, a, b, net, width, layer):
        t = pcbnew.PCB_TRACK(self.board)
        t.SetStart(self.P(*a))
        t.SetEnd(self.P(*b))
        t.SetWidth(MM(width))
        t.SetLayer(layer)
        t.SetNet(self.netinfo[net])
        self.board.Add(t)

    def via(self, at, net, dia=0.8, drill=0.4):
        v = pcbnew.PCB_VIA(self.board)
        v.SetPosition(self.P(*at))
        v.SetWidth(MM(dia))
        v.SetDrill(MM(drill))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetNet(self.netinfo[net])
        self.board.Add(v)

    def zone(self, net, layer, clearance=0.3, min_w=0.25, margin=0.5, priority=0):
        z = pcbnew.ZONE(self.board)
        z.SetLayer(layer)
        z.SetNet(self.netinfo[net])
        z.SetLocalClearance(MM(clearance))
        z.SetMinThickness(MM(min_w))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(MM(0.5))
        z.SetThermalReliefSpokeWidth(MM(0.5))
        z.SetAssignedPriority(priority)
        ol = z.Outline()
        ol.NewOutline()
        m = margin
        for x, y in [(m, m), (self.w - m, m), (self.w - m, self.h - m), (m, self.h - m)]:
            ol.Append(MM(self.ox + x), MM(self.oy + y))
        self.board.Add(z)
        return z

    def fill_zones(self):
        self.board.BuildConnectivity()
        f = pcbnew.ZONE_FILLER(self.board)
        ok = f.Fill(self.board.Zones())
        self.board.BuildConnectivity()
        return ok

    def save(self):
        self.board.Save(self.path)
