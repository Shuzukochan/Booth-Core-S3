"""Ẩn tên linh kiện (Reference) trên silkscreen của bo đã đi dây, giữ nguyên mọi thứ khác.

  "C:\Program Files\KiCad\10.0\bin\python.exe" tools/silk_clean.py IN.kicad_pcb OUT.kicad_pcb
"""
import sys

import pcbnew

b = pcbnew.LoadBoard(sys.argv[1])
n = 0
for fp in b.GetFootprints():
    r = fp.Reference()
    if r.IsVisible():
        r.SetVisible(False)
        n += 1
b.Save(sys.argv[2])
print(f"Đã ẩn {n} tên linh kiện trên silkscreen.")
