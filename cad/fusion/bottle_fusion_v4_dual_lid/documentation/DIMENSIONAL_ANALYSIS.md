# Component dimensional analysis

> **Dual-lid revision.** This folder is the working copy of V4 with the removable main lid, hinged flip-top spout and lanyard eyelet. The lid is described in `DUAL_LID_DESIGN.md`; where this document mentions the passive lid of V4.0, that file takes precedence. Everything below the lid is unchanged from V4.0.

Legend: **M** manufacturer datasheet or published standard, **V** vendor / typical listing (clones vary),
**E** engineering estimate, **?** missing - must be measured on the real part.
No dimension below has been measured on the owner's hardware. Every value is a named parameter in
`design_parameters.json`; machine-readable copy in `component_dimensions.json`.

| Component | Dimension | Value used (mm) | Class | Source / action |
|---|---|---|---|---|
| VL53L0X package | L x W x H | 4.4 x 2.4 x 1.0 | M | ST VL53L0X datasheet |
| VL53L0X | Field of view, wavelength | 25 degrees full, 940 nm | M | ST datasheet |
| VL53L0X | Window exclusion cone | 35 degrees full | M | ST cover-window guidelines |
| VL53L0X | Air gap + window | 0.4 + 1.0 (limit: 0.5 gap, 2.0 total under 1 m) | M | ST cover-window guidelines |
| VL53L0X breakout (GY-530 type) | PCB L x W x T | 25.0 x 10.7 x 1.6 | V | Listings vary (12 x 24.6, 13 x 18 also exist). **Measure** |
| VL53L0X breakout | Sensor position, hole spacing, pad row | centred (assumed) | ? | **Measure**; drives the cartridge seat |
| OLED 0.91 inch | Active area | 22.38 x 5.58 | M | Panel datasheet |
| OLED module | PCB L x H x T | 38.0 x 12.0 x 1.2 | V | Typical; `PROJECT_CONTEXT.md` says measure |
| OLED module | Glass L x H x T | 30.0 x 11.5 x 1.4 | V | Typical |
| OLED module | Active-area position on the PCB, header end | offset 3.5 (assumed) | ? | **Measure**; bracket slots give +/-1.5 mm |
| ESP32-S3 Super Mini | PCB L x W | 23.5 x 18.0 | V | Listings give 22.5 to 23.5 x 18 |
| ESP32-S3 Super Mini | PCB thickness | 1.6 | E | Often 1.0 on these boards. **Measure** |
| ESP32-S3 Super Mini | USB-C overhang past the PCB edge | 1.2 | E | **Measure** |
| ESP32-S3 Super Mini | Antenna, BOOT, RESET, BAT pad positions | from `docs/super-mini-board.png` | E | Scaled from the reference image |
| USB-C receptacle | Shell W x H x L | 8.94 x 3.26 x 7.35 | M | USB Type-C specification |
| USB-C plug | Overmold maximum | 12.35 x 6.5 | M | USB Type-C specification |
| LiPo 2000 mAh | T x W x L | 10 x 34 x 52 (103450 with protection board) | V | Capacity does not fix size. **Use the cell drawing** |
| LiPo | Swelling allowance | 1.2 above the cell | E | About 10 percent of thickness |
| Tactile switch | Body, height, travel | 6 x 6, 3.5 + 0.8 plunger, 0.25 | V | Common 6 x 6 x 4.3 type. **Measure** |
| Buzzer (passive) | Diameter x height | 12 x 8.5 | V | **Measure**, including pin length |
| Coin vibration motor | Diameter x thickness | 10 x 2.7 | V | 1027 type. **Measure** |
| DS18B20 probe | Diameter x length | 6 x 30 | V | 6 x 50 also common. **Measure**; cable diameter unknown |
| Connectors | JST-GH 7-pin and 3-pin envelopes | 12 x 4.3 x 4.6, 7 x 4.3 x 4.6 | E | Choose the family, then update |
| Driver circuit | Board and component envelope | 30 x 24 x (1.6 + 7) | E | Perfboard today, custom PCB later |

## What a wrong placeholder would change

| If this is larger than assumed | Effect | Margin in the model |
|---|---|---|
| VL53L0X breakout width | Cartridge and pod grow radially; mouth obstruction grows | Pocket is board + 0.55 mm per side |
| OLED PCB length | Right end of the board approaches the enclosure wall | 0.95 mm to the wall |
| Battery thickness | Deck must rise; driver board rises with it | 1.2 mm above the cell, 14.6 mm from the driver envelope to the chamber floor |
| Battery length | Tray meets the bulkhead (front) or connector bracket (rear) | About 2.8 mm front, 2.0 mm rear |
| Buzzer height | Buzzer moves inward towards the battery tray | About 3.5 mm |
| USB overhang | Receptacle face moves relative to the wall opening | Face is 0.86 mm inside the wall; set `usb_face_r` |

Measure every row marked **Measure**, edit `design_parameters.json`, and run the script again before printing anything.
