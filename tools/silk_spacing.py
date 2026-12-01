"""Giãn khoảng cách nhãn terminal sau khi tăng cỡ chữ silkscreen lên 1.0 mm.

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/silk_spacing.py IN.kicad_pcb OUT.kicad_pcb
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
MM, TO = pcbnew.FromMM, pcbnew.ToMM
OX = OY = 100.0
moved = []
j1 = b.FindFootprintByReference("J1").GetBoundingBox(False)
j1_left = TO(j1.GetLeft()) - OX
j1_mid = (TO(j1.GetTop()) + TO(j1.GetBottom())) / 2 - OY
for d in b.GetDrawings():
    if not isinstance(d, pcbnew.PCB_TEXT) or d.GetLayer() != pcbnew.F_SilkS:
        continue
    t = d.GetText()
    p = d.GetPosition()
    if t in ("J4 DWIN", "J7 COLOR", "J8 B&W"):
        # tên nằm ngang, ngay trên terminal (khe giữa 2 terminal ở mép trái)
        fp = b.FindFootprintByReference(t.split()[0])
        bb = fp.GetBoundingBox(False)
        cx = (TO(bb.GetLeft()) + TO(bb.GetRight())) / 2 - OX
        d.SetTextAngleDegrees(0)
        d.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_CENTER)
        d.SetPosition(pcbnew.VECTOR2I(MM(OX + cx), MM(TO(bb.GetTop()) - 0.85)))
        moved.append(t)
    elif t in ("J9 SLOT", "J10 COUNT"):
        d.SetPosition(pcbnew.VECTOR2I(p.x, p.y - MM(0.4)))
        moved.append(t)
    elif t == "J1 12V IN":
        d.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
        d.SetPosition(pcbnew.VECTOR2I(MM(OX + j1_left - 0.8), MM(OY + j1_mid + 2.0)))
        moved.append(t)
b.Save(sys.argv[2])
print("Đã dời:", moved)
