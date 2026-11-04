// Smart water bottle firmware for an ESP32-S3 Super Mini with a 128x64 OLED.
// Level comes from a VL53L0X (I2C), temperature from a DS18B20 (GPIO1). The battery percentage
// and the history before today are still placeholders.
//
// Buttons (to GND, internal pull-ups):
//   GPIO10 = UP    short: up / +value
//                  long : lock or unlock logging (pauses drink and refill logging)
//   GPIO11 = DOWN  short: down / -value
//                  long : start or stop Bluetooth (works on every screen)
//   GPIO12 = OK    short: select / save      (Home: open menu)
//                  long : back / cancel
// When the display turns off the keys lock (setting Key lock). While locked, a press only shows
// the unlock hint; hold OK for 2.5 s to unlock.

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
constexpr uint8_t PIN_BUZZER = 3;   // through an NPN transistor, see README
constexpr uint8_t PIN_MOTOR = 13;   // vibration motor through an NPN transistor + flyback diode
#define BUZZER_PASSIVE 1            // 1 = passive buzzer (driven with a tone), 0 = active buzzer (on/off)
constexpr uint8_t BUZZER_LEDC_CH = 0;

// ---------- Timing ----------
constexpr uint16_t DEBOUNCE_MS = 30;
constexpr uint16_t LONG_MS = 600;
constexpr uint32_t BLE_WINDOW_MS = 60000;
constexpr uint32_t TOAST_MS = 1500;
constexpr uint32_t REFRESH_MS = 500;  // periodic redraw for live values

// Display selection (build flags, see platformio.ini):
//   default                       128x64 SSD1306, full layouts
//   -DDISPLAY_128X32              0.91" 128x32 SSD1306, compact layouts (rotated 180 degrees)
//   -DDISPLAY_128X32 -DDISPLAY_PREVIEW_ON_64
//                                 compact layouts on a 128x64 panel (they fill the top half),
//                                 to try the 128x32 screens before that display is fitted
//   -DDISPLAY_ROTATION=U8G2_R0 / U8G2_R2   overrides the rotation
#ifdef DISPLAY_128X32
  #define DISPLAY_32 1
#else
  #define DISPLAY_32 0
#endif
#if DISPLAY_32 && !defined(DISPLAY_PREVIEW_ON_64)
  #ifndef DISPLAY_ROTATION
    #define DISPLAY_ROTATION U8G2_R2
  #endif
  U8G2_SSD1306_128X32_UNIVISION_F_HW_I2C u8g2(DISPLAY_ROTATION, U8X8_PIN_NONE, PIN_SCL, PIN_SDA);
#else
  #ifndef DISPLAY_ROTATION
    #define DISPLAY_ROTATION U8G2_R0
  #endif
  U8G2_SSD1306_128X64_NONAME_F_HW_I2C u8g2(DISPLAY_ROTATION, U8X8_PIN_NONE, PIN_SCL, PIN_SDA);
#endif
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
  CFG_DIAM, CFG_EMPTY, CFG_FULL, CFG_SOUND, CFG_HAPTIC, CFG_LOCKMIN, CFG_KEYLOCK, CFG_MEASURE, CFG_COUNT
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
  {"lockmin",  "Auto-unlock",       10,    0,   60,   5},  // minutes, 0 = never
  {"keylock",  "Key lock",           1,    0,    1,   1},  // lock the buttons when the display turns off
  {"measure",  "Measure every",      2,    1,   30,   1},  // minutes between level measurements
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
enum Pat : uint8_t { P_CLICK, P_OK, P_CONNECT, P_DISCONNECT, P_DRINK, P_REFILL, P_ERROR, P_REMIND, P_FIND, P_COUNT };

struct Step { uint16_t freq; bool motor; uint16_t ms; };  // freq 0 = silent
struct Pattern { const Step* steps; uint8_t n; };

const Step stClick[]      = {{2400, true, 20}};
const Step stOk[]         = {{1800, false, 60}, {0, false, 40}, {2400, true, 90}};
const Step stConnect[]    = {{2000, false, 80}, {0, false, 60}, {2600, true, 130}};
const Step stDisconnect[] = {{2600, false, 80}, {0, false, 60}, {1800, true, 130}};
const Step stDrink[]      = {{2200, true, 70}};
const Step stRefill[]     = {{1800, true, 60}, {0, false, 50}, {2200, true, 60}, {0, false, 50}, {2600, true, 90}};
const Step stError[]      = {{400, true, 200}, {0, false, 80}, {400, true, 200}};
// "Find my bottle": alternating high and low beeps for about 3 s, sound only. It follows the Sound
// setting (silent if sound is off) and is played by the non-blocking pattern player.
const Step stFind[]       = {{2200, false, 250}, {0, false, 120}, {3200, false, 250}, {0, false, 120},
                             {2200, false, 250}, {0, false, 120}, {3200, false, 250}, {0, false, 120},
                             {2200, false, 250}, {0, false, 120}, {3200, false, 250}, {0, false, 120},
                             {2200, false, 250}, {0, false, 120}, {3200, false, 250}};
const Step stRemind[]     = {{2000, true, 150}, {0, false, 100}, {2000, true, 150}, {0, false, 100}, {2000, true, 350}};

#define PAT(a) {a, (uint8_t)(sizeof(a) / sizeof(Step))}
const Pattern patterns[P_COUNT] = {PAT(stClick), PAT(stOk), PAT(stConnect), PAT(stDisconnect),
                                   PAT(stDrink), PAT(stRefill), PAT(stError), PAT(stRemind), PAT(stFind)};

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
  if (tofOk) tof.setMeasurementTimingBudget(100000);  // about 100 ms per reading: slower but less noisy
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

// A burst of readings for logging (about 1.6 s). Returns the average distance in mm of the middle
// half of the readings (the outliers on both sides are thrown away) and, in `spread`, the distance
// between the quarter points. A large spread means the water is moving or the target is poor.
float measureBurst(float& spread) {
  spread = 99;
  if (!tofOk) return -1;
  float v[20];
  uint8_t n = 0;
  for (uint8_t i = 0; i < 16; i++) {
    uint16_t r = tof.readRangeSingleMillimeters();
    if (!tof.timeoutOccurred() && r < 2000) v[n++] = r;
  }
  if (n < 9) return -1;
  for (uint8_t i = 1; i < n; i++)
    for (uint8_t j = i; j > 0 && v[j] < v[j - 1]; j--) { float t = v[j]; v[j] = v[j - 1]; v[j - 1] = t; }
  uint8_t lo = n / 4, hi = (3 * n) / 4;
  float sum = 0;
  for (uint8_t i = lo; i < hi; i++) sum += v[i];
  spread = v[hi] - v[lo];
  return sum / (hi - lo);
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
    case CFG_HAPTIC:
    case CFG_KEYLOCK:  snprintf(b, n, "%s", v ? "ON" : "OFF"); break;
    case CFG_INTERVAL:
    case CFG_MEASURE:  snprintf(b, n, "%ld min", (long)v); break;
    case CFG_LOCKMIN:  if (v) snprintf(b, n, "%ld min", (long)v); else snprintf(b, n, "never"); break;
    case CFG_DIAM:
    case CFG_EMPTY:
    case CFG_FULL:     snprintf(b, n, "%ld mm", (long)v); break;
    default:           b[0] = 0;
  }
}

// ---------- Menu model ----------
enum Screen : uint8_t { S_HOME, S_MENU, S_TODAY, S_HISTORY, S_TEMP, S_EDIT, S_BT, S_CAL, S_ABOUT, S_CLOCK, S_SENSORS };
enum Kind : uint8_t { K_SUBMENU, K_SCREEN, K_EDIT, K_TOGGLE, K_ACTION };
enum Act : uint8_t { A_TEST_ALERT, A_TOGGLE_LOCK, A_UNDO, A_LOCK_KEYS, A_MEASURE_NOW };
enum MenuId : uint8_t { M_MAIN, M_REMIND, M_SETTINGS, M_ALERTS };

struct Item { const char* label; Kind kind; uint8_t arg; };
struct Menu { const char* title; const Item* items; uint8_t count; };

const Item mainItems[] = {
  {"Today",       K_SCREEN,  S_TODAY},
  {"Measure now", K_ACTION, A_MEASURE_NOW},
  {"Lock logging", K_ACTION, A_TOGGLE_LOCK},
  {"Undo last drink", K_ACTION, A_UNDO},
  {"Lock keys now", K_ACTION, A_LOCK_KEYS},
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
  {"Auto-unlock", K_EDIT,   CFG_LOCKMIN},
  {"Key lock",    K_TOGGLE, CFG_KEYLOCK},
  {"Measure every", K_EDIT, CFG_MEASURE},
};
const Item alertsItems[] = {
  {"Sound (buzzer)", K_TOGGLE, CFG_SOUND},
  {"Haptics",        K_TOGGLE, CFG_HAPTIC},
  {"Test alert",     K_ACTION, A_TEST_ALERT},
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

// ---------- Logging lock ----------
// While locked the bottle still measures and shows the level, but it records no drinks or
// refills, so pouring water out, cleaning or passing the bottle on cannot create wrong entries.
// On unlock the level at that moment becomes the new baseline.
bool logLocked = false;
uint32_t lockedAt = 0;

void setLock(bool on) {
  if (on == logLocked) return;
  logLocked = on;
  lockedAt = millis();
  toast(on ? "Logging locked" : "Logging unlocked");
  feedback(on ? P_OK : P_DISCONNECT);
}

// Once a second: unlock by itself after the Auto-unlock time, so it cannot stay locked by accident.
void lockTick(uint32_t now) {
  static uint32_t last = 0;
  if (now - last < 1000) return;
  last = now;
  if (logLocked && cfg[CFG_LOCKMIN] > 0 && now - lockedAt >= (uint32_t)cfg[CFG_LOCKMIN] * 60000UL) setLock(false);
}

// ---------- Key lock ----------
// When the display turns off the buttons lock, so a press in a bag or a pocket does nothing.
// A press only lights the screen for a moment with a hint; holding OK for UNLOCK_HOLD_MS unlocks.
constexpr uint32_t UNLOCK_HOLD_MS = 2500;
constexpr uint32_t LOCKED_SCREEN_MS = 2500;  // how long the screen stays on after a press while locked
bool keysLocked = false;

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
              (uint16_t)todayMl, (uint16_t)cfg[CFG_GOAL], (uint8_t)((timeSet ? 1 : 0) | (clockNeedsSync() ? 2 : 0) | (logLocked ? 4 : 0))};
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
    case 0x06:  // find my bottle: a distinct, bounded beep pattern (follows the Sound setting)
      feedback(P_FIND);
      break;
    case 0x05:  // lock (1) or unlock (0) logging
      if (cmdLen >= 2) setLock(cmdBuf[1] != 0);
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
  if (!cfg[CFG_REMIND] || logLocked || todayMl >= cfg[CFG_GOAL]) return;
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

// ---------- Drawing ----------
constexpr int SW = 128, SH = DISPLAY_32 ? 32 : 64;

void drawRight(int xr, int y, const char* s) {
  u8g2.drawStr(xr - u8g2.getStrWidth(s), y, s);
}

void drawCenter(int y, const char* s) {
  u8g2.drawStr((SW - u8g2.getStrWidth(s)) / 2, y, s);
}

void drawBar(int x, int y, int w, int h, int pct) {
  pct = constrain(pct, 0, 100);
  u8g2.drawFrame(x, y, w, h);
  int fill = (w - 4) * pct / 100;
  if (fill > 0 && h > 4) u8g2.drawBox(x + 2, y + 2, fill, h - 4);
  else if (fill > 0) u8g2.drawBox(x + 1, y + 1, (w - 2) * pct / 100, h - 2);
}

// Title on the left, optional note on the right, a rule underneath.
void header(const char* title, const char* note = nullptr) {
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(2, 9, title);
  if (note) drawRight(SW - 2, 9, note);
  u8g2.drawHLine(0, 12, SW);
}

void drawBattery(int x, int y, int pct) {  // 18 x 8 icon
  u8g2.drawFrame(x, y, 16, 8);
  u8g2.drawBox(x + 16, y + 2, 2, 4);
  int f = 12 * constrain(pct, 0, 100) / 100;
  if (f > 0) u8g2.drawBox(x + 2, y + 2, f, 4);
}

void drawBottle(int x, int y, int pct) {  // 24 wide, 34 tall, filled from the bottom
  u8g2.drawFrame(x + 6, y, 12, 5);              // neck
  u8g2.drawRFrame(x, y + 5, 24, 29, 3);         // body
  int fillH = 25 * constrain(pct, 0, 100) / 100;
  if (fillH > 0) u8g2.drawBox(x + 2, y + 5 + 27 - fillH, 20, fillH);
}

#if DISPLAY_32
// ---- Compact layouts for the 128x32 display: three rows of 6x10 text (baselines R0, R1, R2) ----

void drawHome() {
  char b[28];
  // left: big level number
  if (cfg[CFG_UNITS]) snprintf(b, sizeof b, "%.0f", levelMl * ML_TO_OZ);
  else snprintf(b, sizeof b, "%.0f", levelMl);
  u8g2.setFont(u8g2_font_logisoso20_tn);
  u8g2.drawStr(0, 26, b);
  int w = u8g2.getStrWidth(b);
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(w + 3, 26, cfg[CFG_UNITS] ? "oz" : "ml");

  // right: temperature, status (lock, Bluetooth, battery), intake / goal
  u8g2.setFont(u8g2_font_5x7_tf);
  fmtTempNow(b, sizeof b);
  drawRight(127, 7, b);
  snprintf(b, sizeof b, "%s%s%d%%", logLocked ? "L " : "", bleConnected ? "BT* " : bleOn ? "BT " : "", battPct);
  drawRight(127, 16, b);
  if (cfg[CFG_UNITS]) snprintf(b, sizeof b, "%.0f/%.0f", todayMl * ML_TO_OZ, cfg[CFG_GOAL] * ML_TO_OZ);
  else snprintf(b, sizeof b, "%d/%ld", todayMl, (long)cfg[CFG_GOAL]);
  drawRight(127, 25, b);

  // bottom: intake progress line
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
  u8g2.setFont(u8g2_font_6x10_tf);
  for (uint8_t r = 0; r < 3; r++) {
    uint8_t i = first + r;
    if (i >= m.count) break;
    int y = R0 + r * 11;
    bool sel = (i == cur);
    if (sel) { u8g2.drawBox(0, y - 8, bar ? 124 : 128, 10); u8g2.setDrawColor(0); }
    u8g2.drawStr(3, y, m.items[i].label);
    const Item& it = m.items[i];
    char v[20] = ">";
    if (it.kind == K_ACTION && it.arg == A_TOGGLE_LOCK) snprintf(v, sizeof v, "%s", logLocked ? "ON" : "OFF");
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
  u8g2.setFont(u8g2_font_6x10_tf);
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
  char b[20], t[28];
  u8g2.setFont(u8g2_font_5x7_tf);
  fmtVol((float)todayMl, b, sizeof b);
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
  char b[20], t[12];
  if (!tempValid) snprintf(b, sizeof b, "--");
  else if (cfg[CFG_UNITS]) snprintf(b, sizeof b, "%.1f", tempC * 9.0f / 5.0f + 32.0f);
  else snprintf(b, sizeof b, "%.1f", tempC);
  u8g2.setFont(u8g2_font_logisoso20_tn);
  u8g2.drawStr(0, 26, b);
  int w = u8g2.getStrWidth(b);
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(w + 3, 26, cfg[CFG_UNITS] ? "F" : "C");
  u8g2.setFont(u8g2_font_5x7_tf);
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
  u8g2.setFont(u8g2_font_6x10_tf);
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
  char b[28];
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(0, R0, bleConnected ? "Connected" : bleOn ? "Advertising" : "Bluetooth OFF");
  if (bleConnected) snprintf(b, sizeof b, "%lu events pending", (unsigned long)(evTotal - evAcked));
  else if (bleOn) snprintf(b, sizeof b, "stops in %lus", (unsigned long)((bleUntil - millis()) / 1000));
  else snprintf(b, sizeof b, "%s", bleName);
  u8g2.drawStr(0, R1, b);
  u8g2.drawStr(0, R2, bleConnected ? "OK = disconnect" : bleOn ? "OK = stop" : "OK = start");
}

void drawCal() {
  char b[28], v[16];
  u8g2.setFont(u8g2_font_6x10_tf);
  switch (calStep) {
    case 0:
      u8g2.drawStr(0, R0, "Calibrate 1/3");
      u8g2.drawStr(0, R1, "Inner diameter");
      snprintf(b, sizeof b, "UP/DN: %ld mm  OK", (long)calDiam);
      u8g2.drawStr(0, R2, b);
      break;
    case 1:
    case 2:
      u8g2.drawStr(0, R0, calStep == 1 ? "Calibrate 2/3" : "Calibrate 3/3");
      u8g2.drawStr(0, R1, calStep == 1 ? "Empty the bottle" : "Fill to the full line");
      if (distMm > 0) snprintf(b, sizeof b, "%.0f mm  OK measure", distMm);
      else snprintf(b, sizeof b, "no reading");
      u8g2.drawStr(0, R2, b);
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
  char b[28], v[24];
  u8g2.setFont(u8g2_font_6x10_tf);
  if (!tofOk) snprintf(b, sizeof b, "VL53L0X not found");
  else if (distMm < 0) snprintf(b, sizeof b, "VL53 no reading");
  else snprintf(b, sizeof b, "Dist %.0f mm", distMm);
  u8g2.drawStr(0, R0, b);
  if (tempValid) {
    fmtTemp(tempC, v, sizeof v);
    snprintf(b, sizeof b, "Temp %s", v);
  } else {
    snprintf(b, sizeof b, "%s", dsOk ? "DS18B20 reading..." : "DS18B20 not found");
  }
  u8g2.drawStr(0, R1, b);
  fmtVol(levelMl, v, sizeof v);
  snprintf(b, sizeof b, "Level %s", v);
  u8g2.drawStr(0, R2, b);
}

void drawAbout() {
  char b[28];
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(0, R0, "Smart Bottle v0.3");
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

void drawKeyLock() {
  u8g2.drawRFrame(9, 3, 12, 14, 5);   // padlock shackle
  u8g2.drawBox(4, 12, 22, 17);        // body
  u8g2.setDrawColor(0);
  u8g2.drawDisc(15, 19, 2);           // keyhole
  u8g2.drawBox(14, 19, 2, 6);
  u8g2.setDrawColor(1);
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(34, 11, "KEYS LOCKED");
  Button& ok = buttons[B_OK];
  if (ok.stable) {                    // progress while OK is held
    drawBar(34, 18, 90, 9, (int)((millis() - ok.downAt) * 100UL / UNLOCK_HOLD_MS));
  } else {
    u8g2.drawStr(34, 24, "hold OK to unlock");
  }
}

#else
void drawHome() {
  char b[32], a[16], g[16];
  u8g2.setFont(u8g2_font_6x10_tf);
  fmtTempNow(b, sizeof b);
  u8g2.drawStr(0, 9, b);
  if (bleConnected) {          // filled badge = connected
    u8g2.drawBox(52, 0, 16, 11);
    u8g2.setDrawColor(0);
    u8g2.drawStr(54, 9, "BT");
    u8g2.setDrawColor(1);
  } else if (bleOn) {          // outlined badge = advertising
    u8g2.drawFrame(52, 0, 16, 11);
    u8g2.drawStr(54, 9, "BT");
  }
  if (logLocked) {  // padlock
    u8g2.drawRFrame(74, 0, 7, 8, 2);
    u8g2.drawBox(72, 5, 11, 7);
  }
  snprintf(b, sizeof b, "%d%%", battPct);
  drawRight(104, 9, b);
  drawBattery(108, 1, battPct);
  u8g2.drawHLine(0, 12, SW);

  // level, big, with a bottle gauge on the right
  if (cfg[CFG_UNITS]) snprintf(b, sizeof b, "%.0f", levelMl * ML_TO_OZ);
  else snprintf(b, sizeof b, "%.0f", levelMl);
  u8g2.setFont(u8g2_font_logisoso24_tn);
  u8g2.drawStr(0, 40, b);
  int w = u8g2.getStrWidth(b);
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(w + 4, 40, cfg[CFG_UNITS] ? "oz" : "ml");
  int levelPct = (int)(levelMl * 100 / max<int32_t>(1, cfg[CFG_BOTTLE]));
  drawBottle(98, 15, levelPct);

  u8g2.setFont(u8g2_font_5x7_tf);
  fmtVol((float)cfg[CFG_BOTTLE], g, sizeof g);
  if (logLocked) snprintf(b, sizeof b, "LOCKED: not logging");
  else snprintf(b, sizeof b, "%d%% of %s", levelPct, g);
  u8g2.drawStr(0, 49, b);

  // today's intake against the goal
  drawBar(0, 52, 94, 5, todayMl * 100 / max<int32_t>(1, cfg[CFG_GOAL]));
  fmtVol((float)todayMl, a, sizeof a);
  fmtVol((float)cfg[CFG_GOAL], g, sizeof g);
  snprintf(b, sizeof b, "Today %s / %s", a, g);
  u8g2.drawStr(0, 63, b);
}

void drawMenu() {
  const Menu& m = menus[menuStack[depth]];
  uint8_t cur = cursorAt[depth];
  char n[12];
  snprintf(n, sizeof n, "%u/%u", (unsigned)(cur + 1), (unsigned)m.count);
  header(m.title, n);
  const int rows = 4, top0 = 14, rh = 12;
  uint8_t first = (m.count <= rows) ? 0 : constrain((int)cur - 1, 0, (int)m.count - rows);
  bool bar = m.count > rows;
  int xr = bar ? 121 : 125;
  u8g2.setFont(u8g2_font_6x10_tf);
  for (uint8_t r = 0; r < rows; r++) {
    uint8_t i = first + r;
    if (i >= m.count) break;
    int top = top0 + r * rh, y = top + 9;
    bool sel = (i == cur);
    if (sel) { u8g2.drawBox(0, top, bar ? 124 : 128, rh); u8g2.setDrawColor(0); }
    u8g2.drawStr(4, y, m.items[i].label);
    const Item& it = m.items[i];
    char v[20] = ">";
    if (it.kind == K_ACTION && it.arg == A_TOGGLE_LOCK) snprintf(v, sizeof v, "%s", logLocked ? "ON" : "OFF");
    if (it.kind == K_EDIT || it.kind == K_TOGGLE) fmtValue(it.arg, cfg[it.arg], v, sizeof v);
    drawRight(xr, y, v);
    u8g2.setDrawColor(1);
  }
  if (bar) {  // scrollbar
    int span = SH - top0;
    int th = max(4, span * rows / m.count);
    int ty = top0 + (span - th) * cur / (m.count - 1);
    for (int y = top0; y < SH; y += 2) u8g2.drawPixel(127, y);
    u8g2.drawBox(126, ty, 2, th);
  }
}

void drawToday() {
  char b[32], a[16], g[16];
  int pct = todayMl * 100 / max<int32_t>(1, cfg[CFG_GOAL]);
  header("Today");
  if (cfg[CFG_UNITS]) snprintf(b, sizeof b, "%.0f", todayMl * ML_TO_OZ);
  else snprintf(b, sizeof b, "%d", todayMl);
  u8g2.setFont(u8g2_font_logisoso20_tn);
  u8g2.drawStr(4, 38, b);
  int w = u8g2.getStrWidth(b);
  fmtVol((float)cfg[CFG_GOAL], g, sizeof g);
  snprintf(b, sizeof b, "of %s", g);
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(w + 10, 38, b);
  drawBar(0, 44, SW, 10, pct);
  u8g2.setFont(u8g2_font_5x7_tf);
  snprintf(b, sizeof b, "%d%% of goal", pct);
  u8g2.drawStr(2, 63, b);
  fmtVol((float)lastDrinkMl, a, sizeof a);
  snprintf(b, sizeof b, "last drink %s", a);
  drawRight(SW - 2, 63, b);
}

void drawHistory() {
  char b[16];
  fmtVol((float)todayMl, b, sizeof b);
  header("Last 7 days");
  int mx = cfg[CFG_GOAL];
  for (int i = 0; i < 7; i++) mx = max(mx, history[i]);
  const int base = 54, maxH = 38;
  for (int i = 0; i < 7; i++) {
    int h = history[i] * maxH / mx;
    int x = 3 + i * 18;
    if (i == 6) u8g2.drawFrame(x, base - max(h, 1), 14, max(h, 1) + 1);  // today: outline
    else u8g2.drawBox(x, base - h, 14, h + 1);
  }
  int gy = base - cfg[CFG_GOAL] * maxH / mx;
  u8g2.setDrawColor(2);  // XOR so the goal line shows over the bars
  for (int x = 0; x < SW; x += 4) u8g2.drawPixel(x, gy);
  u8g2.setDrawColor(1);
  u8g2.setFont(u8g2_font_5x7_tf);
  for (int i = 0; i < 7; i++) {
    char d[4];
    if (i == 6) snprintf(d, sizeof d, "T");
    else snprintf(d, sizeof d, "-%d", 6 - i);
    u8g2.drawStr(3 + i * 18 + (i == 6 ? 5 : 2), 63, d);
  }
}

void drawThermometer(int x, int y, float c) {  // 12 wide, 38 tall
  u8g2.drawRFrame(x + 3, y, 7, 28, 3);
  u8g2.drawDisc(x + 6, y + 32, 5);
  int h = (int)(22 * constrain(c, 0.0f, 60.0f) / 60.0f);
  u8g2.drawBox(x + 5, y + 26 - h, 3, h + 3);
}

void drawTemp() {
  char b[24], t[12];
  header("Temperature");
  if (!tempValid) snprintf(b, sizeof b, "--");
  else if (cfg[CFG_UNITS]) snprintf(b, sizeof b, "%.1f", tempC * 9.0f / 5.0f + 32.0f);
  else snprintf(b, sizeof b, "%.1f", tempC);
  u8g2.setFont(u8g2_font_logisoso28_tn);
  u8g2.drawStr(4, 46, b);
  int w = u8g2.getStrWidth(b);
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(w + 8, 46, cfg[CFG_UNITS] ? "F" : "C");
  if (tempValid) drawThermometer(108, 16, tempC);
  if (tempMax >= tempMin) {
    fmtTemp(tempMin, t, sizeof t);
    snprintf(b, sizeof b, "min %s", t);
    u8g2.drawStr(2, 62, b);
    fmtTemp(tempMax, t, sizeof t);
    snprintf(b, sizeof b, "max %s", t);
    drawRight(SW - 2, 62, b);
  } else {
    u8g2.drawStr(2, 62, dsOk ? "reading..." : "no probe found");
  }
}

void drawEdit() {
  char b[24];
  const Setting& s = settings[editIdx];
  header(s.name);
  fmtValue(editIdx, editVal, b, sizeof b);
  u8g2.setFont(u8g2_font_logisoso20_tf);
  drawCenter(40, b);
  if (s.mx > s.mn) drawBar(8, 44, 112, 7, (int)((editVal - s.mn) * 100L / (s.mx - s.mn)));
  u8g2.setFont(u8g2_font_5x7_tf);
  drawCenter(58, "UP/DOWN change  OK save");
  drawCenter(64, "hold OK = cancel");
}

void drawBT() {
  char b[32];
  header("Bluetooth");
  u8g2.setFont(u8g2_font_helvB12_tf);
  u8g2.drawStr(4, 33, bleConnected ? "Connected" : bleOn ? "Advertising" : "Off");
  u8g2.setFont(u8g2_font_6x10_tf);
  if (bleConnected) snprintf(b, sizeof b, "%lu events pending", (unsigned long)(evTotal - evAcked));
  else if (bleOn) snprintf(b, sizeof b, "stops in %lus", (unsigned long)((bleUntil - millis()) / 1000));
  else snprintf(b, sizeof b, "not advertising");
  u8g2.drawStr(4, 46, b);
  u8g2.setFont(u8g2_font_5x7_tf);
  u8g2.drawStr(4, 55, bleName);
  drawRight(SW - 2, 63, bleConnected ? "OK = disconnect" : bleOn ? "OK = stop" : "OK = start");
}

void drawCal() {
  char b[32], v[16];
  snprintf(b, sizeof b, "%d / 3", calStep < 3 ? calStep + 1 : 3);
  header("Calibrate", b);
  u8g2.setFont(u8g2_font_6x10_tf);
  switch (calStep) {
    case 0:
      drawCenter(26, "Inner diameter");
      snprintf(b, sizeof b, "%ld mm", (long)calDiam);
      u8g2.setFont(u8g2_font_logisoso20_tf);
      drawCenter(52, b);
      u8g2.setFont(u8g2_font_5x7_tf);
      drawCenter(63, "UP/DOWN change  OK next");
      break;
    case 1:
    case 2:
      drawCenter(26, calStep == 1 ? "Empty the bottle" : "Fill to the full line");
      if (distMm > 0) snprintf(b, sizeof b, "%.0f mm", distMm);
      else snprintf(b, sizeof b, "no reading");
      u8g2.setFont(u8g2_font_logisoso20_tf);
      drawCenter(52, b);
      u8g2.setFont(u8g2_font_5x7_tf);
      drawCenter(63, "OK measure  hold OK exit");
      break;
    case 3:
      fmtVol(calCapacity, v, sizeof v);
      drawCenter(26, "Capacity");
      u8g2.setFont(u8g2_font_logisoso20_tf);
      drawCenter(50, v);
      u8g2.setFont(u8g2_font_5x7_tf);
      snprintf(b, sizeof b, "height %.0f   dia %ld mm", calEmpty - calFull, (long)calDiam);
      drawCenter(58, b);
      drawCenter(64, "OK save  hold OK exit");
      break;
  }
}

void drawSensors() {
  char b[32], v[24];
  header("Sensor test");
  u8g2.setFont(u8g2_font_6x10_tf);
  if (!tofOk) snprintf(b, sizeof b, "VL53L0X: not found");
  else if (distMm < 0) snprintf(b, sizeof b, "VL53L0X: no reading");
  else snprintf(b, sizeof b, "VL53L0X: %.0f mm", distMm);
  u8g2.drawStr(4, 25, b);
  if (tempValid) {
    fmtTemp(tempC, v, sizeof v);
    snprintf(b, sizeof b, "DS18B20: %s", v);
  } else {
    snprintf(b, sizeof b, "DS18B20: %s", dsOk ? "reading..." : "not found");
  }
  u8g2.drawStr(4, 37, b);
  fmtVol(levelMl, v, sizeof v);
  snprintf(b, sizeof b, "Level:   %s", v);
  u8g2.drawStr(4, 49, b);
  u8g2.setFont(u8g2_font_5x7_tf);
  snprintf(b, sizeof b, "empty %ld mm  full %ld mm", (long)cfg[CFG_EMPTY], (long)cfg[CFG_FULL]);
  u8g2.drawStr(4, 61, b);
}

void drawAbout() {
  char b[32];
  header("About");
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.drawStr(4, 25, "Smart Bottle v0.3");
  snprintf(b, sizeof b, "Battery  %.2f V", 3.0f + battPct * 0.012f);
  u8g2.drawStr(4, 37, b);
  snprintf(b, sizeof b, "Heap     %u KB", (unsigned)(ESP.getFreeHeap() / 1024));
  u8g2.drawStr(4, 49, b);
  uint32_t up = millis() / 1000;
  snprintf(b, sizeof b, "Uptime   %02lu:%02lu:%02lu", (unsigned long)(up / 3600), (unsigned long)(up / 60 % 60), (unsigned long)(up % 60));
  u8g2.drawStr(4, 61, b);
}

void drawClock() {
  char b[32];
  header("Clock");
  if (hasTime()) {
    time_t t = (time_t)localUnix();
    struct tm tm;
    gmtime_r(&t, &tm);
    snprintf(b, sizeof b, "%02d:%02d:%02d", tm.tm_hour, tm.tm_min, tm.tm_sec);
    u8g2.setFont(u8g2_font_logisoso24_tn);
    drawCenter(42, b);
    u8g2.setFont(u8g2_font_6x10_tf);
    snprintf(b, sizeof b, "%04d-%02d-%02d", tm.tm_year + 1900, tm.tm_mon + 1, tm.tm_mday);
    drawCenter(54, b);
  } else {
    u8g2.setFont(u8g2_font_logisoso24_tn);
    drawCenter(42, "--:--:--");
    u8g2.setFont(u8g2_font_6x10_tf);
    drawCenter(54, "connect phone to set");
  }
  u8g2.setFont(u8g2_font_5x7_tf);
  u8g2.drawStr(2, 63, timeSet ? "synced" : timeRestored ? "approximate" : "not set");
  snprintf(b, sizeof b, "UTC%+d:%02d", tzMin / 60, abs(tzMin % 60));
  drawRight(SW - 2, 63, b);
}

void drawKeyLock() {
  u8g2.setFont(u8g2_font_6x10_tf);
  drawCenter(10, "KEYS LOCKED");
  u8g2.drawRFrame(54, 16, 20, 18, 7);   // shackle
  u8g2.drawBox(48, 26, 32, 20);         // body
  u8g2.setDrawColor(0);
  u8g2.drawDisc(64, 34, 3);             // keyhole
  u8g2.drawBox(63, 34, 3, 8);
  u8g2.setDrawColor(1);
  Button& ok = buttons[B_OK];
  if (ok.stable) {                      // progress while OK is held
    drawBar(8, 50, 112, 6, (int)((millis() - ok.downAt) * 100UL / UNLOCK_HOLD_MS));
  } else {
    drawCenter(58, "hold OK to unlock");
  }
}

#endif  // DISPLAY_32

void render() {
  u8g2.clearBuffer();
  u8g2.setFont(u8g2_font_6x10_tf);
  u8g2.setDrawColor(1);
  if (keysLocked && millis() >= toastUntil) {
    drawKeyLock();
  } else switch (screen) {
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
  if (millis() < toastUntil) {  // message box in the middle of the screen
    u8g2.setFont(u8g2_font_6x10_tf);
#if DISPLAY_32
    int w = u8g2.getStrWidth(toastMsg) + 10;
    int x = (SW - w) / 2;
    u8g2.setDrawColor(0);
    u8g2.drawBox(x - 1, 6, w + 2, 20);
    u8g2.setDrawColor(1);
    u8g2.drawFrame(x, 7, w, 18);
    u8g2.drawStr(x + 5, 19, toastMsg);
#else
    int w = u8g2.getStrWidth(toastMsg) + 14;
    int x = (SW - w) / 2;
    u8g2.setDrawColor(0);
    u8g2.drawBox(x - 2, 20, w + 4, 26);
    u8g2.setDrawColor(1);
    u8g2.drawRFrame(x, 22, w, 22, 3);
    u8g2.drawStr(x + 7, 37, toastMsg);
#endif
  }
  u8g2.sendBuffer();
}

// ---------- Actions ----------
// Level tracking, built to save battery and to ignore sensor noise.
//  - The level is measured once every Measure-every minutes (default 2), when the display wakes
//    up (so the screen shows a fresh value), and on request (Menu > Measure now). Between
//    measurements the sensor is idle and the displayed level does not move.
//  - Each measurement is a burst of readings. If they disagree (the water is moving), it is
//    repeated a few seconds later, and if they still disagree nothing is recorded.
//  - A drop of more than the noise limit against the last trusted level is a drink and a rise is a
//    refill. The limit is 25 ml, or the volume of 6 mm of water in this bottle if that is larger.
//  - The Calibrate and Sensor test screens read live (once a second) and never log.
// Once the lid sensor exists, the scheduled measurement will run only after the lid closes.
float settledMl = -1;           // last trusted level; -1 = take the next trusted level as the baseline
uint32_t nextMeasureMs = 0;     // when the next measurement is due
uint32_t lastMeasureMs = 0;
uint8_t measureRetries = 0;

void measureSoon() { nextMeasureMs = 0; }

void levelTick(uint32_t now) {
  if (displayOn && (screen == S_SENSORS || screen == S_CAL)) {  // live view, no logging
    static uint32_t lastLive = 0;
    if (now - lastLive < 1000) return;
    lastLive = now;
    float d = measureDistanceMm(3);
    distMm = d;
    if (d > 0) levelMl = constrain(volumeMl((float)cfg[CFG_DIAM], (float)cfg[CFG_EMPTY], d), 0.0f, 3000.0f);
    return;
  }
  if (now < nextMeasureMs) return;

  float spread;
  float d = measureBurst(spread);
  if (d < 0) { distMm = -1; nextMeasureMs = now + 10000; return; }  // no reading: try again soon
  distMm = d;
  lastMeasureMs = now;
  bool steady = spread <= 12.0f;
  if (!steady && measureRetries < 3) {  // water is moving: wait and read again
    measureRetries++;
    nextMeasureMs = now + 5000;
    Serial.printf("measure: unsteady (spread %.1f mm), retry %u\n", spread, measureRetries);
    return;
  }
  measureRetries = 0;
  nextMeasureMs = now + (uint32_t)cfg[CFG_MEASURE] * 60000UL;

  float ml = constrain(volumeMl((float)cfg[CFG_DIAM], (float)cfg[CFG_EMPTY], d), 0.0f, 3000.0f);
  levelMl = roundf(ml / 5.0f) * 5.0f;  // shown in 5 ml steps
  Serial.printf("measure: %.1f mm (spread %.1f)  %.0f ml  baseline %.0f ml%s\n", d, spread, ml, settledMl, steady ? "" : "  UNSTEADY");
  if (logLocked) { settledMl = -1; return; }  // locked: show the level, record nothing
  if (!steady) return;                         // still unsteady after the retries: record nothing
  if (settledMl < 0) { settledMl = ml; return; }

  float limit = max(25.0f, volumeMl((float)cfg[CFG_DIAM], 6.0f, 0.0f));
  float delta = ml - settledMl;
  if (delta <= -limit) {
    int sip = (int)(-delta);
    todayMl += sip;
    lastDrinkMl = sip;
    history[6] = todayMl;
    addEvent(-sip, 0);
    lastDrinkMs = now;
    toast("Drink logged");  // no buzz or vibration: this happens on a schedule, not on a user action
    settledMl = ml;
  } else if (delta >= limit) {
    addEvent((int)delta, 0x01);
    toast("Refilled");
    settledMl = ml;
  }
}

// Reverse the most recent drink. The log is never edited: a correction event (flag 0x04, positive
// change) is added, so a phone that already synced stays consistent.
void undoLastDrink() {
  if (lastDrinkMl <= 0 || todayMl < lastDrinkMl) { toast("Nothing to undo"); feedback(P_ERROR); return; }
  todayMl -= lastDrinkMl;
  history[6] = todayMl;
  addEvent(lastDrinkMl, 0x04);
  lastDrinkMl = 0;
  toast("Drink undone");
  feedback(P_OK);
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
      if (it.arg == A_TEST_ALERT) feedback(P_REMIND);
      else if (it.arg == A_TOGGLE_LOCK) setLock(!logLocked);
      else if (it.arg == A_UNDO) undoLastDrink();
      else if (it.arg == A_MEASURE_NOW) { measureSoon(); toast("Measuring..."); }
      else if (it.arg == A_LOCK_KEYS) { keysLocked = true; displayOn = false; u8g2.setPowerSave(1); goHome(); }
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
    if (editIdx == CFG_DIAM || editIdx == CFG_BOTTLE) { settledMl = -1; measureSoon(); }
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
      settledMl = -1;
      measureSoon();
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
  if (b == B_UP && e == EV_LONG) { setLock(!logLocked); return; }  // lock shortcut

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

void unlockKeys(uint32_t now) {
  keysLocked = false;
  buttons[B_OK].longFired = true;  // the release of OK must not count as a press
  u8g2.setPowerSave(0);
  displayOn = true;
  if (now - lastMeasureMs > 20000) measureSoon();
  lastActivity = now;
  goHome();
  toast("Keys unlocked");
  feedback(P_OK);
  dirty = true;
}

void loop() {
  uint32_t now = millis();

  bool anyDown = false;
  for (uint8_t i = 0; i < 3; i++) {
    Ev e = buttons[i].update(now);
    anyDown = anyDown || buttons[i].stable;
    if (keysLocked) continue;  // locked: presses do nothing (see below)
    if (e == EV_NONE) continue;
    lastActivity = now;
    if (!displayOn) {  // first press only wakes the display
      u8g2.setPowerSave(0);
      displayOn = true;
      if (now - lastMeasureMs > 20000) measureSoon();
      dirty = true;
      continue;
    }
    feedback(P_CLICK);  // specific patterns started by handleEvent override this
    handleEvent(i, e);
    dirty = true;
  }

  if (keysLocked) {
    if (anyDown) {  // a press lights the screen briefly with the unlock hint
      if (!displayOn) { u8g2.setPowerSave(0); displayOn = true; }
      lastActivity = now;
      dirty = true;
    }
    if (buttons[B_OK].stable && now - buttons[B_OK].downAt >= UNLOCK_HOLD_MS) unlockKeys(now);
  }

  tempTick(now);
  levelTick(now);

  bleLoop(now);
  clockTick(now);
  reminderTick(now);
  lockTick(now);
  feedbackTick(now);

  // display timeout (short while the keys are locked)
  uint32_t timeoutMs = keysLocked ? LOCKED_SCREEN_MS : (uint32_t)cfg[CFG_TIMEOUT] * 1000UL;
  if (displayOn && now - lastActivity > timeoutMs) {
    displayOn = false;
    u8g2.setPowerSave(1);
    goHome();
    if (cfg[CFG_KEYLOCK]) keysLocked = true;  // lock the buttons whenever the display goes off
  }

  if (displayOn && (dirty || now - lastDraw >= REFRESH_MS)) {
    render();
    lastDraw = now;
    dirty = false;
  }
  delay(5);
}
