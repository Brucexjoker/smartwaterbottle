# Smart Water Bottle

A functional prototype of a smart water bottle. It measures how much water is left, logs every drink, shows the water temperature, and syncs to a phone app over Bluetooth Low Energy (BLE).

It is being built for the VIT Chennai Office of Intellectual Property Strategy (IPS) call: **Expression of Interest, Product Demo for Industry Technology Transfer**.

This file is the full project record: the problem statement, every design decision, the wiring, the firmware, the app design, the power budget, the risks and the plan. Everything discussed so far is here so the project can continue on another machine (see [Windows setup](#14-windows-setup)).

## Status (last updated 13 October 2026)

| Area | State |
|---|---|
| Menu UI on the OLED, 3 buttons | **Done and flashed**, redesigned for the 128x64 display |
| Calibration flow (diameter + empty/full distance) | **Done and flashed**, uses the live VL53L0X distance. Not yet checked against measured volumes |
| VL53L0X distance and level, drink detection | **In the firmware and starting up correctly**; accuracy not yet checked against measured volumes (calibrate first) |
| DS18B20 temperature | **Working** (tested on its own and in the firmware) |
| Lid (hall sensor) detection and low-power sleep | Not started |
| Event log | RAM buffer of 64 events works and syncs over BLE. **Saving it in flash: not started** |
| BLE service (status, events, control) | **Done, flashed and tested** from a laptop (see [section 10](#10-ble-design)) |
| Clock: sync on connect, timezone, restore after reset, midnight rollover | **Done and flashed** (the on-bottle Clock screen still needs a check by hand) |
| Phone app | Not started. A Chrome test page and a Python monitor exist in `tools/` |
| Battery-life measurement, sealing, enclosure | Not started |

## Contents

1. [Problem statement](#1-problem-statement)
2. [Requirements and how we meet them](#2-requirements-and-how-we-meet-them)
3. [How the bottle works](#3-how-the-bottle-works)
4. [Hardware](#4-hardware)
5. [Wiring](#5-wiring)
6. [Hall sensor (A3144) notes](#6-hall-sensor-a3144-notes)
7. [Firmware](#7-firmware)
8. [Power and battery](#8-power-and-battery)
9. [Menu and buttons](#9-menu-and-buttons)
10. [BLE design](#10-ble-design)
11. [Phone app and data](#11-phone-app-and-data)
12. [Health calculations](#12-health-calculations)
13. [Mechanical and sealing notes](#13-mechanical-and-sealing-notes)
14. [Windows setup](#14-windows-setup)
15. [Build and test order](#15-build-and-test-order)
16. [Risks and edge cases](#16-risks-and-edge-cases)
17. [Plan to the deadline](#17-plan-to-the-deadline)
18. [Open questions](#18-open-questions)
19. [Project layout](#19-project-layout)

---

## 1. Problem statement

Source: the poster in [docs/vit-eoi-poster.jpg](docs/vit-eoi-poster.jpg).

- **Issuer:** VIT Chennai, Office of Intellectual Property Strategy (IPS).
- **Call:** Expression of Interest, Product Demo for Industry Technology Transfer. It invites VIT Chennai faculty, students and research scholars to showcase functional, industrial-grade prototypes for potential technology transfer and commercialization.
- **Our item:** Smart Water Bottle, industrial-grade functional prototype. (The same call also lists a graphene-based lightweight cookware prototype, which is not part of this project.)
- **Required features for the bottle:**
  - Real-time temperature display
  - Hydration tracking
  - Long battery life
  - Designed for industrial deployment
- **Eligibility:**
  - Open to students, research scholars and faculty of VIT Chennai.
  - Only teams with a **functional prototype** are considered.
  - Concept-stage ideas, simulations, CAD models, non-functional prototypes and patents do not qualify.
  - Teams must be ready to demonstrate the prototype and explain its stage of development, key features, applications and industrial deployment potential.
- **Last date:** 31 October 2026.
- **Venue:** Office of IPS, AB 4 - G07, AICTE Idea Lab, VIT Chennai. Interested teams approach the Office of IPS with the working prototype for preliminary evaluation and industry mapping.
- **Contact:** Mr. Pon Maa Kishan, Technology Transfer Officer. Email ponmaakishan.a@vit.ac.in, phone +91 96299 83311.
- **Registration / submission form:** https://forms.gle/HSA52okzvcapoRjN7 (also a QR code on the poster). This must be filled in by a team member.
- The poster's mock-up shows a black bottle with a display reading "28 C" and "100%": temperature and water level.

## 2. Requirements and how we meet them

| Requirement | How we meet it | Status |
|---|---|---|
| Real-time temperature display | DS18B20 probe, shown on the OLED while the display is awake. The display wakes on a button press or lid close and refreshes about every 0.5 s. | UI done, sensor not yet connected |
| Hydration tracking | VL53 time-of-flight sensor measures the water level. Drops between readings are logged as drinks. Phone app shows totals, goals and history. | UI done, sensor and app not yet built |
| Long battery life | Light sleep with a duty-cycled lid sensor. Target at least 15-20 days on a 2000 mAh LiPo (estimated well beyond that). | Needs measurement |
| Designed for industrial deployment | Sealed cap electronics (target IP67), stainless-steel body, food-safe parts, plastic antenna section, USB-C charging, documented BOM and test log, a workplace/fleet use case. | Needs build and documentation |

For the demo, prepare: a working bottle, a one-page spec sheet, a battery-life measurement, and a short pitch covering stage of development, key features, applications and deployment potential.

## 3. How the bottle works

1. A hall-effect sensor in the bottle neck detects a magnet in the lid, so the bottle knows when the lid opens and closes.
2. When the lid **closes**, the bottle waits about 1 to 1.5 seconds for the water to settle, then takes 1 to 2 readings. Reading only after a lid close saves battery.
3. The VL53 time-of-flight sensor sits in the cap, facing down. It measures the distance to the water surface. The volume is `pi x (diameter / 2)^2 x (empty distance - current distance)`, using the numbers from calibration.
4. The DS18B20 probe, in contact with the water, measures the temperature.
5. The level is compared with the previous stored level. A drop larger than about 20 ml is a **drink**. A rise is a **refill** and resets the baseline.
6. One small event record (time, level, change, temperature) is appended to a ring buffer in flash.
7. The OLED shows the level, temperature and daily intake for about 5 to 10 seconds, then turns off.
8. BLE advertises briefly. The phone app connects, downloads new events, stores them, and does the health calculations.

The bottle is a **simple logger**. The phone stores the history and does the maths.

## 4. Hardware

| Part | Role | Notes |
|---|---|---|
| ESP32-S3 Super Mini | Controller with BLE and an onboard LiPo charger | Board and pinout images in `docs/` |
| VL53L0X or VL53L1X (**model to be confirmed**) | Water level by distance | L0X reads reliably from about 3-4 cm, L1X from about 4 cm. The two use different libraries. |
| **0.96" OLED, 128x64, SSD1306, I2C** | Display and menu | I2C address 0x3C. The first display (0.91" 128x32) failed and was replaced. The screens are laid out for 128x64 |
| DS18B20 waterproof (stainless) probe | Water temperature | Food-safe stainless probe, 3.3 V powered (not parasitic) |
| A3144 hall-effect sensor + magnet | Lid open/close detection | See [section 6](#6-hall-sensor-a3144-notes) |
| **3 push buttons** | UP, DOWN, OK | Wired to GND with internal pull-ups |
| 3.7 V LiPo, 2000 mAh | Power | Soldered to the B+/B- pads on the underside of the board |
| Resistors and a capacitor | Pull-ups and battery divider | 4.7 kOhm, 10 kOhm, 2x 470 kOhm, 100 nF |
| Magnet | In the lid | Mark the south-pole side |
| Vibration motor (coin ERM or small cylinder, 3 V) | Haptic feedback | Draws about 60-100 mA while running, so it needs a transistor |
| Buzzer, passive (or active) | Sound feedback | Passive = driven with a tone (default in the firmware). Active = plain on/off. A passive buzzer makes no sound on plain DC |
| 2x small NPN transistors (2N2222, BC547 or S8050), 2x 1 kOhm, 1x 1N4148 or 1N5819 diode | Drivers for the motor and the buzzer | Optional: a logic-level N-MOSFET (AO3400, 2N7000) instead of each NPN |

Optional parts: a P-MOSFET (AO3401 or similar) or a load switch to cut power to the OLED and VL53, a low-quiescent-current LDO (HT7333, XC6220 or MCP1700) if the board's regulator is poor, a reed switch as a zero-power alternative to the A3144, a fourth button as a dedicated Back button, and a slide switch on the battery for shipping.

### The board

Reference images: [docs/super-mini-board.png](docs/super-mini-board.png) and [docs/super-mini-pinout.webp](docs/super-mini-pinout.webp).

- The pinout shows **GPIO48 = RGB LED**. There is also a red LED near the USB port and a blue LED labelled BAT (charging indicator). Pin numbers and LED roles differ between Super Mini clones, so **verify on your board** (measure the current before and after removing LEDs).
- A "BOOST" pad and "BATTERY +/-" pads are on the underside.
- Boot-strapping pins: GPIO0 (BOOT button), GPIO3, GPIO45, GPIO46. Avoid using them for anything that is held low at power-up. GPIO19/20 are the native USB pins. GPIO43/44 are UART0 TX/RX.
- RTC-capable GPIOs are GPIO0 to GPIO21 (used for deep-sleep wake). In light sleep, any GPIO can wake the chip.
- The board's own buttons are BOOT (GPIO0) and RESET.
- The board shows up as `/dev/ttyACM0` on Linux (USB ID 303a:1001, Espressif USB JTAG/serial).

## 5. Wiring

### Pin map (current)

| Part | Part pin | ESP32-S3 Super Mini | Status |
|---|---|---|---|
| **OLED 128x64** | VCC, GND | 3V3, GND | in use |
| | SDA, SCL | **GPIO9**, **GPIO8** | in use |
| **UP button** | to GND | **GPIO10** | in use |
| **DOWN button** | to GND | **GPIO11** | in use |
| **OK button** | to GND | **GPIO12** | in use |
| **Buzzer** | driver transistor base (through 1 kOhm) | **GPIO3** | in use (driven with tones, `BUZZER_PASSIVE 1`). GPIO3 is a boot-strapping pin: keep the base resistor and transistor as drawn, and do not tie the pin high at power-up |
| **Vibration motor** | driver transistor base (through 1 kOhm) | **GPIO13** | new (firmware ready, not wired yet) |
| **VL53** | VIN, GND | 3V3, GND | planned |
| | SDA, SCL | GPIO9, GPIO8 (shared with the OLED) | planned |
| | XSHUT (if present) | **GPIO4** | planned (not wired; the sensor works without it) |
| **DS18B20** | red (VDD) | 3V3 | in use, working |
| | black (GND) | GND | planned |
| | yellow / white (DQ) | **GPIO7**, with a **4.7 kOhm** resistor to 3V3 | in use, working |
| **A3144** | VCC (pin 1) | **GPIO5** (powered from a GPIO) | planned |
| | GND (pin 2) | GND | planned |
| | OUT (pin 3) | **GPIO6**, with a **10 kOhm** resistor to GPIO5 | planned |
| **Battery sense** | divider midpoint | **GPIO1** (ADC1) | planned |
| **LiPo** | + and - | **B+** and **B-** pads on the underside | planned |

The buttons were moved from GPIO5/3/7 to GPIO10/11/12 when they were soldered on the perfboard. The planned sensor pins above use the pins that were free (GPIO5, GPIO6, GPIO7, GPIO4, GPIO1). **Nothing on the planned list is wired yet**, so change them freely, and update the constants in the firmware to match.

### Haptics and buzzer wiring

A motor or buzzer draws far more current than an ESP32 pin should supply (keep a pin under about 20 mA), so each one is switched by a small NPN transistor. The 3V3 pin can power both. They only run for short bursts.

```
                    3V3 ───────┬──────────────┐
                               │              │
                          vibration motor    (diode: 1N4148, cathode to 3V3,
                               │              │   anode to the collector)
                               ├──────────────┘
GPIO13 ── 1 kOhm ── base   collector
                         NPN (2N2222 / BC547 / S8050)
                         emitter ── GND

                    3V3 ───────┐
                               │
                            buzzer (+)
                               │
GPIO3 ── 1 kOhm ── base    collector
                         NPN
                         emitter ── GND
```

- The **diode across the motor** protects the transistor from the voltage spike when the motor stops. Do not leave it out. A buzzer does not need one.
- Transistor pinout differs by part (2N2222 TO-92 flat side: E B C, BC547: C B E, S8050: E B C). Check your part's datasheet.
- **Buzzer mode:** the firmware is set to `BUZZER_PASSIVE 1`, which plays tones through the ESP32's PWM. This sounded best on the buzzer in use (which may be an active type), because the alert patterns then differ in pitch and not only in rhythm. **Active buzzer:** set `BUZZER_PASSIVE` to 0 in `main.cpp`. To tell them apart, touch a battery or 3V3 across an active one and it beeps by itself. A passive one only clicks.
- A very small buzzer (under about 10 mA) can be driven straight from GPIO3 through a 100 Ohm resistor for a quick test, but use the transistor on the final build.
- Both are controlled from Menu > Alerts (Sound and Haptics on/off, plus a Test alert).

### Circuit sketch

```
                     3V3 ──────┬──────────┬──────────┬────────────┐
                               │          │          │            │
                            OLED VCC   VL53 VIN   DS18B20 red     4.7k
                                                                   │
GPIO9 (SDA) ───────────────── OLED SDA ─ VL53 SDA                  │
GPIO8 (SCL) ───────────────── OLED SCL ─ VL53 SCL                  │
GPIO4 ─────────────────────── VL53 XSHUT                           │
GPIO7 ────────────────────────────────────────── DS18B20 yellow ───┘

GPIO5 ──┬── A3144 VCC          B+ ──┬── 470k ──┬── 470k ── GND
        10k                         │          │
GPIO6 ──┴── A3144 OUT           (battery)   GPIO1 ── 100 nF ── GND

GPIO10 ── UP button ── GND
GPIO11 ── DOWN button ── GND
GPIO12 ── OK button ── GND

GPIO3  ── 1k ── NPN ── buzzer            (see "Haptics and buzzer wiring")
GPIO13 ── 1k ── NPN ── vibration motor + diode

All grounds together: OLED, VL53, DS18B20 black, A3144 pin 2, buttons, board GND.
```

### Wiring details

- **Buttons:** each button goes between its GPIO and GND. No resistors are needed, because the firmware enables the internal pull-ups. For a 4-pin tactile button, use **diagonally opposite** corners, since pins on the same side are already connected inside the switch. One shared GND wire can serve all three buttons. Never connect a button to 3V3.
- **I2C:** the OLED is 0x3C and the VL53 is 0x29, so they share one bus without a clash. Most breakouts include I2C pull-ups. If yours do not, add 4.7 kOhm from SDA and SCL to 3V3. OLED modules differ in pin order (GND/VCC/SCL/SDA or VCC/GND/SCL/SDA), so read the silkscreen.
- **A3144 pin order:** hold it with the flat printed face toward you. Pins left to right are VCC, GND, OUT.
- **DS18B20 probe wire colours:** usually red = VDD, black = GND, yellow or white = DQ. Confirm with the seller's datasheet. Use 10-bit resolution (about 188 ms conversion) instead of 12-bit (750 ms) to save energy.
- **Battery sense:** the 470 kOhm + 470 kOhm divider halves 4.2 V to 2.1 V for the ADC. The 100 nF capacitor steadies the reading. It draws about 4.5 microamps. Calibrate against a multimeter.
- **Battery:** the board has a built-in charger. The blue BAT LED lights while charging. Check polarity before connecting the LiPo, and use a LiPo with a protection circuit. Charging is by USB-C.
- **VL53 breakout pins** are typically VIN, GND, SCL, SDA, XSHUT, GPIO1. Only XSHUT is wanted (to hold the sensor in standby).

## 6. Hall sensor (A3144) notes

The A3144 was chosen for budget. It has two problems on a battery design:

- It is specified for **4.5 to 24 V**. At 3.3 V it is out of spec, though many units still switch correctly. **Test yours** before building around it.
- It draws roughly **4 to 9 mA continuously**, which is hundreds of times the sleep budget. It must not be left connected to the supply during sleep.

Behaviour: unipolar and open-collector. The output is **LOW when a south pole faces the printed face** (lid closed), and floats high through the pull-up otherwise. It needs the pull-up. Typical switching distance is 5 to 10 mm, so test your magnet.

**Chosen approach: power the A3144 from a GPIO and duty-cycle it.**

- One GPIO powers the sensor and also serves as the pull-up rail. A second GPIO reads the output.
- Firmware loop: set the power pin high, wait about 1 ms, read the output pin, set the power pin low, light-sleep about 250 ms, repeat.
- Sensor on-time is about 0.4%, adding only about 20-30 microamps on average.
- Lid-close detection delay is up to about 250 ms, which is fine since the bottle waits for the water to settle anyway.

**Alternatives if this does not work:**

1. **Reed switch** (best for battery): glass reed between a GPIO and GND with the internal pull-up. It draws 0 microamps, works at any voltage and costs very little. The glass is fragile, so mount it carefully.
2. **ULP coprocessor polling**: the S3's ULP-RISC-V core powers the A3144 and reads it without waking the main CPU. More complex, and only worth it if light-sleep polling uses too much current.
3. **Low-power hall sensor**: DRV5032 (about 0.5 microamps) or a 3.3 V-capable latch such as AH1815 / US1881.
4. **Button or tilt switch** as a fallback wake source.

Do **not** simply wake the main CPU from deep sleep on a timer to poll the sensor. Each full boot costs far more than the sensor.

## 7. Firmware

Source: [firmware/src/main.cpp](firmware/src/main.cpp), config: [firmware/platformio.ini](firmware/platformio.ini).

### What exists today

- A complete menu system on the 128x64 OLED. The **level comes from the VL53L0X** and the **temperature from the DS18B20**. Only the battery percentage and the history before today are placeholders. See [section 9](#9-menu-and-buttons).
- Three buttons with debounce and short/long-press detection.
- Settings stored in flash (NVS) and restored on boot: daily goal, bottle size, units, display timeout, brightness, reminders, reminder interval, diameter, empty distance, full distance.
- A calibration flow that computes the bottle capacity from the diameter and two distance readings.
- Display timeout: the OLED sleeps after the timeout, and the first button press only wakes it.
- **Real BLE** with NimBLE: hold DOWN (or Menu > Bluetooth) to advertise as `SmartBottle-XXXX` for 60 s. The OLED shows `BT` while advertising and `BT*` when connected. Details in [section 10](#10-ble-design).
- **Haptics and buzzer**: non-blocking patterns for a button click, a saved setting, BLE connect and disconnect, a drink, a refill, an error and a reminder. Sound and Haptics can be switched off separately in Menu > Alerts. A **drink reminder** fires every N minutes (the Reminders interval) since the last drink, only between 08:00 and 22:00 local time once the clock is known, and not once the daily goal is reached. It wakes the screen and shows "Time to drink!". Menu > Alerts > Test alert plays the reminder pattern on demand.
- A **clock**: the phone sets the time (and timezone) on every connection, the bottle saves it to flash and restores it after a reset, shows it in Menu > Clock, and rolls "Today" over at local midnight. Details in [section 10](#the-clock).
- **Level measurement and drink detection (battery-friendly and noise-tolerant):** the level is measured **once every 2 minutes** (Settings > Measure every, 1 to 30 minutes), when the display wakes up (so the screen shows a fresh value), and on request (Menu > Measure now). Between measurements the sensor is idle and the displayed level does not move. Each measurement is a burst of 16 readings taken over about 1.6 s; the middle half is averaged, which removes outliers. If the readings disagree by more than 12 mm (the water is moving), the burst is repeated up to three times, 5 s apart, and if they still disagree nothing is recorded. A change larger than the noise limit (25 ml, or the volume of 6 mm of water in this bottle if that is larger) against the last trusted level is a drink (drop) or a refill (rise), logged as an event. The level is shown in 5 ml steps. Automatically detected drinks do **not** buzz or vibrate, because they happen on a schedule and not on a user action. The Calibrate and Sensor test screens read live once a second and never log. The log is a 64-entry buffer in RAM, lost on reboot until the flash log exists.
- **Logging lock:** hold UP (or Menu > Lock logging) to pause drink and refill logging. The level still updates, nothing is recorded, a padlock shows on Home, and on unlock the current level becomes the new baseline. It releases by itself after Settings > Auto-unlock (default 10 minutes, 0 = never). Menu > Undo last drink reverses the latest drink with a correction event (flag 0x04). The phone can read the lock state (status flag bit 2) and set it (command 0x05).
- **Key lock:** when the display turns off, the buttons lock, so a press in a bag does nothing. A press only lights the screen for about 2.5 s with "KEYS LOCKED". Hold OK for 2.5 s to unlock. Switch it off in Settings > Key lock, or engage it by hand with Menu > Lock keys now.
- Serial log at 115200 baud: every button press prints a line like `button 0 short` (0 = UP, 1 = DOWN, 2 = OK), plus `BLE connected`, `BLE command 0x..` and `BLE disconnected`.
- On a boot where a storage namespace does not exist yet, the serial log shows `nvs_open failed: NOT_FOUND`. This is harmless: the settings (or clock) storage is created on the first save.

### Boot loop after adding BLE (fixed)

The first BLE build crashed at startup in an endless loop ("Stack smashing protect failure" inside NimBLE restoring saved keys from NVS), so the screen stayed blank and the buttons did nothing. Erasing the flash fixed it, and the crash did not return when settings were saved and the board rebooted. If the board ever boot-loops again, erase and re-flash (this also resets all saved settings):

```bash
pio run -t erase
pio run -t upload
```

### Calibration (diameter and height)

Open it from **Menu > Settings > Calibrate**.

1. **Diameter:** UP and DOWN change the inner diameter in 1 mm steps (default 70 mm). OK moves on.
2. **Empty the bottle:** OK measures the distance from the sensor to the bottom, which is the inner depth.
3. **Fill to the full line:** OK measures the distance from the sensor to the water surface. The firmware refuses readings under 40 mm (the VL53 blind zone) and shows "Too close to sensor".
4. **Result:** it shows the capacity and the water height. OK saves, and a long press on OK exits without saving.

Saving stores the diameter, empty distance and full distance, and sets **Bottle size** to the computed capacity, rounded to 10 ml.

The VL53 cannot measure the diameter, so it is entered by hand. Volume is `pi x (diameter / 2)^2 x (empty distance - current distance) / 1000` in ml. This assumes a **cylindrical** bottle. A tapered bottle would need a multi-point calibration (several known volumes).

Calibration uses the live distance from the VL53L0X (a median of several readings), and shows it on screen while you measure. The level in ml is only correct after a calibration with the real bottle.

### What is planned

- Lid detection by duty-cycled A3144 polling in light sleep, then the settle delay and 1-2 readings.
- Drink detection: a drop larger than about 20 ml between rests is a drink. A single drop larger than about 1 L is flagged for confirmation (spill or pour-out). A rise is a refill and resets the baseline.
- Move the event log from RAM to a flash ring buffer (about 4,000 events, roughly 48 KB, weeks of data). The record is already in use over BLE:

  ```c
  struct Event {            // 12 bytes
    uint32_t ts;            // unix time
    uint16_t level_ml;      // level after closing the lid
    int16_t  delta_ml;      // change vs last reading (negative = drank)
    int16_t  temp_c_x100;   // 2150 = 21.50 C
    uint8_t  flags;         // bit0 refill, bit6 time approximate, bit7 time not set
    uint8_t  seq;           // sequence number (wraps at 256)
  };
  ```

- Bluetooth security: pairing and encryption. Today anyone nearby can connect while the bottle advertises.
- Main loop in light sleep:

  ```
  loop:
    poll lid (power A3144, read, power off)
    if lid state changed open -> closed:
        wait ~1-1.5 s for the water to settle
        take 1-2 VL53 readings (median of 5-10 samples each)
        read DS18B20
        compute delta vs last stored level
        append event to flash ring buffer
        show screen on OLED
        advertise BLE for a short window
    if a button woke the chip:
        run the menu until the display timeout
    light sleep ~250 ms
  ```

  Light sleep keeps RAM, so a normal `loop()` and plain variables work. (Deep sleep would need `RTC_DATA_ATTR` variables and alternating wake polarity, which is not needed here.)

### Libraries

- U8g2 for the OLED (in use)
- Preferences (built in, in use) for settings in NVS
- VL53L0X or VL53L1X (Pololu), depending on your sensor (planned)
- OneWire and DallasTemperature for the DS18B20 (planned)
- NimBLE-Arduino 1.4.x for BLE (in use, pinned to `^1.4.3` in `platformio.ini`)

## 8. Power and battery

### Budget

- Battery: **2000 mAh** LiPo.
- Goal: **15 to 20 days** minimum. 20 days (480 h) on 2000 mAh allows about **4 mA average**.
- Lid events: about 30 per day, each about 5 s awake at about 60 mA (OLED, BLE and sensors). That is about 9,000 mA-seconds, or **about 2.5 mAh per day**. This is small.
- Standby dominates: light sleep plus lid polling at roughly **0.3 to 0.8 mA** is about 7 to 19 mAh per day.
- Total about 10 to 22 mAh per day, so a theoretical 90 to 200 days. Real life will be lower. These are estimates, so **measure the real number**.

### How to measure

Put a multimeter (or a Nordic PPK2) in series with the battery and read the whole bottle's draw in light sleep. Under **1 mA** is good. If you read 1 mA or more, the board is the problem: check LEDs and the regulator first.

### Ways to save power

1. **Remove always-on drains on the board:** the power LED, and the RGB LED on GPIO48 (a WS2812-type LED draws about 1 mA at idle even when "off"). A plain LED on a GPIO draws nothing while its pin is low. Keep the blue charging LED, which only lights while charging. A bad regulator (AMS1117-type, about 5 mA quiescent) can also ruin the budget. Replace it with a low-quiescent LDO if needed.
2. **Power-gate the peripherals** (optional): switch the OLED and VL53 supply with a P-MOSFET or load switch, set `gpio_hold_en` on the control pin, and put the I2C pull-ups on the switched rail. The simpler alternative is the OLED's sleep mode plus the VL53's XSHUT low or standby between readings.
3. **Shorten awake time:** short VL53 timing budget, 1-2 readings, run the CPU at 80 MHz (`setCpuFrequencyMhz(80)`), keep Wi-Fi completely off, show the OLED for only 3-10 s at reduced contrast.
4. **Keep BLE cheap:** advertise only for about 5-10 s after a lid close or while pairing, use a slow advertising interval (200-500 ms), a low TX power (0 to +3 dBm), disconnect once the phone acknowledges the sync, and do not hold a connection open.
5. **Battery sense divider:** use 1 MOhm or more total, or switch the divider with a GPIO.
6. **Charger:** if you use an external TP4056 module, note its own quiescent draw. The onboard charger avoids this.

## 9. Menu and buttons

Three buttons and a 128x64 OLED. Level and temperature come from the real sensors. The battery percentage and the history before today are placeholders.

| Button | GPIO | Short press | Long press (about 0.6 s) |
|---|---|---|---|
| **UP** | 10 | Move up / increase a value | **Lock or unlock logging** (works on every screen) |
| **DOWN** | 11 | Move down / decrease a value | Start or stop Bluetooth advertising (disconnect if connected), works on every screen |
| **OK** | 12 | Select / save. On Home: open the menu | **Back** / cancel |

**Key lock:** when the display turns off, the buttons lock, so a press in a bag or a pocket does nothing. A press only lights the screen for about 2.5 s with the text "KEYS LOCKED, hold OK to unlock". Hold **OK for 2.5 s** (a progress bar fills) to unlock, and the Home screen appears. It can be switched off in Settings (Key lock) and engaged by hand with Menu > Lock keys now. This is separate from *Lock logging*, which pauses drink logging.

There is no dedicated Back button. **Back is a long press on OK.** Timings: debounce 30 ms, long press 600 ms. The first press after the display sleeps only wakes it.

| Where you are | OK short press | OK long press |
|---|---|---|
| Home | Open the menu | Nothing |
| Menu or submenu | Select the item | Up one level (from the main menu, go Home) |
| Edit screen | Save | Cancel without saving |
| Today, History, Temperature, About | Back to the menu | Back to the menu |
| Bluetooth | Toggle Bluetooth | Back to the menu |
| Calibrate | Next step / measure / save | Exit without saving |

### Display options (128x64 or 128x32)

One firmware supports both displays, chosen at build time:

| Build | Command (from `firmware/`) | Display |
|---|---|---|
| Default | `pio run -t upload` | 0.96" 128x64, full layouts (described below) |
| `bottle-128x32` | `pio run -e bottle-128x32 -t upload` | **0.91" 128x32**, compact layouts, rotated 180 degrees |
| `bottle-128x32-preview` | `pio run -e bottle-128x32-preview -t upload` | The 128x32 layouts shown in the top half of a **128x64** panel, to try them before the 0.91" display is fitted |

The 128x32 layouts show three text rows (no title bars), the level as a large number with temperature, status and intake on the right, a 3-row menu with a scrollbar, and a compact key-lock screen with a padlock and a progress bar. They cover every feature (locks, live calibration, sensor test, clock, alerts). Rotation defaults to 180 degrees for the 0.91" module; override with `-DDISPLAY_ROTATION=U8G2_R0` in `platformio.ini` if the screen is mounted the other way up. All three builds compile; the 128x32 layouts have **not yet been seen on a screen**.

### Screens (128x64)

Every screen has a title bar with a rule under it, except Home.

- **Home:** a top bar with the temperature, a Bluetooth badge (outlined while advertising, filled when connected) and the battery icon with its percentage. Below it, the water level in large digits with a bottle gauge on the right that fills with the level, the level as a percentage of the bottle size, and a progress bar with the day's intake against the goal.
- **Menu:** the title with the position (for example `3/8`), four rows with the selected row inverted, and a scrollbar on the right. Toggles and values show on the right of each row.
- **Edit:** the setting name, the value large and centred, a slider showing where the value sits between its minimum and maximum, and the key hints.
- **Today:** the intake in large digits next to the goal, a wide progress bar, the percentage and the last drink.
- **History:** seven bars for the last seven days with day labels, a dotted goal line, and today's bar drawn as an outline.
- **Temperature:** a large reading with a thermometer gauge, and the minimum and maximum.
- **Bluetooth:** the state in bold (Off, Advertising, Connected), the time left or the events pending, the device name and the key hint.
- **Calibrate:** a step counter (1 / 3 to 3 / 3), the instruction, the live distance from the sensor while measuring, and at the end the capacity, height and diameter.
- **Sensor test:** the live VL53L0X distance, the DS18B20 temperature, the level, and the stored empty and full distances.
- **Clock:** the time in large digits, the date, whether it is synced, and the timezone. **About:** version, battery, free memory and uptime.
- **Toasts** (such as "Saved" and "Drink logged") appear as a small centred box for 1.5 s.

### Menu tree

```
Home (level, temperature, battery, today's intake, BT icon)
 └─ Menu (OK from Home)
     ├─ Today        intake / goal, last drink
     ├─ Measure now       take a level measurement immediately
     ├─ Lock logging on / off: pauses drink and refill logging
     ├─ Undo last drink   reverses the most recent drink with a correction event
     ├─ Lock keys now     turns the display off and locks the buttons
     ├─ History      7-day bar chart
     ├─ Temperature  current, min / max
     ├─ Goal         edit daily goal
     ├─ Reminders
     │    ├─ Enabled   on / off
     │    └─ Interval  edit minutes
     ├─ Alerts
     │    ├─ Sound (buzzer)  on / off
     │    ├─ Haptics         on / off
     │    └─ Test alert      plays the reminder buzz and beep
     ├─ Bluetooth    status, toggle, name, pending events
     ├─ Settings
     │    ├─ Calibrate    diameter, empty, full (see section 7)
     │    ├─ Bottle size  edit
     │    ├─ Diameter     edit
     │    ├─ Units        ml / C  or  oz / F
     │    ├─ Timeout      display timeout
     │    ├─ Brightness   live preview
     │    ├─ Auto-unlock  minutes until the logging lock releases by itself (0 = never)
     │    ├─ Key lock     on / off: lock the buttons when the display turns off
     │    └─ Measure every  minutes between level measurements (default 2)
     ├─ Clock        local time, date, timezone, synced / approx / not set
     └─ About        firmware version, battery voltage, free heap
```

Detailed configuration (body weight, reminder schedule) is done in the phone app, because text entry on a three-button OLED is painful.

### If the OLED shows garbage

- **Blank screen:** check that the module's address is 0x3C and that SDA is on GPIO9 and SCL on GPIO8. Some modules have a different pin order, so read the silkscreen.
- **Wrong or shifted picture:** some clones need `U8G2_SSD1306_128X32_ADAFRUIT_F_HW_I2C` instead of the UNIVISION variant. Change the one constructor line in `main.cpp`.
- **Upside down:** the firmware is currently set to `U8G2_R2` (rotated 180 degrees, to match how the screen is mounted). Change it to `U8G2_R0` to flip it back.
- A 1.3" SH1106 128x64 module would need a different constructor and the earlier 64-pixel layout.

### If a button does nothing

Open the serial monitor at 115200 baud and press it. It should print `button N short`. If nothing prints, check the wiring (a 4-pin button must be wired across diagonally opposite corners). If a button prints continuously, its pin is shorted to GND.

## 10. BLE design

**State: implemented, flashed and tested.** The bottle advertises as `SmartBottle-XXXX` (XXXX = the last two bytes of the board's MAC address, for example `SmartBottle-BF30`). Hold **DOWN**, or use Menu > Bluetooth, to start advertising. It stops after 60 s if nobody connects, and holding DOWN while connected disconnects. It does not restart advertising by itself after a disconnect, to save battery. The bottle accepts **one connection at a time**.

Light sleep stops BLE, so once the lid logic exists the bottle will be reachable only in a short window. Choose one:

- **Advertise for about 5-10 s after each lid close** (recommended). The phone connects automatically in the background. Simple and cheap.
- Wake periodically (every 15-30 min) just to advertise. Near-live sync, but uses more battery.

### GATT service

All UUIDs share the base `b07e1000-5a1c-4d6e-9a53-0b0771e0000N`:

| Characteristic | UUID ends in | Properties | Content |
|---|---|---|---|
| Service | `...0001` | | the bottle service (advertised) |
| Status | `...0002` | Read, Notify | 10 bytes, pushed once a second while connected |
| Events | `...0003` | Notify | one 12-byte event per notification, then a 1-byte `0x00` packet ends a sync |
| Control | `...0004` | Write | commands, see below |

All numbers are little-endian.

**Status packet (10 bytes):** `level_ml u16 | temp_x100 i16 | battery_pct u8 | today_ml u16 | goal_ml u16 | flags u8`. `temp_x100` is the temperature in hundredths of a degree C, and **-32768 means "no reading"** (probe missing), which an app should show as "--". Flags: bit0 = the phone has set the clock since boot, bit1 = a resync is due, bit2 = logging is locked (never synced since boot, or more than 24 h ago).

**Event packet (12 bytes):** `ts u32 | level_ml u16 | delta_ml i16 | temp_x100 i16 | flags u8 | seq u8`. `temp_x100` is -32768 when there was no reading. Flags: bit0 = refill, bit2 = correction (a positive change that reverses an undone drink, not a refill), bit6 = time is approximate (restored from flash), bit7 = clock not set (`ts` is seconds since boot). `delta_ml` is negative for a drink and positive for a refill.

**Control commands:**

| First byte | Rest | Action |
|---|---|---|
| `0x01` | `u32 unix_time` and optionally `i16 tz_minutes` (minutes east of UTC) | Set the clock and timezone |
| `0x02` | `u8 seq` | Acknowledge events up to and including this sequence number (the bottle frees them) |
| `0x03` | none | Send all unacknowledged events, then the `0x00` end marker |
| `0x04` | `u16 goal_ml` | Set the daily goal (500-5000) |
| `0x05` | `u8` (1 = lock, 0 = unlock) | Lock or unlock drink and refill logging |
| `0x06` | none: the whole write is the single byte `0x06` | **Find my bottle**: plays a distinct pattern of alternating high and low beeps for about 3 seconds. It follows the Sound setting (silent if sound is off) and does not block the bottle |

Client flow: connect, subscribe to Status and Events, write `0x01` (time), write `0x03` (sync), collect events until the 1-byte marker arrives, write `0x02` with the last sequence number.

### The clock

The ESP32 has no battery-backed clock, so:

- **Every client sends the time and timezone as soon as it connects** (both test tools do this automatically).
- The bottle **saves the time to flash** when it is synced and every 30 minutes. After a reset or power loss it restores the last saved time. The Clock screen then shows "approx", and events logged in that state carry flag bit6, until the next sync fixes it.
- The status flags tell the client when a resync is due (every 24 h), because the sleep clock drifts.
- At **local midnight** "Today" resets to zero and the 7-day history shifts by one day.
- The timezone is stored, so the bottle shows local time (for example `UTC+5:30`).
- Optional hardware alternative: a DS3231 RTC module with a coin cell keeps accurate time even when the battery is empty. Not needed for the demo. The standard Bluetooth Current Time Service could replace the custom command in a real phone app if the platform makes it easy.

### Test tools (in `tools/`)

- **[tools/ble-test.html](tools/ble-test.html)**: a Web Bluetooth page with live status cards (level, temperature, battery, today, goal, clock, logging lock), two live charts of the last 2 minutes (level and temperature), Set time, Sync events, Set goal, and Lock / Unlock logging. Event rows show drink, refill or correction. It needs **Chrome, Chromium or Edge**. **Firefox does not support Web Bluetooth** (the page then says "Web Bluetooth is not available in this browser"). On Linux, if the device picker does not appear, enable `chrome://flags/#enable-experimental-web-platform-features` and restart the browser. The log box at the bottom shows "first status notification received" when it works.
- **[tools/ble_monitor.py](tools/ble_monitor.py)**: a command-line monitor that needs no browser. It connects, sets the clock and timezone, downloads and acknowledges events, then prints live status until Ctrl+C. Setup (once, from the `tools` folder):

  ```bash
  python3 -m venv venv
  venv/bin/pip install bleak          # on Windows: venv\Scripts\pip install bleak
  venv/bin/python ble_monitor.py      # on Windows: venv\Scripts\python ble_monitor.py
  ```

- Do not run both at once, since the bottle accepts only one connection. Do not copy the `venv` folder between machines: recreate it.
- The **nRF Connect** phone app also works, using the service UUID above.
- On Linux, `bluetoothctl` connects and shows the status notifications, but it did **not** display the Events notifications even though the bottle sent them. A proper client (the monitor script, or Chrome) receives them correctly, so this is a quirk of that tool.

### What was verified

From a laptop, with a Python BLE client: the first read returns 10 bytes, status notifications arrive every second with changing temperature, setting the clock flips the clock flag, two simulated drinks arrive as events with the right sequence numbers, changes and levels, the end marker arrives, acknowledging then syncing again returns no events, and setting the goal changes the goal in the status. The Chrome page was confirmed working by the user (connected, live values, log message shown).

### Known gaps

- No pairing or encryption: anyone nearby can connect while the bottle advertises. Add bonding before the demo.
- BLE is initialised at boot and only advertises when toggled. When light sleep is added, the radio needs power management.
- Events live in RAM, so a reboot loses unsynced events until the flash log exists.

## 11. Phone app and data

**Building the app? Start with [app/README.md](app/README.md).** It is a self-contained guide with the Bluetooth protocol, the sync procedure, the rules for turning events into intake, sample code and test vectors.

- **Framework:** Flutter (`flutter_reactive_ble` or `flutter_blue_plus`) or React Native (`react-native-ble-plx`), both cross-platform. Android-only Kotlin is also fine. Which one to use is still open.
- **Local database:** SQLite (Drift for Flutter, Room for Android). Tables: `events`, `user_profile`, `daily_summary`.
- **Background sync:** Android foreground service, or iOS CoreBluetooth background mode, so the app connects to the bottle after it is closed.
- **Cloud (optional):** Firebase or Supabase for backup and multi-device. Not needed to start. Local-first is simpler and more private.
- **Sync flow:** phone connects, reads the last acknowledged sequence, receives newer events, stores them, writes the new acknowledged sequence, and writes the current time. The bottle then frees those events.
- **Timestamps:** use the sequence number and relative time to fix up timestamps if the bottle's clock drifted.

## 12. Health calculations

All of this is **guidance only, not medical advice**. Show a disclaimer, and let the user override the goal.

- **Daily intake:** sum the negative deltas per day. Ignore refills (positive deltas). Ignore or flag single drops larger than about 1 L (spill or pour-out).
- **Daily goal estimate:**
  - Baseline about 30-35 ml per kg of body weight.
  - Add about 350-500 ml per 30 minutes of exercise.
  - Add a little for hot weather.
  - Adjust or cap for known medical conditions, and let the user override.
- **Other metrics:** progress to goal, time since the last drink, hourly pattern, streaks, the weekly average vs goal, drink-size distribution, front- vs back-loaded intake, and a temperature log (cold vs warm intake).
- **Reminders:** pace-based, for example "you are 500 ml behind where you normally are by 3 pm", and a time-since-last-drink nudge.
- **Workplace/fleet angle** (useful for the industrial pitch): hydration monitoring for factory or outdoor workers, with aggregated, anonymised dashboards.

## 13. Mechanical and sealing notes

- Put the VL53 in the cap, facing down, behind a **clear, flat window** (acrylic or polycarbonate). Seal it so no water reaches the electronics. A window too close to the sensor causes crosstalk. Condensation and droplets on the window cause bad readings, so consider an anti-fog or hydrophobic treatment.
- Leave a gap of at least 40 mm between the sensor and the "full" water line to respect the VL53's minimum range.
- Keep the electronics in the cap, away from the water, with a gasket. Target **IP67** for the cap electronics using a gasket and potting or conformal coating.
- Use the **sealed stainless-steel DS18B20 probe** (food-safe) for anything touching the water. Pass its cable through the cap with a sealed grommet or similar.
- Put the **BLE antenna in a plastic section of the cap**, because a metal body blocks the radio.
- Mount the magnet in the lid and the hall sensor in the neck, about 5 mm apart when closed. Mark the magnet's south side.
- Add USB-C charging access with a sealed port cover.
- The volume formula assumes a **cylindrical** inner bottle. Note the shape of your bottle, because a tapered bottle needs multi-point calibration.
- For the industrial story: document the bill of materials, a test log and a battery-life measurement.

## 14. Windows setup

Everything needed to continue on Windows 10 or 11.

1. **Copy the project folder** (`smart waterbottle`, including `docs/`, `firmware/` and this README) to the Windows machine. This folder is not a git repository. If you want version history, run `git init` and commit before or after copying.
2. **Install VS Code**, then the **PlatformIO IDE** extension. PlatformIO installs its own Python and toolchains, so you do not need to install Python separately. Open the `firmware` folder as the PlatformIO project.
3. **USB driver:** the ESP32-S3 uses native USB, so Windows 10/11 usually needs no driver. After plugging in the board, the port appears as a **COM port** in Device Manager (Ports (COM & LPT)).
4. **Flashing:** use the PlatformIO Upload button (or `pio run -t upload`). If the board does not show up as a COM port, put it in bootloader mode: hold the **BOOT** button, tap **RESET**, release BOOT (or hold BOOT while plugging in USB). After uploading, press RESET.
5. **Project config (the real file is [firmware/platformio.ini](firmware/platformio.ini)):**

   ```ini
   [env:esp32-s3-supermini]
   platform = espressif32
   board = esp32-s3-devkitc-1
   framework = arduino
   monitor_speed = 115200
   board_upload.flash_size = 4MB
   board_build.partitions = default.csv
   build_flags =
     -DARDUINO_USB_MODE=1
     -DARDUINO_USB_CDC_ON_BOOT=1
   lib_deps =
     olikraus/U8g2
   ```

   This assumes a **4 MB flash** chip. If upload fails or the board boot-loops, check the chip's flash size. Set `upload_port` / `monitor_port` to your COM port (for example `COM5`) if it is not detected automatically.
6. **Serial monitor:** with `ARDUINO_USB_CDC_ON_BOOT=1`, `Serial` prints go over the USB port. Windows may re-enumerate the COM port after each reset or sleep, so reopen the monitor if it disconnects.
7. **Linux commands used so far** (run from the `firmware` folder, `pio` lives in `~/.platformio/penv/bin`):

   ```bash
   pio run                  # build
   pio run -t upload        # build and flash
   pio device monitor       # serial monitor at 115200 baud
   ```

   The first build downloads the toolchain and takes a few minutes, later builds take seconds.
8. **Paths with spaces:** the folder name contains a space. PlatformIO handles it, but if any script breaks, rename the folder to `smart-waterbottle`.
9. **Phone app on Windows:**
   - **Flutter:** install the Flutter SDK and Android Studio (for the Android SDK). Run `flutter doctor` and fix what it reports. Use a real Android phone with USB debugging for BLE testing. The emulator does not do real Bluetooth.
   - **React Native:** install Node.js LTS, Android Studio and a JDK.
   - **iOS builds need a Mac.** You cannot build for iPhone on Windows. Decide early whether iOS is needed.
10. **Test tools on Windows:** use **Chrome or Edge** for `tools/ble-test.html` (Firefox has no Web Bluetooth). For `ble_monitor.py`, install Python 3, then from the `tools` folder run `python -m venv venv`, `venv\Scripts\pip install bleak` and `venv\Scripts\python ble_monitor.py`. Recreate the venv, because the Linux one does not work on Windows.
11. **Using the Arduino IDE instead of PlatformIO:** the full firmware was built and tested only with PlatformIO. To use the Arduino IDE for the wiring test (`firmware/arduino_sensor_test/arduino_sensor_test.ino`), install the libraries U8g2, VL53L0X (Pololu), OneWire and DallasTemperature, and set Board = ESP32S3 Dev Module, USB CDC On Boot = Enabled, Flash Size = 4MB. For the full firmware in the Arduino IDE you would also need esp32 board package **2.0.17** (3.x removed the LEDC calls used by the buzzer) and NimBLE-Arduino **1.4.3** (2.x has a different API), and the code must go in a `.cpp` tab next to an empty `.ino`, because the IDE's automatic function declarations break the custom types. Close the Arduino IDE's Serial Monitor before uploading from PlatformIO, since it holds the port.
12. **Useful tools:** the **nRF Connect** phone app for testing BLE, a multimeter for the sleep-current measurement, and Windows Device Manager for the COM port.

## 15. Build and test order

1. Menu UI on the OLED with three buttons (**done**).
2. Add the VL53: confirm 0x29 and a distance reading, then replace `readDistanceMm()` and run the calibration for real.
3. Add the DS18B20 and read the temperature.
4. Add the A3144 and the magnet: confirm the output goes LOW at about 5-10 mm when the sensor is powered.
5. Add the battery and the voltage divider, and calibrate the reading against a multimeter.
6. Measure the sleep current. Remove the LEDs and fix the regulator if it is above about 1 mA.
7. Write the lid-poll state machine, drink detection and the event log.
8. BLE GATT server with live status, events, clock and goal (**done**, tested with the Chrome page and the Python monitor).
9. Build the minimal phone app (scan, connect, download, store, daily total). Add BLE pairing/encryption.
10. Assemble in the bottle, seal it, and run a battery-life test.

## 16. Risks and edge cases

| Risk | Mitigation |
|---|---|
| A3144 is out of spec at 3.3 V | Test it, or use a reed switch or DRV5032 |
| Board draws too much in sleep (LEDs, regulator) | Remove LEDs, swap to a low-Iq LDO, measure early |
| VL53 minimum range (about 40 mm) | Leave a gap between the sensor and the full line (the calibration refuses closer readings) |
| Condensation or droplets on the sensor window | Hydrophobic or anti-fog window, wait and take 2 readings |
| Sloshing or tilt gives bad readings | Settle delay, median filter, optional IMU or tilt check |
| Metal body blocks BLE | Antenna in a plastic cap section |
| Tapered bottle (non-uniform cross-section) | Multi-point calibration or a lookup table |
| Lid opened and closed quickly several times | Only the last close matters. The settle delay covers it |
| Refill vs drink | A rise in level is a refill and resets the baseline |
| Spill or pour-out | Flag single drops larger than about 1 L for confirmation |
| Clock drift (no RTC) | The phone sets the time and timezone on every connect, the bottle restores the last saved time after a reset, a resync is flagged after 24 h, and events carry sequence numbers |
| Boot loop after a firmware change involving BLE / NVS | Erase the flash (`pio run -t erase`) and re-flash. This resets saved settings |
| Anyone nearby can connect while the bottle advertises | Add pairing/bonding and encryption before the demo |
| Web Bluetooth page does not work in Firefox | Use Chrome, Chromium or Edge, or the Python monitor |
| Magnet chatter near the threshold | Debounce about 100 ms |
| Flash size assumed to be 4 MB | Check the chip if upload or boot fails |
| Prototype judged as not functional by IPS | Must be a real working device with a documented test log and battery measurement, not a simulation |
| iOS not buildable on Windows | Decide early. Android only is acceptable for the demo |

## 17. Plan to the deadline

The call closes on **31 October 2026**. This README was last updated on 13 October 2026, which leaves about **18 days**.

| Days | Work |
|---|---|
| 1-3 | Menu UI (**done**). Connect the VL53 and DS18B20, measure the board's sleep current, remove the LEDs. |
| 4-7 | Firmware: real sensors in the menu, lid polling in light sleep, event log. |
| 8-11 | Real BLE and a minimal phone app (sync and daily total). |
| 12-14 | Build into the cap, seal it, wire the battery, run a battery-life test. |
| 15-16 | Demo prep, one-page spec sheet, short pitch. |
| 17-18 | Buffer, then register through the form (https://forms.gle/HSA52okzvcapoRjN7) and contact the IPS office. |

To fit the time, get the **real sensors** into the working menu first, because the call only accepts functional prototypes. Add the health calculations and the deeper app features after the demo works.

## 18. Open questions

- Which VL53 model is it: L0X or L1X? Does the breakout have an XSHUT pin?
- App framework: Flutter, React Native or native Android? Is iOS needed?
- Is the red LED near the USB port the always-on power LED? Is the RGB LED on GPIO48? (Verify by measuring current before and after removing them.)
- Does the A3144 switch reliably at 3.3 V with your magnet and the closing distance you need?
- Bottle shape (cylindrical or tapered) and whether it is stainless steel.
- Should the bottle send reminders and goals itself, or only log and let the phone do that?
- Is a dedicated Back button wanted (a fourth button), or is a long press on OK enough?
- Should the calibration also offer "enter the known volume, derive the diameter"?
- What is the flash size of the board (assumed 4 MB)?
- Does Menu > Clock show the correct local time after a sync, and "approx" after pressing RESET? (Not yet checked on the bottle.)
- Should the clock use an external DS3231 RTC, or is sync-on-connect plus the saved time enough?

## 19. Project layout

```
smart waterbottle/
├── README.md              this file
├── PROJECT_CONTEXT.md     hand-over summary of the whole project, for starting a new Claude session or project
├── docs/
│   ├── concept-review.pdf       concept and technical review (snapshot of the shared document)
│   ├── vit-eoi-poster.jpg       the problem statement
│   ├── super-mini-board.png     board picture (LEDs, buttons, pads)
│   └── super-mini-pinout.webp   pinout reference
├── firmware/              PlatformIO project for the ESP32-S3
│   ├── platformio.ini
│   ├── src/main.cpp             menu UI, calibration, sensors, BLE, clock, alerts, logging lock, key lock
│   ├── arduino_sensor_test/     Arduino IDE sketch: OLED + VL53L0X + DS18B20 wiring test (prints to the screen and the serial monitor)
│   └── test_sketches/           standalone hardware tests, each with its own PlatformIO env
│       ├── oled_test.cpp            `pio run -e oled-test -t upload`: I2C scan and display tests
│       ├── motor_test.cpp           `pio run -e motor-test -t upload`: GPIO13 on 10 s / off 10 s
│       └── buzzer_test.cpp          `pio run -e buzzer-test -t upload`: GPIO3 on 10 s / off 10 s (active buzzer)
├── tools/                 BLE test tools
│   ├── ble-test.html            Web Bluetooth test page (Chrome / Edge)
│   └── ble_monitor.py           command-line monitor (needs `pip install bleak`)
└── app/
    └── README.md              developer guide for the phone app (Bluetooth protocol, sync procedure, data rules). The app code goes here
```
