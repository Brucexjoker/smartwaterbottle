# Mechanical architecture

> **Dual-lid revision.** This folder is the working copy of V4 with the removable main lid, hinged flip-top spout and lanyard eyelet. The lid is described in `DUAL_LID_DESIGN.md`; where this document mentions the passive lid of V4.0, that file takes precedence. Everything below the lid is unchanged from V4.0.

Coordinates: Z up, Z = 0 on the table. Front (display) = -Y, right (USB-C) = +X, rear (sensor pod, wiring spine) = +Y, left = -X.

## Assemblies

| | Assembly | Fixed or removable | Contents |
|---|---|---|---|
| A | `01_DUAL_LID_ASSEMBLY` | Main lid removed by the user; flip cap opened for drinking | Threaded main lid with spout, hinge supports and lanyard eyelet; gasket; hinged flip cap with seal, latch and thumb tab; hinge pin. No electronics |
| B | `02_UPPER_SENSOR_ASSEMBLY` | Bonded to the chamber | Collar with sensor pod, cartridge (one of five), window, seals, service cover, optional Hall sensor |
| C | `03_WATER_CHAMBER` | The core part | Vessel, permanent floor with threaded skirt, rear spine and conduit cover, temperature probe |
| D | `04_BASE_MECHANICAL_ASSEMBLY` | Removed by turning the collar | Rotating lock collar, retaining ring, non-rotating enclosure, base seal, keys, carrier |
| E | Carrier (in D) + `05_USER_INTERFACE` + `06_ELECTRONICS` | Slides out of the enclosure | Everything electronic |

## Z stack (mm above the table)

| Level | Z | |
|---|---|---|
| Table / standing ring | 0 | Enclosure rim; carrier plate recessed 0.5 mm |
| Base shoulder | 30 | Top of the visible base |
| Lock collar | 30.4 to 43.0 | 0.4 mm running gap below, 0.5 mm below the chamber shoulder |
| Base seal / chamber land | 40 | Neck stop rim meets the land: hard stop |
| Wire tunnel | 44.1 to 45.9 | Through the floor ring, 2.1 mm below the wet floor |
| Chamber floor (wet) | 48.0 | 6 mm fillet to the wall |
| Maximum fill line | 209.37 | Internal bead |
| Collar joint | 225.21 | 8 mm bonded lap above it |
| Sensor face | 249.37 | 40 mm above the fill line |
| Lid shoulder | 250.21 | Lid skirt lands here |
| Mouth rim | 259.21 | Gasket seat |
| Top of main lid | 263.51 | |
| Spout rim | 270.51 | |
| Hinge axis | 271.91 | |
| Top of flip cap | 275.11 | Overall height |

## The four interfaces that define the design

### 1. Lid to collar
Single-start thread, 3 mm pitch, 1.8 turns, 45 degree flanks, 0.35 mm clearance.
The skirt bottoms on the collar shoulder, which fixes the gasket at 1.1 mm. The lid covers the pod
and its service cover, so no fastener is visible with the lid on. The same rigid stop makes the closed angle repeatable, which is what puts the spout at the front every time. The flip cap, hinge, latch and eyelet are in DUAL_LID_DESIGN.md.

### 2. Cartridge in the pod
Top-loaded well, 28 x 14 mm. Stack from the top: cover (2 x M2.5) > cartridge > window seal > well floor.
The cartridge height sets the seal compression. A rib and groove stop a cartridge being fitted backwards.
The pod is 19.5 mm deep on a 41 mm chord, leaving 62.5 mm clear across the mouth.

### 3. Chamber to base: rotating union collar
The collar has an internal thread at the top and an inward lip at the bottom. The lip sits under a split
retaining ring in a groove on the base neck; the thread engages the chamber skirt. Turning the collar
draws the whole base straight up until the neck stop rim meets the chamber land. Three keys at
20, 160 and 270 degrees (unequal spacing, one orientation only) take the torque. Only the collar rotates.

Thread: 1.53 turns, 0.65 mm radial engagement, collar wall 2.05 mm at the thread root.
Measured flank clearance 0.31 mm.

### 4. Carrier in the enclosure
The carrier is the floor of the base. It enters from below, guided by the bore, and is held by
four M2.5 screws into heat-set inserts in bosses at 45, 135, 225 and 315 degrees. A radial O-ring on the
carrier rim seals the joint. Bottom loading is what allows the display and switches to sit against the
front wall and still be assembled outside the bottle.

## Removal sequences

User, to reach the connectors: unscrew the lock collar (about one and a half turns), pull the base straight down
about 25 mm, unplug the two connectors, remove the base. The chamber stays sealed: its floor is its own part.

Service, to reach the electronics: remove four screws under the base, push the carrier out downward.

## Wet, transition and dry zones

| Zone | Boundary parts | Seals at the boundary |
|---|---|---|
| Wet | Vessel bore, floor, collar bore, pod underside, lid underside, probe tip | - |
| Transition | Optical window, cartridge seal, service cover gasket, probe O-ring and gland, lid gasket | Five |
| Dry | Pod well, collar wire bore, spine channel, floor tunnel, base | Potted gland, base seal, carrier O-ring, lens gasket, membrane, USB cover, acoustic vent |

Images: `out/renders/40_section_longitudinal_tof_and_wiring_channel.png`, `35_section_locking_collar_and_base_seal.png`,
`48_section_threaded_lower_interface_viewed_from_rear.png`, `09_exploded_isometric.png`.
