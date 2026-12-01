# Booth-Core-S3 — hướng dẫn cho Claude Code

Dự án: bo mạch điều khiển cho booth chụp ảnh không màn hình (Paradise.booth). **Chỉ làm phần cứng**: schematic, layout, Gerber/BOM. Không viết firmware.

## Đọc trước khi làm
- `PLAN.md` — plan đã chốt v1: phạm vi, gán chân GPIO, từng khối mạch, đầu nối, quy tắc layout. Đây là nguồn sự thật; nếu cần đổi quyết định thì hỏi người dùng trước và cập nhật `PLAN.md`.
- `DMG48480T040_01WTC.pdf` — datasheet màn DWIN.

## Công cụ
- KiCad **10.0** trên Windows: `C:\Program Files\KiCad\10.0\bin\kicad-cli.exe`.
- MCP `kicad` (kicad-mcp-pro), cấu hình trong `.mcp.json`. Dùng nó để đọc/ghi schematic, chạy ERC/DRC, visual QA và xuất file.
- Bật IPC trong KiCad (Preferences → Plugins → Enable IPC API Server) và mở dự án khi cần chỉnh trực tiếp.

## Quy ước
- Ngôn ngữ trao đổi: tiếng Việt.
- Tên net theo bảng ở mục 3 của `PLAN.md` (DWIN_RXD, BTN_COLOR, MAIN_LIGHT_PWM, …).
- Linh kiện ưu tiên có sẵn ở LCSC/JLCPCB (Basic/Extended), ghi mã LCSC vào field `LCSC`.
- Sau mỗi khối mạch: chạy ERC, sửa sạch lỗi rồi mới sang khối tiếp theo.
- Các mục ở phần 8 của `PLAN.md` chưa được xác nhận: dùng giá trị mặc định trong plan và đánh dấu bằng text note "TBD" trên schematic.
