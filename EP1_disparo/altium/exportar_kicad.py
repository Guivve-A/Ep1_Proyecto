# Exporta la placa de KiCad (Rev 1.1) a un JSON neutro para generar la version de Altium y verificarla.
# Coordenadas en nm de KiCad (y hacia abajo). Las huellas van en orientacion canonica: pads y graficos en
# coordenadas locales (las de la biblioteca) mas la posicion y la rotacion de la huella. Asi el generador de
# Altium puede crear huellas reutilizables y rotarlas como componentes.
# Convencion verificada (2026-10-31, error 0 nm): abs = P + (Lx cos t + Ly sin t, -Lx sin t + Ly cos t).
# Uso (Python de KiCad): python exportar_kicad.py [placa.kicad_pcb] [salida.json]
import json
import math
import os
import sys

import pcbnew

AQUI = os.path.dirname(os.path.abspath(__file__))
PLACA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, '..', 'kicad', 'disparo', 'disparo.kicad_pcb')
SALIDA = sys.argv[2] if len(sys.argv) > 2 else os.path.join(AQUI, 'kicad_export.json')
F, B = pcbnew.F_Cu, pcbnew.B_Cu

FORMA = {pcbnew.PAD_SHAPE_CIRCLE: 'circle', pcbnew.PAD_SHAPE_RECTANGLE: 'rect', pcbnew.PAD_SHAPE_OVAL: 'oval',
         pcbnew.PAD_SHAPE_ROUNDRECT: 'roundrect', pcbnew.PAD_SHAPE_TRAPEZOID: 'trapezoid',
         pcbnew.PAD_SHAPE_CHAMFERED_RECT: 'chamfered', pcbnew.PAD_SHAPE_CUSTOM: 'custom'}
CONEXION = {pcbnew.ZONE_CONNECTION_INHERITED: 'inherit', pcbnew.ZONE_CONNECTION_NONE: 'none',
            pcbnew.ZONE_CONNECTION_THERMAL: 'thermal', pcbnew.ZONE_CONNECTION_FULL: 'full',
            pcbnew.ZONE_CONNECTION_THT_THERMAL: 'tht_thermal'}
JUST_H = {pcbnew.GR_TEXT_H_ALIGN_LEFT: 'left', pcbnew.GR_TEXT_H_ALIGN_CENTER: 'center',
          pcbnew.GR_TEXT_H_ALIGN_RIGHT: 'right'}
JUST_V = {pcbnew.GR_TEXT_V_ALIGN_TOP: 'top', pcbnew.GR_TEXT_V_ALIGN_CENTER: 'center',
          pcbnew.GR_TEXT_V_ALIGN_BOTTOM: 'bottom'}


def xy(v):
    return [int(v.x), int(v.y)]


class Local:
    """Inversa de la transformacion de una huella (no volteada): absoluto -> local."""

    def __init__(self, fp):
        self.px, self.py = fp.GetPosition().x, fp.GetPosition().y
        self.t = math.radians(fp.GetOrientationDegrees())

    def __call__(self, v):
        dx, dy = v.x - self.px, v.y - self.py
        c, s = math.cos(self.t), math.sin(self.t)
        # abs = P + (Lx c + Ly s, -Lx s + Ly c)  ->  L = R^-1 (abs - P)
        return [round(dx * c - dy * s), round(dx * s + dy * c)]


def forma(it, conv):
    """PCB_SHAPE -> dict (coordenadas pasadas por conv)."""
    k = it.GetShape()
    d = {'layer': it.GetLayerName(), 'width': int(it.GetWidth()), 'filled': bool(it.IsSolidFill())}
    if k == pcbnew.SHAPE_T_SEGMENT:
        d.update(type='line', a=conv(it.GetStart()), b=conv(it.GetEnd()))
    elif k == pcbnew.SHAPE_T_ARC:
        d.update(type='arc', a=conv(it.GetStart()), m=conv(it.GetArcMid()), b=conv(it.GetEnd()),
                 c=conv(it.GetCenter()), r=int(it.GetRadius()))
    elif k == pcbnew.SHAPE_T_CIRCLE:
        d.update(type='circle', c=conv(it.GetCenter()), r=int(it.GetRadius()))
    elif k == pcbnew.SHAPE_T_RECTANGLE:
        d.update(type='poly', pts=[conv(p) for p in it.GetRectCorners()])
    elif k == pcbnew.SHAPE_T_POLY:
        ps = it.GetPolyShape()
        pts = []
        for i in range(ps.Outline(0).PointCount()):
            pts.append(conv(ps.Outline(0).CPoint(i)))
        d.update(type='poly', pts=pts)
    else:
        d.update(type='otro', kind=int(k))
    return d


def texto(t, conv, ang_ref=0.0):
    return {'text': t.GetShownText(False), 'layer': t.GetLayerName(), 'pos': conv(t.GetTextPos()),
            'angle': round(t.GetTextAngle().AsDegrees() - ang_ref, 6), 'h': int(t.GetTextHeight()),
            'w': int(t.GetTextWidth()), 'thick': int(t.GetTextThickness()), 'bold': bool(t.IsBold()),
            'mirror': bool(t.IsMirrored()), 'visible': bool(t.IsVisible()),
            'hj': JUST_H.get(t.GetHorizJustify(), '?'), 'vj': JUST_V.get(t.GetVertJustify(), '?'),
            'bbox_abs': [int(t.GetBoundingBox().GetX()), int(t.GetBoundingBox().GetY()),
                         int(t.GetBoundingBox().GetWidth()), int(t.GetBoundingBox().GetHeight())]}


def pad(p, conv_local):
    sx, sy = p.GetSize(F).x, p.GetSize(F).y
    ds = p.GetDrillSize()
    d = {'num': p.GetNumber(), 'net': p.GetNetname(), 'shape': FORMA.get(p.GetShape(F), '?'),
         'size': [int(sx), int(sy)], 'local': xy(p.GetFPRelativePosition()),
         'local_rot': round(p.GetFPRelativeOrientation().AsDegrees() % 360, 6),
         'abs': xy(p.GetPosition()), 'abs_rot': round(p.GetOrientation().AsDegrees() % 360, 6),
         'drill': [int(ds.x), int(ds.y)], 'drill_shape': 'oblong' if p.GetDrillShape() == pcbnew.PAD_DRILL_SHAPE_OBLONG else 'circle',
         'attr': {pcbnew.PAD_ATTRIB_PTH: 'pth', pcbnew.PAD_ATTRIB_NPTH: 'npth', pcbnew.PAD_ATTRIB_SMD: 'smd',
                  pcbnew.PAD_ATTRIB_CONN: 'conn'}[p.GetAttribute()],
         'zone_conn': CONEXION.get(p.GetLocalZoneConnection(), str(p.GetLocalZoneConnection())),
         'mask_margin': p.GetLocalSolderMaskMargin(),
         'layers': [pcbnew.LayerName(l) for l in p.GetLayerSet().Seq()]}
    if d['shape'] == 'roundrect':
        d['rr_ratio'] = p.GetRoundRectRadiusRatio(F)
    return d


def contorno(o):
    pts = []
    for i in range(o.OutlineCount()):
        ol = o.Outline(i)
        pts.append([[int(ol.CPoint(k).x), int(ol.CPoint(k).y)] for k in range(ol.PointCount())])
    return pts


def main():
    b = pcbnew.LoadBoard(PLACA)
    ds = b.GetDesignSettings()
    out = {'fuente': os.path.abspath(PLACA), 'unidades': 'nm (KiCad, y hacia abajo)',
           'reglas': {'min_clearance': ds.m_MinClearance, 'track_min': ds.m_TrackMinWidth,
                      'via_min': ds.m_ViasMinSize, 'hole_to_hole': ds.m_HoleToHoleMin,
                      'copper_edge': ds.m_CopperEdgeClearance, 'hole_clearance': ds.m_HoleClearance,
                      'mask_expansion': ds.m_SolderMaskExpansion, 'mask_min_web': ds.m_SolderMaskMinWidth},
           'cajetin': {'title': b.GetTitleBlock().GetTitle(), 'rev': b.GetTitleBlock().GetRevision(),
                       'date': b.GetTitleBlock().GetDate(), 'company': b.GetTitleBlock().GetCompany()}}
    out['nets'] = sorted(str(n) for n in b.GetNetsByName().keys() if str(n))
    fps = []
    for fp in sorted(b.GetFootprints(), key=lambda f: f.GetReference()):
        if fp.IsFlipped():
            raise SystemExit('huella en la cara inferior: no soportado (%s)' % fp.GetReference())
        L = Local(fp)
        ori = fp.GetOrientationDegrees()
        d = {'ref': fp.GetReference(), 'value': fp.GetValue(), 'fpid': fp.GetFPIDAsString(),
             'pattern': fp.GetFPID().GetLibItemName().wx_str(), 'pos': xy(fp.GetPosition()),
             'rot': round(ori % 360, 6), 'exclude_bom': bool(fp.IsExcludedFromBOM()),
             'description': fp.GetLibDescription(),
             'fields': {f.GetName(): f.GetText() for f in fp.GetFields()
                        if f.GetName() not in ('Reference', 'Value', 'Footprint', 'Datasheet', 'Description')},
             'pads': [pad(p, L) for p in fp.Pads()],
             'graphics': [forma(it, L) for it in fp.GraphicalItems() if isinstance(it, pcbnew.PCB_SHAPE)],
             'texts': [texto(it, xy) for it in fp.GraphicalItems() if isinstance(it, pcbnew.PCB_TEXT)],
             'ref_text': texto(fp.Reference(), xy), 'value_text': texto(fp.Value(), xy)}
        # verificacion de la inversa con los pads (local calculado == local de KiCad)
        for p in fp.Pads():
            c = L(p.GetPosition())
            r = p.GetFPRelativePosition()
            if abs(c[0] - r.x) > 1 or abs(c[1] - r.y) > 1:
                raise SystemExit('transformacion inconsistente en %s.%s' % (fp.GetReference(), p.GetNumber()))
        fps.append(d)
    out['footprints'] = fps
    tr, vi = [], []
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            vi.append({'pos': xy(t.GetPosition()), 'd': int(t.GetWidth(F)), 'drill': int(t.GetDrillValue()),
                       'net': t.GetNetname(), 'tented': bool(t.IsTented(F)) if hasattr(t, 'IsTented') else None,
                       'mask_front': bool(t.HasSolderMask()) if hasattr(t, 'HasSolderMask') else None})
        elif t.GetClass() == 'PCB_TRACK':
            tr.append({'a': xy(t.GetStart()), 'b': xy(t.GetEnd()), 'w': int(t.GetWidth()),
                       'layer': t.GetLayerName(), 'net': t.GetNetname()})
        else:
            raise SystemExit('pista no soportada: ' + t.GetClass())
    out['tracks'], out['vias'] = tr, vi
    zonas, reglas = [], []
    for z in b.Zones():
        d = {'name': z.GetZoneName(), 'layers': [pcbnew.LayerName(l) for l in z.GetLayerSet().Seq()],
             'outline': contorno(z.Outline())}
        if z.GetIsRuleArea():
            d.update(no_tracks=z.GetDoNotAllowTracks(), no_vias=z.GetDoNotAllowVias(),
                     no_fill=z.GetDoNotAllowZoneFills(), no_pads=z.GetDoNotAllowPads(),
                     no_footprints=z.GetDoNotAllowFootprints())
            reglas.append(d)
        else:
            d.update(net=z.GetNetname(), clearance=z.GetLocalClearance(), min_width=int(z.GetMinThickness()),
                     thermal_gap=int(z.GetThermalReliefGap()), thermal_spoke=int(z.GetThermalReliefSpokeWidth()),
                     pad_conn=CONEXION.get(z.GetPadConnection(), str(z.GetPadConnection())),
                     priority=z.GetAssignedPriority(), islands=int(z.GetIslandRemovalMode()),
                     filled={pcbnew.LayerName(l): contorno(z.GetFilledPolysList(l)) for l in z.GetLayerSet().Seq()})
            zonas.append(d)
    out['zones'], out['rule_areas'] = zonas, reglas
    ident = lambda v: xy(v)  # noqa: E731
    out['edge_cuts'] = [forma(d, ident) for d in b.GetDrawings()
                        if isinstance(d, pcbnew.PCB_SHAPE) and d.GetLayer() == pcbnew.Edge_Cuts]
    out['drawings'] = [forma(d, ident) for d in b.GetDrawings()
                       if isinstance(d, pcbnew.PCB_SHAPE) and d.GetLayer() != pcbnew.Edge_Cuts]
    out['texts'] = [texto(d, ident) for d in b.GetDrawings() if isinstance(d, pcbnew.PCB_TEXT)]
    with open(SALIDA, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=0)
    npads = sum(len(f['pads']) for f in fps)
    print('huellas', len(fps), 'pads', npads, 'pistas', len(tr), 'vias', len(vi), 'zonas', len(zonas),
          'areas de regla', len(reglas), 'bordes', len(out['edge_cuts']), 'dibujos', len(out['drawings']),
          'textos', len(out['texts']), 'redes', len(out['nets']))
    print('guardado', os.path.abspath(SALIDA))


if __name__ == '__main__':
    main()
