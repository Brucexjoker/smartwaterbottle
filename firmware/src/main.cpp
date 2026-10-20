// Smart water bottle firmware for an ESP32-S3 Super Mini with a 0.91" 128x32 OLED.
// Level comes from a VL53L0X (I2C), temperature from a DS18B20 (GPIO1). The battery percentage
// and the history before today are still placeholders.
//
// Buttons (to GND, internal pull-ups):
//   GPIO10 = UP    short: up / +value
//   GPIO11 = DOWN  short: down / -value
//                  long : start or stop Bluetooth (works on every screen)
//   GPIO12 = OK    short: select / save      (Home: open menu)
//                  long : back / cancel

#include <Arduino.h>
#include <U8g2lib.h>
#include <Preferences.h>
#include <NimBLEDevice.h>
#include <VL53L0X.h>
#include <OneWire.h>
#include <DallasTemperature.h>
#include <math.h>

// ---------- Pins ----------
constexpr uint8_t PIN_UP = 10, PIN_DOWN = 11, PIN_OK = 12;
constexpr uint8_t PIN_SDA = 9, PIN_SCL = 8;
constexpr uint8_t PIN_ONEWIRE = 7;  // DS18B20 data, 4.7 kOhm pull-up to 3V3
constexpr uint8_t PIN_BUZZER = 2;   // through an NPN transistor, see README
constexpr uint8_t PIN_MOTOR = 13;   // vibration motor through an NPN transistor + flyback diode
#define BUZZER_PASSIVE 1            // 1 = passive buzzer (driven with a tone), 0 = active buzzer (on/off)
constexpr uint8_t BUZZER_LEDC_CH = 0;

// ---------- Timing ----------
constexpr uint16_t DEBOUNCE_MS = 30;
constexpr uint16_t LONG_MS = 600;
constexpr uint32_t BLE_WINDOW_MS = 60000;
constexpr uint32_t TOAST_MS = 1500;
constexpr uint32_t REFRESH_MS = 500;  // periodic redraw for live values

// 0.91" 128x32 modules use the "UNIVISION" variant of the SSD1306 driver.
U8G2_SSD1306_128X64_NONAME_F_HW_I2C u8g2(U8G2_R0, U8X8_PIN_NONE, PIN_SCL, PIN_SDA);
Preferences prefs;

// Text baselines for three rows of 6x10 text on a 32 pixel screen.
constexpr int R0 = 8, R1 = 19, R2 = 30;

// ---------- Buttons ----------
enum Ev : uint8_t { EV_NONE, EV_SHORT, EV_LONG };

struct Button {
  uint8_t pin;
  bool raw = false, stable = false, longFired = false;
  uint32_t changedAt = 0, downAt = 0;

  explicit Button(uint8_t p) : pin(p) {}

  Ev update(uint32_t now) {
    bool r = digitalRead(pin) == LOW;
    if (r != raw) { raw = r; changedAt = now; }
    if (now - changedAt >= DEBOUNCE_MS && raw != stable) {
      stable = raw;
      if (stable) { downAt = now; longFired = false; }
      else if (!longFired) return EV_SHORT;
    }
    if (stable && !longFired && now - downAt >= LONG_MS) {
      longFired = true;
      return EV_LONG;
    }
    return EV_NONE;
  }
};

Button buttons[3] = {Button(PIN_UP), Button(PIN_DOWN), Button(PIN_OK)};
enum { B_UP = 0, B_DOWN = 1, B_OK = 2 };

// ---------- Settings (stored in flash) ----------
enum Cfg : uint8_t {
  CFG_GOAL, CFG_BOTTLE, CFG_UNITS, CFG_TIMEOUT, CFG_BRIGHT, CFG_REMIND, CFG_INTERVAL,
  CFG_DIAM, CFG_EMPTY, CFG_FULL, CFG_SOUND, CFG_HAPTIC, CFG_COUNT
};

struct Setting { const char* key; const char* name; int32_t def, mn, mx, step; };

const Setting settings[CFG_COUNT] = {
  {"goal",     "Daily goal",      2400,  500, 5000, 100},
  {"bottle",   "Bottle size",      750,  250, 2000,  50},
  {"units",    "Units",              0,    0,    1,   1},
  {"timeout",  "Display timeout",   15,    5,   60,   5},
  {"bright",   "Brightness",        80,   10,  100,  10},
  {"remind",   "Reminders",          1,    0,    1,   1},
  {"interval", "Remind every",      60,   15,  180,  15},
  {"diam",     "Diameter",          70,   30,  120,   1},  // inner diameter, mm
  {"empty",    "Empty distance",   230,   50,  500,   1},  // sensor to bottom, mm
  {"full",     "Full distance",     45,   30,  400,   1},  // sensor to full-line water, mm
  {"sound",    "Sound",              1,    0,    1,   1},
  {"haptic",   "Haptics",            1,    0,    1,   1},
};

int32_t cfg[CFG_COUNT];

void loadCfg() {
  prefs.begin("bottle", true);
  for (uint8_t i = 0; i < CFG_COUNT; i++) cfg[i] = prefs.getInt(settings[i].key, settings[i].def);
  prefs.end();
}

void saveCfg() {
  prefs.begin("bottle", false);
  for (uint8_t i = 0; i < CFG_COUNT; i++) prefs.putInt(settings[i].key, cfg[i]);
  prefs.end();
}

void applyCfg() {
  u8g2.setContrast(map(cfg[CFG_BRIGHT], 10, 100, 10, 255));
}

// ---------- Haptics and buzzer ----------
// Non-blocking patterns: feedback(P_x) starts one, feedbackTick() advances it from loop().
enum Pat : uint8_t { P_CLICK, P_OK, P_CONNECT, P_DISCONNECT, P_DRINK, P_REFILL, P_ERROR, P_REMIND, P_COUNT };

struct Step { uint16_t freq; bool motor; uint16_t ms; };  // freq 0 = silent
struct Pattern { const Step* steps; uint8_t n; };

const Step stClick[]      = {{2400, true, 20}};
const Step stOk[]         = {{1800, false, 60}, {0, false, 40}, {2400, true, 90}};
const Step stConnect[]    = {{2000, false, 80}, {0, false, 60}, {2600, true, 130}};
const Step stDisconnect[] = {{2600, false, 80}, {0, false, 60}, {1800, true, 130}};
const Step stDrink[]      = {{2200, true, 70}};
const Step stRefill[]     = {{1800, true, 60}, {0, false, 50}, {2200, true, 60}, {0, false, 50}, {2600, true, 90}};
const Step stError[]      = {{400, true, 200}, {0, false, 80}, {400, true, 200}};
const Step stRemind[]     = {{2000, true, 150}, {0, false, 100}, {2000, true, 150}, {0, false, 100}, {2000, true, 350}};

#define PAT(a) {a, (uint8_t)(sizeof(a) / sizeof(Step))}
const Pattern patterns[P_COUNT] = {PAT(stClick), PAT(stOk), PAT(stConnect), PAT(stDisconnect),
                                   PAT(stDrink), PAT(stRefill), PAT(stError), PAT(stRemind)};

const Pattern* curPat = nullptr;
uint8_t curStep = 0;
uint32_t stepEnd = 0;

void outputStep(const Step& st) {
  bool sound = cfg[CFG_SOUND] && st.freq;
#if BUZZER_PASSIVE
  ledcWriteTone(BUZZER_LEDC_CH, sound ? st.freq : 0);
#else
  digitalWrite(PIN_BUZZER, sound ? HIGH : LOW);
#endif
  digitalWrite(PIN_MOTOR, (cfg[CFG_HAPTIC] && st.motor) ? HIGH : LOW);
}

void feedbackInit() {
  pinMode(PIN_MOTOR, OUTPUT);
  digitalWrite(PIN_MOTOR, LOW);
#if BUZZER_PASSIVE
  ledcSetup(BUZZER_LEDC_CH, 2000, 8);
  ledcAttachPin(PIN_BUZZER, BUZZER_LEDC_CH);
  ledcWriteTone(BUZZER_LEDC_CH, 0);
#else
  pinMode(PIN_BUZZER, OUTPUT);
  digitalWrite(PIN_BUZZER, LOW);
#endif
}

void feedback(Pat p) {
  if (!cfg[CFG_SOUND] && !cfg[CFG_HAPTIC]) return;
  curPat = &patterns[p];
  curStep = 0;
  outputStep(curPat->steps[0]);
  stepEnd = millis() + curPat->steps[0].ms;
}

void feedbackTick(uint32_t now) {
  if (!curPat || (int32_t)(now - stepEnd) < 0) return;
  if (++curStep >= curPat->n) {
    static const Step off = {0, false, 0};
    outputStep(off);
    curPat = nullptr;
    return;
  }
  outputStep(curPat->steps[curStep]);
  stepEnd = now + curPat->steps[curStep].ms;
}

uint32_t lastDrinkMs = 0, lastNudgeMs = 0;  // for drink reminders

// ---------- Bottle data ----------
// Level and temperature come from the VL53L0X and the DS18B20. The battery and the
// 7-day history before today are still placeholder values.
float levelMl = 0;
float tempC = 0, tempMin = 99, tempMax = -99;
bool tempValid = false;
int todayMl = 0, lastDrinkMl = 0;
int battPct = 87;
int history[7] = {1800, 2100, 1500, 2400, 1900, 2200, 0};  // last entry is today
bool bleOn = false;
uint32_t bleUntil = 0;

constexpr float MIN_RANGE_MM = 40;  // VL53 is unreliable closer than this

// ---------- Sensors ----------
VL53L0X tof;
OneWire oneWire(PIN_ONEWIRE);
DallasTemperature ds(&oneWire);
bool tofOk = false, dsOk = false;
float distMm = -1;  // last good distance, -1 = none yet

void sensorsInit() {
  tof.setTimeout(200);
  Wire.beginTransmission(0x29);                      // is anything answering at the VL53 address?
  bool tofPresent = Wire.endTransmission() == 0;     // (init() alone takes about a minute to give up)
  tofOk = tofPresent && tof.init();
  Serial.printf("[%lu ms] VL53 done\n", millis());
  if (tofOk) tof.setMeasurementTimingBudget(33000);  // about 33 ms per reading
  ds.begin();
  Serial.printf("[%lu ms] ds.begin done\n", millis());
  ds.setResolution(10);            // 10 bit: about 0.19 s per conversion
  ds.setWaitForConversion(false);  // never block the loop
  dsOk = ds.getDeviceCount() > 0;
  Serial.printf("[%lu ms] ds count done\n", millis());
  if (dsOk) ds.requestTemperatures();
  Serial.printf("VL53L0X %s, DS18B20 %s\n", tofOk ? "ok" : "NOT FOUND", dsOk ? "ok" : "NOT FOUND");
}

// Median of several single-shot readings, or -1 if too few are valid.
float measureDistanceMm(uint8_t samples) {
  if (!tofOk) return -1;
  float v[15];
  uint8_t n = 0;
  for (uint8_t i = 0; i < samples && i < 15; i++) {
    uint16_t r = tof.readRangeSingleMillimeters();
    if (!tof.timeoutOccurred() && r < 2000) v[n++] = r;  // 8190+ means no target
  }
  if (n < (samples + 1) / 2) return -1;
  for (uint8_t i = 1; i < n; i++)  // insertion sort
    for (uint8_t j = i; j > 0 && v[j] < v[j - 1]; j--) { float t = v[j]; v[j] = v[j - 1]; v[j - 1] = t; }
  return v[n / 2];
}

// Temperature: request, wait for the conversion, read, repeat. Never blocks.
void tempTick(uint32_t now) {
  static uint32_t lastRequest = 0;
  if (now - lastRequest < 1000) return;
  lastRequest = now;
  if (!dsOk) {  // probe missing at boot or unplugged: look again
    ds.begin();
    dsOk = ds.getDeviceCount() > 0;
    if (dsOk) { ds.setResolution(10); ds.setWaitForConversion(false); }
  }
  if (dsOk) {
    float t = ds.getTempCByIndex(0);
    if (t == DEVICE_DISCONNECTED_C || t < -50 || t > 120) {
      tempValid = false;
      dsOk = false;
    } else {
      tempC = t;
      tempValid = true;
      tempMin = min(tempMin, tempC);
      tempMax = max(tempMax, tempC);
    }
    if (dsOk) ds.requestTemperatures();
  }
}

// Water volume between two sensor readings in a cylindrical bottle.
float volumeMl(float diamMm, float emptyMm, float nowMm) {
  float r = diamMm / 2.0f;
  return PI * r * r * (emptyMm - nowMm) / 1000.0f;  // mm^3 -> ml
}

// ---------- Formatting ----------
const float ML_TO_OZ = 0.033814f;

void fmtVol(float ml, char* b, size_t n) {
  if (cfg[CFG_UNITS]) snprintf(b, n, "%.0f oz", ml * ML_TO_OZ);
  else snprintf(b, n, "%.0f ml", ml);
}

void fmtTemp(float c, char* b, size_t n) {
  if (cfg[CFG_UNITS]) snprintf(b, n, "%.1f F", c * 9.0f / 5.0f + 32.0f);
  else snprintf(b, n, "%.1f C", c);
}

void fmtTempNow(char* b, size_t n) {
  if (tempValid) fmtTemp(tempC, b, n);
  else snprintf(b, n, "-- %s", cfg[CFG_UNITS] ? "F" : "C");
}

void fmtValue(uint8_t idx, int32_t v, char* b, size_t n) {
  switch (idx) {
    case CFG_GOAL:
    case CFG_BOTTLE:   fmtVol((float)v, b, n); break;
    case CFG_UNITS:    snprintf(b, n, "%s", v ? "oz / F" : "ml / C"); break;
    case CFG_TIMEOUT:  snprintf(b, n, "%ld s", (long)v); break;
    case CFG_BRIGHT:   snprintf(b, n, "%ld%%", (long)v); break;
    case CFG_REMIND:
    case CFG_SOUND:
    case CFG_HAPTIC:   snprintf(b, n, "%s", v ? "ON" : "OFF"); break;
    case CFG_INTERVAL: snprintf(b, n, "%ld min", (long)v); break;
    case CFG_DIAM:
    case CFG_EMPTY:
    case CFG_FULL:     snprintf(b, n, "%ld mm", (long)v); break;
    default:           b[0] = 0;
  }
}

// ---------- Menu model ----------
enum Screen : uint8_t { S_HOME, S_MENU, S_TODAY, S_HISTORY, S_TEMP, S_EDIT, S_BT, S_CAL, S_ABOUT, S_CLOCK, S_SENSORS };
enum Kind : uint8_t { K_SUBMENU, K_SCREEN, K_EDIT, K_TOGGLE, K_ACTION };
enum MenuId : uint8_t { M_MAIN, M_REMIND, M_SETTINGS, M_ALERTS };

struct Item { const char* label; Kind kind; uint8_t arg; };
struct Menu { const char* title; const Item* items; uint8_t count; };

const Item mainItems[] = {
  {"Today",       K_SCREEN,  S_TODAY},
  {"History",     K_SCREEN,  S_HISTORY},
  {"Temperature", K_SCREEN,  S_TEMP},
  {"Goal",        K_EDIT,    CFG_GOAL},
  {"Reminders",   K_SUBMENU, M_REMIND},
  {"Alerts",      K_SUBMENU, M_ALERTS},
  {"Bluetooth",   K_SCREEN,  S_BT},
  {"Settings",    K_SUBMENU, M_SETTINGS},
  {"Clock",       K_SCREEN,  S_CLOCK},
  {"About",       K_SCREEN,  S_ABOUT},
};
const Item remindItems[] = {
  {"Enabled",  K_TOGGLE, CFG_REMIND},
  {"Interval", K_EDIT,   CFG_INTERVAL},
};
const Item settingsItems[] = {
  {"Calibrate",   K_SCREEN, S_CAL},
  {"Sensor test", K_SCREEN, S_SENSORS},
  {"Bottle size", K_EDIT,   CFG_BOTTLE},
  {"Diameter",    K_EDIT,   CFG_DIAM},
  {"Units",       K_TOGGLE, CFG_UNITS},
  {"Timeout",     K_EDIT,   CFG_TIMEOUT},
  {"Brightness",  K_EDIT,   CFG_BRIGHT},
};
const Item alertsItems[] = {
  {"Sound (buzzer)", K_TOGGLE, CFG_SOUND},
  {"Haptics",        K_TOGGLE, CFG_HAPTIC},
  {"Test alert",     K_ACTION, P_REMIND},
};

const Menu menus[] = {
  {"Menu",      mainItems,     sizeof(mainItems) / sizeof(Item)},
  {"Reminders", remindItems,   sizeof(remindItems) / sizeof(Item)},
  {"Settings",  settingsItems, sizeof(settingsItems) / sizeof(Item)},
  {"Alerts",    alertsItems,   sizeof(alertsItems) / sizeof(Item)},
};

// ---------- UI state ----------
Screen screen = S_HOME;
uint8_t menuStack[4] = {M_MAIN};
uint8_t cursorAt[4] = {0};
uint8_t depth = 0;
uint8_t editIdx = 0;
int32_t editVal = 0;
uint8_t calStep = 0;  // 0 diameter, 1 empty, 2 full, 3 result
int32_t calDiam = 70;
float calEmpty = 0, calFull = 0, calCapacity = 0;

bool displayOn = true;
bool dirty = true;
uint32_t lastActivity = 0, lastDraw = 0;
char toastMsg[28] = "";
uint32_t toastUntil = 0;

void toast(const char* msg) {
  snprintf(toastMsg, sizeof toastMsg, "%s", msg);
  toastUntil = millis() + TOAST_MS;
  dirty = true;
}

void goHome() {
  screen = S_HOME;
  depth = 0;
}

// ---------- BLE ----------
// GATT service (see README section 10 for the protocol):
//   Status  (read, notify): 10-byte StatusPkt, pushed once a second while connected
//   Events  (notify)      : 12-byte LogEvent per notification, a 1-byte 0x00 packet ends a sync
//   Control (write)       : 0x01 <u32 unix time>  set clock
//                           0x02 <u8 seq>         acknowledge events up to seq (they are freed)
//                           0x03                  send all unacknowledged events
//                           0x04 <u16 ml>         set daily goal
#define SVC_UUID     "b07e1000-5a1c-4d6e-9a53-0b0771e00001"
#define CH_STATUS    "b07e1000-5a1c-4d6e-9a53-0b0771e00002"
#define CH_EVENTS    "b07e1000-5a1c-4d6e-9a53-0b0771e00003"
#define CH_CONTROL   "b07e1000-5a1c-4d6e-9a53-0b0771e00004"

struct __attribute__((packed)) StatusPkt {
  uint16_t levelMl;
  int16_t tempX100;
  uint8_t battPct;
  uint16_t todayMl;
  uint16_t goalMl;
  uint8_t flags;  // bit0: clock has been set by the phone
};

struct __attribute__((packed)) LogEvent {
  uint32_t ts;      // unix time (seconds since boot if the clock was never set)
  uint16_t levelMl; // level after the event
  int16_t deltaMl;  // negative = drink, positive = refill
  int16_t tempX100;
  uint8_t flags;    // bit0 refill, bit7 clock not set
  uint8_t seq;
};

constexpr size_t EV_MAX = 64;  // ring buffer in RAM for now; moves to flash later
LogEvent evBuf[EV_MAX];
uint32_t evTotal = 0, evAcked = 0;
bool timeSet = false;       // the phone set the clock since boot
bool timeRestored = false;  // clock restored from flash after a reset (approximate)
uint32_t unixBase = 0, baseMillis = 0;
int16_t tzMin = 0;          // local time offset from UTC, in minutes
uint32_t lastClockSave = 0;
int32_t lastDay = -1;       // local day number, for the midnight rollover

NimBLEServer* bleServer = nullptr;
NimBLECharacteristic *chStatus = nullptr, *chEvents = nullptr;
char bleName[24];
volatile bool bleConnected = false, bleStateChanged = false;
volatile uint16_t bleConnHandle = 0;
volatile bool cmdPending = false;
uint8_t cmdBuf[8];
volatile uint8_t cmdLen = 0;
bool syncing = false;
uint32_t syncIdx = 0, lastNotify = 0, lastStatus = 0;

bool hasTime() { return timeSet || timeRestored; }

uint32_t nowUnix() {
  return hasTime() ? unixBase + (millis() - baseMillis) / 1000 : millis() / 1000;
}

uint32_t localUnix() { return nowUnix() + (int32_t)tzMin * 60; }

// The phone should resync at least once a day: the sleep clock drifts.
bool clockNeedsSync() { return !timeSet || millis() - baseMillis > 86400000UL; }

void saveClock() {
  prefs.begin("clock", false);
  prefs.putUInt("t", nowUnix());
  prefs.putShort("tz", tzMin);
  prefs.end();
  lastClockSave = millis();
}

void restoreClock() {  // after a reset: last saved time, wrong by however long we were off
  prefs.begin("clock", true);
  uint32_t t = prefs.getUInt("t", 0);
  tzMin = prefs.getShort("tz", 0);
  prefs.end();
  if (t > 1700000000UL) {
    unixBase = t;
    baseMillis = millis();
    timeRestored = true;
  }
}

// Once a second: roll the day over at local midnight, save the clock every 30 minutes.
void clockTick(uint32_t now) {
  static uint32_t last = 0;
  if (now - last < 1000) return;
  last = now;
  if (!hasTime()) return;
  int32_t day = localUnix() / 86400;
  if (lastDay < 0 || day < lastDay) lastDay = day;
  if (day != lastDay) {
    int shift = min<int32_t>(day - lastDay, 7);
    for (int k = 0; k < shift; k++) {
      for (int i = 0; i < 6; i++) history[i] = history[i + 1];
      history[6] = 0;
    }
    todayMl = 0;
    lastDrinkMl = 0;
    lastDay = day;
    toast("New day");
  }
  if (now - lastClockSave >= 1800000UL) saveClock();
}

void addEvent(int16_t delta, uint8_t flags) {
  LogEvent e{};
  e.ts = nowUnix();
  e.levelMl = (uint16_t)levelMl;
  e.deltaMl = delta;
  e.tempX100 = tempValid ? (int16_t)(tempC * 100) : (int16_t)-32768;
  e.flags = flags | (timeSet ? 0 : timeRestored ? 0x40 : 0x80);
  e.seq = (uint8_t)evTotal;
  evBuf[evTotal % EV_MAX] = e;
  evTotal++;
  if (evTotal - evAcked > EV_MAX) evAcked = evTotal - EV_MAX;  // oldest overwritten
}

class ServerCb : public NimBLEServerCallbacks {
  void onConnect(NimBLEServer*, ble_gap_conn_desc* d) override {
    bleConnHandle = d->conn_handle;
    bleConnected = true;
    bleStateChanged = true;
  }
  void onDisconnect(NimBLEServer*) override {
    bleConnected = false;
    bleStateChanged = true;
  }
};

class ControlCb : public NimBLECharacteristicCallbacks {
  void onWrite(NimBLECharacteristic* c) override {  // runs on the BLE task: just queue it
    auto v = c->getValue();
    if (v.length() == 0 || v.length() > sizeof cmdBuf) return;
    memcpy(cmdBuf, v.data(), v.length());
    cmdLen = v.length();
    cmdPending = true;
  }
};

void bleUpdateStatus(bool notify) {
  StatusPkt p{(uint16_t)levelMl, tempValid ? (int16_t)(tempC * 100) : (int16_t)-32768, (uint8_t)battPct,
              (uint16_t)todayMl, (uint16_t)cfg[CFG_GOAL], (uint8_t)((timeSet ? 1 : 0) | (clockNeedsSync() ? 2 : 0))};
  chStatus->setValue((uint8_t*)&p, sizeof p);
  if (notify) chStatus->notify();
}

void bleInit() {
  uint64_t mac = ESP.getEfuseMac();
  snprintf(bleName, sizeof bleName, "SmartBottle-%02X%02X", (uint8_t)(mac >> 32), (uint8_t)(mac >> 40));
  NimBLEDevice::init(bleName);
  NimBLEDevice::setPower(ESP_PWR_LVL_P3);

  bleServer = NimBLEDevice::createServer();
  bleServer->setCallbacks(new ServerCb());
  bleServer->advertiseOnDisconnect(false);

  NimBLEService* svc = bleServer->createService(SVC_UUID);
  chStatus = svc->createCharacteristic(CH_STATUS, NIMBLE_PROPERTY::READ | NIMBLE_PROPERTY::NOTIFY);
  chEvents = svc->createCharacteristic(CH_EVENTS, NIMBLE_PROPERTY::NOTIFY);
  NimBLECharacteristic* ctl = svc->createCharacteristic(
      CH_CONTROL, NIMBLE_PROPERTY::WRITE | NIMBLE_PROPERTY::WRITE_NR);
  ctl->setCallbacks(new ControlCb());
  svc->start();
  bleUpdateStatus(false);  // a read right after connecting must not return an empty value

  NimBLEAdvertising* adv = NimBLEDevice::getAdvertising();
  adv->addServiceUUID(SVC_UUID);
  adv->setScanResponse(true);
  adv->setMinInterval(0x140);  // 200 ms
  adv->setMaxInterval(0x320);  // 500 ms
  Serial.printf("BLE ready, name %s\n", bleName);
}

void bleStart() {
  NimBLEDevice::getAdvertising()->start();
  bleOn = true;
  bleUntil = millis() + BLE_WINDOW_MS;
  toast("BLE advertising");
}

void bleStop(const char* msg) {
  NimBLEDevice::getAdvertising()->stop();
  bleOn = false;
  toast(msg);
}

void toggleBle() {
  if (bleConnected) { bleServer->disconnect(bleConnHandle); return; }
  if (bleOn) bleStop("BLE OFF");
  else bleStart();
}

void bleHandleCommand() {
  uint8_t op = cmdBuf[0];
  Serial.printf("BLE command 0x%02X len %u\n", op, cmdLen);
  switch (op) {
    case 0x01:
      if (cmdLen >= 5) {
        uint32_t t;
        memcpy(&t, cmdBuf + 1, 4);
        unixBase = t;
        baseMillis = millis();
        timeSet = true;
        timeRestored = false;
        if (cmdLen >= 7) memcpy(&tzMin, cmdBuf + 5, 2);  // optional: minutes east of UTC
        lastDay = localUnix() / 86400;
        saveClock();
        toast("Time synced");
      }
      break;
    case 0x02:
      if (cmdLen >= 2)
        for (uint32_t i = evAcked; i < evTotal; i++)
          if (evBuf[i % EV_MAX].seq == cmdBuf[1]) { evAcked = i + 1; break; }
      break;
    case 0x03:
      syncing = true;
      syncIdx = evAcked;
      break;
    case 0x04:
      if (cmdLen >= 3) {
        uint16_t g;
        memcpy(&g, cmdBuf + 1, 2);
        cfg[CFG_GOAL] = constrain((int32_t)g, settings[CFG_GOAL].mn, settings[CFG_GOAL].mx);
        saveCfg();
        toast("Goal updated");
      }
      break;
  }
}

// Remind the user to drink: every N minutes since the last drink (or the last reminder),
// only between 08:00 and 22:00 local time once the clock is known, and not once the goal is met.
void reminderTick(uint32_t now) {
  static uint32_t last = 0;
  if (now - last < 1000) return;
  last = now;
  if (!cfg[CFG_REMIND] || todayMl >= cfg[CFG_GOAL]) return;
  if (hasTime()) {
    uint32_t hour = (localUnix() % 86400) / 3600;
    if (hour < 8 || hour >= 22) return;
  }
  uint32_t since = now - max(lastDrinkMs, lastNudgeMs);
  if (since < (uint32_t)cfg[CFG_INTERVAL] * 60000UL) return;
  lastNudgeMs = now;
  feedback(P_REMIND);
  if (!displayOn) { u8g2.setPowerSave(0); displayOn = true; }  // wake the screen
  lastActivity = now;
  toast("Time to drink!");
}

// Call every loop iteration.
void bleLoop(uint32_t now) {
  if (bleStateChanged) {
    bleStateChanged = false;
    Serial.printf("BLE %s\n", bleConnected ? "connected" : "disconnected");
    if (bleConnected) { bleOn = true; bleUpdateStatus(false); toast("BLE connected"); feedback(P_CONNECT); }
    else { bleOn = false; syncing = false; toast("BLE disconnected"); feedback(P_DISCONNECT); }
    dirty = true;
  }
  if (cmdPending) { cmdPending = false; bleHandleCommand(); dirty = true; }

  if (bleOn && !bleConnected && now > bleUntil) bleStop("BLE timed out");

  if (bleOn && now - lastStatus >= 1000) {  // keep the readable value fresh, notify if connected
    lastStatus = now;
    bleUpdateStatus(bleConnected);
  }

  if (syncing && bleConnected && now - lastNotify >= 30) {  // paced event stream
    lastNotify = now;
    if (evTotal > EV_MAX && syncIdx < evTotal - EV_MAX) syncIdx = evTotal - EV_MAX;
    if (syncIdx < evTotal) {
      chEvents->setValue((uint8_t*)&evBuf[syncIdx % EV_MAX], sizeof(LogEvent));
      chEvents->notify();
      syncIdx++;
    } else {
      uint8_t end = 0;
      chEvents->setValue(&end, 1);
      chEvents->notify();
      syncing = false;
      toast("Sync sent");
      dirty = true;
    }
  }
}

// ---------- Drawing (128x32) ----------
void drawRight(int xr, int y, const char* s) {
  u8g2.drawStr(xr - u8g2.getStrWidth(s), y, s);
}

void drawBar(int x, int y, int w, int h, int pct) {
  pct = constrain(pct, 0, 100);
  u8g2.drawFrame(x, y, w, h);
  int fill = (w - 4) * pct / 100;
  if (fill > 0 && h > 4) u8g2.drawBox(x + 2, y + 2, fill, h - 4);
  else if (fill > 0) u8g2.drawBox(x + 1, y + 1, (w - 2) * pct / 100, h - 2);
}

void drawHome() {
  char b[24];
  // left: big level number
  if (cfg[CFG_UNITS]) snprintf(b, sizeof b, "%.0f", levelMl * ML_TO_OZ);
  else snprintf(b, sizeof b, "%.0f", levelMl);
  u8g2.setFont(u8g2_font_logisoso20_tn);
  u8g2.drawStr(0, 26, b);
  int w = u8g2.getStrWidth(b);
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(w + 3, 26, cfg[CFG_UNITS] ? "oz" : "ml");

  // right: temperature, battery (+BT), intake / goal
  u8g2.setFont(u8g2_font_5x7_tf);
  fmtTempNow(b, sizeof b);
  drawRight(127, 7, b);
  snprintf(b, sizeof b, bleConnected ? "BT* %d%%" : bleOn ? "BT %d%%" : "%d%%", battPct);
  drawRight(127, 16, b);
  if (cfg[CFG_UNITS]) snprintf(b, sizeof b, "%.0f/%.0f", todayMl * ML_TO_OZ, cfg[CFG_GOAL] * ML_TO_OZ);
  else snprintf(b, sizeof b, "%d/%ld", todayMl, (long)cfg[CFG_GOAL]);
  drawRight(127, 25, b);

  // bottom: intake progress
  int pct = todayMl * 100 / max<int32_t>(1, cfg[CFG_GOAL]);
  u8g2.drawFrame(0, 29, 128, 3);
  u8g2.drawBox(1, 30, (126 * constrain(pct, 0, 100)) / 100, 1);
}

void drawMenu() {
  const Menu& m = menus[menuStack[depth]];
  uint8_t cur = cursorAt[depth];
  uint8_t first = (m.count <= 3) ? 0 : constrain((int)cur - 1, 0, (int)m.count - 3);
  bool bar = m.count > 3;
  int xr = bar ? 121 : 125;
  for (uint8_t r = 0; r < 3; r++) {
    uint8_t i = first + r;
    if (i >= m.count) break;
    int y = R0 + r * 11;
    bool sel = (i == cur);
    if (sel) { u8g2.drawBox(0, y - 8, bar ? 124 : 128, 10); u8g2.setDrawColor(0); }
    u8g2.drawStr(3, y, m.items[i].label);
    const Item& it = m.items[i];
    char v[20] = ">";
    if (it.kind == K_EDIT || it.kind == K_TOGGLE) fmtValue(it.arg, cfg[it.arg], v, sizeof v);
    drawRight(xr, y, v);
    u8g2.setDrawColor(1);
  }
  if (bar) {  // scrollbar
    int th = max(4, 32 * 3 / m.count);
    int ty = (32 - th) * cur / (m.count - 1);
    for (int y = 0; y < 32; y += 2) u8g2.drawPixel(127, y);
    u8g2.drawBox(126, ty, 2, th);
  }
}

void drawToday() {
  char b[28], a[16], g[16];
  int pct = todayMl * 100 / max<int32_t>(1, cfg[CFG_GOAL]);
  u8g2.drawStr(0, R0, "Today");
  snprintf(b, sizeof b, "%d%%", pct);
  drawRight(127, R0, b);
  fmtVol((float)todayMl, a, sizeof a);
  fmtVol((float)cfg[CFG_GOAL], g, sizeof g);
  snprintf(b, sizeof b, "%s / %s", a, g);
  u8g2.drawStr(0, R1, b);
  drawBar(0, 24, 128, 8, pct);
}

void drawHistory() {
  char b[20];
  u8g2.setFont(u8g2_font_5x7_tf);
  fmtVol((float)todayMl, b, sizeof b);
  char t[28];
  snprintf(t, sizeof t, "Last 7 days  today %s", b);
  u8g2.drawStr(0, 7, t);
  int mx = cfg[CFG_GOAL];
  for (int i = 0; i < 7; i++) mx = max(mx, history[i]);
  const int base = 31, maxH = 22;
  for (int i = 0; i < 7; i++) {
    int h = history[i] * maxH / mx;
    int x = 2 + i * 18;
    if (i == 6) u8g2.drawFrame(x, base - max(h, 1), 14, max(h, 1) + 1);  // today: outline
    else u8g2.drawBox(x, base - h, 14, h + 1);
  }
  int gy = base - cfg[CFG_GOAL] * maxH / mx;
  u8g2.setDrawColor(2);  // XOR so the goal line shows over the bars
  for (int x = 0; x < 128; x += 4) u8g2.drawPixel(x, gy);
  u8g2.setDrawColor(1);
}

void drawTemp() {
  char b[20];
  if (!tempValid) snprintf(b, sizeof b, "--");
  else if (cfg[CFG_UNITS]) snprintf(b, sizeof b, "%.1f", tempC * 9.0f / 5.0f + 32.0f);
  else snprintf(b, sizeof b, "%.1f", tempC);
  u8g2.setFont(u8g2_font_logisoso20_tn);
  u8g2.drawStr(0, 26, b);
  int w = u8g2.getStrWidth(b);
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(w + 3, 26, cfg[CFG_UNITS] ? "F" : "C");
  u8g2.setFont(u8g2_font_5x7_tf);
  char t[12];
  if (tempMax >= tempMin) {
    fmtTemp(tempMin, t, sizeof t);
    snprintf(b, sizeof b, "min %s", t);
    drawRight(127, 12, b);
    fmtTemp(tempMax, t, sizeof t);
    snprintf(b, sizeof b, "max %s", t);
    drawRight(127, 24, b);
  } else {
    drawRight(127, 12, dsOk ? "reading..." : "no probe");
  }
}

void drawEdit() {
  char b[20];
  u8g2.drawStr(0, R0, settings[editIdx].name);
  u8g2.setFont(u8g2_font_5x7_tf);
  drawRight(127, 7, "OK=save hold=cancel");
  fmtValue(editIdx, editVal, b, sizeof b);
  u8g2.setFont(u8g2_font_logisoso16_tf);
  u8g2.drawStr((128 - u8g2.getStrWidth(b)) / 2, 31, b);
  u8g2.drawStr(2, 31, "-");
  u8g2.drawStr(120, 31, "+");
}

void drawBT() {
  char b[24];
  u8g2.drawStr(0, R0, bleConnected ? "Connected" : bleOn ? "Advertising" : "Bluetooth OFF");
  if (bleConnected) snprintf(b, sizeof b, "%lu events pending", (unsigned long)(evTotal - evAcked));
  else if (bleOn) snprintf(b, sizeof b, "Stops in %lus", (unsigned long)((bleUntil - millis()) / 1000));
  else snprintf(b, sizeof b, "%s", bleName);
  u8g2.drawStr(0, R1, b);
  u8g2.drawStr(0, R2, bleConnected ? "OK = disconnect" : bleOn ? "OK = stop" : "OK = start");
}

void drawCal() {
  char b[28], v[16];
  switch (calStep) {
    case 0:
      u8g2.drawStr(0, R0, "Calibrate 1/3");
      u8g2.drawStr(0, R1, "Inner diameter");
      snprintf(b, sizeof b, "UP/DN: %ld mm  OK", (long)calDiam);
      u8g2.drawStr(0, R2, b);
      break;
    case 1:
      u8g2.drawStr(0, R0, "Calibrate 2/3");
      u8g2.drawStr(0, R1, "Empty the bottle");
      u8g2.drawStr(0, R2, "OK = measure");
      break;
    case 2:
      u8g2.drawStr(0, R0, "Calibrate 3/3");
      u8g2.drawStr(0, R1, "Fill to the full line");
      u8g2.drawStr(0, R2, "OK = measure");
      break;
    case 3:
      fmtVol(calCapacity, v, sizeof v);
      snprintf(b, sizeof b, "Capacity %s", v);
      u8g2.drawStr(0, R0, b);
      snprintf(b, sizeof b, "Height %.0f  D %ld mm", calEmpty - calFull, (long)calDiam);
      u8g2.drawStr(0, R1, b);
      u8g2.drawStr(0, R2, "OK save  hold exit");
      break;
  }
}

void drawSensors() {
  char b[28];
  if (!tofOk) snprintf(b, sizeof b, "VL53L0X not found");
  else if (distMm < 0) snprintf(b, sizeof b, "VL53 no reading");
  else snprintf(b, sizeof b, "Dist %.0f mm", distMm);
  u8g2.drawStr(0, R0, b);
  if (tempValid) {
    fmtTemp(tempC, b, sizeof b);
    char t[28];
    snprintf(t, sizeof t, "Temp %s", b);
    u8g2.drawStr(0, R1, t);
  } else {
    u8g2.drawStr(0, R1, dsOk ? "DS18B20 reading..." : "DS18B20 not found");
  }
  fmtVol(levelMl, b, sizeof b);
  char l[28];
  snprintf(l, sizeof l, "Level %s", b);
  u8g2.drawStr(0, R2, l);
}

void drawAbout() {
  char b[28];
  u8g2.drawStr(0, R0, "Smart Bottle v0.1");
  snprintf(b, sizeof b, "Batt %.2f V", 3.0f + battPct * 0.012f);
  u8g2.drawStr(0, R1, b);
  snprintf(b, sizeof b, "Heap %u KB", (unsigned)(ESP.getFreeHeap() / 1024));
  u8g2.drawStr(0, R2, b);
}

void drawClock() {
  char b[24];
  if (hasTime()) {
    time_t t = (time_t)localUnix();
    struct tm tm;
    gmtime_r(&t, &tm);
    snprintf(b, sizeof b, "%02d:%02d:%02d", tm.tm_hour, tm.tm_min, tm.tm_sec);
    u8g2.setFont(u8g2_font_logisoso16_tn);
    u8g2.drawStr(0, 18, b);
    u8g2.setFont(u8g2_font_6x10_tf);
    snprintf(b, sizeof b, "%04d-%02d-%02d", tm.tm_year + 1900, tm.tm_mon + 1, tm.tm_mday);
    u8g2.drawStr(0, R2, b);
  } else {
    u8g2.setFont(u8g2_font_logisoso16_tn);
    u8g2.drawStr(0, 18, "--:--:--");
    u8g2.setFont(u8g2_font_6x10_tf);
  }
  drawRight(127, R2, timeSet ? "synced" : timeRestored ? "approx" : "not set");
  u8g2.setFont(u8g2_font_5x7_tf);
  snprintf(b, sizeof b, "UTC%+d:%02d", tzMin / 60, abs(tzMin % 60));
  drawRight(127, 7, b);
  u8g2.setFont(u8g2_font_6x10_tf);
}

void render() {
  u8g2.clearBuffer();
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.setDrawColor(1);
  switch (screen) {
    case S_HOME:    drawHome(); break;
    case S_MENU:    drawMenu(); break;
    case S_TODAY:   drawToday(); break;
    case S_HISTORY: drawHistory(); break;
    case S_TEMP:    drawTemp(); break;
    case S_EDIT:    drawEdit(); break;
    case S_BT:      drawBT(); break;
    case S_CAL:     drawCal(); break;
    case S_ABOUT:   drawAbout(); break;
    case S_CLOCK:   drawClock(); break;
    case S_SENSORS: drawSensors(); break;
  }
  if (millis() < toastUntil) {  // overlay box
    u8g2.setFont(u8g2_font_6x10_tf);
    int w = u8g2.getStrWidth(toastMsg) + 10;
    int x = (128 - w) / 2;
    u8g2.setDrawColor(0);
    u8g2.drawBox(x - 1, 6, w + 2, 20);
    u8g2.setDrawColor(1);
    u8g2.drawFrame(x, 7, w, 18);
    u8g2.drawStr(x + 5, 19, toastMsg);
  }
  u8g2.sendBuffer();
}

// ---------- Actions ----------
// Level tracking. The level is read every 0.5 s while the display is on (every 2 s otherwise).
// When the distance has been steady for about 1.5 s the level counts as settled, and a change of
// 20 ml or more against the last settled level is a drink (drop) or a refill (rise).
// Once the lid sensor exists, this will run only after the lid closes.
void levelTick(uint32_t now) {
  static uint32_t last = 0;
  static float lastDist = -1, settledMl = -1;
  static uint8_t stable = 0;
  if (now - last < (displayOn ? 500UL : 2000UL)) return;
  last = now;

  float d = measureDistanceMm(5);
  if (d < 0) { distMm = -1; stable = 0; return; }
  distMm = d;
  levelMl = constrain(volumeMl((float)cfg[CFG_DIAM], (float)cfg[CFG_EMPTY], d), 0.0f, 3000.0f);

  stable = (lastDist > 0 && fabsf(d - lastDist) <= 3.0f) ? min<int>(stable + 1, 250) : 0;
  lastDist = d;
  if (stable < 3) return;

  if (settledMl < 0) { settledMl = levelMl; return; }
  float delta = levelMl - settledMl;
  if (delta <= -20) {
    int sip = (int)(-delta);
    todayMl += sip;
    lastDrinkMl = sip;
    history[6] = todayMl;
    addEvent(-sip, 0);
    lastDrinkMs = now;
    feedback(P_DRINK);
    toast("Drink logged");
    settledMl = levelMl;
  } else if (delta >= 20) {
    addEvent((int)delta, 0x01);
    feedback(P_REFILL);
    toast("Refilled");
    settledMl = levelMl;
  }
}

void activate(const Item& it) {
  switch (it.kind) {
    case K_SUBMENU:
      if (depth < 3) { depth++; menuStack[depth] = it.arg; cursorAt[depth] = 0; }
      break;
    case K_SCREEN:
      screen = (Screen)it.arg;
      calStep = 0;
      calDiam = cfg[CFG_DIAM];
      break;
    case K_EDIT:
      editIdx = it.arg;
      editVal = cfg[editIdx];
      screen = S_EDIT;
      break;
    case K_TOGGLE:
      cfg[it.arg] = cfg[it.arg] ? 0 : 1;
      saveCfg();
      applyCfg();
      break;
    case K_ACTION:
      feedback((Pat)it.arg);
      break;
  }
}

// ---------- Per-screen input ----------
void onHome(uint8_t b, Ev e) {
  if (e != EV_SHORT) return;
  if (b == B_OK) { screen = S_MENU; depth = 0; }
}

void onMenu(uint8_t b, Ev e) {
  const Menu& m = menus[menuStack[depth]];
  uint8_t& c = cursorAt[depth];
  if (e == EV_SHORT && b == B_UP) c = c ? c - 1 : m.count - 1;
  else if (e == EV_SHORT && b == B_DOWN) c = (c + 1) % m.count;
  else if (e == EV_SHORT && b == B_OK) activate(m.items[c]);
  else if (e == EV_LONG && b == B_OK) { if (depth > 0) depth--; else goHome(); }
}

void onEdit(uint8_t b, Ev e) {
  const Setting& s = settings[editIdx];
  if (e == EV_SHORT && b == B_UP) editVal = min<int32_t>(s.mx, editVal + s.step);
  else if (e == EV_SHORT && b == B_DOWN) editVal = max<int32_t>(s.mn, editVal - s.step);
  else if (e == EV_SHORT && b == B_OK) {
    cfg[editIdx] = editVal;
    saveCfg();
    applyCfg();
    screen = S_MENU;
    toast("Saved");
    feedback(P_OK);
    return;
  } else if (e == EV_LONG && b == B_OK) {
    applyCfg();  // undo the brightness preview
    screen = S_MENU;
    toast("Cancelled");
    return;
  }
  if (editIdx == CFG_BRIGHT)  // live preview while editing
    u8g2.setContrast(map(editVal, 10, 100, 10, 255));
}

void onPage(uint8_t b, Ev e) {  // Today, History, Temperature, About
  if (b == B_OK) screen = S_MENU;
}

void onBT(uint8_t b, Ev e) {
  if (b != B_OK) return;
  if (e == EV_SHORT) toggleBle();
  else screen = S_MENU;
}

void onCal(uint8_t b, Ev e) {
  if (e == EV_LONG && b == B_OK) { screen = S_MENU; return; }  // exit without saving
  if (e != EV_SHORT) return;

  if (calStep == 0 && b != B_OK) {  // diameter, 1 mm steps
    const Setting& s = settings[CFG_DIAM];
    if (b == B_UP) calDiam = min<int32_t>(s.mx, calDiam + 1);
    else calDiam = max<int32_t>(s.mn, calDiam - 1);
    return;
  }
  if (b != B_OK) return;

  switch (calStep) {
    case 0:
      calStep = 1;
      break;
    case 1:
      calEmpty = measureDistanceMm(9);
      if (calEmpty < 0) { toast("Sensor error"); feedback(P_ERROR); break; }
      calStep = 2;
      break;
    case 2:
      calFull = measureDistanceMm(9);
      if (calFull < 0) { toast("Sensor error"); feedback(P_ERROR); break; }
      if (calFull < MIN_RANGE_MM) { toast("Too close to sensor"); feedback(P_ERROR); break; }
      if (calEmpty - calFull < 20) { toast("Check readings"); calStep = 1; break; }
      calCapacity = volumeMl((float)calDiam, calEmpty, calFull);
      calStep = 3;
      break;
    case 3:
      cfg[CFG_DIAM] = calDiam;
      cfg[CFG_EMPTY] = (int32_t)lroundf(calEmpty);
      cfg[CFG_FULL] = (int32_t)lroundf(calFull);
      cfg[CFG_BOTTLE] = constrain((int32_t)lroundf(calCapacity / 10.0f) * 10,
                                  settings[CFG_BOTTLE].mn, settings[CFG_BOTTLE].mx);
      levelMl = min<float>(levelMl, cfg[CFG_BOTTLE]);
      saveCfg();
      screen = S_MENU;
      toast("Calibration saved");
      feedback(P_OK);
      break;
  }
}

void handleEvent(uint8_t b, Ev e) {
  Serial.printf("button %u %s\n", b, e == EV_LONG ? "long" : "short");

  if (b == B_DOWN && e == EV_LONG) { toggleBle(); return; }  // BLE shortcut

  switch (screen) {
    case S_HOME:    onHome(b, e); break;
    case S_MENU:    onMenu(b, e); break;
    case S_EDIT:    onEdit(b, e); break;
    case S_BT:      onBT(b, e); break;
    case S_CAL:     onCal(b, e); break;
    default:        onPage(b, e); break;
  }
}

// ---------- Arduino entry points ----------
void setup() {
  Serial.begin(115200);
  for (auto& bt : buttons) pinMode(bt.pin, INPUT_PULLUP);
  Serial.printf("[%lu ms] setup start\n", millis());
  loadCfg();
  feedbackInit();
  Serial.printf("[%lu ms] cfg and feedback done\n", millis());
  u8g2.begin();
  u8g2.setBusClock(400000);
  Serial.printf("[%lu ms] display done\n", millis());
  applyCfg();
  sensorsInit();
  restoreClock();
  bleInit();
  lastActivity = millis();
  Serial.println("menu test ready");
}

void loop() {
  uint32_t now = millis();

  for (uint8_t i = 0; i < 3; i++) {
    Ev e = buttons[i].update(now);
    if (e == EV_NONE) continue;
    lastActivity = now;
    if (!displayOn) {  // first press only wakes the display
      u8g2.setPowerSave(0);
      displayOn = true;
      dirty = true;
      continue;
    }
    feedback(P_CLICK);  // specific patterns started by handleEvent override this
    handleEvent(i, e);
    dirty = true;
  }

  tempTick(now);
  levelTick(now);

  bleLoop(now);
  clockTick(now);
  reminderTick(now);
  feedbackTick(now);

  // display timeout
  if (displayOn && now - lastActivity > (uint32_t)cfg[CFG_TIMEOUT] * 1000UL) {
    displayOn = false;
    u8g2.setPowerSave(1);
    goHome();
  }

  if (displayOn && (dirty || now - lastDraw >= REFRESH_MS)) {
    render();
    lastDraw = now;
    dirty = false;
  }
  delay(5);
}
