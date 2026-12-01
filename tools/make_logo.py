"""Chuyển LOGO_PARADISOAsset.png thành footprint silkscreen Booth.pretty/Logo_Paradiso.kicad_mod.

  uv run --no-project --with pillow --with numpy python tools/make_logo.py [đường_kính_mm] [số_px_làm_đậm]
Mặc định 30 mm, làm đậm 1 px (nét mảnh nhất trong ảnh ~2-3 px; JLCPCB cần nét silkscreen >= 0.15 mm).
"""
import os
import sys

import numpy as np
from PIL import Image

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(PROJ, "LOGO_PARADISOAsset.png")
OUT_DIR = os.path.join(PROJ, "Booth.pretty")
SIZE = float(sys.argv[1]) if len(sys.argv) > 1 else 30.0
GROW = int(sys.argv[2]) if len(sys.argv) > 2 else 1

im = Image.open(SRC).convert("RGBA")
a = np.asarray(im).astype(np.float32)
lum = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
ink = (a[..., 3] > 128) & (lum < 128)  # nét đen = phần in

# cắt sát vùng có mực
ys, xs = np.nonzero(ink)
ink = ink[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
for _ in range(GROW):  # làm đậm 1 px (dilation 4 hướng + chéo)
    g = ink.copy()
    g[1:, :] |= ink[:-1, :]
    g[:-1, :] |= ink[1:, :]
    g[:, 1:] |= ink[:, :-1]
    g[:, :-1] |= ink[:, 1:]
    g[1:, 1:] |= ink[:-1, :-1]
    g[:-1, :-1] |= ink[1:, 1:]
    g[1:, :-1] |= ink[:-1, 1:]
    g[:-1, 1:] |= ink[1:, :-1]
    ink = g

h, w = ink.shape
px = SIZE / max(w, h)          # mm mỗi pixel
ox, oy = -w * px / 2, -h * px / 2

# gom pixel thành hình chữ nhật: chạy theo hàng, rồi nối các đoạn giống nhau ở hàng liền dưới
rects, open_runs = [], {}
for y in range(h + 1):
    runs = set()
    if y < h:
        row = ink[y]
        x = 0
        while x < w:
            if row[x]:
                x0 = x
                while x < w and row[x]:
                    x += 1
                runs.add((x0, x))
            else:
                x += 1
    nxt = {}
    for r, y0 in open_runs.items():
        if r in runs:
            nxt[r] = y0
        else:
            rects.append((r[0], y0, r[1], y))
    for r in runs:
        nxt.setdefault(r, y)
    open_runs = nxt


def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


polys = []
for x0, y0, x1, y1 in rects:
    X0, Y0, X1, Y1 = ox + x0 * px, oy + y0 * px, ox + x1 * px, oy + y1 * px
    polys.append(
        f'\t(fp_poly\n\t\t(pts (xy {f(X0)} {f(Y0)}) (xy {f(X1)} {f(Y0)}) (xy {f(X1)} {f(Y1)}) (xy {f(X0)} {f(Y1)}))\n'
        f'\t\t(stroke (width 0) (type solid))\n\t\t(fill yes)\n\t\t(layer "F.SilkS")\n\t)')

body = f'''(footprint "Logo_Paradiso"
	(version 20241229)
	(generator "booth_make_logo")
	(layer "F.Cu")
	(descr "PARADISO PHOTOBOOTH logo, silkscreen, {SIZE:g} mm, lam dam {GROW} px")
	(attr board_only exclude_from_pos_files exclude_from_bom)
	(property "Reference" "LOGO1"
		(at 0 {f(-h * px / 2 - 1.5)} 0)
		(layer "F.SilkS")
		(hide yes)
		(effects (font (size 1 1) (thickness 0.15)))
	)
	(property "Value" "Logo_Paradiso"
		(at 0 {f(h * px / 2 + 1.5)} 0)
		(layer "F.Fab")
		(hide yes)
		(effects (font (size 1 1) (thickness 0.15)))
	)
{chr(10).join(polys)}
)
'''
os.makedirs(OUT_DIR, exist_ok=True)
out = os.path.join(OUT_DIR, "Logo_Paradiso.kicad_mod")
open(out, "w", encoding="utf-8", newline="\n").write(body)
print(f"{out}: {w}x{h} px, {px * 1000:.0f} um/px, {SIZE:g} mm, {len(rects)} hình chữ nhật, "
      f"nét mảnh nhất sau làm đậm ~{(2 + 2 * GROW) * px:.2f} mm")
