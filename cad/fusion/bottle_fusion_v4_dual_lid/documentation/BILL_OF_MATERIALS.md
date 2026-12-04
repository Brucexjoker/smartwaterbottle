# Bill of materials

> **Dual-lid revision.** This folder is the working copy of V4 with the removable main lid, hinged flip-top spout and lanyard eyelet. The lid is described in `DUAL_LID_DESIGN.md`; where this document mentions the passive lid of V4.0, that file takes precedence. Everything below the lid is unchanged from V4.0.

Masses are CAD volume x 1.25 g/cm3 (solid PETG); real prints with infill are lighter. Prices are not given.
Quantities are for one bottle.

## Printed parts (rigid: PETG or ASA)

| # | Part | File in `out/stl` | Qty | Mass (g) | Note |
|---|---|---|---|---|---|
| P1 | Chamber (vessel + floor + keys) | `03_chamber_monolithic_vessel_floor_keys.stl` | 1 | 322 | Wet part: see material route in MANUFACTURING_GUIDE.md |
| P2 | Stationary sensor collar | `02_stationary_sensor_collar.stl` | 1 | 57 | Wet part |
| P3 | Main lid with spout, hinge supports, latch catch, stop, eyelet | `01_main_lid_with_spout_hinge_supports_eyelet.stl` | 1 | 42 | Wet part |
| P3a | Flip cap with knuckle, thumb tab, latch arm | `01_flip_top_lid_with_knuckle_tab_latch.stl` | 1 | 6.4 | Wet part |
| P3b | Hinge pin retaining plug | `01_hinge_pin_retaining_plug.stl` | 1 | 0.1 | |
| P4 | ToF cartridge 0 / 5 / 10 / 15 / 20 degrees | `cartridges/tof_cartridge_XXdeg.stl` | 1 fitted (print all 5) | 1.7 each | Print in matt black |
| P5 | Sensor service cover | `02_sensor_service_cover.stl` | 1 | 1.7 | Wet side |
| P6 | Conduit cover | `03_conduit_cover.stl` | 1 | 1.9 | |
| P7 | Probe gland ring | `03_probe_gland_ring.stl` | 1 | 0.1 | |
| P8 | Rotating locking collar | `04_rotating_locking_collar.stl` | 1 | 13 | |
| P9 | Collar retaining ring | `04_collar_retaining_ring.stl` | 1 | 1.5 | Split ring |
| P10 | Non-rotating base enclosure | `04_nonrotating_base_enclosure.stl` | 1 | 39 | |
| P11 | Internal electronics carrier | `04_internal_electronics_carrier.stl` | 1 | 29 | |
| P12 | Battery retention deck | `06_battery_retention_deck.stl` | 1 | 4.3 | |
| P13 | ESP32 mounting bracket | `06_esp32_mounting_bracket.stl` | 1 | 0.4 | |
| P14 | OLED mounting bracket | `05_oled_mounting_bracket.stl` | 1 | 1.5 | |
| P15 | Buzzer mount, motor mount | `06_buzzer_mount.stl`, `06_motor_mount.stl` | 1 each | 3.5 | |
| P16 | Button caps UP, DOWN, OK | `05_button_cap_*.stl` | 3 | 0.1 | |
| P17 | Button actuators | `05_button_actuator_x3.stl` | 3 | 0.1 | Print three |

## Flexible parts (cut from sheet, or print in TPU for fit checks: `out/stl/flexible`)

| # | Part | Material | Qty |
|---|---|---|---|
| F0 | Flip-top seal (disc + plug) and vent pad | Food-grade silicone 40 Shore A | 1 + 1 |
| F1 | Main lid gasket | Food-grade silicone sheet 1.5 mm, 50 Shore A | 1 |
| F2 | Optical window seal | Food-grade silicone sheet 1.0 mm, 40 Shore A | 1 |
| F3 | Sensor cover gasket | Food-grade silicone sheet 0.8 mm | 1 |
| F4 | Base seal | Silicone sheet 1.5 mm, 40 Shore A | 1 |
| F5 | Button membrane | Silicone sheet 0.6 mm | 1 |
| F6 | Display gasket | Double-sided acrylic foam tape 0.25 mm, die-cut frame | 1 |
| F7 | USB-C protective cover | Silicone or TPU 60 Shore A | 1 |

## Purchased mechanical parts

| # | Part | Specification | Qty |
|---|---|---|---|
| M1 | Carrier O-ring | 87 mm inside diameter x 1.5 mm section (stretch fit), NBR or silicone | 1 |
| M2 | Probe O-ring | 6 x 2 mm, EPDM or silicone | 1 |
| M3 | Screw O-rings | 2.5 x 1 mm | 4 |
| M4 | Heat-set inserts | M2.5 x 4 mm, brass | 6 (4 base, 2 pod) |
| M5 | Carrier screws | M2.5 x 10 pan head, A2 stainless | 4 |
| M6 | Cover screws | M2.5 x 6 countersunk, A2 stainless | 2 |
| M7 | Self-tapping screws | M2 x 8 for plastic | 9 (3 deck, 2 ESP32 bracket, 2 OLED bracket, 2 switch board) |
| M8 | Sensor board screws | M2 x 5 self-tapping | 2 |
| M9 | Optical window | Clear cast PMMA 9.5 x 6.5 x 1.0 mm | 1 per cartridge |
| M10 | Display lens | Clear PMMA or PC 31 x 10 x 1 mm, black border print | 1 |
| M11 | Acoustic vent | ePTFE adhesive vent, 8 mm | 1 |
| M12 | Hinge pin | 2.5 x 23.6 mm, A2/A4 stainless dowel or PEEK rod | 1 |
| M12a | Lanyard or wrist strap | Flat, up to 8 x 4 mm section | 1 |
| M13 | Foam pads | 0.5 mm closed-cell foam: under cell, motor face, buzzer face ring | 3 |
| M14 | Adhesives | Food-contact epoxy; neutral-cure silicone; silicone adhesive | - |

## Electronics (existing hardware unless noted)

| # | Part | Qty | Note |
|---|---|---|---|
| E1 | ESP32-S3 Super Mini | 1 | |
| E2 | VL53L0X breakout | 1 | |
| E3 | OLED 0.91 inch 128 x 32 SSD1306 | 1 | Build env `bottle-128x32` |
| E4 | DS18B20 stainless probe 6 x 30 mm | 1 | |
| E5 | LiPo 3.7 V 2000 mAh with protection circuit | 1 | 103450 size assumed |
| E6 | Tactile switch 6 x 6 x 4.3 mm | 3 | |
| E7 | Passive buzzer 12 mm | 1 | |
| E8 | Coin vibration motor 10 x 2.7 mm | 1 | |
| E9 | NPN transistor, 1 kOhm x 2, 10 kOhm, diode, 4.7 kOhm, 470 kOhm x 2, 100 nF | 1 set | Driver board |
| E10 | Hall sensor, 3.3 V micro-power (for example DRV5032), optional | 1 | Replaces A3144 |
| E11 | Connectors: 7-pin and 3-pin wire-to-board, 7-pin inline, 2-pin battery | 1 set | New |
| E12 | Wire 30 AWG silicone, 7 colours | 2.5 m | New |
| E13 | Perfboard or custom PCB: switch board 38 x 6.5, connector board 25 x 7.5, driver 30 x 24 mm | 3 | New |
