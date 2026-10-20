// Wiring test for the smart bottle: OLED (128x32) + VL53L0X + DS18B20.
// For the Arduino IDE. Open this file, pick the board settings below, upload, then open the
// Serial Monitor at 115200 baud. The same information is shown on the OLED.
//
// Wiring
//   OLED   VCC -> 3V3   GND -> GND   SDA -> GPIO9   SCL -> GPIO8
//   VL53L0X VIN -> 3V3  GND -> GND   SDA -> GPIO9   SCL -> GPIO8   (same two wires as the OLED)
//   DS18B20 red (VDD) -> 3V3, black (GND) -> GND, yellow/white (data) -> GPIO1,
//           and a 4.7 kOhm resistor between the data wire and 3V3
//
// Arduino IDE settings
//   Board: ESP32S3 Dev Module     USB CDC On Boot: Enabled     Flash Size: 4MB
//   Libraries (Library Manager): U8g2 (oliver), VL53L0X (Pololu), OneWire (Paul Stoffregen),
//                                DallasTemperature (Miles Burton)
//   Works with ESP32 board package 2.x and 3.x.
//
// What to read in the Serial Monitor
//   1. "SDA line", "SCL line": must say HIGH. LOW means the line is shorted to GND or held
//      down by a wrong connection.
//   2. "I2C scan": should list 0x29 (VL53L0X) and 0x3C (OLED).
//   3. Then the distance and the temperature, twice a second.

#include <Wire.h>
#include <U8g2lib.h>
#include <VL53L0X.h>
#include <OneWire.h>
#include <DallasTemperature.h>

const int PIN_SDA = 9;
const int PIN_SCL = 8;
const int PIN_ONEWIRE = 1;

// 0.91" 128x32 OLED. R2 = rotated 180 degrees (use U8G2_R0 if your screen is upside down).
U8G2_SSD1306_128X32_UNIVISION_F_HW_I2C u8g2(U8G2_R2, U8X8_PIN_NONE, PIN_SCL, PIN_SDA);
VL53L0X tof;
OneWire oneWire(PIN_ONEWIRE);
DallasTemperature ds(&oneWire);

bool oledOk = false, tofOk = false, dsOk = false;
uint8_t found[16];
int foundCount = 0;
float tempC = 0;
bool tempValid = false;

bool lineHigh(int pin) {  // is the line free? (a free I2C or 1-Wire line is pulled high)
  pinMode(pin, INPUT_PULLUP);
  delay(5);
  return digitalRead(pin) == HIGH;
}

// A full scan (all 127 addresses) is very slow when the bus is faulty, so by default only the
// three addresses that matter are tried. Set FULL_SCAN to true to try every address.
const bool FULL_SCAN = false;

void tryAddress(uint8_t a) {
  uint32_t t0 = millis();
  Wire.beginTransmission(a);
  uint8_t err = Wire.endTransmission();
  uint32_t ms = millis() - t0;
  const char* name = "unknown";
  if (a == 0x29) name = "VL53L0X";
  else if (a == 0x3C || a == 0x3D) name = "OLED";
  if (err == 0) {
    Serial.printf("  0x%02X (%s): ANSWERS  [%lu ms]\n", a, name, (unsigned long)ms);
    if (foundCount < 16) found[foundCount++] = a;
  } else if (a == 0x29 || a == 0x3C) {
    Serial.printf("  0x%02X (%s): no answer, error %d  [%lu ms]\n", a, name, err, (unsigned long)ms);
  }
}

void scanI2C() {
  foundCount = 0;
  Serial.println("I2C scan:");
  if (FULL_SCAN) {
    for (uint8_t a = 1; a < 127; a++) tryAddress(a);
  } else {
    tryAddress(0x29);
    tryAddress(0x3C);
    tryAddress(0x3D);
  }
  if (foundCount == 0) Serial.println("  nothing answered: check SDA, SCL, 3V3 and GND on the OLED and the VL53L0X");
}

bool isFound(uint8_t addr) {
  for (int i = 0; i < foundCount; i++) if (found[i] == addr) return true;
  return false;
}

// Median of several readings in mm. Returns -1 if the sensor gave no valid reading.
int readDistanceMm() {
  int v[5];
  int n = 0;
  for (int i = 0; i < 5; i++) {
    int r = tof.readRangeSingleMillimeters();
    if (!tof.timeoutOccurred() && r < 2000) v[n++] = r;  // 8190 and up = nothing in range
  }
  if (n < 3) return -1;
  for (int i = 1; i < n; i++)
    for (int j = i; j > 0 && v[j] < v[j - 1]; j--) { int t = v[j]; v[j] = v[j - 1]; v[j - 1] = t; }
  return v[n / 2];
}

void startTemperature() {
  ds.begin();
  ds.setResolution(10);
  ds.setWaitForConversion(false);
  int count = ds.getDeviceCount();
  dsOk = count > 0;
  Serial.printf("DS18B20: %d device(s) found on GPIO%d\n", count, PIN_ONEWIRE);
  if (dsOk) ds.requestTemperatures();
}

void showOled(const char* l1, const char* l2, const char* l3) {
  if (!oledOk) return;
  u8g2.clearBuffer();
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(0, 8, l1);
  u8g2.drawStr(0, 19, l2);
  u8g2.drawStr(0, 30, l3);
  u8g2.sendBuffer();
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.println("\n=== sensor wiring test ===");

  // 1. Are the lines free? Low here means a short or a wrong connection.
  bool sda = lineHigh(PIN_SDA), scl = lineHigh(PIN_SCL), ow = lineHigh(PIN_ONEWIRE);
  Serial.printf("SDA line (GPIO%d): %s\n", PIN_SDA, sda ? "HIGH (ok)" : "LOW  <-- shorted to GND or held down");
  Serial.printf("SCL line (GPIO%d): %s\n", PIN_SCL, scl ? "HIGH (ok)" : "LOW  <-- shorted to GND or held down");
  Serial.printf("1-Wire line (GPIO%d): %s\n", PIN_ONEWIRE, ow ? "HIGH (ok)" : "LOW  <-- shorted to GND");

  // 2. What answers on the I2C bus?
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(100000);
  Wire.setTimeOut(20);  // give up quickly on a dead bus instead of freezing
  scanI2C();

  // 3. Start only what answered.
  if (isFound(0x3C) || isFound(0x3D)) {
    if (isFound(0x3D) && !isFound(0x3C)) u8g2.setI2CAddress(0x3D << 1);
    u8g2.begin();
    u8g2.setBusClock(100000);
    oledOk = true;
    Serial.println("OLED: started");
  } else {
    Serial.println("OLED: not found (expected 0x3C)");
  }

  if (isFound(0x29)) {
    tof.setTimeout(500);
    tofOk = tof.init();
    if (tofOk) tof.setMeasurementTimingBudget(33000);
    Serial.printf("VL53L0X: %s\n", tofOk ? "started" : "answers at 0x29 but init failed");
  } else {
    Serial.println("VL53L0X: not found (expected 0x29)");
  }

  startTemperature();
  Serial.println("--- running ---");
}

void loop() {
  static uint32_t lastTemp = 0;
  char a[24], b[24], c[24];

  // Temperature: read the previous conversion once a second, then start the next one.
  if (millis() - lastTemp >= 1000) {
    lastTemp = millis();
    if (!dsOk) startTemperature();  // probe missing: look again
    if (dsOk) {
      float t = ds.getTempCByIndex(0);
      if (t == DEVICE_DISCONNECTED_C) { tempValid = false; dsOk = false; }
      else { tempC = t; tempValid = true; }
      if (dsOk) ds.requestTemperatures();
    }
  }

  // Distance
  int dist = tofOk ? readDistanceMm() : -1;

  if (!tofOk) snprintf(a, sizeof a, "VL53 not found");
  else if (dist < 0) snprintf(a, sizeof a, "VL53 no target");
  else snprintf(a, sizeof a, "Dist %d mm", dist);

  if (tempValid) snprintf(b, sizeof b, "Temp %.1f C", tempC);
  else snprintf(b, sizeof b, "DS18B20 not found");

  snprintf(c, sizeof c, "I2C found: %d", foundCount);

  showOled(a, b, c);
  Serial.printf("%s | %s | %s\n", a, b, c);
  delay(500);
}
