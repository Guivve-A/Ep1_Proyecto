# Genera la lista de compras del EP1 (Excel) a partir de la BOM del diseno.
# Uso: python gen_lista_compras.py   ->   Lista_de_compras_EP1.xlsx
# Las cantidades se calculan con formulas (placas a armar x cantidad por placa + repuesto).
import os

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

AQUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(AQUI, 'Lista_de_compras_EP1.xlsx')

F = 'Arial'
GRANATE = '960000'
f_tit = Font(name=F, size=14, bold=True, color=GRANATE)
f_sub = Font(name=F, size=10, italic=True, color='555555')
f_hdr = Font(name=F, size=10, bold=True, color='FFFFFF')
f_txt = Font(name=F, size=10)
f_neg = Font(name=F, size=10, bold=True)
f_inp = Font(name=F, size=10, color='0000FF')          # entradas del usuario (azul)
f_warn = Font(name=F, size=10, bold=True, color='C00000')
fill_hdr = PatternFill('solid', fgColor=GRANATE)
fill_inp = PatternFill('solid', fgColor='FFF2A8')        # celdas a llenar (amarillo)
fill_sec = PatternFill('solid', fgColor='F2E6E6')
fill_tot = PatternFill('solid', fgColor='E8E8E8')
thin = Side(style='thin', color='BBBBBB')
borde = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap = Alignment(wrap_text=True, vertical='top')
centro = Alignment(horizontal='center', vertical='top', wrap_text=True)
USD = '$#,##0.00;($#,##0.00);-'

LCSC, LCSC_L, LOCAL = 'LCSC', 'LCSC (o local)', 'Local (Guayaquil)'

# ref, valor, cant/placa, repuesto, especificacion, numero de parte sugerido, encapsulado, donde, nota
PLACA = [
    ('SEMICONDUCTORES',),
    ('D1-D4, D6', '1N4007', 5, 2, 'Rectificador 1 A, 1000 V', '1N4007', 'DO-41', LCSC_L, 'Banda = catodo (K en la serigrafia).'),
    ('D5', '1.5KE30A', 1, 1, 'TVS 1500 W UNIdireccional, 30 V', '1.5KE30A (Littelfuse 1.5KE30A-B, LCSC C1665938)', 'DO-201', LCSC,
     'NO confundir con 1.5KE30CA (bidireccional). Banda = catodo, hacia VBUS. Rev 1.1: antes 1.5KE33A.'),
    ('D7', '1N5819', 1, 1, 'Schottky 1 A, 40 V', '1N5819', 'DO-41', LCSC_L, 'Protege el USB de la PC: no sustituir por 1N4007.'),
    ('D8-D11', 'BAT85 (o BAT46)', 4, 2, 'Schottky de senal', 'BAT46 de ST (LCSC C2969783): LCSC no tiene BAT85', 'DO-35', LCSC, 'Vidrio, muy parecido al 1N4148: separalos.'),
    ('D12-D15', '1N4148', 4, 2, 'Diodo de senal 100 V, 200 mA', '1N4148', 'DO-35', LCSC_L, ''),
    ('D16-D19', 'P6KE22CA', 4, 2, 'TVS 600 W BIdireccional, 22 V', 'P6KE22CA (Littelfuse, LCSC C151211)', 'DO-15', LCSC,
     'Debe terminar en CA (bidireccional). Sin polaridad.'),
    ('Q1', 'MCR100-6 (o MCR100-8)', 1, 2, 'SCR sensible, IGT max 200 uA', 'MCR100-8 de XCH (LCSC C5124101): el -6 en TO-92 no tiene stock', 'TO-92', LCSC,
     'Hay versiones SMD (SOT-89): pedir TO-92. Orden fisico K-G-A, aunque la hoja del XCH numere K1-A2-G3.'),
    ('Q2', '2N3906', 1, 1, 'PNP de senal', '2N3906', 'TO-92', LCSC_L, 'Cara plana hacia ti: E-B-C.'),
    ('U9', 'TL431A', 1, 2, 'Referencia ajustable 2,495 V', 'TL431ACLP (Texas Instruments)', 'TO-92', LCSC,
     'Cara plana hacia ti: REF-ANODO-CATODO. Los clones cambian el orden: revisa su hoja de datos.'),
    ('U1', 'L7805', 1, 1, 'Regulador 5 V 1,5 A', 'L7805CV (ST)', 'TO-220', LCSC_L, 'Lleva disipador (ver hoja Caja y accesorios).'),
    ('U2', 'LM393', 1, 1, 'Doble comparador', 'LM393N / LM393P', 'DIP-8', LCSC_L, 'Va en zocalo.'),
    ('U4', 'ULN2003A', 1, 1, 'Arreglo Darlington 7 canales', 'ULN2003AN', 'DIP-16', LCSC_L, 'Va en zocalo.'),
    ('U5-U8', 'PC817', 4, 2, 'Optoacoplador 5000 Vrms, CTR >= 50 %', 'PC817 (Sharp/Everlight EL817) en DIP-4', 'DIP-4 THT', LCSC,
     'Pedir DIP-4 de agujero pasante, no SMD. Se sueldan SIN zocalo.'),
    ('U3', 'Arduino Nano', 1, 0, 'Nano v3 ATmega328P, USB', 'Clon CH340 o original', 'Modulo', LOCAL,
     'Comprarlo localmente y probarlo (cargar Blink) antes de montarlo.'),
    ('LED1, LED3', 'LED verde', 2, 1, 'LED 3 mm difuso', '', '3 mm', LCSC_L, 'Pata larga = anodo.'),
    ('LED2, LED4', 'LED rojo', 2, 1, 'LED 3 mm difuso', '', '3 mm', LCSC_L, ''),
    ('PROTECCIONES',),
    ('F1', 'RXEF050', 1, 1, 'Fusible rearmable PTC 0,5 A hold / 1 A trip, 72 V', 'Littelfuse RXEF050 o Bourns MF-R050', 'Radial 5,1 mm', LCSC, ''),
    ('R30-R33', '470 fusible', 4, 2, 'Resistencia FUSIBLE (flameproof) 1/2 W 5 %', 'Vishay NFR25H 470R', 'Axial 0309', LCSC,
     'Debe ser fusible: una comun no protege la salida.'),
    ('RESISTENCIAS (pelicula metalica 1 %, 1/4 W: sirve para todas)',),
    ('R1, R6, R10, R18-R20, R23', '1k', 7, 2, 'Pelicula metalica 1/4 W', '', 'Axial 0207', LCSC_L, ''),
    ('R2', '47k', 1, 1, 'Pelicula metalica 1 %, 1/4 W', '', 'Axial 0207', LCSC_L, ''),
    ('R3, R5, R8, R12, R14, R16, R17, R24', '10k', 8, 2, 'Pelicula metalica 1 %, 1/4 W', '', 'Axial 0207', LCSC_L,
     'R5 fija el disparo del crowbar: tiene que ser de 1 %.'),
    ('R4', '12.7k 1 %', 1, 1, 'Pelicula metalica 1 %, 1/4 W (serie E96)', 'Yageo MFR-25FBF52-12K7 (LCSC C1369253)', 'Axial 0207', LCSC,
     'Valor E96: dificil de encontrar localmente. Fija el disparo del crowbar. Rev 1.1: antes 14k.'),
    ('R7, R21, R22', '4.7k', 3, 1, 'Pelicula metalica 1/4 W', '', 'Axial 0207', LCSC_L, ''),
    ('R9', '330', 1, 1, 'Pelicula metalica 1/4 W', '', 'Axial 0207', LCSC_L, ''),
    ('R11, R13', '150k', 2, 1, 'Pelicula metalica 1 %, 1/4 W, 250 V', '', 'Axial 0207', LCSC_L, ''),
    ('R15', '2.2M', 1, 1, 'Pelicula metalica 1 %, 1/4 W', '', 'Axial 0207', LCSC_L, ''),
    ('R25', '100k', 1, 1, 'Pelicula metalica 1/4 W', '', 'Axial 0207', LCSC_L, ''),
    ('R26-R29', '270', 4, 1, 'Pelicula metalica 1/4 W', '', 'Axial 0207', LCSC_L, ''),
    ('RV1', '10k trimmer', 1, 0, 'Trimmer multivuelta 25 vueltas (ajuste delta)', 'Bourns 3296W-1-103', '3296W', LCSC_L, ''),
    ('CONDENSADORES',),
    ('C1', '1000 uF 50 V', 1, 0, 'Electrolitico 105 C', '', 'Radial D12,5 mm, paso 5 mm', LCSC_L,
     'Diametro maximo 12,5 mm (si es mas grande choca con el disipador).'),
    ('C3, C13', '10 uF 25 V', 2, 1, 'Electrolitico 105 C', '', 'Radial D5 mm, paso 2 mm', LCSC_L, ''),
    ('C2, C4, C5, C9-C12, C14', '100 nF 50 V', 8, 2, 'Ceramico X7R', '', 'Disco, paso 5 mm', LCSC_L, ''),
    ('C6', '10 nF 50 V', 1, 1, 'Ceramico X7R', '', 'Disco, paso 5 mm', LCSC_L, ''),
    ('C7, C8', '1 nF 50 V C0G', 2, 1, 'Ceramico C0G/NP0 5 %', '', 'Disco, paso 5 mm', LCSC_L, 'C0G: el filtro del cruce por cero depende de este valor.'),
    ('C15-C18', '2.2 nF 100 V', 4, 1, 'Ceramico X7R', '', 'Disco, paso 5 mm', LCSC_L, ''),
    ('CONECTORES Y MECANICA DE LA PLACA',),
    ('J1', 'Bornera 2 polos', 1, 0, 'Bornera de tornillo paso 5,08 mm', 'Phoenix MKDS 1,5/2-5,08 o DG301-5.08', '5,08 mm', LCSC,
     'Paso 5,08 mm (no 5,0).'),
    ('J2', 'Bornera 5 polos', 1, 0, 'Bornera de tornillo paso 5,08 mm (o 2 + 3 encastrables)', 'Phoenix MKDS 1,5/5-5,08 o DG301-5.08', '5,08 mm',
     LCSC, 'Con 5 polos el error de 5,0 mm se acumula y no entra: tiene que ser 5,08.'),
    ('J4', 'KK 2 pines', 1, 0, 'Cabezal macho vertical con traba, 2,54 mm', 'Molex KK 254 / KF2510-2A', '2,54 mm', LCSC, 'No es JST-XH (2,50 mm).'),
    ('J3', 'KK 3 pines', 1, 0, 'Cabezal macho vertical con traba, 2,54 mm', 'Molex KK 254 / KF2510-3A', '2,54 mm', LCSC, ''),
    ('J5, J8', 'KK 4 pines', 2, 0, 'Cabezal macho vertical con traba, 2,54 mm', 'Molex KK 254 / KF2510-4A', '2,54 mm', LCSC, ''),
    ('(cables)', 'Carcasas KK 2/3/4 p', 4, 1, 'Carcasa hembra KF2510 (1 de 2 p, 1 de 3 p, 2 de 4 p)', 'KF2510-2Y/3Y/4Y', '2,54 mm', LCSC,
     'Compra carcasas de cada tamano.'),
    ('(cables)', 'Terminales KK', 13, 12, 'Terminal de crimpado KF2510', 'KF2510-T', '-', LCSC,
     'Se crimpan con pinza SN-28B. Alternativa: cables KF2510 ya armados.'),
    ('J6, J7', 'Tira macho 1x40', 1, 0, 'Tira de pines 2,54 mm (cortar 2 x 2)', '', '2,54 mm', LCSC_L, ''),
    ('J6, J7', 'Jumper 2,54', 2, 2, 'Jumper (puente) 2,54 mm', '', '2,54 mm', LCSC_L, ''),
    ('U3', 'Tira hembra 1x15', 2, 0, 'Tira hembra 2,54 mm para el Nano', '', '2,54 mm', LCSC_L, ''),
    ('U2', 'Zocalo DIP-8', 1, 0, 'Zocalo 7,62 mm', '', 'DIP-8', LCSC_L, ''),
    ('U4', 'Zocalo DIP-16', 1, 0, 'Zocalo 7,62 mm', '', 'DIP-16', LCSC_L, ''),
]

# cantidad, articulo, especificacion, donde, nota
CAJA = [
    ('RED 120 V (dentro de la caja)',),
    (1, 'Transformador reductor', '120 V -> 12 V 500 mA (o 220 V -> 24 V 500 mA, el del enunciado)', LOCAL,
     'NUNCA 120 V -> 24 V: con 24 V el bus pasa de 30 V, conduce el TVS D5 y el firmware marca FALLA BUS DC.'),
    (1, 'Entrada IEC C14 con portafusible', 'Con interruptor integrado si es posible', LOCAL, ''),
    (3, 'Fusible 5x20 mm T200 mA 250 V', 'Lento (T)', LOCAL, '1 puesto y 2 de repuesto.'),
    (1, 'Interruptor bipolar 250 V 3 A', 'Balancin; no hace falta si la entrada IEC ya lo trae', LOCAL, ''),
    (1, 'Cable de poder con tierra', '3 x 18 AWG, enchufe NEMA 5-15', LOCAL, 'La tierra va al chasis metalico, si la caja lo tiene.'),
    (1, 'Termocontraible 3-6 mm y cinchos', 'Para aislar el primario del transformador', LOCAL, ''),
    ('PANEL',),
    (1, 'Potenciometro 10 k lineal (B10K)', 'De panel, eje 6 mm, con perilla', LOCAL, 'Angulo alfa (J3).'),
    (1, 'Interruptor de palanca con tapa de seguridad', '1 polo, 2 A (tipo "misil")', LOCAL, 'ARMADO (J4).'),
    (1, 'Pantalla OLED 0,96" I2C SSD1306', '128 x 64, 4 pines', LOCAL, 'Opcional. Pines GND-VCC-SCL-SDA, como J5; si tu modulo trae VCC-GND, cruza esos cables.'),
    (4, 'Borne banana 4 mm rojo', 'De panel', LOCAL, 'Salidas P1-P4.'),
    (1, 'Borne banana 4 mm negro', 'De panel', LOCAL, 'COMMON.'),
    (5, 'Cable banana-banana 4 mm', '50 cm', LOCAL, 'Confirma que las entradas G del Mawdsley\'s sean banana de 4 mm.'),
    ('MONTAJE',),
    (1, 'Disipador TO-220 <= 21 K/W', 'Con tornillo M3 y pasta termica', LOCAL, 'Ocupa como maximo 16 x 10 mm sobre la placa (contorno DISIPADOR).'),
    (4, 'Separador M3 x 10 mm de NYLON', 'Hembra-hembra o macho-hembra', LOCAL, 'NYLON: H2 y H4 estan del lado aislado.'),
    (8, 'Tornillo M3 x 6 de NYLON + arandela de nylon', '', LOCAL, ''),
    (1, 'Cable 22 AWG de colores (rojo, negro, amarillo, verde)', 'Unos 2 m de cada uno', LOCAL, 'Para el cableado de panel.'),
    (1, 'Pinza de crimpar SN-28B', 'Para los terminales KF2510', LOCAL, 'Opcional si compras los cables ya armados.'),
]

# campo, valor, motivo
JLC = [
    ('Archivo a subir', 'kicad/salidas/disparo/disparo_fabricacion_gerber_drill.zip', 'Gerber y taladros; el formulario lee las medidas.'),
    ('Base Material', 'FR-4', ''),
    ('Layers', '2', ''),
    ('Dimensions', '140 x 100 mm', 'Lo detecta solo; compruebalo.'),
    ('PCB Qty', '5', 'Es el minimo y cuesta casi lo mismo que 1.'),
    ('Product Type', 'Industrial/Consumer electronics', ''),
    ('Different Design', '1', ''),
    ('Delivery Format', 'Single PCB', 'Sin panel.'),
    ('PCB Thickness', '1.6 mm', 'Es el espesor del diseno.'),
    ('PCB Color', 'Green', 'El mas rapido y barato.'),
    ('Silkscreen', 'White', ''),
    ('Surface Finish', 'LeadFree HASL', 'Sin plomo; ENIG es mas caro y no hace falta.'),
    ('Outer Copper Weight', '1 oz', 'Es el de los calculos.'),
    ('Via Covering', 'Tented', ''),
    ('Board Outline Tolerance', '+/-0.2 mm (Regular)', ''),
    ('Mark on PCB / Remove Order Number', 'Specify a location', 'La placa trae JLCJLCJLCJLC en la cara inferior; ahi imprimen su numero.'),
    ('Electrical Test', 'Flying Probe Fully Test', 'Normalmente viene incluido.'),
    ('Gold fingers / Castellated / Edge plating', 'No', ''),
    ('Confirm Production file', 'Yes (opcional)', 'Te muestran el archivo final antes de fabricar.'),
    ('REVISAR en el visor de Gerber', '4 ranuras bajo U5-U8 y 4 agujeros NPTH', 'Las ranuras son la barrera de aislamiento: tienen que verse fresadas.'),
]


def hdr(ws, row, cols):
    for c, (t, w) in enumerate(cols, start=1):
        cell = ws.cell(row=row, column=c, value=t)
        cell.font, cell.fill, cell.alignment, cell.border = f_hdr, fill_hdr, centro, borde
        ws.column_dimensions[cell.column_letter].width = w


def hoja_placa(wb):
    ws = wb.create_sheet('Componentes placa')
    ws['A1'] = 'Componentes de la tarjeta de disparo EP1 (BOM de KiCad)'
    ws['A1'].font = f_tit
    ws['A2'] = 'Placas a armar:'
    ws['A2'].font = f_neg
    ws['C2'] = 1
    ws['C2'].font, ws['C2'].fill, ws['C2'].border = f_inp, fill_inp, borde
    ws['C2'].comment = Comment('Cambia este numero si vas a armar mas de una tarjeta (JLCPCB entrega 5).', 'EP1')
    ws['D2'] = 'Las cantidades a comprar se recalculan solas. Amarillo = llenar tu.'
    ws['D2'].font = f_sub
    cols = [('Referencias', 20), ('Valor', 16), ('Por placa', 9), ('Repuesto', 9), ('A comprar', 10),
            ('Especificacion', 34), ('Numero de parte sugerido', 30), ('Encapsulado', 14), ('Donde', 15),
            ('Cuidado / notas', 46), ('Precio unit. (USD)', 11), ('Subtotal (USD)', 11), ('Comprado', 10)]
    hdr(ws, 4, cols)
    ws.freeze_panes = 'A5'
    dv = DataValidation(type='list', formula1='"Si,No"', allow_blank=True)
    ws.add_data_validation(dv)
    r = 5
    first = r
    for it in PLACA:
        if len(it) == 1:
            ws.cell(row=r, column=1, value=it[0]).font = f_neg
            for c in range(1, len(cols) + 1):
                ws.cell(row=r, column=c).fill = fill_sec
                ws.cell(row=r, column=c).border = borde
            r += 1
            continue
        ref, val, n, rep, spec, pn, enc, donde, nota = it
        vals = [ref, val, n, rep, f'=C{r}*$C$2+D{r}', spec, pn, enc, donde, nota, None, f'=IF(K{r}="","",E{r}*K{r})', None]
        for c, v in enumerate(vals, start=1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.font, cell.border, cell.alignment = f_txt, borde, wrap
        for c in (3, 4, 5):
            ws.cell(row=r, column=c).alignment = centro
        ws.cell(row=r, column=5).font = f_neg
        for c in (11, 13):
            ws.cell(row=r, column=c).fill = fill_inp
            ws.cell(row=r, column=c).font = f_inp
        ws.cell(row=r, column=11).number_format = USD
        ws.cell(row=r, column=12).number_format = USD
        dv.add(ws.cell(row=r, column=13))
        if any(k in nota for k in ('NO ', 'NUNCA', 'Debe', 'tiene que', 'no sustituir')):
            ws.cell(row=r, column=10).font = f_warn
        r += 1
    last = r - 1
    ws.cell(row=r, column=11, value='Total').font = f_neg
    ws.cell(row=r, column=12, value=f'=SUM(L{first}:L{last})').font = f_neg
    ws.cell(row=r, column=12).number_format = USD
    for c in (11, 12):
        ws.cell(row=r, column=c).fill = fill_tot
        ws.cell(row=r, column=c).border = borde
    ws.cell(row=r + 1, column=1, value='Por placa y Repuesto son datos fijos (de la BOM y de mi criterio); A comprar = Por placa x Placas a armar + Repuesto.').font = f_sub
    return ws, first, last


def hoja_caja(wb):
    ws = wb.create_sheet('Caja y accesorios')
    ws['A1'] = 'Fuera de la placa: caja, red, panel y montaje'
    ws['A1'].font = f_tit
    cols = [('Cantidad', 10), ('Articulo', 38), ('Especificacion', 42), ('Donde', 16), ('Cuidado / notas', 56),
            ('Precio unit. (USD)', 11), ('Subtotal (USD)', 11), ('Comprado', 10)]
    hdr(ws, 3, cols)
    ws.freeze_panes = 'A4'
    dv = DataValidation(type='list', formula1='"Si,No"', allow_blank=True)
    ws.add_data_validation(dv)
    r = 4
    first = r
    for it in CAJA:
        if len(it) == 1:
            ws.cell(row=r, column=1, value=it[0]).font = f_neg
            for c in range(1, len(cols) + 1):
                ws.cell(row=r, column=c).fill = fill_sec
                ws.cell(row=r, column=c).border = borde
            r += 1
            continue
        q, art, spec, donde, nota = it
        vals = [q, art, spec, donde, nota, None, f'=IF(F{r}="","",A{r}*F{r})', None]
        for c, v in enumerate(vals, start=1):
            cell = ws.cell(row=r, column=c, value=v)
            cell.font, cell.border, cell.alignment = f_txt, borde, wrap
        ws.cell(row=r, column=1).alignment = centro
        for c in (6, 8):
            ws.cell(row=r, column=c).fill = fill_inp
            ws.cell(row=r, column=c).font = f_inp
        ws.cell(row=r, column=6).number_format = USD
        ws.cell(row=r, column=7).number_format = USD
        dv.add(ws.cell(row=r, column=8))
        if any(k in nota for k in ('NUNCA', 'NYLON')):
            ws.cell(row=r, column=5).font = f_warn
        r += 1
    last = r - 1
    ws.cell(row=r, column=6, value='Total').font = f_neg
    ws.cell(row=r, column=7, value=f'=SUM(G{first}:G{last})').font = f_neg
    ws.cell(row=r, column=7).number_format = USD
    for c in (6, 7):
        ws.cell(row=r, column=c).fill = fill_tot
        ws.cell(row=r, column=c).border = borde
    return ws, first, last


def hoja_jlc(wb):
    ws = wb.create_sheet('Pedido JLCPCB')
    ws['A1'] = 'Formulario de pedido de la placa en jlcpcb.com'
    ws['A1'].font = f_tit
    ws['A2'] = 'Los nombres de los campos son los de la web en ingles; si cambian, busca el equivalente.'
    ws['A2'].font = f_sub
    hdr(ws, 4, [('Campo', 34), ('Que elegir', 44), ('Por que', 66)])
    for i, (a, b, c) in enumerate(JLC, start=5):
        for j, v in enumerate((a, b, c), start=1):
            cell = ws.cell(row=i, column=j, value=v)
            cell.font, cell.border, cell.alignment = (f_neg if j == 2 else f_txt), borde, wrap
        if a.startswith('REVISAR'):
            ws.cell(row=i, column=1).font = f_warn
    return ws


def hoja_resumen(wb, placa, caja):
    ws = wb['Resumen']
    ws['A1'] = 'Resumen del presupuesto EP1'
    ws['A1'].font = f_tit
    ws['A2'] = 'Amarillo = lo llenas tu con lo que marque cada pagina al pagar. El resto se calcula solo.'
    ws['A2'].font = f_sub
    ws.column_dimensions['A'].width = 52
    ws.column_dimensions['B'].width = 14
    ws.column_dimensions['C'].width = 70
    hdr(ws, 4, [('Rubro', 52), ('USD', 14), ('Fuente / nota', 70)])
    ps, pf, pl = placa
    cs, cf, cl = caja
    filas = [
        ('Componentes de la placa comprados en LCSC',
         f"=SUMIF('Componentes placa'!I{pf}:I{pl},\"LCSC*\",'Componentes placa'!L{pf}:L{pl})", None,
         'Suma de los que marcaste LCSC o LCSC (o local) en la hoja Componentes placa.'),
        ('Componentes de la placa comprados localmente',
         f"=SUMIF('Componentes placa'!I{pf}:I{pl},\"Local*\",'Componentes placa'!L{pf}:L{pl})", None, ''),
        ('Caja y accesorios', f"='Caja y accesorios'!G{cl + 1}", None, ''),
        ('Placas JLCPCB (5 unidades)', None, 'inp', 'Lo que marque JLCPCB al subir el .zip.'),
        ('Envio JLCPCB + LCSC (combinado)', None, 'inp', 'Lo que marque el checkout (DHL, FedEx o linea directa).'),
        ('Arancel fijo Courier 4x4 (categoria B)', 20, 'fijo',
         'SENAE, desde el 16-jun-2025: $20 por envio de hasta 4 kg y $400 FOB. Puede sumarse el Fodinfa (0,5 %) y el cargo del courier.'),
        ('Cargos del courier en Ecuador (si aplica)', None, 'inp', 'Desaduanizacion y entrega; varia segun el courier.'),
    ]
    r = 5
    for nombre, val, tipo, nota in filas:
        ws.cell(row=r, column=1, value=nombre).font = f_txt
        cell = ws.cell(row=r, column=2, value=val)
        cell.number_format = USD
        if tipo in ('inp', 'fijo'):
            cell.fill, cell.font = fill_inp, f_inp
        else:
            cell.font = f_txt
        ws.cell(row=r, column=3, value=nota).font = f_sub
        for c in (1, 2, 3):
            ws.cell(row=r, column=c).border = borde
            ws.cell(row=r, column=c).alignment = wrap
        r += 1
    ws.cell(row=r, column=1, value='TOTAL').font = f_neg
    ws.cell(row=r, column=2, value=f'=SUM(B5:B{r - 1})').font = f_neg
    ws.cell(row=r, column=2).number_format = USD
    for c in (1, 2, 3):
        ws.cell(row=r, column=c).fill = fill_tot
        ws.cell(row=r, column=c).border = borde
    r += 2
    ws.cell(row=r, column=1, value='Limite del 4x4: valor FOB del paquete (placas + componentes, sin envio)').font = f_neg
    ws.cell(row=r, column=2, value='=B5+B8').number_format = USD
    ws.cell(row=r, column=3, value=f'=IF(B{r}>400,"Pasa de $400: divide el pedido o cambia de regimen","Dentro del limite de $400")').font = f_warn
    r += 2
    ws.cell(row=r, column=1, value='Ejemplo de como llenar (no se suma):').font = f_neg
    ws.cell(row=r + 1, column=1, value='Componentes placa, fila 1N4007: Precio unit. = 0,05 ; Comprado = Si  ->  Subtotal = 7 x 0,05 = 0,35').font = f_sub


def hoja_guia(wb):
    ws = wb.active
    ws.title = 'Guia'
    ws.column_dimensions['A'].width = 4
    ws.column_dimensions['B'].width = 120
    ws['B1'] = 'EP1 - Guia de compra y fabricacion'
    ws['B1'].font = f_tit
    pasos = [
        ('1. Placas (JLCPCB)', 'Sube el .zip de Gerber y elige las opciones de la hoja "Pedido JLCPCB". Revisa en el visor que aparezcan las 4 ranuras. Paga.'),
        ('2. Componentes (LCSC)', 'En lcsc.com/bom sube BOM_LCSC_EP1.csv (codigos LCSC verificados el 26-sep-2026, 44 filas, unos 34 USD con los minimos). '
                                  'En el checkout elige combinar con tu pedido de JLCPCB (misma cuenta y moneda): llega todo en un solo paquete.'),
        ('3. Aduana', 'El paquete entra por Courier 4x4 (categoria B) si pesa hasta 4 kg y vale hasta $400 FOB: arancel fijo de $20 (SENAE, desde el 16-jun-2025). '
                      'Cupo de $1600 al ano por persona. Ten lista la cedula para el courier.'),
        ('4. Local (Guayaquil)', 'Arduino Nano, transformador, entrada IEC, interruptores, potenciometro, bornes banana, disipador, separadores de nylon y cables. '
                                 'Tiendas con sucursal o envio: Grupo Electrostore (Guayaquil), Electronica JNC (Quito, envia a todo el pais), Steren, MercadoLibre Ecuador.'),
        ('5. Al recibir', 'Compara cada TO-92 con su hoja de datos, con la cara plana hacia ti: TL431 = REF-A-K, MCR100-6 = K-G-A, 2N3906 = E-B-C. '
                          'Comprueba que D5 sea 1.5KE30A (unidireccional), D16-D19 P6KE22CA (bidireccional) y R4 de 12,7k (marron-rojo-violeta-rojo-marron).'),
        ('Plazos', 'LCSC avisa ajustes por feriado del 25-sep al 7-oct (Semana Dorada en China): un pedido hecho ahora sale despues de esas fechas.'),
        ('Leyenda', 'Celdas AMARILLAS con texto azul = las llenas tu (precios, comprado, placas a armar). El resto se calcula. Texto rojo = cuidado.'),
    ]
    r = 3
    for t, d in pasos:
        ws.cell(row=r, column=2, value=t).font = f_neg
        c = ws.cell(row=r + 1, column=2, value=d)
        c.font, c.alignment = f_txt, Alignment(wrap_text=True, vertical='top')
        ws.row_dimensions[r + 1].height = 30
        r += 3
    ws.cell(row=r, column=2, value='SEGURIDAD: toda conexion al Mawdsley\'s o a la red se hace con el equipo desenergizado. '
                                   'El transformador nunca debe ser de 120 V a 24 V.').font = f_warn


def main():
    wb = Workbook()
    hoja_guia(wb)
    wb.create_sheet('Resumen')
    placa = hoja_placa(wb)
    caja = hoja_caja(wb)
    hoja_jlc(wb)
    hoja_resumen(wb, placa, caja)
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = False
        ws.page_setup.orientation = 'landscape'
        ws.page_setup.fitToWidth = 1
    wb.save(OUT)
    print('ok', OUT)


if __name__ == '__main__':
    main()
