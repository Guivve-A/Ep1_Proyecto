# Esquematico de la TARJETA DE DISPARO EP1 (rectificador monofasico totalmente controlado, Mawdsley's).
# Bloques: 1 entrada AC y fuente | 2 crowbar de 5 V | 3 cruce por cero | 4 microcontrolador |
#          5 armado | 6 driver ULN2003 + optoacopladores | 7 salidas aisladas P1..P4.
# Cada conexion se registra en EXP (netlist esperado) y check.py lo compara con el netlist de kicad-cli.
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from kisch import Sch, _uid  # noqa: E402
from common import FP, SPEC, ROOT, DATE, REV, COMPANY, AUTHORS  # noqa: E402

PRJ = 'disparo'
s = None
EXP = {}
POWER = ('GND', '+5V')


def reg(net, *pins):
    EXP.setdefault(net, set()).update(pins)


def part(lib, ref, val, fp, at, rot=0, spec=None, nets=None, mirror=None, unit=1, **kw):
    f = {'Especificacion': SPEC[spec]} if spec else None
    i = s.add(lib, ref, val, fp, at, rot, mirror=mirror, unit=unit, fields=f, **kw)
    for pin, net in (nets or {}).items():
        pin = str(pin)
        if net is None:
            s.no_connect(i[pin])
        elif net in POWER:
            s.stub_power(i, pin, net)
            reg(net, f'{ref}.{pin}')
        else:
            s.stub_label(i, pin, net)
            reg(net, f'{ref}.{pin}')
    return i


def dashed(pts, width=0.35):
    s.items.append(['polyline', ['pts'] + [['xy', round(x, 2), round(y, 2)] for x, y in pts],
                    ['stroke', ['width', width], ['type', 'dash'], ['color', 150, 0, 0, 1]],
                    ['fill', ['type', 'none']], ['uuid', _uid()]])


def rail(y, xs, net):
    """Riel horizontal con un extremo en cada toma (KiCad solo conecta en extremos)."""
    xs = sorted(set(xs))
    s.wire(*[(x, y) for x in xs])


def build():
    global s
    EXP.clear()
    s = Sch(PRJ, "EP1 - Tarjeta de disparo SCR (Mawdsley's)", REV, DATE, COMPANY,
            comments=[AUTHORS, "P1-P4: colector abierto a las entradas G del Mawdsley's",
                      'Transformador 220/24 V con primario a 120 V (~13 VAC)',
                      'Prototipo educativo, no certificado. Ver manual.'])

    # ======================================================= 1. ENTRADA AC Y FUENTE
    s.box((12.7, 20.32), (165.1, 96.52), '1. ENTRADA AC (13 VAC) Y FUENTE 5 V')
    J1 = part('Connector:Screw_Terminal_01x02', 'J1', 'AC 13V', FP['SCREW2'], (22.86, 45.72), mirror='y', spec='SCREW',
              ref_at=(20.32, 40.64), val_at=(17.78, 52.07))
    F1 = part('Device:Polyfuse', 'F1', 'RXEF050', FP['PTC'], (40.64, 45.72), rot=90, spec='PTC',
              ref_at=(40.64, 41.91), val_at=(40.64, 49.53))
    s.wire(J1[1], F1[1]); reg('AC1', 'J1.1', 'F1.1')
    s.label((31.75, 45.72), 'AC1')
    s.stub_label(J1, '2', 'AC2'); reg('AC2', 'J1.2')
    D1 = part('Diode:1N4007', 'D1', '1N4007', FP['D41'], (55.88, 38.1), rot=270, spec='RECT',
              ref_at=(52.07, 36.83), val_at=(47.0, 39.37))
    D3 = part('Diode:1N4007', 'D3', '1N4007', FP['D41'], (55.88, 53.34), rot=270, spec='RECT',
              ref_at=(52.07, 52.07), val_at=(47.0, 54.61))
    D2 = part('Diode:1N4007', 'D2', '1N4007', FP['D41'], (68.58, 38.1), rot=270, spec='RECT',
              ref_at=(71.12, 36.83), val_at=(71.12, 39.37))
    D4 = part('Diode:1N4007', 'D4', '1N4007', FP['D41'], (68.58, 53.34), rot=270, spec='RECT',
              ref_at=(71.12, 52.07), val_at=(71.12, 54.61))
    s.wire(F1[2], (55.88, 45.72))
    s.wire(D1[2], (55.88, 45.72), D3[1])
    reg('AC1F', 'F1.2', 'D1.2', 'D3.1')
    s.label((48.26, 45.72), 'AC1F')
    s.wire(D2[2], (68.58, 45.72), D4[1])
    s.wire((68.58, 45.72), (63.5, 45.72))
    s.label((63.5, 45.72), 'AC2', ang=180)
    reg('AC2', 'D2.2', 'D4.1')
    C1 = part('Device:C_Polarized', 'C1', '1000u', FP['CP13'], (81.28, 45.72), spec='E50',
              ref_at=(83.82, 43.18), val_at=(83.82, 48.26))
    C2 = part('Device:C', 'C2', '100n', FP['CC'], (91.44, 45.72), spec='X7R', ref_at=(93.98, 43.18), val_at=(93.98, 48.26))
    D5 = part('Diode:1.5KExxA', 'D5', '1.5KE30A', FP['DO201'], (101.6, 45.72), rot=270, spec='TVS',
              ref_at=(104.14, 43.18), val_at=(104.14, 48.26))
    U1 = part('Regulator_Linear:L7805', 'U1', 'L7805', FP['TO220'], (124.46, 34.29), spec='REG',
              ref_at=(124.46, 27.94), val_at=(124.46, 45.72))
    D6 = part('Diode:1N4007', 'D6', '1N4007', FP['D41'], (124.46, 24.13), rot=0, spec='RECT',
              ref_at=(124.46, 21.59), val_at=(116.84, 21.59))
    C3 = part('Device:C_Polarized', 'C3', '10u 25V', FP['CP5'], (139.7, 45.72), spec='E25',
              ref_at=(142.24, 43.18), val_at=(142.24, 48.26))
    C4 = part('Device:C', 'C4', '100n', FP['CC'], (149.86, 45.72), spec='X7R', ref_at=(152.4, 43.18), val_at=(152.4, 48.26))
    R1 = part('Device:R', 'R1', '1k', FP['R'], (160.02, 41.91), spec='R5', ref_at=(162.56, 40.64), val_at=(162.56, 43.18))
    LED1 = part('Device:LED', 'LED1', 'VERDE', FP['LED3'], (160.02, 52.07), rot=90, spec='LED',
                ref_at=(163.83, 50.8), val_at=(163.83, 53.34))
    TP1 = part('Connector:TestPoint', 'TP1', 'VBUS', FP['TP'], (109.22, 34.29), spec='TP', ref_at=(111.76, 29.21), val_at=(111.76, 31.75))
    TP2 = part('Connector:TestPoint', 'TP2', '+5V', FP['TP'], (154.94, 34.29), spec='TP', ref_at=(157.48, 29.21), val_at=(157.48, 31.75))
    TP3 = part('Connector:TestPoint', 'TP3', 'GND', FP['TP'], (114.3, 60.96), rot=180, spec='TP', ref_at=(116.84, 63.5), val_at=(116.84, 66.04))
    # riel VBUS (y 34,29) y GND (y 60,96)
    yb, yg = 34.29, 60.96
    rail(yb, [55.88, 68.58, 81.28, 91.44, 101.6, 109.22, 116.84], 'VBUS')
    s.wire(D1[1], (55.88, yb)); s.wire(D2[1], (68.58, yb))
    s.wire(C1[1], (81.28, yb)); s.wire(C2[1], (91.44, yb)); s.wire(D5[1], (101.6, yb))
    reg('VBUS', 'D1.1', 'D2.1', 'C1.1', 'C2.1', 'D5.1', 'TP1.1', 'U1.1', 'D6.1')
    s.wire(D6[1], (116.84, 24.13), (116.84, yb))
    s.label((88.9, yb), 'VBUS')
    rail(yb, [132.08, 139.7, 149.86, 154.94, 160.02], '+5V')
    s.wire(D6[2], (132.08, 24.13), (132.08, yb))
    s.wire(C3[1], (139.7, yb)); s.wire(C4[1], (149.86, yb)); s.wire(R1[1], (160.02, yb))
    s.power('+5V', (160.02, yb))
    reg('+5V', 'U1.3', 'D6.2', 'C3.1', 'C4.1', 'R1.1', 'TP2.1')
    s.wire(R1[2], LED1[2]); reg('N_LED1', 'R1.2', 'LED1.2')
    rail(yg, [55.88, 68.58, 81.28, 91.44, 101.6, 114.3, 124.46, 139.7, 149.86, 160.02], 'GND')
    s.wire(D3[2], (55.88, yg)); s.wire(D4[2], (68.58, yg)); s.wire(C1[2], (81.28, yg)); s.wire(C2[2], (91.44, yg))
    s.wire(D5[2], (101.6, yg)); s.wire(U1[2], (124.46, yg)); s.wire(C3[2], (139.7, yg)); s.wire(C4[2], (149.86, yg))
    s.wire(LED1[1], (160.02, yg))
    s.power('GND', (55.88, yg))
    reg('GND', 'D3.2', 'D4.2', 'C1.2', 'C2.2', 'D5.2', 'U1.2', 'C3.2', 'C4.2', 'LED1.1', 'TP3.1')
    s.flag((91.44, yb))            # VBUS lo entrega el puente de diodos (pasivo)
    s.flag((68.58, yg), rot=180)
    s.text('Primario 120 V FUERA de la placa: IEC con fusible T200mA + interruptor + tierra', (15.24, 72.39), size=1.27)
    s.text('Transformador 220/24 V 500 mA con primario a 120 V -> ~13 VAC (9-18 VAC admitidos)', (15.24, 76.2), size=1.27)
    s.text('F1 + D5: si se conecta el primario a 220 V (Vbus > 31 V) D5 conduce y F1 se abre', (15.24, 80.01), size=1.27)
    s.text('U1 con disipador <= 21 K/W: Pmax 1,9 W, Tj max 95 C (calculos.py)', (15.24, 83.82), size=1.27)

    # ======================================================= 2. CROWBAR 5 V
    s.box((170.18, 20.32), (269.24, 97.79), '2. PROTECCION DE SOBRETENSION 5 V (CROWBAR)')
    yp, yg2 = 30.48, 88.9
    R4 = part('Device:R', 'R4', '12.7k 1%', FP['R'], (182.88, 44.45), spec='R1', ref_at=(185.42, 43.18), val_at=(185.42, 45.72))
    R5 = part('Device:R', 'R5', '10k 1%', FP['R'], (182.88, 57.15), spec='R1', ref_at=(185.42, 55.88), val_at=(185.42, 58.42))
    C6 = part('Device:C', 'C6', '10n', FP['CC'], (175.26, 57.15), spec='X7R', ref_at=(172.72, 64.77), val_at=(172.72, 67.31))
    U9 = part('Reference_Voltage:TL431LP', 'U9', 'TL431A', FP['TO92'], (195.58, 53.34), spec=None,
              ref_at=(195.58, 60.96), val_at=(195.58, 63.5))
    R6 = part('Device:R', 'R6', '1k', FP['R'], (203.2, 41.91), spec='R5', ref_at=(205.74, 40.64), val_at=(205.74, 43.18))
    R7 = part('Device:R', 'R7', '4.7k', FP['R'], (210.82, 53.34), rot=90, spec='R5', ref_at=(210.82, 49.53), val_at=(210.82, 57.15))
    R8 = part('Device:R', 'R8', '10k', FP['R'], (215.9, 41.91), spec='R5', ref_at=(218.44, 40.64), val_at=(218.44, 43.18))
    Q2 = part('Transistor_BJT:2N3906', 'Q2', '2N3906', FP['TO92'], (220.98, 53.34), mirror='x',
              ref_at=(226.06, 52.07), val_at=(226.06, 54.61))
    R9 = part('Device:R', 'R9', '330', FP['R'], (223.52, 64.77), spec='R5', ref_at=(226.06, 63.5), val_at=(226.06, 66.04))
    R10 = part('Device:R', 'R10', '1k', FP['R'], (228.6, 78.74), spec='R5', ref_at=(231.14, 77.47), val_at=(231.14, 80.01))
    Q1 = part('Device:Q_SCR_KGA', 'Q1', 'MCR100-6', FP['TO92'], (240.03, 68.58), ref_at=(243.84, 67.31), val_at=(243.84, 69.85))
    rail(yp, [177.8, 182.88, 203.2, 215.9, 223.52, 240.03], '+5V')
    s.power('+5V', (177.8, yp))
    s.wire(R4[1], (182.88, yp)); s.wire(R6[1], (203.2, yp)); s.wire(R8[1], (215.9, yp))
    s.wire(Q2[1], (223.52, yp)); s.wire(Q1[3], (240.03, yp))
    reg('+5V', 'R4.1', 'R6.1', 'R8.1', 'Q2.1', 'Q1.3')
    s.wire(R4[2], (182.88, 50.8), R5[1])
    s.wire((175.26, 50.8), (182.88, 50.8), (195.58, 50.8))
    s.wire(C6[1], (175.26, 50.8))
    reg('CB_REF', 'R4.2', 'R5.1', 'C6.1', 'U9.1')
    s.label((186.69, 50.8), 'CB_REF')
    s.wire(U9[3], (203.2, 53.34)); s.wire(R6[2], (203.2, 53.34)); s.wire((203.2, 53.34), R7[1])
    reg('CB_K', 'U9.3', 'R6.2', 'R7.1')
    s.wire(R7[2], (215.9, 53.34)); s.wire(R8[2], (215.9, 53.34))
    reg('CB_B', 'R7.2', 'R8.2', 'Q2.2')
    s.wire(Q2[3], R9[1]); reg('CB_C', 'Q2.3', 'R9.1')
    s.wire(R9[2], (223.52, 71.12), (228.6, 71.12), Q1[2])
    s.wire(R10[1], (228.6, 71.12))
    reg('CB_G', 'R9.2', 'R10.1', 'Q1.2')
    rail(yg2, [175.26, 182.88, 193.04, 205.74, 228.6, 240.03], 'GND')
    s.wire(C6[2], (175.26, yg2)); s.wire(R5[2], (182.88, yg2)); s.wire(U9[2], (193.04, yg2))
    s.wire(R10[2], (228.6, yg2)); s.wire(Q1[1], (240.03, yg2))
    s.power('GND', (205.74, yg2))
    reg('GND', 'C6.2', 'R5.2', 'U9.2', 'R10.2', 'Q1.1')
    s.text('Dispara a 2,495 x (1 + 12,7k/10k) + Iref R4 = 5,69 V (5,46-5,94 V en el peor caso de las hojas de datos)', (172.72, 92.71), size=1.27)
    s.text('El SCR cortocircuita +5V: U1 limita o F1 se abre. Actua bajo los 6,0 V del ATmega328P aun sin D7', (172.72, 95.25), size=1.27)

    # ======================================================= 3. CRUCE POR CERO
    s.box((12.7, 101.6), (165.1, 190.5), '3. DETECCION DE CRUCE POR CERO (ANALOGICA, CON POLARIDAD)')
    yP, yN = 116.84, 147.32
    R11 = part('Device:R', 'R11', '150k', FP['R'], (38.1, yP), rot=90, spec='RHV', nets={1: 'AC1F'},
               ref_at=(38.1, yP - 3.81), val_at=(38.1, yP + 3.81))
    R13 = part('Device:R', 'R13', '150k', FP['R'], (38.1, yN), rot=90, spec='RHV', nets={1: 'AC2'},
               ref_at=(38.1, yN - 3.81), val_at=(38.1, yN + 3.81))
    for (y, ref_c, ref_r, ref_dl, ref_dh, net, xd) in ((yP, 'C7', 'R12', 'D8', 'D9', 'ZC_P', 71.12),
                                                        (yN, 'C8', 'R14', 'D10', 'D11', 'ZC_N', 76.2)):
        C = part('Device:C', ref_c, '1n', FP['CC'], (50.8, y + 7.62), spec='C0G', nets={2: 'GND'},
                 ref_at=(53.34, y + 6.35), val_at=(53.34, y + 8.89))
        Rr = part('Device:R', ref_r, '10k', FP['R'], (60.96, y + 7.62), spec='R1', nets={2: 'GND'},
                  ref_at=(63.5, y + 6.35), val_at=(63.5, y + 8.89))
        Dl = part('Diode:BAT85', ref_dl, 'BAT85', FP['D35'], (xd, y + 7.62), rot=270, spec='SCH30', nets={2: 'GND'},
                  ref_at=(xd + 2.54, y + 6.35), val_at=(xd + 2.54, y + 8.89))
        Dh = part('Diode:BAT85', ref_dh, 'BAT85', FP['D35'], (xd, y - 7.62), rot=270, spec='SCH30', nets={1: '+5V'},
                  ref_at=(xd + 2.54, y - 8.89), val_at=(xd + 2.54, y - 6.35))
        s.wire(C[1], (50.8, y)); s.wire(Rr[1], (60.96, y)); s.wire(Dl[1], (xd, y)); s.wire(Dh[2], (xd, y))
        reg(net, f'{ref_c}.1', f'{ref_r}.1', f'{ref_dl}.1', f'{ref_dh}.2')
    s.wire(R11[2], (50.8, yP), (60.96, yP), (71.12, yP), (86.36, yP), (92.71, yP))
    s.wire(R13[2], (50.8, yN), (60.96, yN), (76.2, yN), (86.36, yN))
    reg('ZC_P', 'R11.2'); reg('ZC_N', 'R13.2')
    U2A = part('Comparator:LM393', 'U2', 'LM393', FP['DIP8'], (99.06, 129.54), unit=1, spec='SOCKET',
               ref_at=(101.6, 123.19), val_at=(101.6, 135.89))
    s.wire((86.36, yP), (86.36, 127.0), U2A[3]); reg('ZC_P', 'U2.3')
    s.wire((86.36, yN), (86.36, 132.08), U2A[2]); reg('ZC_N', 'U2.2')
    s.label((76.2, yP), 'ZC_P'); s.label((78.74, yN), 'ZC_N')
    R15 = part('Device:R', 'R15', '2.2M', FP['R'], (96.52, yP), rot=90, spec='R1', ref_at=(96.52, yP - 3.81), val_at=(96.52, yP + 3.81))
    reg('ZC_P', 'R15.1')
    s.wire(R15[2], (111.76, yP), (111.76, 129.54))
    s.wire(U2A[1], (111.76, 129.54), (119.38, 129.54), (124.46, 129.54), (132.08, 129.54))
    R16 = part('Device:R', 'R16', '10k', FP['R'], (119.38, 121.92), spec='R5', nets={1: '+5V_MCU'},
               ref_at=(121.92, 120.65), val_at=(121.92, 123.19))
    s.wire(R16[2], (119.38, 129.54))
    TP4 = part('Connector:TestPoint', 'TP4', 'ZC', FP['TP'], (124.46, 129.54), spec='TP', ref_at=(127.0, 124.46), val_at=(127.0, 127.0))
    s.label((132.08, 129.54), 'ZC_OUT')
    reg('ZC_OUT', 'U2.1', 'R15.2', 'R16.2', 'TP4.1')
    U2B = part('Comparator:LM393', 'U2', 'LM393', FP['DIP8'], (99.06, 170.18), unit=2, spec='SOCKET',
               nets={6: 'GND', 7: None}, ref_at=(101.6, 163.83), val_at=(101.6, 176.53))
    R17 = part('Device:R', 'R17', '10k', FP['R'], (81.28, 167.64), rot=90, spec='R5', nets={1: '+5V'},
               ref_at=(81.28, 163.83), val_at=(81.28, 171.45))
    s.wire(R17[2], U2B[5]); reg('N_U2B', 'R17.2', 'U2.5')
    part('Comparator:LM393', 'U2', 'LM393', FP['DIP8'], (129.54, 165.1), unit=3, nets={8: '+5V', 4: 'GND'},
         ref_at=(132.08, 162.56), val_at=(132.08, 167.64))
    part('Device:C', 'C9', '100n', FP['CC'], (144.78, 165.1), spec='X7R', nets={1: '+5V', 2: 'GND'},
         ref_at=(147.32, 163.83), val_at=(147.32, 166.37))
    s.text('Diferencial AC1F - AC2: salida alta = semiciclo positivo. Histeresis 0,34 V (secundario)', (15.24, 181.61), size=1.27)
    s.text('Error de fase 1,4 grados (compensable con RV1). Unidad B sin uso, salida sin conectar', (15.24, 185.42), size=1.27)

    # ======================================================= 4. MICROCONTROLADOR
    s.box((170.18, 101.6), (269.24, 275.59), '4. MICROCONTROLADOR (ARDUINO NANO)')
    nano_nets = {1: None, 2: None, 3: None, 28: None, 30: None, 17: None, 16: None,
                 4: 'GND', 29: 'GND', 27: '+5V_MCU', 18: 'AREF',
                 5: 'ZC_OUT', 6: 'CMD1', 7: 'CMD2', 8: 'CMD3', 9: 'CMD4', 10: 'ARM_S', 11: 'ZC_OUT',
                 12: 'LED_SYNC', 13: 'LED_FALLA', 14: 'JP_POL', 15: 'JP_TEST',
                 19: 'POT_F', 20: 'DELTA', 21: 'VBUS_S', 22: 'EXP_A3', 23: 'SDA', 24: 'SCL', 25: 'EXP_A6', 26: 'EXP_A7'}
    part('MCU_Module:Arduino_Nano_v3.x', 'U3', 'Arduino Nano', FP['NANO'], (220.98, 156.21), spec='NANO', nets=nano_nets,
         ref_at=(228.6, 124.46), val_at=(228.6, 190.5))
    part('Diode:1N5819', 'D7', '1N5819', FP['D41'], (187.96, 111.76), rot=180, spec='SCHOTTKY',
         nets={2: '+5V', 1: '+5V_MCU'}, ref_at=(187.96, 107.95), val_at=(187.96, 115.57))
    x0, y0 = 182.88, 199.39
    # LEDs de estado
    for i, (lbl, ref_r, ref_l, color) in enumerate((('LED_SYNC', 'R18', 'LED3', 'VERDE'), ('LED_FALLA', 'R19', 'LED4', 'ROJO'))):
        x = x0 + i * 22.86
        Rr = part('Device:R', ref_r, '1k', FP['R'], (x, y0), spec='R5', nets={1: lbl}, ref_at=(x + 2.54, y0 - 1.27), val_at=(x + 2.54, y0 + 1.27))
        L = part('Device:LED', ref_l, color, FP['LED3'], (x, y0 + 10.16), rot=90, spec='LED', nets={1: 'GND'},
                 ref_at=(x + 3.81, y0 + 8.89), val_at=(x + 3.81, y0 + 11.43))
        s.wire(Rr[2], L[2]); reg('N_' + ref_l, f'{ref_r}.2', f'{ref_l}.2')
    # divisor del bus DC
    xv = x0 + 38.1
    R2 = part('Device:R', 'R2', '47k', FP['R'], (xv, y0), spec='R1', nets={1: 'VBUS'}, ref_at=(xv + 2.54, y0 - 1.27), val_at=(xv + 2.54, y0 + 1.27))
    R3 = part('Device:R', 'R3', '10k', FP['R'], (xv, y0 + 12.7), spec='R1', nets={2: 'GND'}, ref_at=(xv + 2.54, y0 + 11.43), val_at=(xv + 2.54, y0 + 13.97))
    C5 = part('Device:C', 'C5', '100n', FP['CC'], (xv + 10.16, y0 + 12.7), spec='X7R', nets={2: 'GND'},
              ref_at=(xv + 12.7, y0 + 11.43), val_at=(xv + 12.7, y0 + 13.97))
    s.wire(R2[2], (xv, y0 + 6.35), R3[1]); s.wire((xv, y0 + 6.35), (xv + 10.16, y0 + 6.35), C5[1])
    s.wire((xv + 10.16, y0 + 6.35), (xv + 15.24, y0 + 6.35)); s.label((xv + 15.24, y0 + 6.35), 'VBUS_S')
    reg('VBUS_S', 'R2.2', 'R3.1', 'C5.1')
    # potenciometro de panel con filtro RC, trimmer de fase, AREF
    y1 = 229.87
    J3 = part('Connector_Generic:Conn_01x03', 'J3', 'POT ALFA', FP['KK3'], (177.8, y1), mirror='y', spec='KK',
              nets={1: '+5V_MCU', 3: 'GND'}, ref_at=(177.8, y1 - 5.08), val_at=(177.8, y1 + 6.35))
    R20 = part('Device:R', 'R20', '1k', FP['R'], (193.04, y1), rot=90, spec='R5', ref_at=(193.04, y1 + 3.81), val_at=(193.04, y1 + 6.35))
    s.wire(J3[2], R20[1]); reg('POT_W', 'J3.2', 'R20.1')
    C11 = part('Device:C', 'C11', '100n', FP['CC'], (200.66, y1 + 6.35), spec='X7R', nets={2: 'GND'},
               ref_at=(203.2, y1 + 5.08), val_at=(203.2, y1 + 7.62))
    s.wire(R20[2], (200.66, y1), (205.74, y1)); s.wire(C11[1], (200.66, y1)); s.label((205.74, y1), 'POT_F')
    reg('POT_F', 'R20.2', 'C11.1')
    RV1 = part('Device:R_Potentiometer_Trim', 'RV1', '10k', FP['TRIM'], (218.44, y1), spec='TRIM',
               nets={1: '+5V_MCU', 3: 'GND'}, ref_at=(212.09, y1 - 2.54), val_at=(212.09, y1 + 2.54))
    C12 = part('Device:C', 'C12', '100n', FP['CC'], (228.6, y1 + 6.35), spec='X7R', nets={2: 'GND'},
               ref_at=(231.14, y1 + 5.08), val_at=(231.14, y1 + 7.62))
    s.wire(RV1[2], (228.6, y1), (233.68, y1)); s.wire(C12[1], (228.6, y1)); s.label((233.68, y1), 'DELTA')
    reg('DELTA', 'RV1.2', 'C12.1')
    part('Device:C', 'C10', '100n', FP['CC'], (254.0, y1), spec='X7R', nets={1: 'AREF', 2: 'GND'},
         ref_at=(256.54, y1 - 1.27), val_at=(256.54, y1 + 1.27))
    # jumpers, OLED y expansion
    y2 = 262.89
    part('Connector_Generic:Conn_01x02', 'J6', 'JP_POL', FP['JMP'], (175.26, y2), mirror='y', spec='JMP',
         nets={1: 'JP_POL', 2: 'GND'}, ref_at=(175.26, y2 - 3.81), val_at=(175.26, y2 + 5.08))
    part('Connector_Generic:Conn_01x02', 'J7', 'JP_TEST', FP['JMP'], (195.58, y2), mirror='y', spec='JMP',
         nets={1: 'JP_TEST', 2: 'GND'}, ref_at=(195.58, y2 - 3.81), val_at=(195.58, y2 + 5.08))
    J5 = part('Connector_Generic:Conn_01x04', 'J5', 'OLED I2C', FP['KK4'], (261.62, 205.74), spec='KK',
              nets={3: 'SCL', 4: 'SDA'}, ref_at=(261.62, 200.66), val_at=(261.62, 214.63))
    p1, p2 = J5[1], J5[2]
    s.wire(p1, (p1[0] - 10.16, p1[1]), (p1[0] - 10.16, J5[4][1] + 5.08))
    s.power('GND', (p1[0] - 10.16, J5[4][1] + 5.08))
    s.wire(p2, (p2[0] - 5.08, p2[1]), (p2[0] - 5.08, p1[1] - 5.08))
    s.power('+5V', (p2[0] - 5.08, p1[1] - 5.08))
    reg('GND', 'J5.1'); reg('+5V', 'J5.2')
    part('Device:R', 'R21', '4.7k', FP['R'], (243.84, 243.84), spec='R5', nets={1: '+5V_MCU', 2: 'SCL'},
         ref_at=(246.38, 242.57), val_at=(246.38, 245.11))
    part('Device:R', 'R22', '4.7k', FP['R'], (256.54, 243.84), spec='R5', nets={1: '+5V_MCU', 2: 'SDA'},
         ref_at=(259.08, 242.57), val_at=(259.08, 245.11))
    part('Connector_Generic:Conn_01x04', 'J8', 'EXPANSION', FP['KK4'], (220.98, 260.35), mirror='y', spec='KK',
         nets={1: 'EXP_A3', 2: 'EXP_A6', 3: 'EXP_A7', 4: 'GND'}, ref_at=(220.98, 255.27), val_at=(220.98, 270.51))

    # ======================================================= 5. ARMADO
    s.box((12.7, 195.58), (165.1, 254.0), '5. ARMADO (INTERRUPTOR FISICO DE PANEL)')
    ya = 213.36
    J4 = part('Connector_Generic:Conn_01x02', 'J4', 'ARMADO', FP['KK2'], (22.86, ya), mirror='y', spec='KK',
              nets={1: '+5V'}, ref_at=(22.86, ya - 5.08), val_at=(22.86, ya + 7.62))
    yr = ya + 2.54
    LED2 = part('Device:LED', 'LED2', 'ROJO ARMADO', FP['LED3'], (58.42, yr + 12.7), rot=90, spec='LED', nets={1: 'GND'},
                ref_at=(60.96, yr + 11.43), val_at=(60.96, yr + 13.97))
    R23 = part('Device:R', 'R23', '1k', FP['R'], (58.42, yr + 3.81 + 1.27), spec='R5', ref_at=(60.96, yr + 3.81), val_at=(60.96, yr + 6.35))
    R24 = part('Device:R', 'R24', '10k', FP['R'], (78.74, yr + 5.08), spec='R5', ref_at=(81.28, yr + 3.81), val_at=(81.28, yr + 6.35))
    R25 = part('Device:R', 'R25', '100k', FP['R'], (78.74, yr + 17.78), spec='R5', nets={2: 'GND'},
               ref_at=(81.28, yr + 16.51), val_at=(81.28, yr + 19.05))
    C13 = part('Device:C_Polarized', 'C13', '10u 25V', FP['CP5'], (101.6, yr + 5.08), spec='E25', nets={2: 'GND'},
               ref_at=(104.14, yr + 3.81), val_at=(104.14, yr + 6.35))
    C14 = part('Device:C', 'C14', '100n', FP['CC'], (114.3, yr + 5.08), spec='X7R', nets={2: 'GND'},
               ref_at=(116.84, yr + 3.81), val_at=(116.84, yr + 6.35))
    s.wire(J4[2], (58.42, yr), (78.74, yr), (101.6, yr), (114.3, yr), (127.0, yr))
    s.wire(R23[1], (58.42, yr)); s.wire(R24[1], (78.74, yr)); s.wire(C13[1], (101.6, yr)); s.wire(C14[1], (114.3, yr))
    s.label((127.0, yr), '+5V_PULSOS')
    reg('+5V_PULSOS', 'J4.2', 'R23.1', 'R24.1', 'C13.1', 'C14.1')
    s.wire(R23[2], LED2[2]); reg('N_LED2', 'R23.2', 'LED2.2')
    s.wire(R24[2], (78.74, yr + 11.43), R25[1]); s.wire((78.74, yr + 11.43), (88.9, yr + 11.43))
    s.label((88.9, yr + 11.43), 'ARM_S')
    reg('ARM_S', 'R24.2', 'R25.1')
    s.text('Interruptor de panel entre J4.1 (+5V) y J4.2: sin el, los LED de los optos no tienen tension', (15.24, 245.11), size=1.27)
    s.text('(corte fisico: el firmware no puede disparar desarmado). El Nano lee ARM_S en su pin D7', (15.24, 248.92), size=1.27)

    # ======================================================= 6. DRIVER Y 7. SALIDAS AISLADAS
    s.box((274.32, 20.32), (345.44, 140.97), '6. DRIVER (ULN2003A)')
    s.box((346.71, 20.32), (411.48, 140.97), '7. SALIDAS AISLADAS')
    U4 = part('Transistor_Array:ULN2003A', 'U4', 'ULN2003A', FP['DIP16'], (298.45, 55.88), spec='SOCKET',
              nets={1: 'CMD1', 2: 'CMD2', 3: 'CMD3', 4: 'CMD4', 9: '+5V_PULSOS', 8: 'GND',
                    16: 'LK1', 15: 'LK2', 14: 'LK3', 13: 'LK4', 12: None, 11: None, 10: None},
              ref_at=(298.45, 38.1), val_at=(298.45, 76.2))
    s.wire(U4[5], U4[6], U4[7], (285.75, U4[7][1]), (285.75, 76.2))
    s.power('GND', (285.75, 76.2))
    reg('GND', 'U4.5', 'U4.6', 'U4.7')
    for n in range(4):
        y = 40.64 + n * 25.4
        Rl = part('Device:R', f'R{26 + n}', '270', FP['R'], (330.2, y - 2.54), rot=90, spec='R5', nets={1: '+5V_PULSOS'},
                  ref_at=(330.2, y - 6.35), val_at=(330.2, y + 1.27))
        U = part('Isolator:PC817', f'U{5 + n}', 'PC817', FP['DIP4'], (350.52, y), spec='OPTO', nets={2: f'LK{n + 1}', 3: 'COM_AIS'},
                 ref_at=(350.52, y - 7.62), val_at=(350.52, y + 7.62))
        s.wire(Rl[2], U[1]); reg(f'LA{n + 1}', f'R{26 + n}.2', f'U{5 + n}.1')
        D = part('Diode:1N4148', f'D{12 + n}', '1N4148', FP['D35'], (365.76, y - 2.54), rot=0, spec='SIG',
                 ref_at=(365.76, y - 6.35), val_at=(365.76, y - 8.89))
        s.wire(U[4], D[1]); reg(f'C{n + 1}_OUT', f'U{5 + n}.4', f'D{12 + n}.1')
        T = part('Device:D_TVS', f'D{16 + n}', 'P6KE22CA', FP['DO15'], (373.38, y + 1.27), rot=90, spec='TVSB',
                 nets={1: 'COM_AIS'}, ref_at=(363.22, y + 6.35), val_at=(363.22, y + 8.89))
        Cc = part('Device:C', f'C{15 + n}', '2.2n', FP['CC'], (381.0, y + 1.27), spec='C100V', nets={2: 'COM_AIS'},
                  ref_at=(383.54, y + 3.81), val_at=(383.54, y + 6.35))
        Rs = part('Device:R', f'R{30 + n}', '470 FUS', FP['R05'], (393.7, y - 2.54), rot=90, spec='RFUS', nets={2: f'P{n + 1}'},
                  ref_at=(393.7, y - 6.35), val_at=(393.7, y + 1.27))
        s.wire(D[2], (373.38, y - 2.54), (381.0, y - 2.54), Rs[1])
        s.wire(T[2], (373.38, y - 2.54)); s.wire(Cc[1], (381.0, y - 2.54))
        reg(f'X{n + 1}', f'D{12 + n}.2', f'D{16 + n}.2', f'C{15 + n}.1', f'R{30 + n}.1')
    dashed([(350.52, 22.86), (350.52, 138.43)])
    s.text('BARRERA DE AISLAMIENTO', (352.04, 25.4), size=1.27, bold=True, color=(150, 0, 0, 1))
    s.text('PC817: 5000 Vrms. PCB: zonas a 8 mm, ranura', (352.04, 28.58), size=1.0)
    s.text('Lado NO aislado: +5V_PULSOS / GND', (276.86, 132.08), size=1.27)
    s.text('Lado aislado: COM_AIS = COMMON del Mawdsley\'s', (352.04, 132.08), size=1.27)
    # conector de salida y puntos de prueba
    s.box((274.32, 144.78), (411.48, 205.74), 'SALIDA HACIA EL MAWDSLEY\'S Y NOTAS')
    part('Connector:Screw_Terminal_01x05', 'J2', 'SALIDA P1-P4', FP['SCREW5'], (401.32, 165.1), spec='SCREW',
         nets={1: 'COM_AIS', 2: 'P4', 3: 'P3', 4: 'P2', 5: 'P1'}, ref_at=(401.32, 156.21), val_at=(401.32, 175.26))
    part('Connector:TestPoint', 'TP9', 'COM_AIS', FP['TP'], (386.08, 175.26), rot=180, spec='TP', nets={1: 'COM_AIS'},
         ref_at=(381.0, 180.34), val_at=(381.0, 182.88))
    for n in range(4):
        part('Connector:TestPoint', f'TP{5 + n}', f'CMD{n + 1}', FP['TP'], (287.02 + n * 12.7, 99.06), rot=180, spec='TP',
             nets={1: f'CMD{n + 1}'}, ref_at=(289.56 + n * 12.7, 104.14), val_at=(289.56 + n * 12.7, 106.68))
    notas = ['NOTAS',
             '1. P1+P4 disparan en el semiciclo positivo (flanco de subida de ZC) y P2+P3 en el negativo. JP_POL invierte los pares.',
             "2. Conexion al panel: P1->G1 (TH1), P2->G3 (TH3), P3->G4 (TH4), P4->G6 (TH6), COM_AIS->COMMON (centro del hexagono P). Quitar antes los puentes P->G.",
             "3. Entradas G del Mawdsley's: CD4011 con pull-up a +15 V, activas en bajo. El equipo genera la rafaga de 2,5 ms.",
             '4. Antes de conectar: medir +15 V entre cada borne G y COMMON con el equipo encendido.',
             '5. Falla (salida a 270 VAC): R30-R33 fusibles se abren, D16-D19 limitan; el aislamiento protege Nano y PC.',
             '6. D7 (1N5819) evita que el USB de la PC alimente la placa y viceversa.']
    for i, t in enumerate(notas):
        s.text(t, (276.86, 190.5 + i * 2.29) if i else (276.86, 188.21), size=1.27 if i == 0 else 1.0, bold=(i == 0))
    # agujeros de montaje
    for i in range(4):
        s.add('Mechanical:MountingHole', f'H{i + 1}', 'M3', FP['HOLE'], (280.0 + i * 10.16, 214.63), in_bom=False,
              fields={'Especificacion': SPEC['HOLE']})
    path = os.path.join(ROOT, PRJ, PRJ + '.kicad_sch')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    s.save(path)
    return path


EXPECTED = []


def _expected():
    return [set(v) for v in EXP.values()]


if __name__ == '__main__':
    p = build()
    print(p, len(EXP), 'redes')
