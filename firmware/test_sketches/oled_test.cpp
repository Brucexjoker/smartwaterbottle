// General OLED test sketch (SSD1306 / SH1106, I2C). Not part of the bottle firmware.
//
// Wiring: OLED VCC -> 3V3, GND -> GND, SDA -> PIN_SDA, SCL -> PIN_SCL.
// Run:    pio run -e oled-test -t upload && pio device monitor -e oled-test
//
// What it does:
//   1. Scans the I2C bus and prints every address it finds (serial + on the screen).
//   2. Cycles through visual tests, about 2.5 s each: info, fonts, border, all pixels on,
//      checkerboard, contrast sweep, inverted colours, bouncing ball, progress bar, display off.
//
// If the serial monitor says "No I2C device found", the problem is wiring (SDA/SCL swapped,
// loose joint on the perfboard, no 3V3 or GND), not the code.

#include <Arduino.h>
#include <Wire.h>
#include <U8g2lib.h>

constexpr uint8_t PIN_SDA = 9;
constexpr uint8_t PIN_SCL = 8;

// Pick ONE display type (the constructors differ):
#define OLED_128X32_SSD1306   1   // 0.91" 128x32
#define OLED_128X64_SSD1306   2   // 0.96" 128x64
#define OLED_128X64_SH1106    3   // 1.3"  128x64 (often looks shifted by 2 px with the SSD1306 driver)
#define OLED_TYPE OLED_128X64_SSD1306

#if OLED_TYPE == OLED_128X32_SSD1306
U8G2_SSD1306_128X32_UNIVISION_F_HW_I2C u8g2(U8G2_R0, U8X8_PIN_NONE, PIN_SCL, PIN_SDA);
#elif OLED_TYPE == OLED_128X64_SSD1306
U8G2_SSD1306_128X64_NONAME_F_HW_I2C u8g2(U8G2_R0, U8X8_PIN_NONE, PIN_SCL, PIN_SDA);
#else
U8G2_SH1106_128X64_NONAME_F_HW_I2C u8g2(U8G2_R0, U8X8_PIN_NONE, PIN_SCL, PIN_SDA);
#endif

constexpr uint32_t TEST_MS = 2500;
uint8_t foundAddr[8];
uint8_t foundCount = 0;
uint8_t oledAddr = 0x3C;
int W, H;

void scanI2C() {
  foundCount = 0;
  Serial.println("I2C scan:");
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) {
      Serial.printf("  found device at 0x%02X\n", a);
      if (foundCount < sizeof foundAddr) foundAddr[foundCount++] = a;
    }
  }
  if (foundCount == 0) Serial.println("  No I2C device found: check SDA/SCL, 3V3, GND and solder joints");
}

bool haveOled() {
  for (uint8_t i = 0; i < foundCount; i++)
    if (foundAddr[i] == 0x3C || foundAddr[i] == 0x3D) { oledAddr = foundAddr[i]; return true; }
  return false;
}

// ---------- individual tests ----------
void testInfo() {
  char b[32];
  u8g2.setFont(u8g2_font_6x10_tf);
  snprintf(b, sizeof b, "OLED %dx%d", W, H);
  u8g2.drawStr(0, 9, b);
  snprintf(b, sizeof b, "I2C addr 0x%02X", oledAddr);
  u8g2.drawStr(0, 20, b);
  snprintf(b, sizeof b, "SDA %u  SCL %u", PIN_SDA, PIN_SCL);
  u8g2.drawStr(0, 31, b);
}

void testFonts() {
  u8g2.setFont(u8g2_font_5x7_tf);
  u8g2.drawStr(0, 7, "5x7 ABCDEFGHIJ abcdefghij");
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(0, 18, "6x10 Hello 0123456789");
  u8g2.setFont(u8g2_font_logisoso16_tf);
  u8g2.drawStr(0, 31, "Big 12:34");
}

void testBorder() {  // corners and edges must all be visible; a missing line means offset or clipping
  u8g2.drawFrame(0, 0, W, H);
  u8g2.drawLine(0, 0, W - 1, H - 1);
  u8g2.drawLine(0, H - 1, W - 1, 0);
  u8g2.setFont(u8g2_font_5x7_tf);
  u8g2.drawStr(W / 2 - 15, H / 2 + 3, "EDGES");
}

void testAllOn() {
  u8g2.drawBox(0, 0, W, H);
}

void testChecker() {
  for (int y = 0; y < H; y += 4)
    for (int x = 0; x < W; x += 4)
      if (((x / 4) + (y / 4)) % 2 == 0) u8g2.drawBox(x, y, 4, 4);
}

void testContrast() {  // runs the sweep itself, see loop()
}

void testBall(uint32_t t) {
  int x = 4 + abs(((int)(t / 8) % (2 * (W - 8))) - (W - 8));
  int y = 4 + abs(((int)(t / 14) % (2 * (H - 8))) - (H - 8));
  u8g2.drawFrame(0, 0, W, H);
  u8g2.drawDisc(x, y, 3);
}

void testProgress(uint32_t t) {
  int pct = (t / 20) % 101;
  char b[16];
  snprintf(b, sizeof b, "%d%%", pct);
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(0, 10, "Progress");
  u8g2.drawStr(W - 24, 10, b);
  u8g2.drawFrame(0, H - 12, W, 10);
  u8g2.drawBox(2, H - 10, (W - 4) * pct / 100, 6);
}

// ---------- test runner ----------
struct Test { const char* name; void (*draw)(); };
const Test staticTests[] = {
  {"info", testInfo},
  {"fonts", testFonts},
  {"border and diagonals", testBorder},
  {"all pixels on", testAllOn},
  {"checkerboard", testChecker},
};

void runStatic(const Test& t) {
  Serial.printf("test: %s\n", t.name);
  u8g2.clearBuffer();
  t.draw();
  u8g2.sendBuffer();
  delay(TEST_MS);
}

void runContrast() {
  Serial.println("test: contrast sweep 0..255");
  uint32_t start = millis();
  while (millis() - start < TEST_MS) {
    int c = (millis() - start) * 255 / TEST_MS;
    u8g2.setContrast(c);
    u8g2.clearBuffer();
    u8g2.setFont(u8g2_font_6x10_tf);
    char b[24];
    snprintf(b, sizeof b, "Contrast %d", c);
    u8g2.drawStr(0, 10, b);
    u8g2.drawBox(0, H - 14, W, 10);
    u8g2.sendBuffer();
  }
  u8g2.setContrast(180);
}

void runInvert() {
  Serial.println("test: inverted colours");
  u8g2.clearBuffer();
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(0, 12, "Inverted display");
  u8g2.drawStr(0, 26, "(hardware invert)");
  u8g2.sendBuffer();
  u8g2.sendF("c", 0xA7);   // inverse on
  delay(TEST_MS);
  u8g2.sendF("c", 0xA6);   // back to normal
}

void runAnimated(const char* name, void (*draw)(uint32_t)) {
  Serial.printf("test: %s\n", name);
  uint32_t start = millis();
  while (millis() - start < TEST_MS) {
    u8g2.clearBuffer();
    draw(millis() - start);
    u8g2.sendBuffer();
    delay(10);
  }
}

void runPowerSave() {
  Serial.println("test: display off for 1 s, then on");
  u8g2.clearBuffer();
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(0, 12, "Display off in 1 s");
  u8g2.sendBuffer();
  delay(1000);
  u8g2.setPowerSave(1);
  delay(1000);
  u8g2.setPowerSave(0);
}

void setup() {
  Serial.begin(115200);
  delay(1500);  // let the USB serial connect
  Serial.println("\nOLED test starting");
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(400000);
  scanI2C();
  if (haveOled() && oledAddr == 0x3D) u8g2.setI2CAddress(0x3D << 1);
  u8g2.begin();
  u8g2.setContrast(180);
  W = u8g2.getDisplayWidth();
  H = u8g2.getDisplayHeight();
  Serial.printf("display %dx%d, using address 0x%02X\n", W, H, oledAddr);
}

void loop() {
  scanI2C();
  if (!haveOled()) {   // nothing to draw on: keep scanning so you can fix the wiring live
    delay(2000);
    return;
  }
  for (const Test& t : staticTests) runStatic(t);
  runContrast();
  runInvert();
  runAnimated("bouncing ball", testBall);
  runAnimated("progress bar", testProgress);
  runPowerSave();
  Serial.println("--- cycle done ---");
}
