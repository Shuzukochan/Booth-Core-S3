/*
 * Booth-Core-S3 v1.3 — Chạm toàn màn DWIN để đổi logo trắng <-> đen
 *
 * Không cần cấu hình cảm ứng trong DGUS: ESP32 đọc biến hệ thống 0x0016
 * (trạng thái touch panel) theo T5L DGUSII Application Guide:
 *   D7 = 0x5A khi có dữ liệu mới, D6 = trạng thái (0x01 = vừa chạm),
 *   D5:D4 = X, D3:D2 = Y. Ghi 0x0000 vào 0x0016 để xoá cờ.
 * Đổi trang bằng 0x0084: 5A A5 07 82 00 84 5A 01 00 <trang>.
 *
 * Trang 0 = logo nền trắng, trang 1 = logo nền đen (32.ICL đã nạp).
 * Arduino IDE: ESP32S3 Dev Module. Log ở 115200.
 */

#include <Arduino.h>

constexpr int PIN_DWIN_TX = 17;  // ESP TX -> R8 -> J4.4 (RX2 DWIN)
constexpr int PIN_DWIN_RX = 18;  // ESP RX <- R12/R13 <- J4.3 (TX2 DWIN)
constexpr int LAMP_PINS[] = {10, 11, 12, 13};
constexpr uint32_t POLL_MS = 30;

HardwareSerial DwinSerial(1);
uint8_t currentPage = 0;

void dwinWrite(uint16_t vp, const uint8_t* data, uint8_t len) {
  uint8_t hdr[6] = {0x5A, 0xA5, (uint8_t)(len + 3), 0x82, (uint8_t)(vp >> 8), (uint8_t)vp};
  DwinSerial.write(hdr, sizeof(hdr));
  DwinSerial.write(data, len);
}

// Đọc khung trả lời, bỏ qua ACK "OK" của lệnh ghi. Trả số byte dữ liệu sau địa chỉ VP.
int dwinRead(uint16_t vp, uint8_t words, uint8_t* out, uint32_t timeoutMs = 60) {
  while (DwinSerial.available()) DwinSerial.read();
  uint8_t cmd[7] = {0x5A, 0xA5, 0x04, 0x83, (uint8_t)(vp >> 8), (uint8_t)vp, words};
  DwinSerial.write(cmd, sizeof(cmd));

  uint8_t buf[64];
  size_t n = 0;
  uint32_t t0 = millis();
  while (millis() - t0 < timeoutMs) {
    while (DwinSerial.available() && n < sizeof(buf)) buf[n++] = DwinSerial.read();
    for (size_t i = 0; i + 3 <= n; i++) {
      if (buf[i] != 0x5A || buf[i + 1] != 0xA5) continue;
      size_t len = buf[i + 2];
      if (i + 3 + len > n) break;
      const uint8_t* f = buf + i + 3;
      if (f[0] == 0x83 && ((f[1] << 8) | f[2]) == vp) {
        int dlen = min((int)f[3] * 2, (int)len - 4);
        memcpy(out, f + 4, dlen);
        return dlen;
      }
    }
    delay(1);
  }
  return -1;
}

void setPage(uint8_t page) {
  const uint8_t d[4] = {0x5A, 0x01, 0x00, page};
  dwinWrite(0x0084, d, sizeof(d));
  currentPage = page;
  Serial.printf("Đổi sang trang %u (%s)\n", page, page ? "logo đen" : "logo trắng");
}

void setup() {
  for (int p : LAMP_PINS) {
    pinMode(p, OUTPUT);
    digitalWrite(p, LOW);
  }
  Serial.begin(115200);
  DwinSerial.begin(115200, SERIAL_8N1, PIN_DWIN_RX, PIN_DWIN_TX);
  delay(1500);  // chờ màn khởi động
  setPage(0);
  const uint8_t clr[2] = {0, 0};
  dwinWrite(0x0016, clr, 2);
  Serial.println("Chạm vào màn để đổi logo trắng/đen.");
}

void loop() {
  static uint32_t last = 0;
  if (millis() - last < POLL_MS) return;
  last = millis();

  uint8_t d[6];
  if (dwinRead(0x0016, 3, d) < 6) return;
  if (d[0] != 0x5A) return;  // chưa có dữ liệu cảm ứng mới

  uint8_t status = d[1];
  uint16_t x = (d[2] << 8) | d[3];
  uint16_t y = (d[4] << 8) | d[5];

  const uint8_t clr[2] = {0, 0};
  dwinWrite(0x0016, clr, 2);  // xoá cờ cập nhật

  if (status == 0x01) {  // vừa chạm xuống
    Serial.printf("Chạm tại (%u, %u)\n", x, y);
    setPage(currentPage ? 0 : 1);
  }
}
