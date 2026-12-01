"""Dựng Booth-Core-S3.kicad_pcb từ netlist: viền bo, footprint, net, xếp chỗ theo vùng, đổ GND.

Chạy bằng Python của KiCad:
  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/gen_pcb.py
Cần chạy tools/check.py trước để có output/Booth-Core-S3.net.
Đây là bản xếp chỗ thô (v0) để bắt đầu layout; chưa đi dây tín hiệu.
"""
import os
import sys

import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from sch_lib import parse, find, first  # noqa: E402

PROJ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FP_DIR = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
NET = os.path.join(PROJ, "output", "Booth-Core-S3.net")
OUT = os.path.join(PROJ, "Booth-Core-S3.kicad_pcb")

W, H = 95.0, 80.0           # v1.2: xếp theo khối, đầu nối ở mép (tối đa 100 x 80)
OX, OY = 100.0, 100.0       # gốc bo trên trang
KIT_ROW = 25.4              # khoảng cách 2 hàng header kit (đã xác nhận)
MM = pcbnew.FromMM


def P(x, y):
    return pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))


# ------------------------------------------------------------------ netlist
tree = parse(open(NET, encoding="utf-8").read())
comps = {}
for c in find(first(tree, "components"), "comp"):
    ref = first(c, "ref")[1]
    comps[ref] = dict(value=first(c, "value")[1], fp=(first(c, "footprint") or [None, ""])[1])
pin_net = {}
for n in find(first(tree, "nets"), "net"):
    name = first(n, "name")[1].lstrip("/")
    for node in find(n, "node"):
        pin_net[(first(node, "ref")[1], first(node, "pin")[1])] = name

board = pcbnew.BOARD()
board.SetCopperLayerCount(2)
ds = board.GetDesignSettings()
# Luật tối thiểu theo năng lực JLCPCB 2 lớp (để dư so với 0.127 mm)
ds.m_MinClearance = MM(0.2)
ds.m_TrackMinWidth = MM(0.2)
ds.m_ViasMinSize = MM(0.6)
ds.m_MinThroughDrill = MM(0.3)
ds.m_CopperEdgeClearance = MM(0.5)
ds.m_HoleClearance = MM(0.25)

nets = {}
for name in sorted(set(pin_net.values())):
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    nets[name] = ni

# ------------------------------------------------------------------ viền bo
rect = pcbnew.PCB_SHAPE(board)
rect.SetShape(pcbnew.SHAPE_T_RECT)
rect.SetStart(P(0, 0))
rect.SetEnd(P(W, H))
rect.SetLayer(pcbnew.Edge_Cuts)
rect.SetWidth(MM(0.1))
board.Add(rect)

fps = {}


def load(ref):
    lib, name = comps[ref]["fp"].split(":")
    fp = pcbnew.FootprintLoad(os.path.join(FP_DIR, lib + ".pretty"), name)
    if fp is None:
        raise SystemExit(f"Không nạp được footprint {comps[ref]['fp']} cho {ref}")
    fp.SetReference(ref)
    fp.SetValue(comps[ref]["value"])
    for pad in fp.Pads():
        net = pin_net.get((ref, pad.GetNumber()))
        if net:
            pad.SetNet(nets[net])
    board.Add(fp)
    fps[ref] = fp
    return fp


def place(ref, x, y, rot=0, side="F"):
    fp = fps.get(ref) or load(ref)
    fp.SetOrientationDegrees(rot)
    if side == "B":
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    # đặt sao cho tâm courtyard/bbox nằm tại (x, y)
    bb = fp.GetBoundingBox(False)
    c = bb.GetCenter()
    pos = fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(pos.x + MM(OX + x) - c.x, pos.y + MM(OY + y) - c.y))
    return fp


def pack(refs, x1, y1, x2, y2, gap=1.2, rot=0):
    """Xếp lần lượt theo hàng trong hình chữ nhật (mm)."""
    cx, cy, row_h = x1, y1, 0.0
    for ref in refs:
        fp = fps.get(ref) or load(ref)
        fp.SetOrientationDegrees(rot)
        bb = fp.GetBoundingBox(False)
        w, h = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
        if cx + w > x2 and cx > x1:
            cx, cy, row_h = x1, cy + row_h + gap, 0.0
        if cy + h > y2:
            print(f"  CẢNH BÁO: vùng ({x1},{y1})-({x2},{y2}) hết chỗ ở {ref}")
        place(ref, cx + w / 2, cy + h / 2, rot)
        cx += w + gap
        row_h = max(row_h, h)


# ------------------------------------------------------------------ vị trí (v1.2: theo khối, đầu nối ở mép)
EDGE_ROT = {"bottom": 0, "right": 90, "top": 180, "left": 270}  # terminal Phoenix: phía cắm dây = +y khi rot 0


def edge(ref, side, along, margin=0.2):
    """Đặt đầu nối sát mép, phía cắm dây quay ra ngoài; along = toạ độ tâm dọc theo mép."""
    fp = fps.get(ref) or load(ref)
    fp.SetOrientationDegrees(EDGE_ROT[side])
    bb = fp.GetBoundingBox(False)
    w, h = pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())
    x, y = {"bottom": (along, H - margin - h / 2), "top": (along, margin + h / 2),
            "left": (margin + w / 2, along), "right": (W - margin - w / 2, along)}[side]
    place(ref, x, y, EDGE_ROT[side])


# Lỗ M3 ở 4 góc, cách mép 3.5 mm
for ref, (x, y) in zip(["H1", "H2", "H3", "H4"], [(3.5, 3.5), (W - 3.5, 3.5), (3.5, H - 3.5), (W - 3.5, H - 3.5)]):
    place(ref, x, y)

# Kit ESP32-S3: 2 hàng header ngang ở nửa trên. v1.2b: đầu USB (chân 22) sát mép PHẢI để phích USB
# cắm thẳng ra ngoài bo, không đè lên terminal; đầu anten (chân 1) quay vào trong, bên dưới là vùng cấm đồng.
KIT_P22_X = W - 2.5
for ref, y in (("J3", 10.0), ("J2", 10.0 + KIT_ROW)):   # kit xoay 180°: J1 của kit (ref J2) ở hàng dưới
    fp = load(ref)
    fp.SetOrientationDegrees(90)
    pad22 = [p for p in fp.Pads() if p.GetNumber() == "22"][0]
    d = pad22.GetPosition() - fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(MM(OX + KIT_P22_X) - d.x, MM(OY + y) - d.y))
    pad1 = [p for p in fp.Pads() if p.GetNumber() == "1"][0]
    p22 = [p for p in fp.Pads() if p.GetNumber() == "22"][0].GetPosition()
    print(f"  {ref}: chân 1 x={pcbnew.ToMM(pad1.GetPosition().x) - OX:.1f}, chân 22 x={pcbnew.ToMM(p22.x) - OX:.1f}")
# Tụ lọc 3V3 sát chân 3V3 của kit (chân 1-2 của J2, hàng dưới, đầu trái), giữa 2 hàng header
pack(["C9", "C10"], 59.0, 26.0, 70.0, 33.0, gap=1.5)   # ngoài ô module (silkscreen)
ANT_X1, ANT_X2, ANT_Y1, ANT_Y2 = 25.0, 38.0, 12.0, 37.0   # vùng cấm đồng dưới anten của kit

# --- Cột đầu nối mép trái (v1.3): DWIN, nút COLOR, nút B&W xếp thành 1 hàng dọc
edge("J4", "left", 17.5)                     # DWIN
edge("J7", "left", 37.0)                     # nút COLOR
edge("J8", "left", 56.5)                     # nút B&W
# Khối DWIN cạnh J4 (né vùng cấm đồng dưới anten x 25-38)
pack(["R12", "R13", "R8", "C11"], 16.0, 9.0, 24.0, 26.0, gap=1.3)
# Khối 2 nút: ngõ vào + kênh đèn nút ngay cạnh terminal
pack(["R40", "D40", "R41", "C40", "R20", "R21", "Q5"], 16.0, 39.5, 37.0, 48.5, gap=1.3)
pack(["R42", "D42", "R43", "C42", "R22", "R23", "Q6"], 16.0, 50.5, 37.0, 60.5, gap=1.3)

# --- Khối LED khe + đèn đếm ngược: terminal 2P ở mép dưới bên trái
edge("J9", "bottom", 19.0)                   # LED khe
edge("J10", "bottom", 30.5)                  # đèn đếm ngược
pack(["R24", "R25", "Q7", "R26", "R27", "Q8"], 38.0, 50.0, 52.0, 64.0, gap=1.3)

# --- Khối nguồn 12V: terminal ở mép dưới (chỗ khối đèn chính cũ), bảo vệ ngay phía trên
edge("J1", "bottom", 64.0)                   # 12V IN
pack(["F1", "D8", "D1", "C1", "C2", "R2", "D2"], 55.0, 39.5, 74.0, 63.5, gap=1.3)

# Logo PARADISO Ø18 mm, silkscreen mặt trên, góc dưới phải
logo = pcbnew.FootprintLoad(os.path.join(PROJ, "Booth.pretty"), "Logo_Paradiso")
logo.SetReference("LOGO1")
logo.SetPosition(P(84.0, 54.0))
board.Add(logo)

# ---- Nhãn chân + tên cạnh mỗi terminal (silkscreen, phía trong bo, sau lưng terminal)
PIN_LABELS = {
    "J1": ("bottom", "12V IN", {"1": "+12V", "2": "GND"}),
    "J4": ("left", "DWIN", {"1": "12V", "2": "GND", "3": "TX2", "4": "RX2"}),
    "J7": ("left", "COLOR", {"1": "SW", "2": "GND", "3": "L+", "4": "L-"}),
    "J8": ("left", "B&W", {"1": "SW", "2": "GND", "3": "L+", "4": "L-"}),
    "J9": ("bottom", "SLOT", {"1": "+", "2": "-"}),
    "J10": ("bottom", "COUNT", {"1": "+", "2": "-"}),
}
LBL = 0.9


def silk_lbl(txt, x, y, just=None, size=LBL):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt); t.SetPosition(P(x, y)); t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(0.15))
    if just == "left":
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    board.Add(t)


for ref, (side, name, labels) in PIN_LABELS.items():
    fp = fps[ref]
    fp.Reference().SetVisible(False)          # tên in kèm số J bên dưới
    name = f"{ref} {name}"
    bb = fp.GetBoundingBox(False)
    x1, y1 = pcbnew.ToMM(bb.GetLeft()) - OX, pcbnew.ToMM(bb.GetTop()) - OY
    x2, y2 = pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY
    pads = {p.GetNumber(): (pcbnew.ToMM(p.GetPosition().x) - OX, pcbnew.ToMM(p.GetPosition().y) - OY) for p in fp.Pads()}
    for num, txt in labels.items():
        px, py = pads[num]
        if side == "bottom":
            silk_lbl(txt, px, y1 - 0.75)
        elif side == "top":
            silk_lbl(txt, px, y2 + 0.75)
        else:
            silk_lbl(txt, x2 + 0.4, py, just="left")
    cx = sum(v[0] for v in pads.values()) / len(pads)
    cy = sum(v[1] for v in pads.values()) / len(pads)
    if side == "bottom":
        silk_lbl(name, cx, y1 - 2.0)
    elif side == "top":
        silk_lbl(name, cx, y2 + 2.0)
    else:
        t = pcbnew.PCB_TEXT(board)
        t.SetText(name); t.SetPosition(P(x2 + 4.2, cy)); t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(MM(LBL), MM(LBL))); t.SetTextThickness(MM(0.15)); t.SetTextAngleDegrees(90)
        board.Add(t)

# v1.3: silkscreen chỉ giữ hình kit ESP, logo, tên bo và nhãn terminal – ẩn tên mọi linh kiện
# (tên linh kiện vẫn có trên lớp F.Fab, dùng cho bản vẽ lắp ráp output/assembly_top.pdf)
for fp in fps.values():
    fp.Reference().SetVisible(False)

missing = [r for r in comps if r not in fps]
if missing:
    print("  CẢNH BÁO: chưa đặt", missing)

# ------------------------------------------------------------------ đổ GND 2 lớp
for layer, prio in ((pcbnew.B_Cu, 0), (pcbnew.F_Cu, 0)):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(nets["GND"])
    z.SetAssignedPriority(prio)
    z.SetMinThickness(MM(0.25))
    z.SetLocalClearance(MM(0.3))
    ol = z.Outline()
    ol.NewOutline()
    for x, y in ((0.3, 0.3), (W - 0.3, 0.3), (W - 0.3, H - 0.3), (0.3, H - 0.3)):
        ol.Append(MM(OX + x), MM(OY + y))
    board.Add(z)

# Vùng cấm đồng (cả 2 lớp) dưới anten PCB của kit: không đổ GND, không track, không via
ka = pcbnew.ZONE(board)
ka.SetIsRuleArea(True)
ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu)
ka.SetLayerSet(ls)
for fn in ("SetDoNotAllowZoneFills", "SetDoNotAllowCopperPour"):
    if hasattr(ka, fn):
        getattr(ka, fn)(True)
        break
ka.SetDoNotAllowTracks(True)
ka.SetDoNotAllowVias(True)
ka.SetDoNotAllowPads(False)
ka.SetDoNotAllowFootprints(False)
ka.SetZoneName("KIT_ANTENNA_KEEPOUT")
ol = ka.Outline(); ol.NewOutline()
for x, y in ((ANT_X1, ANT_Y1), (ANT_X2, ANT_Y1), (ANT_X2, ANT_Y2), (ANT_X1, ANT_Y2)):
    ol.Append(MM(OX + x), MM(OY + y))
board.Add(ka)
# ---- Hình kit trên silkscreen (chống cắm ngược): viền kit, ô module WROOM-1 ở đầu anten, 2 cổng USB-C ở mép phải
def silk_rect(x1, y1, x2, y2, w=0.15):
    r = pcbnew.PCB_SHAPE(board)
    r.SetShape(pcbnew.SHAPE_T_RECT)
    r.SetStart(P(x1, y1)); r.SetEnd(P(x2, y2))
    r.SetLayer(pcbnew.F_SilkS); r.SetWidth(MM(w))
    board.Add(r)


def silk_line(x1, y1, x2, y2, w=0.15):
    r = pcbnew.PCB_SHAPE(board)
    r.SetShape(pcbnew.SHAPE_T_SEGMENT)
    r.SetStart(P(x1, y1)); r.SetEnd(P(x2, y2))
    r.SetLayer(pcbnew.F_SilkS); r.SetWidth(MM(w))
    board.Add(r)


def silk_text(txt, x, y, size, rot=0, th=None):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt); t.SetPosition(P(x, y)); t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(th or max(0.15, size * 0.15)))
    t.SetTextAngleDegrees(rot)
    board.Add(t)


KX1, KY1, KY2 = 32.7, 7.8, 37.6            # viền kit (đầu USB ló ra ngoài mép phải nên để hở cạnh phải)
silk_line(W - 0.6, KY1, KX1, KY1); silk_line(KX1, KY1, KX1, KY2); silk_line(KX1, KY2, W - 0.6, KY2)
MX1, MX2, MY1, MY2 = 33.4, 57.0, 13.7, 31.7  # module ESP32-S3-WROOM-1 (đầu anten)
silk_rect(MX1, MY1, MX2, MY2)
mc = (MX1 + MX2) / 2
silk_text("ESP32-S3", mc, 17.2, 2.0)
silk_text("WROOM-1", mc, 20.6, 1.3)
silk_rect(mc - 3.5, 22.6, mc + 3.5, 26.6)
silk_text("CHIP", mc, 24.6, 1.0)
silk_text("2.4GHz Wi-Fi + BLE 5.0", mc, 29.6, 0.9)
silk_rect(W - 4.2, 11.8, W - 1.4, 19.8)     # cổng USB (native) – phía hàng J3
silk_rect(W - 4.2, 25.6, W - 1.4, 33.6)     # cổng UART – phía hàng J2
silk_text("USB", W - 6.2, 15.8, 1.0, rot=90)
silk_text("UART", W - 6.2, 29.6, 1.0, rot=90)
silk_text("USB-C", W - 2.8, 22.7, 0.9, rot=90)

# Chữ silkscreen
t = pcbnew.PCB_TEXT(board)
t.SetText("Booth-Core-S3 v1.3")
t.SetPosition(P(84.0, 66.0))   # dưới logo
t.SetTextSize(pcbnew.VECTOR2I(MM(0.9), MM(0.9)))
t.SetTextThickness(MM(0.15))
t.SetLayer(pcbnew.F_SilkS)
board.Add(t)

pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.Save(OUT)
print(f"Đã ghi {OUT}: {len(fps)} footprint, {len(nets)} net")
