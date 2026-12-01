"""Đi lại 2 chỗ sau khi nới rộng dây (v1.3, dư dòng cho đèn):
 1. Trục +12V mép trái (1.0 mm): bỏ bậc lệch x 5.9 -> 4.7, đi thẳng x = 5.9 rồi 1 đoạn chéo 45° vào J4.1.
 2. COUNTDOWN_LAMP_N (0.8 mm): hạ đường ngang xuống y = 59.0 để xa pad GND của Q8, vát 45° đủ dài vào Q8.3.

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/fix_wide_spots.py IN.kicad_pcb OUT.kicad_pcb
"""
import sys

import pcbnew

OX = OY = 100.0
b = pcbnew.LoadBoard(sys.argv[1])
TR = [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK"]
DEAD = []


def P(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))


def xy(v):
    return round(pcbnew.ToMM(v.x) - OX, 3), round(pcbnew.ToMM(v.y) - OY, 3)


def pad(ref, num):
    p = [p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == num][0]
    return xy(p.GetPosition())


def find(net, s, e, tol=0.02):
    for t in TR:
        if t.GetNetname() != net:
            continue
        a, c = xy(t.GetStart()), xy(t.GetEnd())
        for p, q in ((a, c), (c, a)):
            if abs(p[0] - s[0]) < tol and abs(p[1] - s[1]) < tol and abs(q[0] - e[0]) < tol and abs(q[1] - e[1]) < tol:
                return t
    raise SystemExit(f"không thấy {net} {s}->{e}")


def add(net, pts, w):
    for s, e in zip(pts, pts[1:]):
        dx, dy = round(e[0] - s[0], 3), round(e[1] - s[1], 3)
        assert dx == 0 or dy == 0 or abs(dx) == abs(dy), (net, s, e)
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(P(*s))
        t.SetEnd(P(*e))
        t.SetWidth(pcbnew.FromMM(w))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(b.FindNet(net))
        b.Add(t)


J4_1, Q8_3 = pad("J4", "1"), pad("Q8", "3")

# 1. +12V
DEAD += [find("+12V", (5.9, 26.5), (5.9, 25.1)), find("+12V", (5.9, 25.1), (4.7, 23.9)),
         find("+12V", (4.7, 23.9), (4.7, 14.7)), find("+12V", (4.7, 14.7), (7.6, 11.8))]
ytop = round(J4_1[1] + (J4_1[0] - 5.9), 3)            # chéo 45° lên phải tới tâm J4.1
add("+12V", [(5.9, 26.5), (5.9, ytop), J4_1], 1.0)

# 2. COUNTDOWN_LAMP_N
N = "/COUNTDOWN_LAMP_N"
DEAD += [find(N, (32.5, 71.3), (45.7, 58.1)), find(N, (45.7, 58.1), (49.012, 58.1)),
         find(N, (49.012, 58.1), (49.512, 57.6)), find(N, (49.512, 57.6), Q8_3)]
Y = 59.0
leg = 1.132                                             # chân vát >= sqrt(2) x 0.8
x_turn = round(32.5 + (71.3 - Y), 3)                    # đoạn chéo cũ từ J10 lên, cắt y = 59.0
add(N, [(32.5, 71.3), (x_turn, Y), (round(Q8_3[0] - leg, 3), Y), (Q8_3[0], round(Y - leg, 3)), Q8_3], 0.8)

for t in DEAD:
    b.Remove(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[2])
print(f"Đã thay {len(DEAD)} đoạn")
