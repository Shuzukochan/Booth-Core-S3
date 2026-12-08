/*
 * Booth-Core-S3 v1.3 — Hardware Bring-up & Test Sketch
 * MCU: ESP32-S3-DevKitC-1 (N16R8)
 *
 * Mở Serial Monitor ở 115200 baud để điều khiển & xem log.
 * Để test gửi phím USB HID qua cổng USB native: đổi ENABLE_USB_HID thành 1
 * và chọn Tools -> USB Mode -> "USB-OTG (TinyUSB)".
 */

#include <Arduino.h>

#define ENABLE_USB_HID 0  // Đổi thành 1 để test gửi phím USB ('1' = COLOR, '2' = B&W)

#if ENABLE_USB_HID
  #include "USB.h"
  #include "USBHIDKeyboard.h"
  USBHIDKeyboard Keyboard;
#endif

// ==================== BẢNG CHÂN BOOTH-CORE-S3 v1.3 ====================
constexpr int PIN_DWIN_TX        = 17;  // ESP TX -> R8 100R -> J4.4 (RX2 DWIN)
constexpr int PIN_DWIN_RX        = 18;  // ESP RX <- R12/R13 <- J4.3 (TX2 DWIN)

constexpr int PIN_BTN_COLOR      = 6;   // J7.1 SW (LOW khi nhấn, đã có pull-up 4.7k ngoài)
constexpr int PIN_BTN_BW         = 7;   // J8.1 SW (LOW khi nhấn, đã có pull-up 4.7k ngoài)

constexpr int PIN_LAMP_COLOR     = 10;  // Q5 AO3400A -> J7.4 L- (HIGH = bật)
constexpr int PIN_LAMP_BW        = 11;  // Q6 AO3400A -> J8.4 L- (HIGH = bật)
constexpr int PIN_LAMP_COUNTDOWN = 12;  // Q8 AO3400A -> J10.2 - (HIGH = bật, hỗ trợ PWM)
constexpr int PIN_LAMP_SLOT      = 13;  // Q7 AO3400A -> J9.2  - (HIGH = bật)

constexpr uint32_t DWIN_BAUD     = 115200;
constexpr uint32_t DEBOUNCE_MS   = 30;

HardwareSerial DwinSerial(1);

// Trạng thái 4 kênh đèn
bool lampColorState     = false;
bool lampBwState        = false;
bool lampCountdownState = false;
bool lampSlotState      = false;

struct ButtonState {
  int pin;
  const char* name;
  bool lastRaw;
  bool stable;
  uint32_t lastChangeMs;
};

ButtonState btnColor = {PIN_BTN_COLOR, "COLOR (J7)", HIGH, HIGH, 0};
ButtonState btnBw    = {PIN_BTN_BW,    "B&W   (J8)", HIGH, HIGH, 0};

// ==================== ĐIỀU KHIỂN ĐÈN 12V ====================
void setLampColor(bool on) {
  lampColorState = on;
  digitalWrite(PIN_LAMP_COLOR, on ? HIGH : LOW);
}

void setLampBw(bool on) {
  lampBwState = on;
  digitalWrite(PIN_LAMP_BW, on ? HIGH : LOW);
}

void setLampCountdown(bool on) {
  lampCountdownState = on;
  analogWrite(PIN_LAMP_COUNTDOWN, on ? 255 : 0);
}

void setLampSlot(bool on) {
  lampSlotState = on;
  digitalWrite(PIN_LAMP_SLOT, on ? HIGH : LOW);
}

void setAllLamps(bool on) {
  setLampColor(on);
  setLampBw(on);
  setLampCountdown(on);
  setLampSlot(on);
}

// ==================== TEST MÀN HÌNH DWIN ====================
void sendDwinFrame(const uint8_t* frame, size_t len, const char* label) {
  Serial.printf("[DWIN TX] %s: ", label);
  for (size_t i = 0; i < len; i++) {
    Serial.printf("%02X ", frame[i]);
  }
  Serial.println();
  DwinSerial.write(frame, len);
  DwinSerial.flush();
}

void dumpDwinRx(uint32_t waitMs) {
  uint32_t t0 = millis();
  bool gotData = false;
  while (millis() - t0 < waitMs) {
    while (DwinSerial.available()) {
      if (!gotData) {
        Serial.print("[DWIN RX] ");
        gotData = true;
      }
      Serial.printf("%02X ", DwinSerial.read());
    }
    delay(2);
  }
  if (gotData) {
    Serial.println();
  } else {
    Serial.println("[DWIN RX] Không có phản hồi (kiểm tra nguồn 12V, công tắc UART2=TTL, dây TX2/RX2)");
  }
}

void testDwin() {
  Serial.println("\n--- BẮT ĐẦU TEST DWIN (115200 8N1) ---");
  while (DwinSerial.available()) DwinSerial.read();  // Xóa buffer cũ

  // 1. Đọc phiên bản GUI/OS (VP 0x000F, đọc 1 word)
  // Phản hồi chuẩn: 5A A5 06 83 00 0F 01 <GUI_VER> <OS_VER>
  const uint8_t cmdReadVer[] = {0x5A, 0xA5, 0x04, 0x83, 0x00, 0x0F, 0x01};
  sendDwinFrame(cmdReadVer, sizeof(cmdReadVer), "Read Version (0x000F)");
  dumpDwinRx(300);

  // 2. Test chỉnh độ sáng đèn nền (VP 0x0082): giảm xuống 20% rồi tăng lại 100%
  const uint8_t cmdDim20[]   = {0x5A, 0xA5, 0x05, 0x82, 0x00, 0x82, 0x14, 0x14};
  const uint8_t cmdFull100[] = {0x5A, 0xA5, 0x05, 0x82, 0x00, 0x82, 0x64, 0x64};

  sendDwinFrame(cmdDim20, sizeof(cmdDim20), "Backlight 20%");
  dumpDwinRx(200);
  delay(800);

  sendDwinFrame(cmdFull100, sizeof(cmdFull100), "Backlight 100%");
  dumpDwinRx(200);
  Serial.println("--- KẾT THÚC TEST DWIN ---\n");
}

// ==================== TEST CHUỖI 4 KÊNH MOSFET ====================
void runAutoLampSequence() {
  Serial.println("\n--- CHẠY TEST TỰ ĐỘNG 4 KÊNH ĐÈN 12V ---");
  setAllLamps(false);

  Serial.println("1/4: Đèn nút COLOR (GPIO10 / J7) -> BẬT");
  setLampColor(true);  delay(700); setLampColor(false); delay(200);

  Serial.println("2/4: Đèn nút B&W   (GPIO11 / J8) -> BẬT");
  setLampBw(true);     delay(700); setLampBw(false);    delay(200);

  Serial.println("3/4: Đèn khe ảnh   (GPIO13 / J9) -> BẬT");
  setLampSlot(true);   delay(700); setLampSlot(false);  delay(200);

  Serial.println("4/4: Đèn đếm ngược (GPIO12 / J10) -> Nhấp nháy 3-2-1");
  for (int i = 3; i >= 1; i--) {
    Serial.printf("     Đếm ngược: %d...\n", i);
    setLampCountdown(true);  delay(250);
    setLampCountdown(false); delay(450);
  }

  Serial.println("     Test PWM mờ/sáng đèn đếm ngược (GPIO12)...");
  for (int d = 0; d <= 255; d += 5) {
    analogWrite(PIN_LAMP_COUNTDOWN, d);
    delay(15);
  }
  for (int d = 255; d >= 0; d -= 5) {
    analogWrite(PIN_LAMP_COUNTDOWN, d);
    delay(15);
  }
  setLampCountdown(false);
  Serial.println("--- HOÀN TẤT TEST ĐÈN ---\n");
}

// ==================== ĐỌC NÚT BẤM & IN MENU ====================
void checkButton(ButtonState& btn, void (*setLampFn)(bool), char hidKey) {
  bool raw = digitalRead(btn.pin);
  if (raw != btn.lastRaw) {
    btn.lastRaw = raw;
    btn.lastChangeMs = millis();
  }
  if ((millis() - btn.lastChangeMs) >= DEBOUNCE_MS && raw != btn.stable) {
    btn.stable = raw;
    bool pressed = (btn.stable == LOW);
    Serial.printf("[BTN] %s (GPIO%d): %s\n", btn.name, btn.pin, pressed ? "NHẤN (LOW)" : "NHẢ (HIGH)");

    // Nhấn nút -> sáng đèn tương ứng để test nhanh cả công tắc + MOSFET
    setLampFn(pressed);

#if ENABLE_USB_HID
    if (pressed) {
      Keyboard.write(hidKey);
      Serial.printf("[USB HID] Đã gửi phím '%c'\n", hidKey);
    }
#endif
  }
}

void printStatus() {
  Serial.println("\n--- TRẠNG THÁI HIỆN TẠI ---");
  Serial.printf("Nút COLOR (GPIO6)  : %s\n", digitalRead(PIN_BTN_COLOR) == LOW ? "ĐANG NHẤN (LOW)" : "NHẢ (HIGH)");
  Serial.printf("Nút B&W   (GPIO7)  : %s\n", digitalRead(PIN_BTN_BW)    == LOW ? "ĐANG NHẤN (LOW)" : "NHẢ (HIGH)");
  Serial.printf("Đèn COLOR (GPIO10) : %s\n", lampColorState     ? "ON" : "OFF");
  Serial.printf("Đèn B&W   (GPIO11) : %s\n", lampBwState        ? "ON" : "OFF");
  Serial.printf("Đèn COUNT (GPIO12) : %s\n", lampCountdownState ? "ON" : "OFF");
  Serial.printf("Đèn SLOT  (GPIO13) : %s\n", lampSlotState      ? "ON" : "OFF");
  Serial.println("---------------------------\n");
}

void printMenu() {
  Serial.println("\n================ BOOTH-CORE-S3 v1.3 TEST ================");
  Serial.println("Gửi ký tự qua Serial Monitor (115200 baud):");
  Serial.println("  [1] Bật/tắt đèn nút COLOR     (GPIO10 / J7)");
  Serial.println("  [2] Bật/tắt đèn nút B&W       (GPIO11 / J8)");
  Serial.println("  [3] Bật/tắt đèn đếm ngược     (GPIO12 / J10)");
  Serial.println("  [4] Bật/tắt đèn khe ra ảnh    (GPIO13 / J9)");
  Serial.println("  [a] Chạy chuỗi test tự động cả 4 kênh + PWM");
  Serial.println("  [f] Bật TẤT CẢ 4 đèn  |  [0] Tắt TẤT CẢ 4 đèn");
  Serial.println("  [d] Test màn hình DWIN (đọc version + nháy đèn nền)");
  Serial.println("  [s] Xem trạng thái nút bấm & đèn");
  Serial.println("  [h] Hiện lại menu");
  Serial.println("* Nhấn trực tiếp nút COLOR / B&W để test đọc nút + đèn nút.");
  Serial.println("=========================================================\n");
}

void handleSerialCommand(char c) {
  switch (c) {
    case '1': setLampColor(!lampColorState);         Serial.printf("Đèn COLOR: %s\n", lampColorState ? "ON" : "OFF"); break;
    case '2': setLampBw(!lampBwState);               Serial.printf("Đèn B&W: %s\n", lampBwState ? "ON" : "OFF"); break;
    case '3': setLampCountdown(!lampCountdownState); Serial.printf("Đèn COUNTDOWN: %s\n", lampCountdownState ? "ON" : "OFF"); break;
    case '4': setLampSlot(!lampSlotState);           Serial.printf("Đèn SLOT: %s\n", lampSlotState ? "ON" : "OFF"); break;
    case 'a': case 'A': runAutoLampSequence(); break;
    case 'f': case 'F': setAllLamps(true);  Serial.println("Đã BẬT tất cả 4 đèn."); break;
    case '0':           setAllLamps(false); Serial.println("Đã TẮT tất cả 4 đèn."); break;
    case 'd': case 'D': testDwin(); break;
    case 's': case 'S': printStatus(); break;
    case 'h': case 'H': printMenu(); break;
    default: break;
  }
}

void setup() {
  // Dùng INPUT (không bật pull-up nội) để kiểm tra luôn điện trở pull-up 4.7k (R40/R42) trên bo
  pinMode(PIN_BTN_COLOR, INPUT);
  pinMode(PIN_BTN_BW, INPUT);

  pinMode(PIN_LAMP_COLOR, OUTPUT);
  pinMode(PIN_LAMP_BW, OUTPUT);
  pinMode(PIN_LAMP_COUNTDOWN, OUTPUT);
  pinMode(PIN_LAMP_SLOT, OUTPUT);
  setAllLamps(false);

  Serial.begin(115200);
#if ENABLE_USB_HID
  Keyboard.begin();
  USB.begin();
#endif

  // Chờ tối đa 2 giây cho USB CDC kết nối (không treo nếu chưa mở Serial Monitor)
  uint32_t t0 = millis();
  while (!Serial && (millis() - t0 < 2000)) {
    delay(10);
  }

  DwinSerial.begin(DWIN_BAUD, SERIAL_8N1, PIN_DWIN_RX, PIN_DWIN_TX);

  btnColor.lastRaw = btnColor.stable = digitalRead(PIN_BTN_COLOR);
  btnBw.lastRaw    = btnBw.stable    = digitalRead(PIN_BTN_BW);

  printMenu();
  printStatus();
}

void loop() {
  // 1. Đọc 2 nút bấm liên tục
  checkButton(btnColor, setLampColor, '1');
  checkButton(btnBw,    setLampBw,    '2');

  // 2. Xử lý lệnh từ Serial Monitor
  while (Serial.available()) {
    handleSerialCommand((char)Serial.read());
  }

  // 3. Tự in mọi dữ liệu màn DWIN gửi về (ví dụ khi chạm cảm ứng)
  if (DwinSerial.available()) {
    Serial.print("[DWIN RX] ");
    while (DwinSerial.available()) {
      Serial.printf("%02X ", DwinSerial.read());
      delay(1);
    }
    Serial.println();
  }
}
