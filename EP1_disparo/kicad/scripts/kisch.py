# Generador de esquematicos KiCad 10 (.kicad_sch) a partir de codigo Python.
# Toma los simbolos de las librerias oficiales (o del proyecto), resuelve la herencia (extends),
# calcula la posicion de cada pin segun rotacion/espejo y escribe cables, etiquetas y simbolos de
# alimentacion. La conectividad se verifica despues exportando el netlist con kicad-cli.
import copy
import os
import uuid as _uuid

from sexpr import Q, parse, dump, find, findall

KICAD_SYM = r"C:/Program Files/KiCad/10.0/share/kicad/symbols"
LIB_PATHS = {}          # nombre de libreria -> ruta .kicad_sym (se completa con add_lib)
_LIB_CACHE = {}


def add_lib(name, path):
    LIB_PATHS[name] = path


def _lib_tree(lib):
    path = LIB_PATHS.get(lib, os.path.join(KICAD_SYM, lib + ".kicad_sym"))
    if path not in _LIB_CACHE:
        _LIB_CACHE[path] = parse(open(path, encoding='utf-8').read())
    return _LIB_CACHE[path]


def _raw_symbol(lib, name):
    for s in findall(_lib_tree(lib), 'symbol'):
        if s[1] == name:
            return copy.deepcopy(s)
    raise KeyError(f"simbolo {lib}:{name} no encontrado")


def flatten(lib, name):
    """Simbolo con la herencia resuelta, renombrado a 'lib:name' (formato de lib_symbols)."""
    s = _raw_symbol(lib, name)
    ext = find(s, 'extends')
    if ext:
        parent = flatten(lib, ext[1])
        pname = ext[1]
        out = [x for x in parent if not (isinstance(x, list) and x and x[0] == 'property')]
        out[1] = Q(name)
        # renombrar sub-simbolos del padre
        for x in out:
            if isinstance(x, list) and x and x[0] == 'symbol':
                x[1] = Q(str(x[1]).replace(pname.split(':')[-1] + '_', name + '_', 1))
        # propiedades: las del hijo mandan, se agregan las del padre que falten
        child_props = findall(s, 'property')
        names = {p[1] for p in child_props}
        props = child_props + [p for p in findall(parent, 'property') if p[1] not in names]
        idx = next(i for i, x in enumerate(out) if isinstance(x, list) and x and x[0] == 'symbol')
        out[idx:idx] = props
        s = out
    s = [x for x in s if not (isinstance(x, list) and x and x[0] == 'extends')]
    s[1] = Q(f"{lib}:{name}") if ':' not in str(s[1]) else s[1]
    return s


def pin_table(sym):
    """{unidad: {numero: (x, y, angulo)}} en coordenadas de libreria (y hacia arriba)."""
    base = str(sym[1]).split(':')[-1]
    table = {}
    for sub in findall(sym, 'symbol'):
        nm = str(sub[1])
        tail = nm[len(base) + 1:]
        unit, style = (int(v) for v in tail.split('_'))
        if style not in (0, 1):
            continue
        for p in findall(sub, 'pin'):
            at = find(p, 'at')
            num = find(p, 'number')[1]
            table.setdefault(unit, {})[str(num)] = (float(at[1]), float(at[2]), float(at[3]))
    return table


_NS = _uuid.UUID('6f1c3e2a-8d4b-4c1e-9a7f-2b5d0e9c4a11')


def _uid(key=None):
    """UUID aleatorio, o determinista si se da una clave (para simbolos y hoja raiz)."""
    return Q(str(_uuid.uuid5(_NS, key) if key else _uuid.uuid4()))


def _r(v):
    return round(v * 100) / 100


def xform(px, py, rot, mirror):
    """Coordenadas de libreria -> desplazamiento en hoja (y hacia abajo)."""
    x, y = px, -py
    r = int(rot) % 360
    for _ in range(r // 90):  # rotacion antihoraria en pantalla
        x, y = y, -x
    if mirror == 'x':        # espejo respecto al eje X (invierte vertical)
        y = -y
    elif mirror == 'y':      # espejo respecto al eje Y (invierte horizontal)
        x = -x
    return x, y


class Inst:
    def __init__(self, sch, lib_id, ref, at, rot, mirror, unit, pins):
        self.sch, self.lib_id, self.ref = sch, lib_id, ref
        self.at, self.rot, self.mirror, self.unit = at, rot, mirror, unit
        self._pins = pins

    def __getitem__(self, num):
        num = str(num)
        units = [self.unit, 0]
        for u in units:
            if u in self._pins and num in self._pins[u]:
                px, py, _ = self._pins[u][num]
                dx, dy = xform(px, py, self.rot, self.mirror)
                return (_r(self.at[0] + dx), _r(self.at[1] + dy))
        raise KeyError(f"{self.ref} unidad {self.unit} no tiene pin {num}")

    def pin_dir(self, num):
        """Vector unitario desde el cuerpo hacia afuera del pin (en hoja)."""
        num = str(num)
        for u in (self.unit, 0):
            if u in self._pins and num in self._pins[u]:
                _, _, ang = self._pins[u][num]
                # en libreria el angulo apunta del extremo hacia el cuerpo; afuera es el opuesto
                import math
                vx, vy = -math.cos(math.radians(ang)), -math.sin(math.radians(ang))
                dx, dy = xform(vx, vy, self.rot, self.mirror)
                return (round(dx), round(dy))
        raise KeyError(num)


class Sch:
    # Estilo tipo Proteus: cables verde oscuro, titulos de etapa en granate, sin marcos
    WIRE_COLOR = (0, 110, 0, 1)
    TITLE_COLOR = (150, 0, 0, 1)

    def __init__(self, project, title, rev, date, company, comments=(), paper="A3", frames=False):
        self.project, self.paper, self.frames = project, paper, frames
        self.root = str(_uid('root/' + project))
        self.title_block = ['title_block', ['title', Q(title)], ['date', Q(date)], ['rev', Q(rev)],
                            ['company', Q(company)]]
        for i, c in enumerate(comments, 1):
            self.title_block.append(['comment', str(i), Q(c)])
        self.lib_symbols = {}
        self.items = []
        self.insts = []
        self.wires = []           # lista de ((x1,y1),(x2,y2))
        self.points = []          # puntos de conexion de pines, para uniones
        self._pwr = 0
        self._flg = 0

    # ------------------------------------------------------------------ simbolos
    def _lib(self, lib_id):
        if lib_id not in self.lib_symbols:
            lib, name = lib_id.split(':')
            self.lib_symbols[lib_id] = flatten(lib, name)
        return self.lib_symbols[lib_id]

    def add(self, lib_id, ref, value, footprint="", at=(0, 0), rot=0, mirror=None, unit=1,
            fields=None, ref_at=None, val_at=None, hide_value=False, in_bom=True, on_board=True,
            datasheet="", description="", show_fields=None, variants=None):
        sym = self._lib(lib_id)
        pins = pin_table(sym)
        at = (_r(at[0]), _r(at[1]))
        inst = Inst(self, lib_id, ref, at, rot, mirror, unit, pins)
        is_power = ref.startswith('#')
        if lib_id in ('Connector:TestPoint', 'Mechanical:MountingHole'):
            in_bom = False          # sus huellas ya vienen excluidas de la BOM
        # posiciones por defecto de referencia y valor
        if ref_at is None or val_at is None:
            vertical = (int(rot) % 180 == 0)
            if lib_id.startswith(('Device:R', 'Device:C', 'Device:D', 'Device:L')) and vertical:
                d_ref, d_val = (2.54, -1.27), (2.54, 1.27)
            elif lib_id.startswith(('Device:R', 'Device:C', 'Device:D', 'Device:L')):
                d_ref, d_val = (0, -3.81), (0, 3.81)
            else:
                d_ref, d_val = (0, -8.89), (0, 8.89)
            ref_at = ref_at or (at[0] + d_ref[0], at[1] + d_ref[1])
            val_at = val_at or (at[0] + d_val[0], at[1] + d_val[1])
        left = lib_id.startswith(('Device:R', 'Device:C', 'Device:D')) and int(rot) % 180 == 0
        just = 'right' if int(rot) % 360 == 180 else 'left'   # KiCad invierte la justificacion a 180 grados

        fang = 90 if int(rot) % 180 == 90 else 0   # KiCad gira el texto con el simbolo

        def prop(name, val, pos, hide=False, just_left=False):
            eff = ['effects', ['font', ['size', 1.27, 1.27]]]
            if just_left:
                eff.append(['justify', just])
            p = ['property', Q(name), Q(val), ['at', _r(pos[0]), _r(pos[1]), fang]]
            if hide:
                p.append(['hide', 'yes'])
            p += [['show_name', 'no'], ['do_not_autoplace', 'no'], eff]
            return p

        e = ['symbol', ['lib_id', Q(lib_id)], ['at', at[0], at[1], int(rot)]]
        if mirror:
            e.append(['mirror', mirror])
        e += [['unit', unit], ['body_style', 1], ['exclude_from_sim', 'no'],
              ['in_bom', 'yes' if in_bom and not is_power else 'no'],
              ['on_board', 'yes' if on_board and not is_power else 'no'],
              ['in_pos_files', 'yes' if on_board and not is_power else 'no'], ['dnp', 'no'],
              ['uuid', _uid(f'{self.project}/sym/{ref}/{unit}')]]
        e.append(prop('Reference', ref, ref_at, hide=is_power, just_left=left))
        e.append(prop('Value', value, val_at, hide=hide_value, just_left=left))
        e.append(prop('Footprint', footprint, at, hide=True))
        e.append(prop('Datasheet', datasheet, at, hide=True))
        e.append(prop('Description', description, at, hide=True))
        for k, v in (fields or {}).items():
            shown = show_fields and k in show_fields
            e.append(prop(k, v, show_fields[k] if shown else at, hide=not shown, just_left=True))
        allpins = set()
        for u in (unit, 0):
            allpins |= set(pins.get(u, {}).keys())
        for n in sorted(allpins, key=lambda s: (len(s), s)):
            e.append(['pin', Q(n), ['uuid', _uid()]])
        path = ['path', Q('/' + self.root), ['reference', Q(ref)], ['unit', unit]]
        # variantes de diseno (KiCad 10): (variant (name "G") (field (name "Value") (value "47n")))
        for vname, vfields in (variants or {}).items():
            v = ['variant', ['name', Q(vname)]]
            for fk, fv in vfields.items():
                v.append(['field', ['name', Q(fk)], ['value', Q(fv)]])
            path.append(v)
        e.append(['instances', ['project', Q(self.project), path]])
        self.items.append(e)
        self.insts.append(inst)
        for n in allpins:
            self.points.append(inst[n])
        return inst

    def power(self, name, pt, rot=0, lib='power'):
        """Simbolo de alimentacion con su pin en pt; el valor va donde lo pone la libreria."""
        self._pwr += 1
        ref = f"#PWR{self._pwr:03d}"
        sym = self._lib(f"{lib}:{name}")
        vp = next(p for p in findall(sym, 'property') if p[1] == 'Value')
        at = find(vp, 'at')
        dx, dy = xform(float(at[1]), float(at[2]), rot, None)
        self.add(f"{lib}:{name}", ref, name, at=pt, rot=rot, val_at=(pt[0] + dx, pt[1] + dy), ref_at=pt)

    def flag(self, pt, rot=0):
        self._flg += 1
        self.add("power:PWR_FLAG", f"#FLG{self._flg:02d}", "PWR_FLAG", at=pt, rot=rot,
                 val_at=(pt[0], pt[1] - 3.81), ref_at=pt, hide_value=True)

    # ------------------------------------------------------------------ cableado
    def wire(self, *pts):
        pts = [(_r(p[0]), _r(p[1])) for p in pts]
        for a, b in zip(pts, pts[1:]):
            if a != b:
                self.wires.append((a, b))

    def lwire(self, a, b, first='h'):
        """Cable en L de a hacia b (primero horizontal u opcionalmente vertical)."""
        if a[0] == b[0] or a[1] == b[1]:
            self.wire(a, b)
        elif first == 'h':
            self.wire(a, (b[0], a[1]), b)
        else:
            self.wire(a, (a[0], b[1]), b)

    def label(self, pt, name, ang=0, size=1.27):
        just = {0: ['justify', 'left', 'bottom'], 180: ['justify', 'right', 'bottom'],
                90: ['justify', 'left', 'bottom'], 270: ['justify', 'right', 'bottom']}[ang]
        self.items.append(['label', Q(name), ['at', _r(pt[0]), _r(pt[1]), ang],
                           ['fields_autoplaced', 'yes'],
                           ['effects', ['font', ['size', size, size]], just], ['uuid', _uid()]])

    def stub_label(self, inst, pin, name, length=2.54):
        """Tramo corto desde el pin hacia afuera y etiqueta local al final."""
        p = inst[pin]
        dx, dy = inst.pin_dir(pin)
        q = (p[0] + dx * length, p[1] + dy * length)
        self.wire(p, q)
        ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(dx, dy)]
        self.label(q, name, ang)
        return q

    def stub_power(self, inst, pin, name, length=2.54):
        p = inst[pin]
        dx, dy = inst.pin_dir(pin)
        q = (p[0] + dx * length, p[1] + dy * length)
        self.wire(p, q)
        up = not (name in ('GND',) or name.startswith('-'))
        if dx == 0:
            self.power(name, q, 0 if (dy < 0) == up else 180)
        else:
            self.power(name, q, 0)
            # para pines horizontales se agrega un codo hacia arriba/abajo
        return q

    def no_connect(self, pt):
        self.items.append(['no_connect', ['at', _r(pt[0]), _r(pt[1])], ['uuid', _uid()]])

    def text(self, s, pt, size=1.27, bold=False, color=None):
        font = ['font', ['size', size, size]]
        if bold:
            font.append(['bold', 'yes'])
        if color:
            font.append(['color', *color])
        self.items.append(['text', Q(s), ['exclude_from_sim', 'no'], ['at', _r(pt[0]), _r(pt[1]), 0],
                           ['effects', font, ['justify', 'left', 'bottom']], ['uuid', _uid()]])

    def box(self, p1, p2, title=None):
        if self.frames:
            self.items.append(['rectangle', ['start', _r(p1[0]), _r(p1[1])], ['end', _r(p2[0]), _r(p2[1])],
                               ['stroke', ['width', 0.254], ['type', 'dash']], ['fill', ['type', 'none']],
                               ['uuid', _uid()]])
        if title:
            self.text(title, (p1[0] + 1.27, p1[1] + 3.3), size=2.0, bold=True, color=self.TITLE_COLOR)

    def glabel(self, pt, name, ang=0, shape='input'):
        """Etiqueta global (terminal con punta, como los de Proteus)."""
        just = 'right' if ang in (180, 270) else 'left'
        self.items.append(['global_label', Q(name), ['shape', shape], ['at', _r(pt[0]), _r(pt[1]), ang],
                           ['fields_autoplaced', 'yes'],
                           ['effects', ['font', ['size', 1.27, 1.27]], ['justify', just]], ['uuid', _uid()],
                           ['property', Q('Intersheetrefs'), Q('${INTERSHEET_REFS}'),
                            ['at', _r(pt[0]), _r(pt[1]), 0],
                            ['effects', ['font', ['size', 1.27, 1.27]], ['justify', just], ['hide', 'yes']]]])

    def stub_glabel(self, inst, pin, name, shape='input', length=2.54):
        p = inst[pin]
        dx, dy = inst.pin_dir(pin)
        q = (p[0] + dx * length, p[1] + dy * length)
        self.wire(p, q)
        ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(dx, dy)]
        self.glabel(q, name, ang, shape)
        return q

    def image(self, pt, png, scale=1.0):
        """Imagen PNG incrustada (p. ej. el panel de barrido AC). pt es el centro."""
        import base64
        b64 = base64.b64encode(png).decode('ascii')
        chunks = [Q(b64[i:i + 76]) for i in range(0, len(b64), 76)]
        self.items.append(['image', ['at', _r(pt[0]), _r(pt[1])], ['scale', scale], ['uuid', _uid()],
                           ['data'] + chunks])

    # ------------------------------------------------------------------ salida
    def _junctions(self):
        segs = self.wires
        ends = {}
        for a, b in segs:
            ends[a] = ends.get(a, 0) + 1
            ends[b] = ends.get(b, 0) + 1
        for p in self.points:
            if p in ends:
                ends[p] += 1
        js = []
        for p, n in ends.items():
            inner = 0
            for a, b in segs:
                if p in (a, b):
                    continue
                if a[0] == b[0] == p[0] and min(a[1], b[1]) < p[1] < max(a[1], b[1]):
                    inner += 2
                elif a[1] == b[1] == p[1] and min(a[0], b[0]) < p[0] < max(a[0], b[0]):
                    inner += 2
            if n + inner >= 3:
                js.append(p)
        return js

    def save(self, path):
        body = ['kicad_sch', ['version', '20260101'], ['generator', Q('eeschema')],
                ['generator_version', Q('10.0')], ['uuid', Q(self.root)], ['paper', Q(self.paper)],
                self.title_block, ['lib_symbols'] + list(self.lib_symbols.values())]
        for p in self._junctions():
            body.append(['junction', ['at', p[0], p[1]], ['diameter', 0], ['color', 0, 0, 0, 0],
                         ['uuid', _uid()]])
        for a, b in self.wires:
            body.append(['wire', ['pts', ['xy', a[0], a[1]], ['xy', b[0], b[1]]],
                         ['stroke', ['width', 0.2], ['type', 'solid'], ['color', *self.WIRE_COLOR]],
                         ['uuid', _uid()]])
        body += self.items
        body += [['sheet_instances', ['path', Q('/'), ['page', Q('1')]]], ['embedded_fonts', 'no']]
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(dump(body) + '\n')
