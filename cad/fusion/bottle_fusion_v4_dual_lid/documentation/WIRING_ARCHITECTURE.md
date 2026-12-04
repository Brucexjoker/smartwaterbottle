# Wiring architecture

> **Dual-lid revision.** This folder is the working copy of V4 with the removable main lid, hinged flip-top spout and lanyard eyelet. The lid is described in `DUAL_LID_DESIGN.md`; where this document mentions the passive lid of V4.0, that file takes precedence. Everything below the lid is unchanged from V4.0.

## Route

```
VL53L0X breakout (in the cartridge)
  -> wire chase up the cartridge rear wall (pressed by the cover pad: strain relief)
  -> dry port under the lid shoulder            Z 247.4 to 249.0
  -> vertical bore in the collar wall (rear)    7 x 1.8 mm
  -> splice bay at the top of the spine         inline connector: sensor pigtail <-> harness
  -> spine channel behind the removable cover   about 180 mm
  -> tunnel through the chamber floor ring      potted: the permanent wet/dry boundary
  -> service loop under the chamber floor
  -> 7-pin plug on the connector board in the base
```

The Hall sensor (optional) sits in a pocket beside the collar bore and joins the same harness.
The DS18B20 cable leaves the probe under the chamber floor and ends in its own 3-pin plug.
Nothing crosses the lid joint. Nothing passes through water.

## Conductors

| # | Signal | GPIO | Note |
|---|---|---|---|
| 1 | 3V3 | - | Sensor supply |
| 2 | GND | - | |
| 3 | SDA | 9 | Shared with the OLED |
| 4 | SCL | 8 | Shared with the OLED |
| 5 | XSHUT | 4 | Optional, not used by the current firmware |
| 6 | Hall supply | 5 | Optional |
| 7 | Hall output | 6 | Optional |

Wire: 7 x 30 AWG silicone (0.8 mm outside diameter), or 7-way 1.0 mm pitch flat cable. Channel cross-section
7 x 1.8 mm = 12.6 mm2; seven 0.8 mm wires need 3.5 mm2 (28 percent fill).
Minimum bend radius 3 mm; the two right-angle turns (port and tunnel) are on a 7 mm wide path. Break the tunnel
and port edges with a 0.5 mm radius after printing.

## Channel options compared

| Option | Verdict | Why |
|---|---|---|
| 1. Closed channel inside a thickened wall | Rejected | Cannot be inspected or re-wired; a print defect becomes a leak path into a blind void |
| 2. Separate conduit between vessel and an outer shell | Rejected for the prototype | Needs a second full-height shell: more parts, more diameter, traps moisture |
| 3. Recessed external channel with removable cover | **Selected** | Wet wall stays uninterrupted (3.2 mm solid behind the channel); wires can be replaced; cover blends into the rear spine |

The channel is splash-protected, not hermetic. The sealed boundaries are at its two ends: the potted gland in the
floor ring and the cartridge seal plus cover gasket at the pod.

## Service loop and connectors

Unscrewing the collar lets the base drop. With 60 mm of slack in the pigtails the base can be lowered about 25 mm
and tilted so both plugs (they face up, inside the 77 mm neck opening) can be pulled by hand.
The loop folds into the space under the chamber floor when the base is refitted.

## I2C over the long run (to be verified electrically)

| Item | Estimate |
|---|---|
| Length sensor to controller | about 300 mm including service loop |
| Cable capacitance | 15 to 30 pF (50 to 100 pF/m) |
| Bus total with two devices and pads | below 80 pF, against the 400 pF bus limit |
| Pull-ups | Breakouts usually carry 4.7 to 10 kOhm each; two in parallel give 2.3 to 5 kOhm |
| Rise time at 4.7 kOhm, 80 pF | 0.85 * R * C = 0.32 us, against 1.0 us allowed at 100 kHz |
| Minimum pull-up | (3.3 - 0.4 V) / 3 mA = about 1 kOhm |

Recommendation: keep the bus at 100 kHz, confirm the fitted pull-ups with a meter, and look at SCL/SDA with a scope
through the full harness before closing the conduit. Twist or lay SDA and SCL apart from the motor return.
The motor and buzzer wires stay inside the base, away from the harness.

## Hall sensor

The existing A3144 is specified for 4.5 to 24 V and about 4 to 9 mA. It is out of specification at 3.3 V, as the
repository README already notes. For V4 use a part made for the job, for example DRV5032 (1.65 to 5.5 V, micro-amp
average current, SOT-23): it can be powered permanently, which frees GPIO5. The pocket is sized for a SOT-23 on a
small carrier. Magnet: 4 x 2 x 1.6 mm N35 in the lid skirt, about 2.5 mm from the sensor when the lid is on its
stop. Confirm the switching distance and polarity with the real magnet before sealing the pocket.

## Proposed electrical changes (separate from the mechanical work, none made)

1. Add the battery divider and read GPIO1 (already planned in the repository).
2. Replace the A3144 with a 3.3 V micro-power Hall sensor.
3. Use a cell with a built-in protection circuit (see BATTERY_SAFETY.md).
