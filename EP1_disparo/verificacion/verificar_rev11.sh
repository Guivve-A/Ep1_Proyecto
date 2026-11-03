#!/usr/bin/env bash
# Verificacion completa de la Rev 1.1 de EP1 (KiCad), en orden y sin resultados viejos:
# DRC (rellena zonas y guarda) -> aislamiento -> salidas de fabrica -> Gerber contra netlist -> antenas ->
# comparacion con la Rev 1.0 validada y con la Rev 1.1 antes del centrado -> calculos, compras y memoria.
# Uso (desde EP1_disparo): bash verificacion/verificar_rev11.sh > verificacion/verificar_rev11.log 2>&1
set -u
cd "$(dirname "$0")/.."
KP="/c/Program Files/KiCad/10.0/bin/python.exe"
V=verificacion
G=kicad/salidas/disparo/gerber
ZIP=kicad/salidas/disparo/disparo_fabricacion_gerber_drill.zip
IPC=kicad/salidas/disparo/disparo_netlist_IPC-D-356.ipc

paso() { echo "== $1 $(date +%T)"; }

if ls kicad/disparo/*.lck >/dev/null 2>&1; then echo "ERROR hay un bloqueo de KiCad en kicad/disparo"; exit 1; fi
marca=$(mktemp)
paso DRC
(cd kicad/scripts && timeout 1800 "$KP" drc.py disparo 40) || { echo "ERROR el DRC no termino"; exit 1; }
if [ ! kicad/disparo/disparo_drc.json -nt "$marca" ]; then echo "ERROR el reporte del DRC no es nuevo"; exit 1; fi
echo "drc_json nuevo: $(date -r kicad/disparo/disparo_drc.json +%F_%T)"

paso aislamiento
(cd kicad/scripts && timeout 900 "$KP" verificar_aislamiento.py disparo) | python -c "
import json, sys
d = json.load(sys.stdin)
print(d['distancia_minima_mm'], d['separacion_pads_opto_mm'], d['cobre_mas_cercano_a_agujero_mm'], 'cumple', d['cumple'])"

paso fabricar
(cd kicad/scripts && timeout 1800 python fabricar.py | tail -1) || { echo "ERROR fabricar"; exit 1; }
if [ ! "$ZIP" -nt "$marca" ]; then echo "ERROR el ZIP no es nuevo"; exit 1; fi

paso "gerber contra netlist"
timeout 900 python $V/verificar_gerber.py "$ZIP" "$IPC" $V/gerber_vs_netlist_rev1.1.json | tail -3

paso antenas
timeout 900 python $V/clasificar_antenas.py $G/disparo-F_Cu.gtl $G/disparo-B_Cu.gbl | grep -i "extremos:"
timeout 900 python $V/medir_contactos.py $G/disparo-F_Cu.gtl $G/disparo-B_Cu.gbl | tail -1

paso comparaciones
for par in "respaldo_rev1.0_validada rev1.0_vs_rev1.1" "respaldo_rev1.1_antes_de_centrar rev1.1_antes_vs_despues_centrado"; do
  set -- $par
  timeout 1200 python $V/comparar_revisiones.py "$1/disparo_fabricacion_gerber_drill.zip" "$ZIP" "$V/$2.json" > /dev/null
  python -c "
import json
r = json.load(open('$V/$2.json'))['archivos']
print('$2')
for k, v in r.items():
    if 'cambios' in v:
        print('  ', k, 'agujeros', v['agujeros_viejo'], '->', v['agujeros_nuevo'], 'cambios', len(v['cambios']))
    else:
        print('  ', k, 'igual' if v['igual_sin_cabecera'] else v.get('render'))"
done
rm -f "$marca"

paso calculos
(cd calculos && python calculos.py | tail -2)
paso compras
(cd compras && python gen_bom_lcsc.py | tail -1 && python gen_lista_compras.py | tail -1)
paso renders
(cd kicad/scripts && timeout 5400 python fabricar.py --solo-documentacion | tail -1) || echo "AVISO renders incompletos"
if ls kicad/disparo/*.lck >/dev/null 2>&1; then echo "AVISO quedo un bloqueo de KiCad (kicad-cli cortado): borrarlo"; fi
paso memoria
(cd docs && python gen_memoria.py | tail -2)
paso fin
