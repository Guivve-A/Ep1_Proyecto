# Serigrafia: ubicacion automatica de designadores sin solapes y utilidades de rotulado.
import pcbnew

MM = pcbnew.FromMM


def _shape(item, layer):
    try:
        return item.GetEffectiveShape(layer)
    except Exception:
        return None


def obstacles(b, skip_fp_text=True):
    """Formas que un texto de serigrafia no debe tocar: graficos de serigrafia, pads y textos de placa."""
    obs = []
    for fp in b.board.GetFootprints():
        for it in fp.GraphicalItems():
            if it.GetLayer() == pcbnew.F_SilkS and it.GetClass() != 'PCB_FIELD':
                s = _shape(it, pcbnew.F_SilkS)
                if s:
                    obs.append(('silk', s))
        for pad in fp.Pads():
            s = _shape(pad, pcbnew.F_Cu) if pad.IsOnLayer(pcbnew.F_Cu) else None
            if s is None:
                s = _shape(pad, pcbnew.F_Mask)
            if s:
                obs.append(('pad', s))
    for d in b.board.GetDrawings():
        if d.GetLayer() == pcbnew.F_SilkS:
            s = _shape(d, pcbnew.F_SilkS)
            if s:
                obs.append(('silk', s))
    return obs


def _collides(shape, obs, placed, clear_silk=MM(0.2), clear_pad=MM(0.25)):
    for kind, o in obs:
        if shape.Collide(o, clear_pad if kind == 'pad' else clear_silk):
            return True
    for o in placed:
        if shape.Collide(o, MM(0.25)):
            return True
    return False


def _inside_board(b, field, margin=0.6):
    bb = field.GetBoundingBox()
    l, t = pcbnew.ToMM(bb.GetLeft()) - b.ox, pcbnew.ToMM(bb.GetTop()) - b.oy
    r, bt = pcbnew.ToMM(bb.GetRight()) - b.ox, pcbnew.ToMM(bb.GetBottom()) - b.oy
    return l > margin and t > margin and r < b.w - margin and bt < b.h - margin


def place_fields(b, prefer=None, size=1.0):
    """Coloca el designador de cada huella (o el valor, para puntos de prueba) en el primer
    candidato libre alrededor del courtyard. prefer: {ref: [(dx, dy, rot), ...]} relativos al centro."""
    prefer = prefer or {}
    obs = obstacles(b)
    placed = []
    fps = sorted(b.fps.items(), key=lambda kv: -kv[1].GetCourtyard(pcbnew.F_CrtYd).BBox().GetArea())
    failed = []
    for ref, fp in fps:
        ref_f, val_f = fp.Reference(), fp.Value()
        is_tp = ref.startswith('TP')
        is_hole = ref.startswith('H')
        if is_hole:
            ref_f.SetVisible(False)
            continue
        if is_tp:
            ref_f.SetVisible(False)
            val_f.SetLayer(pcbnew.F_SilkS)
            val_f.SetVisible(True)
            f = val_f
        else:
            val_f.SetLayer(pcbnew.F_Fab)
            f = ref_f
        f.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
        f.SetTextThickness(MM(0.15))
        f.SetKeepUpright(True)
        cy = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
        cx, cyy = pcbnew.ToMM(cy.Centre().x) - b.ox, pcbnew.ToMM(cy.Centre().y) - b.oy
        hw, hh = pcbnew.ToMM(cy.GetWidth()) / 2, pcbnew.ToMM(cy.GetHeight()) / 2
        tall = hh > hw
        cands = list(prefer.get(ref, []))
        g = size * 0.5 + 0.35
        cands += [(0, -hh - g, 0), (0, hh + g, 0)]
        if tall:
            cands += [(-hw - g, 0, 90), (hw + g, 0, 90), (0, 0, 90)]
        else:
            cands += [(0, 0, 0), (-hw - 1.5, 0, 0), (hw + 1.5, 0, 0)]
        for sx in (-2.5, 2.5, -5, 5):
            cands += [(sx, -hh - g, 0), (sx, hh + g, 0)]
        for sy in (-2.5, 2.5, -5, 5):
            cands += [(-hw - g, sy, 90), (hw + g, sy, 90)]
        ok = False
        for dx, dy, rot in cands:
            f.SetPosition(b.P(cx + dx, cyy + dy))
            f.SetTextAngleDegrees(rot)
            s = f.GetEffectiveShape(pcbnew.F_SilkS)
            if _inside_board(b, f) and not _collides(s, obs, placed):
                placed.append(s)
                ok = True
                break
        if not ok:
            failed.append(ref)
            f.SetPosition(b.P(cx + cands[0][0], cyy + cands[0][1]))
            f.SetTextAngleDegrees(cands[0][2])
            placed.append(f.GetEffectiveShape(pcbnew.F_SilkS))
    return failed


def checkbox(b, at, label, size=0.9, box=1.6):
    x, y = at
    b.rect((x, y - box / 2), (x + box, y + box / 2), w=0.15)
    b.text(label, (x + box + 0.6, y), size=size, justify='left')


def table(b, at, rows, colx, size=0.8, pitch=1.3, layer=pcbnew.F_SilkS, bold_first=True):
    x0, y0 = at
    for r, row in enumerate(rows):
        for c, cell in enumerate(row):
            b.text(cell, (x0 + colx[c], y0 + r * pitch), size=size, justify='left', layer=layer,
                   bold=(bold_first and r == 0))
