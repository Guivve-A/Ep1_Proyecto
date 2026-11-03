# EP1 — Rectificador monofásico totalmente controlado: sistema de disparo

Laboratorio de Electrónica de Potencia I, ESPOL (PAO 2 2026-2027).

| Ruta | Contenido |
|---|---|
| [`EP1_disparo/`](EP1_disparo/README.md) | Diseño completo de la tarjeta de disparo: KiCad (esquemático, PCB y salidas de fábrica), Altium (PCB y reglas), firmware del Arduino Nano, cálculos con verificación automática, compras, memoria técnica, verificación independiente de los Gerber, SimulIDE, kit de Proteus y simulador web |
| `*.pdsprj`, `PROYECTO-EP1.pdsprj.zip` | Proyectos de Proteus de los avances previos del equipo |
| `*.pdf` | Enunciado y material de referencia del curso |

**Paquete para fabricar (Rev 1.1):** `EP1_disparo/kicad/salidas/disparo/disparo_fabricacion_gerber_drill.zip`.
Cualquier otro ZIP o RAR de una revisión anterior tiene los agujeros de las borneras de 1,3 mm y las patas no entran.

> ⚠ **Seguridad:** prototipo educativo, no un equipo certificado. La red de 120 V no entra al PCB; solo llega al
> primario del transformador, dentro de la caja, con fusible, interruptor y tierra.

El estado verificado, la conexión con el equipo y los pasos para regenerar todo están en
[`EP1_disparo/README.md`](EP1_disparo/README.md).
