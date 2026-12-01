"""Sinh Booth-Core-S3.kicad_sch theo PLAN.md.

Chạy:  python tools/gen_schematic.py [power mcu dwin ...]
Không truyền tham số = tất cả các khối đã viết.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from sch_lib import Schematic  # noqa: E402

PROJ_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT_UUID = "e668b053-e25d-4e89-a216-19bea3324409"

# Footprint dùng chung
R0603 = "Resistor_SMD:R_0603_1608Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
LED0603 = "LED_SMD:LED_0603_1608Metric"
TP = "TestPoint:TestPoint_Pad_D1.5mm"

# Mã LCSC đã biết (linh kiện Basic phổ biến). Ô trống = cần tra khi chốt BOM.
LCSC = {
    "R_10k": "C25804", "R_100k": "C25803", "R_4.7k": "C23162", "R_1k": "C21190", "R_100": "C22775",
    "R_330": "C23138", "R_22k": "C31850", "R_56k": "C23206",
    "C_100nF": "C14663", "C_10nF": "C57112", "R_10": "C22859", "C_1uF/25V": "", "C_10uF_25V": "C15850", "C_22uF_25V": "C45783",
    "SS34": "C8678", "AO3400A": "C20917", "MMBT3904": "C20526", "TPS563201": "C116592",
    "LED_G": "C72043", "LED_R": "C2286",
}


def R(s, ref, val, x, y, n1, n2, rot=0, key=None):
    s.part("Device:R", ref, val, x, y, rot, {"1": n1, "2": n2},
           {"Footprint": R0603, "LCSC": LCSC.get(key or "R_" + val, "")})


def C(s, ref, val, x, y, n1, n2, rot=0, fp=C0603, key=None):
    s.part("Device:C", ref, val, x, y, rot, {"1": n1, "2": n2},
           {"Footprint": fp, "LCSC": LCSC.get(key or "C_" + val, "")})


def tp(s, ref, net, x, y):
    s.part("Connector:TestPoint", ref, net, x, y, 0, {"1": net}, {"Footprint": TP})


# ============================================================== 1. NGUỒN
def block_power(s):
    x0, y0 = 15, 15
    s.box(x0, y0, x0 + 220, y0 + 150, "1. NGUỒN (v1.3): 12V cho DWIN và các đèn 12V")
    s.text("v1.3: bỏ đèn chiếu sáng chính. Mọi tải 12V (DWIN, đèn nút, LED khe, đèn đếm ngược) lấy +12V qua F1 của bo.",
           x0 + 3, y0 + 9)

    # --- Ngõ vào 12V (dòng nhỏ) + bảo vệ
    y = 50
    s.part("Connector:Screw_Terminal_01x02", "J1", "12V IN", 45, y, 0, {"1": "12V_IN", "2": "GND"},
           {"Footprint": "Connector_Phoenix_MSTB:PhoenixContact_MSTBA_2,5_2-G-5,08_1x02_P5.08mm_Horizontal",
            "LCSC": ""})   # 2EDGR-5.08-2 + đầu cắm 2EDGK-5.08-2
    s.part("Device:Polyfuse", "F1", "2.5A 16V 1812", 64, y, 0, {"1": "12V_IN", "2": "12V_FUSED"},
           {"Footprint": "Fuse:Fuse_1812_4532Metric", "LCSC": ""})
    s.part("Device:D_Schottky", "D8", "SS54", 86, y, 180, {"1": "+12V", "2": "12V_FUSED"},
           {"Footprint": "Diode_SMD:D_SMA", "LCSC": ""})   # SS54 5A 40V, vỏ SMA (dư dòng cho đèn)
    s.part("Device:D_TVS", "D1", "SMAJ18A", 110, y, 270, {"1": "+12V", "2": "GND"},
           {"Footprint": "Diode_SMD:D_SMA", "LCSC": ""})
    s.part("Device:C_Polarized", "C1", "100uF/35V", 126, y, 0, {"1": "+12V", "2": "GND"},
           {"Footprint": "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", "LCSC": ""})
    C(s, "C2", "100nF", 142, y, "+12V", "GND")
    R(s, "R2", "4.7k", 158, y - 6, "+12V", "LED12_A")
    s.part("Device:LED", "D2", "LED 12V", 158, y + 12, 90, {"1": "GND", "2": "LED12_A"},
           {"Footprint": LED0603, "LCSC": LCSC["LED_G"]})
    s.text("12V trên bo: DWIN 0.14 A + 2 đèn nút + LED khe + đèn đếm ngược XD10-3. D8 chống cắm ngược.", 40, y + 22)
    s.text("D1: TVS một chiều, pin 1 = cathode (+12V).", 40, y + 27)

    # --- Không có rail 5V trên bo (v1.2)
    y = 115
    s.text("v1.2: không có rail 5V trên bo – kit chạy bằng USB của Mac, chân 5V của kit để trống.", x0 + 3, y - 18,
           size=1.5, bold=True)
    s.text("Thiết kế dư dòng (v1.3): F1 2.5 A, D8 5 A, dây đèn 0.6-0.8 mm (~1 A/kênh), +12V 1.0 mm. Tải thực ~0.3 A.", x0 + 3, y - 10)

    # --- Cờ nguồn cho ERC
    for i, net in enumerate(["12V_IN", "+12V", "GND"]):
        s.pwr_flag(net, 40 + i * 14, y + 10)
    s.text("TBD (PLAN 8.6): công suất tổ ong, tùy tiền mặt/Nayax có dùng chung nguồn", x0 + 3, y0 + 146)


# ============================================================== 2. KIT ESP32-S3
KIT_L = ["+3V3", "+3V3", "NC", "NC", "NC", "BTN_COLOR", "BTN_BW", "NC", "NC",
         "DWIN_RXD", "DWIN_TXD", "NC", "NC", "NC", "NC", "LAMP_COLOR", "LAMP_BW", "COUNTDOWN_LAMP",
         "SLOT_LED", "NC", "NC", "GND"]
KIT_L_GPIO = ["3V3", "3V3", "RST", "IO4", "IO5", "IO6", "IO7", "IO15", "IO16", "IO17", "IO18", "IO8", "IO3",
              "IO46", "IO9", "IO10", "IO11", "IO12", "IO13", "IO14", "5V", "GND"]
KIT_R = ["GND", "NC", "NC", "NC", "NC", "NC", "NC", "NC", "NC", "NC", "NC", "NC",
         "NC", "NC", "NC", "NC", "NC", "NC", "NC", "NC", "GND", "GND"]
KIT_R_GPIO = ["GND", "TX/43", "RX/44", "IO1", "IO2", "IO42", "IO41", "IO40", "IO39", "IO38", "IO37", "IO36",
              "IO35", "IO0", "IO45", "IO48", "IO47", "IO21", "IO20/D+", "IO19/D-", "GND", "GND"]
SOCK = "Connector_PinSocket_2.54mm:PinSocket_1x22_P2.54mm_Vertical"
XH2 = "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical"
XH3 = "Connector_JST:JST_XH_B3B-XH-A_1x03_P2.50mm_Vertical"
XH4 = "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical"
MSTBA2 = "Connector_Phoenix_MSTB:PhoenixContact_MSTBA_2,5_2-G-5,08_1x02_P5.08mm_Horizontal"
MC2 = "Connector_Phoenix_MC:PhoenixContact_MC_1,5_2-G-3.81_1x02_P3.81mm_Horizontal"   # 15EDGRC-3.81-2
MC4 = "Connector_Phoenix_MC:PhoenixContact_MC_1,5_4-G-3.81_1x04_P3.81mm_Horizontal"   # 15EDGRC-3.81-4


def block_mcu(s):
    x0, y0 = 245, 15
    s.box(x0, y0, x0 + 165, y0 + 150, "2. KIT ESP32-S3-DevKitC-1 N16R8 (cắm qua 2 header cái 1×22)")
    for ref, x, nets, gp, side in (("J2", 300, KIT_L, KIT_L_GPIO, "Kit J1 (trái)"),
                                    ("J3", 385, KIT_R, KIT_R_GPIO, "Kit J3 (phải)")):
        y = 60
        s.part("Connector:Conn_01x22_Socket", ref, side, x, y, 0,
               {str(i + 1): n for i, n in enumerate(nets)}, {"Footprint": SOCK, "LCSC": ""}, stub=5.08)
        for i, g in enumerate(gp):  # tên GPIO cạnh mỗi chân
            s.text(g, x + 2.54, y - 25.4 + i * 2.54 + 0.6, size=1.0)
    C(s, "C9", "10uF/25V", 265, 115, "+3V3", "GND", fp=C0805, key="C_10uF_25V")
    C(s, "C10", "100nF", 278, 115, "+3V3", "GND")
    s.pwr_flag("+3V3", 305, 112)
    s.text("3V3 từ LDO trên kit (< 50 mA). Kit chạy bằng USB của Mac; chân 5V để trống (v1.2).",
           x0 + 3, y0 + 118)
    s.text("Bỏ trống có chủ ý: IO0/3/45/46 (strapping), IO19/20 (USB native → Mac), IO43/44 (UART0 nạp),",
           x0 + 3, y0 + 124)
    s.text("IO35/36/37 (PSRAM octal bản R8), IO38/48 (LED RGB trên kit). v1.2 bỏ: IO2/4/5/8/9/15/16/21/39-42; v1.3 bỏ IO14.", x0 + 3, y0 + 129)
    s.text("Thứ tự chân theo tài liệu ESP32-S3-DevKitC-1 v1.1. Hai hàng header cách nhau 25.4 mm (đã xác nhận).",
           x0 + 3, y0 + 134)


# ============================================================== 3. DWIN
def block_dwin(s):
    x0, y0 = 420, 15
    s.box(x0, y0, x0 + 160, y0 + 150, "3. MÀN DWIN DMG48480T040_01W (UART2 TTL)")
    s.part("Connector_Generic:Conn_01x04", "J4", "DWIN 4P 3.81mm", 445, 60, 0,
           {"1": "+12V", "2": "GND", "3": "DWIN_TX5V", "4": "DWIN_RXD_C"}, {"Footprint": MC4, "LCSC": ""})
    for i, t in enumerate(["12V → VCC", "GND", "← TX2 DWIN", "→ RX2 DWIN"]):
        s.text(t, 447, 57.46 + i * 2.54 + 0.6, size=1.0)
    C(s, "C11", "10uF/50V", 462, 60, "+12V", "GND", fp=C0805, key="C_10uF_25V")
    # v1.2d: cầu chia điện trở thay 74LVC1G17 (thegioiic không có): 5.0 V × 4.7/(2.7+4.7) = 3.18 V
    R(s, "R12", "2.7k", 500, 60, "DWIN_TX5V", "DWIN_TXD")
    R(s, "R13", "4.7k", 525, 60, "DWIN_TXD", "GND")
    R(s, "R8", "100", 545, 60, "DWIN_RXD", "DWIN_RXD_C")
    s.text("DWIN TX2 ra 4.78–5.0 V → cầu chia R12 2.7k / R13 4.7k → 3.0–3.2 V → GPIO18.", x0 + 3, y0 + 90)
    s.text("GPIO17 → R8 100 Ω → RX2 (DWIN nhận mức 1 ≥ 2.5 V). 115200 N81.", x0 + 3, y0 + 95)
    s.text("Bắt buộc gạt công tắc UART2 trên màn sang TTL. DWIN 12 V/135 mA lấy từ +12V của bo.", x0 + 3, y0 + 100)
    s.text("J4 terminal cắm rút 4P: cáp 4 dây tới cổng 8P 2.0 mm của DWIN (VCC, GND, TX2, RX2; TX4/RX4 bỏ trống).",
           x0 + 3, y0 + 108)


# ============================================================== 4. ĐÈN CHÍNH
def block_main_light(s):
    x0, y0 = 15, 175
    s.box(x0, y0, x0 + 125, y0 + 115, "4. ĐÈN CHÍNH: PWM ≥ 25 kHz, low-side 5 A (+ đèn nối thẳng tổ ong)")
    s.part("Connector:Screw_Terminal_01x02", "J5", "MAIN LIGHT L-", 32, 200, 0, {"1": "LIGHT_N", "2": "GND"},
           {"Footprint": MSTBA2, "LCSC": ""})
    s.part("Device:D_TVS", "D5", "SMAJ18A", 52, 200, 270, {"1": "LIGHT_N", "2": "GND"},
           {"Footprint": "Diode_SMD:D_SMA", "LCSC": ""})
    s.part("Transistor_FET:Q_NMOS_GDS", "Q2", "IRLR7843", 85, 205, 0,
           {"1": "GATE_MAIN", "2": "LIGHT_N", "3": "GND"},
           {"Footprint": "Package_TO_SOT_SMD:TO-252-2", "LCSC": ""})
    R(s, "R10", "100k", 108, 205, "GATE_MAIN", "GND")
    R(s, "R9", "10", 52, 240, "DRV_OUT", "GATE_MAIN")
    s.part("Booth:UCC27517", "U3", "UCC27517", 85, 245, 0,
           {"1": "+12V", "2": "GND", "3": "MAIN_LIGHT_PWM", "4": "GND", "5": "DRV_OUT"}, {"LCSC": ""})
    C(s, "C13", "1uF/50V", 108, 245, "+12V", "GND", fp=C0805)
    C(s, "C14", "100nF", 120, 245, "+12V", "GND")
    R(s, "R11", "10k", 28, 262, "MAIN_LIGHT_PWM", "GND")
    s.text("J5: 1 = cực − đèn, 2 = GND dự phòng. D5 TVS kẹp xung drain. Track LIGHT_N/GND ≥ 2.5 mm (2 oz).",
           x0 + 3, y0 + 102)
    s.text("TBD (PLAN 8.1): điện áp/dòng đèn chính; có driver dim 0–10 V riêng không.", x0 + 3, y0 + 108)


# ============================================================== 5. ĐÈN 12V LOW-SIDE
LAMPS = [("LAMP_COLOR", "Q5", "R20", "R21"), ("LAMP_BW", "Q6", "R22", "R23"),
         ("SLOT_LED", "Q7", "R24", "R25"), ("COUNTDOWN_LAMP", "Q8", "R26", "R27")]


def block_lamps(s):
    x0, y0 = 145, 175
    s.box(x0, y0, x0 + 265, y0 + 115, "5. ĐÈN 12V: nút COLOR/B&W, LED khe ra ảnh, đèn đếm ngược (low-side)")
    for i, (net, q, rg, rp) in enumerate(LAMPS):
        x = 158 + i * 64
        R(s, rg, "100", x, 210, net, net + "_G")
        R(s, rp, "100k", x + 14, 230, net + "_G", "GND")
        s.part("Transistor_FET:AO3400A", q, "AO3400A", x + 32, 210, 0,
               {"1": net + "_G", "2": "GND", "3": net + "_N"}, {"LCSC": LCSC["AO3400A"]})
    s.text("Cực + của các đèn lấy +12V của bo (qua F1). Pull-down 100k giữ đèn tắt khi kit chưa chạy.",
           x0 + 3, y0 + 96)
    s.text("Đèn đếm ngược: đèn báo XD10-3 12V Ø10 mm (~20 mA), ESP nhấp nháy theo thời gian đếm (v1.3).",
           x0 + 3, y0 + 102)
    s.text("Nút: nhấn nhả có đèn 12V. LED khe: đèn tín hiệu kim loại 12V DC (~20 mA). TBD (PLAN 8.3): dòng đèn nút.", x0 + 3, y0 + 108)


# ============================================================== 10. ĐẦU NỐI NÚT / KHE / CỬA
def block_conns(s):
    x0, y0 = 15, 300
    s.box(x0, y0, x0 + 220, y0 + 80, "6. ĐẦU NỐI TERMINAL CẮM RÚT 3.81 mm: 2 nút (4P), LED khe + đèn đếm ngược (2P)")
    for i, (ref, val, sw, lamp) in enumerate([("J7", "BTN COLOR", "BTN_COLOR_C", "LAMP_COLOR_N"),
                                              ("J8", "BTN BW", "BTN_BW_C", "LAMP_BW_N")]):
        s.part("Connector_Generic:Conn_01x04", ref, val, 45 + i * 50, 330, 0,
               {"1": sw, "2": "GND", "3": "+12V", "4": lamp}, {"Footprint": MC4, "LCSC": ""})
    for i, (ref, val, net) in enumerate([("J9", "SLOT LED", "SLOT_LED_N"), ("J10", "COUNTDOWN", "COUNTDOWN_LAMP_N")]):
        s.part("Connector_Generic:Conn_01x02", ref, val, 145 + i * 50, 330, 0, {"1": "+12V", "2": net},
               {"Footprint": MC2, "LCSC": ""})
    s.text("Nút 4P: 1 SW (công tắc kéo xuống GND), 2 GND, 3 LAMP+ (+12V), 4 LAMP−.", x0 + 3, y0 + 60)
    s.text("Đèn 2P: 1 = +12V, 2 = cực − đèn. Mọi đầu nối nằm ở mép bo, dây ra ngoài.", x0 + 3, y0 + 66)


# ============================================================== 8. NGÕ VÀO 2 NÚT
INPUTS = [("BTN_COLOR", 40), ("BTN_BW", 42)]


def block_inputs(s):
    x0, y0 = 420, 175
    s.box(x0, y0, x0 + 160, y0 + 115, "8. NGÕ VÀO NÚT COLOR / B&W (ESP đọc, gửi phím USB lên Mac)")
    for i, (net, base) in enumerate(INPUTS):
        x = 432 + i * 72
        c = net + "_C"
        R(s, f"R{base}", "4.7k", x, 210, "+3V3", c)
        s.part("Device:D_Zener", f"D{base}", "BZT52C3V3", x + 14, 228, 270, {"1": c, "2": "GND"},
               {"Footprint": "Diode_SMD:D_SOD-123", "LCSC": ""})
        R(s, f"R{base + 1}", "100", x + 30, 222, c, net)
        C(s, f"C{base}", "10nF", x + 46, 242, net, "GND")
    s.text("Mỗi ngõ: pull-up 4.7 kΩ lên 3V3, ESD phía đầu nối, 100 Ω nối tiếp + 10 nF tại chân ESP.",
           x0 + 3, y0 + 96)
    s.text("Công tắc nút kéo xuống GND khi nhấn (mức thấp = đang nhấn). Đầu nối ở khối 6.", x0 + 3, y0 + 102)


def block_misc(s):
    x0, y0 = 245, 300
    s.box(x0, y0, x0 + 165, y0 + 80, "7. LỖ BẮT VÍT M3")
    for i in range(4):
        s.part("Mechanical:MountingHole", f"H{i + 1}", "M3", 265 + i * 20, 335, 0, {},
               {"Footprint": "MountingHole:MountingHole_3.2mm_M3"}, in_bom=False)   # lỗ cơ khí, không vào BOM
    s.text("Logo PARADISO: footprint Booth:Logo_Paradiso, silkscreen trắng mặt trên – chỉ đặt trên PCB.",
           x0 + 3, y0 + 66)


BLOCKS = {"power": block_power, "mcu": block_mcu, "dwin": block_dwin, 
          "lamps": block_lamps, "conns": block_conns, "misc": block_misc, "inputs": block_inputs}

def build(names):
    s = Schematic("Booth-Core-S3", ROOT_UUID, "A2")
    for n in names:
        BLOCKS[n](s)
    if s.missing_fp:
        raise SystemExit(f"Footprint không tồn tại: {s.missing_fp}")
    out = os.path.join(PROJ_DIR, "Booth-Core-S3.kicad_sch")
    s.save(out)
    exp = {f"{r}.{p}": n for (r, p), n in sorted(s.expected.items())}
    with open(os.path.join(PROJ_DIR, "tools", "expected_nets.json"), "w", encoding="utf-8") as f:
        json.dump(exp, f, indent=1, ensure_ascii=False)
    print(f"Đã ghi {out}: {len(s.refs)} linh kiện, {len(exp)} chân có net")


if __name__ == "__main__":
    build(sys.argv[1:] or list(BLOCKS))
