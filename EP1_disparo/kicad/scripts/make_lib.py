# Crea la libreria de simbolos del proyecto (lib/Vumetro.kicad_sym):
#  - LM3915N: mismo encapsulado y pinout que el LM3914N de la libreria oficial (TI SNVS740B, pag. 1)
#  - +12VA / -12VA: simbolos de alimentacion para los rieles analogicos filtrados
import copy
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from sexpr import Q, parse, dump, find, findall  # noqa: E402

SYM = r"C:/Program Files/KiCad/10.0/share/kicad/symbols"
OUT = os.path.join(os.path.dirname(__file__), '..', 'lib', 'Vumetro.kicad_sym')


def get(lib, name):
    tree = parse(open(os.path.join(SYM, lib + '.kicad_sym'), encoding='utf-8').read())
    for s in findall(tree, 'symbol'):
        if s[1] == name:
            return copy.deepcopy(s)
    raise KeyError(name)


def rename(sym, old, new, props):
    sym[1] = Q(new)
    for x in sym:
        if isinstance(x, list) and x and x[0] == 'symbol':
            x[1] = Q(str(x[1]).replace(old + '_', new + '_', 1))
        if isinstance(x, list) and x and x[0] == 'property' and str(x[1]) in props:
            x[2] = Q(props[str(x[1])])
    return sym


lm = rename(get('Driver_LED', 'LM3914N'), 'LM3914N', 'LM3915N', {
    'Value': 'LM3915N',
    'Footprint': 'Package_DIP:DIP-18_W7.62mm_Socket',
    'Datasheet': 'https://www.ti.com/lit/ds/symlink/lm3915.pdf',
    'Description': 'Driver de 10 LEDs, escala logaritmica 3 dB/paso (30 dB), modo barra/punto, DIP-18',
    'ki_keywords': 'LED driver bar dot logarithmic VU',
})


def power_sym(src, new):
    s = rename(get('power', src), src, new, {'Value': new, 'Description': f'Simbolo de alimentacion "{new}"'})
    for sub in findall(s, 'symbol'):
        for p in findall(sub, 'pin'):
            nm = find(p, 'name')
            if nm:
                nm[1] = Q(new)
    return s


lib = ['kicad_symbol_lib', ['version', '20251024'], ['generator', Q('vumetro_make_lib')],
       ['generator_version', Q('10.0')], lm, power_sym('+12V', '+12VA'), power_sym('-12V', '-12VA')]
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8', newline='\n') as f:
    f.write(dump(lib) + '\n')
print('escrito', os.path.abspath(OUT))
