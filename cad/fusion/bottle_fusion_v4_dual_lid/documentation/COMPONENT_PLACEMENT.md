# Component placement in the base

> **Dual-lid revision.** This folder is the working copy of V4 with the removable main lid, hinged flip-top spout and lanyard eyelet. The lid is described in `DUAL_LID_DESIGN.md`; where this document mentions the passive lid of V4.0, that file takes precedence. Everything below the lid is unchanged from V4.0.

Plan positions are X, Y in mm; heights are above the table. Front = -Y, right = +X.
See `out/renders/38_internal_electronics_layout_plan.png` and `50_cross_section_electronics_z13.png`.

| Component | Position | Height (Z) | Mounting | Reason |
|---|---|---|---|---|
| OLED module | Front, PCB at Y = -37.4 | 14.5 to 26.5 | Slotted bracket on the front bulkhead | Behind the lens; bracket slots take +/-1.5 mm of module variation |
| Switch board (UP, DOWN, OK) | Front, X = -12.5 / 0 / +12.5 | centre 10 | Screwed to the bulkhead | Directly under the display; bulkhead takes the press force |
| ESP32-S3 Super Mini | X 19.1 to 42.6, Y +/-9 | PCB underside 9.4 | Two rails, side fences, end stop, screwed thrust bracket | USB-C faces +X at the wall opening |
| USB-C port | +X, face at R 43.8 | centre 12.63 | Part of the ESP32 board | Plug overmold clears the table by 9.38 mm |
| LiPo cell | Centre X -10, long axis front to rear | 3.0 to 13.0 | Tray walls + screwed deck, 1.2 mm free above | Lowest and most central position; 23 mm below the chamber floor |
| Driver / future PCB | Above the battery deck | 17.8 up | Four posts on the deck | Uses the volume under the chamber pocket |
| Connector board | Rear, Y 30 to 37 | 22.4 to 28.2 | Shelf on a rear bracket | Plugs face up into the neck opening |
| Buzzer | Left, azimuth 168 degrees | axis 18 | Snap-in cradle pegged to the carrier | Faces three ports behind a vent membrane |
| Vibration motor | Left, azimuth 196 degrees | axis 13 | Pocket pegged to the carrier, foam pad to the wall | Against the outer wall, far from the sensor |
| Temperature probe tail | Azimuth 135 degrees, R 27 | hangs from the floor to Z 28 | Fixed to the chamber | Stays with the chamber when the base is removed |

## Clearances measured in the model

| Pair | Clearance (mm) |
|---|---|
| Battery to deck (swelling) | 1.20 |
| Battery to tray walls | 0.50 |
| Battery to ESP32 board | 12.1 |
| Ceramic antenna to battery | 12.5 |
| Motor to battery | 11.3 |
| USB receptacle to wall | 0.86 |
| OLED glass to wall | 0.20 |
| Driver envelope to chamber floor | 14.6 |
| Probe cable to driver envelope | 5.1 |

## Supporting circuitry (must fit the driver envelope, 30 x 24 x 7 mm)

2 x NPN transistor, 2 x 1 kOhm base resistor, 10 kOhm motor pull-down, flyback diode, 4.7 kOhm DS18B20 pull-up,
2 x 470 kOhm + 100 nF battery divider (GPIO1), optional 10 kOhm Hall pull-up, optional I2C pull-ups.
About 12 small parts: fits a 30 x 24 mm perfboard or a single-sided custom PCB.

## Antenna

The Super Mini's ceramic antenna is at the end opposite the USB connector, so with the port at the wall the
antenna points to the middle of the base. The keep-out around it contains only plastic; the battery edge is
12.5 mm away and the two steel deck screws about 11 mm. This satisfies "no metal over the antenna"
but not "antenna at the outer wall". Range must be measured. If it is poor, the tested alternative is to turn the
board 180 degrees and bring USB to the wall with a short panel-mount USB-C extension (documented in DESIGN_DECISIONS D-10).

## BOOT and RESET

Both buttons are just inboard of the thrust bracket and under the neck opening: reachable with a pin from
above once the base is off the bottle.
