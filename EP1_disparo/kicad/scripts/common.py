# Datos comunes de la tarjeta de disparo EP1: rutas, huellas y especificaciones de compra.
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
KICAD = r"C:/Program Files/KiCad/10.0"
CLI = KICAD + "/bin/kicad-cli.exe"
DATE = "2026-10-31"
REV = "1.1"            # 1.1: taladros de J1, J2 y U1; leyenda de cableado; pistas al centro del pad; R4 12,7k; D5 1.5KE30A
COMPANY = "ESPOL - FIEC - Electronica de Potencia I"
AUTHORS = "Diseno: G. Veliz"

FP = {
    'R': 'Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal',
    'R05': 'Resistor_THT:R_Axial_DIN0309_L9.0mm_D3.2mm_P12.70mm_Horizontal',
    'CC': 'Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm',
    'CP5': 'Capacitor_THT:CP_Radial_D5.0mm_P2.00mm',
    'CP13': 'Capacitor_THT:CP_Radial_D12.5mm_P5.00mm',
    'D41': 'Diode_THT:D_DO-41_SOD81_P10.16mm_Horizontal',
    'D35': 'Diode_THT:D_DO-35_SOD27_P7.62mm_Horizontal',
    'DO15': 'Diode_THT:D_DO-15_P12.70mm_Horizontal',
    'DO201': 'Diode_THT:D_DO-201AE_P15.24mm_Horizontal',
    'LED3': 'LED_THT:LED_D3.0mm',
    'PTC': 'Fuse:Fuse_Bourns_MF-RHT050',
    'TO220': 'EP1:TO-220-3_Vertical_Drill1.2',          # taladro 1,2 mm (L7805CV de ST, peor caso)
    'TO92': 'Package_TO_SOT_THT:TO-92_Inline',
    'DIP4': 'Package_DIP:DIP-4_W7.62mm_Socket',
    'DIP8': 'Package_DIP:DIP-8_W7.62mm_Socket',
    'DIP16': 'Package_DIP:DIP-16_W7.62mm_Socket',
    'NANO': 'Module:Arduino_Nano',
    'TRIM': 'Potentiometer_THT:Potentiometer_Bourns_3296W_Vertical',
    'KK2': 'Connector_Molex:Molex_KK-254_AE-6410-02A_1x02_P2.54mm_Vertical',
    'KK3': 'Connector_Molex:Molex_KK-254_AE-6410-03A_1x03_P2.54mm_Vertical',
    'KK4': 'Connector_Molex:Molex_KK-254_AE-6410-04A_1x04_P2.54mm_Vertical',
    'SCREW2': 'EP1:TerminalBlock_5.08mm_1x02_Drill1.6_DORABO_DB128V',   # taladro 1,6 mm (pin 0,8 x 1,0)
    'SCREW5': 'EP1:TerminalBlock_5.08mm_1x05_Drill1.6_DORABO_DB128V',
    'JMP': 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical',
    'TP': 'TestPoint:TestPoint_THTPad_D2.0mm_Drill1.0mm',
    'HOLE': 'MountingHole:MountingHole_3.2mm_M3',
}

SPEC = {
    'R1': 'Pelicula metalica 1 %, 1/4 W',
    'R5': 'Pelicula metalica o carbon 5 %, 1/4 W',
    'RHV': 'Pelicula metalica 1 %, 1/4 W, 250 V',
    'RFUS': 'Resistencia FUSIBLE (flameproof) 1/2 W, 5 % (NFR25 o equivalente)',
    'X7R': 'Ceramico multicapa X7R 10 %, 50 V, paso 5 mm',
    'C100V': 'Ceramico multicapa X7R 10 %, 100 V, paso 5 mm',
    'C0G': 'Ceramico C0G/NP0 5 %, 50 V, paso 5 mm',
    'E50': 'Electrolitico 105 C, 50 V, D12,5 mm paso 5 mm',
    'E25': 'Electrolitico 105 C, 25 V, D5 mm paso 2 mm',
    'RECT': 'Diodo rectificador 1 A, 1000 V',
    'TVS': 'TVS 1500 W unidireccional, DO-201AE',
    'TVSB': 'TVS 600 W bidireccional, DO-15',
    'SCHOTTKY': 'Diodo Schottky 1 A, 40 V',
    'SIG': 'Diodo de senal 100 V, 200 mA',
    'SCH30': 'Diodo Schottky de senal 30 V, 200 mA',
    'PTC': 'Fusible rearmable PTC radial 0,5 A hold / 1 A trip, >= 60 V (RXEF050 o MF-R050)',
    'LED': 'LED 3 mm difuso, 2 mA',
    'REG': 'Regulador 5 V 1,5 A TO-220, L7805CV de ST (LCSC C111887), + disipador <= 21 K/W con pasta termica',
    'SOCKET': 'Montar sobre zocalo DIP',
    'NANO': 'Arduino Nano v3 (ATmega328P) sobre dos tiras hembra 1x15',
    'TRIM': 'Trimmer multivuelta 3296W, 25 vueltas',
    'KK': 'Conector 2,54 mm tipo KK / KF2510 con traba, macho vertical',
    'SCREW': 'Bornera tornillo 5,08 mm DORABO DB128V-5.08 (LCSC C2915639 2P, C2927513 5P); '
             'otra marca solo con paso 5,08 y pata que entre en 1,6 mm',
    'JMP': 'Tira de pines 2,54 mm + jumper',
    'TP': 'Punto de prueba: pad para lazo de alambre o pin',
    'HOLE': 'Agujero M3 sin metalizar',
    'OPTO': 'Optoacoplador PC817 DIP-4 THT (aislamiento 5000 Vrms, CTR >= 50 %), soldado SIN zocalo (ranura)',
}
