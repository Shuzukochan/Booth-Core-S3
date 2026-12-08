# Đưa logo Paradiso lên màn DWIN qua ESP32 (không cần thẻ SD)

`images/` chứa 2 ảnh 480×480:
- `00_logo_trang.jpg`: nền trắng, logo đen
- `01_logo_den.jpg`: nền đen, logo trắng

## 1. Đóng gói ảnh thành 32.ICL (DGUS ICL Generator, Windows)
Màn T5L không đọc JPG trực tiếp mà cần file `.ICL` do công cụ của DWIN tạo.
1. Cài DGUS Tool (bản V7.6 trở lên, tải từ dwin.com.cn, mục Download).
2. Mở **ICL Generator**, chọn ảnh, giữ quality 90 trở xuống, rồi xuất thành `32.ICL`.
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
- Khoảng 7 giây cho mỗi khối 32 KB. Logo khoảng 40 KB nên mất 2 khối, chưa tới 20 giây.
- Ghi vào ID 32 sẽ **thay toàn bộ ảnh nền đang có trong màn**, kể cả giao diện demo của nhà sản xuất.
