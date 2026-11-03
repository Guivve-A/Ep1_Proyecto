# Escribe EP1_reglas.RUL (reglas de diseno para importar en Altium) a partir de las reglas por defecto
# exportadas por Altium (EP1_disparo.RUL), cambiando valores y agregando reglas. Cada valor indica de donde
# sale: las reglas del proyecto de KiCad (disparo.kicad_pro), la capacidad de JLCPCB o el criterio de
# aislamiento del proyecto (7,5 mm medidos sobre el cobre, ver verificar_aislamiento.py).
# Uso: python reglas_altium.py
import os
import random
import string

AQUI = os.path.dirname(os.path.abspath(__file__))
ORIGEN = os.path.join(AQUI, 'EP1_disparo.RUL')
SALIDA = os.path.join(AQUI, 'EP1_reglas.RUL')
FIN = '\xb6'                      # cada registro de Altium termina en el caracter 0xB6

ISO = ['/COM_AIS', '/P1', '/P2', '/P3', '/P4', 'Net-(D12-A)', 'Net-(D12-K)', 'Net-(D13-A)', 'Net-(D13-K)',
       'Net-(D14-A)', 'Net-(D14-K)', 'Net-(D15-A)', 'Net-(D15-K)']
OPTOS = "(InComponent('U5') Or InComponent('U6') Or InComponent('U7') Or InComponent('U8'))"


def leer():
    regs = []
    for r in open(ORIGEN, 'rb').read().decode('latin-1').split('\r\n'):
        r = r.strip().rstrip(FIN)
        if r:
            regs.append([kv.split('=', 1) for kv in r.split('|')])
    return regs


def valor(reg, k):
    return next(v for kk, v in reg if kk == k)


def poner(reg, k, v):
    for kv in reg:
        if kv[0] == k:
            kv[1] = v
            return
    raise KeyError(k)


def uid():
    return ''.join(random.choice(string.ascii_uppercase) for _ in range(8))


def copia(reg, nombre, prioridad, s1, s2='All', **valores):
    n = [list(kv) for kv in reg]
    poner(n, 'NAME', nombre)
    poner(n, 'UNIQUEID', uid())
    poner(n, 'PRIORITY', str(prioridad))
    poner(n, 'SCOPE1EXPRESSION', s1)
    poner(n, 'SCOPE2EXPRESSION', s2)
    for k, v in valores.items():
        poner(n, k, v)
    return n


def main():
    random.seed(20261031)
    regs = leer()
    por_nombre = {valor(r, 'NAME'): r for r in regs}
    nuevas = []
    # Separacion. Prioridad 1 = la mas especifica.
    base = por_nombre['Clearance']
    # 7,5 mm entre el lado aislado y el no aislado: criterio del proyecto (verificar_aislamiento.py). Los PC817
    # quedan fuera de la segunda clase: su separacion entre pads (6,02 mm, mas la ranura) es la del componente.
    nuevas.append(copia(base, 'Aislamiento_barrera', 1, "InNetClass('ISO')",
                        "(Not InNetClass('ISO')) And (Not " + OPTOS + ')', GAP='7.5mm', GENERICCLEARANCE='7.5mm'))
    # 0,3 mm de los rellenos: clearance local de las zonas de KiCad.
    nuevas.append(copia(base, 'Clearance_poligonos', 2, 'InPolygon', 'All', GAP='0.3mm', GENERICCLEARANCE='0.3mm'))
    # 0,25 mm en la clase POWER (VBUS y AC): clase POWER de KiCad.
    nuevas.append(copia(base, 'Clearance_POWER', 3, "InNetClass('POWER')", 'All', GAP='0.25mm', GENERICCLEARANCE='0.25mm'))
    # 0,2 mm por defecto: clase Default y min_clearance de KiCad (JLCPCB fabrica 0,127 mm).
    poner(base, 'PRIORITY', '4')
    poner(base, 'GAP', '0.2mm')
    poner(base, 'GENERICCLEARANCE', '0.2mm')
    # Ancho de pista: minimo 0,25 mm (min_track_width de KiCad), maximo 1,0 mm, preferido 0,3 mm (clase Default).
    w = por_nombre['Width']
    poner(w, 'MINLIMIT', '0.25mm')
    poner(w, 'MAXLIMIT', '1mm')
    poner(w, 'PREFEREDWIDTH', '0.3mm')
    # Vias: 0,8 / 0,4 mm (clase Default); limites 0,7-1,2 mm y 0,3-0,6 mm (min_via_diameter y clase POWER).
    v = por_nombre['RoutingVias']
    for k, x in (('HOLEWIDTH', '0.4mm'), ('WIDTH', '0.8mm'), ('MINHOLEWIDTH', '0.3mm'), ('MINWIDTH', '0.7mm'),
                 ('MAXHOLEWIDTH', '0.6mm'), ('MAXWIDTH', '1.2mm')):
        poner(v, k, x)
    # Agujeros: 0,3 mm (min_through_hole_diameter) a 3,3 mm (M3 de 3,2 mm).
    h = por_nombre['HoleSize']
    poner(h, 'MINLIMIT', '0.3mm')
    poner(h, 'MAXLIMIT', '3.3mm')
    # Entre agujeros: 0,5 mm (min_hole_to_hole de KiCad).
    poner(por_nombre['HoleToHoleClearance'], 'GAP', '0.5mm')
    # Mascara: expansion 0 (KiCad); las vias van tapadas (propiedad de cada via). Puente minimo de mascara 0,1 mm (JLCPCB).
    poner(por_nombre['SolderMaskExpansion'], 'EXPANSION', '0mm')
    poner(por_nombre['MinimumSolderMaskSliver'], 'MINSOLDERMASKWIDTH', '0.1mm')
    # Serigrafia: 0,15 mm a la mascara y entre textos (min_silk_clearance de KiCad; JLCPCB pide 0,15 mm a pads).
    poner(por_nombre['SilkToSolderMaskClearance'], 'MINSILKSCREENTOMASKGAP', '0.15mm')
    poner(por_nombre['SilkToSilkClearance'], 'SILKTOSILKCLEARANCE', '0.15mm')
    # Conexion a poligonos: alivio de 0,5 mm de rayo y 0,5 mm de separacion, 4 rayos (zonas de KiCad).
    pc = por_nombre['PolygonConnect']
    nuevas.append(copia(pc, 'PolygonConnect_vias', 1, 'IsVia', 'All', CONNECTSTYLE='Direct'))
    nuevas.append(copia(pc, 'PolygonConnect_PC817', 2, OPTOS, 'All', CONNECTSTYLE='NoConnect'))
    poner(pc, 'PRIORITY', '3')
    poner(pc, 'RELIEFCONDUCTORWIDTH', '0.5mm')
    poner(pc, 'AIRGAPWIDTH', '0.5mm')
    poner(pc, 'RELIEFENTRIES', '4')
    # Separacion entre componentes: 0,2 mm (las huellas de KiCad no traen cuerpos 3D).
    cc = por_nombre['ComponentClearance']
    poner(cc, 'GAP', '0.2mm')
    poner(cc, 'VERTICALGAP', '0.2mm')
    todas = regs + nuevas
    with open(SALIDA, 'wb') as f:
        for r in todas:
            f.write(('|'.join('%s=%s' % (k, v) for k, v in r) + FIN + '\r\n').encode('latin-1'))
    print('reglas escritas:', len(todas), '(nuevas %d)' % len(nuevas), '->', SALIDA)
    print('clase ISO:', ';'.join(ISO))


if __name__ == '__main__':
    main()
