# Design decisions and assumptions register

> **Dual-lid revision.** This folder is the working copy of V4 with the removable main lid, hinged flip-top spout and lanyard eyelet. The lid is described in `DUAL_LID_DESIGN.md`; where this document mentions the passive lid of V4.0, that file takes precedence. Everything below the lid is unchanged from V4.0.

Each decision: selected approach, why, alternatives, pros, cons, manufacturing, safety, limits, validation needed.

## D-01 Sensor in a fixed collar, not in the lid
- **Selected**: VL53L0X in a pod on the rear of a collar bonded to the chamber.
- **Why**: removes every electrical crossing of the lid joint (V3 needed five pogo pins and contact rings at each joint).
- **Alternatives**: sensor in the lid with pogo pins or slip rings (V3); sensor at the bottom looking up (blocked by the water).
- **Pros**: passive washable lid; nothing to align electrically. **Cons**: sensor is off-centre; pod narrows the mouth by 19.5 mm.
- **Limits**: off-axis optics (D-03). **Validation**: Prototype B.

## D-02 Tilt set by interchangeable top-loaded cartridges
- **Selected**: five cartridges (0, 5, 10, 15, 20 degrees), identical outside, dropping into a vertical well; window bonded in the cartridge.
- **Why**: the best angle is unknown until measured; the window must stay parallel to the sensor at a 0.4 mm gap for every angle.
- **Alternatives**: fixed window in the pod with a tilting sensor (gap and crosstalk change with angle); radial drawer from outside (no way to compress a seal).
- **Pros**: one collar for all tests; sensor replaceable from the mouth. **Cons**: two seals (cartridge and cover); screws inside the mouth.
- **Validation**: O-01 to O-09, W-04, W-05.

## D-03 10 degrees at a 30.5 mm radial offset
- **Selected** from the ray table: best share of the cone on target when empty (81 percent) and full coverage from 25 percent fill.
- **Limits**: the nominal cone still meets the far wall below about 173 mm; a tilted sensor does not get the specular return from calm water. **Not validated.**
- **Alternatives if it fails**: 0 or 5 degree cartridge with a dark near wall; floating target; region-of-interest sensor.

## D-04 External rear spine channel with removable cover
- See WIRING_ARCHITECTURE.md for the three-way comparison. Wet wall stays whole; harness is replaceable.
- **Con**: the rear of the bottle has a visible spine and seam. Treated as a design line joining the two bands.

## D-05 Permanent floor on the chamber; base seal is a second barrier
- **Selected**: the floor is part of the chamber print. The base never holds water.
- **Why**: removing the base must not open the chamber; a leak at the base seal then wets nothing.
- **Con**: 8 mm of height for the floor ring that carries the wire tunnel.

## D-06 Rotating union collar with retaining ring and three keys
- **Selected**: collar captive on the base neck by a split ring, threading onto the chamber skirt; base keyed against rotation.
- **Why**: only the collar turns, so the harness, display and port never rotate; a thread gives controlled, hard-stopped gasket compression.
- **Alternatives**: screw-on base (twists the harness); keyed bayonet (about 6 mm shorter, but no progressive clamping and poor gasket control in FDM); screws (visible, slow).
- **Con**: 12.6 mm collar band; 1.53 thread turns only. **Validation**: coupon C, M-02, M-04.
- A bayonet remains the fallback if printed threads of this size prove unreliable.

## D-07 Base height: 30 mm visible + collar, not 34 mm total
- **Target**: 34 mm enclosure. **Result**: 30 mm visible base, 12.6 mm collar band above it, 40 mm from table to base seal.
- **Why it could not be 34**: the front needs 27 mm for the display and button row below the collar, and the rotating collar
  needs about 12 mm of its own that the user interface cannot share. Packing was optimised first (battery flat, driver above it,
  connectors in the neck); the electronics themselves fit in 27 mm.
- **Effect**: overall height 263.5 mm instead of 260 mm. A bayonet would recover about 6 mm.

## D-08 Carrier loads from below
- **Why**: the display board is wider than the neck opening and must sit against the front wall; top loading is geometrically impossible.
- **Cons**: one more seal and four screws under the base (not visible in use; sealed with O-rings).

## D-09 Buttons under one bonded membrane, travel stopped by the housing
- **Why**: no open holes; the stop protects the switches. **Con**: membrane and actuators are bonded, so replacement means re-bonding.
- **Validation**: coupon A1, M-05.

## D-10 ESP32 with USB at the wall, antenna inboard
- **Why**: direct USB access with no extension cable and a rigid thrust path for plug forces.
- **Con**: antenna points to the centre of the base, 12.5 mm from the battery. **Validation**: E-04.
- **Alternative**: board reversed with a panel-mount USB-C extension; adds a cable, a connector and data-line risk.

## D-11 Probe through the floor, vertical, 10 mm wet
- **Why**: permanent and independent of the base; short enough to limit its effect on the ToF reading, long enough for the sensing tip.
- **Con**: 16 mm of probe and its cable hang into the service space. Food-contact suitability of the probe and sealant is **unverified**.

## D-12 Model built by script; parameters regenerate it
- **Selected**: one parameter table drives geometry, checks and documents. Printed parts are a named revolve sketch plus named
  join/cut tool groups and guided helical sweeps; reference parts are single base features.
- **Limit**: changing a Fusion user parameter (`swb_*`) by hand does **not** update the geometry. Edit `design_parameters.json`
  and run the script again (about one minute). Sketch dimensions are not individually constrained.

## Assumptions register

| # | Assumption | Risk if wrong | How to close |
|---|---|---|---|
| A1 | VL53L0X breakout is 25 x 10.7 mm with the sensor centred | Cartridge does not fit | Measure |
| A2 | OLED PCB 38 x 12 mm, active area offset 3.5 mm | Display off-centre | Measure; bracket slots |
| A3 | Battery is 10 x 34 x 52 mm with a protection board | Tray wrong; no protection | Cell drawing |
| A4 | ESP32 board 23.5 x 18 x 1.6 mm, USB overhang 1.2 mm | Port misaligned in depth | Measure |
| A5 | 6 x 6 x 4.3 mm switches, 12 mm buzzer, 10 mm motor, 6 x 30 mm probe | Local refit | Measure |
| A6 | FDM tolerances as in TOLERANCE_ANALYSIS.md | Threads bind or rattle | Coupons |
| A7 | VL53L0X ranges usefully on water at 10 degrees | Core function | Prototype B |
| A8 | Cold and room-temperature liquids only | Battery hazard | Policy; E-09 |
| A9 | PMMA window transmits over 90 percent at 940 nm | Reduced range | Datasheet of the sheet used; O-07 |
| A10 | Densities used for the stability estimate | Tip angle differs | M-07 |

## D-13 Dual lid: compact flip cap hinged on the lid centre line
- **Selected**: 32 x 44 mm cap over a front spout, pinned hinge on the centre line, opening 120 degrees to a solid stop, snap latch and thumb tab at the front.
- **Why**: drinking without unscrewing; the cap swings away from the face and rests past vertical so it cannot fall back.
- **Alternatives**: strap-style cap hinged at the rear rim (long, exposed, more leverage on the hinge); sliding shutter (hard to seal); push-button spring cap (more parts; the brief prefers a manual hinge first).
- **Pros**: few parts, pin is replaceable, seal is replaceable, no living hinge. **Cons**: +11.6 mm of height; the lid top is no longer flat, so it needs supports to print; latch arm strain is at the PETG limit.
- **Validation**: L-01 to L-07, L-12.

## D-14 ToF pod stays at the rear (lid angle 180), not at 90 degrees
- **Why**: it is below the lid plate and cannot interfere at any lid angle; the rear position is furthest from the spout and keeps the existing wiring spine and every V4.0 check valid.
- **Limit**: differs from the requested 90 degree layout. Movable by rebuilding the collar and spine at another azimuth if required.

## D-15 Lanyard eyelet integral with the main lid at 225 degrees
- **Selected**: 14 x 10 x 4.5 mm lug, 8 x 4 mm opening, 4 mm outer bar, 2.5 mm root fillets.
- **Why**: on the lid skirt the load goes straight into the thread; the hole cannot reach the chamber; the outer bar was widened from 3 to 4 mm because 3 mm gave a service safety factor of 2.3.
- **Result**: calculated service safety factor 4.2 with assumed material data. **Not a load rating.** **Validation**: L-08 to L-10.
- **Con**: the lug projects 10 mm beyond the 94 mm silhouette.
