# Dual-lid design: removable main lid, flip-top spout, lanyard eyelet

Status: **geometrically checked CAD** (Fusion run 2026-12-05). Nothing here is printed or tested.
This revision replaces the passive lid of V4.0. Everything below the lid is unchanged: the ToF sensor is still in the
fixed collar, tilted 10 degrees inward, and no wire or electronic part is in either lid.

![Closed](../out/renders/61_dual_lid_closed_isometric.png)
![Open](../out/renders/62_dual_lid_flip_top_open_isometric.png)

## Result against the brief

| Parameter | Target | Model |
|---|---|---|
| Spout bore / outside diameter / height | 18-22 / 24-28 / 6-10 mm | 20 / 26 / 7 mm |
| Flip cap width / thickness | 30-36 / 3-5 mm | 32 / 3.5 mm (length 44 mm, hinge to front edge) |
| Hinge pin | 2-3 mm | 2.5 mm, 1.8 mm of knuckle wall around it |
| Opening angle | 110-130 degrees | 120 degrees at a solid stop |
| Thumb tab | 3-5 mm | 4 mm, 1 mm past the lid edge |
| Main lid height | about 17 mm | 13.3 mm |
| Complete lid assembly | minimise | 24.9 mm (main lid + 7 mm spout + seal + 3.5 mm cap) |
| Eyelet opening / envelope / thickness | 8 x 4 / 14 x 10 / 4-5 mm | 8 x 4 / 14 x 10 / 4.5 mm |
| Eyelet root fillet | 2-3 mm | 2.5 mm, modelled above and below the lug |
| Overall bottle height | about 260 mm (target) | **275.1 mm** |

The bottle grew from 263.5 to 275.1 mm: the spout must stand at least 6 mm above the lid for the lips,
and the cap and its seal sit on top of it.

## How it works

**Main lid.** Same thread as V4.0 (single start, 3 mm pitch, 1.8 turns), same flat gasket, same hard stop of the skirt
on the collar shoulder. Because the stop is rigid, the lid always finishes at the same angle, which puts the spout at
the front, above the display. Unscrewing lifts the whole assembly off together; the flip cap stays on it.

**Spout.** A 20 mm bore through the lid top, 26 mm forward of the axis, with a 7 mm rim rounded on both
edges (1.3 mm radii). Flow area 314 mm2.

**Flip cap.** A 32 x 44 mm plate hinged on the lid centre line. It swings up and back, away from the face.
A silicone disc with a plug that enters the spout bore is pushed onto a stud under the cap; latching compresses the
disc from 1.5 to 1.1 mm on the spout rim. This seal is separate from the main lid gasket.

**Hinge.** One 14 mm knuckle on the cap between two 6 mm supports that share a base on the lid
(the reinforced root). 2.5 mm pin, stainless or PEEK: it enters from the right, seats in a blind hole in the left
support and is closed in by a pressed plug, so it cannot walk out. Clearances: 0.30 mm each side, 0.15 mm radial.
No living hinge.

**Open stop and stable open position.** At 120 degrees the cap's top face lands flat on a block behind the hinge.
The cap is then past vertical, with its centre of mass behind the hinge axis (tip 22 mm behind and
46 mm above), so gravity holds it open in normal drinking posture. Two detent bumps on the supports drop into dimples in
the knuckle ends at closed and at fully open, adding a click and resistance to falling forward.

**Latch.** A 7.0 mm flexible arm at the front of the cap hooks 0.6 mm under a lip on a rib standing on the lid.
The thumb tab is directly above it: lifting the tab flexes the arm clear. Peak bending strain in the arm 1.86 percent
(PETG tolerates about 2 percent repeatedly; this is at the limit and is the first thing to tune on the coupon).

**Air vent (optional).** With a 20 mm bore air can enter through the spout itself, but the flow gulps. A 1.5 mm vent
in a small boss behind the spout is included; it is on the high side when drinking and is closed by its own silicone pad on the cap.
To leave it out, do not drill it (it prints as a pilot) and omit the pad.

**Lanyard eyelet.** A lug that is part of the main lid print, on the skirt at 225 degrees (0 = spout, 180 = hinge): the rear-left
quadrant, clear of the spout, tab and cap swing. The opening is a vertical slot with full-radius ends; it is entirely
outside the lid wall and does not open into the chamber. The grip flutes stop either side of it so the root is solid.

## Angular layout

| Feature | Requested | Model | Note |
|---|---|---|---|
| Spout and thumb tab | 0 degrees | 0 degrees (front, above the display) | |
| Hinge | 180 degrees | hinge axis on the lid centre line, cap opens towards 180 | A compact cap rather than a strap across the whole lid |
| Lanyard eyelet | 225 degrees | 225 degrees | Parameter `lanyard_angular_position` |
| ToF pod and wiring channel | 90 degrees | **180 degrees (rear)** | Kept where V4.0 put them: see below |

The ToF pod was left at the rear rather than moved to 90 degrees. It is part of the fixed collar and sits entirely below
the lid plate (0.86 mm under it), so it cannot interfere with anything on the lid at any lid angle. At the rear it is
as far as possible from the spout, so water poured through the spout does not run over the sensor window, and the
existing rear wiring spine, base connectors and all V4.0 checks stay valid. Moving it to 90 degrees is possible but
would mean re-routing the conduit past the USB side for no functional gain.

## CAD checks (2026-12-05)

| Check | Result |
|---|---|
| Interference, both lids closed, 84 bodies | 0 |
| Flip cap swept closed to 120 degrees in 32 positions against all fixed lid and collar bodies | 0 unexpected contacts |
| Main lid unscrewed 1008 degrees along its helix (8.4 mm lift), 33 positions, against collar, pod, cartridge, cover, vessel, conduit | clear |
| Lid underside to sensor service cover | 0.86 mm |
| Lid to ToF cartridge | 2.92 mm |
| Eyelet to the fixed collar while turning | 0.64 mm |
| Latch nub to catch lip when latched | 0.20 mm vertical gap |

Contacts found during the sweep, all intended:

| Moving body | Fixed body | Largest overlap (mm3) | Angle range (deg) | Status |
|---|---|---|---|---|
| Flip_Top_Latch_Arm | Latch_Catch | 3.72 | 0.50 to 3 | intended: snap latch: the arm deflects over the catch lip while opening and closing |
| Flip_Lid_Knuckle | Hinge_Detent_Bump_Left | 0.34 | 15.00 to 105 | intended: detent bump rides on the knuckle face between its two dimples |
| Flip_Lid_Knuckle | Hinge_Detent_Bump_Right | 0.34 | 15.00 to 105 | intended: detent bump rides on the knuckle face between its two dimples |

A Fusion revolute as-built joint `Flip_Top_Hinge` (about the hinge pin, limited to closed .. 120 degrees) and the rigid
group `Flip_Top_Moving_Parts` are in the saved design: drag the cap or use Drive Joints to move it.

## Lanyard load path

Estimated loaded mass **1445 g** (bottle full; printed parts counted solid), weight 14.2 N.

| Load case | Force |
|---|---|
| Static: bottle hanging, full | 14.2 N |
| Service: carrying and swinging, 2 x weight | 28.4 N |
| Accidental snatch, 5 x weight | 70.9 N |

Stress / safety factor at each section (hand calculation; service case includes a 0.3 knock-down for repeated loading):

| Section | Assumed strength (MPa) | Static | Service | Snatch |
|---|---|---|---|---|
| Eyelet root in bending (vertical pull) | 45 | 1.20 / 37.5 | 2.40 / 5.6 | 6.00 / 7.5 |
| Eyelet root in shear (vertical pull) | 15 | 0.34 / 44.4 | 0.68 / 6.7 | 1.69 / 8.9 |
| Outer bar in bending (sideways pull) | 45 | 1.62 / 27.7 | 3.25 / 4.2 | 8.12 / 5.5 |
| Side bars in tension (sideways pull) | 45 | 0.53 / 85.7 | 1.05 / 12.9 | 2.62 / 17.1 |
| Lid thread in shear | 25 | 0.01 / 2230.0 | 0.02 / 334.5 | 0.06 / 446.0 |
| Collar-to-chamber bonded lap | 8 | 0.01 / 1226.9 | 0.01 / 184.0 | 0.03 / 245.4 |

Assumed FDM PETG properties: 45 MPa along the layers, 22 MPa across them, 25 / 15 MPa in shear, 8 MPa for the bonded joint.
The lid is printed top face down, so the lug's bending stress runs along the layers (the strong direction); only the
root shear crosses them. Lowest service safety factor by calculation: **4.2** against the target of 3.

What the calculation leaves out: stress concentration at the opening ends and the root (mitigated by the full-radius
ends and 2.5 mm root fillets, not quantified), the eccentric pull on the lid thread, print defects, creep under a
permanently hanging load, and heat. **No load rating is claimed.** Coupon L2 exists to pull-test the eyelet to failure.
The load path continues through the lid thread and the bonded collar joint; the electronics base hangs from the lock
collar and carries only its own mass.

## Parameters

All in `design_parameters.json`; also published in Fusion as `swb_<name>`. Edit the JSON and re-run to regenerate.

| Parameter | Value | Meaning |
|---|---|---|
| `spout_inner_diameter` | 20 mm | Drinking spout bore |
| `spout_outer_diameter` | 26 mm | Drinking spout outside diameter |
| `spout_height` | 7 mm | Spout height above the main lid top |
| `spout_offset` | 26 mm | Spout centre distance from the lid axis (towards the front) |
| `flip_lid_width` | 32 mm | Flip-top cap width |
| `flip_lid_length` | 44 mm | Flip-top cap length, hinge axis to front edge |
| `flip_lid_thickness` | 3.5 mm | Flip-top cap thickness |
| `flip_lid_open_angle` | 120 deg | Opening angle at the mechanical stop |
| `hinge_pin_diameter` | 2.5 mm | Hinge pin diameter (stainless or PEEK) |
| `hinge_clearance` | 0.3 mm | Hinge clearance: axial per side and on the knuckle bore diameter |
| `hinge_knuckle_width` | 14 mm | Flip-lid centre knuckle width |
| `hinge_knuckle_radius` | 3.2 mm | Knuckle outside radius |
| `hinge_support_width` | 6 mm | Width of each main-lid hinge support |
| `latch_engagement` | 0.6 mm | Snap latch overlap |
| `latch_arm_thickness` | 1 mm | Snap latch arm thickness |
| `thumb_tab_projection` | 4 mm | Thumb tab projection beyond the cap front |
| `spout_gasket_thickness` | 1.5 mm | Flip-top seal free thickness |
| `spout_gasket_compressed` | 1.1 mm | Flip-top seal thickness when latched |
| `vent_diameter` | 1.5 mm | Optional air vent bore |
| `lanyard_hole_width` | 8 mm | Lanyard opening length (tangential) |
| `lanyard_hole_height` | 4 mm | Lanyard opening width (radial) |
| `lanyard_eyelet_thickness` | 4.5 mm | Eyelet lug thickness (vertical) |
| `lanyard_eyelet_width` | 14 mm | Eyelet external width (tangential) |
| `lanyard_eyelet_projection` | 10 mm | Eyelet external projection from the lid wall |
| `lanyard_bar_width` | 4 mm | Width of the eyelet outer bar the lanyard bears on |
| `lanyard_root_fillet` | 2.5 mm | Root fillet radius, eyelet to lid wall (above and below) |
| `lanyard_edge_fillet` | 1.2 mm | External edge radius to apply when finishing (not modelled) |
| `lanyard_angular_position` | 225 deg | Eyelet position on the lid: 0 = spout, 180 = hinge |

## Views

| | File in `out/renders` |
|---|---|
| Top view of the complete lid | `60_dual_lid_top_view.png`, `60b_dual_lid_top_view_flip_open_spout_visible.png` |
| Closed / open isometric | `61_dual_lid_closed_isometric.png`, `62_dual_lid_flip_top_open_isometric.png` |
| Side view at maximum opening | `63_dual_lid_side_view_at_maximum_opening.png` |
| Hinge cross-sections | `64_section_hinge_and_opening_stop.png`, `64b_section_hinge_at_opening_stop.png`, `64c_section_along_hinge_pin_viewed_from_rear.png` |
| Spout cross-section and gasket detail | `65_section_drinking_spout_and_flip_top_seal.png` |
| Latch detail | `66_section_latch_and_thumb_tab_detail.png` |
| Lanyard eyelet | `67_lanyard_eyelet_detail.png`, `67b_section_lanyard_eyelet_plan.png`; dimensioned: `out/drawings/v4_dual_lid_dimension_sheet.png` |
| Exploded dual lid | `68_dual_lid_exploded.png` |
| Main lid removal | `69_main_lid_removal_illustration.png` |
| ToF clearance, lids closed and open | `70_section_dual_lid_closed_with_tof_pod.png`, `71_section_dual_lid_open_with_tof_pod.png` |

The four requested configurations are these captures plus the joint: both closed (as saved), flip cap open (joint at its
limit, views 62/63/71), main lid removed (69), fully exploded (`09_exploded_isometric.png`). They are not stored as
separate Fusion configurations.

## Manufacturing

| Part | Print | Notes |
|---|---|---|
| Main lid (`01_main_lid_with_spout_hinge_supports_eyelet.stl`) | Top face on the bed, spout and hinge supports down | Needs supports under the spout rim, hinge supports and the lid top around them (the top is no longer flat). Alternative: print thread-side down with supports inside the skirt. The eyelet prints flat in either case |
| Flip cap (`01_flip_top_lid_with_knuckle_tab_latch.stl`) | Top face on the bed | Latch arm prints upright: slow, 100 percent infill; ream the knuckle bore to 2.8 mm |
| Hinge pin | 2.5 x 24 mm stainless (A2/A4) dowel or PEEK rod | Light press in the supports |
| Pin plug (`01_hinge_pin_retaining_plug.stl`) | - | Press and bond; drill out to service the hinge |
| Flip-top seal, vent pad | Food-grade silicone, 40-50 Shore A | Cast or cut; TPU print for fit checks only (`out/stl/flexible`) |

Coupons: `coupon_l1_hinge_and_latch.stl` (centre strip of the lid with spout, hinge and catch: test with the flip cap) and
`coupon_l2_lanyard_eyelet_pull_test.stl`.

## Assembly

1. Deburr the hinge supports and the knuckle; check the cap swings freely between the supports with the pin loose.
2. Push the seal onto the stud under the cap (plug side down); stick the vent pad over its mark.
3. Hold the cap between the supports, insert the pin from the right until it seats, press in the plug.
4. Open and close 20 times: it should click shut, click open at the stop and stay open when the lid is tilted 45 degrees forward.
5. Fit the main gasket in the lid and screw the lid on to its stop. The spout should finish at the front.

## Validation still to do (all planned, none done)

| ID | Test | Pass criterion |
|---|---|---|
| L-01 | Flip cap 2000 open/close cycles | Latch still clicks; no crack at the arm root or hinge supports; pin has not moved |
| L-02 | Stable open: tilt the bottle 60 degrees towards the mouth, cap open | Cap stays against the stop |
| L-03 | Latch retention: bottle inverted and shaken, both lids closed, **no electronics or battery** | No drops in 60 s |
| L-04 | Spout seal alone: main lid on a blanked collar, inverted 1 h | Dry |
| L-05 | One-handed operation by five users | Opens with the thumb of the holding hand; closes with one finger |
| L-06 | Drinking comfort and flow, with and without the vent | Record time to drink 250 ml; no glugging with the vent |
| L-07 | Vent seal: inverted, cap closed | Dry at the vent boss |
| L-08 | Eyelet pull test on coupon L2: vertical and sideways, to failure, 5 samples each | Lowest failure load above 85 N (3 x service) |
| L-09 | Hang the full bottle by a lanyard for 72 h at 40 degrees C | No creep at the eyelet root or lid thread |
| L-10 | Carry test: 500 swings of the full bottle on the lanyard | No damage; lid has not unscrewed |
| L-11 | Main lid on/off 200 times with the flip cap fitted | Thread and gasket intact; final angle repeatable within 10 degrees |
| L-12 | Cleaning: brush access to the spout bore, under the cap, hinge and latch | All surfaces reachable; no trapped residue after a dyed-water rinse |
| L-13 | ToF readings with the flip cap open and closed, and while pouring through the spout | No change in distance or burst spread |
