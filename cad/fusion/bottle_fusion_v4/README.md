# Smart Water Bottle V4 - Fusion 360 model

Parametric Fusion 360 generator for the V4 bottle: a stationary, inward-tilted ToF sensor in the upper collar,
a fully passive lid, a sealed chamber with a dry rear wiring channel, and a removable electronics base held by
a rotating collar. V3 (`../bottle_fusion_v3`) is untouched. The firmware is untouched.

**Status: geometrically checked CAD.** Run in Fusion 2707.1.23 on 2026-12-05: 0 failed features, 0 interferences,
usable capacity 850.0 ml from the CAD water body. Not printed, not leak tested, not optically tested.
Component sizes marked placeholder are not measured yet.

![Front, right and rear](out/renders/01_front_elevation.png)

## Result against the brief

| | Target | V4 |
|---|---|---|
| Capacity | 850 ml | 850.0 ml (CAD) |
| Bore / body / bands | 82 / 90-94 | 82 / 91 / 94 mm |
| Overall height | about 260 mm | 263.5 mm |
| Base | 34 mm | 30 mm visible + 12.6 mm lock collar (40 mm to the seal) |
| Lid | 17 mm | 13.3 mm |
| ToF | 10 degrees inward, 0-20 adjustable | 10 degrees fitted; 0, 5, 10, 15, 20 degree cartridges |

Why the base and height are over target, and what is still unproven: `documentation/DESIGN_DECISIONS.md` and the
"Unresolved items" list in `documentation/INTERFERENCE_REPORT.md`.

## Run

1. Fusion 360 > Utilities > Add-Ins > Scripts and Add-Ins > `+` > Script or add-in from device > select this folder.
2. Select `bottle_fusion_v4` > Run. About one minute. A new design is created; nothing existing is modified.
3. Results: `logs/generation.log`, `out/validation_results.json`, `documentation/INTERFERENCE_REPORT.md`, `out/`.

Create an empty `quiet.flag` here to suppress the final message box.

## Change the design

Edit `design_parameters.json` (lengths in mm, angles in degrees) and run the script again. Each parameter has a
comment. The same values appear in Fusion as user parameters named `swb_*` for reference; editing those in Fusion
does not move geometry - regeneration from the JSON does.

Checked regeneration cases (2026-12-05):

| Change | Result |
|---|---|
| 600 ml, 15 degree cartridge, 50 mm clearance, 4.0 mm wall, 14 mm lock collar, 9 mm cell, 12 mm button pitch | Rebuilt, 600.0 ml, 0 interferences, all clearances pass |
| 76 mm bore, 88 mm bands, 700 ml (diameters scaled down together) | Shell, threads and seals rebuilt (700.0 ml); **the 34 x 52 mm cell no longer fits** and validation reports it. A smaller diameter needs a smaller cell or a re-packed carrier |

Always read the validation summary after a change; it is the check that the new numbers still fit.

## Layout

```
bottle_fusion_v4.py          entry point: build > validate > export > images
design_parameters.json       every dimension (written with defaults on first run)
component_dimensions.json    purchased-part dimensions and how well each is known
dimension_sheet.py           optional, plain Python + matplotlib: draws out/drawings/v4_dimension_sheet.png
modules/
  parameters.py              parameter table and derived dimensions (pure Python)
  optics.py                  field-of-view ray geometry (pure Python)
  cadkit.py                  geometry toolkit: transient solids, Part builder, guided thread sweeps
  water_chamber.py           vessel, floor, keys, conduit, probe
  upper_sensor.py            collar, pod, cartridges, window, cover
  passive_lid.py             lid, gasket, magnet
  electronics_base.py        enclosure, lock collar, retaining ring, base seal
  electronics_carrier.py     carrier, battery deck, brackets, mounts
  user_interface.py          OLED, lens, membrane, buttons, switches
  component_models.py        reference electronics and harness
  sealing.py                 remaining seals and the seal register
  assembly.py                component tree, build order, construction geometry
  validation.py              interference, clearances, capacity, stability, report
  export.py                  f3d, STEP, STL, coupons, viewport captures
out/                         fusion, step, stl, renders, drawings, validation_results.json
documentation/               sixteen engineering documents
logs/generation.log
```

`threads.py` from the proposed structure is folded into `cadkit.py` (`Part.thread`, `thread_profile`); `optics.py` was added.

## How the model is built

Each printed part is a named sketch revolved about Z, then named groups of tool bodies joined or cut, then
helical thread sweeps guided by a second helix so mating threads stay in phase. Reference electronics are single
base features. All components sit in assembled position under `SMART_WATER_BOTTLE_V4`; the alternative ToF
cartridges and the construction geometry are present but hidden. `08_PRINT_AND_TEST_PARTS` holds the merged
chamber print and the test coupons.

## Read next

`documentation/DESIGN_SPECIFICATION.md` > `MECHANICAL_ARCHITECTURE.md` > `OPTICAL_ANALYSIS.md` > `VALIDATION_PLAN.md`.
