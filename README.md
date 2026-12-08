<h1 align="center">Booth-Core-S3</h1>

<p align="center">
  <b>Tiếng Việt</b> · <a href="README.en.md">English</a>
</p>

<p align="center">
  <b>Bo điều khiển trung tâm cho photobooth Paradise.booth</b><br>
  ESP32-S3 · màn hình DWIN · nút bấm có đèn · 4 ngõ ra 12 V · kết nối USB với máy tính
</p>

<p align="center">
  <img src="https://img.shields.io/badge/MCU-ESP32--S3-E7352C?logo=espressif&logoColor=white" alt="ESP32-S3">
  <img src="https://img.shields.io/badge/Ngu%E1%BB%93n-12%20V%20DC-F9A825" alt="12 V">
  <img src="https://img.shields.io/badge/K%C3%ADch%20th%C6%B0%E1%BB%9Bc-95%20%C3%97%2080%20mm-555555" alt="95 x 80 mm">
  <img src="https://img.shields.io/badge/Thi%E1%BA%BFt%20k%E1%BA%BF-KiCad%2010-314CB0?logo=kicad&logoColor=white" alt="KiCad 10">
  <img src="https://img.shields.io/badge/Phi%C3%AAn%20b%E1%BA%A3n-v1.3-orange" alt="v1.3">
  <img src="https://img.shields.io/badge/License-CERN--OHL--P--2.0-green" alt="CERN-OHL-P-2.0">
</p>

<p align="center">
  <img src="docs/Booth-Core-S3_front.png" width="90%" alt="Booth-Core-S3">
</p>

---

## Giới thiệu

**Booth-Core-S3** là bo mạch điều khiển đặt trong tủ photobooth, nằm giữa **máy tính chạy phần mềm chụp ảnh** và các thiết bị trên tủ. Bo nhận lệnh từ máy tính qua USB rồi:

- hiển thị **mã QR** và thông tin trên **màn hình DWIN 4 inch**,
- đọc hai nút chọn chế độ **COLOR / B&W** và gửi về máy tính như **phím bấm USB**,
- điều khiển **đèn trong nút**, **đèn đếm ngược** và **đèn báo khe ra ảnh**.

Mọi đầu nối đều là **terminal cắm rút** đặt ở mép bo — lắp đặt và thay thế thiết bị không cần hàn.

## Tính năng

- 🧠 **ESP32-S3 dạng cắm rời** — dùng kit ESP32-S3-DevKitC-1 phổ biến, dễ thay thế và nạp lại firmware.
- 🖥️ **Cổng màn hình DWIN** — cấp nguồn 12 V và UART, có mạch chuyển mức 5 V → 3.3 V cho tín hiệu từ màn.
- 🔘 **2 ngõ vào nút bấm** — có điện trở kéo lên, lọc nhiễu và diode bảo vệ, chịu được dây dài trong tủ.
- 💡 **4 ngõ ra 12 V** — MOSFET đóng cắt, mỗi kênh tới **~1 A**, dùng cho đèn nút, đèn đếm ngược, đèn báo khe ảnh.
- 🛡️ **Ngõ vào nguồn được bảo vệ** — cầu chì tự phục hồi 2.5 A, chống cắm ngược cực, chống quá áp.
- 🔌 **Một cáp USB tới máy tính** — vừa là bàn phím USB, vừa là cổng serial nhận lệnh.
- 📐 **Nhỏ gọn** — 95 × 80 mm, 4 lỗ bắt vít M3.

## Thông số kỹ thuật

| Thông số | Giá trị |
|---|---|
| Vi điều khiển | ESP32-S3-DevKitC-1 **N16R8** (16 MB Flash, 8 MB PSRAM), cắm trên 2 hàng header |
| Nguồn vào | **12 V DC** |
| Bảo vệ nguồn | Polyfuse 2.5 A · diode Schottky SS54 chống ngược · TVS SMAJ18A |
| Ngõ ra tải | 4 kênh 12 V, low-side MOSFET AO3400A, ~1 A/kênh |
| Ngõ vào | 2 nút bấm (tiếp điểm kéo xuống GND) |
| Màn hình hỗ trợ | DWIN DMG48480T040_01W (4", 480 × 480), UART mức TTL |
| Kết nối máy tính | USB (cổng USB native của ESP32-S3) |
| Đầu nối | Terminal cắm rút 3.81 mm và 5.08 mm |
| Kích thước PCB | 95 × 80 mm, 2 lớp, dày 1.6 mm |
| Lắp đặt | 4 lỗ M3 |

## Sơ đồ khối

```mermaid
flowchart LR
    PSU[Nguồn 12 V của tủ] -->|J1| PROT[Bảo vệ nguồn<br/>2.5 A · chống ngược · TVS]
    PROT --> V12((12 V))
    PC[🖥️ Máy tính] <-->|USB| ESP[ESP32-S3]
    ESP <-->|UART| DWIN[Màn DWIN 4 inch]
    V12 --> DWIN
    BTN[Nút COLOR / B&W] --> ESP
    ESP --> SW[4 × MOSFET]
    V12 --> LAMP[Đèn nút · đèn đếm ngược · đèn khe ảnh]
    LAMP --> SW
```

## Kết nối

<p align="center">
  <img src="docs/Booth-Core-S3_top.png" width="70%" alt="Vị trí đầu nối">
</p>

| Đầu nối | Vị trí | Loại | Chân (theo thứ tự in trên bo) | Thiết bị |
|---|---|---|---|---|
| **J1** 12V IN | Mép dưới, phải | 5.08 mm, 2 chân | `+12V` · `GND` | Nguồn 12 V của tủ |
| **J4** DWIN | Mép trái, trên | 3.81 mm, 4 chân | `+12V` · `GND` · `TX2` · `RX2` | Màn hình DWIN |
| **J7** BTN COLOR | Mép trái, giữa | 3.81 mm, 4 chân | `SW` · `GND` · `L+` · `L−` | Nút COLOR (công tắc + đèn) |
| **J8** BTN B&W | Mép trái, dưới | 3.81 mm, 4 chân | `SW` · `GND` · `L+` · `L−` | Nút B&W (công tắc + đèn) |
| **J9** SLOT | Mép dưới | 3.81 mm, 2 chân | `+` · `−` | Đèn báo khe ra ảnh 12 V |
| **J10** COUNT | Mép dưới | 3.81 mm, 2 chân | `+` · `−` | Đèn đếm ngược 12 V |
| **Kit ESP32-S3** | Giữa bo | Header 2 × 22 chân | — | Cổng USB quay ra mép phải |

Hướng dẫn đấu dây chi tiết có hình minh hoạ: [`docs/wiring_guide.html`](docs/wiring_guide.html) (tải về và mở bằng trình duyệt).

## Lắp đặt

1. Bắt bo vào tủ bằng 4 trụ đồng M3.
2. Trên màn DWIN, chuyển cổng **UART2** sang **TTL**: nối (hàn) cặp pad **ON=TTL** nằm sát cạnh trái con chip 20 chân, như trong ảnh "Hardware interface" của datasheet. Nếu để hở, màn ở chế độ RS232 và không giao tiếp được với ESP32. Kiểm tra: chân TX2 của màn đo được khoảng 5 V khi đang chạy.
   Đấu dây **cùng tên**: `TX2` trên bo → `TX2` màn, `RX2` → `RX2` (bo đã đảo chéo bên trong).
3. Đấu các thiết bị vào terminal theo bảng [Kết nối](#kết-nối) — chú ý cực `+` / `−` của các đèn.
4. Cắm kit ESP32-S3 vào hai hàng header, cổng USB hướng ra mép bo.
5. Nối cổng **USB** của kit với máy tính, rồi cấp nguồn 12 V vào J1 — LED xanh trên bo sáng báo có nguồn.

> [!NOTE]
> Kit ESP32-S3 chạy bằng nguồn USB từ máy tính. Khi chưa cắm USB, màn DWIN vẫn có điện nhưng các đèn đều tắt.

## Gán chân cho firmware

| GPIO | Chức năng | Ghi chú |
|:---:|---|---|
| 17 | UART TX → DWIN | 115200 baud, 8N1 (mặc định của DWIN) |
| 18 | UART RX ← DWIN | Đã chuyển mức 5 V → 3.3 V trên bo |
| 6 | Nút COLOR | Mức LOW khi nhấn (đã kéo lên 3.3 V) |
| 7 | Nút B&W | Mức LOW khi nhấn |
| 10 | Đèn nút COLOR | HIGH = bật |
| 11 | Đèn nút B&W | HIGH = bật |
| 12 | Đèn đếm ngược | HIGH = bật, hỗ trợ nhấp nháy / PWM |
| 13 | Đèn khe ra ảnh | HIGH = bật |
| 19 / 20 | USB D− / D+ | Kết nối máy tính (USB native) |

## Firmware mẫu & màn DWIN

| Thư mục | Nội dung |
|---|---|
| [`firmware/Booth_Core_S3_Test`](firmware/Booth_Core_S3_Test) | Test phần cứng: nút, 4 kênh đèn, PWM, đọc version DWIN (menu qua Serial 115200) |
| [`firmware/DWIN_Bridge`](firmware/DWIN_Bridge) | Cầu nối USB ↔ UART2 màn DWIN, dùng để nạp ảnh không cần thẻ SD |
| [`firmware/DWIN_Touch_Logo`](firmware/DWIN_Touch_Logo) | Chạm toàn màn để đổi logo trắng/đen (đọc biến cảm ứng `0x0016`, đổi trang `0x0084`) |
| [`firmware/DWIN_Logo`](firmware/DWIN_Logo) | Ảnh logo 480×480 và `32.ICL` đã đóng gói |

**Nạp ảnh vào màn qua ESP32 (không cần thẻ SD):**

1. Đóng gói ảnh 480×480 thành file `.ICL` bằng *ICL 批量生成工具* của DWIN (CPU: **T5L1**). Ảnh thứ N là nền của trang N.
2. Nạp `firmware/DWIN_Bridge` vào kit, đóng Serial Monitor.
3. Chạy (thay `COM4` bằng cổng của kit):

   ```powershell
   uv run --with pyserial python tools/dwin_upload.py COM4 --check
   uv run --with pyserial python tools/dwin_upload.py COM4 firmware/DWIN_Logo/32.ICL --page 0
   ```

   Mỗi khối 32 KB mất khoảng 13 giây. Ghi vào ID 32 sẽ thay toàn bộ ảnh nền cũ của màn.

## Hình ảnh

| Mặt trên | Mặt dưới |
|:---:|:---:|
| <img src="docs/Booth-Core-S3_top.png" width="420" alt="Mặt trên"> | <img src="docs/Booth-Core-S3_bottom.png" width="420" alt="Mặt dưới"> |
| **Phối cảnh** | **Bản vẽ lắp ráp** |
| <img src="docs/Booth-Core-S3_iso.png" width="420" alt="Phối cảnh"> | <img src="docs/Booth-Core-S3_assembly.png" width="420" alt="Bản vẽ lắp ráp"> |

## Sản xuất & linh kiện

| Tài liệu | File |
|---|---|
| Sơ đồ nguyên lý | [`docs/Booth-Core-S3_schematic.pdf`](docs/Booth-Core-S3_schematic.pdf) |
| Gerber + file khoan | [`fab/Booth-Core-S3_v1.3_gerber.zip`](fab/Booth-Core-S3_v1.3_gerber.zip) |
| Danh sách linh kiện (BOM) | [`fab/BOM_thegioiic.csv`](fab/BOM_thegioiic.csv) |
| Toạ độ linh kiện (lắp SMT) | [`fab/Booth-Core-S3-CPL.csv`](fab/Booth-Core-S3-CPL.csv) |
| Bản vẽ lắp ráp | [`docs/Booth-Core-S3_assembly.png`](docs/Booth-Core-S3_assembly.png) |

**Thông số đặt mạch:** 2 lớp · 95 × 80 mm · FR-4 1.6 mm · đồng 1 oz · HASL không chì (hoặc ENIG) · mask đen, chữ trắng.

Thiết kế đã qua kiểm tra **ERC 0 lỗi · DRC 0 lỗi · schematic và PCB khớp hoàn toàn**.

## Cấu trúc thư mục

```text
Booth-Core-S3/
├── Booth-Core-S3.kicad_pro / _sch / _pcb   # Dự án KiCad 10
├── Booth.kicad_sym, Booth.pretty/          # Thư viện riêng (logo)
├── docs/                                   # Ảnh, sơ đồ nguyên lý, hướng dẫn đấu dây
├── firmware/                               # Sketch test, cầu nối DWIN, demo cảm ứng, logo
├── fab/                                    # Gerber, BOM, toạ độ linh kiện
├── tools/                                  # Script thiết kế, kiểm tra và nạp ảnh DWIN
├── PLAN.md                                 # Tài liệu thiết kế chi tiết
├── DMG48480T040_01WTC.pdf                  # Datasheet màn DWIN
└── LICENSE
```

## Giấy phép

Phát hành theo [CERN Open Hardware Licence v2 – Permissive](LICENSE) · © 2026 Shuzukochan

Logo PARADISO PHOTOBOOTH là nhãn hiệu của Paradise.booth và datasheet màn DWIN thuộc bản quyền của nhà sản xuất — hai phần này không nằm trong phạm vi giấy phép trên.
