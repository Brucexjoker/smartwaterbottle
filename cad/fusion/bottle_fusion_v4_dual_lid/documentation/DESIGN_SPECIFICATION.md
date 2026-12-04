# Smart Water Bottle V4 - design specification

> **Dual-lid revision.** This folder is the working copy of V4 with the removable main lid, hinged flip-top spout and lanyard eyelet. The lid is described in `DUAL_LID_DESIGN.md`; where this document mentions the passive lid of V4.0, that file takes precedence. Everything below the lid is unchanged from V4.0.

Status: **geometrically checked CAD model** (generated and verified in Fusion 360 on 2026-12-05). Nothing in this
document is a physical test result. Component dimensions marked *placeholder* are not yet measured.

## 1. Verified requirements summary (from the repository)

| Area | Requirement carried into V4 | Source |
|---|---|---|
| Controller | ESP32-S3 Super Mini, native USB-C, on-board LiPo charger, BAT pads on the underside | `README.md` section 4, `docs/super-mini-board.png` |
| Level | VL53L0X on I2C (0x29), SDA GPIO9 / SCL GPIO8, 100 ms timing budget, burst of 16 readings | `firmware/src/main.cpp` |
| Level maths | `volume = pi * (d/2)^2 * (empty - now) / 1000`, cylindrical chamber assumed, 40 mm minimum range | `main.cpp` `volumeMl`, `MIN_RANGE_MM` |
| Temperature | DS18B20 stainless probe, GPIO7, 4.7 kOhm pull-up | `main.cpp`, `PROJECT_CONTEXT.md` section 5 |
| Display | 0.91 inch 128 x 32 SSD1306 at 0x3C, build env `bottle-128x32` (rotated 180 degrees) | `firmware/platformio.ini` |
| Buttons | UP GPIO10, DOWN GPIO11, OK GPIO12, to ground, short and 0.6 s long press | `main.cpp` |
| Feedback | Passive buzzer on GPIO3 and motor on GPIO13, each through an NPN transistor | `README.md` section 5 |
| Planned | XSHUT GPIO4, Hall power GPIO5 / output GPIO6, battery ADC GPIO1 | `PROJECT_CONTEXT.md` section 5 |
| Radio | BLE; antenna must stay in plastic, away from battery and metal | `PROJECT_CONTEXT.md` section 11.3 |
| Enclosure brief | ToF at the top, everything else in a removable threaded base, 0.91 inch OLED | `PROJECT_CONTEXT.md` section 11 |
| V3 limits | Pogo pins and contact rings at both joints, 105 mm diameter, untested script | `cad/fusion/bottle_fusion_v3` |

The firmware is not modified by V4. The pin map is unchanged.

## 2. Product envelope - target against result

| Parameter | Target | V4 result | Note |
|---|---|---|---|
| Usable capacity | 850 ml | **850.0 ml** | Measured from the CAD water body at the fill line |
| Internal diameter | 82 mm | 82 mm | Constant from floor fillet to mouth |
| External diameter | 90-94 mm | 91 mm body, 94 mm bands | Lid, collars and base are the wider bands |
| Wall thickness | 3-4.5 mm | 4.5 mm, 3.2 mm behind the wiring channel | |
| Water column | about 161 mm | 161.37 mm | 160.95 mm ideal + fillet and probe allowance |
| Optical clearance | 40 mm | 40 mm | Sensor face to fill line |
| Base enclosure height | 34 mm | 30 mm visible base + 12.6 mm lock collar; dry module 40 mm to the seal | **Exceeds target, see DESIGN_DECISIONS D-07** |
| Main lid height | 17 mm | 13.3 mm | Complete lid assembly with spout and flip cap: 24.9 mm |
| Overall height | about 260 mm | **275.1 mm** | 263.5 mm to the main lid top + 11.6 mm of spout and flip cap |
| ToF inclination | 10 degrees, 0-20 adjustable | 10 degrees active; 0 / 5 / 10 / 15 / 20 cartridges | |
| Display, buttons | Front, UP-DOWN-OK | Front flat, 12.5 mm pitch | |
| USB-C | Right side, about 90 degrees | +X, port centre 12.63 mm above the table | |

## 3. Functional requirements and how they are met

| Requirement | Implementation | Verification status |
|---|---|---|
| Sensor stationary, no electronics in either lid | Pod in the fixed collar; main lid and flip cap are purely mechanical | CAD: no electrical part in assembly 01 |
| Drink without unscrewing | Hinged flip cap over a 20 mm spout, snap latch, 120 degree stop | CAD: swept through its travel, no unexpected contact |
| Lanyard attachment | Eyelet integral with the main lid at 225 degrees | Calculated service safety factor 4.2; not load tested |
| Interchangeable sensor angle | Five cartridges, identical exterior, top-loaded | CAD: all five built; fit needs a print |
| Dry concealed wiring | Rear spine channel behind a removable cover, potted gland in the floor ring | CAD: harness to water 2.5 mm of solid wall |
| Sealed chamber floor | Floor is part of the chamber; base seal is a second, separate barrier | CAD only; leak test planned |
| Base removal without twisting wires | Rotating union collar on a keyed, non-rotating base | CAD; coupon C planned |
| Individual mounting for every part | See COMPONENT_PLACEMENT.md | CAD interference check: 0 |
| Serviceability | Cartridge from the mouth, harness from the rear cover, electronics on one carrier | Assembly order reviewed, not yet built |

## 4. Operating limits (declared, not validated)

- Cold and room-temperature liquids only, 5 to 40 degrees C. Hot liquids are **not approved** (battery, see BATTERY_SAFETY.md).
- Hand wash only. No dishwasher, no microwave, no freezing.
- Not approved for drinking-water contact until the material route in MANUFACTURING_GUIDE.md is validated.
- No IP rating is claimed. The design intent is IP67 for the electronics module with the USB cover closed.
