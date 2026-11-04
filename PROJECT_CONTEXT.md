# Smart Water Bottle: project context

**Purpose of this file.** It is a complete hand-over of the project, written so that a new Claude session (for example inside a Claude Project) can continue without the old chat. Read it top to bottom once. Sections 1 to 3 orient you, sections 4 to 9 describe what exists, section 10 lists what is open, and **section 11 is the new work: the custom 3D-printed bottle enclosure.**

Last updated: 5 November 2026. Source of truth for code and detail: the repository (section 2). If this file and the repository disagree, the repository is right.

---

## 1. The project in one minute

A smart water bottle built on an **ESP32-S3 Super Mini**. It measures the water level with a **VL53L0X** time-of-flight sensor, reads the water temperature with a **DS18B20** probe, shows information on an **OLED**, gives feedback with a **buzzer** and a **vibration motor**, and syncs its drink log to a phone over **Bluetooth Low Energy (BLE)**. A phone app (being built by a collaborator) stores the history and does the health calculations.

It was started for the **VIT Chennai Office of Intellectual Property Strategy (IPS)** call *Expression of Interest: Product Demo for Industry Technology Transfer*. The call wanted a functional, industrial-grade smart water bottle prototype with real-time temperature display, hydration tracking, long battery life and industrial deployment readiness. **The call's last date was 31 October 2026, which has passed. How the submission went is not recorded here, so ask the owner.** Only a functional prototype qualified: concepts, CAD and simulations did not.

**Where things stand today:** the electronics and firmware work on a perfboard (real sensors, menu, alerts, locks, BLE). The **next phase is the physical product**: a custom 3D-printed bottle that holds everything (section 11).

## 2. People, accounts and places

| Item | Detail |
|---|---|
| Owner | Owns the hardware and the GitHub account `Brucexjoker`. Email on the git commits: `groupprojectclaude@gmail.com` |
| Collaborator | GitHub `Jdr-01`, accepted with **write** access. Building the phone app (name "AQUA" appears in their requests) |
| Repository | `https://github.com/Brucexjoker/smartwaterbottle`, **private**, branch `main`, about 18 commits |
| Concept review document | A Claude Docs document, "Smart Water Bottle: Concept and Technical Review", `https://claude.ai/code/artifact/e20ab3fe-c4bc-473f-bddc-3e1b630e4cbe` (private). A PDF snapshot is in the repo at `docs/concept-review.pdf` (revision 46, 22 October 2026) |
| IPS contact and form | On the poster in `docs/vit-eoi-poster.jpg` (not repeated here) |
| Other repos of the owner | `dcs-3d-lidar`, `aiml_g2`, `wired-to-wireless-mouse-esp32s3`, `landroid_hackathon`, `kk`. Not part of this project |

## 3. How the owner likes to work (carry this over)

- **Commit and push after every set of changes**, and say so. The owner asked for the repo to be kept up to date.
- **Flash the board after firmware changes** when it is connected, and read the serial log to confirm it booted. Say plainly whether something was only built, or also flashed, or also physically observed. **Never claim hardware behaviour (buzzer, vibration, screen) that was not observed.** The owner tests by hand.
- Keep answers short and concrete, with the exact steps to try. Give the pin or the file when asked.
- The owner works on **Linux now** and plans to move to **Windows**; some experiments use the **Arduino IDE** instead of PlatformIO. Both are covered in section 8.
- The owner does not use gendered language in this project; use "they" or "the owner".
- The README, the app guide and this file must be updated when behaviour or pins change.
- Be careful with anything outward-facing (public repos, invites, messages). Ask first. The repo is private on purpose.

---

## 4. Status: what exists

| Area | State |
|---|---|
| OLED menu, 3 buttons, settings in flash | **Working** (128x64 layouts) |
| VL53L0X level measurement and drink detection | **Working in firmware**, tuned from real logs. **Level accuracy not yet verified against measured volumes** |
| DS18B20 temperature | **Working** |
| Calibration (diameter, empty, full) | Implemented, uses the live distance. Not validated against measured volumes |
| BLE service (status, events, control) | **Working**, tested end to end from a laptop |
| Clock sync, timezone, restore after reset, midnight rollover | Implemented and flashed |
| Buzzer and vibration alerts, drink reminders | Implemented. Buzzer heard working in tone mode. Motor "always on" fault was reported once and **not confirmed fixed** |
| Logging lock, undo last drink, key lock | Implemented and flashed. **Not hand-tested by the owner yet** |
| "Find my bottle" command (0x06) | Implemented and flashed. **Never heard on the real bottle** |
| Phone app | Collaborator is building it. Developer guide written (`app/README.md`) |
| Lid sensor (hall) and low-power sleep | **Not built** |
| Event log in flash | **Not built** (RAM only, 64 events) |
| BLE pairing and encryption | **Not built** |
| Battery measurement | **Placeholder** (always 87 percent). No battery or divider wired |
| Battery-life measurement | **Not done** |
| Sealing, enclosure, IP rating | **Not started** (section 11) |

---

## 5. Hardware and wiring (current perfboard build)

**Parts:** ESP32-S3 Super Mini (built-in LiPo charger and USB-C), VL53L0X breakout, DS18B20 stainless waterproof probe with a 4.7 kOhm pull-up, OLED (see below), 3 push buttons, a vibration motor and a buzzer each with an NPN transistor (1 kOhm base resistor, flyback diode across the motor), a 3.7 V 2000 mAh LiPo (planned, not yet in the build).

**Displays.** The first display was a **0.91-inch 128x32 SSD1306**; it **failed** after the sensors were added (a wiring problem was suspected, not confirmed). The build now uses a **0.96-inch 128x64 SSD1306** (address 0x3C). **The final product is meant to use the 0.91-inch 128x32 display again** (section 11), and the firmware currently has only 128x64 layouts.

**Pin map (all on the ESP32-S3 Super Mini):**

| Function | GPIO | Notes |
|---|---|---|
| I2C SDA / SCL | **9 / 8** | Shared by the OLED (0x3C) and the VL53L0X (0x29) |
| DS18B20 data | **7** | 4.7 kOhm to 3V3 |
| Button UP / DOWN / OK | **10 / 11 / 12** | To GND, internal pull-ups |
| Buzzer | **3** | Through an NPN transistor. GPIO3 is a boot-strapping pin: do not hold it high at power-up. Firmware drives it as a tone (`BUZZER_PASSIVE 1`), which sounded best on the buzzer used |
| Vibration motor | **13** | Through an NPN transistor with a flyback diode. A 10 kOhm pull-down from the base to GND is recommended |
| Planned: hall sensor (A3144) | 5 (power), 6 (output, 10 kOhm pull-up to GPIO5) | Not wired. Powered from a GPIO in 1 ms pulses |
| Planned: VL53 XSHUT | 4 | Not wired |
| Planned: battery sense | 1 | 2x 470 kOhm divider and 100 nF. Not wired |

Wiring rules learned the hard way: SDA and SCL must not be swapped; every ground must be common; a DS18B20 wired backwards gets hot and can pull the shared lines down; remove the controller board's always-on LED(s) before measuring sleep current; the board can show up as `/dev/ttyACM0` on Linux and only one program may hold the serial port at a time.

---

## 6. Firmware behaviour (`firmware/src/main.cpp`)

**Toolchain:** PlatformIO, Arduino framework, board `esp32-s3-devkitc-1` with 4 MB flash, USB CDC on boot. Libraries: U8g2, NimBLE-Arduino **1.4.x**, Pololu VL53L0X, OneWire, DallasTemperature. Version limits are important (section 9).

**Buttons.** UP, DOWN, OK. Short press: UP up or increase, DOWN down or decrease, OK select or save. Long press (about 0.6 s): **OK = back or cancel**, **DOWN = start or stop Bluetooth**, **UP = lock or unlock drink logging**.

**Menu (main):** Today, Measure now, Lock logging, Undo last drink, Lock keys now, History, Temperature, Goal, Reminders (Enabled, Interval), Alerts (Sound, Haptics, Test alert), Bluetooth, Settings (Calibrate, Sensor test, Bottle size, Diameter, Units, Timeout, Brightness, Auto-unlock, Key lock, Measure every), Clock, About.

**Settings and defaults (stored in flash):** goal 2400 ml, bottle size 750 ml, units ml/C, display timeout 15 s, brightness 80 percent, reminders on every 60 min, diameter 70 mm, empty distance 230 mm, full distance 45 mm, sound on, haptics on, auto-unlock 10 min, key lock on, measure every 2 min.

**Level measurement and drink detection.** To save battery and ignore sensor noise, the level is measured **once every 2 minutes** (setting 1 to 30), when the display wakes, and on request (Menu > Measure now). Between measurements the sensor is idle and the shown level does not move. Each measurement is a **burst of 16 readings (about 1.6 s)**; the **middle half is averaged**. If the readings spread by more than 12 mm (water moving), it retries up to 3 times 5 s apart, and if still unsteady records nothing. A change larger than the **noise limit** (25 ml, or the volume of 6 mm of water in the bottle if larger) against the last trusted level is a **drink** (drop) or **refill** (rise) and is logged as an event. The level is shown in 5 ml steps. **Automatic drinks do not buzz or vibrate** (this removed the random vibration caused by noisy readings). Measured noise on the bench was a spread of 4 to 12 mm within a burst; in a narrow bottle 8 mm is about 70 ml. The Calibrate and Sensor test screens read live once a second and never log.
Volume formula (cylindrical bottle): `ml = pi x (d/2)^2 x (D_empty - D_now) / 1000`, d = inner diameter in mm. A tapered bottle needs multi-point calibration.

**Locks.** *Logging lock* (hold UP, or the menu): the level still updates but nothing is logged and reminders pause; on unlock the current level becomes the new baseline; it releases itself after the Auto-unlock time. *Undo last drink* adds a **correction event** (flag 0x04) instead of deleting. *Key lock*: when the display turns off the buttons lock, a press only shows the unlock hint for about 2.5 s, **hold OK for 2.5 s to unlock**; it can be switched off in Settings.

**Alerts.** Non-blocking patterns for click, saved, BLE connect or disconnect, error, refill, reminder, and **find my bottle** (about 2.8 s of alternating beeps, sound only, follows the Sound setting). Drink reminders fire every N minutes since the last drink, only between 08:00 and 22:00 local time once the clock is known, and not once the goal is met.

**Clock.** The bottle has no battery-backed clock. The phone writes time and timezone on every connection; the bottle saves it to flash every 30 minutes and restores it after a reset (marked approximate), asks for a resync after 24 hours, and rolls "today" over at local midnight.

**Display timeout and boot.** The OLED sleeps after the timeout. The board boots in about 1 second.

---

## 7. BLE protocol (summary; the full text is in `README.md` section 10 and `app/README.md`)

- Name `SmartBottle-XXXX` (last two bytes of the MAC), advertises **only after the user starts it** (hold DOWN, or Menu > Bluetooth) for **60 s**; one connection at a time; **no pairing or encryption yet**. Does not re-advertise after a disconnect.
- Service `b07e1000-5a1c-4d6e-9a53-0b0771e00001`. Characteristics: **Status** `...0002` (Read, Notify, 10 bytes, pushed every second), **Events** `...0003` (Notify, 12 bytes each, 1-byte `0x00` ends a sync), **Control** `...0004` (Write).
- All values little-endian. **Status:** level ml (u16), temperature x100 (i16, **-32768 = no reading**), battery percent (u8, placeholder), today ml (u16), goal ml (u16), flags (u8: bit0 clock set, bit1 resync due, bit2 logging locked).
- **Event:** timestamp UTC (u32), level ml (u16), change ml (i16, negative = drink), temperature x100 (i16), flags (u8: bit0 refill, bit2 correction, bit6 approximate time, bit7 clock not set), seq (u8).
- **Control commands:** `0x01` set time (u32 unix UTC, optional i16 timezone minutes), `0x02` acknowledge up to seq (u8), `0x03` send unacknowledged events, `0x04` set goal (u16 ml, 500 to 5000), `0x05` lock (1) or unlock (0) logging, `0x06` **find my bottle** (single byte).
- Sync: connect, subscribe to Status and Events, write time, write `0x03`, collect events until the 1-byte marker, then acknowledge the last seq.
- The event log is **RAM only (64 entries)**; a reboot loses unsynced events.

---

## 8. Repository layout and how to build, flash and test

```
smart waterbottle/
├── README.md                  full technical record (all sections)
├── PROJECT_CONTEXT.md         this file
├── app/README.md              developer guide for the phone app (protocol, sync, data rules)
├── docs/                      poster, board photo and pinout, concept-review.pdf
├── firmware/
│   ├── platformio.ini         envs: esp32-s3-supermini (default), oled-test, motor-test, buzzer-test
│   ├── src/main.cpp           the whole firmware
│   ├── arduino_sensor_test/   Arduino IDE sketch: OLED + VL53L0X + DS18B20 wiring test (DS18B20 on GPIO7)
│   └── test_sketches/         oled_test.cpp, motor_test.cpp, buzzer_test.cpp
└── tools/
    ├── ble-test.html          Chrome / Edge Web Bluetooth test page (live cards, charts, lock, find bottle)
    └── ble_monitor.py         command-line monitor (needs `pip install bleak`; `--find` makes the bottle beep)
```

**Linux (PlatformIO lives in `~/.platformio/penv/bin`):** from `firmware/`: `pio run` (build), `pio run -t upload` (flash), `pio device monitor` (serial at 115200). `pio run -e oled-test -t upload` flashes a standalone test.
**Windows:** install VS Code and the PlatformIO extension, open the `firmware` folder, press Upload. The board shows up as a COM port; if it does not, hold BOOT, tap RESET, release BOOT.
**Arduino IDE:** the wiring test sketch works with ESP32 board package 2.x or 3.x. The full firmware needs board package **2.0.17** (3.x removed the LEDC calls used by the buzzer) and NimBLE-Arduino **1.4.3** (2.x changed the API), and must live in a `.cpp` tab next to an **empty** `.ino` (the IDE's automatic declarations break the custom types).
**Testing Bluetooth:** hold DOWN on the bottle (keys unlocked), then open `tools/ble-test.html` in **Chrome or Edge** (Firefox has no Web Bluetooth), or run `ble_monitor.py`.

---

## 9. Lessons learned (do not repeat these mistakes)

- **Boot loop after the first BLE build** (stack smashing in NimBLE restoring keys): `pio run -t erase` then re-flash fixed it. The exact trigger was never found.
- **Serial port busy:** the Arduino IDE Serial Monitor (or any monitor) blocks uploads. Close it first.
- **A dead I2C bus** (display and sensor not answering, 53 s boot) was a wiring fault; a sketch that checks each line and address located it. The first display was lost.
- **Firefox cannot use Web Bluetooth**; use Chrome, Chromium or Edge.
- `bluetoothctl` on Linux did not show the Events notifications even though they were sent; a real client (bleak, Chrome) receives them.
- The VL53L0X is **noisy over water in a narrow bottle** (several mm). Averaging a burst, a noise limit, and measuring on a schedule fixed the false drinks. The sensor's view may also hit the bottle wall: centre it, keep a clear flat window, and consider a short matte-black tube around the lens.
- The VL53L0X minimum range is about **40 mm**: the water at the full line must stay below that gap.
- The first-boot message `nvs_open failed: NOT_FOUND` is harmless.
- GPIO3 (buzzer) is a strapping pin; GPIO0, 45 and 46 are too.
- Flash assumed to be 4 MB; if an upload fails or the board loops, check the real flash size.

## 10. Open items and backlog

1. **Enclosure and the 0.91-inch display** (section 11): the main next phase.
2. **Firmware: 128x32 layout** for the 0.91-inch display: **added** as a build option (`pio run -e bottle-128x32 -t upload`, see section 11.4). It compiles but has **not yet been seen on a real 128x32 screen**. Try it first with the `bottle-128x32-preview` build on the current 128x64 panel.
3. Lid sensor (A3144 or a better part) and **low-power light sleep**; then measure the real standby current (target under 1 mA) and run a battery-life test. Remove the board's always-on LEDs and check the regulator.
4. **Flash event log** (about 4000 events) instead of RAM.
5. **Battery measurement** (divider on GPIO1 or the board's fuel gauge) so the percentage is real.
6. **BLE pairing and encryption.**
7. **Verify the level accuracy** against measured volumes after calibration, and decide whether a multi-point calibration is needed.
8. Hands-on tests still owed: logging lock, key lock, undo, find my bottle (audible), motor behaviour with the base pull-down resistor.
9. Possible: expose raw distance and battery in the BLE data, add a protocol version byte, move the review document and PDF to match the later work, write the IP and licence checks.
10. The phone app (collaborator) and its documents (`PROJECT_CONTEXT.md` and `APP_PLAN.md` of the app project are **not in this repo**).

---

## 11. NEW WORK: custom 3D-printed bottle enclosure

### 11.1 The owner's brief (their words, organised)

- Design a **custom 3D bottle in which all the components fit.**
- **The ToF (VL53L0X) sits at the top**, looking down at the water.
- **The battery, the microcontroller and everything else sit in the bottom.**
- Use the **0.91-inch 128x32 OLED** because its **height is small**, which suits the limited space.
- The **bottom part must be on a thread**, so it can be **removed for cleaning** (extra safety for the electronics) **or for another purpose** (charging, service).

### 11.2 What goes where

| Zone | Contents |
|---|---|
| **Top (cap)** | VL53L0X facing down behind a clear, flat, sealed window. Lid or cap position sensor (hall sensor in the neck and a magnet in the cap, if kept). Possibly a vent |
| **Body (the water tube)** | Plain bottle volume. Must be food-safe, cleanable, and cylindrical inside (the volume formula assumes constant diameter). A route for the wires between top and bottom |
| **Bottom (screw-on electronics module)** | ESP32-S3 Super Mini, LiPo battery, charging port (USB-C), 3 buttons, **0.91-inch OLED with a window**, buzzer, vibration motor, DS18B20 probe, wiring |

### 11.3 The key design problems to solve first (flag these early)

1. **Wiring between the cap and the base.** The VL53L0X (4 or 5 wires: VIN, GND, SDA, SCL, optional XSHUT) and the lid sensor (3 wires) are at the top, the controller is at the bottom. Wires must run the full height of the bottle **outside the water**, for example in a sealed groove or tube in the wall. Over 20 to 30 cm, I2C should run at a low speed (100 kHz) with good pull-ups (about 4.7 kOhm) and the wires kept tidy; test before finalising.
2. **Separable joints must carry signals.** If the base unscrews (and the cap opens), the wires need **connectors at each separable joint**: spring pins (pogo pins) and contact rings, or magnetic connectors, placed **outside the wet area** and protected from water. Decide which parts are separable (base only, or base and cap).
3. **Waterproofing the threaded base.** An **O-ring or flat gasket** at the thread, a printed material that is watertight (print orientation, wall thickness, sealing or coating), and a food-safe surface in contact with the water. Plan an IP rating target (the review document aimed at IP67 for the cap electronics) and a leak test.
4. **The DS18B20 probe at the bottom** must touch the water: pass it through the top face of the base module (the "floor" of the bottle) with a sealed feed-through, or use a stainless contact pad. It is a waterproof probe, but its cable entry must be sealed.
5. **The ToF line of sight.** Keep the gap of at least **40 mm** between the sensor and the full water line. Keep the beam clear of the wall (centred, straight down), use a flat clear window, and think about condensation and droplets on it.
6. **Display and controls in a small base.** The 0.91-inch module is about **30 mm active width and 11.5 mm active height** (the PCB is typically about 38 x 12 mm; **measure the real part**). It needs a window or opening; the three buttons need sealed, reachable positions (buttons on the side of the base, sealed caps or a flexible membrane).
7. **The antenna.** A metal body blocks Bluetooth. Keep the ESP32's antenna end in plastic, away from the battery and metal.
8. **Battery and charging.** The LiPo (2000 mAh planned, size depends on the cell chosen) needs protection, a safe location, ventilation or a vent plug for pressure, and **USB-C access that stays sealed** (a port cover or a gasket). The Super Mini has a charger onboard; the BAT pads on the underside take the cell.
9. **Heat and weight.** Heavy parts low make the bottle stable. Keep the electronics away from hot water; a hot drink next to a LiPo is a risk, so decide whether hot liquids are allowed.
10. **Serviceability.** Where does the owner plug in USB for flashing during development? Consider a hidden flashing port or a removable base that exposes the USB-C.

### 11.4 What changes in the firmware and the electronics

- **Display layouts (done, needs a visual check):** the final display is **128x32**, and the firmware now has a compile-time option for it: environment `bottle-128x32` (the real module) and `bottle-128x32-preview` (the same compact layouts on the current 128x64 panel). Layouts for every screen, including the locks, live calibration, sensor test and key-lock screen, are in `main.cpp` under `#if DISPLAY_32`. Background, from before it was built: the old 32-pixel layouts existed in git history: `git show 516a324:firmware/src/main.cpp` (that version still has 32-pixel layouts; it set the 128x64 driver, so for the real 128x32 screen use `U8G2_SSD1306_128X32_UNIVISION_F_HW_I2C u8g2(U8G2_R2, U8X8_PIN_NONE, PIN_SCL, PIN_SDA);`, where `U8G2_R2` rotated it 180 degrees to suit how that module was mounted). Add a compile-time switch (for example `#define DISPLAY_128X32`) so both layouts live in the code, then re-apply the newer screens (locks, Measure now, etc.) to the 32-pixel layouts.
- **Calibration and geometry:** the empty and full distances and the diameter will change with the real body; recalibrate in the final bottle. The ToF now looks down a tube of fixed length.
- **Lid detection:** the hall sensor plus magnet idea (section 10) can wake the bottle only when the cap closes, which is also the cue to measure.
- **Pins are free to change** because nothing is soldered into a final PCB yet, but update the firmware constants, `README.md` and this file together.

### 11.5 Things to measure before modelling (the owner has the parts)

Overall size and hole positions of: ESP32-S3 Super Mini (about 22.5 x 18 mm typical), the VL53L0X breakout board (and its lens position), the 0.91-inch OLED module (PCB and active area), the LiPo cell chosen, the USB-C connector position, the three buttons, the buzzer and motor diameters, the DS18B20 probe diameter and cable. Then the target bottle: outside and inside diameter, wall thickness, interior height, thread type and pitch, the full line height, and the volume target (for example 500 or 750 ml).

### 11.6 Suggested approach

1. Write a one-page **requirements list** from section 11.1 plus the measured dimensions: target volume, interior diameter, which parts must be separable, IP target, printing process and material (FDM with a food-safe filament and a sealed liner, or SLA resin, or a purchased stainless body with a printed base and cap).
2. Decide the **cap-to-base connection method** (section 11.3 items 1 and 2) before any CAD, because it sets the geometry.
3. Model in a **parametric CAD** tool (OpenSCAD, FreeCAD or Fusion 360), with variables for the diameter, wall, thread and component sizes, so the design can change after the first print.
4. Print a **fit-check prototype** of the base module only (no water) to check the component layout, the display window, the buttons and the cable routes.
5. Print a **leak-test** version of the thread and gasket with water and no electronics.
6. Assemble, then run the battery-life and accuracy tests from the review document.

### 11.7 Questions the next session should ask the owner

1. Will the body be a printed part, or a bought stainless or glass bottle with only the cap and the base printed?
2. What volume and diameter, and what printer and material?
3. Should the cap also be removable and carry a connector, or is only the base separable?
4. Hot liquids allowed or not?
5. How should the owner charge and flash it: a USB-C port on the base?
6. Which parts must be reachable by the user (buttons, display, charging port)?
7. Is the hall sensor and magnet for cap detection still wanted, or will another sensor do?

---

## 12. Quick facts and numbers

- Power budget idea: 2000 mAh over 20 days allows about 4 mA average; estimated light-sleep standby 0.3 to 0.8 mA plus about 2.5 mAh per day for events. **None of it is measured.**
- VL53L0X timing budget is set to 100 ms per reading for lower noise; a measurement burst takes about 1.6 s and blocks the loop while it runs.
- Event timestamps are UTC; the bottle uses the timezone only for local time and the midnight rollover.
- The default state of a fresh board: no clock, no calibration (placeholders 70 mm, 230 mm, 45 mm), Bluetooth off.
- Good first things to do in a new session: read `README.md` sections 5, 6, 7 and 10, then `app/README.md`, then skim `firmware/src/main.cpp` (about 1400 lines, one file).
