# BOM para LCSC (tarjeta de disparo EP1): codigos verificados en lcsc.com el 26-sep-2026
# (stock propio de LCSC, encapsulado de agujero pasante). Genera:
#   BOM_LCSC_EP1.csv   -> para subir al BOM Tool de LCSC (lcsc.com/bom)
#   BOM_LCSC_EP1.xlsx  -> la misma lista con minimos de venta, precios de referencia y subtotales
import csv
import os

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

AQUI = os.path.dirname(os.path.abspath(__file__))
PLACAS = 1          # placas a armar (el Excel lo deja editable)

# refs, valor, por placa, repuesto, minimo LCSC, codigo LCSC, MPN, fabricante, encapsulado, precio USD (tramo minimo), nota
BOM = [
    ('D1-D4, D6', '1N4007', 5, 2, 10, 'C53568', '1N4007RLG', 'onsemi', 'DO-41', 0.0598, ''),
    ('D5', '1.5KE30A', 1, 1, 1, 'C1665938', '1.5KE30A-B', 'Littelfuse', 'DO-201', 0.4933,
     'TVS unidireccional (sin C). Rev 1.1: 30A en lugar de 33A, para que en la falla de 220 V el bus no pase de 35 V (7805).'),
    ('D7', '1N5819', 1, 1, 5, 'C110032', '1N5819', 'ST', 'DO-41', 0.1147, ''),
    ('D8-D11', 'BAT85 -> BAT46', 4, 2, 10, 'C2969783', 'BAT46', 'ST', 'DO-35',
     0.0721, 'Sustituto: LCSC no tiene BAT85. BAT46 es Schottky de senal (100 V, 150 mA) en el mismo DO-35.'),
    ('D12-D15', '1N4148', 4, 2, 20, 'C258182', '1N4148', 'onsemi', 'DO-35', 0.0294, ''),
    ('D16-D19', 'P6KE22CA', 4, 2, 10, 'C78388', 'P6KE22CA', 'Brightking', 'DO-15', 0.0694, 'TVS bidireccional (CA).'),
    ('Q1', 'MCR100-6 -> MCR100-8', 1, 2, 10, 'C5124101', 'MCR100-8', 'XCH (Xuchanghui)', 'TO-92',
     0.0582, 'Sustituto: el MCR100-6 en TO-92 no tiene stock. 800 V, IGT max 200 uA. Hoja: K(1) A(2) G(3), pero el orden fisico es K-G-A como el footprint.'),
    ('Q2', '2N3906', 1, 1, 5, 'C124483', '2N3906BU', 'onsemi', 'TO-92', 0.1387, 'Cara plana al frente: E-B-C.'),
    ('U9', 'TL431A', 1, 2, 5, 'C80098', 'TL431ACLPR', 'Texas Instruments', 'TO-92', 0.1317, 'Cara plana al frente: REF-A-K. Viene en cinta (patas rectas o preformadas).'),
    ('U1', 'L7805', 1, 1, 1, 'C111887', 'L7805CV', 'ST', 'TO-220', 0.3835, ''),
    ('U2', 'LM393', 1, 1, 5, 'C5209', 'LM393P', 'Texas Instruments', 'DIP-8', 0.3066, ''),
    ('U4', 'ULN2003A', 1, 1, 1, 'C90448', 'ULN2003AN', 'Texas Instruments', 'DIP-16', 0.7512, ''),
    ('U5-U8', 'PC817', 4, 2, 5, 'C96006', 'PC817X3NSZ9F', 'Sharp', 'DIP-4 THT', 0.0931, 'Se sueldan sin zocalo.'),
    ('LED2, LED4', 'LED rojo 3 mm', 2, 1, 20, 'C84774', '204-10SDRD/S530-A3-L', 'Everlight', 'LED 3 mm', 0.0376, ''),
    ('LED1, LED3', 'LED verde 3 mm', 2, 1, 10, 'C3028822', 'MHL3014UGDGT', 'MEIHUA', 'LED 3 mm', 0.0571, ''),
    ('F1', 'RXEF050', 1, 1, 5, 'C76399', 'RXEF050', 'Littelfuse', 'Radial', 0.2257, 'PTC 0,5 A / 72 V.'),
    ('R30-R33', '470 fusible', 4, 2, 5, 'C1741707', 'NFR25H0004700JR500', 'Vishay', 'Axial', 0.1227, 'Resistencia FUSIBLE 1/2 W 5 %.'),
    ('R1, R6, R10, R18-R20, R23', '1k', 7, 2, 50, 'C66649', 'CFR0W4J0102A50', 'UNI-ROYAL', 'Axial 1/4 W', 0.0133, 'Pelicula de carbon 5 % (el esquematico admite 5 %).'),
    ('R2', '47k 1 %', 1, 1, 50, 'C1369890', 'MFR-25FBF52-47K', 'Yageo', 'Axial 1/4 W', 0.0085, ''),
    ('R3, R5, R8, R12, R14, R16, R17, R24', '10k 1 %', 8, 2, 50, 'C57436', 'MFR0W4F1002A50', 'UNI-ROYAL', 'Axial 1/4 W', 0.0142, ''),
    ('R4', '12.7k 1 %', 1, 1, 50, 'C1369253', 'MFR-25FBF52-12K7', 'Yageo', 'Axial 1/4 W', 0.0165,
     'Fija el disparo del crowbar. Rev 1.1: 12,7k en lugar de 14k (peor caso 5,46 a 5,94 V).'),
    ('R7, R21, R22', '4.7k 1 %', 3, 1, 50, 'C57204', 'MFR0W4F4701A50', 'UNI-ROYAL', 'Axial 1/4 W', 0.0120, ''),
    ('R9', '330', 1, 1, 50, 'C61290', 'CFR0W4J0331A50', 'UNI-ROYAL', 'Axial 1/4 W', 0.0125, ''),
    ('R11, R13', '150k 1 %', 2, 1, 20, 'C1365796', 'MFR-25FBF52-150K', 'Yageo', 'Axial 1/4 W', 0.0220, ''),
    ('R15', '2.2M 1 %', 1, 1, 50, 'C127227', 'MF1/4W-2.2M 1% T', 'CCO (Chian Chia)', 'Axial 1/4 W', 0.0157, ''),
    ('R25', '100k 1 %', 1, 1, 50, 'C1364475', 'MFR-25FBF52-100K', 'Yageo', 'Axial 1/4 W', 0.0183, ''),
    ('R26-R29', '270 1 %', 4, 1, 50, 'C1369929', 'MFR-25FBF52-270R', 'Yageo', 'Axial 1/4 W', 0.0135, ''),
    ('RV1', '10k trimmer', 1, 0, 1, 'C34846', '3296W-1-103LF', 'Bourns', '3296W', 0.8074, ''),
    ('C1', '1000 uF 50 V', 1, 0, 1, 'C88721', '50PX1000MEFC12.5X25', 'Rubycon', 'Radial D12,5 x 25, paso 5', 0.4545, ''),
    ('C2, C4, C5, C9-C12, C14', '100 nF 50 V', 8, 2, 5, 'C600236', 'C322C104K5R5TA', 'KEMET', 'Radial paso 5,08', 0.1197, 'X7R.'),
    ('J1', 'Bornera 2 p 5,08', 1, 0, 5, 'C2915639', 'DB128V-5.08-2P-GN-S', 'DORABO', '5,08 mm', 0.1754, ''),
    ('J2', 'Bornera 5 p 5,08', 1, 0, 1, 'C2927513', 'DB128V-5.08-5P-GN-S', 'DORABO', '5,08 mm', 0.5004, ''),
    ('J4', 'KK 2 p', 1, 0, 5, 'C293316', '22-27-2021', 'Molex', 'KK 254 vertical', 0.1484, ''),
    ('J3', 'KK 3 p', 1, 0, 5, 'C471416', '22-27-2031', 'Molex', 'KK 254 vertical', 0.1808, ''),
    ('J5, J8', 'KK 4 p', 2, 0, 5, 'C504991', '22-27-2041', 'Molex', 'KK 254 vertical', 0.2626, ''),
    ('Cable J4', 'Carcasa KK 2 p', 1, 1, 20, 'C185241', '22-01-3027', 'Molex', 'KK 254', 0.0467, ''),
    ('Cable J3', 'Carcasa KK 3 p', 1, 1, 10, 'C185238', '22-01-3037', 'Molex', 'KK 254', 0.0604, ''),
    ('Cables J5, J8', 'Carcasa KK 4 p', 2, 1, 10, 'C277617', '22-01-3047', 'Molex', 'KK 254', 0.0500, ''),
    ('Cables', 'Terminal de crimpado KK', 13, 17, 100, 'C14491', '2510-T', 'BOOMELE', 'KK 254 (MX2510)', 0.0080, 'Compatible con las carcasas Molex.'),
    ('U2', 'Zocalo DIP-8', 1, 0, 5, 'C305904', '1-2199298-2', 'TE Connectivity', 'DIP-8', 0.2564, ''),
    ('U4', 'Zocalo DIP-16', 1, 0, 10, 'C2326', 'IC-16P', 'BOOMELE', 'DIP-16', 0.0465, ''),
    ('U3', 'Tira hembra 1x15', 2, 0, 5, 'C2932676', 'KH-2.54FH-1X15P-H8.5', 'kinghelm', '2,54 mm', 0.1872, 'Para el Nano.'),
    ('J6, J7', 'Tira macho 1x40', 1, 0, 5, 'C2337', '2.54-1*40P', 'BOOMELE', '2,54 mm', 0.1601, 'Cortar 2 trozos de 2 pines.'),
    ('J6, J7', 'Jumper 2,54', 2, 2, 50, 'C5305', '2.54 (jumper)', 'BOOMELE', '2,54 mm', 0.0099, ''),
]

# No hay stock de LCSC en version de agujero pasante: comprar en Guayaquil
LOCAL = [
    ('C3, C13', '10 uF 25 V', 2, 1, 'Electrolitico radial D5 mm, paso 2 mm (sirve 10 uF 35 V o 50 V)'),
    ('C6', '10 nF 50 V', 1, 1, 'Ceramico disco o monolitico "103", paso 5 mm'),
    ('C7, C8', '1 nF C0G', 2, 1, 'Ceramico NP0/C0G "102" o poliester MKT 1 nF, paso 5 mm (tiene que ser estable)'),
    ('C15-C18', '2.2 nF 100 V', 4, 1, 'Ceramico "222" de 100 V o mas, paso 5 mm'),
    ('U3', 'Arduino Nano', 1, 0, 'Clon CH340 o original; probarlo antes de montarlo'),
]


def main():
    # CSV para el BOM Tool
    with open(os.path.join(AQUI, 'BOM_LCSC_EP1.csv'), 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(['LCSC Part Number', 'Quantity', 'Manufacturer Part Number', 'Manufacturer', 'Designator', 'Comment'])
        for refs, val, n, rep, mn, lc, mpn, fab, enc, pr, nota in BOM:
            w.writerow([lc, max(n * PLACAS + rep, mn), mpn, fab, refs, val])

    # Excel con formulas
    wb = Workbook()
    ws = wb.active
    ws.title = 'BOM LCSC'
    F = 'Arial'
    ws['A1'] = 'BOM LCSC - tarjeta de disparo EP1'
    ws['A1'].font = Font(name=F, size=14, bold=True, color='960000')
    ws['A2'] = 'Placas a armar:'
    ws['A2'].font = Font(name=F, bold=True)
    ws['C2'] = PLACAS
    ws['C2'].font = Font(name=F, color='0000FF')
    ws['C2'].fill = PatternFill('solid', fgColor='FFF2A8')
    ws['D2'] = ('Codigos verificados en lcsc.com el 26-sep-2026 (stock propio de LCSC, agujero pasante). '
                'Precio = tramo minimo de ese dia, solo referencia.')
    ws['D2'].font = Font(name=F, size=9, italic=True, color='555555')
    hdr = ['Referencias', 'Valor', 'Por placa', 'Repuesto', 'Deseado', 'Minimo LCSC', 'A pedir', 'Codigo LCSC',
           'Numero de parte', 'Fabricante', 'Encapsulado', 'Precio unit. USD', 'Subtotal USD', 'Nota']
    widths = [24, 20, 9, 9, 9, 10, 9, 12, 24, 18, 18, 11, 11, 60]
    thin = Side(style='thin', color='BBBBBB')
    b = Border(left=thin, right=thin, top=thin, bottom=thin)
    for c, (t, wd) in enumerate(zip(hdr, widths), start=1):
        cell = ws.cell(row=4, column=c, value=t)
        cell.font = Font(name=F, bold=True, color='FFFFFF')
        cell.fill = PatternFill('solid', fgColor='960000')
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = b
        ws.column_dimensions[cell.column_letter].width = wd
    ws.freeze_panes = 'A5'
    r = 5
    for refs, val, n, rep, mn, lc, mpn, fab, enc, pr, nota in BOM:
        vals = [refs, val, n, rep, f'=C{r}*$C$2+D{r}', mn, f'=MAX(E{r},F{r})', lc, mpn, fab, enc, pr, f'=G{r}*L{r}', nota]
        for c, v in enumerate(vals, start=1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.font = Font(name=F, size=10, bold=(c in (7, 8)), color=('C00000' if (c == 14 and 'Sustituto' in nota) else '000000'))
            cell.border = b
            cell.alignment = Alignment(vertical='top', wrap_text=True)
        ws.cell(row=r, column=12).number_format = '$0.0000'
        ws.cell(row=r, column=13).number_format = '$#,##0.00'
        r += 1
    last = r - 1
    ws.cell(row=r, column=12, value='Total').font = Font(name=F, bold=True)
    ws.cell(row=r, column=13, value=f'=SUM(M5:M{last})').font = Font(name=F, bold=True)
    ws.cell(row=r, column=13).number_format = '$#,##0.00'
    r += 2
    ws.cell(row=r, column=1, value='Comprar en Guayaquil (LCSC no los tiene en agujero pasante)').font = Font(name=F, bold=True, color='960000')
    r += 1
    for refs, val, n, rep, spec in LOCAL:
        for c, v in enumerate([refs, val, n, rep, f'=C{r}*$C$2+D{r}'], start=1):
            ws.cell(row=r, column=c, value=v).font = Font(name=F, size=10)
            ws.cell(row=r, column=c).border = b
        ws.cell(row=r, column=9, value=spec).font = Font(name=F, size=10)
        r += 1
    r += 1
    for t in ('Como usarlo: en lcsc.com/bom sube BOM_LCSC_EP1.csv; indica que la columna A es "LCSC Part Number" y la B '
              '"Quantity"; revisa que cada fila quede emparejada y agrega todo al carrito.',
              'Si una fila sale sin stock el dia que compres, busca el mismo numero de parte o un equivalente con el mismo '
              'encapsulado de agujero pasante.'):
        ws.cell(row=r, column=1, value=t).font = Font(name=F, size=10, italic=True)
        r += 1
    ws.sheet_view.showGridLines = False
    wb.save(os.path.join(AQUI, 'BOM_LCSC_EP1.xlsx'))
    print('ok', len(BOM), 'filas LCSC,', len(LOCAL), 'locales')


if __name__ == '__main__':
    main()
