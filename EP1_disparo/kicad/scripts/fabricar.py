# Genera todas las salidas de fabricacion y ensamble de ambas placas en kicad/salidas/.
# Uso: python fabricar.py
import csv
import os
import shutil
import subprocess
import sys
import zipfile
from collections import OrderedDict

sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, CLI  # noqa: E402

OUT = os.path.join(ROOT, 'salidas')
FIELDS = 'Reference,Value,Especificacion,Footprint,${QUANTITY}'
LABELS = 'Referencias,Valor,Especificacion de compra,Huella,Cantidad'
GERBER_LAYERS = 'F.Cu,B.Cu,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts'


def run(*args):
    r = subprocess.run([CLI, *args], capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode != 0:
        print('ERROR', ' '.join(args[:3]), r.stdout[-400:], r.stderr[-400:])
    return r


def board(prj, variants=None):
    d = os.path.join(ROOT, prj)
    pcb = os.path.join(d, prj + '.kicad_pcb')
    sch = os.path.join(d, prj + '.kicad_sch')
    o = os.path.join(OUT, prj)
    if os.path.isdir(o):
        # se borra todo menos los renders, que se rehacen aparte con renders()
        for f in os.listdir(o):
            p = os.path.join(o, f)
            if os.path.isdir(p):
                shutil.rmtree(p)
            elif '_render_' not in f:
                os.remove(p)
    g = os.path.join(o, 'gerber')
    os.makedirs(g)
    run('pcb', 'export', 'gerbers', '--layers', GERBER_LAYERS, '--subtract-soldermask', '--precision', '6',
        '-o', g, pcb)
    run('pcb', 'export', 'drill', '--format', 'excellon', '--excellon-units', 'mm', '--excellon-zeros-format',
        'decimal', '--excellon-oval-format', 'route', '--excellon-separate-th', '--generate-map', '--map-format',
        'pdf', '--generate-report', '--report-path', os.path.join(g, prj + '-drill-report.txt'), '-o', g, pcb)
    zp = os.path.join(o, f'{prj}_fabricacion_gerber_drill.zip')
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(g)):
            if not f.endswith(('.pdf', '.txt')):
                z.write(os.path.join(g, f), f)
    # BOM
    boms = []
    if variants:
        for v in variants:
            p = os.path.join(o, f'{prj}_BOM_variante_{v}.csv')
            run('sch', 'export', 'bom', '--variant', v, '--fields', FIELDS, '--labels', LABELS,
                '--group-by', 'Value,Footprint,Especificacion', '--sort-field', 'Reference', '-o', p, sch)
            boms.append((v, p))
    else:
        p = os.path.join(o, f'{prj}_BOM.csv')
        run('sch', 'export', 'bom', '--fields', FIELDS, '--labels', LABELS, '--group-by',
            'Value,Footprint,Especificacion', '--sort-field', 'Reference', '-o', p, sch)
        boms.append(('', p))
    # posicion (CPL): placa 100 % THT, se entrega por completitud
    run('pcb', 'export', 'pos', '--side', 'both', '--format', 'csv', '--units', 'mm', '-o',
        os.path.join(o, f'{prj}_posiciones_CPL.csv'), pcb)
    run('pcb', 'export', 'ipcd356', '-o', os.path.join(o, f'{prj}_netlist_IPC-D-356.ipc'), pcb)
    run('pcb', 'export', 'step', '--subst-models', '-f', '-o', os.path.join(o, f'{prj}_3D.step'), pcb)
    run('pcb', 'export', 'stats', '-o', os.path.join(o, f'{prj}_estadisticas.txt'), pcb)
    run('sch', 'export', 'pdf', '-o', os.path.join(o, f'{prj}_esquematico.pdf'), sch)
    run('pcb', 'export', 'pdf', '--layers', 'F.Fab,F.Silkscreen,Edge.Cuts', '--mode-single', '--include-border-title',
        '-o', os.path.join(o, f'{prj}_ensamble_superior.pdf'), pcb)
    run('pcb', 'export', 'pdf', '--layers', 'F.Cu,F.Silkscreen,Edge.Cuts', '--mode-single',
        '-o', os.path.join(o, f'{prj}_capa_superior.pdf'), pcb)
    run('pcb', 'export', 'pdf', '--layers', 'B.Cu,Edge.Cuts', '--mode-single', '--mirror',
        '-o', os.path.join(o, f'{prj}_capa_inferior.pdf'), pcb)
    return boms


def renders(prj):
    """Renders 3D (trazado de rayos, de 10 a 20 min cada uno): van aparte para no frenar las salidas de fabrica."""
    pcb = os.path.join(ROOT, prj, prj + '.kicad_pcb')
    o = os.path.join(OUT, prj)
    for side in ('top', 'bottom'):
        run('pcb', 'render', '-w', '1800', '-h', '1350', '--quality', 'high', '--side', side,
            '-o', os.path.join(o, f'{prj}_render_{side}.png'), pcb)
    run('pcb', 'render', '-w', '1800', '-h', '1350', '--quality', 'high', '--rotate', '-35,0,-20',
        '--perspective', '--zoom', '0.9', '-o', os.path.join(o, f'{prj}_render_iso.png'), pcb)
    for n in ('render_top', 'render_bottom', 'render_iso'):
        src = os.path.join(o, f'{prj}_{n}.png')
        if os.path.exists(src):
            shutil.copy(src, os.path.join(OUT, f'{prj}_{n}.png'))


def read_bom(p):
    with open(p, encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def kit(parts):
    """BOM consolidada del kit: 1 preamplificador + 3 placas de banda (G, M, A)."""
    agg = OrderedDict()
    for tag, p in parts:
        for row in read_bom(p):
            val = row['Valor']
            fpn = row['Huella'].split(':')[-1]
            # los conectores se compran por tipo y numero de pines, no por el nombre de la red
            if row['Especificacion de compra'].startswith(('Conector', 'Bornera', 'Tira de pines')):
                import re
                m = re.search(r'1x(\d+)', fpn)
                val = f"{int(m.group(1))} pines" if m else val
            key = (val, row['Especificacion de compra'], row['Huella'])
            q = int(row['Cantidad'])
            if key not in agg:
                agg[key] = [0, []]
            agg[key][0] += q
            agg[key][1].append(f"{tag}:{row['Referencias']}")
    out = os.path.join(OUT, 'BOM_kit_completo_1preamp_3bandas.csv')
    with open(out, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['Cantidad total', 'Valor', 'Especificacion de compra', 'Huella', 'Uso (placa:referencias)'])
        for (val, spec, fp), (q, uses) in sorted(agg.items(), key=lambda kv: (kv[0][2], kv[0][0])):
            w.writerow([q, val, spec, fp.split(':')[-1], ' | '.join(uses)])
        # accesorios que no son simbolos del esquematico pero hay que comprar
        extra = [
            (1, 'Zocalo DIP-8', 'Zocalo torneado o de lamina, 7,62 mm', '-', 'preamp:U1'),
            (3, 'Zocalo DIP-14', 'Zocalo torneado o de lamina, 7,62 mm', '-', 'banda:U1 x3'),
            (3, 'Zocalo DIP-18', 'Zocalo torneado o de lamina, 7,62 mm', '-', 'banda:U2 x3'),
            (7, 'Carcasa hembra 2 pines', 'KK / KF2510 lado cable', '-', '3 cables preamp-banda (x2) + linea'),
            (2, 'Carcasa hembra 3 pines', 'KK / KF2510 lado cable', '-', 'jack de panel, potenciometro'),
            (3, 'Carcasa hembra 12 pines', 'KK / KF2510 lado cable', '-', 'tira LED de cada banda'),
            (60, 'Terminal de crimpado', 'KK / KF2510, cable AWG 22-26', '-', '56 necesarios + repuesto'),
            (1, 'Potenciometro 100k log (A100K)', 'Potenciometro de panel, eje 6 mm', '-', 'ganancia general'),
            (16, 'Separador M3 x 10 mm + tornillo', 'Nylon o laton', '-', '4 por placa'),
        ]
        for row in extra:
            w.writerow(row)
    return out, len(agg), sum(v[0] for v in agg.values())


def cobre_png(prj):
    """Imagen de las dos capas de cobre + contorno (para la memoria)."""
    import fitz
    d = os.path.join(ROOT, prj)
    pdf = os.path.join(OUT, prj, '_cobre.pdf')
    run('pcb', 'export', 'pdf', '--layers', 'B.Cu,F.Cu,Edge.Cuts,F.Silkscreen', '--mode-single',
        '-o', pdf, os.path.join(d, prj + '.kicad_pcb'))
    doc = fitz.open(pdf)
    pg = doc[0]
    rects = [dr['rect'] for dr in pg.get_drawings()]
    x0 = min(r.x0 for r in rects); y0 = min(r.y0 for r in rects)
    x1 = max(r.x1 for r in rects); y1 = max(r.y1 for r in rects)
    clip = fitz.Rect(x0 - 5, y0 - 5, x1 + 5, y1 + 5)
    pg.get_pixmap(dpi=220, clip=clip).save(os.path.join(OUT, f'{prj}_cobre.png'))
    doc.close()
    os.remove(pdf)


def accesorios(prj):
    extra = os.path.join(OUT, prj, f'{prj}_BOM_accesorios.csv')
    with open(extra, 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh)
        w.writerow(['Cantidad', 'Articulo', 'Especificacion', 'Uso'])
        for row in [
            (1, 'Transformador 220 V / 24 V 500 mA', 'Chasis, con primario a 120 V entrega ~13 VAC', 'Reductor (enunciado)'),
            (1, 'Entrada IEC C14 con portafusible', 'Con fusible T200 mA 250 V 5x20', 'Red 120 V en la caja'),
            (1, 'Interruptor bipolar 250 V 3 A', 'Balancin o palanca', 'Encendido general'),
            (1, 'Cable de poder con tierra', '3 x 18 AWG', 'Red'),
            (1, 'Potenciometro 10 k lineal', 'Panel, eje 6 mm, con perilla', 'Angulo alfa (J3)'),
            (1, 'Interruptor de palanca con capuchon', '1 polo, 2 A', 'ARMADO (J4)'),
            (1, 'Pantalla OLED 0,96 in I2C SSD1306', '128 x 64, 4 pines GND VCC SCL SDA', 'Opcional (J5)'),
            (4, 'Borne banana 4 mm rojo', 'Panel', 'Salidas P1-P4'),
            (1, 'Borne banana 4 mm negro', 'Panel', 'COMMON'),
            (5, 'Cable banana-banana 4 mm', '50 cm', 'Hacia las entradas G y COMMON del Mawdsley\'s'),
            (1, 'Disipador TO-220 <= 21 K/W', 'Con tornillo M3 y pasta termica', 'U1 7805'),
            (4, 'Separador M3 x 10 mm + tornillos + arandelas', 'De NYLON (no metalicos): H2 y H4 estan del lado aislado', 'Montaje de la placa'),
            (2, 'Tira hembra 1 x 15, 2,54 mm', 'Para el Arduino Nano', 'U3'),
            (1, 'Zocalo DIP-16', '7,62 mm', 'U4 ULN2003A'),
            (1, 'Zocalo DIP-8', '7,62 mm', 'U2 LM393'),
            (4, 'Carcasa KK 2,54 mm (2, 3 y 4 pines) + terminales', 'Lado cable', 'J3, J4, J5, J8'),
            (2, 'Jumper 2,54 mm', 'Para JP_POL y JP_TEST', 'J6, J7'),
        ]:
            w.writerow(row)


if __name__ == '__main__':
    # python fabricar.py [--sin-renders] [--solo-documentacion]
    # --solo-documentacion no rehace Gerber ni taladros (deja intacto el ZIP ya verificado)
    prj = 'disparo'
    if '--solo-documentacion' not in sys.argv:
        board(prj)
    cobre_png(prj)
    accesorios(prj)
    if '--sin-renders' not in sys.argv:
        renders(prj)
    print(prj, sorted(os.listdir(os.path.join(OUT, prj))))
