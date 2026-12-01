"""Đi lại bằng tay các đoạn +12V / DWIN_TXD vụn do autorouter để mọi đoạn đúng quy tắc 0/45/90°,
không góc 90°/góc nhọn, đoạn vát >= 2 x width, nhánh rẽ khỏi trục đi vuông góc (T 90°).

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/fix_12v_tidy.py IN.kicad_pcb OUT.kicad_pcb
Toạ độ theo gốc bo (100, 100). Đoạn cũ được tìm theo toạ độ đúng tới 0.001 mm; thiếu đoạn nào thì dừng.
"""
import sys

import pcbnew

OX = OY = 100.0
b = pcbnew.LoadBoard(sys.argv[1])


def P(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))


def xy(v):
    return round(pcbnew.ToMM(v.x) - OX, 3), round(pcbnew.ToMM(v.y) - OY, 3)


def pad(ref, num):
    p = [p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == num][0]
    return xy(p.GetPosition())


TR = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
DEAD = []


def find(net, s, e, layer="F.Cu"):
    for t in TR:
        if t.GetNetname() == net and pcbnew.LayerName(t.GetLayer()) == layer:
            if (xy(t.GetStart()), xy(t.GetEnd())) in ((s, e), (e, s)):
                return t
    raise SystemExit(f"không thấy đoạn {net} {layer} {s}->{e}")


def kill(net, pairs, layer="F.Cu"):
    for s, e in pairs:
        DEAD.append(find(net, s, e, layer))


def add(net, pts, width, layer="F.Cu"):
    lid = b.GetLayerID(layer)
    for s, e in zip(pts, pts[1:]):
        dx, dy = round(e[0] - s[0], 3), round(e[1] - s[1], 3)
        assert dx == 0 or dy == 0 or abs(dx) == abs(dy), f"{net}: đoạn {s}->{e} không 0/45/90° (dx {dx}, dy {dy})"
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(P(*s))
        t.SetEnd(P(*e))
        t.SetWidth(pcbnew.FromMM(width))
        t.SetLayer(lid)
        t.SetNet(b.FindNet(net))
        b.Add(t)


def move_end(net, s, e, old, new, layer="F.Cu"):
    t = find(net, s, e, layer)
    if xy(t.GetStart()) == old:
        t.SetStart(P(*new))
    else:
        t.SetEnd(P(*new))


W12 = 0.8
J7_3, J8_3 = pad("J7", "3"), pad("J8", "3")

# ---- 1. Trục +12V mép trái: 1 đường dọc x = 5.9; nhánh vào J7.3, J8.3, C11 rẽ ngang 90° khỏi trục
kill("+12V", [((6.769, 25.969), (4.7, 23.9)), ((6.0, 29.0), (6.769, 28.231)), ((6.0, 60.3), (5.9, 60.2)),
              ((6.0, 40.8), (6.0, 29.0)), ((6.769, 25.969), (6.769, 28.231)), ((5.9, 60.2), (5.9, 40.9)),
              ((5.9, 40.9), (7.8, 39.0)), ((5.9, 62.5), (5.9, 60.4)), ((5.9, 60.4), (7.8, 58.5)),
              ((9.6, 26.5), (7.3, 26.5))])
XT = 5.9
y_top = 23.9 + (XT - 4.7)          # chéo 45° lên trái tới (4.7, 23.9)
add("+12V", [(XT, 62.5), (XT, J8_3[1]), (XT, J7_3[1]), (XT, 26.5), (XT, round(y_top, 3)), (4.7, 23.9)], W12)
add("+12V", [(XT, J8_3[1]), J8_3], W12)
add("+12V", [(XT, J7_3[1]), J7_3], W12)
add("+12V", [(9.6, 26.5), (XT, 26.5)], W12)

# ---- 2. Cụm J9/J10 (mép dưới): bỏ đoạn vụn, dùng 1 đường chéo 45° liền
kill("+12V", [((29.0, 71.7), (27.6, 73.1)), ((27.6, 73.1), (27.6, 73.2)), ((27.6, 73.2), (26.5, 74.3)),
              ((28.6, 71.3), (29.7, 72.4)), ((29.7, 72.4), (29.7, 73.2)), ((29.7, 73.2), (30.569, 74.069))])
add("+12V", [(29.0, 71.7), (26.4, 74.3)], W12)                 # J10.1 → xuống trái, nhập đoạn ngang y 74.3
move_end("+12V", (26.5, 74.3), (19.3, 74.3), (26.5, 74.3), (26.4, 74.3))
add("+12V", [(28.6, 71.3), (31.369, 74.069)], W12)             # J10.1 → xuống phải, nhập đoạn ngang y 74.069
move_end("+12V", (32.831, 74.069), (30.569, 74.069), (30.569, 74.069), (31.369, 74.069))

# ---- 3. Cụm B.Cu cạnh R2/C2: bỏ bậc lệch 0.1 mm
kill("+12V", [((56.4, 52.6), (56.9, 52.1)), ((56.9, 52.1), (58.3, 52.1)), ((58.3, 52.1), (58.4, 52.0)),
              ((58.4, 52.0), (58.4, 52.1)), ((58.4, 52.1), (59.4, 53.1))], "B.Cu")
add("+12V", [(56.4, 52.6), (57.0, 52.0), (58.4, 52.0), (59.4, 53.0), (59.4, 53.1)], W12, "B.Cu")

# ---- 4. DWIN_TXD: vát góc dài đúng 2 x width (0.5 mm): chân vát 0.354 mm
kill("DWIN_TXD", [((22.4, 8.7), (40.2, 8.7)), ((40.2, 8.7), (40.5, 9.0)), ((40.5, 9.0), (40.5, 10.9))])
add("DWIN_TXD", [(22.4, 8.7), (40.146, 8.7), (40.5, 9.054), (40.5, 10.9)], 0.25)

for t in DEAD:
    b.Remove(t)
b.Save(sys.argv[2])
print(f"Đã thay {len(DEAD)} đoạn cũ.")
