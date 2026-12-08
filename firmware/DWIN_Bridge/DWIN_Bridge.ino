/*
 * Booth-Core-S3 v1.3 — Cầu nối USB <-> UART2 màn DWIN
 *
 * ESP32 chỉ chuyển dữ liệu 2 chiều: máy tính (USB) <-> màn DWIN (J4).
 * Dùng cùng script tools/dwin_upload.py để nạp ảnh (ICL) vào màn
 * mà không cần thẻ SD.
 *
 * Arduino IDE: Board "ESP32S3 Dev Module", USB CDC On Boot = Enabled
 * (cắm cáp vào cổng USB của kit). Không mở Serial Monitor khi chạy script.
 */

#include <Arduino.h>

constexpr int PIN_DWIN_TX = 17;  // ESP TX -> R8 -> J4.4 (RX2 DWIN)
constexpr int PIN_DWIN_RX = 18;  // ESP RX <- R12/R13 <- J4.3 (TX2 DWIN)
constexpr uint32_t DWIN_BAUD = 115200;

// Tắt 4 kênh đèn trong lúc nạp
constexpr int LAMP_PINS[] = {10, 11, 12, 13};

HardwareSerial DwinSerial(1);

void setup() {
  for (int p : LAMP_PINS) {
    pinMode(p, OUTPUT);
    digitalWrite(p, LOW);
  }
  Serial.setRxBufferSize(4096);
  Serial.begin(115200);
  DwinSerial.setRxBufferSize(4096);
  DwinSerial.begin(DWIN_BAUD, SERIAL_8N1, PIN_DWIN_RX, PIN_DWIN_TX);
}

// Đổi baud phía màn: máy tính gửi "~BAUD=9600\n" (dùng để dò baud của màn)
static bool handleBaudCmd(const uint8_t* buf, size_t n) {
  if (n < 7 || memcmp(buf, "~BAUD=", 6) != 0) return false;
  uint32_t b = strtoul((const char*)buf + 6, nullptr, 10);
  if (b >= 1200 && b <= 921600) {
    DwinSerial.updateBaudRate(b);
    while (DwinSerial.available()) DwinSerial.read();
  }
  return true;
}

void loop() {
  uint8_t buf[257];

  size_t n = Serial.available();
  if (n) {
    n = Serial.read(buf, min(n, sizeof(buf) - 1));
    buf[n] = 0;
    if (!handleBaudCmd(buf, n)) DwinSerial.write(buf, n);
  }

  n = DwinSerial.available();
  if (n) {
    n = DwinSerial.read(buf, min(n, sizeof(buf)));
    Serial.write(buf, n);
  }
}
