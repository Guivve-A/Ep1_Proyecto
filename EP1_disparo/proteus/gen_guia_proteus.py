# Genera la guia de armado del proyecto de Proteus (EP1) a partir del netlist REAL de KiCad.
# Uso: python gen_guia_proteus.py  ->  guia_proteus.pdf y netlist_proteus_etapa2.csv
# Las conexiones de la etapa 2 salen de kicad/disparo/disparo.net: no se transcriben a mano.
import csv
import math
import os
import re
import shutil
import subprocess

AQUI = os.path.dirname(os.path.abspath(__file__))
NET = os.path.join(AQUI, '..', 'kicad', 'disparo', 'disparo.net')
BUILD = os.path.join(AQUI, 'build')

# ------------------------------------------------------------------ netlist de KiCad
def leer_netlist():
    s = open(NET, encoding='utf-8').read()
    comps = dict(re.findall(r'\(comp\s+\(ref "([^"]+)"\)\s*\(value "([^"]*)"', s))
    body = s[s.find('(nets'):]
    nets = []
    for m in re.finditer(r'\(net\s+\(code "?\d+"?\)\s+\(name "([^"]*)"\)(.*?)(?=\n\t\t\(net\s|\Z)', body, re.S):
        nodes = re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"\)', m.group(2))
        nets.append((m.group(1), nodes))
    return comps, nets


# Nano (Module:Arduino_Nano) -> ATmega328P DIP-28 de Proteus
NANO = {
    '1': ('3', 'PD1/TXD'), '2': ('2', 'PD0/RXD'), '3': ('1', 'RESET'), '4': ('GND', 'GND'), '5': ('4', 'PD2'),
    '6': ('5', 'PD3'), '7': ('6', 'PD4'), '8': ('11', 'PD5'), '9': ('12', 'PD6'), '10': ('13', 'PD7'),
    '11': ('14', 'PB0/ICP1'), '12': ('15', 'PB1'), '13': ('16', 'PB2'), '14': ('17', 'PB3'), '15': ('18', 'PB4'),
    '16': ('19', 'PB5'), '17': (None, '3V3'), '18': ('21', 'AREF'), '19': ('23', 'PC0/ADC0'), '20': ('24', 'PC1/ADC1'),
    '21': ('25', 'PC2/ADC2'), '22': ('26', 'PC3/ADC3'), '23': ('27', 'PC4/SDA'), '24': ('28', 'PC5/SCL'),
    '25': (None, 'A6'), '26': (None, 'A7'), '27': ('VCC', 'VCC y AVCC'), '28': ('1', 'RESET'), '29': ('GND', 'GND'),
    '30': (None, 'VIN'),
}
NANO_NOMBRE = {'1': 'D1/TX', '2': 'D0/RX', '3': 'RESET', '5': 'D2', '6': 'D3', '7': 'D4', '8': 'D5', '9': 'D6',
               '10': 'D7', '11': 'D8', '12': 'D9', '13': 'D10', '14': 'D11', '15': 'D12', '16': 'D13', '18': 'AREF',
               '19': 'A0', '20': 'A1', '21': 'A2', '22': 'A3', '23': 'A4/SDA', '24': 'A5/SCL', '25': 'A6', '26': 'A7',
               '27': '+5V', '29': 'GND', '4': 'GND'}

# Pines con nombre para los integrados
PIN = {
    'U2': {'1': 'OUT1', '2': 'IN1-', '3': 'IN1+', '4': 'GND', '5': 'IN2+', '6': 'IN2-', '7': 'OUT2', '8': 'VCC'},
    'U1': {'1': 'IN', '2': 'GND', '3': 'OUT'},
    'U4': {**{str(i): f'{i}B' for i in range(1, 8)}, '8': 'GND', '9': 'COM', **{str(17 - i): f'{i}C' for i in range(1, 8)}},
    'PC817': {'1': 'A', '2': 'K', '3': 'E', '4': 'C'},
    'D': {'1': 'K', '2': 'A'},
    'LED': {'1': 'K', '2': 'A'},
    'CP': {'1': '+', '2': '-'},
    'POT': {'1': 'extremo', '2': 'cursor', '3': 'extremo'},
}

# Fuera de la simulacion (crowbar, protecciones, puntos de prueba, mecanica) o reemplazados
FUERA = {'Q1', 'Q2', 'U9', 'R4', 'R5', 'R6', 'R7', 'R8', 'R9', 'R10', 'C6', 'D5', 'D6', 'F1', 'D7', 'J5', 'J8',
         'H1', 'H2', 'H3', 'H4'}
REEMPLAZO = {
    'J1': 'VSINE "VSYNC" (18,51 V pico, 60 Hz, fase 0): + en AC1, - en AC2',
    'J2': 'hacia el emulador del Mawdsley\'s (etapa 3) o hacia pull-ups de 10 k a +15 V (etapa 2)',
    'J3': 'POT-HG 10 k "RV_ALFA": extremos a +5V_MCU y GND, cursor a R20',
    'J4': 'SWITCH "ARMADO" entre +5V y +5V_PULSOS',
    'J6': 'SWITCH "JP_POL" entre JP_POL y GND',
    'J7': 'SWITCH "JP_TEST" entre JP_TEST y GND',
}
PROTEUS = {  # nombre de la pieza en la libreria de Proteus
    'R': 'RES', 'C': 'CAP', 'CP': 'CAP-ELEC', '1N4007': '1N4007', '1N4148': '1N4148', 'BAT85': 'BAT85 (o 1N5711)',
    'P6KE22CA': 'P6KE22CA (opcional)', 'L7805': '7805', 'LM393': 'LM393', 'ULN2003A': 'ULN2003A', 'PC817': 'PC817 (o 4N25)',
    'Arduino Nano': 'ATMEGA328P', 'RV': 'POT-HG', 'LED': 'LED-GREEN / LED-RED',
}
POLAR = {'C1', 'C3', 'C13'}


def pieza(ref, val):
    if ref.startswith('R') and not ref.startswith('RV'):
        return 'RES'
    if ref.startswith('RV'):
        return 'POT-HG'
    if ref.startswith('C'):
        return 'CAP-ELEC' if ref in POLAR else 'CAP'
    if ref.startswith('LED'):
        return 'LED-GREEN' if 'VERDE' in val.upper() else 'LED-RED'
    return PROTEUS.get(val, val)


def pin_txt(ref, pin, val):
    if ref == 'U3':
        at, fn = NANO[pin]
        if at is None:
            return None
        nano = NANO_NOMBRE.get(pin, pin)
        return f'ATmega:{at} ({fn}; Nano {nano})' if at not in ('VCC', 'GND') else f'ATmega {at}'
    if ref in ('U1', 'U2', 'U4'):
        return f'{ref}:{pin} ({PIN[ref][pin]})'
    if ref.startswith('U') and val == 'PC817':
        return f'{ref}:{pin} ({PIN["PC817"][pin]})'
    if ref.startswith('LED'):
        return f'{ref}:{PIN["LED"][pin]}'
    if ref.startswith('D'):
        return f'{ref}:{PIN["D"][pin]}'
    if ref in POLAR:
        return f'{ref}:{PIN["CP"][pin]}'
    if ref.startswith('RV') or ref == 'J3':
        return f'{ref}:{PIN["POT"][pin]}'
    return ref


def etapa2(comps, nets):
    filas = []
    for name, nodes in nets:
        if name.startswith('unconnected'):
            continue
        n = name.lstrip('/')
        if n in ('CB_REF',) or n.startswith('Net-(Q') or n.startswith('Net-(U9') or n.startswith('Net-(U2B'):
            pass
        partes = []
        for ref, pin in nodes:
            if ref in FUERA or ref.startswith('TP'):
                continue
            if ref in REEMPLAZO:
                partes.append(f'[{ref}]')
                continue
            t = pin_txt(ref, pin, comps.get(ref, ''))
            if t:
                partes.append(t)
        if n == 'AC1':
            n = 'AC1 = AC1F (F1 puenteado)'
        if n == '+5V':
            partes.append('(+5V_MCU: D7 puenteado)')
        if len([p for p in partes if not p.startswith('(')]) >= 1:
            filas.append((n, partes))
    # el lado AC1/AC1F se unen: se muestran juntas
    return filas


def lista_partes(comps):
    grupos = {}
    for ref, val in comps.items():
        if ref in FUERA or ref.startswith('TP') or ref in REEMPLAZO:
            continue
        key = (pieza(ref, val), val if ref != 'U3' else '16 MHz, disparo_ep1.elf')
        grupos.setdefault(key, []).append(ref)
    out = []
    for (pz, val), refs in sorted(grupos.items(), key=lambda kv: kv[0]):
        refs.sort(key=lambda r: (re.sub(r'\d', '', r), int(re.sub(r'\D', '', r) or 0)))
        out.append((pz, val, ', '.join(refs), len(refs)))
    return out


# ------------------------------------------------------------------ calculos del emulador
def emulador():
    Rm, Cm = 22e3, 100e-9
    t_mono = 1.1 * Rm * Cm
    R1, R2, Ca = 1e3, 11e3, 10e-9
    f_ast = 1.44 / ((R1 + 2 * R2) * Ca)
    duty = (R1 + R2) / (R1 + 2 * R2)
    I_led = (15 - 1.2 - 2 * 0.2) / 820
    return dict(t_mono=t_mono, f_ast=f_ast, duty=duty, I_led=I_led)


def esc(s):
    return (s.replace('\\', r'\textbackslash{}').replace('_', r'\_').replace('&', r'\&').replace('%', r'\%')
             .replace('#', r'\#').replace('{slash}', '/').replace('~', r'\textasciitilde{}'))


def main():
    comps, nets = leer_netlist()
    filas = etapa2(comps, nets)
    partes = lista_partes(comps)
    E = emulador()
    os.makedirs(BUILD, exist_ok=True)
    with open(os.path.join(AQUI, 'netlist_proteus_etapa2.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['Red', 'Conexiones (pieza:pin)'])
        for n, p in filas:
            w.writerow([n, ' | '.join(p)])
    tab_red = '\n'.join(r'\texttt{%s} & %s \\ \midrule' % (esc(n), esc(' · '.join(p))) for n, p in filas)
    tab_partes = '\n'.join(r'%s & %s & %s & %d \\' % (esc(a), esc(b), esc(c), d) for a, b, c, d in partes)
    tab_reemp = '\n'.join(r'%s & %s \\' % (k, esc(v)) for k, v in REEMPLAZO.items())
    tpl = open(os.path.join(AQUI, 'guia_proteus_plantilla.tex'), encoding='utf-8').read()
    rep = {
        'TABLA_RED': tab_red, 'TABLA_PARTES': tab_partes, 'TABLA_REEMPLAZO': tab_reemp,
        'T_MONO': ('%.2f' % (E['t_mono'] * 1e3)).replace('.', ','), 'F_AST': ('%.2f' % (E['f_ast'] / 1e3)).replace('.', ','),
        'DUTY': '%.0f' % (E['duty'] * 100), 'I_LED': ('%.1f' % (E['I_led'] * 1e3)).replace('.', ','),
        'N_REDES': str(len(filas)), 'N_OMITIDOS': str(len(FUERA)),
        'T_RAMPA': ('%.2f' % ((170 - 60) / 60)).replace('.', ','),
    }
    for k, v in rep.items():
        tpl = tpl.replace('@@' + k + '@@', v)
    left = re.findall(r'@@\w+@@', tpl)
    assert not left, left
    tex = os.path.join(BUILD, 'guia_proteus.tex')
    open(tex, 'w', encoding='utf-8').write(tpl)
    for _ in range(2):
        r = subprocess.run(['pdflatex', '-interaction=nonstopmode', '-halt-on-error', 'guia_proteus.tex'], cwd=BUILD,
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
    errs = [l for l in r.stdout.splitlines() if l.startswith('!')]
    print('errores LaTeX:', errs)
    if os.path.exists(os.path.join(BUILD, 'guia_proteus.pdf')):
        shutil.copy(os.path.join(BUILD, 'guia_proteus.pdf'), os.path.join(AQUI, 'guia_proteus.pdf'))
    print('redes etapa 2:', len(filas), '| grupos de partes:', len(partes), '| emulador:', E)


if __name__ == '__main__':
    main()
