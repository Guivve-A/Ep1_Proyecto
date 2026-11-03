# Calculos de diseno del sistema de disparo EP1 (fuente unica de valores para la memoria).
# Uso: python calculos.py  -> calculos.json + resumen en consola. Cada verificacion imprime OK o FALLA.
# Rev 1.1 (2026-10-31): peor caso con los limites de las hojas de datos de las piezas compradas (BOM de LCSC).
# Cada parametro de hoja de datos esta en HOJA con su documento, tabla y condicion; los supuestos que hay
# que medir en banco estan en SUPUESTOS. La memoria publica ambas listas.
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
R = {}          # resultados
CHK = []        # (descripcion, ok, detalle)
HOJA = []       # (pieza, parametro, valor, fuente)
SUPUESTOS = []  # (parametro, valor, motivo)


def chk(desc, ok, det):
    CHK.append((desc, bool(ok), det))


def hoja(pieza, parametro, valor, fuente):
    HOJA.append((pieza, parametro, valor, fuente))
    return valor


def supuesto(parametro, valor, motivo):
    SUPUESTOS.append((parametro, valor, motivo))
    return valor


# ------------------------------------------------------------------ red y transformador
F = 60.0
V_RED = 120.0                 # primario conectado a L1-N (120 V)
TOL_RED = 0.10                # +-10 % de variacion de red
T_PRI, T_SEC, T_I = 220.0, 24.0, 0.5   # transformador del enunciado: 220 V / 24 V, 500 mA
K_VACIO = (1.10, supuesto('Sobretension en vacio del transformador de 12 VA', 1.25,
                          'Tipica de transformadores pequenos; medir el secundario en vacio'))
Vs_nom = T_SEC * V_RED / T_PRI                     # secundario a carga nominal con 120 V
Vs_min = Vs_nom * (1 - TOL_RED)                    # carga nominal, red baja
Vs_max = Vs_nom * K_VACIO[1] * (1 + TOL_RED)       # vacio, red alta
R.update(Vs_nom=Vs_nom, Vs_min=Vs_min, Vs_max=Vs_max)

# ------------------------------------------------------------------ rectificador y bus DC
VF = hoja('1N4007RLG (onsemi)', 'VF max a 1 A, 25 C', 1.1, '1N4001-D, Maximum Ratings/Electrical, vF 0,93 tip, 1,1 max')
C_BUS = 1000e-6
I_CARGA = supuesto('Consumo maximo del riel de 5 V', 0.100,
                   'Nano 25 mA, OLED 20 mA, LED 15 mA, optos 40 mA y LM393; medir en banco')
I_TIP = 0.060
Vbus_pk_min = Vs_min * math.sqrt(2) - 2 * VF
dV = I_CARGA / (2 * F * C_BUS)
Vbus_valle_min = Vbus_pk_min - dV
Vbus_max = Vs_max * math.sqrt(2) - 2 * 0.7          # vacio: diodos casi sin corriente
R.update(Vbus_pk_min=Vbus_pk_min, dV_rizado=dV, Vbus_valle_min=Vbus_valle_min, Vbus_max=Vbus_max)
VI_MIN_7805 = hoja('L7805CV (ST)', 'VI minima con VO especificada', 7.0, 'DocID2143 Rev 34, tabla 10 (VI = 7 a 18 V)')
chk('7805: entrada minima >= 7,0 V (condicion de la tabla 10 de ST)', Vbus_valle_min >= VI_MIN_7805, '%.2f V' % Vbus_valle_min)
VC_BUS = 50.0
chk('Condensador del bus de 50 V > Vbus maximo (con 20 % de margen)', Vbus_max < VC_BUS * 0.8, '%.1f V' % Vbus_max)
I_RIZO = hoja('50PX1000MEFC12.5X25 (Rubycon)', 'Rizado admisible 105 C, 120 Hz', 1.060, 'Serie PX, tabla STANDARD SIZE (50 V, 1000 uF, 12,5x25)')

# TVS de bus como crowbar ante conexion accidental del primario a 220 V. Rev 1.1: 1.5KE30A en lugar de 1.5KE33A.
# Con el 33A, el bus fijado podia pasar los 35 V maximos del 7805 (VBR max 34,7 V mas la resistencia dinamica y
# el coeficiente de temperatura); con el 30A queda por debajo y sigue sin conducir en operacion normal.
FUENTE_TVS = 'Serie 1.5KE (Littelfuse), tabla de caracteristicas, fila 1.5KE30A'
TVS_BUS = dict(nombre='1.5KE30A', VRWM=hoja('1.5KE30A-B (Littelfuse)', 'VR (stand-off)', 25.6, FUENTE_TVS),
               VBR_min=hoja('1.5KE30A-B (Littelfuse)', 'VBR min a 1 mA', 28.5, FUENTE_TVS),
               VBR_max=hoja('1.5KE30A-B (Littelfuse)', 'VBR max a 1 mA', 31.5, FUENTE_TVS),
               VC=hoja('1.5KE30A-B (Littelfuse)', 'VC max a IPP 36,7 A', 41.4, FUENTE_TVS), IPP=36.7)
VI_ABS_7805 = hoja('L7805CV (ST)', 'VI max absoluta (VO 5 a 18 V)', 35.0, 'DocID2143 Rev 34, tabla 1')
chk('TVS de bus no conduce en operacion normal (Vbus_max < VR)', Vbus_max < TVS_BUS['VRWM'], '%.1f < %.1f V' % (Vbus_max, TVS_BUS['VRWM']))
Vbus_220 = T_SEC * K_VACIO[0] * math.sqrt(2) - 1.4
chk('Con el primario a 220 V el TVS conduce (bus sin fijar > VBR max)', Vbus_220 > TVS_BUS['VBR_max'], 'Vbus(220 V) = %.1f V > %.1f V' % (Vbus_220, TVS_BUS['VBR_max']))
R['Vbus_220'] = Vbus_220
# bus fijado en la falla: VBR max, +0,1 %/C sobre 25 C hasta 70 C, mas la resistencia dinamica a 2 A (cota alta de la
# corriente de falla de un transformador de 12 VA; supuesto)
I_FALLA_TVS = supuesto('Corriente de falla del secundario con el primario a 220 V', 2.0,
                       'Cota alta para un transformador de 12 VA; depende de su impedancia interna (medir)')
R_DIN = (TVS_BUS['VC'] - TVS_BUS['VBR_max']) / TVS_BUS['IPP']
V_FIJADO = TVS_BUS['VBR_max'] * (1 + 0.001 * 45) + R_DIN * I_FALLA_TVS
R['Vbus_fijado_220'] = V_FIJADO
chk('Con el primario a 220 V el bus fijado queda bajo los 35 V maximos del 7805', V_FIJADO < VI_ABS_7805,
    '%.1f V < %.0f V' % (V_FIJADO, VI_ABS_7805))

# corriente eficaz del secundario con filtro capacitivo ~2,2 x Idc (conduccion de ~30 grados)
I_sec_rms = 2.2 * I_CARGA
FUS = hoja('RXEF050 (Littelfuse)', 'IHOLD a 20 C', 0.50, 'SCD25219 rev I, tabla II (ITRIP 1,00 A; 72 V max)')
chk('PTC: corriente eficaz del secundario < 75 % de IHOLD (20 C)', I_sec_rms < 0.75 * FUS,
    '%.0f mA eficaces (la reduccion de IHOLD con la temperatura hay que leerla en el catalogo RXEF)' % (I_sec_rms * 1000))
R['I_sec_rms'] = I_sec_rms
I_C_rms = math.sqrt(I_sec_rms ** 2 - I_CARGA ** 2)
chk('Condensador del bus: rizado eficaz < rizado admisible', I_C_rms < I_RIZO, '%.2f A < %.2f A' % (I_C_rms, I_RIZO))
R['I_C_rms'] = I_C_rms

# ------------------------------------------------------------------ regulador 7805
Vbus_avg_max = Vbus_max - dV / 2
P_7805_max = (Vbus_avg_max - 5.0) * I_CARGA
P_7805_tip = ((Vs_nom * 1.15 * math.sqrt(2) - 1.6) - 5.0) * I_TIP
TH_JC = hoja('L7805CV (ST)', 'RthJC TO-220', 5.0, 'DocID2143 Rev 34, tabla 2')
TJ_MAX = hoja('L7805CV (ST)', 'TJ max (L78xxC)', 125.0, 'DocID2143 Rev 34, tabla 1 (TOP 0 a 125 C)')
TH_CS = supuesto('RthCS con pasta termica', 1.0, 'Valor usual de TO-220 con pasta; no esta en la hoja')
TH_SA = supuesto('RthSA del disipador', 21.0, 'Especificacion de compra del disipador (<= 21 K/W)')
TA = supuesto('Temperatura dentro de la caja', 45.0, 'Caja cerrada; medir')
Tj = TA + P_7805_max * (TH_JC + TH_CS + TH_SA)
R.update(P_7805_max=P_7805_max, P_7805_tip=P_7805_tip, Tj_7805=Tj)
chk('7805: Tj < 125 C con disipador de 21 K/W en el peor caso', Tj < TJ_MAX, 'Tj = %.0f C (P = %.2f W)' % (Tj, P_7805_max))

# ------------------------------------------------------------------ crowbar de 5 V con TL431 + SCR
# V_trip = Vref (1 + R4/R5) + Iref R4. Rev 1.1: R4 baja de 14 k a 12,7 k. Con 14 k el peor caso llegaba a
# 6,29 V en el riel, sobre los 6,0 V del ATmega328P; el margen dependia de la caida del Schottky D7, que la hoja
# no garantiza a pocos mA.
VREF_25 = (hoja('TL431ACLPR (TI)', 'Vref min a 25 C', 2.470, 'SLVS543O, 7.8 (TL431AC), VKA = Vref, IKA = 10 mA'),
           2.495, hoja('TL431ACLPR (TI)', 'Vref max a 25 C', 2.520, 'SLVS543O, 7.8'))
VI_DEV = hoja('TL431ACLPR (TI)', 'VI(dev) max en 0 a 70 C', 0.025, 'SLVS543O, 7.8 (dispositivos que no son SOT-23)')
IREF_MAX = hoja('TL431ACLPR (TI)', 'Iref max + II(dev) max', 4e-6 + 1.2e-6, 'SLVS543O, 7.8 (4 uA + 1,2 uA)')
IMIN_TL431 = hoja('TL431ACLPR (TI)', 'Imin max (regulacion)', 0.6e-3, 'SLVS543O, 7.8')
VO_MAX_7805 = hoja('L7805CV (ST)', 'VO max (5 mA a 1 A, VI 7 a 18 V, TJ 0 a 125 C)', 5.25, 'DocID2143 Rev 34, tabla 10')
VO_MIN_7805 = 4.75
VCC_ABS = hoja('ATmega328P (Microchip)', 'Maximum operating voltage (maximo absoluto)', 6.0, 'Datasheet 7810, 28.1 Absolute Maximum Ratings')
RT, RB = 12.7e3, 10.0e3
TOL_R = 0.01 + 100e-6 * 45            # 1 % + 100 ppm/C en 45 C de excursion
V_trip = VREF_25[1] * (1 + RT / RB) + 2e-6 * RT
V_trip_min = (VREF_25[0] - VI_DEV) * (1 + RT * (1 - TOL_R) / (RB * (1 + TOL_R)))
V_trip_max = (VREF_25[2] + VI_DEV) * (1 + RT * (1 + TOL_R) / (RB * (1 - TOL_R))) + IREF_MAX * RT * (1 + TOL_R)
R.update(V_trip=V_trip, V_trip_min=V_trip_min, V_trip_max=V_trip_max, RT=RT, RB=RB)
chk('Crowbar no dispara con la VO maxima del 7805 (margen >= 0,2 V)', V_trip_min - VO_MAX_7805 >= 0.2,
    'dispara entre %.2f y %.2f V; VO max %.2f V' % (V_trip_min, V_trip_max, VO_MAX_7805))
chk('Crowbar actua por debajo de 6,0 V aun sin la caida de D7 (ATmega328P)', V_trip_max <= VCC_ABS,
    '%.2f V <= %.1f V' % (V_trip_max, VCC_ABS))
# disparo del SCR: Q2 (2N3906) saturado entrega la corriente de compuerta por R9 (330) con R10 (1 k) a GND
IGT = hoja('MCR100-8 (XCH)', 'IGT max (VD 12 V, RL 33 ohm)', 200e-6, 'Hoja XCH MCR100-8, caracteristicas electricas')
VGT = hoja('MCR100-8 (XCH)', 'VGT max', 1.0, 'Hoja XCH MCR100-8, caracteristicas electricas')
HFE = hoja('2N3906BU (onsemi)', 'hFE min a IC 10 mA, VCE 1 V', 100, '2N3906-D, ON characteristics')
R6, R7, R8, R9, R10 = 1e3, 4.7e3, 10e3, 330.0, 1e3
VKA_ON = VREF_25[2] + VI_DEV            # el catodo del TL431 no baja de Vref
IG = (V_trip_min - 0.25 - VGT) / R9 - VGT / R10
IC_Q2 = (V_trip_min - 0.25 - VGT) / R9
IB_Q2 = (V_trip_min - 0.7 - VKA_ON) / R7 - 0.7 / R8
IKA = (V_trip_min - VKA_ON) / R6 + IB_Q2
R.update(IG_SCR_mA=IG * 1e3, IB_Q2_mA=IB_Q2 * 1e3, IKA_mA=IKA * 1e3)
chk('Corriente de compuerta del SCR >= IGT max con el umbral minimo', IG > IGT, '%.1f mA > %.1f mA' % (IG * 1e3, IGT * 1e3))
chk('Q2 satura (IB > IC / hFE min)', IB_Q2 > IC_Q2 / HFE, 'IB %.2f mA > %.2f mA' % (IB_Q2 * 1e3, IC_Q2 / HFE * 1e3))
chk('TL431 conduce mas que Imin al disparar', IKA > IMIN_TL431, '%.1f mA > %.1f mA' % (IKA * 1e3, IMIN_TL431 * 1e3))

# ------------------------------------------------------------------ detector de cruce por cero
R_SER, R_SH = 150e3, 10e3
k_div = R_SH / (R_SER + R_SH)
R_nodo = R_SER * R_SH / (R_SER + R_SH)
C_F = 1e-9
tau = R_nodo * C_F
R_HIS = 2.2e6
V_PU = 5.0
dV_nodo = V_PU * R_nodo / (R_HIS + R_nodo)
dV_sec = dV_nodo / k_div
Vpk_sec_min = Vs_min * math.sqrt(2)
fase_his = math.degrees(math.asin(dV_sec / Vpk_sec_min))
fase_rc = math.degrees(2 * math.pi * F * tau)
Vnodo_max = (Vs_max * math.sqrt(2)) * k_div
Vnodo_220 = (T_SEC * K_VACIO[1] * 1.1 * math.sqrt(2)) * k_div
R.update(k_div=k_div, R_nodo=R_nodo, tau_us=tau * 1e6, histeresis_mV=dV_nodo * 1000, histeresis_sec_V=dV_sec,
         fase_his_deg=fase_his, fase_rc_deg=fase_rc, Vnodo_max=Vnodo_max, Vnodo_220=Vnodo_220)
VICR = hoja('LM393P (TI)', 'VICR max, rango completo (0 a 70 C)', VO_MIN_7805 - 2.0, 'Hoja LM393, VICR: 0 a VCC - 2 V')
VI_NEG = hoja('LM393P (TI)', 'Entrada minima (maximo absoluto)', -0.3, 'Hoja LM393, Absolute Maximum Ratings, VI -0,3 a 36 V')
chk('LM393: entrada dentro del modo comun con 120 V (VCC 4,75 V, 0 a 70 C)', Vnodo_max < VICR, '%.2f V < %.2f V' % (Vnodo_max, VICR))
# Con el primario a 220 V (falla) la entrada llega a Vnodo_220 y puede salir del modo comun garantizado a 70 C
# (VCC - 2 V); a 25 C (VCC - 1,5 V) queda dentro. No se depende del detector en esa falla: el firmware corta los
# pulsos con VBUS > 27 V (disparo_ep1.ino, VBUS_MAX; revisado cada 10 ms), el TVS fija el bus y el PTC abre.
R['VICR_70C'] = VICR
R['VICR_25C'] = VO_MIN_7805 - 1.5
VBUS_MAX_FW = 27.0
chk('Con el primario a 220 V el firmware corta los pulsos (bus fijado por el TVS > 27 V)',
    min(Vbus_220, TVS_BUS['VBR_min']) > VBUS_MAX_FW, 'bus >= %.1f V > %.0f V' % (min(Vbus_220, TVS_BUS['VBR_min']), VBUS_MAX_FW))
# entrada A2 (VBUS / 5,7 por R2 47 k y R3 10 k) en esa falla: la protege el diodo interno del ATmega
I_INY = hoja('ATmega328P (Microchip)', 'Corriente de inyeccion max a VCC = 5 V', 1.0e-3, 'Datasheet 7810, 28.1 Absolute Maximum Ratings')
R_TH = 47e3 * 10e3 / 57e3
I_A2 = (TVS_BUS['VC'] * 10 / 57 - (VO_MIN_7805 + 0.5)) / R_TH
R['I_A2_mA'] = I_A2 * 1e3
chk('Entrada A2 con el bus en VC del TVS (%.1f V): corriente inyectada < 1 mA' % TVS_BUS['VC'], I_A2 < I_INY, '%.2f mA' % (I_A2 * 1e3))
chk('Error de fase del detector < 2 grados', fase_his + fase_rc < 2.0, '%.2f + %.2f grados' % (fase_his, fase_rc))
Vneg = -0.9 * k_div
chk('Entrada del LM393 > -0,3 V (terminal AC a -0,9 V por el puente)', Vneg > VI_NEG, '%.3f V' % Vneg)

# ------------------------------------------------------------------ temporizacion (Timer1, 16 MHz / 8)
TICK = 0.5e-6
T_red = 1 / F
res_deg = 360 * TICK / T_red
R.update(res_deg=res_deg, ticks_periodo=T_red / TICK)
chk('Periodo de 60 Hz cabe en el contador de 16 bits', T_red / TICK < 65535, '%d ticks' % round(T_red / TICK))
PW = 200e-6
pw_deg = 360 * PW / T_red
ALFA_MIN, ALFA_MAX = 5.0, 170.0
R.update(pw_deg=pw_deg, ALFA_MIN=ALFA_MIN, ALFA_MAX=ALFA_MAX)
chk('El pulso termina antes del siguiente cruce con alfa maximo', ALFA_MAX + 10 + pw_deg < 180 + 10 + 1e-9, 'alfa + pw = %.1f grados' % (ALFA_MAX + pw_deg))
T_OPTO = hoja('PC817X3NSZ9F (Sharp)', 'tr, tf max (VCE 2 V, IC 2 mA, RL 100 ohm)', 18e-6, 'Especificacion PC817 (2013), 3.2')
chk('El PC817 conmuta en mucho menos que el pulso de 200 us', 5 * T_OPTO < PW, '5 x %.0f us < %.0f us' % (T_OPTO * 1e6, PW * 1e6))

# ------------------------------------------------------------------ driver y salida aislada
VCE_ULN = hoja('ULN2003AN (TI)', 'VCE(sat) max a IC 100 mA', 1.1, 'Hoja ULN2003A, caracteristicas electricas')
VF_LED = hoja('PC817X3NSZ9F (Sharp)', 'VF max a IF 20 mA', 1.4, 'Especificacion PC817 (2013), 3.2')
R_LED = 270.0
IF_LED = (VO_MIN_7805 - VF_LED - VCE_ULN) / (R_LED * 1.01)        # peor caso: riel bajo, caidas maximas
IC_RANGO_C = hoja('PC817X3NSZ9F (Sharp)', 'IC min rango C (IF 5 mA, VCE 5 V)', 10e-3, 'Especificacion PC817 (2013), 6.3: X3 = rango C, 10 a 20 mA')
DEGRAD = hoja('PC817X3NSZ9F (Sharp)', 'Perdida de emision del LED a 5 anos', 0.5, 'Especificacion PC817, Attachment-1, 2.1 (50 %/5 anos)')
CTR_MIN = IC_RANGO_C / 5e-3 * DEGRAD          # 200 % al comprar, 100 % tras la degradacion de 5 anos
IC_min = min(IF_LED, 5e-3) * CTR_MIN
R.update(IF_LED_mA=IF_LED * 1000, IC_min_mA=IC_min * 1000, CTR_MIN=CTR_MIN)
VCE_OPTO = hoja('PC817X3NSZ9F (Sharp)', 'VCE(sat) max (IF 20 mA, IC 1 mA)', 0.2, 'Especificacion PC817 (2013), 3.2')
VF_SER = hoja('1N4148 (onsemi)', 'VF max a 5 mA', 0.72, '1N914-D, Forward Voltage (IF = 5 mA)')
VRWM_SAL = hoja('P6KE22CA (Brightking)', 'VRWM', 18.8, 'Hoja P6KE, fila P6KE22CA (VBR 20,9 a 23,1 V)')
res = {}
for vpu, rpu, vil in ((15.0, 10e3, hoja('CD4011B (TI), entrada G del Mawdsley\'s', 'VIL max a VDD 15 V', 4.0, 'SCHS021D, Static Electrical Characteristics')),
                      (5.0, 10e3, hoja('CD4011B (TI), entrada G del Mawdsley\'s', 'VIL max a VDD 5 V', 1.5, 'SCHS021D, Static Electrical Characteristics'))):
    ig = vpu / rpu
    vol = VCE_OPTO + VF_SER + ig * 470
    res[vpu] = (ig, vol)
    chk('Nivel bajo en la entrada G con pull-up de %d V < VIL (%.1f V)' % (vpu, vil), vol < vil, 'VOL = %.2f V' % vol)
    chk('El optoacoplador satura con pull-up de %d V (IC min > 2 x IG)' % vpu, IC_min > 2 * ig,
        'IC >= %.1f mA (CTR %.0f %% tras 5 anos), IG = %.2f mA' % (IC_min * 1000, CTR_MIN * 100, ig * 1000))
chk('TVS de salida no conduce con el pull-up de 15 V del Mawdsley\'s', 15.0 < VRWM_SAL, '15 V < VRWM %.1f V' % VRWM_SAL)
R['salida'] = {str(k): dict(IG_mA=v[0] * 1000, VOL=v[1]) for k, v in res.items()}
V_FALLA = 270 * math.sqrt(2)
I_FALLA = (V_FALLA - 29.0) / 470
P_FUNDE = hoja('NFR25H (Vishay)', 'Funde en <= 3 s con 20 W (1 ohm a 15 k)', 20.0, 'Doc. 28737, Fusing Characteristics (lectura de la curva)')
R.update(I_falla=I_FALLA, P_falla=I_FALLA ** 2 * 470)
chk('Falla (salida a 270 VAC): la resistencia fusible abre (P > 20 W de la curva)', (I_FALLA / math.sqrt(2)) ** 2 * 470 > P_FUNDE,
    '%.2f A pico, %.0f W eficaces' % (I_FALLA, (I_FALLA / math.sqrt(2)) ** 2 * 470))
hoja('PC817X3NSZ9F (Sharp)', 'Tension de aislamiento', '5 kVrms', 'Especificacion PC817 (2013), 3.1 (CA 1 min)')

# ------------------------------------------------------------------ puente del Mawdsley's (verificacion teorica)
V_PUENTE = 267.0              # medido en la Practica 2 del equipo
alfas = [0, 18, 30, 45, 60, 90, 120, 150, 170]
tabla = []
for a in alfas:
    vr = math.sqrt(2) * V_PUENTE / math.pi * (1 + math.cos(math.radians(a)))
    vl = 2 * math.sqrt(2) * V_PUENTE / math.pi * math.cos(math.radians(a))
    tabla.append(dict(alfa=a, t_ms=a / 360 * T_red * 1000, Vdc_R=vr, Vdc_L=vl))
R['tabla_puente'] = tabla
v18 = math.sqrt(2) * V_PUENTE / math.pi * (1 + math.cos(math.radians(18)))
chk('Modelo del puente vs Practica 2 (alfa 18: 234,5 V medidos)', abs(v18 - 234.5) < 2.0, '%.1f V calculados' % v18)
BURST = 2.5e-3
R['burst_deg'] = 360 * BURST / T_red

json.dump(dict(resultados=R, verificaciones=[dict(d=d, ok=o, det=t) for d, o, t in CHK],
               hojas_de_datos=[dict(pieza=p, parametro=q, valor=v, fuente=f) for p, q, v, f in HOJA],
               supuestos=[dict(parametro=p, valor=v, motivo=m) for p, v, m in SUPUESTOS]),
          open(os.path.join(HERE, 'calculos.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
with open(os.path.join(HERE, 'verificaciones.txt'), 'w', encoding='utf-8') as fh:
    for d, o, t in CHK:
        linea = '%-6s %s: %s' % ('OK' if o else 'FALLA', d, t)
        print(linea)
        fh.write(linea + '\n')
print('Vs_nom %.2f V | Vs_max %.2f V | Vbus_max %.1f V | P7805 %.2f W | crowbar %.2f-%.2f V | histeresis %.2f V sec | fase %.2f grados'
      % (Vs_nom, Vs_max, Vbus_max, P_7805_max, V_trip_min, V_trip_max, dV_sec, fase_his + fase_rc))
print('%d verificaciones, %d fallas; %d parametros de hoja de datos; %d supuestos'
      % (len(CHK), sum(1 for c in CHK if not c[1]), len(HOJA), len(SUPUESTOS)))
