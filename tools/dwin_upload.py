"""Nạp file DWIN_SET (ICL/BIN) vào màn DWIN T5L qua UART, không cần thẻ SD.

Đi qua ESP32 đang chạy firmware/DWIN_Bridge (USB <-> UART2 J4).
Giao thức theo T5L DGUSII Application Development Guide V2.9, biến hệ thống 0x00AA,
chế độ 0x02 (ghi khối 32 KB vào SPI NOR Flash):
  1. Ghi 32 KB dữ liệu vào RAM biến 0x8000..0xBFFF, mỗi lệnh 0x82 chở 240 byte.
  2. 5A A5 0F 82 00 AA 5A 02 <khối 32KB> 80 00 00 14 00 00 00 00
  3. Đọc lại 0x00AA cho tới khi byte đầu khác 0x5A (đã ghi xong).
Vị trí khối = ID file * 8 (mỗi ID chiếm 256 KB = 8 khối 32 KB).

Cách dùng:
  uv run --with pyserial python tools/dwin_upload.py COM5 32.ICL
  uv run --with pyserial python tools/dwin_upload.py COM5 DWIN_SET/32.ICL DWIN_SET/13TouchFile.bin --page 0
  uv run --with pyserial python tools/dwin_upload.py COM5 --check      # chỉ đọc version để thử kết nối
"""

import argparse
import os
import re
import sys
import time

import serial

RAM_BASE = 0x8000          # vùng RAM tạm (word address), 32 KB = 0x4000 word
BLOCK = 32 * 1024
CHUNK = 240                # byte dữ liệu mỗi lệnh 0x82


def crc16_modbus(data: bytes) -> bytes:
    crc = 0xFFFF
    for b in data:
        crc ^= b
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 1 else crc >> 1
    return bytes([crc & 0xFF, crc >> 8])


class Dwin:
    def __init__(self, port: str, baud: int, use_crc: bool):
        s = serial.Serial()
        s.port = port
        s.baudrate = baud
        s.timeout = 0.05
        s.dtr = False   # tránh reset ESP32 khi mở cổng
        s.rts = False
        s.open()
        self.s = s
        self.crc = use_crc
        time.sleep(1.5)   # phòng trường hợp ESP32 vừa khởi động lại
        s.reset_input_buffer()

    def frame(self, payload: bytes) -> bytes:
        if self.crc:
            payload += crc16_modbus(payload)
        return bytes([0x5A, 0xA5, len(payload)]) + payload

    def read_frame(self, timeout: float = 1.0) -> bytes | None:
        """Trả về phần sau byte độ dài (lệnh + dữ liệu), bỏ CRC nếu có."""
        end = time.time() + timeout
        buf = b""
        while time.time() < end:
            buf += self.s.read(64)
            i = buf.find(b"\x5A\xA5")
            if i >= 0 and len(buf) >= i + 3:
                n = buf[i + 2]
                if len(buf) >= i + 3 + n:
                    body = buf[i + 3:i + 3 + n]
                    return body[:-2] if self.crc else body
        return None

    def write_vp(self, addr: int, data: bytes, retries: int = 3) -> None:
        pkt = self.frame(bytes([0x82, addr >> 8, addr & 0xFF]) + data)
        for _ in range(retries):
            self.s.reset_input_buffer()
            self.s.write(pkt)
            r = self.read_frame(1.0)
            if r is not None and r[:3] == b"\x82\x4F\x4B":
                return
        raise RuntimeError(f"Màn không trả 'OK' khi ghi VP 0x{addr:04X}")

    def read_vp(self, addr: int, words: int) -> bytes:
        self.s.reset_input_buffer()
        self.s.write(self.frame(bytes([0x83, addr >> 8, addr & 0xFF, words])))
        r = self.read_frame(1.0)
        if r is None or r[0] != 0x83:
            raise RuntimeError(f"Không đọc được VP 0x{addr:04X} (phản hồi: {r!r})")
        return r[4:4 + words * 2]

    def write_block(self, block_no: int, data: bytes) -> None:
        data = data.ljust(BLOCK, b"\x00")
        for k in range(0, BLOCK, CHUNK):
            self.write_vp(RAM_BASE + k // 2, data[k:k + CHUNK])
        cmd = bytes([0x5A, 0x02, block_no >> 8, block_no & 0xFF,
                     RAM_BASE >> 8, RAM_BASE & 0xFF, 0x00, 0x14, 0, 0, 0, 0])
        self.write_vp(0x00AA, cmd)
        t0 = time.time()
        while True:
            st = self.read_vp(0x00AA, 1)
            if st[0] != 0x5A:
                return
            if time.time() - t0 > 5:
                raise RuntimeError(f"Ghi khối 0x{block_no:04X} quá lâu")
            time.sleep(0.05)

    def reset(self) -> None:
        self.s.write(self.frame(bytes.fromhex("820004 55AA5AA5")))
        time.sleep(2.5)
        self.s.reset_input_buffer()

    def set_page(self, page: int) -> None:
        self.write_vp(0x0084, bytes([0x5A, 0x01, page >> 8, page & 0xFF]))


def file_id(path: str) -> int:
    m = re.match(r"(\d+)", os.path.basename(path))
    if not m:
        raise SystemExit(f"Tên file phải bắt đầu bằng ID (vd 32.ICL): {path}")
    return int(m.group(1))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    ap =argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("port", help="cổng COM của ESP32 (vd COM5)")
    ap.add_argument("files", nargs="*", help="file trong DWIN_SET, tên bắt đầu bằng ID")
    ap.add_argument("--baud", type=int, default=115200)
    ap.add_argument("--crc", action="store_true", help="bật nếu màn cấu hình CRC trong T5L_CFG")
    ap.add_argument("--page", type=int, help="chuyển tới trang này sau khi nạp")
    ap.add_argument("--check", action="store_true", help="chỉ đọc version để thử kết nối")
    a = ap.parse_args()

    d = Dwin(a.port, a.baud, a.crc)
    ver = d.read_vp(0x000F, 1)
    print(f"Kết nối OK - GUI ver {ver[0]:02X}, OS ver {ver[1]:02X}")
    if a.check:
        return

    for f in a.files:
        data = open(f, "rb").read()
        fid = file_id(f)
        first = fid * 8
        nblk = (len(data) + BLOCK - 1) // BLOCK
        print(f"{os.path.basename(f)}: {len(data)} byte -> ID {fid}, khối 0x{first:04X}..0x{first + nblk - 1:04X}")
        t0 = time.time()
        for i in range(nblk):
            d.write_block(first + i, data[i * BLOCK:(i + 1) * BLOCK])
            print(f"  khối {i + 1}/{nblk} xong ({time.time() - t0:.0f}s)", flush=True)

    if a.files:
        print("Khởi động lại màn...")
        d.reset()
    if a.page is not None:
        d.set_page(a.page)
        print(f"Đã chuyển sang trang {a.page}")
    print("Hoàn tất.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, serial.SerialException) as e:
        sys.exit(f"LỖI: {e}")
