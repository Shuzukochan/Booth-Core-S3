# Đưa logo Paradiso lên màn DWIN qua ESP32 (không cần thẻ SD)

`images/` chứa 2 ảnh 480×480:
- `00_logo_trang.jpg`: nền trắng, logo đen
- `01_logo_den.jpg`: nền đen, logo trắng

## 1. Đóng gói ảnh thành 32.ICL (DGUS ICL Generator, Windows)
Màn T5L không đọc JPG trực tiếp mà cần file `.ICL` do công cụ của DWIN tạo.
1. Cài DGUS Tool (bản V7.6 trở lên, tải từ dwin.com.cn, mục Download).
2. Mở **ICL 批量生成工具** (ICL Generator), chọn thư mục `images`, CPU **T5L1**, JPEG quality 75, bấm 生成 ICL, rồi đổi tên file xuất ra thành `32.ICL`.
   Ảnh thứ N trong file ICL là nền của trang N (trang 0 là trang khởi động).

## 2. Nạp sketch cầu nối
`firmware/DWIN_Bridge/DWIN_Bridge.ino`: board ESP32S3 Dev Module, **USB CDC On Boot = Enabled**,
cắm vào cổng USB của kit. Đóng Serial Monitor trước khi chạy script.

## 3. Nạp ICL vào màn
```
uv run --with pyserial python tools/dwin_upload.py COM5 --check
uv run --with pyserial python tools/dwin_upload.py COM5 32.ICL --page 0
```
- `--check` chỉ đọc version, dùng để thử kết nối.
- Khoảng 13 giây cho mỗi khối 32 KB. 32.ICL (2 logo, 48 KB) mất 2 khối, khoảng 26 giây.
- Ghi vào ID 32 sẽ **thay toàn bộ ảnh nền đang có trong màn**, kể cả giao diện demo của nhà sản xuất.
