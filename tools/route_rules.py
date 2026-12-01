"""Kiểm tra / sửa hình học track theo quy tắc đi dây của dự án.

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/route_rules.py check IN.kicad_pcb
  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/route_rules.py fix IN.kicad_pcb OUT.kicad_pcb

Quy tắc:
 1. Mỗi đoạn chỉ được ngang (dy = 0), dọc (dx = 0) hoặc chéo đúng 45° (|dx| == |dy|, làm tròn 3 số lẻ).
 2. Không góc 90° và không góc nhọn (< 90°): góc 90° được vát bằng 1 đoạn chéo 45° dài >= 2 x bề rộng track.
 3. Không đổi net, layer, width của track có sẵn; đoạn vát dùng đúng net/layer/width của track.
Góc được xét tại điểm nối đúng 2 đoạn track cùng net/layer, không có pad hay via tại điểm đó.
"""
import math
import sys
from collections import defaultdict

import pcbnew

NM = 1e6  # nm / mm


def mm(v):
    return v / NM


def seg_list(board):
    return [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK" and t.GetLength() > 0]


def direction_ok(t):
    dx = round(mm(t.GetEnd().x - t.GetStart().x), 3)
    dy = round(mm(t.GetEnd().y - t.GetStart().y), 3)
    return dx == 0 or dy == 0 or abs(dx) == abs(dy)


def key(p):
    return (p.x, p.y)


class Anchors:
    """Điểm nằm trong pad hoặc via cùng net – đầu track ở đó là điểm nối vào linh kiện, không phải góc."""

    def __init__(self, board):
        self.pads = defaultdict(list)
        for fp in board.GetFootprints():
            for p in fp.Pads():
                self.pads[p.GetNetCode()].append(p)
        self.vias = defaultdict(list)
        for t in board.GetTracks():
            if t.GetClass() == "PCB_VIA":
                self.vias[t.GetNetCode()].append(t)
        self.cache = {}

    def has(self, net, pt):
        k = (net, pt)
        if k not in self.cache:
            v = pcbnew.VECTOR2I(*pt)
            self.cache[k] = any(p.HitTest(v) for p in self.pads[net]) or any(
                x.HitTest(v) for x in self.vias[net])
        return self.cache[k]


def anchors(board):
    return Anchors(board)


def corners(board):
    """Trả về list (point, seg_a, seg_b, turn_deg) tại các điểm nối đúng 2 đoạn."""
    anc = anchors(board)
    ends = defaultdict(list)
    for t in seg_list(board):
        for p in (t.GetStart(), t.GetEnd()):
            ends[(t.GetNetCode(), t.GetLayer(), key(p))].append(t)
    out = []
    for (net, layer, pt), ts in ends.items():
        if len(ts) != 2 or anc.has(net, pt):
            continue
        a, b = ts
        va = outward(a, pt)
        vb = outward(b, pt)
        # góc giữa 2 đoạn tại đỉnh (180 = thẳng hàng, 135 = gấp 45°, 90 = vuông, < 90 = nhọn)
        cosang = (va[0] * vb[0] + va[1] * vb[1]) / (math.hypot(*va) * math.hypot(*vb))
        ang = math.degrees(math.acos(max(-1, min(1, cosang))))
        out.append((pt, a, b, ang))
    return out


def outward(t, pt):
    s, e = t.GetStart(), t.GetEnd()
    if key(s) == pt:
        return (e.x - s.x, e.y - s.y)
    return (s.x - e.x, s.y - e.y)


def report(board, verbose=True):
    segs = seg_list(board)
    bad_dir = [t for t in segs if not direction_ok(t)]
    cs = corners(board)
    right = [c for c in cs if abs(c[3] - 90) < 0.5]
    acute = [c for c in cs if c[3] < 89.5]
    diag = [t for t in segs if round(mm(t.GetEnd().x - t.GetStart().x), 3) != 0
            and round(mm(t.GetEnd().y - t.GetStart().y), 3) != 0]
    diag_ok = sum(1 for t in diag if abs(round(mm(t.GetEnd().x - t.GetStart().x), 3))
                  == abs(round(mm(t.GetEnd().y - t.GetStart().y), 3)))
    print(f"  đoạn track: {len(segs)}, chéo: {len(diag)} (đúng 45°: {diag_ok})")
    print(f"  sai hướng (không 0/45/90°): {len(bad_dir)}")
    print(f"  góc 90°: {len(right)}, góc nhọn < 90°: {len(acute)}")
    # đoạn chéo ngắn hơn 2 x width (vát quá ngắn) – chỉ xét đoạn chéo nằm giữa 2 góc gấp (không chạm pad/via)
    anc = anchors(board)
    short = [t for t in diag if t.GetLength() < 2 * t.GetWidth() - 1
             and not anc.has(t.GetNetCode(), key(t.GetStart())) and not anc.has(t.GetNetCode(), key(t.GetEnd()))]
    print(f"  đoạn vát chéo ngắn hơn 2 x width: {len(short)}")
    # góc nhọn ở chỗ rẽ nhánh: (a) điểm nối >= 3 đoạn, (b) đầu đoạn chạm giữa thân đoạn khác
    branch_bad = []
    ends = defaultdict(list)
    for t in segs:
        for p in (t.GetStart(), t.GetEnd()):
            ends[(t.GetNetCode(), t.GetLayer(), key(p))].append(t)

    def ang(u, v):
        c = (u[0] * v[0] + u[1] * v[1]) / (math.hypot(*u) * math.hypot(*v))
        return math.degrees(math.acos(max(-1, min(1, c))))

    for (net, layer, pt), ts in ends.items():
        if anc.has(net, pt):
            continue
        dirs = [outward(t, pt) for t in ts]
        for t in segs:                      # (b) T chạm giữa thân
            if t.GetNetCode() != net or t.GetLayer() != layer or t in ts:
                continue
            s, e = t.GetStart(), t.GetEnd()
            cross = (e.x - s.x) * (pt[1] - s.y) - (e.y - s.y) * (pt[0] - s.x)
            if abs(cross) / max(t.GetLength(), 1) < 1000:   # nằm trên đường thẳng (sai số 1 µm)
                if min(s.x, e.x) < pt[0] < max(s.x, e.x) or min(s.y, e.y) < pt[1] < max(s.y, e.y):
                    dirs += [(s.x - pt[0], s.y - pt[1]), (e.x - pt[0], e.y - pt[1])]
        if len(dirs) >= 3:
            m = min(ang(u, v) for i, u in enumerate(dirs) for v in dirs[i + 1:])
            if m < 89.5:
                branch_bad.append((pt, net, m))
    print(f"  góc nhọn tại điểm rẽ nhánh: {len(branch_bad)}")
    for pt, net, m in branch_bad[:20]:
        print(f"    NHÁNH {board.FindNet(net).GetNetname() if hasattr(board, 'FindNet') else net} góc {m:.0f}°"
              f" tại ({mm(pt[0])-100:.3f},{mm(pt[1])-100:.3f})")
    for t in short[:20]:
        print(f"    VÁT NGẮN {t.GetNetname()} dài {mm(t.GetLength()):.3f} < {2 * mm(t.GetWidth()):.3f}"
              f" tại ({mm(t.GetStart().x)-100:.3f},{mm(t.GetStart().y)-100:.3f})")
    if verbose:
        for t in bad_dir[:20]:
            print(f"    HƯỚNG {t.GetNetname()} ({mm(t.GetStart().x)-100:.3f},{mm(t.GetStart().y)-100:.3f})"
                  f"->({mm(t.GetEnd().x)-100:.3f},{mm(t.GetEnd().y)-100:.3f}) dài {mm(t.GetLength()):.3f}")
        for pt, a, b, ang in (right + acute)[:30]:
            print(f"    GÓC {ang:.0f}° {a.GetNetname()} tại ({mm(pt[0])-100:.3f},{mm(pt[1])-100:.3f})")
    return bad_dir, right, acute


def set_pt(t, pt, new):
    if key(t.GetStart()) == pt:
        t.SetStart(new)
    else:
        t.SetEnd(new)


def other_end(t, pt):
    return t.GetEnd() if key(t.GetStart()) == pt else t.GetStart()


def snap_dirs(board):
    """Đoạn lệch hướng rất ngắn (< 0.1 mm, thường là đoạn nối vào tâm pad): nắn về ngang/dọc/45°
    bằng cách dời điểm KHÔNG nằm trên pad/via."""
    anc = anchors(board)
    fixed = 0
    for t in seg_list(board):
        if direction_ok(t):
            continue
        s, e = t.GetStart(), t.GetEnd()
        dx, dy = e.x - s.x, e.y - s.y
        # chọn hướng gần nhất trong 8 hướng
        ang = math.atan2(dy, dx)
        q = round(ang / (math.pi / 4)) * (math.pi / 4)
        L = math.hypot(dx, dy)
        n = t.GetNetCode()
        if anc.has(n, key(s)) and not anc.has(n, key(e)):
            fix_from, move = s, "end"
        elif anc.has(n, key(e)) and not anc.has(n, key(s)):
            fix_from, move = e, "start"
            q += math.pi
        else:
            continue
        ux, uy = math.cos(q), math.sin(q)
        if abs(ux) > 1e-9 and abs(uy) > 1e-9:
            d = round(L / math.sqrt(2))
            nx, ny = fix_from.x + int(math.copysign(d, ux)), fix_from.y + int(math.copysign(d, uy))
        else:
            nx, ny = fix_from.x + int(round(ux * L)), fix_from.y + int(round(uy * L))
        old = key(e) if move == "end" else key(s)
        new = pcbnew.VECTOR2I(nx, ny)
        # dời mọi đầu track khác cùng net/layer đang nằm ở điểm cũ
        for o in seg_list(board):
            if o is t or o.GetNetCode() != t.GetNetCode() or o.GetLayer() != t.GetLayer():
                continue
            if key(o.GetStart()) == old:
                o.SetStart(new)
            if key(o.GetEnd()) == old:
                o.SetEnd(new)
        if move == "end":
            t.SetEnd(new)
        else:
            t.SetStart(new)
        fixed += 1
    return fixed


def chamfer(board):
    """Vát mọi góc 90° bằng đoạn chéo 45°, chiều dài chân vát c = 2 x width (đoạn chéo dài c*sqrt2)."""
    done, skipped = 0, []
    for pt, a, b, ang in corners(board):
        if abs(ang - 90) > 0.5:
            continue
        w = max(a.GetWidth(), b.GetWidth())
        # vát ngắn nhất cho phép: đoạn chéo dài đúng 2 x width -> chân vát = sqrt(2) x width (làm tròn lên 1 µm)
        c = int(math.ceil(math.sqrt(2) * w / 1000.0) * 1000)
        la, lb = a.GetLength(), b.GetLength()
        if la < c or lb < c:     # đoạn quá ngắn để vát đúng chuẩn -> báo để đi lại
            skipped.append((pt, a.GetNetname()))
            continue
        c = int(c)
        p = pcbnew.VECTOR2I(*pt)
        oa, ob = other_end(a, pt), other_end(b, pt)
        def toward(o):
            dx, dy = o.x - p.x, o.y - p.y
            L = math.hypot(dx, dy)
            return pcbnew.VECTOR2I(p.x + int(round(dx / L * c)), p.y + int(round(dy / L * c)))
        pa, pb = toward(oa), toward(ob)
        set_pt(a, pt, pa)
        set_pt(b, pt, pb)
        n = pcbnew.PCB_TRACK(board)
        n.SetStart(pa)
        n.SetEnd(pb)
        n.SetWidth(w)
        n.SetLayer(a.GetLayer())
        n.SetNet(a.GetNet())
        board.Add(n)
        done += 1
    return done, skipped


def main():
    mode, src = sys.argv[1], sys.argv[2]
    b = pcbnew.LoadBoard(src)
    print("Trước:")
    report(b, verbose=(mode == "check"))
    if mode == "fix":
        n1 = snap_dirs(b)
        n2, sk = chamfer(b)
        print(f"Đã nắn hướng {n1} đoạn, vát {n2} góc 90°; bỏ qua {len(sk)} góc quá ngắn: {sk[:10]}")
        print("Sau:")
        report(b)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        b.Save(sys.argv[3])


if __name__ == "__main__":
    main()
