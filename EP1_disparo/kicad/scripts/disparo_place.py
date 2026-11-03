# Colocacion de la TARJETA DE DISPARO EP1 (140 x 100 mm, 2 capas).
# Zonas:  x < 91 mm  = lado NO aislado (fuente, crowbar, cruce por cero, Nano, driver, conectores de panel)
#         91-99 mm   = barrera de aislamiento (solo los PC817 la cruzan; ranura fresada bajo cada uno)
#         x > 99 mm  = lado AISLADO (salidas P1-P4 y COM_AIS hacia el Mawdsley's)
import math

import numpy as np
import pcbnew

from common import COMPANY, DATE, REV

W, H = 140.0, 100.0
XO = 95.0                      # eje de la barrera (centro de los optoacopladores)
X_NISO, X_ISO = 91.0, 99.0     # limites para el ruteador
CH_Y = [40.0, 54.0, 68.0, 82.0]   # filas de los canales 1..4
Y_TXT_BARRERA = 26.0            # centro del rotulo AISLAMIENTO sobre la barrera
ANCHO_RANURA = 1.5             # ranura fresada bajo cada PC817 (1,0 mm es el minimo tipico de fresado)
# Taladros ajustados a las piezas compradas (Rev 1.1, 2026-10-09). El pad de cobre no cambia.
#  J1, J2: bornera DORABO DB128V-5.08 (LCSC C2915639 / C2927513): pin de 0,80 x 1,00 mm (diagonal
#          1,28 mm) y agujero recomendado de 1,60 mm. La huella MKDS traia 1,3 mm: no entraba.
#  U1: L7805CV de ST, TO-220: pata de hasta 0,88 x 0,70 mm (diagonal 1,12 mm). Con 1,1 mm y la
#      tolerancia de JLCPCB (+-0,08 mm) no entraba en el peor caso.
TALADROS = {'J1': 1.6, 'J2': 1.6, 'U1': 1.2}
# Cableado al panel del Mawdsley's (Practicas 1 y 2 del laboratorio, Fig. 5 y Fig. 2): cada Gx es un
# grupo de 3 bornes y las practicas usan el gris de la izquierda; COMMON es el borne central del
# hexagono P. P1+P4 disparan con S1 > S0 (TH1 y TH6), P2+P3 con S0 > S1 (TH3 y TH4).
LEYENDA = ["AL MAWDSLEY'S:", 'P1->G1   P2->G3', 'P3->G4   P4->G6', 'COM->COMMON (centro de P)',
           'Quitar los puentes P->G']
ROUTE_GND = True               # arbol de GND ruteado al final (respaldo de los planos)
HOLES = [(4, 4), (136, 4), (4, 96), (136, 96)]
R_HOLE_KEEP = 3.5              # sin cobre en 7 mm de diametro: la cabeza del M3 (5,5 mm) no toca ningun plano;
                               # asi un chasis metalico no puentea COM_AIS (H2, H4) con GND (H1, H3)

ISO_NETS = set()               # se llena en setup_router: redes con todos sus pads a la derecha de la barrera
POWER_NETS = {'VBUS', 'AC1', 'AC1F', 'AC2'}
RAIL_NETS = {'+5V', '+5V_MCU', '+5V_PULSOS'}
CLASSES = {'Default': (0.3, 0.2), 'POWER': (0.8, 0.3), 'RAIL': (0.5, 0.25), 'ISO': (0.5, 0.3)}


def net_class(n):
    k = n.lstrip('/')
    if k in POWER_NETS:
        return 'POWER'
    if k in RAIL_NETS:
        return 'RAIL'
    if n in ISO_NETS:
        return 'ISO'
    return 'Default'


def netname(b, name):
    return name if name in b.netinfo else '/' + name


PLACE = {
    # --- mecanica
    'H1': ('at', (4, 4), 0), 'H2': ('at', (136, 4), 0), 'H3': ('at', (4, 96), 0), 'H4': ('at', (136, 96), 0),
    # --- A. entrada AC y puente (arriba a la izquierda)
    'J1': ('dir', '1', (6, 12), '2', (0, 1)),            # entrada de cables hacia el borde izquierdo
    'F1': ('2p', (13, 23), (18.24, 23)),
    'D1': ('2p', (33, 5.5), (22.84, 5.5)),               # K (VBUS) a la derecha
    'D2': ('2p', (33, 9.5), (22.84, 9.5)),
    'D3': ('2p', (22.84, 16), (33, 16)),                 # K (AC1F) a la izquierda, A (GND) a la derecha
    'D4': ('2p', (22.84, 20), (33, 20)),
    'C2': ('2p', (24, 27), (29, 27)),
    # --- B. filtro y regulador
    'C1': ('2p', (40, 16), (45, 16)),                  # bajado 2 mm: el cuerpo de 12,5 mm no invade el disipador
    'D5': ('2p', (36, 26), (51.24, 26)),
    'U1': ('dir', '1', (53, 15), '2', (1, 0)),           # lengueta hacia arriba: disipador en y 1-11
    'D6': ('2p', (51, 20), (61.16, 20)),
    'C3': ('2p', (63, 14), (65, 14)),
    'C4': ('2p', (56, 24), (61, 24)),
    'TP1': ('at', (38, 31.5), 0), 'TP2': ('at', (64, 29), 0), 'TP3': ('at', (44, 31.5), 0),
    # --- C. crowbar de 5 V
    'R4': ('2p', (68, 4), (78.16, 4)),
    'R5': ('2p', (78.16, 8), (68, 8)),
    'C6': ('2p', (81, 8), (86, 8)),
    'U9': ('dir', '1', (81, 4), '2', (1, 0)),
    'R6': ('2p', (68, 12), (78.16, 12)),
    'R7': ('2p', (68, 16), (78.16, 16)),
    'R8': ('2p', (68, 20), (78.16, 20)),
    'Q2': ('dir', '1', (81, 14), '2', (1, 0)),
    'R9': ('2p', (68, 24), (78.16, 24)),
    'R10': ('2p', (78.16, 28), (68, 28)),
    'Q1': ('dir', '1', (81, 21), '2', (1, 0)),
    'R1': ('2p', (67, 32), (77.16, 32)),
    'LED1': ('2p', (80, 32), (82.54, 32)),
    # --- D. cruce por cero
    'U2': ('dir', '1', (20, 40), '2', (0, 1)),
    'R11': ('2p', (3, 38), (13.16, 38)),
    'R13': ('2p', (3, 42), (13.16, 42)),
    'R12': ('2p', (3, 46), (13.16, 46)),
    'R14': ('2p', (3, 50), (13.16, 50)),
    'C7': ('2p', (3, 54), (8, 54)),
    'C8': ('2p', (11, 54), (16, 54)),
    'D8': ('2p', (31.5, 40), (39.12, 40)),
    'D9': ('2p', (31.5, 43), (39.12, 43)),
    'D10': ('2p', (31.5, 46), (39.12, 46)),
    'D11': ('2p', (31.5, 49), (39.12, 49)),
    'R15': ('2p', (18, 53), (28.16, 53)),
    'R16': ('2p', (18, 57), (28.16, 57)),
    'R17': ('2p', (31.5, 53), (41.66, 53)),
    'C9': ('2p', (31.5, 57), (36.5, 57)),
    'TP4': ('at', (40, 57.5), 0),
    # --- F. Arduino Nano (USB contra el borde izquierdo)
    'U3': ('dir', '1', (43.06, 64), '2', (-1, 0)),
    # --- E. driver
    'U4': ('dir', '1', (66, 40), '2', (0, 1)),
    'R23': ('2p', (50, 38), (60.16, 38)),
    'LED2': ('2p', (51, 42), (53.54, 42)),
    'R24': ('2p', (50, 46), (60.16, 46)),
    'R25': ('2p', (50, 50), (60.16, 50)),
    'C13': ('2p', (78, 45.5), (80, 45.5)),
    'C14': ('2p', (83.5, 45.5), (88.5, 45.5)),
    'TP5': ('at', (51, 54), 0), 'TP6': ('at', (55, 54), 0), 'TP7': ('at', (59, 54), 0), 'TP8': ('at', (63, 55), 0),
    # --- G. conectores de panel y ajustes (borde inferior)
    'J3': ('dir', '1', (10, 95.5), '2', (1, 0)),
    'J5': ('dir', '1', (20, 95.5), '2', (1, 0)),
    'J8': ('dir', '1', (32, 95.5), '2', (1, 0)),
    'J4': ('dir', '1', (44, 95.5), '2', (1, 0)),
    'J6': ('dir', '1', (52, 93), '2', (0, 1)),
    'J7': ('dir', '1', (56, 93), '2', (0, 1)),
    'RV1': ('dir', '1', (68, 95), '2', (-1, 0)),
    'LED3': ('2p', (75, 96), (77.54, 96)),
    'LED4': ('2p', (81, 96), (83.54, 96)),
    'R18': ('2p', (74, 91), (84.16, 91)),
    'R19': ('2p', (74, 87), (84.16, 87)),
    'R2': ('2p', (50, 70), (60.16, 70)),
    'R3': ('2p', (50, 74), (60.16, 74)),
    'C5': ('2p', (50, 78), (55, 78)),
    'R20': ('2p', (50, 82), (60.16, 82)),
    'C11': ('2p', (50, 86), (55, 86)),
    'C12': ('2p', (58, 86), (63, 86)),
    'C10': ('2p', (65.5, 86), (70.5, 86)),
    'R21': ('2p', (64, 70), (74.16, 70)),
    'R22': ('2p', (64, 74), (74.16, 74)),
    'D7': ('2p', (64, 78), (74.16, 78)),
}

# canales 1..4: resistencia del LED, optoacoplador y etapa de salida aislada
for n, y in enumerate(CH_Y):
    k = n + 1
    PLACE[f'R{26 + n}'] = ('2p', (78, y - 3.5), (88.16, y - 3.5))
    PLACE[f'U{5 + n}'] = ('dir', '1', (XO - 3.81, y - 1.27), '2', (0, 1))
    PLACE[f'D{12 + n}'] = ('2p', (101.5, y - 1.27), (109.12, y - 1.27))
    PLACE[f'D{16 + n}'] = ('2p', (101.5, y + 5.2), (114.2, y + 5.2))
    PLACE[f'C{15 + n}'] = ('2p', (111.5, y - 1.27), (116.5, y - 1.27))
    xr = 120.0 if n % 2 == 0 else 124.0
    PLACE[f'R{30 + n}'] = ('2p', (xr, y - 3), (xr, y + 9.7))
PLACE['J2'] = ('dir', '1', (134, 78), '2', (0, -1))   # 1 COM abajo ... 5 P1 arriba; cables hacia el borde derecho
PLACE['TP9'] = ('at', (133, 90), 0)


# ------------------------------------------------------------------ ruteo con barrera
def iso_nets(b):
    out = set()
    for name, nodes in b.nets.items():
        xs = [b.pad_xy(ref, pin)[0] for ref, pin in nodes]
        if xs and min(xs) > XO:
            out.add(name)
    return out


def setup_router(r):
    ISO_NETS.clear()
    ISO_NETS.update(iso_nets(r.b))
    for nid in list(r.cls_of):
        r.cls_of[nid] = net_class(r.names[nid - 1])
    print('redes aisladas:', sorted(ISO_NETS))
    agujeros = np.zeros_like(r.X, dtype=bool)
    for hx, hy in HOLES:
        agujeros |= (r.X - hx) ** 2 + (r.Y - hy) ** 2 <= (R_HOLE_KEEP + 0.3) ** 2
    r.set_keepout([n for n in r.names if n not in ISO_NETS], (r.X > X_NISO) | agujeros)
    r.set_keepout([n for n in r.names if n in ISO_NETS], (r.X < X_ISO) | agujeros)


def _poly_zone(b, net, layer, pts, clearance=0.3, priority=0):
    z = pcbnew.ZONE(b.board)
    z.SetLayer(layer)
    z.SetNet(b.netinfo[net])
    z.SetLocalClearance(pcbnew.FromMM(clearance))
    z.SetMinThickness(pcbnew.FromMM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(pcbnew.FromMM(0.5))
    z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.5))
    z.SetAssignedPriority(priority)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(pcbnew.FromMM(b.ox + x), pcbnew.FromMM(b.oy + y))
    b.board.Add(z)
    return z


def zones(b):
    m = 0.5
    niso = [(m, m), (X_NISO - 0.5, m), (X_NISO - 0.5, H - m), (m, H - m)]
    _poly_zone(b, 'GND', pcbnew.B_Cu, niso)
    _poly_zone(b, 'GND', pcbnew.F_Cu, niso)
    iso = [(X_ISO + 0.5, m), (W - m, m), (W - m, H - m), (X_ISO + 0.5, H - m)]   # 9 mm al plano de GND
    # el pad 3 (emisor, COM_AIS) de cada PC817 queda en el borde del plano: se une por pista, no por el
    # relleno, para no dejar cuellos de cobre mas angostos que el minimo de conexion
    for n in range(4):
        b.pad(f'U{5 + n}', '3').SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_NONE)
    _poly_zone(b, netname(b, 'COM_AIS'), pcbnew.B_Cu, iso)
    # franja de barrera: sin pistas, vias ni rellenos (los pads de los PC817 se permiten)
    ra = pcbnew.ZONE(b.board)
    ra.SetIsRuleArea(True)
    ra.SetLayerSet(pcbnew.LSET.AllCuMask())
    ra.SetDoNotAllowTracks(True)
    ra.SetDoNotAllowVias(True)
    ra.SetDoNotAllowZoneFills(True)
    ra.SetDoNotAllowPads(False)
    ra.SetDoNotAllowFootprints(False)
    ol = ra.Outline()
    ol.NewOutline()
    for x, y in [(XO - 3.0, 0.0), (XO + 3.0, 0.0), (XO + 3.0, H), (XO - 3.0, H)]:
        ol.Append(pcbnew.FromMM(b.ox + x), pcbnew.FromMM(b.oy + y))
    ra.SetZoneName('BARRERA_AISLAMIENTO')
    b.board.Add(ra)
    # alrededor de cada agujero de montaje: sin cobre de ninguna red
    for k, (hx, hy) in enumerate(HOLES):
        rh = pcbnew.ZONE(b.board)
        rh.SetIsRuleArea(True)
        rh.SetLayerSet(pcbnew.LSET.AllCuMask())
        rh.SetDoNotAllowTracks(True)
        rh.SetDoNotAllowVias(True)
        rh.SetDoNotAllowZoneFills(True)
        rh.SetDoNotAllowPads(False)
        rh.SetDoNotAllowFootprints(False)
        ol = rh.Outline()
        ol.NewOutline()
        for i in range(32):
            a = 2 * math.pi * i / 32
            ol.Append(pcbnew.FromMM(b.ox + hx + R_HOLE_KEEP * math.cos(a)),
                      pcbnew.FromMM(b.oy + hy + R_HOLE_KEEP * math.sin(a)))
        rh.SetZoneName(f'SIN_COBRE_H{k + 1}')
        b.board.Add(rh)


def _slot(b, cx, y0, y1, w=1.0):
    """Ranura fresada (Edge.Cuts interior) de ancho w entre y0 e y1."""
    r = w / 2
    for x in (cx - r, cx + r):
        s = pcbnew.PCB_SHAPE(b.board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(b.P(x, y0 + r))
        s.SetEnd(b.P(x, y1 - r))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(pcbnew.FromMM(0.1))
        b.board.Add(s)
    for yc, a0 in ((y0 + r, 180), (y1 - r, 0)):
        s = pcbnew.PCB_SHAPE(b.board)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetCenter(b.P(cx, yc))
        s.SetStart(b.P(cx + r * math.cos(math.radians(a0)), yc + r * math.sin(math.radians(a0))))
        s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(180, pcbnew.DEGREES_T), True)
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(pcbnew.FromMM(0.1))
        b.board.Add(s)


def ajustar_taladros(b):
    for ref, d in TALADROS.items():
        for p in b.fps[ref].Pads():
            p.SetDrillSize(pcbnew.VECTOR2I(pcbnew.FromMM(d), pcbnew.FromMM(d)))


def rotulos_revision(b):
    """Cajetin de la placa y leyenda de cableado (lado aislado, sobre el plano COM_AIS de B.Cu)."""
    tb = b.board.GetTitleBlock()
    tb.SetTitle("EP1 - Tarjeta de disparo SCR (Mawdsley's)")
    tb.SetRevision(REV)
    tb.SetDate(DATE)
    tb.SetCompany(COMPANY)
    b.board.SetTitleBlock(tb)
    for i, s in enumerate(LEYENDA):
        b.text(s, (101.5, 4.0 + 2.3 * i), size=1.0, bold=(i == 0), justify='left')


def art(b):
    ajustar_taladros(b)
    rotulos_revision(b)
    for y in CH_Y:
        _slot(b, XO, y - 1.27 - 2.2, y + 1.27 + 2.2, w=ANCHO_RANURA)
    # linea de barrera en serigrafia (a trazos) fuera de los optoacopladores
    y = 1.5
    while y < H - 1.5:
        libre_texto = y + 2.0 < Y_TXT_BARRERA - 7.0 or y > Y_TXT_BARRERA + 7.0
        if libre_texto and not any(abs(y + 1.0 - c) < 5.2 for c in CH_Y):
            b.line((XO, y), (XO, y + 2.0), w=0.25)
        y += 3.5
    b.text('AISLAMIENTO', (XO, Y_TXT_BARRERA), size=1.2, rot=90, bold=True)
    b.text('LADO AISLADO (COMMON MAWDSLEY\'S)', (118, 27.5), size=1.1, bold=True)
    b.text('NO TOCAR CON EL EQUIPO ENERGIZADO', (118, 30), size=0.9)
    b.text('EP1 DISPARO SCR - MAWDSLEY\'S', (45, 34.5), size=1.4, bold=True)
    b.text(f'ESPOL FIEC - Rev {REV} - 2026', (62, 63.5), size=1.0)
    # JLCPCB imprime su numero de pedido donde encuentra este texto (opcion 'Specify a location'):
    # en la cara inferior, lejos de los rotulos de montaje
    b.text('JLCJLCJLCJLC', (62, 63.5), size=1.0, layer=pcbnew.B_SilkS)
    b.text('13 VAC', (6, 6.8), size=1.0, bold=True)
    b.text('SIN 120 V EN ESTA PLACA', (18, 31.5), size=1.0)
    b.rect((47.5, 1.0), (63.5, 11.0), w=0.15)
    b.text('DISIPADOR', (55.5, 6), size=1.0)
    for lbl, x in (('P1', 57.68), ('P2', 62.76), ('P3', 67.84), ('P4', 72.92), ('COM', 78.0)):
        b.text(lbl, (128.0, x), size=1.0, bold=True, justify='right')
    # las marcas 'K' de los BAT85 (paso de 3 mm) caen sobre el pad vecino: la banda de serigrafia basta
    for ref in ('D8', 'D9', 'D10', 'D11'):
        for it in b.fps[ref].GraphicalItems():
            if isinstance(it, pcbnew.PCB_TEXT) and it.GetText() == 'K':
                it.SetLayer(pcbnew.F_Fab)
    for lbl, at in (('POT', (12.54, 91.2)), ('OLED', (23.81, 91.2)), ('EXP', (35.81, 91.2)), ('ARMADO', (45.27, 91.2)),
                    ('POL', (52, 90.3)), ('TEST', (56, 90.3)), ('DELTA', (65.46, 91.2)), ('SYNC', (76.27, 98.8)),
                    ('FALLA', (82.27, 98.8)), ('USB', (3.5, 71.5))):
        b.text(lbl, at, size=0.9)
