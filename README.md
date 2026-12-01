# Booth-Core-S3

Bo mạch điều khiển cho photobooth không màn hình **Paradise.booth**. Bo mang kit **ESP32-S3-DevKitC-1 (N16R8)**, ESP32 điều khiển màn DWIN, đọc 2 nút COLOR/B&W, bật/tắt đèn trong nút, LED khe ảnh và đèn đếm ngược. Kit giao tiếp với Mac qua USB (bàn phím USB + serial).

Chỉ gồm phần cứng (schematic, PCB, Gerber, BOM). Firmware và phần mềm trên Mac nằm ngoài repo này.

![Mặt trên](docs/Booth-Core-S3_top.png)

## Trạng thái

**v1.3 – đã đặt mạch tại JLCPCB (01/12/2026)**, tag git `v1.3`. 5 bo, 2 lớp FR-4 1.6 mm, đồng 1 oz, mask đen, chữ trắng, LeadFree HASL, 95 × 80 mm.

Kiểm tra trước khi đặt: ERC 0, DRC 0 (mọi mức), đối chiếu schematic ↔ PCB 0 mục lệch, quy tắc dây 0/45/90° (`tools/route_rules.py`).

## Đầu nối (tất cả ở mép bo)

| Đầu nối | Vị trí | Loại | Chân |
|---|---|---|---|
| J4 DWIN | Mép trái, trên | Cắm rút 3.81 mm 4P | 12V · GND · TX2 · RX2 |
| J7 nút COLOR | Mép trái, giữa | Cắm rút 3.81 mm 4P | SW · GND · L+ · L− |
| J8 nút B&W | Mép trái, dưới | Cắm rút 3.81 mm 4P | SW · GND · L+ · L− |
| J9 LED khe | Mép dưới | Cắm rút 3.81 mm 2P | + · − |
| J10 đèn đếm ngược | Mép dưới | Cắm rút 3.81 mm 2P | + · − |
| J1 12V IN | Mép dưới, phải | Cắm rút 5.08 mm 2P | +12V · GND |
| Kit ESP32-S3 | Header cái 2 × 1×22, cách 25.4 mm | Cổng USB ra mép phải | |

Nguồn 12 V đi qua cầu chì tự phục hồi 2.5 A, diode chống ngược SS54 và TVS SMAJ18A. Mỗi kênh đèn (AO3400A low-side) chịu khoảng 1 A. Kit chạy bằng 5 V từ USB của Mac; bo không có rail 5 V.

Gán chân GPIO, chi tiết từng khối và mọi quyết định thiết kế: xem [PLAN.md](PLAN.md).

## Thư mục

| Đường dẫn | Nội dung |
|---|---|
| `Booth-Core-S3.kicad_sch/pcb/pro` | Dự án KiCad 10 |
| `Booth.kicad_sym`, `Booth.pretty/` | Thư viện riêng (logo PARADISO) |
| `fab/` | Gửi nhà mạch: `Booth-Core-S3_v1.3_gerber.zip`, `gerber/`, `Booth-Core-S3-CPL.csv`, `BOM_thegioiic.csv` (mua linh kiện tại thegioiic.com) |
| `docs/` | Schematic PDF, ảnh 3D, bản vẽ lắp ráp có tên linh kiện, `wiring_guide.html` (sơ đồ đấu nối) |
| `tools/` | Script Python tạo schematic/PCB, kiểm tra, sửa dây, đồng bộ |
| `output/` | Netlist và báo cáo ERC/DRC do script sinh ra, bản `.kicad_pro` dự phòng |
| `PLAN.md` | Plan thiết kế – nguồn sự thật của dự án |
| `DMG48480T040_01WTC.pdf` | Datasheet màn DWIN |

## Tạo lại từ script

Cần KiCad 10.0 (`C:\Program Files\KiCad\10.0`). Router [KiCad Routing Tools](https://github.com/drandyhaas/KiCadRoutingTools) v0.24.2 (MIT) cài vào `tools/krt/` với venv riêng – **không có trong repo**.

```
python tools/gen_schematic.py          # schematic + expected_nets.json
python tools/check.py                  # netlist + ERC
"<KiCad>/bin/python.exe" tools/gen_pcb.py                 # đặt linh kiện
tools/krt/.venv/Scripts/python.exe tools/krt/py_router/route.py ...   # đi dây (lệnh đầy đủ trong PLAN.md mục 6.1)
"<KiCad>/bin/python.exe" tools/route_rules.py check <bo>.kicad_pcb
"<KiCad>/bin/python.exe" tools/fix_parity.py output/Booth-Core-S3.net <bo> <ra>
```

Bản PCB trong repo đã sửa tay sau khi đi dây (xem PLAN.md mục 6.1–6.3). Nếu đi dây lại bằng router thì phải kiểm tra và sửa lại từ đầu.
