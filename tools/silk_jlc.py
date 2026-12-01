"""Nâng silkscreen lên mức JLCPCB khuyến nghị: chữ cao >= 1.0 mm, nét chữ >= 0.18 mm, nét vẽ >= 0.16 mm.
Không đổi vị trí. Chỉ chạm lớp F.SilkS / B.SilkS.

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/silk_jlc.py IN.kicad_pcb OUT.kicad_pcb
"""
import sys

import pcbnew

H, T, LW = 1.0, 0.18, 0.16
b = pcbnew.LoadBoard(sys.argv[1])
MM, TO = pcbnew.FromMM, pcbnew.ToMM
SILK = (pcbnew.F_SilkS, pcbnew.B_SilkS)
nt = nl = 0


def fix_text(t):
    global nt
    if TO(t.GetTextHeight()) < H - 1e-6 or TO(t.GetTextThickness()) < T - 1e-6:
        h = max(TO(t.GetTextHeight()), H)
        w = max(TO(t.GetTextWidth()), h)
        t.SetTextSize(pcbnew.VECTOR2I(MM(w), MM(h)))
        t.SetTextThickness(MM(max(TO(t.GetTextThickness()), T)))
        nt += 1


def fix_shape(g):
    global nl
    if g.GetWidth() > 0 and TO(g.GetWidth()) < LW - 1e-6:
        g.SetWidth(MM(LW))
        nl += 1


for d in b.GetDrawings():
    if d.GetLayer() not in SILK:
        continue
    if isinstance(d, pcbnew.PCB_TEXT):
        fix_text(d)
    elif isinstance(d, pcbnew.PCB_SHAPE):
        fix_shape(d)
for fp in b.GetFootprints():
    for g in fp.GraphicalItems():
        if g.GetLayer() in SILK and isinstance(g, pcbnew.PCB_SHAPE):
            fix_shape(g)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[2])
print(f"Nâng {nt} chữ, {nl} nét silkscreen")
