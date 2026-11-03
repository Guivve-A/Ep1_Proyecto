# Resultado: validación de EP1 en Altium Designer 26.10 (CAMtastic)

Fecha: 2026-10-09. Hecha con Computer use sobre Altium Designer 26.10.1 (CAMtastic), siguiendo
`PENDIENTE_validacion_altium.md`.

## Veredicto

**Los archivos de fabricación de EP1 quedan validados para JLCPCB** (2 capas). Hay que enviar el ZIP
original de KiCad, sin cambios:

`EP1_disparo/kicad/salidas/disparo/disparo_fabricacion_gerber_drill.zip`

- Los 10 archivos que se validaron en Altium son **idénticos byte a byte (SHA-256)** a los del ZIP.
- No hay que corregir nada en KiCad.
- Todas las diferencias que salieron en CAMtastic tienen causa explicada: o son limitaciones del
  importador de CAMtastic, o no son defectos (ver abajo).

| Verificación | Criterio | Resultado |
|---|---|---|
| Netlist extraído del cobre por **Altium** contra el IPC-D-356 de KiCad | 0 abiertos, 0 cortos | **0 abiertos, 0 cortos**; 422/422 puntos emparejados; 72/72 redes |
| Autoprueba del comparador (corto y abierto inyectados) | debe detectarlos | detectó el corto +5V↔/COM_AIS y el abierto en +5V |
| DRC/DFM de CAMtastic con reglas JLCPCB (18 reglas, Auto Fix **apagado**) | 0 | 0 en 16 reglas; 4 + 91 marcas explicadas, ninguna es defecto |
| Cobre al borde (contorno y ranuras), medido sobre los Gerber | ≥ 0,30 mm | **0,500 mm** mínimo en F_Cu y B_Cu |
| Ranuras de aislamiento | ancho ≥ 1,0 mm | 4 ranuras de **1,50 mm** × 6,94 mm |
| Herramientas de taladro leídas por CAMtastic | iguales al archivo | 11 diámetros iguales (3,20 NPTH; 0,40 a 1,30 PTH) |

Esto se suma a lo ya verificado sin Altium: `verificar_gerber.py` (0 abiertos, 0 cortos, con
autoprueba), DRC/ERC de KiCad en 0 y aislamiento OK.

## Reglas usadas en el DRC/DFM (mils; 1 mil = 0,0254 mm)

Archivo de reglas: `altium_cam/salida_camtastic/reglas_dfm_jlcpcb.drc`.

| Regla | Umbral | Resultado | Comentario |
|---|---|---|---|
| Anillo anular taladro→pad | 5,12 (0,13 mm) | 0 | |
| Anillo anular taladro→máscara | 5,0 | **4** | H1–H4, ver hallazgo D |
| Anillo anular pad→máscara | 0 | 0 | el diseño usa expansión de máscara 0 (abertura = pad) |
| Separación pad-pad / pad-pista / pista-pista | 5,0 (0,127 mm) | 0 / 0 / 0 | |
| Diámetro mínimo de pad / ancho mínimo de pista | 5,0 | 0 / 0 | |
| Puente de máscara (solder bridging) | 4,0 (0,10 mm) | 0 | |
| Cortos de alimentación, pads no funcionales, serigrafía sobre máscara | — | 0 / 0 / 0 | |
| Taladros dobles / agujeros que se tocan | — | 0 / 0 | |
| Térmicos estrangulados (starved) | 4,0 | 0 | |
| Cortos de red | — | 0 | |
| Antenas de red | — | **91** | ver hallazgo E |

Reporte: `altium_cam/salida_camtastic/DrcReport_CAMtastic_JLCPCB.rpt` y la captura
`capturas/01_drc_dfm_resumen_jlcpcb.jpg`.

## Hallazgos y causas

### A. CAMtastic ignora el punto decimal del Excellon de KiCad (limitación de Altium)

El taladro de KiCad es métrico decimal (`X104.064Y-64.064`). CAMtastic quita el punto y aplica el
formato de dígitos fijo, así que leyó todo a 1/10 de escala (captura
`06_taladro_decimal_mal_leido.jpg`).

- **Solución, solo para CAMtastic:** se exportó otra vez desde el **mismo** `disparo.kicad_pcb` con
  `kicad-cli pcb export drill --excellon-zeros-format keep` (formato 3.3 mm con ceros), en
  `altium_cam/taladro_entero_3p3/`.
- `comparar_taladros.py` prueba que es **idéntica** a la decimal agujero por agujero (422 PTH y
  4 NPTH).
- **JLCPCB lee sin problema el formato decimal de KiCad**, así que el ZIP no cambia.

### B. CAMtastic no importa el IPC-D-356 de KiCad («No recognized CAM files»)

Se probó con la cabecera estilo Altium y con registros de 80 columnas, y falló igual.

- **Alternativa equivalente:** se extrajo el netlist del cobre en CAMtastic, se exportó
  (File → Export → Netlist, IPC-D-356A) y se comparó con el IPC de KiCad con
  `comparar_ipc_altium.py`. El script empareja los puntos por coordenada (tolerancia de 5 µm) y
  exige que la partición en redes sea la misma.

### C. CAMtastic no conecta los pads hechos con macro de apertura (limitación de Altium)

Con los Gerber originales salieron 22 redes partidas, 0 cortos (`intento1_macros_kicad/`).

- Los 36 pads que KiCad escribe con las macros `RoundRect` (34) y `RotRect` (2) quedaron aislados
  en el netlist de CAMtastic. Cada red partida se explicaba por ellos (`diagnostico_aperturas.py`).
- Expandir la macro a valores numéricos no lo arregló (intento 2): el extractor no conecta pistas a
  flashes de macro.
- Con los pads convertidos en regiones G36 quedaron 3 redes partidas (intento 3): CAMtastic solo
  une capas por un taladro que cae sobre un flash, no sobre una región.
- **Juego final, solo para CAMtastic** (`altium_cam/juego_camtastic_regiones/`, generado por
  `macros_a_regiones.py --flash`):
  - cada pad de macro pasa a ser una región con el mismo contorno, con esquinas de 32 segmentos por
    cuarto (error de cuerda de 0,3 µm);
  - más un flash de Ø0,30 mm en el centro, contenido en el pad, que no agrega cobre.
- **Equivalencia probada** con `comparar_render.py` (pygerber a 0,05 mm/px):
  - todas las diferencias están a ≤ 3 px (0,15 mm) de un borde, por el rasterizado;
  - 0 píxeles distintos lejos de los bordes, en F_Cu, B_Cu y las dos máscaras.
- **Con ese juego, el netlist de Altium es igual al de KiCad: 0 abiertos y 0 cortos.**
- No es un defecto de los Gerber: `RoundRect` es una macro estándar de Gerber X2 que KiCad usa
  desde la versión 6 y que JLCPCB fabrica a diario. Al subir el ZIP, revisar en el visor de JLCPCB
  que estén dibujados los pin 1 de esos 36 pads:
  - `RoundRect`: D1–D19, C1, C3, C13, J1–J5, J8, U2, U4 y U5–U8;
  - `RotRect`: LED1 y LED2.

### D. «Anillo anular taladro→máscara» = 4: agujeros de montaje H1–H4

Las 4 marcas son los NPTH de Ø3,2 mm. La máscara abre exactamente 3,2 mm y no hay cobre (huella
MountingHole), así que la distancia es 0,000 mm (captura `02_drill_mask_ref0_npth.jpg`).

Es lo correcto para un agujero no metalizado: **no es defecto**. Los separadores y tornillos de
nylon ya están previstos en la BOM de accesorios.

### E. «Net Antennas» = 91: pistas que terminan en el borde del pad, no en su centro

El ruteador de grilla propio termina muchas pistas en el nodo de la grilla vecino al pad. La unión
pista-pad se hace solo con la punta redondeada de la pista, que entra en el pad. CAMtastic no ve ese
extremo sobre un pad y lo marca como antena (Ref 4, 5 y 8 revisadas a ojo, capturas 03–05).

Medido sobre los Gerber con `clasificar_antenas.py` y `medir_contactos.py`
(`salida_camtastic/contactos_pista_pad.txt`):
- son 92 extremos en 90 pistas. CAMtastic dio 91 marcas; la diferencia de 1 viene del criterio de
  conteo y no se cuadró uno a uno;
- **ninguno queda sin contacto**;
- cuello de cobre mínimo en la unión (cuerda del contacto): **0,190 mm** en pistas de 0,3 mm, con un
  solape de 34 µm. En las pistas de 0,8 mm el cuello es de 0,77 mm o más;
- 0,190 mm es más que el ancho mínimo de pista de JLCPCB (0,127 mm), y las pistas de 0,3 mm llevan
  señales. **Es fabricable**, pero es la parte con menos margen del cobre.
- **Mejora para la próxima revisión, no bloqueante:** que el ruteador termine cada pista en el
  centro del pad. Hacerlo ahora obligaría a regenerar todo y a repetir todas las verificaciones.

## Evidencias (todo en `verificacion/altium_cam/`)

- `EP1_validacion.Cam`: documento CAMtastic final, con DRC y netlist extraído.
- `salida_camtastic/`:
  - `cam.net`: netlist extraído por Altium;
  - `comparacion_kicad_vs_camtastic.json`: veredicto OK;
  - `DrcReport_CAMtastic_JLCPCB.rpt` y `reglas_dfm_jlcpcb.drc`;
  - `contactos_pista_pad.txt`, `clasificacion_extremos_pista.txt` y `cobre_al_borde.txt`;
  - `logs_importacion/`: 9 logs de CAMtastic;
  - `capturas/`: 9 capturas;
  - `intento1_macros_kicad/`, `intento2_macros_numericas/` e `intento3_regiones/`: los intentos
    fallidos, que documentan las limitaciones.
- Juegos derivados, **solo para CAMtastic y no para fabricar**: `taladro_entero_3p3/`,
  `gerber_macros_expandidas/`, `juego_camtastic/`, `juego_camtastic_regiones/`,
  `ipc_cabecera_altium/` e `ipc_80col/`.
- Scripts (en `verificacion/`): `comparar_taladros.py`, `comparar_ipc_altium.py`,
  `diagnostico_aperturas.py`, `expandir_macros.py`, `macros_a_regiones.py`, `comparar_render.py`,
  `clasificar_antenas.py`, `medir_contactos.py` y `cobre_al_borde.py`.

## Lo que no se pudo verificar en Altium

- La importación directa del IPC-D-356 de KiCad en CAMtastic (hallazgo B). Se sustituyó por la
  comparación externa del netlist que exporta CAMtastic, con autoprueba.
- La correspondencia uno a uno de las 91 antenas: se revisaron 3 a ojo y las 92 por geometría.
- Lo eléctrico en banco sigue pendiente (ver `Memory.md`): +15 V en G, transformador en vacío,
  modo PRUEBA con osciloscopio y calibración de δ.
