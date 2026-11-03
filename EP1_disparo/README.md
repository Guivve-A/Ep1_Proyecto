# EP1 — Sistema de disparo para el rectificador monofásico totalmente controlado (Mawdsley's)

Tarjeta que genera los pulsos P1–P4 sincronizados con la red para los cuatro SCR del puente del equipo
Mawdsley's. Las salidas son de colector abierto (PC817) y se conectan a las entradas G y a COMMON del
equipo.

> ⚠ **Seguridad:** el puente trabaja con 120 V de red y 267 V en el secundario de T2. Esta tarjeta es un
> prototipo educativo, no un equipo certificado. La red de 120 V no entra al PCB: solo llega al primario del
> transformador, dentro de la caja, con fusible, interruptor y tierra. Lee el manual (sección 9 de la memoria)
> antes de conectar.

| Carpeta | Contenido |
|---|---|
| `calculos/` | `calculos.py`: cálculos de diseño con verificación automática (`verificaciones.txt`) |
| `firmware/disparo_ep1/` | Sketch del Arduino Nano (`disparo_ep1.ino`) y lógica portable (`disparo_core.*`) |
| `firmware/test/` | Pruebas de la lógica en la PC (`test_core.cpp`, resultados en `resultados_pruebas.txt`) |
| `kicad/disparo/` | Proyecto KiCad 10: esquemático, PCB, reportes de ERC, DRC y aislamiento |
| `kicad/salidas/` | Gerber y taladros (.zip), BOM, CPL, STEP, PDF y renders |
| `kicad/scripts/` | Generadores: esquemático, colocación, ruteo, verificación y fabricación |
| `docs/build/` | **Memoria técnica y manual** (`Memoria_EP1_Disparo.pdf`) |
| `proteus/` | **Kit de Proteus**: firmware real (`firmware/disparo_ep1.hex` y `.elf`), `guia_proteus.pdf` (armado en 3 etapas, generado del netlist de KiCad) y `netlist_proteus_etapa2.csv` |
| `simulador/` | Simulador web interactivo (`simulador_ep1.html`) |
| `compras/` | **Lista de compras** (`Lista_de_compras_EP1.xlsx`): componentes, caja, formulario de JLCPCB y presupuesto |

## Firmware

1. Instala **Arduino IDE 2** y, desde el Gestor de Librerías, **SSD1306Ascii** (Bill Greiman). La pantalla OLED
   es opcional.
2. Abre `firmware/disparo_ep1/disparo_ep1.ino`.
3. Elige placa **Arduino Nano** y procesador **ATmega328P**, o **ATmega328P (Old Bootloader)** si es un clon.
4. Carga el sketch **con el Nano fuera de la tarjeta** o con la tarjeta sin conectar al Mawdsley's.

Validación de la lógica en la PC, antes de cargar:

```
cd firmware/test
g++ -std=c++11 -Wall -I../disparo_ep1 test_core.cpp ../disparo_ep1/disparo_core.cpp -o test_core
./test_core        # debe terminar con "TODAS LAS PRUEBAS PASARON"
```

## Regenerar el hardware

Desde cero (los scripts de KiCad corren con el Python de KiCad):

```
cd kicad/scripts
python make_project.py
"C:/Program Files/KiCad/10.0/bin/python.exe" crear_lib_ep1.py  # huellas propias (taladros de J1, J2 y U1)
"C:/Program Files/KiCad/10.0/bin/python.exe" disparo_sch.py   # genera el esquemático
"C:/Program Files/KiCad/10.0/bin/python.exe" check.py disparo # netlist esperado + ERC
"C:/Program Files/KiCad/10.0/bin/python.exe" build_pcb.py disparo --route
"C:/Program Files/KiCad/10.0/bin/python.exe" drc.py disparo
"C:/Program Files/KiCad/10.0/bin/python.exe" verificar_aislamiento.py disparo
python fabricar.py
cd ../.. && python verificacion/verificar_gerber.py kicad/salidas/disparo/disparo_fabricacion_gerber_drill.zip kicad/salidas/disparo/disparo_netlist_IPC-D-356.ipc verificacion/gerber_vs_netlist_rev1.1.json
cd docs && python gen_memoria.py
```

La Rev 1.1 **no se regeneró desde cero**: se aplicó sobre la placa ruteada y validada de la Rev 1.0, para no
volver a rutear. Así el cobre queda idéntico. Los pasos fueron:

```
"C:/Program Files/KiCad/10.0/bin/python.exe" aplicar_taladros.py     # J1, J2 a 1,6 mm; U1 a 1,2 mm
"C:/Program Files/KiCad/10.0/bin/python.exe" aplicar_huellas_ep1.py  # huellas de la biblioteca EP1
"C:/Program Files/KiCad/10.0/bin/python.exe" aplicar_rev11.py        # rótulo, cajetín, leyenda, especificaciones, R4 y D5
"C:/Program Files/KiCad/10.0/bin/python.exe" centrar_pistas.py       # pistas al centro del pad (106 tramos)
python verificacion/comparar_revisiones.py respaldo_rev1.0_validada/disparo_fabricacion_gerber_drill.zip kicad/salidas/disparo/disparo_fabricacion_gerber_drill.zip verificacion/rev1.0_vs_rev1.1.json
```

## Revisión 1.1 (30-oct-2026)

Al comparar las piezas compradas con las huellas (puerta 5) salieron dos taladros que no alcanzaban:

| Pieza | Pata (hoja de datos) | Rev 1.0 | Rev 1.1 |
|---|---|---|---|
| J1, J2: bornera DORABO DB128V-5.08 (LCSC C2915639 / C2927513) | 0,80 × 1,00 mm (diagonal 1,28 mm); agujero recomendado 1,6 mm | 1,3 mm | **1,6 mm** (anillo 0,5 mm) |
| U1: L7805CV de ST (LCSC C111887) | hasta 0,88 × 0,70 mm (diagonal 1,12 mm) | 1,1 mm | **1,2 mm** (anillo 0,355 mm) |

Además, la Rev 1.1 trae:

- **Leyenda de cableado** al Mawdsley's en la serigrafía y el rótulo «Rev 1.1».
- **Pistas al centro del pad** (`kicad/scripts/centrar_pistas.py`). La validación en CAMtastic encontró
  92 extremos de pista que tocaban el pad solo con la punta (uniones de 34 µm y cuellos de 0,19 mm, que
  los DFM marcan como antenas). Se agregaron 106 tramos cortos hasta el centro de cada pad. Nada más del
  cobre cambia.
- **Dos valores corregidos** al validar contra las hojas de datos (peor caso, `calculos/calculos.py`).
  Son la misma huella, así que el PCB no cambia:

| Pieza | Rev 1.0 | Rev 1.1 | Motivo (hoja de datos) |
|---|---|---|---|
| R4 (crowbar) | 14k 1 % | **12,7k 1 %** (Yageo MFR-25FBF52-12K7, LCSC C1369253) | Con 14k el disparo podía llegar a 6,29 V, sobre los 6,0 V del ATmega328P (TL431 SLVS543O §7.8; Microchip 7810 §28.1). Ahora va de 5,46 a 5,94 V |
| D5 (TVS del bus) | 1.5KE33A | **1.5KE30A** (Littelfuse 1.5KE30A-B, LCSC C1665938) | En la falla de 220 V, el bus fijado podía pasar los 35 V del 7805 (ST DocID2143, tabla 1). Ahora ≤ 33,5 V |

El respaldo de la Rev 1.0 está en `respaldo_rev1.0_validada/`, y el de la Rev 1.1 antes del centrado, en
`respaldo_rev1.1_antes_de_centrar/`. La verificación completa se repite con
`bash verificacion/verificar_rev11.sh`.

> ⚠ **No mandes a fabricar el ZIP de la Rev 1.0** (el del respaldo, ni el que quedó dentro de `EP1_PROYECTO/` y
> `EP1_PROYECTO.rar`): sus agujeros de las borneras son de 1,3 mm y las patas no entran. El ZIP que vale es
> `kicad/salidas/disparo/disparo_fabricacion_gerber_drill.zip`.

## Estado verificado (Rev 1.1, 30-oct-2026)

| Verificación | Resultado |
|---|---|
| Cálculos de diseño (`calculos/calculos.py`), peor caso con 36 parámetros citados de hojas de datos y 6 supuestos declarados | 28/28 OK |
| Pruebas del núcleo del firmware en PC | 40/40 |
| Compilación para el Nano | 12 444 bytes de flash (40 %) |
| ERC del esquemático / netlist esperado | 0 violaciones / NETLIST OK |
| DRC del PCB (con avisos) / sin conectar / paridad | 0 / 0 / 0 |
| Barrera: cobre no aislado ↔ aislado | 7,87 mm en F.Cu (salidas de los pads del PC817), 9,0 mm en B.Cu |
| PC817: entre bordes de pads | 6,02 mm, con ranura fresada de 1,5 mm debajo |
| Cobre más cercano a un agujero de montaje | 3,36 mm del centro (cabeza M3: 2,75 mm) |
| Gerber + taladros contra el netlist IPC-D-356, sin KiCad (`verificacion/verificar_gerber.py`) | 72 redes, 422 agujeros, 0 abiertos, 0 cortos; autoprueba superada |
| Rev 1.0 en Altium CAMtastic (netlist extraído y DRC/DFM con reglas de JLCPCB) | 0 abiertos, 0 cortos, sin defectos (`verificacion/RESULTADO_validacion_altium.md`) |
| Rev 1.1 contra la Rev 1.0 | solo cambian 10 agujeros y la serigrafía; cobre y máscaras iguales |

Todo lo anterior es cálculo, simulación o verificación de diseño. **Nada se ha medido en banco todavía.**

Montaje:
- Separadores, tornillos y arandelas de **nylon**, porque H2 y H4 están del lado aislado.
- PC817 soldados directamente, sin zócalo.
- Disipador en el 7805.

## Conexión al Mawdsley's

Confirmada con las guías de las prácticas 1 y 2 del laboratorio (Fig. 5 y Fig. 2). Cada entrada G del panel es un
grupo de tres bornes, y las prácticas cablean el **gris de la izquierda**: P6→G1 en la media onda; P6→G1 y P3→G3 en
el puente semicontrolado. COMMON es el borne central del hexágono P.

| J2 | Función | Borne del equipo |
|---|---|---|
| P1 | semiciclo positivo | G1 (TH1) |
| P4 | semiciclo positivo | G6 (TH6) |
| P2 | semiciclo negativo | G3 (TH3) |
| P3 | semiciclo negativo | G4 (TH4) |
| COM | común aislado | COMMON (centro del hexágono P) |

- **Quita antes todos los puentes P→G** del panel: si queda uno, la DC2554 también dispara ese SCR.
- Puente de potencia coherente con estos pares: B1 (S1) → A10 (TH1) y C4 (TH4); B0 (S0) → A11 (TH3) y C5 (TH6);
  A4 y A5 → M; C10 y C11 → N. Si la guía usa otros tiristores, P1 y P4 van a los dos SCR que conducen con S1
  positivo respecto a S0.
- Antes de conectar, mide que cada borne G tenga unos +15 V DC respecto a COMMON, con el equipo encendido y sin la
  tarjeta.
