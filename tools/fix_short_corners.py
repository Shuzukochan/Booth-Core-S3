"""Đi lại 2 chỗ góc 90° nằm trên đoạn quá ngắn để vát (+12V vào J9, COUNTDOWN_LAMP_N vào Q8).

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/fix_short_corners.py IN.kicad_pcb OUT.kicad_pcb
Cách làm: bỏ cụm đoạn ngắn gấp khúc, kéo đoạn ngang tới đúng điểm để 1 đoạn chéo 45° đi thẳng vào tâm pad.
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


def seg(net, s, e):
    for t in b.GetTracks():
        if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net:
            a, c = xy(t.GetStart()), xy(t.GetEnd())
            if (a, c) in ((s, e), (e, s)):
                return t
    raise SystemExit(f"không thấy đoạn {net} {s}->{e}")


def reroute(net, horiz, horiz_far, remove, target):
    """horiz: đoạn ngang (far = đầu giữ nguyên); remove: các đoạn bỏ; target: tâm pad đích."""
    h = seg(net, *horiz)
    w, layer = h.GetWidth(), h.GetLayer()
    DEAD.extend(seg(net, s, e) for s, e in remove)   # xoá một lượt ở cuối (pcbnew hỏng iterator nếu xoá giữa chừng)
    y0 = horiz[0][1]
    d = round(abs(target[1] - y0), 3)
    sign = 1 if target[0] > horiz_far[0] else -1
    xj = round(target[0] - sign * d, 3)
    if xy(h.GetStart()) == horiz_far:
        h.SetEnd(P(xj, y0))
    else:
        h.SetStart(P(xj, y0))
    dx, dy = round(target[0] - xj, 3), round(target[1] - y0, 3)
    assert abs(dx) == abs(dy), (dx, dy)
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(P(xj, y0))
    t.SetEnd(P(*target))
    t.SetWidth(w)
    t.SetLayer(layer)
    t.SetNet(b.FindNet(net))
    b.Add(t)
    print(f"{net}: ngang tới ({xj}, {y0}) rồi chéo 45° vào {target} (|dx| = |dy| = {abs(dx)})")


DEAD = []
J9_1, Q8_3 = pad("J9", "1"), pad("Q8", "3")   # đọc vị trí pad trước khi xoá track
reroute("+12V", ((12.9, 69.5), (16.0, 69.5)), (12.9, 69.5),
        [((16.0, 70.1), (16.0, 69.5)), ((17.2, 71.3), (16.0, 70.1))], J9_1)
# COUNTDOWN_LAMP_N: đi thẳng chéo sẽ cắt pad 2 (GND) của Q8, nên chạy ngang tới dưới chân 3,
# vát 45° (chân vát 0.5 mm = 2 x width 0.25) rồi đi dọc lên tâm pad.
h = seg("COUNTDOWN_LAMP_N", (45.7, 58.1), (51.2, 58.1))
DEAD.extend([seg("COUNTDOWN_LAMP_N", (51.2, 58.1), (51.3, 58.0)), seg("COUNTDOWN_LAMP_N", (51.3, 58.0), (49.8, 56.5))])
c = round(2 * pcbnew.ToMM(h.GetWidth()), 3)
x3, y3 = Q8_3
pts = [(round(x3 - c, 3), 58.1), (x3, round(58.1 - c, 3)), (x3, y3)]
if xy(h.GetStart()) == (45.7, 58.1):
    h.SetEnd(P(*pts[0]))
else:
    h.SetStart(P(*pts[0]))
for s_, e_ in zip(pts, pts[1:]):
    dx, dy = round(e_[0] - s_[0], 3), round(e_[1] - s_[1], 3)
    assert dx == 0 or dy == 0 or abs(dx) == abs(dy), (s_, e_)
    t = pcbnew.PCB_TRACK(b)
    t.SetStart(P(*s_)); t.SetEnd(P(*e_)); t.SetWidth(h.GetWidth()); t.SetLayer(h.GetLayer())
    t.SetNet(b.FindNet("COUNTDOWN_LAMP_N"))
    b.Add(t)
print(f"COUNTDOWN_LAMP_N: ngang tới {pts[0]}, vát 45° tới {pts[1]}, dọc vào {pts[2]}")
for t in DEAD:
    b.Remove(t)
b.Save(sys.argv[2])
