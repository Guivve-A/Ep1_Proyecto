# Crea/actualiza los archivos de proyecto KiCad (.kicad_pro y sym-lib-table) de cada placa,
# con reglas de diseno para un fabricante estandar de 2 capas y clases de red.
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from common import ROOT, KICAD  # noqa: E402
from kisch import _uid  # noqa: E402

TEMPLATE = KICAD + "/share/kicad/demos/pic_programmer/pic_programmer.kicad_pro"


def make(prj, power_patterns, subdir=None, libpath='${KIPRJMOD}/../lib', rail_patterns=()):
    d = json.load(open(TEMPLATE, encoding='utf-8'))
    d['meta']['filename'] = prj + '.kicad_pro'
    ds = d['board']['design_settings']
    ds['rules'].update({
        'min_clearance': 0.2, 'min_track_width': 0.25, 'min_connection': 0.2,
        'min_via_diameter': 0.7, 'min_via_annular_width': 0.15, 'min_through_hole_diameter': 0.3,
        'min_hole_to_hole': 0.5, 'min_hole_clearance': 0.25, 'min_copper_edge_clearance': 0.5,
        'min_silk_clearance': 0.15, 'min_text_height': 0.8, 'min_text_thickness': 0.15,
        'solder_mask_to_copper_clearance': 0.0,
    })
    ds['track_widths'] = [0.0, 0.3, 0.5, 0.8, 1.2]
    ds['via_dimensions'] = [{'diameter': 0.0, 'drill': 0.0}, {'diameter': 0.8, 'drill': 0.4},
                            {'diameter': 1.2, 'drill': 0.6}]
    ds['defaults'].update({'silk_text_size_h': 1.0, 'silk_text_size_v': 1.0, 'silk_text_thickness': 0.15,
                           'silk_line_width': 0.15, 'board_outline_line_width': 0.1})
    ns = d['net_settings']
    base = dict(ns['classes'][0])
    default = dict(base, name='Default', clearance=0.2, track_width=0.3, via_diameter=0.8, via_drill=0.4)
    power = dict(base, name='POWER', clearance=0.25, track_width=0.6, via_diameter=1.2, via_drill=0.6,
                 priority=0)
    # RAIL: rieles de 5 V y GND. 0,2 mm basta a 5 V y es lo que permiten los TO-92 de paso 1,27 mm
    rail = dict(base, name='RAIL', clearance=0.2, track_width=0.5, via_diameter=0.8, via_drill=0.4, priority=1)
    ns['classes'] = [default, power] + ([rail] if rail_patterns else [])
    ns['netclass_patterns'] = ([{'netclass': 'POWER', 'pattern': p} for p in power_patterns] +
                               [{'netclass': 'RAIL', 'pattern': p} for p in rail_patterns])
    ns['netclass_assignments'] = None
    d['sheets'] = [[str(_uid('root/' + prj)), 'Root']]
    d['text_variables'] = {}
    d['libraries'] = {'pinned_footprint_libs': [], 'pinned_symbol_libs': []}
    d['boards'] = []
    d['pcbnew']['last_paths'] = {k: '' for k in d['pcbnew'].get('last_paths', {})}
    d['schematic']['page_layout_descr_file'] = ''
    base = os.path.join(ROOT, subdir or prj)
    os.makedirs(base, exist_ok=True)
    with open(os.path.join(base, prj + '.kicad_pro'), 'w', encoding='utf-8') as f:
        json.dump(d, f, indent=2)
    print('proyecto', prj, 'listo')


if __name__ == '__main__':
    make('disparo', ['VBUS', '/VBUS', 'AC*', '/AC*'], rail_patterns=['GND', '+5V*', '/+5V*'])
