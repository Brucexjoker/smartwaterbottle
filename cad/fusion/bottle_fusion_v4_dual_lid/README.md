# Smart Water Bottle V4 - dual-lid revision (working copy)

Copy of `../bottle_fusion_v4` (tagged `v4.0-passive-lid`, left untouched) with the upper closure redesigned:
a removable threaded main lid carrying a hinged flip-top drinking cap, a drinking spout, a snap latch and an integral
lanyard eyelet. Both lids are purely mechanical. The ToF sensor, wiring, chamber and the whole electronics base are
unchanged from V4.0. The firmware is untouched.

**Status: geometrically checked CAD.** Fusion run 2026-12-05: 0 failed features, 0 interferences across 84 bodies,
flip cap swept through its travel and main lid unscrewed along its thread without unexpected contact, 29/29 clearances,
850.0 ml. Not printed, not leak tested, not load tested.

![Closed](out/renders/61_dual_lid_closed_isometric.png)
![Open](out/renders/62_dual_lid_flip_top_open_isometric.png)

| | V4.0 | This revision |
|---|---|---|
| Lid | Passive cap, 13.3 mm | Main lid 13.3 mm + spout + flip cap = 24.9 mm |
| Overall height | 263.5 mm | 275.1 mm |
| Drinking | Unscrew the lid | Flip cap, 20 mm spout, opens 120 degrees |
| Carrying | - | Lanyard eyelet, calculated service safety factor 4.2 (not a rating) |
| Estimated mass, empty / full | 582 / 1432 g | 595 / 1445 g |

Start with `documentation/DUAL_LID_DESIGN.md`. Open items are listed at the end of `documentation/INTERFERENCE_REPORT.md`.

## Run

Fusion 360 > Utilities > Add-Ins > Scripts and Add-Ins > `+` > Script or add-in from device > select this folder >
run `bottle_fusion_v4_dual_lid`. About 100 seconds. It creates a new design and writes `out/`, `logs/generation.log`,
`out/validation_results.json` and `documentation/INTERFERENCE_REPORT.md`. The saved cloud copy is
`SMART_WATER_BOTTLE_V4_DUAL_LID`; the baseline is `SMART_WATER_BOTTLE_V4`.

## Change the design

Edit `design_parameters.json` and run again. The dual-lid parameters (`spout_*`, `flip_lid_*`, `hinge_*`, `latch_*`,
`thumb_tab_projection`, `spout_gasket_thickness`, `lanyard_*`) are listed with their values in DUAL_LID_DESIGN.md.
The `swb_*` user parameters inside Fusion are a reference copy; changing them there does not move geometry.

## What changed in the code

| File | Change |
|---|---|
| `modules/dual_lid.py` | New: main lid, thread skirt, spout, flip cap, hinge, latch, stop, eyelet, vent, hinge joint (replaces `passive_lid.py`) |
| `modules/parameters.py` | Dual-lid parameters and derived levels |
| `modules/cadkit.py` | Revolve about an offset axis; rotate / move transient bodies |
| `modules/validation.py` | Flip-top sweep, lid removal path, lanyard load path, new clearances |
| `modules/export.py` | Main-lid and flip-cap print bodies, coupons L1 and L2, dual-lid views |
| `dimension_sheet.py` | Second sheet: lid section and dimensioned eyelet |
