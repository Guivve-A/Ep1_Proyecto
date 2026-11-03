# Genera el circuito de SimulIDE 1.1 (EP1_disparo_sim.sim1) con el firmware REAL del Nano.
# Formato, nombres de pines y posiciones tomados de la instalacion de SimulIDE 1.1.0-SR2
# (ejemplos y paquetes en data/). Cada pin se une a un "Tunnel" con el nombre de su red,
# asi la conectividad coincide con el netlist de la placa sin rutear cables a mano.
#
# Equivalencias usadas en la simulacion (SimulIDE no tiene estos componentes):
#   LM393     -> opAmp con salida 0/5 V (comparador), con la histeresis R15 de la placa
#   ULN2003A  -> un NPN por canal con 2,7 k en la base (como el ULN)
#   PC817     -> LED + rele rapido (aislamiento galvanico igual que el opto)
#   MOC3021   -> rele rapido del anodo a la compuerta (como el triac del MOC)
#   Secundario flotante de 13 V -> dos generadores de +-9,26 V en contrafase: el LM393 solo
#   ve la diferencia AC1F - AC2, que es la tension del secundario.
import os
import re
import shutil

AQUI = os.path.dirname(os.path.abspath(__file__))
HEX_SRC = os.path.join(AQUI, '..', 'proteus', 'firmware', 'disparo_ep1.hex')
OUT = os.path.join(AQUI, 'EP1_disparo_sim.sim1')
NANO_PKG = os.path.join(r'C:\Users\guill\Downloads\SimulIDE_1.1.0-SR2_Win64\SimulIDE_1.1.0-SR2_Win64',
                        'data', 'arduino', 'Nano', 'Nano.package')

# offsets de pines con rotation=0, hflip=1 (medidos en los ejemplos de SimulIDE)
OFF = {
    'Resistor': {'lPin': (-16, 0), 'rPin': (16, 0)},
    'Capacitor': {'lPin': (-16, 0), 'rPin': (16, 0)},
    'Diode': {'lPin': (-16, 0), 'rPin': (16, 0)},          # lPin anodo, rPin catodo
    'Led': {'lPin': (-16, 0), 'rPin': (16, 0)},
    'SCR': {'lPin': (-16, 0), 'rPin': (16, 0), 'gPin': (16, 8)},   # anodo, catodo, compuerta
    'BJT': {'base': (-16, 0), 'collector': (8, -16), 'emiter': (8, 16)},
    'opAmp': {'inputNinv': (-24, -8), 'inputInv': (-24, 8), 'output': (24, 0)},
    'Lm555': {'ePin0': (-8, 8), 'ePin1': (-8, 16), 'ePin2': (-8, 24), 'ePin3': (-8, 32),
              'ePin4': (40, 32), 'ePin5': (40, 24), 'ePin6': (40, 16), 'ePin7': (40, 8)},
    'WaveGen': {'outnod': (16, 0)},
    'Potentiometer': {'PinA': (-16, 0), 'PinB': (16, 0), 'PinM': (0, 16)},
    'Switch': {'pinP0': (-16, 0), 'switch0pinN': (16, 0)},
    'RelaySPST': {'inductor-lPin': (-16, 0), 'inductor-rPin': (16, 0), 'pinP2': (-16, -16), 'switch0pinN': (16, -16)},
    'Fixed Voltage': {'outnod': (16, 0)},
    'Rail': {'outnod': (16, 0)},
    'Ground': {'Gnd': (0, -16)},
    'Amperimeter': {'lPin': (-8, 16), 'rPin': (8, 16), 'outnod': (32, -8)},
    'Voltimeter': {'lPin': (-8, 16), 'rPin': (8, 16)},
    'Ssd1306': {'PinSda': (-40, 48), 'PinSck': (-48, 48)},
    'SerialTerm': {'pin0': (24, -8), 'pin1': (24, 8)},     # con hflip=-1, como en el ejemplo
}
# 555: ePin0 GND, 1 TRIG, 2 OUT, 3 RESET, 4 CTRL, 5 THR, 6 DIS, 7 VCC (del ejemplo lm555-astable)

LED_PROPS = 'Grounded="false" Threshold="2.4 V" MaxCurrent="0.03 A" Resistance="0.6 Ω"'
DIODE_PROPS = ('Model="Diode Default" Threshold="0.528862 V" MaxCurrent="1 A" Resistance="0.6 Ω" BrkDownV="0 V" '
               'SatCurrent="1328.05 nA" EmCoef="2"')


def nano_pins():
    pins = {}
    for m in re.finditer(r'xpos="(\d+)"\s+ypos="(\d+)"\s+angle="(\d+)"\s+length="\d+"\s+id="([^"]+)"',
                         open(NANO_PKG, encoding='utf-8').read()):
        pins[m.group(4)] = (int(m.group(1)), int(m.group(2)))
    return pins


class Circ:
    def __init__(self):
        self.items, self.conns, self.n = [], [], 100
        self.tun = []

    def uid(self):
        self.n += 1
        return self.n

    def comp(self, typ, ref, pos, props='', nets=None, show_val=True, hflip=1, extra=''):
        cid = f'{ref}-{self.uid()}'
        x, y = pos
        self.items.append(
            f'<item itemtype="{typ}" CircId="{cid}" mainComp="false" Show_id="true" Show_Val="{str(show_val).lower()}" '
            f'Pos="{x},{y}" rotation="0" hflip="{hflip}" vflip="1" label="{ref}" idLabPos="-16,-26" labelrot="0" '
            f'valLabPos="-16,14" valLabRot="0" {props} />' if not extra else
            f'<item itemtype="{typ}" CircId="{cid}" mainComp="false" Show_id="true" Show_Val="false" Pos="{x},{y}" '
            f'rotation="0" hflip="{hflip}" vflip="1" label="{ref}" idLabPos="0,-20" labelrot="0" valLabPos="0,0" '
            f'valLabRot="0" {props}>\n{extra}\n</item>')
        for pin, net in (nets or {}).items():
            if net is None:
                continue
            if typ in OFF:
                ox, oy = OFF[typ][pin]
                horiz = None
            else:                                   # placa Arduino: pines a los costados
                ox, oy = self.board[pin]
                horiz = -1 if ox < 32 else 1
            self.link(cid, pin, (x + ox, y + oy), net, (ox, oy), horiz)
        return cid

    def link(self, cid, pin, p, net, o, horiz=None):
        """Cable corto del pin a un Tunnel con el nombre de la red, hacia afuera del componente."""
        px, py = p
        ox, oy = o
        if horiz is not None:
            tx, ty = px + 16 * horiz, py
        elif abs(oy) > abs(ox) and ox == 0 or (abs(oy) >= 16 and abs(ox) <= 8):
            tx, ty = px, py + (16 if oy > 0 else -16)
        else:
            tx, ty = px + (16 if ox > 0 else -16), py
        tid = f'Tunnel-{self.uid()}'
        hf = -1 if tx < px else 1
        self.tun.append(f'<item itemtype="Tunnel" CircId="{tid}" mainComp="false" Show_id="false" Show_Val="false" '
                        f'Pos="{tx},{ty}" rotation="0" hflip="{hf}" vflip="1" label="{tid}" idLabPos="-16,-24" labelrot="0" '
                        f'valLabPos="0,0" valLabRot="0" Name="{net}" IsBus="false" />')
        self.conns.append(f'<item itemtype="Connector" uid="connector-{self.uid()}" startpinid="{cid}-{pin}" '
                          f'endpinid="{tid}-pin" pointList="{px},{py},{tx},{ty}" />')

    def text(self, pos, txt, size=12, color='#800000', bg='#ffffff', border=0):
        x, y = pos
        t = (txt.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
             .replace('\n', '&#xa;'))
        self.items.append(
            f'<item itemtype="TextComponent" CircId="Text-{self.uid()}" mainComp="false" Show_id="false" Show_Val="false" '
            f'Pos="{x},{y}" rotation="0" hflip="1" vflip="1" label="Text" idLabPos="-16,-24" labelrot="0" valLabPos="0,0" '
            f'valLabRot="0" Margin="4 Pixels" Border="{border} _px" Color="{bg}" Opacity="1" Font="Helvetica" '
            f'Font_Color="{color}" Font_Size="{size} _px" Fixed_Width="false" Text="{t}" />')

    def rect(self, pos, w, h, color):
        return   # fondos de bloque desactivados: SimulIDE los dibuja corridos y tapan el circuito
        x, y = pos
        self.items.append(
            f'<item itemtype="Rectangle" CircId="Rectangle-{self.uid()}" mainComp="false" Show_id="false" Show_Val="false" '
            f'Pos="{x},{y}" rotation="0" hflip="1" vflip="1" label="Rect" idLabPos="-16,-24" labelrot="0" valLabPos="0,0" '
            f'valLabRot="0" H_size="{w} _px" V_size="{h} _px" Border="1 _px" Z_Value="-1" Color="{color}" Opacity="0.35" />')

    def save(self, path):
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write('<circuit version="1.1.0" rev="2224" stepSize="1000000" stepsPS="1000000" NLsteps="100000" '
                    'reaStep="1000000" animate="1" >\n\n')
            for it in self.items + self.tun + self.conns:
                f.write(it + '\n\n')
            f.write('</circuit>\n')


# ---------------------------------------------------------------------------- helpers de componentes
def R(c, ref, val, pos, a, b):
    return c.comp('Resistor', ref, pos, f'ShowProp="Resistance" Resistance="{val}"', {'lPin': a, 'rPin': b})


def C(c, ref, val, pos, a, b):
    return c.comp('Capacitor', ref, pos, f'ShowProp="Capacitance" Capacitance="{val}" Resistance="1e-06 Ω" InitVolt="0 V" '
                                         f'ReaStep="0 ns"', {'lPin': a, 'rPin': b})


def D(c, ref, pos, anodo, catodo):
    return c.comp('Diode', ref, pos, DIODE_PROPS, {'lPin': anodo, 'rPin': catodo}, show_val=False)


def LED(c, ref, color, pos, anodo, catodo):
    return c.comp('Led', ref, pos, f'Color="{color}" {LED_PROPS}', {'lPin': anodo, 'rPin': catodo}, show_val=False)


def NPN(c, ref, pos, b, col, e):
    return c.comp('BJT', ref, pos, 'PNP="false" Gain="100" Vcrit="0.670736 V"', {'base': b, 'collector': col, 'emiter': e},
                  show_val=False)


def RELE(c, ref, pos, bob_a, bob_b, cont_a, cont_b, ion='0.005 A', ioff='0.002 A'):
    return c.comp('RelaySPST', ref, pos,
                  f'Norm_Close="false" DT="false" Poles="1" IOn="{ion}" IOff="{ioff}" Inductance="1 µH" Rcoil="100 Ω" '
                  f'ReaStep="0 ns"', {'inductor-lPin': bob_a, 'inductor-rPin': bob_b, 'pinP2': cont_a, 'switch0pinN': cont_b},
                  show_val=False)


def GEN(c, ref, pos, net, ampl, fase, freq='60 Hz'):
    return c.comp('WaveGen', ref, pos,
                  f'ShowProp="Freq" Out="true" Running="true" Wave_Type="Sine" Freq="{freq}" Phase="{fase} _º" '
                  f'Steps="400 _Steps" Duty="50 _%" Always_On="false" Bipolar="false" Floating="false" '
                  f'Semi_Ampli="{ampl}" Mid_Volt="0 V"', {'outnod': net})


def FUENTE(c, ref, pos, net, v):
    return c.comp('Rail', ref, pos, f'ShowProp="Voltage" Voltage="{v}"', {'outnod': net})


def TIERRA(c, pos):
    return c.comp('Ground', 'GND', pos, '', {'Gnd': 'GND'}, show_val=False)


def SW(c, ref, pos, a, b, cerrado=False):
    return c.comp('Switch', ref, pos, f'Norm_Close="{str(cerrado).lower()}" DT="false" Poles="1"',
                  {'pinP0': a, 'switch0pinN': b}, show_val=False)


def POT(c, ref, pos, a, m, b, val='10 kΩ', pos_ohm='3333 Ω'):
    return c.comp('Potentiometer', ref, pos, f'ShowProp="Resistance" Resistance="{val}" Value_Ohm="{pos_ohm}" '
                                             f'Slider="false" Scale="1"', {'PinA': a, 'PinM': m, 'PinB': b})


def T555(c, ref, pos, gnd, trig, out, rst, ctrl, thr, dis, vcc):
    return c.comp('Lm555', ref, pos, '', {'ePin0': gnd, 'ePin1': trig, 'ePin2': out, 'ePin3': rst, 'ePin4': ctrl,
                                          'ePin5': thr, 'ePin6': dis, 'ePin7': vcc}, show_val=False)


def main():
    c = Circ()
    c.board = nano_pins()

    # ------------------------------------------------------------------ titulo e instrucciones
    c.text((-1400, -900), 'EP1 - Tarjeta de disparo del puente de 4 SCR (Mawdsley\'s)\n'
                          'Firmware REAL: disparo_ep1.hex en el Arduino Nano (16 MHz)', size=18)
    c.text((-1400, -840),
           'Cómo usarlo:\n'
           '1. Pulsa el botón de encendido (arriba) para simular.\n'
           '2. El firmware engancha la red en unos 0,17 s y arranca con alfa = 170°; baja a 60°/s (arranque suave).\n'
           '3. RV_ALFA fija alfa; RV1 es el trimmer delta (al centro, delta = 0).\n'
           '4. ARMADO corta o habilita los pulsos. JP_POL invierte los pares; JP_TEST es el modo prueba\n'
           '   (ambos se leen al arrancar: cámbialos con la simulación detenida).\n'
           '5. Osciloscopio 1: cruce por cero, pulso del Nano (CMD1), entrada G1 y corriente de carga.\n'
           '   Osciloscopio 2: red de 267 V, secundario, ventana de 2,5 ms y ráfaga de 6 kHz.\n'
           '6. Para invertir el transformador: cambia la fase de VS_P a 180° y la de VS_N a 0°.',
           size=11, color='#000080', bg='#ffffdc', border=1)

    # ------------------------------------------------------------------ A. red y sincronismo
    c.rect((-1400, -560), 520, 380, '#fde2c4')
    c.text((-1392, -552), 'A. RED (L-N) Y SECUNDARIO DE SINCRONISMO', size=12)
    GEN(c, 'VRED 267V', (-1330, -480), 'L', '377.6 V', 0)
    TIERRA(c, (-1200, -430))
    c.comp('Rail', 'N=GND', (-1330, -420), 'ShowProp="Voltage" Voltage="0 V"', {'outnod': 'GND'})
    GEN(c, 'VS_P', (-1330, -330), 'AC1F', '9.255 V', 0)
    GEN(c, 'VS_N', (-1330, -250), 'AC2', '9.255 V', 180)
    c.text((-1250, -300), 'VS_P - VS_N = secundario de 13,09 V ef.\n(transformador 220/24 V usado a 120 V)',
           size=10, color='#404040')

    # ------------------------------------------------------------------ B. detector de cruce por cero
    c.rect((-860, -560), 560, 380, '#d8eed8')
    c.text((-852, -552), 'B. DETECTOR DE CRUCE (LM393 -> comparador)', size=12)
    R(c, 'R11', '150 kΩ', (-800, -490), 'AC1F', 'ZC_P')
    R(c, 'R12', '10 kΩ', (-800, -440), 'ZC_P', 'GND')
    C(c, 'C7', '1 nF', (-800, -390), 'ZC_P', 'GND')
    R(c, 'R13', '150 kΩ', (-800, -330), 'AC2', 'ZC_N')
    R(c, 'R14', '10 kΩ', (-800, -280), 'ZC_N', 'GND')
    C(c, 'C8', '1 nF', (-800, -230), 'ZC_N', 'GND')
    D(c, 'D8', (-650, -490), 'GND', 'ZC_P')
    D(c, 'D9', (-650, -440), 'ZC_P', '+5V')
    D(c, 'D10', (-650, -330), 'GND', 'ZC_N')
    D(c, 'D11', (-650, -280), 'ZC_N', '+5V')
    c.comp('opAmp', 'U2A', (-470, -400), 'Gain="100000" Out_Imped="1 Ω" Power_Pins="false" Switch_Pins="false" '
                                         'Volt_Pos="5 V" Volt_Neg="0 V"',
           {'inputNinv': 'ZC_P', 'inputInv': 'ZC_N', 'output': 'ZC_OUT'}, show_val=False)
    R(c, 'R15', '2.2 MΩ', (-470, -310), 'ZC_P', 'ZC_OUT')
    R(c, 'R16', '10 kΩ', (-470, -260), '+5V', 'ZC_OUT')

    # ------------------------------------------------------------------ C. Arduino Nano y entradas
    c.rect((-280, -560), 700, 620, '#dfe8f6')
    c.text((-272, -552), 'C. ARDUINO NANO (firmware real) Y ENTRADAS DE PANEL', size=12)
    nano_nets = {'3': 'CMD1', '4': 'CMD2', '5': 'CMD3', '6': 'CMD4', '7': 'ARM_S', '8': 'ZC_OUT', '2': 'ZC_OUT',
                 '9': 'LED_SYNC', '10': 'LED_FALLA', '11': 'JP_POL', '12': 'JP_TEST', 'A0': 'POT_F', 'A1': 'DELTA',
                 'A2': 'VBUS_S', 'A4': 'SDA', 'A5': 'SCL', 'AREF': 'AREF', 'GND0': 'GND', 'GND1': 'GND', '5V0': '+5V',
                 '1': 'TX', '0': 'RX'}
    c.comp('Subcircuit', 'Nano', (-40, -470), 'Logic_Symbol="false"', nano_nets,
           extra='<mainCompProps MainCompId="m328 TQFP-269" Frequency="16 MHz" Program="disparo_ep1.hex" '
                 'Auto_Load="false" saveEepr="true" SerialMon="-1" />')
    FUENTE(c, '+5V', (-250, -480), '+5V', '5 V')
    c.comp('Fixed Voltage', 'VBUS 17V', (-250, -420), 'Voltage="17 V" Out="true"', {'outnod': 'VBUS'}, show_val=True)
    R(c, 'R2', '47 kΩ', (-180, -370), 'VBUS', 'VBUS_S')
    R(c, 'R3', '10 kΩ', (-180, -330), 'VBUS_S', 'GND')
    C(c, 'C5', '100 nF', (-180, -290), 'VBUS_S', 'GND')
    POT(c, 'RV_ALFA', (-200, -220), '+5V', 'POT_ALFA', 'GND')
    R(c, 'R20', '1 kΩ', (-180, -170), 'POT_ALFA', 'POT_F')
    C(c, 'C11', '100 nF', (-180, -130), 'POT_F', 'GND')
    POT(c, 'RV1 delta', (-200, -70), '+5V', 'DELTA', 'GND', pos_ohm='5000 Ω')
    C(c, 'C12', '100 nF', (-180, -20), 'DELTA', 'GND')
    C(c, 'C10', '100 nF', (160, -490), 'AREF', 'GND')
    SW(c, 'ARMADO', (160, -420), '+5V', '+5V_PULSOS', cerrado=True)
    R(c, 'R24', '10 kΩ', (160, -370), '+5V_PULSOS', 'ARM_S')
    R(c, 'R25', '100 kΩ', (160, -330), 'ARM_S', 'GND')
    R(c, 'R23', '1 kΩ', (160, -290), '+5V_PULSOS', 'N_LED2')
    LED(c, 'LED2 ARMADO', 'Red', (290, -290), 'N_LED2', 'GND')
    SW(c, 'JP_POL', (160, -230), 'JP_POL', 'GND')
    SW(c, 'JP_TEST', (160, -180), 'JP_TEST', 'GND')
    R(c, 'R18', '1 kΩ', (160, -120), 'LED_SYNC', 'N_LED3')
    LED(c, 'LED3 SYNC', 'Green', (290, -120), 'N_LED3', 'GND')
    R(c, 'R19', '1 kΩ', (160, -70), 'LED_FALLA', 'N_LED4')
    LED(c, 'LED4 FALLA', 'Red', (290, -70), 'N_LED4', 'GND')
    R(c, 'R21', '4.7 kΩ', (160, -20), '+5V', 'SCL')
    R(c, 'R22', '4.7 kΩ', (160, 20), '+5V', 'SDA')
    c.comp('Ssd1306', 'OLED', (60, 150), 'Color="White" Width="128 _Px" Height="64 _Px" Rotate="true" '
                                        'Control_Code="60" Frequency="100 _KHz"', {'PinSda': 'SDA', 'PinSck': 'SCL'},
           show_val=False)
    c.comp('SerialTerm', 'Monitor', (-250, 60), 'Baudrate="115200 _Bauds" DataBits="8 _Bits" StopBits="1 _Bits" '
                                               'SerialMon="true"', {'pin0': 'RX', 'pin1': 'TX'}, show_val=False, hflip=-1)

    # ------------------------------------------------------------------ D. driver (ULN2003) y optoacopladores
    c.rect((440, -560), 700, 620, '#efe3f4')
    c.text((448, -552), 'D. DRIVER (ULN2003 -> NPN) Y OPTOACOPLADORES (PC817 -> LED + relé)', size=12)
    for k in range(4):
        y = -480 + k * 140
        n = k + 1
        R(c, f'Rb{n}', '2.7 kΩ', (500, y), f'CMD{n}', f'QB_{n}')
        NPN(c, f'U4.{n}', (580, y), f'QB_{n}', f'LK{n}', 'GND')
        R(c, f'R{25 + n}', '270 Ω', (680, y - 30), '+5V_PULSOS', f'LA_{n}')
        LED(c, f'U{4 + n} LED', 'Red', (780, y - 30), f'LA_{n}', f'LB_{n}')
        RELE(c, f'U{4 + n} opto', (880, y + 30), f'LB_{n}', f'LK{n}', f'OC{n}', 'COM_AIS')
        D(c, f'D{11 + n}', (1000, y + 14), f'ND{n}', f'OC{n}')
        R(c, f'R{29 + n}', '470 Ω', (1080, y - 30), f'ND{n}', f'P{n}')
        C(c, f'C{14 + n}', '2.2 nF', (1080, y + 30), f'ND{n}', 'COM_AIS')
    c.comp('Rail', 'COM_AIS', (1000, 20), 'ShowProp="Voltage" Voltage="0 V"', {'outnod': 'COM_AIS'})
    c.text((1040, 10), 'COM_AIS = COMMON del Mawdsley\'s\n(en la simulación va a tierra)', size=9, color='#404040')

    # ------------------------------------------------------------------ E. emulador de la tarjeta del Mawdsley's
    c.rect((1160, -560), 1060, 620, '#fbe7e7')
    c.text((1168, -552), 'E. EMULADOR DE LA TARJETA DEL MAWDSLEY\'S: pull-up de G, monoestable 2,5 ms, ráfaga 6 kHz, '
                         'AND y relé (como el MOC3021)', size=12)
    FUENTE(c, '+15V', (1200, -500), '+15V_M', '15 V')
    T555(c, 'RAFAGA 555', (1300, -520), 'GND', 'AST', 'BURST', '+15V_M', None, 'AST', 'AST_DIS', '+15V_M')
    R(c, 'Ra', '1 kΩ', (1480, -520), '+15V_M', 'AST_DIS')
    R(c, 'Rb', '11 kΩ', (1480, -480), 'AST_DIS', 'AST')
    C(c, 'Ca', '10 nF', (1480, -440), 'AST', 'GND')
    c.text((1560, -520), 'f = 1,44/((Ra+2Rb)Ca) = 6,26 kHz', size=9, color='#404040')
    for k in range(4):
        n = k + 1
        y = -380 + k * 110
        R(c, f'RPU{n}', '10 kΩ', (1200, y), '+15V_M', f'P{n}')
        T555(c, f'MONO{n}', (1300, y - 20), 'GND', f'P{n}', f'M{n}', '+15V_M', None, f'MK{n}', f'MK{n}', '+15V_M')
        R(c, f'Rm{n}', '22 kΩ', (1480, y - 20), '+15V_M', f'MK{n}')
        C(c, f'Cm{n}', '100 nF', (1480, y + 20), f'MK{n}', 'GND')
        R(c, f'RA{n}', '10 kΩ', (1600, y - 20), f'M{n}', f'BA{n}')
        NPN(c, f'QA{n}', (1680, y - 20), f'BA{n}', f'RC{n}', f'QM{n}')
        R(c, f'RB{n}', '10 kΩ', (1600, y + 30), 'BURST', f'BB{n}')
        NPN(c, f'QB{n}', (1680, y + 30), f'BB{n}', f'QM{n}', 'GND')
        R(c, f'Rled{n}', '820 Ω', (1800, y - 40), '+15V_M', f'RK{n}')
        RELE(c, f'MOC{n}', (1920, y - 10), f'RK{n}', f'RC{n}', f'AG{n}', f'G{n}', ion='0.008 A', ioff='0.004 A')
    c.text((1760, 20), 'Duración del monoestable: 1,1·Rm·Cm = 2,42 ms', size=9, color='#404040')

    # ------------------------------------------------------------------ F. puente de 4 SCR y carga
    c.rect((2240, -560), 640, 620, '#e3f1f1')
    c.text((2248, -552), 'F. PUENTE DE 4 SCR (TH1, TH3, TH4, TH6) Y CARGA', size=12)
    scr = 'GateRes="100 Ω" TrigCurr="0.01 A" HoldCurr="0.0082 A"'
    # canal: (tiristor, anodo, catodo, red de compuerta del emulador)
    puente = [('TH1', 'L', 'DCP', 1), ('TH3', 'GND', 'DCP', 2), ('TH4', 'DCN', 'L', 3), ('TH6', 'DCN', 'GND', 4)]
    for i, (th, a, k, ch) in enumerate(puente):
        y = -470 + i * 120
        c.comp('SCR', th, (2400, y), scr, {'lPin': a, 'rPin': k, 'gPin': f'G{ch}'}, show_val=False)
        R(c, f'RS{ch}', '470 Ω', (2300, y + 40), a, f'AG{ch}')
        R(c, f'RGK{ch}', '1 kΩ', (2520, y + 40), f'G{ch}', k)
    c.comp('Amperimeter', 'I carga', (2700, -460), '', {'lPin': 'DCP', 'rPin': 'CARGA', 'outnod': 'IO'}, show_val=False)
    R(c, 'R_CARGA', '100 Ω', (2720, -380), 'CARGA', 'DCN')
    c.comp('Voltimeter', 'Vo', (2700, -300), '', {'lPin': 'DCP', 'rPin': 'DCN'}, show_val=False)
    c.text((2640, -240), 'Canales: P1->TH1, P2->TH3, P3->TH4, P4->TH6\nN va a tierra. IO = corriente de la carga\n'
                         '(con R: vo = 100 * io).', size=9, color='#404040')

    # ------------------------------------------------------------------ G. instrumentos
    c.rect((-1400, 100), 1560, 420, '#f2f2f2')
    c.text((-1392, 108), 'G. INSTRUMENTOS (conectados por nombre de red)', size=12)
    osc = ('Basic_X="240 _Px" Basic_Y="180 _Px" BufferSize="600000" connectGnd="true" InputImped="1e+07 Ω" '
           'TimDiv="4000000000" TimPos="0,0,0,0," Trigger="0" Filter="0 V" AutoSC="4" Tracks="1" '
           'HideCh="false,false,false,false," VolPos="0,0,0,0,"')
    c.comp('Oscope', 'OSC1: ZC_OUT, CMD1, P1(G1), IO', (-1200, 260), osc + ' VolDiv="2,2,5,1," Tunnels="ZC_OUT,CMD1,P1,IO,"',
           show_val=False)
    c.comp('Oscope', 'OSC2: L, AC1F, M1, BURST', (-750, 260), osc + ' VolDiv="200,5,5,5," Tunnels="L,AC1F,M1,BURST,"',
           show_val=False)
    c.comp('LAnalizer', 'LOGICO', (-250, 300),
           'Basic_X="240 _Px" Basic_Y="180 _Px" BufferSize="100000" connectGnd="true" InputImped="1e+07 Ω" '
           'TimDiv="4000000000" TimPos="0" VolDiv="0.15" Conds="" Tunnels="ZC_OUT,CMD1,CMD2,CMD3,CMD4,M1,M2,BURST," '
           'Trigger="0" TimeStep="1000 _ps" AutoExport="false" TresholdR="2.5 V" '
           'Bus="false,false,false,false,false,false,false,false," TresholdF="2.5 V"', show_val=False)

    c.save(OUT)
    shutil.copy(HEX_SRC, os.path.join(AQUI, 'disparo_ep1.hex'))
    print('items:', len(c.items), '| tunnels:', len(c.tun), '| cables:', len(c.conns))


if __name__ == '__main__':
    main()
