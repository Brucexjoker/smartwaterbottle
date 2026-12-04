# Tolerance analysis

> **Dual-lid revision.** This folder is the working copy of V4 with the removable main lid, hinged flip-top spout and lanyard eyelet. The lid is described in `DUAL_LID_DESIGN.md`; where this document mentions the passive lid of V4.0, that file takes precedence. Everything below the lid is unchanged from V4.0.

Process assumed: FDM, 0.4 mm nozzle, 0.15 to 0.2 mm layers, PETG or ASA. Expected accuracy +/-0.15 mm on
features, +/-0.2 mm on diameters near 90 mm, holes print 0.1 to 0.2 mm small. All fits below are first
guesses to be corrected from the coupons; each is a named parameter.

## Fits used

| Fit | Parameter | Value (mm) | Where |
|---|---|---|---|
| Thread radial and flank clearance | `thread_clearance` | 0.35 radial, 0.31 measured normal to the flank | Lid, lock collar |
| General sliding fit | `fit_clearance` | 0.3 | Collar lip on the neck, keys |
| Carrier in the enclosure bore | `carrier_fit` | 0.25 | Sets the O-ring gland |
| Cartridge in the well | `cartridge_fit` | 0.2 per side | Must slide by hand, no rattle |
| Key in slot | `key_clearance` | 0.2 per side | 0.4 mm total rotational play at R 37 = 0.6 degrees |
| Bonded lap | `bond_gap` | 0.15 | Collar to chamber |
| Battery in tray | `batt_clearance` | 0.6 per side, 1.2 above | Non-compressive |

## Stack-ups that control function

### Base seal compression
Free gasket 1.5 mm, stop at 1.15 mm. Contributors: seat-to-rim step on the neck (one printed
part, +/-0.1), gasket thickness (+/-0.1). Worst case 1.05 to 1.25 mm stop against 1.4 to 1.6 mm gasket: compression
11 to 34 percent. Acceptable for 40 Shore A silicone; tighten by sanding the rim if the coupon leaks.

### Cartridge (window) seal compression
Stop is the cartridge height between the well floor and the cover: well depth (collar, +/-0.15), cartridge height
(+/-0.15), cover gasket and standoffs (+/-0.1). Root-sum-square +/-0.24 mm on a 0.25 mm nominal squeeze. **This is the
weakest stack in the design.** Mitigation: use a 1.2 mm gasket if the coupon shows a gap, or shim the cartridge top.

### Sensor to window air gap
All inside one printed part (seat to window ledge): 0.4 mm nominal, +/-0.1 mm. ST limit 0.5 mm. Fit the window
from the ledge side and check with a feeler before bonding.

### Button travel
Relief depth 0.45 mm = stop. Switch travel 0.25 mm. Contributors: relief depth (+/-0.1), actuator length (+/-0.1),
switch height (+/-0.1), bulkhead position via the carrier screws (+/-0.15). The actuator must touch the plunger at
rest; the switch board mounts on slotted holes for this adjustment. Sand actuators to length on assembly.

### USB-C alignment
Opening is 13.4 x 7.4 mm for a 12.35 x 6.5 mm maximum overmold: 0.5 mm per side. Board position
is set by the carrier rails (+/-0.15) and the carrier-to-enclosure fit (0.25) with rotation fixed by the screws.
Worst case 0.4 mm lateral: inside the margin.

### Display alignment
Active area 22.4 x 5.6 mm behind a 25 x 7.6 mm opening: 1.3 mm and 1.0 mm margins. Module-to-module variation
of the glass on the PCB is the largest unknown; bracket slots give +/-1.5 mm in X.

### Height and capacity
Fill height 161.37 mm at 5.281 ml per mm. A bore 0.2 mm small on diameter loses 4 ml; a floor 0.3 mm high
loses 1.6 ml. Mark the fill line from a weighed 850 g of water in the first printed chamber, not from the CAD.

## Coupons to print first (exported to `out/stl/coupons`)

| Coupon | Checks |
|---|---|
| `coupon_c1_chamber_thread_ring` + `04_rotating_locking_collar` + `04_collar_retaining_ring` + `coupon_c2_base_neck_and_key_slots` | Lock thread, ring snap, keys, base seal seat |
| `coupon_c3_lid_thread_neck` + `01_passive_lid` | Lid thread, gasket seat, cartridge well and cover fit |
| `coupon_a1_front_ui_panel` | Lens pocket, membrane pocket, actuator windows, button feel |
| `coupon_a2_usb_port` | Plug clearance, cover fit |
