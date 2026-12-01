# Booth-Core-S3 — Plan thiết kế bo mạch (bản chốt v1.3, 01/12/2026)

> **TRẠNG THÁI: v1.3 ĐÃ ĐẶT MẠCH (01/12/2026, JLCPCB, mã PCB Y5-8768690A: 5 bo, mask đen, 1.6 mm, LeadFree HASL)**. Dư dòng cho đèn: F1 2.5 A, D8 SS54, dây đèn 0.6–0.8 mm, +12V 1.0 mm. Gerber đã gửi: `fab/Booth-Core-S3_v1.3_gerber.zip` (tag git `v1.3`). Mọi thay đổi sau này làm ở bản v1.4. ERC 0, DRC 0, đối chiếu schematic ↔ PCB 0 mục lệch.
>
> Cấu trúc thư mục:
> - `Booth-Core-S3.kicad_*`, `Booth.kicad_sym`, `Booth.pretty/` – dự án KiCad (schematic, PCB, thư viện riêng: UCC27517 cũ, logo).
> - `fab/` – gửi nhà mạch: `Booth-Core-S3_v1.3_gerber.zip` (Gerber + khoan), `Booth-Core-S3-CPL.csv` (toạ độ linh kiện), `BOM_thegioiic.csv` (mua hàng).
> - `docs/` – `Booth-Core-S3_schematic.pdf`, ảnh 3D (`_top`, `_iso`), bản vẽ lắp ráp có tên linh kiện (`_assembly.png`), `wiring_guide.html` (sơ đồ đấu nối, chân terminal, lưu ý lắp).
> - `tools/` – script tạo schematic/PCB, kiểm tra, sửa dây, đồng bộ; `tools/krt/` là router KRT.
> - `output/` – file làm việc của script (netlist, báo cáo ERC/DRC, bản project dự phòng `Booth-Core-S3.good.kicad_pro`).
>

> **v1.3 (30/11/2026):** **bỏ đèn chiếu sáng chính** (J5, Q2, D5, UCC27517 và linh kiện đi kèm; GPIO14 để trống). Đèn đếm ngược chốt **XD10-3 12 V** (đèn báo Ø10 mm có dây, ~20 mA); 2 nút là **nút nhấn nhả có đèn 12 V**; LED khe ảnh **12 V**. Mọi tải (2 nút, đèn nút, LED khe, đèn đếm ngược, DWIN) do ESP32 điều khiển. **Terminal DWIN (J4) chuyển sang mép trái**, cùng J7/J8 thành một cột dọc; J1 12V IN dời sang mép dưới bên phải. (bản sao lưu cũ đã xoá khi chốt v1.3.)
>
> **v1.2c (24/11/2026):** linh kiện chọn theo hàng có ở **thegioiic** (BOM: `fab/BOM_thegioiic.csv`): terminal cắm rút đổi 3.5 → **3.81 mm** (15EDGRC/15EDGK); J1 12V IN và J5 đèn chính dùng **2EDGR/2EDGK 5.08 mm** cắm rút; TVS SMBJ15A → **SMAJ18A**; ESD nút PESD5V0 → **zener BZT52C3V3**; polyfuse bản **24 V**; C1 100 µF/35 V. UCC27517 giữ nguyên (mua nơi khác, đèn chính chưa chốt). Bỏ test point. **v1.2d:** 74LVC1G17 → cầu chia điện trở 2.7k/4.7k.
>
> **v1.2 (24/11/2026):** thu gọn theo xác nhận của người dùng — **ESP đọc 2 nút COLOR/B&W** và gửi lên Mac dạng phím USB (không dùng USB encoder), đồng thời điều khiển đèn trong nút; thanh WS2812 3-2-1 đổi thành **1 đèn 12 V nhấp nháy** theo thời gian đếm ngược (ESP điều khiển, TBD dòng); **bỏ** còi, loa (âm thanh do Mac phát, chưa chốt), công tắc cửa, nút service, I2C, kênh AUX, header GPIO dự phòng và rail 5 V trên bo. Khoảng cách 2 hàng header kit **đã xác nhận 25.4 mm**. Logo PARADISO in silkscreen trắng mặt trên, Ø18 mm. **Mọi đầu nối nằm ở mép bo**, đèn/nút/DWIN dùng terminal cắm rút 3.81 mm; linh kiện xếp **theo từng khối cạnh đầu nối của khối**, không gom dưới kit.
>
> **v1.1 (24/11/2026):** đổi kiến trúc nguồn theo xác nhận của người dùng — tải công suất lấy 12 V thẳng từ tổ ong, bo chỉ đóng/cắt cực âm; bỏ buck 5 V, kit + thanh LED + còi lấy 5 V từ USB của Mac. Chi tiết ở mục 1, 2, 4.1, 4.3, 4.4, 5.

Nguồn gốc: doc "Booth-Core-S3 — Plan thiết kế bo mạch" trên claude.ai. File này là bản chép để làm việc trong thư mục dự án; nếu doc thay đổi thì cập nhật lại file này.

## 1. Phạm vi và quyết định đã chốt

- **MCU:** kit ESP32-S3-DevKitC-1 **N16R8**, cắm lên bo mẹ qua 2 hàng header cái 1×22 chân, không hàn chết.
- **Màn QR:** DWIN **DMG48480T040_01W** (4", 480×480, T5L0, DGUS II), nối UART2 mức TTL.
- **Giao tiếp với máy Mac:** cổng USB native của S3 (GPIO19/20). Bo đóng vai **bàn phím USB** (2 nút COLOR/B&W) và **cổng serial** để Mac ra lệnh (QR cho DWIN, đèn, đếm ngược). **Không dùng bộ USB encoder** (v1.2). Trạng thái thanh toán, in ảnh và link QR do Mac gửi xuống qua USB; bo có cần biết trạng thái thanh toán hay không do bên phần mềm quyết định.
- **Thanh toán không đi qua bo:** máy nhận tiền mặt và Nayax VPOS Touch nối trực tiếp với Mac qua RS232 (đã chạy). Bo **không có** ngõ vào xung, ngõ inhibit hay nguồn cho hai thiết bị này.
- **Âm thanh (v1.2):** loa dự kiến phát từ Mac (chưa chốt phương án); bo không có còi hay mạch âm thanh.
- **Nguồn (v1.3):** tổ ong 12 V của tủ cấp vào J1; mọi tải 12 V của bo (DWIN, đèn nút, LED khe, đèn đếm ngược) đi qua polyfuse 2.5 A (thiết kế dư dòng). Không còn đèn chiếu sáng chính. **Không có buck và rail 5 V trên bo:** kit chạy bằng 5 V của cổng USB nối Mac; chân 5V của kit để trống. 3.3 V lấy từ LDO trên kit.
- **Logo:** PARADISO PHOTOBOOTH (`LOGO_PARADISOAsset.png`) in silkscreen trắng mặt trên, Ø18 mm.
- **PCB:** 2 lớp, FR4 1.6 mm, đồng 1 oz (v1.3: không còn tải vài ampe), **95 × 80 mm** (v1.2, xếp theo khối; giới hạn tối đa 100 × 80), 4 lỗ M3.
- **Phạm vi công việc:** chỉ phần cứng (schematic, layout, Gerber/BOM). Firmware và phần mềm trên Mac nằm ngoài phạm vi.

## 2. Sơ đồ khối

```
        [Tổ ong 12V của tủ]
               │ 12V + GND (J1)
   ┌───────────┴──────────────────────────────── Bo mẹ Booth-Core-S3 v1.3 ─────────┐
   │ Polyfuse 1.1A + diode nối tiếp SS34 + TVS SMAJ18A                              │
   │   └─ 12V ─► DWIN, đèn nút COLOR/B&W, LED khe, đèn đếm ngược XD10-3              │
   │                                                                                │
   │  [ESP32-S3-DevKitC-1] ◄── 5V từ USB của Mac (chỉ nuôi kit)                     │
   │          │  UART1 ── DWIN (RX qua cầu chia 2.7k/4.7k vì DWIN TX = 5 V)          │
   │          │  USB native ────────────► Mac (bàn phím USB + serial)               │
   │          ├─ GPIO ◄── nút COLOR, B&W                                           │
   │          └─ GPIO ──► đèn nút ×2, LED khe, đèn đếm ngược (AO3400A low-side)     │
   └────────────────────────────────────────────────────────────────────────────────┘

   Tiền mặt, Nayax ──── RS232 ──────────────► Mac (không qua bo)
   Loa ◄──────────────────────────────────── Mac (chưa chốt)
```

## 3. Bảng gán chân ESP32-S3-DevKitC-1 (N16R8)

Chân bỏ trống có chủ ý: GPIO0/3/45/46 (strapping), 19/20 (USB native), 43/44 (UART0, cổng nạp), 35/36/37 (PSRAM octal của bản R8), 38/48 (LED RGB trên kit, tùy phiên bản kit).

| GPIO | Tên net | Hướng | Mạch giao tiếp trên bo mẹ |
|---|---|---|---|
| 17 | DWIN_RXD (ESP TX) | Out | Trực tiếp + 100 Ω (DWIN nhận mức cao ≥ 2.5 V, 3.3 V đủ) |
| 18 | DWIN_TXD (ESP RX) | In | Cầu chia R12 2.7 kΩ / R13 4.7 kΩ: 5 V → 3.0–3.2 V (v1.2d) |
| 6 | BTN_COLOR | In | Pull-up 4.7 kΩ, 100 Ω nối tiếp, 10 nF, zener BZT52C3V3 |
| 7 | BTN_BW | In | Như trên |
| 10 | LAMP_COLOR | Out | AO3400A kéo xuống, đèn 12 V trong nút arcade |
| 11 | LAMP_BW | Out | Như trên |
| 12 | COUNTDOWN_LAMP | Out | AO3400A kéo xuống, 1 đèn 12 V nhấp nháy theo thời gian đếm ngược (v1.2, thay WS2812) |
| 13 | SLOT_LED | Out | AO3400A → LED xanh 12 V ở khe ra ảnh |
| 14 | (trống) | – | v1.3 bỏ đèn chiếu sáng chính |

v1.2 đã bỏ: BUZZER (2); DOOR_SW (15); SERVICE_BTN (16); I2C (39/40); AUX_PWM (21); SPARE (4, 5, 8, 9, 41, 42). Các chân này để trống.

## 4. Chi tiết từng khối mạch

### 4.1 Nguồn (v1.1)

- **Ngõ vào 12 V (v1.3):** terminal cắm rút 5.08 mm 2P (2EDGR/2EDGK), mép dưới bên phải. Tổng dòng qua bo chỉ ~1 A (DWIN + đèn nút + LED khe + đèn đếm ngược), không còn dòng hồi của đèn chính.
- **Bảo vệ nhánh 12 V trên bo:** polyfuse **2.5 A** 16 V (1812, MF-MSMF250/16) → diode **SS54** 5 A nối tiếp (chống ngược) → TVS SMAJ18A → tụ 100 µF/35 V + 100 nF. Tải: DWIN 0.14 A, 2 đèn nút 12 V, đèn đếm ngược XD10-3 (~20 mA), LED khe: đèn tín hiệu kim loại 12 V (~20 mA). **Thiết kế dư dòng (v1.3, theo yêu cầu):** mỗi kênh đèn chịu ~1 A (dây cực − 0.6–0.8 mm, AO3400A 5.7 A, terminal 8 A), đường +12V rộng 1.0 mm, tổng qua bo tới ~2.5 A. Tải thực tế chỉ ~0.3 A.
- **Không còn** cầu chì 8 A, P-MOSFET chống ngược, phân nhánh cầu chì riêng và buck 5 V.
- **5 V (v1.1, đã bỏ ở v1.2):** lấy từ chân 5V của kit (nguồn USB của Mac). Dùng cho thanh WS2812, còi, 74AHCT1G125. **Ngân sách 5 V giới hạn bởi cổng USB của Mac** (USB-A thường 500–900 mA): firmware phải giới hạn độ sáng WS2812, tổng 5 V ngoài kit ≤ ~300 mA. Tụ trên rail 5 V giữ ở mức nhỏ (≤ 100 µF) để không gây dòng khởi động lớn khi cắm USB.
- **5 V (v1.2):** không có rail 5 V trên bo. Kit chạy bằng USB của Mac; chân 5V của kit để trống.
- **3.3 V:** dùng chân 3V3 của kit (LDO trên kit), chỉ cho pull-up và IC logic, tổng < 50 mA.
- **Hệ quả:** kit chỉ chạy khi cáp USB nối Mac; khi kit chưa chạy, pull-down giữ mọi MOSFET tắt. DWIN chạy theo tổ ong.

### 4.2 Màn DWIN

- Theo datasheet `DMG48480T040_01WTC.pdf` (trong thư mục này): nguồn 9–36 V (khuyên dùng 12 V/1 A), 135 mA tại 12 V khi đèn nền tối đa; cổng người dùng 8 chân, bước 2.0 mm, gồm nguồn + UART; công tắc gạt chọn UART2 TTL (ON) hay RS232 (OFF); TX mức TTL ra **~5 V** (min 4.78 V); RX nhận mức 1 ≥ 2.5 V; baud mặc định 115200, N81.
- **Bắt buộc:** gạt công tắc UART2 sang **TTL**. Không nối thẳng TX của DWIN vào ESP vì chân ESP32-S3 không chịu 5 V → hạ áp bằng cầu chia 2.7 kΩ/4.7 kΩ (v1.2d, thay 74LVC1G17 vì thegioiic không có).
- **Thứ tự chân đầu 8P** (nhãn in cạnh đầu nối trên ảnh mặt sau): `VCC, VCC, TX4, TX2, RX2, RX4, GND, GND`. Bo mẹ chỉ dùng VCC (12 V), TX2, RX2, GND; TX4/RX4 để trống. **v1.2:** trên bo dùng **terminal cắm rút 3.81 mm 4P** (1 = +12V, 2 = GND, 3 = TX2 của DWIN, 4 = RX2 của DWIN); cáp 4 dây làm riêng, đầu kia là đầu cái 8P 2.0 mm cắm vào màn – khi làm cáp phải xem chân số 1 trên màn thật.

### 4.3 Đèn chiếu sáng chính

- **Đã bỏ ở v1.3** theo yêu cầu khách (không còn J5, MOSFET IRLR7843, driver UCC27517, TVS drain). GPIO14 để trống. Bản sao lưu thiết kế đèn chính đã xoá khi chốt v1.3; nếu cần thêm lại thì thiết kế lại khối này (hàm `block_main_light` vẫn còn trong `tools/gen_schematic.py`, không được gọi).

### 4.4 Đèn đếm ngược và LED khe ra ảnh (v1.2)

- **Đèn đếm ngược (v1.3):** đèn báo **XD10-3 12 V** Ø10 mm có dây sẵn (~20 mA), nhấp nháy theo thời gian đếm ngược. ESP điều khiển (GPIO12, COUNTDOWN_LAMP) qua AO3400A low-side, cực + lấy +12V của bo, terminal cắm rút 3.81 mm 2P (dây đỏ → +, dây đen/xanh → −).
- **LED khe ra ảnh (v1.3):** đèn tín hiệu kim loại (đèn báo LED vỏ kim loại, IP67) bản **12 V DC**, ví dụ dòng của yijiabutton.com, đường kính lắp chọn theo lỗ trên tủ (6–25 mm). Đèn LED có sẵn điện trở, ~10–20 mA, có cực tính: cực + → J9 chân 1 (+), cực − → J9 chân 2 (−). ESP bật/tắt qua AO3400A. Nên chọn bản có dây sẵn hoặc đầu chốt để bắt vào đầu cắm 3.81 mm; tránh bản 12 V AC/DC dùng cầu diode nếu cần sáng ổn định khi PWM.

### 4.5 Nút bấm (v1.2)

Nút arcade Ø60: công tắc vi mạch kéo xuống GND, **ESP đọc trực tiếp** (GPIO6/7) và gửi phím lên Mac qua USB native; đèn 12 V trong nút do ESP bật/tắt (AO3400A). Mỗi nút một terminal cắm rút 3.81 mm 4P (SW, GND, LAMP+, LAMP−). Không dùng USB encoder; không còn công tắc cửa và nút service.

### 4.6 USB tới Mac

Cổng **USB** (native) của kit nối ra Mac qua cáp USB-C có ferrite, đi dây gọn trong tủ. Cổng **UART** của kit chỉ để nạp/debug. Phần này không cần thêm linh kiện trên bo.

## 5. Đầu nối trên bo

| Đầu nối | Loại | Ghi chú |
|---|---|---|
| 12V IN | Terminal cắm rút 5.08 mm 2P | Mép dưới bên phải. 1 = +12V, 2 = GND |
| DWIN | Terminal cắm rút 3.81 mm 4P | **Mép trái, trên cùng** (v1.3). 1 = +12V, 2 = GND, 3 = TX2 DWIN, 4 = RX2 DWIN (từ trên xuống) |
| BTN COLOR / BTN BW | Terminal cắm rút 3.81 mm 4P ×2 | SW, GND, LAMP+ (+12V), LAMP− |
| SLOT LED | Terminal cắm rút 3.81 mm 2P | +12V, SLOT_LED− |
| COUNTDOWN | Terminal cắm rút 3.81 mm 2P | +12V, COUNTDOWN− |
| Kit S3 | 2× header cái 1×22, 2.54 mm | Hai hàng cách nhau **25.4 mm** (đã xác nhận) |

## 6. Quy tắc layout

- Đặt kit sát mép bo, **anten PCB của kit nhô ra ngoài mép** hoặc phía dưới không có đồng (keepout ≥ 15 mm), và tránh đặt sát vỏ tủ kim loại.
- **Mọi đầu nối nằm sát mép bo**, phía cắm dây quay ra ngoài (v1.2).
- **Xếp theo khối:** linh kiện của mỗi khối (nguồn, kênh đèn 12V, ngõ vào nút, DWIN) đặt ngay cạnh đầu nối của khối đó; không gom dưới thân kit (bị che khi cắm kit, khó đo/sửa). Dưới kit chỉ để tụ lọc 3V3 sát chân nguồn của kit.
- **Đầu USB của kit (chân 22) đặt sát mép phải (v1.2b)**: phích USB cắm thẳng ra ngoài bo, cáp đi ra Mac không đè lên linh kiện/terminal nào. Đầu anten (chân 1) quay vào trong; dưới anten là **vùng cấm đồng cả 2 lớp** (không đổ GND, không track/via, ~12 × 25 mm, in chữ "ANTENNA KEEPOUT").
- Chia vùng: phía công suất (12 V, MOSFET) ở một nửa bo, phía logic ở nửa còn lại.
- GND lớp dưới liền mạch, không cắt dưới vùng logic. Cột đầu nối mép trái từ trên xuống: DWIN, nút COLOR, nút B&W (v1.3).
- Mỗi terminal có in silkscreen tên net và cực tính; có LED báo nguồn 12 V.
- Logo PARADISO in silkscreen trắng mặt trên, đặt ở vùng trống.
- Không dùng test point (v1.2c). Mỗi terminal in tên + nhãn từng chân trên silkscreen (v1.2e), số J in kèm tên.

### 6.1 Quy tắc hình học đường mạch (v1.3, bắt buộc)

1. **Chỉ ngang, dọc hoặc chéo đúng 45°:** mỗi đoạn có Δy = 0, Δx = 0, hoặc |Δx| = |Δy| (làm tròn 3 số lẻ).
2. **Không góc 90°, không góc nhọn (< 90°):** góc vuông phải vát bằng 2 lần bẻ 45°, đoạn vát dài ≥ 2 × bề rộng track. Nhánh rẽ khỏi một trục đi vuông góc (chữ T), không tách ra theo góc 45°.
3. **Kiểm tra toán học trước khi xuất:** mọi đoạn chéo phải có |x2 − x1| = |y2 − y1| (3 số lẻ).
4. **Khe hở và song song:** các đường song song cách đều nhau, khe hở tối thiểu 0.2 mm; đi theo kênh ngang/dọc trước khi tách vào pad.
5. **Giữ nguyên net, layer, width** của track có sẵn trừ khi được yêu cầu đổi.

Kiểm tra bằng `tools/route_rules.py check <file>.kicad_pcb` sau mỗi lần đi dây (báo: hướng sai, góc 90°, góc nhọn, góc nhọn ở điểm rẽ nhánh, đoạn vát ngắn). `route_rules.py fix` tự vát các góc 90° có đủ chiều dài. Các chỗ router KRT đi vụn được sửa tay bằng `tools/fix_btn_routes.py`, `tools/fix_short_corners.py`, `tools/fix_12v_tidy.py` – các script này gắn với toạ độ của lần đi dây v1.3, **nếu đi dây lại thì phải kiểm tra và sửa lại từ đầu**.

Đã thử đi dây kiểu chỉ ngang/dọc bằng router tự viết nhưng người dùng thấy kém hơn → **giữ bản đi dây KRT đã sửa góc** (script và bản thử nghiệm đã xoá khi chốt v1.3).

**Bắt buộc sau khi đi dây / tạo lại schematic:** chạy `tools/fix_parity.py output/Booth-Core-S3.net <bo>.kicad_pcb <ra>.kicad_pcb` để PCB khớp schematic (tên net có "/", mã footprint kèm thư viện, trường LCSC/Datasheet, UUID ghép footprint–symbol). Kiểm tra bằng `kicad-cli pcb drc --schematic-parity` (phải 0 mục lệch).

**Cảnh báo:** script pcbnew nào mở bo ở thư mục khác rồi lưu đè lên `Booth-Core-S3.kicad_pcb` sẽ ghi đè `Booth-Core-S3.kicad_pro` bằng thiết lập mặc định (mất netclass Power, `min_resolved_spokes` về 2). Luôn ghi ra `output/` rồi `cp` file `.kicad_pcb`. Bản project đúng lưu ở `output/Booth-Core-S3.good.kicad_pro`.

### 6.2 Silkscreen (v1.3)

Chỉ in: hình kit ESP32 (viền, ô module, cổng USB/UART), logo, tên bo, tên + nhãn chân cạnh terminal, viền linh kiện và dấu cực tính. **Không in tên linh kiện** (C1, R12…) – tra trên bản vẽ lắp ráp `docs/Booth-Core-S3_assembly.png` (tên linh kiện vẫn có trên lớp F.Fab).

### 6.3 Đặt mạch JLCPCB (v1.3 chốt)

Upload `fab/Booth-Core-S3_v1.3_gerber.zip`, chọn: **2 lớp, 95 × 80 mm, FR-4 dày 1.6 mm, đồng ngoài 1 oz**, màu mask tuỳ chọn (silkscreen trắng), bề mặt HASL không chì (hoặc ENIG), lỗ via mặc định. Mục *Mark on PCB* để mặc định **Remove Mark** (JLC không in mã đơn lên bo, miễn phí). Không chọn lắp ráp (tự hàn theo `docs/Booth-Core-S3_assembly.png`, linh kiện theo `fab/BOM_thegioiic.csv`).

Kiểm tra trước khi xuất (01/12/2026): ERC 0, DRC mọi mức 0, đối chiếu schematic ↔ PCB 0, dây nhỏ nhất 0.25 mm, via 0.6/0.3 mm, vòng đồng ≥ 0.15 mm, chữ silkscreen ≥ 1.0 mm / nét 0.18 mm, nét vẽ silk ≥ 0.16 mm, cực tính D1/D2/D8/D40/D42/C1 và chân Q5–Q8 đã soát. Nguồn tủ 15–20 A: mọi tải 12 V của bo đi qua F1 2.5 A nên chập dây đèn không làm hỏng bo.

## 7. Phần mềm (ngoài phạm vi bo)

Bo chỉ cung cấp phần cứng và bảng gán chân ở mục 3 cho bên làm phần mềm. Thanh toán, trạng thái in và link QR do Mac xử lý rồi gửi xuống bo qua USB; ESP gửi nút bấm lên Mac dạng phím USB.

## 8. Việc cần xác nhận trước khi vẽ schematic

1. **Đèn chiếu sáng chính:** ~~đã bỏ ở v1.3~~.
2. **Đèn đếm ngược:** đã chốt XD10-3 12 V (v1.3).
3. **Đèn trong nút bấm:** đã chốt nút nhấn nhả có đèn 12 V (v1.3); mạch đèn thiết kế dư ~1 A/kênh nên không cần số dòng cụ thể.
4. **Đèn xanh khe ra ảnh:** đã chốt đèn tín hiệu kim loại 12 V DC (~20 mA) (v1.3).
5. **Thứ tự chân cổng 8P của DWIN:** đối chiếu với màn thật (chân số 1) khi làm cáp 4 dây.
6. **Tiền mặt và Nayax lấy nguồn từ đâu:** để chốt công suất nguồn tủ.
7. **Phần phụ — đã chốt v1.2:** bỏ công tắc cửa, nút service, còi, I2C, kênh AUX, header dự phòng.
8. **Loa:** dự kiến phát từ Mac, chưa chốt phương án.

## 9. Lộ trình

| Bước | Nội dung | Kết quả |
|---|---|---|
| 1 | Trả lời mục 8, chốt BOM | BOM v1 |
| 2 | Schematic KiCad (Booth-Core-S3.kicad_sch) theo từng khối ở mục 4 | Schematic + ERC sạch |
| 3 | Layout 2 lớp, DRC theo luật JLCPCB | Gerber + BOM/CPL |
| 4 | Đặt mạch + hàn SMT một phần ở JLCPCB/PCBWay | 5 bo |
| 5 | Bring-up: nguồn → kit → DWIN → nút bấm → MOSFET/đèn (chính, nút, khe, đếm ngược) → USB | Checklist test |
| 6 | Bàn giao bo + bảng gán chân cho bên phần mềm | Bo đã test từng ngõ |
