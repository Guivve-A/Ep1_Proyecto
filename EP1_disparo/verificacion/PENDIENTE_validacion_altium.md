# Pendiente: validación de EP1 en Altium Designer (CAMtastic) con Computer use

> **CERRADO el 2026-10-09.** Resultado, evidencias y veredicto en `RESULTADO_validacion_altium.md`:
> netlist de Altium igual al de KiCad (0 abiertos, 0 cortos) y DRC/DFM JLCPCB sin defectos.

Tarea pedida por Guillermo el 2026-10-09: "valida todo el proyecto EP1 mediante Altium Designer, porque
enviaré a imprimir la PCB y necesito que todo funcione". Activó Computer use, pero los tools no cargaron
en la sesión que lo pidió: **hacer esto en una sesión nueva**.

Antes de empezar, leer `C:\Users\guill\.claude\ingeniero-pcb\Memory.md` (secciones 0, 2b, 2c y
"Altium Designer 26") y el `Memory.md` del proyecto.

## Ya verificado (no repetir)

- **Cálculos y firmware:**
  - cálculos 21/21;
  - firmware 40/40 en PC, compila sin avisos.
- **KiCad:**
  - ERC 0;
  - DRC 0, incluidos los avisos;
  - 0 sin conectar;
  - paridad con el esquemático;
  - aislamiento OK.
- **Gerber, sin KiCad:** `verificar_gerber.py`.
  - 422 agujeros metalizados = 422 puntos IPC;
  - 72 redes, 0 abiertas, 0 cortos;
  - autoprueba superada.
  - Resultado en `gerber_vs_netlist.json`.

## Qué falta: segunda opinión de Altium (lado de la fábrica)

Archivos listos en `EP1_disparo\verificacion\altium_cam\`: Gerber, taladros PTH/NPTH, `.gbrjob` e
`disparo_netlist_IPC-D-356.ipc`.

Pasos en Altium Designer 26.10 (ya abierto o `C:\Program Files\Altium\AD26\X2.EXE`):
1. **File → New → CAM Document**.
2. **File → Import → Quick Import** (`QuickFileImport`): carpeta `altium_cam`. Revisar en la tabla
   de capas que se detecten:
   - F_Cu = capa superior;
   - B_Cu = capa inferior;
   - máscaras y serigrafías;
   - Edge_Cuts = contorno;
   - PTH y NPTH como taladros.
   Unidades: mm.
3. **Tables → Layers:** orden de la pila F_Cu, B_Cu con los taladros entre ambas, si Altium lo pide
   para extraer el netlist.
4. **File → Import → Netlist** (`FileImportNetList`): `disparo_netlist_IPC-D-356.ipc`.
5. **Tools → Netlist → Extract** (`ToolsNetListEx`): netlist a partir del cobre.
6. **Tools → Netlist → Compare** (`ToolsNetListComparison`):
   - criterio: **0 abiertos y 0 cortos**, con 72 redes y 422 puntos;
   - guardar el reporte.
7. **DRC / DFM de CAMtastic** (`InfoDrc` y `InspectReportDrcDfm`) con las reglas de JLCPCB:
   - pista y separación ≥ 0,127 mm (el diseño usa 0,3 y 0,2);
   - anillo anular ≥ 0,13 mm (las vías son de 0,8/0,4: anillo de 0,2);
   - agujero ≥ 0,3 mm (el mínimo es 0,4);
   - ranura no metalizada ≥ 1,0 mm (las ranuras son de 1,5);
   - cobre al borde ≥ 0,3 mm (el diseño usa 0,5).
   Revisar también trampas de ácido, astillas (slivers) y máscara.
8. Guardar el documento CAM como `verificacion\altium_cam\EP1_validacion.Cam`, los reportes como
   HTML o TXT y las capturas de pantalla.
9. Explicar cualquier diferencia antes de dar el visto bueno. Por ejemplo, un "corto" del plano GND
   que en realidad es la misma red. No corregir nada en KiCad sin entender la causa.

## Al terminar

- Anotar el resultado en el `Memory.md` del proyecto (bitácora) y lo aprendido de CAMtastic en la
  memoria global.
- Mensaje a Guillermo: veredicto final para fabricar en JLCPCB, con la evidencia, o los problemas
  encontrados.
