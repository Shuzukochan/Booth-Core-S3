"""Đi lại đoạn dây công tắc nút (BTN_COLOR_C, BTN_BW_C) quanh R40/R42 – D40/D42 để bỏ góc nhọn.

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/fix_btn_routes.py IN.kicad_pcb OUT.kicad_pcb
Đường mới (F.Cu, giữ nguyên width của net): ... ngang ở y0 → chéo 45° → dọc xuống pad R4x.2 →
ngang → chéo 45° vào pad D4x.1. Mọi đoạn chéo được kiểm |dx| == |dy| (3 số lẻ) trước khi ghi.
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


def tracks(net):
    return [t for t in b.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetNetname() == net]


def near(a, c, tol=0.06):
    return abs(a[0] - c[0]) < tol and abs(a[1] - c[1]) < tol


def check45(pts):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        dx, dy = round(x2 - x1, 3), round(y2 - y1, 3)
        assert dx == 0 or dy == 0 or abs(dx) == abs(dy), f"đoạn sai góc {(x1, y1)}->{(x2, y2)}"


def add(net, pts, w, layer):
    check45(pts)
    for s, e in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(P(*s))
        t.SetEnd(P(*e))
        t.SetWidth(w)
        t.SetLayer(layer)
        t.SetNet(b.FindNet(net))
        b.Add(t)


for net, r_a, d_a, r_b in (("BTN_COLOR_C", "R40", "D40", "R41"), ("BTN_BW_C", "R42", "D42", "R43")):
    ts = tracks(net)
    rp, dp = pad(r_a, "2"), pad(d_a, "1")
    # đoạn ngang chính (đi từ phía terminal tới x = 19.8) và đoạn rẽ ngược gây góc nhọn
    horiz = [t for t in ts if xy(t.GetStart())[1] == xy(t.GetEnd())[1] and max(xy(t.GetStart())[0], xy(t.GetEnd())[0]) == 19.8]
    assert len(horiz) == 1, (net, [(xy(t.GetStart()), xy(t.GetEnd())) for t in ts])
    h = horiz[0]
    y0 = xy(h.GetStart())[1]
    w, layer = h.GetWidth(), h.GetLayer()
    drop = [t for t in ts if near(xy(t.GetStart()), (19.8, y0)) and t is not h]
    link = [t for t in ts if near(xy(t.GetStart()), (19.4, y0 + 0.4))]
    assert len(drop) == 1 and len(link) == 1, (net, len(drop), len(link))
    for t in drop + link:
        b.Remove(t)
    # rút đoạn ngang về x_a, rồi chéo 45° xuống tới x của pad R, rồi dọc vào pad
    xa = round(rp[0] - 0.8, 3)
    if xy(h.GetStart())[0] == 19.8:
        h.SetStart(P(xa, y0))
    else:
        h.SetEnd(P(xa, y0))
    add(net, [(xa, y0), (rp[0], round(y0 + 0.8, 3)), rp], w, layer)
    # R.2 → D.1: ngang rồi chéo 45° vào pad diode
    dd = round(dp[1] - rp[1], 3)
    add(net, [rp, (round(dp[0] - dd, 3), rp[1]), dp], w, layer)
    if net == "BTN_COLOR_C":
        # D40.1 → lên chéo 45° → nhập vào đoạn ngang y = 38.4 sẵn có
        up = [t for t in ts if near(xy(t.GetStart()), (21.1, 40.6))]
        hz = [t for t in ts if near(xy(t.GetStart()), (23.3, 38.4))]
        assert len(up) == 1 and len(hz) == 1
        yh = 38.4
        xj = round(dp[0] + (dp[1] - yh), 3)
        b.Remove(up[0])
        hz[0].SetStart(P(xj, yh))
        add(net, [dp, (xj, yh)], w, layer)
    print(f"{net}: đã đi lại quanh {r_a}/{d_a}")

b.Save(sys.argv[2])
