# Manufacturing guide

> **Dual-lid revision.** This folder is the working copy of V4 with the removable main lid, hinged flip-top spout and lanyard eyelet. The lid is described in `DUAL_LID_DESIGN.md`; where this document mentions the passive lid of V4.0, that file takes precedence. Everything below the lid is unchanged from V4.0.

## Prototype levels - be clear which one a part is

| Level | Purpose | Material and finish | Water? |
|---|---|---|---|
| 1. Dry fit-check | Geometry, assembly order, component fit | Any PLA/PETG, draft settings | None |
| 2. Leak-test prototype | Seals, threads, feed-throughs | PETG or ASA, settings below | Tap water, **not for drinking** |
| 3. Drinking-water prototype | Use as a bottle | Validated route below | Yes, after validation |
| 4. Production | Injection moulding | Tritan / PP / stainless liner, moulded silicone seals | Certified |

An FDM print is not food-safe or watertight because the filament datasheet says "food safe". Layer lines hold
residue and bacteria, nozzles and pigments add contaminants, and thin walls weep.

## Material evaluation

| Option | For | Against | Use |
|---|---|---|---|
| PETG | Easy, tough, good layer bonding, low odour | Softens near 75 degrees C, scratches | Levels 1 and 2, all dry parts |
| ASA | UV and heat resistant (95 degrees C) | Warps, needs an enclosure, fumes | Lid, collars, base if available |
| PP | Chemically inert, food-contact grades exist | Hard to print, shrinks | Later |
| PA12 (SLS/MJF) | Accurate threads, isotropic | Porous unless sealed, absorbs water | Dry mechanical parts, cartridges |
| Food-contact epoxy coating on PETG | Seals layer lines | Coating must itself be certified and fully cured; adds 0.1 to 0.2 mm | Candidate for level 3 |
| Bought stainless or Tritan inner vessel, printed collars | Certified wet surface, no leak risk in the wall | Needs a vessel of matching diameter; changes the chamber part | **Recommended route to level 3** |

Level 3 route proposed: an 82 mm bore certified liner (stainless or copolyester tube with welded floor) carrying
the printed collar, spine and skirt outside it, or a certified coating validated by a migration test. Decide after level 2.

## Print orientation and settings

| Part | Orientation | Supports | Notes |
|---|---|---|---|
| Chamber | Upright, skirt down | None for the thread (45 degree flanks); bridge under the floor pocket | 4 perimeters, 100 percent infill in the wall, 0.2 mm layers, seam on the spine |
| Sensor collar | **Upside down** (rim on the bed) | None in the well; pod underside prints as a top surface | The shoulder chamfer faces the bed |
| Main lid and flip cap | See DUAL_LID_DESIGN.md, Manufacturing | Under the spout and hinge supports | The lid top is no longer flat |
| Lock collar | Lip up (thread end on the bed) | None | Thread prints support-free |
| Base enclosure | Neck down | Under the shoulder and the four bosses | Or bottom down with supports under roof and bosses |
| Carrier | Plate on the bed | None | All features rise vertically |
| Cartridges | Top (open side) on the bed | Small, in the window recess | Matt black, 0.12 mm layers |
| Small brackets | Largest flat face down | None | |

General: 0.4 mm nozzle, at least 3 perimeters, 5 top and bottom layers, slow outer walls on threads and sealing lands.

## Post-processing

1. Deburr thread starts; run each threaded pair together several times dry.
2. Sand sealing lands flat on 400-grit paper on glass: lid rim, chamber land, neck seat, well floor, pod top.
3. Ream insert holes to 3.6 mm; fit inserts at 220 to 240 degrees C, flush.
4. Chase the wire channel, tunnel and port; break all edges the harness touches.
5. Wet parts: sand the bore seam, wash, and coat or line according to the chosen route.

## Known print risks

| Risk | Where | Mitigation |
|---|---|---|
| Wall porosity | Chamber, collar | Perimeters, flow calibration, liner or coating |
| Thin wall | Collar wire bore inside the lap joint (0.8 mm inner skin) | Bonded to the chamber spigot; inspect after printing |
| Flexing feature | Flip-cap latch arm (1.0 mm thick, 1.9 percent strain) | Print upright and solid; tune `latch_engagement` on coupon L1 |
| Overhang | Enclosure bosses and shoulder | Supports or print neck-down |
| Warping | 94 mm rings in ASA | Brim, enclosure |
| Thread fit | Both joints | Coupons first; adjust `thread_clearance` |

## Exports produced by the script

| Folder | Contents |
|---|---|
| `out/fusion` | `SMART_WATER_BOTTLE_V4.f3d` native archive with the full component tree and timeline |
| `out/step` | Full assembly, six sub-assemblies, `parts/` individual printed components |
| `out/stl` | Rigid printed parts; `cartridges/`; `coupons/`; `flexible/` |
| `out/renders` | 61 viewport captures: elevations, isometrics, exploded views, section analyses, dual-lid views |
| `out/drawings` | `v4_dimension_sheet.png` and `v4_dual_lid_dimension_sheet.png` (lid section and lanyard eyelet), drawn from the parameter set |

Reference electronics, the optical field, keep-outs and the water body are never exported as STL.

## Technical drawings - manual procedure

The Fusion API cannot create drawing sheets, so none are generated. To make them:

1. Open `out/fusion/SMART_WATER_BOTTLE_V4.f3d` (File > Open > Open from my computer).
2. File > New Drawing > From Design. Choose the full assembly or one component, A3, ISO, third-angle or first-angle as required.
3. Place the base view (Front), then Projected views. Use Section View through the origin for the longitudinal
   sections: the YZ plane shows the ToF pod, wiring channel, display and buttons; the XZ plane shows the USB port.
4. Add Detail views at the pod, the lock collar and the front panel. Dimension from the parameter list in
   `design_parameters.json`. Add a Parts List from the assembly for the bill of materials.
5. Export as PDF into `out/drawings`.
