<h1 align="center">Booth-Core-S3</h1>

<p align="center">
  Bo mạch điều khiển cho photobooth <b>Paradise.booth</b> — mang kit <b>ESP32-S3</b>, điều khiển màn DWIN, nút bấm có đèn và các đèn báo 12 V, giao tiếp với Mac qua USB.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/KiCad-10-314CB0?logo=kicad&logoColor=white" alt="KiCad 10">
  <img src="https://img.shields.io/badge/MCU-ESP32--S3%20N16R8-E7352C?logo=espressif&logoColor=white" alt="ESP32-S3">
  <img src="https://img.shields.io/badge/PCB-2%20l%E1%BB%9Bp%20%C2%B7%2095%20%C3%97%2080%20mm-2E7D32" alt="2 layers, 95 x 80 mm">
  <img src="https://img.shields.io/badge/ERC%20%2F%20DRC-0%20l%E1%BB%97i-brightgreen" alt="ERC/DRC 0">
  <img src="https://img.shields.io/badge/v1.3-%C4%91%C3%A3%20%C4%91%E1%BA%B7t%20m%E1%BA%A1ch-orange" alt="v1.3 ordered">
</p>

<p align="center">
  <img src="docs/Booth-Core-S3_front.png" width="90%" alt="Booth-Core-S3 – 3D render">
</p>

---

## Mục lục

- [Tổng quan](#tổng-quan)
- [Thông số](#thông-số)
- [Sơ đồ hệ thống](#sơ-đồ-hệ-thống)
- [Gán chân ESP32-S3](#gán-chân-esp32-s3)
- [Đầu nối](#đầu-nối)
- [Các khối mạch](#các-khối-mạch)
- [Hình ảnh](#hình-ảnh)
- [Linh kiện & đặt mạch](#linh-kiện--đặt-mạch)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Tạo lại từ script](#tạo-lại-từ-script)

## Tổng quan

**Booth-Core-S3** là bo mẹ đặt trong tủ photobooth. Kit **ESP32-S3-DevKitC-1 (N16R8)** cắm lên bo qua hai hàng header, nhận lệnh từ Mac qua USB và:

- hiển thị mã QR trên màn **DWIN 4"** (UART),
- đọc 2 nút **COLOR / B&W** và gửi lên Mac dưới dạng **phím USB**,
- bật/tắt đèn trong nút, **LED khe ra ảnh** và **đèn đếm ngược** (12 V).

Repo chỉ gồm phần cứng: schematic, PCB, Gerber, BOM. Firmware và phần mềm trên Mac nằm ngoài repo. Thanh toán (tiền mặt, Nayax) nối thẳng vào Mac, không đi qua bo.

> **Trạng thái:** v1.3 đã đặt mạch tại JLCPCB ngày 01/12/2026 (tag `v1.3`). Kiểm tra trước khi đặt: **ERC 0 · DRC 0 · đối chiếu schematic ↔ PCB 0 mục lệch**.

## Thông số

| Thông số | Giá trị |
|---|---|
| Kích thước | 95 × 80 mm, 4 lỗ M3 |
| PCB | 2 lớp FR-4, 1.6 mm, đồng 1 oz |
| MCU | Kit ESP32-S3-DevKitC-1 N16R8 (cắm rút, header 2 × 1×22, cách 25.4 mm) |
| Nguồn vào | 12 V từ nguồn tổ ong của tủ |
| Bảo vệ nguồn | Polyfuse 2.5 A · diode chống ngược SS54 · TVS SMAJ18A |
| Kênh tải 12 V | 4 kênh low-side AO3400A, mỗi kênh thiết kế cho ~1 A |
| Nguồn cho kit | 5 V từ cổng USB của Mac (bo không có rail 5 V) |
| Đầu nối | Terminal cắm rút 3.81 mm / 5.08 mm, tất cả ở mép bo |

## Sơ đồ hệ thống

```mermaid
flowchart LR
    PSU[Nguồn tổ ong 12 V] -->|J1| PWR[F1 2.5 A → SS54 → TVS]
    PWR --> V12((+12V))
    MAC[🖥️ Mac] <-->|USB: phím + serial| ESP[ESP32-S3 DevKitC-1]
    ESP <-->|UART · GPIO17/18| DWIN[Màn DWIN 4 inch]
    V12 --> DWIN
    BTN[Nút COLOR / B&W] -->|GPIO6/7| ESP
    ESP -->|GPIO10–13| FET[4 × AO3400A]
    V12 --> LOADS[Đèn nút ×2 · LED khe · đèn đếm ngược]
    LOADS --> FET
```

## Gán chân ESP32-S3

| GPIO | Chân kit (J1) | Tín hiệu | Mạch trên bo |
|:---:|:---:|---|---|
| 17 | 10 | `DWIN_RXD` (ESP TX) | 100 Ω nối tiếp |
| 18 | 11 | `DWIN_TXD` (ESP RX) | Cầu chia 2.7 kΩ / 4.7 kΩ (5 V → ~3.2 V) |
| 6 | 6 | `BTN_COLOR` | Pull-up 4.7 kΩ, 100 Ω, 10 nF, zener 3.3 V |
| 7 | 7 | `BTN_BW` | Như trên |
| 10 | 16 | `LAMP_COLOR` | AO3400A → đèn nút COLOR |
| 11 | 17 | `LAMP_BW` | AO3400A → đèn nút B&W |
| 12 | 18 | `COUNTDOWN_LAMP` | AO3400A → đèn đếm ngược |
| 13 | 19 | `SLOT_LED` | AO3400A → LED khe ra ảnh |

Chân để trống có chủ ý: GPIO0/3/45/46 (strapping), 19/20 (USB native), 43/44 (UART nạp code), 35–37 (PSRAM octal), 38/48 (LED RGB trên kit), GPIO14.

## Đầu nối

| Đầu nối | Vị trí | Loại | Chân (1 → n) |
|---|---|---|---|
| **J4** DWIN | Mép trái, trên | Cắm rút 3.81 mm 4P | `+12V` · `GND` · `TX2` · `RX2` |
| **J7** Nút COLOR | Mép trái, giữa | Cắm rút 3.81 mm 4P | `SW` · `GND` · `L+` · `L−` |
| **J8** Nút B&W | Mép trái, dưới | Cắm rút 3.81 mm 4P | `SW` · `GND` · `L+` · `L−` |
| **J9** LED khe | Mép dưới | Cắm rút 3.81 mm 2P | `+12V` · `−` |
| **J10** Đèn đếm ngược | Mép dưới | Cắm rút 3.81 mm 2P | `+12V` · `−` |
| **J1** 12V IN | Mép dưới, phải | Cắm rút 5.08 mm 2P | `+12V` · `GND` |
| **J2 / J3** Kit ESP32-S3 | Giữa bo | Header cái 2 × 1×22 | Cổng USB của kit quay ra mép phải |

Sơ đồ đấu dây chi tiết cho từng thiết bị: [`docs/wiring_guide.html`](docs/wiring_guide.html) (tải về và mở bằng trình duyệt).

## Các khối mạch

**Nguồn 12 V** — J1 → polyfuse **2.5 A** (F1) → diode **SS54** chống cắm ngược → TVS **SMAJ18A** → tụ 100 µF + 10 µF + 100 nF. Mọi tải 12 V của bo đi qua F1, nên chập dây đèn không làm hỏng bo. LED xanh D2 báo có nguồn.

**Màn DWIN** — DWIN DMG48480T040_01W (480 × 480, UART2 mức TTL). TX của màn ra ~5 V nên đi qua cầu chia 2.7 kΩ / 4.7 kΩ trước khi vào ESP32-S3. Phải gạt công tắc UART2 trên màn sang **TTL**.

**Nút bấm** — Công tắc kéo xuống GND; mỗi kênh có pull-up 4.7 kΩ lên 3V3, điện trở 100 Ω, tụ 10 nF lọc nhiễu và zener BZT52C3V3 bảo vệ chân GPIO khỏi xung từ dây dài.

**Kênh đèn 12 V** — 4 MOSFET **AO3400A** low-side, cổng có 100 Ω nối tiếp và 100 kΩ kéo xuống, nên khi kit chưa chạy mọi đèn đều tắt. Đường +12V rộng 1.0 mm, dây cực âm 0.6–0.8 mm.

**USB** — Cổng USB native của kit nối thẳng ra Mac (bàn phím USB + serial). Cổng UART của kit chỉ dùng để nạp code / debug.

## Hình ảnh

| Mặt trên | Mặt dưới |
|:---:|:---:|
| <img src="docs/Booth-Core-S3_top.png" width="420" alt="Top"> | <img src="docs/Booth-Core-S3_bottom.png" width="420" alt="Bottom"> |
| **Phối cảnh** | **Bản vẽ lắp ráp** (tên linh kiện) |
| <img src="docs/Booth-Core-S3_iso.png" width="420" alt="Isometric"> | <img src="docs/Booth-Core-S3_assembly.png" width="420" alt="Assembly"> |

Sơ đồ nguyên lý: [`docs/Booth-Core-S3_schematic.pdf`](docs/Booth-Core-S3_schematic.pdf)

## Linh kiện & đặt mạch

**BOM:** [`fab/BOM_thegioiic.csv`](fab/BOM_thegioiic.csv) — tên sản phẩm tra trực tiếp trên thegioiic.com, kèm số lượng nên mua cho 5 bo. Linh kiện chính:

| Nhóm | Linh kiện |
|---|---|
| Nguồn | MF-MSMF250/16 (2.5 A), SS54, SMAJ18A, tụ 100 µF/35 V |
| Công suất | 4 × AO3400A (SOT-23) |
| Bảo vệ ngõ vào | 2 × BZT52C3V3 |
| Đầu nối | Terminal cắm rút 15EDGRC 3.81 mm, 2EDGR 5.08 mm, header cái 1×22 |
| Thụ động | Điện trở / tụ 0603, tụ 10 µF 0805 |

**Gerber:** [`fab/Booth-Core-S3_v1.3_gerber.zip`](fab/Booth-Core-S3_v1.3_gerber.zip) — upload lên JLCPCB với thông số:

| Mục | Chọn |
|---|---|
| Layers / kích thước | 2 lớp, 95 × 80 mm |
| Độ dày / đồng | 1.6 mm FR-4, 1 oz |
| Bề mặt | LeadFree HASL (hoặc ENIG) |
| Mask / chữ | Đen / trắng (tuỳ chọn) |
| Mark on PCB | Remove Mark |

Bo tự hàn theo bản vẽ lắp ráp; file toạ độ `fab/Booth-Core-S3-CPL.csv` có sẵn nếu muốn đặt lắp ráp SMT.

## Cấu trúc thư mục

| Đường dẫn | Nội dung |
|---|---|
| `Booth-Core-S3.kicad_pro / _sch / _pcb` | Dự án KiCad 10 |
| `Booth.kicad_sym`, `Booth.pretty/` | Thư viện riêng (logo PARADISO) |
| `fab/` | Gerber, file khoan, CPL, BOM mua hàng |
| `docs/` | Ảnh 3D, bản vẽ lắp ráp, schematic PDF, hướng dẫn đấu dây |
| `tools/` | Script Python tạo schematic/PCB, kiểm tra, sửa dây |
| `output/` | Netlist, báo cáo ERC/DRC, bản `.kicad_pro` dự phòng |
| `PLAN.md` | Plan thiết kế chi tiết — mọi quyết định và lý do |
| `DMG48480T040_01WTC.pdf` | Datasheet màn DWIN |

## Tạo lại từ script

Schematic và vị trí linh kiện được sinh bằng script Python trong `tools/`. Cần **KiCad 10.0** và router [KiCad Routing Tools](https://github.com/drandyhaas/KiCadRoutingTools) v0.24.2 (MIT) cài vào `tools/krt/` (không có trong repo).

```bash
python tools/gen_schematic.py                                   # schematic + expected_nets.json
python tools/check.py                                           # netlist + ERC
"<KiCad>/bin/python.exe" tools/gen_pcb.py                       # đặt linh kiện
tools/krt/.venv/Scripts/python.exe tools/krt/py_router/route.py ...   # đi dây (lệnh đầy đủ: PLAN.md mục 6.1)
"<KiCad>/bin/python.exe" tools/route_rules.py check <bo>.kicad_pcb
"<KiCad>/bin/python.exe" tools/fix_parity.py output/Booth-Core-S3.net <bo> <ra>
```

> [!IMPORTANT]
> Bản PCB trong repo đã được sửa tay sau khi đi dây (PLAN.md mục 6.1–6.3). Nếu đi dây lại bằng router thì phải kiểm tra và sửa lại từ đầu.
