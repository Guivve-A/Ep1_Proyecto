# Genera la memoria tecnica (LaTeX -> PDF) a partir de la plantilla y de los resultados reales:
# calculos/calculos.json, firmware/test/resultados_pruebas.txt, firmware/compilacion.txt,
# reportes de ERC/DRC y BOM de KiCad, renders del PCB. Uso: python gen_memoria.py
import csv
import json
import math
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
KI = os.path.join(ROOT, 'kicad')
VER = os.path.join(ROOT, 'verificacion')
CLI = r"C:/Program Files/KiCad/10.0/bin/kicad-cli.exe"
OUT = os.path.join(HERE, 'build')
os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.join(KI, 'scripts'))
from common import DATE, REV  # noqa: E402

MESES = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre',
         'noviembre', 'diciembre']
GERBER_JSON = os.path.join(VER, 'gerber_vs_netlist_rev%s.json' % REV)
REV_JSON = os.path.join(VER, 'rev1.0_vs_rev%s.json' % REV)


def f(x, d=2):
    return (('%.' + str(d) + 'f') % x).replace('.', ',')


def calc():
    return json.load(open(os.path.join(ROOT, 'calculos', 'calculos.json'), encoding='utf-8'))


# ------------------------------------------------------------------ figuras TikZ calculadas
def fig_tiempos(alfa=60.0):
    T = 1000 / 60.0
    sx, sy = 7.0 / (2 * T), 1.0            # cm por ms
    L = []
    L.append(r'\begin{tikzpicture}[font=\scriptsize,>=Stealth]')
    rows = [('$v_s$', 0), ('ZC', -1.6), ('P1+P4', -2.7), ('P2+P3', -3.5), ('Ráfaga G', -4.4), ('$v_o$ (R)', -5.6)]
    for name, y in rows:
        L.append(r'\node[anchor=east] at (-0.1,%.2f) {%s};' % (y, name))
        L.append(r'\draw[gray!60] (0,%.2f) -- (%.2f,%.2f);' % (y, 2 * T * sx + 0.2, y))
    pts = ' '.join('(%.3f,%.3f)' % (t * sx, 0.7 * math.sin(2 * math.pi * t / T)) for t in [i * 2 * T / 200 for i in range(201)])
    L.append(r'\draw[thick,azulp] plot coordinates {%s};' % pts)
    # comparador
    L.append(r'\draw[thick,verdep] (0,-1.6) -- (0,-1.1) -- (%.3f,-1.1) -- (%.3f,-1.6) -- (%.3f,-1.6) -- (%.3f,-1.1) -- (%.3f,-1.1) -- (%.3f,-1.6);'
             % (T / 2 * sx, T / 2 * sx, T * sx, T * sx, 1.5 * T * sx, 1.5 * T * sx))
    ta = alfa / 180 * T / 2
    pw = 0.2
    for k in range(4):
        t0 = k * T / 2 + ta
        y = -2.7 if k % 2 == 0 else -3.5
        L.append(r'\draw[thick,granate] (%.3f,%.2f) rectangle (%.3f,%.2f);' % (t0 * sx, y, (t0 + pw) * sx + 0.03, y + 0.45))
        L.append(r'\fill[orange!60] (%.3f,-4.4) rectangle (%.3f,-4.0);' % (t0 * sx, (t0 + 2.5) * sx))
        # tension en la carga: |v| desde alfa hasta el cruce
        seg = [(t0 + i * (T / 2 - ta) / 40) for i in range(41)]
        pv = ' '.join('(%.3f,%.3f)' % (t * sx, -5.6 + 0.7 * abs(math.sin(2 * math.pi * t / T))) for t in seg)
        L.append(r'\draw[thick,azulp] (%.3f,-5.6) -- plot coordinates {%s};' % (seg[0] * sx, pv))
    L.append(r'\draw[<->] (0,0.95) -- node[above]{$t_\alpha = %s$ ms} (%.3f,0.95);' % (f(ta, 2), ta * sx))
    L.append(r'\draw[dashed] (%.3f,1.0) -- (%.3f,-5.8);' % (ta * sx, ta * sx))
    L.append(r'\node[anchor=west] at (%.2f,-4.2) {2,5 ms (Mawdsley\'s)};' % (2 * T * sx + 0.25))
    L.append(r'\end{tikzpicture}')
    return '\n'.join(L)


def fig_vdc(V=267.0):
    sx, sy = 7.0 / 180, 4.0 / 250
    L = [r'\begin{tikzpicture}[font=\scriptsize]']
    L.append(r'\draw[->] (0,0) -- (7.3,0) node[right]{$\alpha$ (grados)};')
    L.append(r'\draw[->] (0,-3.9) -- (0,4.3) node[above]{$V_{dc}$ (V)};')
    for a in range(0, 181, 30):
        L.append(r'\draw (%.3f,0.08) -- (%.3f,-0.08) node[below]{%d};' % (a * sx, a * sx, a))
    for v in (-200, -100, 100, 200):
        L.append(r'\draw (0.08,%.3f) -- (-0.08,%.3f) node[left]{%d};' % (v * sy, v * sy, v))
    vr = ' '.join('(%.3f,%.3f)' % (a * sx, math.sqrt(2) * V / math.pi * (1 + math.cos(math.radians(a))) * sy) for a in range(0, 181, 3))
    vl = ' '.join('(%.3f,%.3f)' % (a * sx, 2 * math.sqrt(2) * V / math.pi * math.cos(math.radians(a)) * sy) for a in range(0, 181, 3))
    L.append(r'\draw[very thick,azulp] plot coordinates {%s};' % vr)
    L.append(r'\draw[very thick,granate,dashed] plot coordinates {%s};' % vl)
    L.append(r'\fill[black] (%.3f,%.3f) circle (2pt) node[above right]{Práctica 2: 234,5 V a $18^\circ$};' % (18 * sx, 234.5 * sy))
    L.append(r'\node[azulp,anchor=west] at (4.3,3.2) {carga R};')
    L.append(r'\node[granate,anchor=west] at (4.3,2.7) {carga muy inductiva};')
    L.append(r'\end{tikzpicture}')
    return '\n'.join(L)


# ------------------------------------------------------------------ tablas
def tabla_puente(R):
    L = [r'\begin{center}\begin{tabular}{@{}rrrr@{}}\toprule',
         r'$\alpha$ (grados) & $t_\alpha$ (ms) & $V_{dc}$ carga R (V) & $V_{dc}$ carga L (V)\\\midrule']
    for r in R['tabla_puente']:
        L.append(r'%d & %s & %s & %s\\' % (r['alfa'], f(r['t_ms'], 3), f(r['Vdc_R'], 1), f(r['Vdc_L'], 1)))
    L.append(r'\bottomrule\end{tabular}\end{center}')
    return '\n'.join(L)


def tabla_valid():
    V = 267.0
    L = [r'\begin{center}\begin{tabular}{@{}cccccc@{}}\toprule',
         r'$\alpha$ pantalla & $t_\alpha$ esperado (ms) & $t_\alpha$ medido & $V_{dc}$ esperado, R (V) & $V_{dc}$ medido & Error\\\midrule']
    for a in (30, 60, 90, 120, 150):
        L.append(r'$%d^\circ$ & %s & & %s & & \\' % (a, f(a / 360 * 1000 / 60, 3), f(math.sqrt(2) * V / math.pi * (1 + math.cos(math.radians(a))), 1)))
    L.append(r'\bottomrule\end{tabular}\end{center}')
    return '\n'.join(L)


def tabla_pruebas():
    t = open(os.path.join(ROOT, 'firmware', 'test', 'resultados_pruebas.txt'), encoding='utf-8', errors='ignore').read()
    secs = re.findall(r'^(\d+)\) (.+)$', t, re.M)
    tot = re.search(r'(\d+) verificaciones, (\d+) fallas', t)
    L = [r'\begin{center}\begin{tabular}{@{}rl@{}}\toprule', r'N.º & Caso probado en PC (test\_core.cpp)\\\midrule']
    for n, name in secs:
        L.append(r'%s & %s\\' % (n, name.replace('_', r'\_')))
    L.append(r'\midrule & \textbf{%s verificaciones, %s fallas}\\\bottomrule\end{tabular}\end{center}' % tot.groups())
    return '\n'.join(L), tot.groups()


def tabla_conex():
    rows = [('P1', 'Pulso del semiciclo positivo', 'G1 (TH1, superior en S1)'),
            ('P4', 'Pulso del semiciclo positivo', 'G6 (TH6, inferior en S0)'),
            ('P2', 'Pulso del semiciclo negativo', 'G3 (TH3, superior en S0)'),
            ('P3', 'Pulso del semiciclo negativo', 'G4 (TH4, inferior en S1)'),
            ('COM', 'Común aislado de las salidas', 'COMMON (borne central del hexágono P)')]
    L = [r'\begin{center}\begin{tabular}{@{}lll@{}}\toprule',
         r'Borne J2 & Función & Borne del Mawdsley\textquotesingle s (gris izquierdo del grupo G)\\\midrule']
    for a, b, c in rows:
        L.append(r'%s & %s & %s\\' % (a, b, c))
    L.append(r'\bottomrule\end{tabular}\end{center}')
    return '\n'.join(L)


def tabla_puente_conex():
    """Puente totalmente controlado con los bornes del panel (Practicas 1 y 2: TH1 en A10/A4, D4 en C1/C7)."""
    rows = [('B1 (S1 de T2)', 'A10 (ánodo de TH1) y C4 (cátodo de TH4)'),
            ('B0 (S0 de T2)', 'A11 (ánodo de TH3) y C5 (cátodo de TH6)'),
            ('A4 y A5 (cátodos de TH1 y TH3)', 'M (positivo del bus DC)'),
            ('C10 y C11 (ánodos de TH4 y TH6)', 'N (negativo del bus DC)'),
            ('Carga', 'Entre las salidas 1 y 6, a través del breaker DC')]
    L = [r'\begin{center}\begin{tabular}{@{}ll@{}}\toprule', r'Borne & Se conecta a\\\midrule']
    for a, b in rows:
        L.append(r'%s & %s\\' % (a, b))
    L.append(r'\bottomrule\end{tabular}\end{center}')
    return '\n'.join(L)


UNIDAD = {'Rizado admisible 105 C, 120 Hz': 'A', 'IHOLD a 20 C': 'A', 'RthJC TO-220': 'C/W', 'TJ max (L78xxC)': 'C',
          'Iref max + II(dev) max': 'A', 'Imin max (regulacion)': 'A', 'IGT max (VD 12 V, RL 33 ohm)': 'A',
          'hFE min a IC 10 mA, VCE 1 V': '', 'Corriente de inyeccion max a VCC = 5 V': 'A',
          'tr, tf max (VCE 2 V, IC 2 mA, RL 100 ohm)': 's', 'IC min rango C (IF 5 mA, VCE 5 V)': 'A',
          'Perdida de emision del LED a 5 anos': '%', 'Funde en <= 3 s con 20 W (1 ohm a 15 k)': 'W'}


def valor_si(v, u):
    """Valor con prefijo SI y coma decimal; las tensiones sin unidad declarada son voltios."""
    if isinstance(v, str):
        return v
    if u == '%':
        return '%s~\\%%' % f(v * 100, 0)
    if u == '':
        return f(v, 0)
    if u == 'C/W':
        return '%s~\\si{\\celsius\\per\\watt}' % f(v, 0)
    if u == 'C':
        return '%s~\\si{\\celsius}' % f(v, 0)
    for k, p in ((1e-6, '\\micro'), (1e-3, '\\milli'), (1, '')):
        if abs(v) < k * 1000 or k == 1:
            num = v / k
            dec = 0 if abs(num - round(num)) < 1e-9 else (1 if abs(num * 10 - round(num * 10)) < 1e-9 else 3)
            return '\\SI{%s}{%s%s}' % (f(num, dec), p, {'A': '\\ampere', 's': '\\second', 'W': '\\watt'}[u])
    return str(v)


def tabla_hojas(C):
    esc = lambda x: x.replace('_', r'\_').replace('%', r'\%').replace('&', r'\&').replace('#', r'\#')  # noqa: E731
    L = [r'{\small\begin{longtable}{@{}p{3.3cm}p{4.6cm}p{1.9cm}p{5.4cm}@{}}\toprule',
         r'Pieza & Parámetro (peor caso) & Valor & Fuente\\\midrule\endfirsthead',
         r'\toprule Pieza & Parámetro (peor caso) & Valor & Fuente\\\midrule\endhead']
    for h in C['hojas_de_datos']:
        u = UNIDAD.get(h['parametro'], 'V')
        v = h['valor'] if isinstance(h['valor'], str) else (valor_si(h['valor'], u) if u != 'V' else r'\SI{%s}{\volt}' % f(h['valor'], 3 if h['valor'] < 3 else 2))
        L.append(r'%s & %s & %s & %s\\' % (esc(h['pieza']), esc(h['parametro']), v, esc(h['fuente'])))
    L.append(r'\bottomrule\end{longtable}}')
    return '\n'.join(L)


def tabla_supuestos(C):
    esc = lambda x: x.replace('_', r'\_').replace('%', r'\%').replace('&', r'\&')  # noqa: E731
    L = [r'{\small\begin{longtable}{@{}p{5.2cm}p{1.6cm}p{8.4cm}@{}}\toprule',
         r'Supuesto & Valor & Por qué y cómo se verifica\\\midrule\endfirsthead',
         r'\toprule Supuesto & Valor & Por qué y cómo se verifica\\\midrule\endhead']
    for s in C['supuestos']:
        L.append(r'%s & %s & %s\\' % (esc(s['parametro']), f(s['valor'], 3 if s['valor'] < 1 else 2), esc(s['motivo'])))
    L.append(r'\bottomrule\end{longtable}}')
    return '\n'.join(L)


def fecha_larga(iso):
    a, m, d = (int(x) for x in iso.split('-'))
    return '%d de %s de %d' % (d, MESES[m - 1], a)


def verif_gerber():
    if not os.path.exists(GERBER_JSON):
        return 'pendiente de ejecutar \\path{verificacion/verificar_gerber.py}.'
    r = json.load(open(GERBER_JSON, encoding='utf-8'))
    auto = r['autoprueba']
    return (r'%d redes y %d agujeros metalizados; %d redes abiertas y %d cortos. La autoprueba inyecta un corto y un '
            r'corte, y los detecta (%s).' % (r['redes'], r['agujeros_metalizados_drill'], len(r['redes_abiertas']),
                                            len(r['cortos_entre_redes']),
                                            'superada' if auto['corto_detectado'] and auto['redes_abiertas_detectadas']
                                            else 'NO superada'))


def rev_comparacion():
    if not os.path.exists(REV_JSON):
        return ''
    r = json.load(open(REV_JSON, encoding='utf-8'))['archivos']
    pth = next(v for k, v in r.items() if k.endswith('PTH.drl') and 'NPTH' not in k)
    cobre = []
    for k, v in sorted(r.items()):
        if k.endswith(('.gtl', '.gbl', '.gts', '.gbs')):
            px = 0 if v['igual_sin_cabecera'] else v['render']['agregados'] + v['render']['quitados']
            cobre.append(px)
    px = max(cobre)
    return (r'Comparada con la revisión 1.0, que se validó también en Altium CAMtastic, cambian solo %d agujeros '
            r'(los de J1, J2 y U1) y la serigrafía. Al dibujar las capas de cobre y de máscara a '
            r'\SI{0,05}{\milli\meter} por píxel, las dos revisiones difieren en %s: el cobre es el mismo.'
            % (len(pth['cambios']), 'ningún píxel' if px == 0 else '1 píxel' if px == 1 else '%d píxeles' % px))


def tabla_fallas():
    rows = [('El LED de 5 V está apagado', 'Transformador o fusible del primario; F1 disparado (desenergiza 1 minuto); TP1 = VBUS'),
            ('SYNC parpadea y no queda fijo', 'No llega la señal del secundario: revisa J1 y mide TP4; red fuera de 54--66 Hz'),
            ('SYNC fijo pero no hay salida', 'ARMADO en SEGURO; el LED rojo debe encenderse; revisa J4 y el cable del interruptor'),
            ('Conduce solo un semiciclo', 'Mapeo de P1--P4 a G equivocado o falta un cable; revisa la tabla de conexiones'),
            ('Conducción en el semiciclo equivocado', 'Polaridad del transformador invertida: coloca JP\\_POL'),
            ('$\\alpha$ medido distinto al de la pantalla', 'Calibra $\\delta$ con RV1; recuerda que la ráfaga del equipo tiene saltos de 0,16 ms'),
            ('La pantalla dice FALLA BUS DC', 'Tensión del secundario fuera de 9--27 V: ¿primario a 220 V? Desconecta y revisa'),
            ('La pantalla dice RED EN PRUEBA', 'JP\\_TEST colocado con la red conectada: quita el puente y reinicia')]
    L = [r'\begin{center}\begin{tabularx}{\linewidth}{@{}p{0.34\linewidth}X@{}}\toprule', r'Síntoma & Causa probable y acción\\\midrule']
    for a, b in rows:
        L.append(r'%s & %s\\' % (a, b))
    L.append(r'\bottomrule\end{tabularx}\end{center}')
    return '\n'.join(L)


def tabla_bom():
    sch = os.path.join(KI, 'disparo', 'disparo.kicad_sch')
    csvp = os.path.join(OUT, 'bom.csv')
    subprocess.run([CLI, 'sch', 'export', 'bom', '--fields', 'Reference,Value,Especificacion,${QUANTITY}',
                    '--labels', 'Ref,Valor,Especificacion,Cant', '--group-by', 'Value,Especificacion,Footprint',
                    '--ref-range-delimiter', '', '--exclude-dnp', '-o', csvp, sch], capture_output=True)
    rows = list(csv.reader(open(csvp, encoding='utf-8')))[1:]
    L = [r'{\small\begin{longtable}{@{}p{3.2cm}p{2.4cm}p{8.4cm}r@{}}\toprule',
         r'Referencias & Valor & Especificación & Cant.\\\midrule\endfirsthead',
         r'\toprule Referencias & Valor & Especificación & Cant.\\\midrule\endhead']
    tot = 0
    for ref, val, spec, q in rows:
        if not q.strip():
            continue
        tot += int(q)
        esc = lambda x: x.replace('_', r'\_').replace('%', r'\%').replace('&', r'\&').replace('#', r'\#')
        L.append(r'%s & %s & %s & %s\\' % (esc(ref.replace(',', ', ')), esc(val), esc(spec), q))
    L.append(r'\bottomrule\multicolumn{3}{r}{Total de componentes en la placa} & %d\\\end{longtable}}' % tot)
    return '\n'.join(L), tot


def reportes():
    d = os.path.join(KI, 'disparo')
    erc = drc = unc = '?'
    p = os.path.join(d, 'disparo_erc.json')
    if os.path.exists(p):
        r = json.load(open(p, encoding='utf-8'))
        erc = str(sum(len(s.get('violations', [])) for s in r.get('sheets', [])))
    p = os.path.join(d, 'disparo_drc.json')
    if os.path.exists(p):
        r = json.load(open(p, encoding='utf-8'))
        drc = str(len(r.get('violations', [])))
        unc = str(len(r.get('unconnected_items', [])))
    return erc, drc, unc


def aislamiento():
    p = os.path.join(KI, 'disparo', 'disparo_aislamiento.json')
    if not os.path.exists(p):
        return 'pendiente de ejecutar.'
    r = json.load(open(p, encoding='utf-8'))
    dm = r['distancia_minima_mm']
    op = min(r['separacion_pads_opto_mm'].values())
    ag = min(r['cobre_mas_cercano_a_agujero_mm'].values())
    return (r'distancia mínima entre el cobre no aislado y el aislado de \SI{%s}{\milli\meter} en F.Cu y '
            r'\SI{%s}{\milli\meter} en B.Cu (criterio: al menos \SI{7,5}{\milli\meter}; el mínimo en F.Cu está en las pistas que salen de los pads de los PC817). Los únicos que cruzan son los '
            r'PC817, con \SI{%s}{\milli\meter} entre los bordes de sus pads de entrada y de salida, más la ranura. Hay %d '
            r'ranuras y el cobre más cercano a un agujero de montaje está a \SI{%s}{\milli\meter} de su centro. '
            r'Resultado: \textbf{%s}.' % (f(dm['F.Cu']), f(dm['B.Cu']), f(op), r['ranuras'], f(ag),
                                          'cumple' if r['cumple'] else 'NO cumple'))


def main():
    C = calc()
    R = C['resultados']
    chk = C['verificaciones']
    tp, (ntest, nfail) = tabla_pruebas()
    bom, ntot = tabla_bom()
    erc, drc, unc = reportes()
    comp = open(os.path.join(ROOT, 'firmware', 'compilacion.txt'), encoding='utf-8', errors='ignore').read()
    m = re.search(r'usa (\d+) bytes', comp)
    flash = m.group(1) if m else '?'
    img = lambda n: os.path.join(KI, 'salidas', n).replace('\\', '/')
    has = lambda n: os.path.exists(os.path.join(KI, 'salidas', n))
    portada = (r'\includegraphics[width=0.8\linewidth]{%s}\par' % img('disparo_render_iso.png')) if has('disparo_render_iso.png') else ''
    figpcb = ''
    if has('disparo_render_top.png'):
        figpcb = (r'\begin{figure}[H]\centering\includegraphics[width=0.92\linewidth]{%s}' % img('disparo_render_top.png') +
                  r'\caption{Render de la cara superior (KiCad). A la derecha de la línea a trazos está el lado aislado.}\end{figure}')
    if has('disparo_cobre.png'):
        figpcb += (r'\begin{figure}[H]\centering\includegraphics[width=0.92\linewidth]{%s}' % img('disparo_cobre.png') +
                   r'\caption{Cobre de las dos capas (rojo: superior; azul: inferior), zonas y ranuras de aislamiento.}\end{figure}')
    esq = os.path.join(KI, 'salidas', 'esquematicos', 'disparo_esquematico.pdf').replace('\\', '/')
    # el anexo entra al indice con addtotoc: un \section* propio quedaria solo en una pagina, porque
    # \includepdf siempre empieza pagina nueva
    anexo = (r'\includepdf[pages=1,landscape=false,fitpaper=false,scale=0.95,angle=90,'
             r'addtotoc={1,section,1,Anexo: esquemático,anexo}]{%s}' % esq)
    rep = {
        'FECHA': fecha_larga(DATE), 'REV': REV, 'PORTADA_IMG': portada,
        'GERBER_VERIF': verif_gerber(), 'REV_COMPARACION': rev_comparacion(),
        'TABLA_PUENTE_CONEX': tabla_puente_conex(),
        'TABLA_HOJAS': tabla_hojas(C), 'TABLA_SUPUESTOS': tabla_supuestos(C),
        'N_CHECKS': str(len(chk)), 'N_CHECKS_OK': str(sum(1 for c in chk if c['ok'])),
        'N_TESTS': ntest, 'N_FAILS': nfail, 'FLASH': flash, 'ERC': erc, 'DRC': drc, 'UNCONN': unc,
        'AISL': aislamiento(),
        'Vs_nom': f(R['Vs_nom']), 'Vs_max': f(R['Vs_max'], 1), 'dV': f(R['dV_rizado']),
        'Vbus_valle_min': f(R['Vbus_valle_min'], 1), 'Vbus_max': f(R['Vbus_max'], 1), 'P7805': f(R['P_7805_max']),
        'Tj': f(R['Tj_7805'], 0), 'Vbus_220': f(R['Vbus_220'], 1), 'Vbus_fijado': f(R['Vbus_fijado_220'], 1),
        'VICR70': f(R['VICR_70C']), 'VICR25': f(R['VICR_25C']),
        'Vtrip': f(R['V_trip']), 'Vtrip_min': f(R['V_trip_min']),
        'Vtrip_max': f(R['V_trip_max']), 'I_falla': f(R['I_falla']), 'k_div': f(R['k_div'], 4),
        'Vneg': f(-0.9 * R['k_div'], 3), 'Vnodo_max': f(R['Vnodo_max']), 'Vnodo_220': f(R['Vnodo_220']),
        'his_mV': f(R['histeresis_mV'], 1), 'his_V': f(R['histeresis_sec_V']), 'tau': f(R['tau_us'], 1),
        'fase': f(R['fase_his_deg'] + R['fase_rc_deg']), 'res': f(R['res_deg'], 4), 'pw': f(R['pw_deg']),
        'IF': f(R['IF_LED_mA'], 1), 'IC': f(R['IC_min_mA'], 1), 'VOL15': f(R['salida']['15.0']['VOL']),
        'VOL5': f(R['salida']['5.0']['VOL']),
        'v18': f(math.sqrt(2) * 267 / math.pi * (1 + math.cos(math.radians(18))), 1),
        'FIG_TIEMPOS': fig_tiempos(), 'FIG_VDC': fig_vdc(), 'TABLA_PUENTE': tabla_puente(R), 'TABLA_VALID': tabla_valid(),
        'TABLA_PRUEBAS': tp, 'TABLA_BOM': bom, 'TABLA_CONEX': tabla_conex(), 'TABLA_FALLAS': tabla_fallas(),
        'FIG_PCB': figpcb, 'ANEXO_ESQ': anexo,
    }
    s = open(os.path.join(HERE, 'memoria_plantilla.tex'), encoding='utf-8').read()
    for k, v in rep.items():
        s = s.replace('@@' + k + '@@', v)
    left = re.findall(r'@@\w+@@', s)
    if left:
        print('marcadores sin reemplazar:', left)
    src = os.path.join(OUT, 'Memoria_EP1_Disparo.tex')
    open(src, 'w', encoding='utf-8').write(s)
    for _ in range(2):
        subprocess.run(['pdflatex', '-interaction=nonstopmode', 'Memoria_EP1_Disparo.tex'], cwd=OUT, capture_output=True)
    log = open(os.path.join(OUT, 'Memoria_EP1_Disparo.log'), encoding='latin-1').read()
    errs = [l for l in log.split('\n') if l.startswith('!')]
    print('errores LaTeX:', errs[:6])
    print('componentes en BOM:', ntot, '| ERC', erc, '| DRC', drc, '| sin conectar', unc)


if __name__ == '__main__':
    main()
