# Validation plan

> **Dual-lid revision.** This folder is the working copy of V4 with the removable main lid, hinged flip-top spout and lanyard eyelet. The lid is described in `DUAL_LID_DESIGN.md`; where this document mentions the passive lid of V4.0, that file takes precedence. Everything below the lid is unchanged from V4.0.

**Completed so far: CAD checks only** (see INTERFERENCE_REPORT.md). Every test below is **planned, not done**.
Record results in a copy of the tables; do not edit the criteria after the fact.

## Completed (CAD, 2026-12-05)

| Check | Result |
|---|---|
| Model builds without failed features | Yes |
| Interference between 84 active bodies, 225 candidate pairs | 0 |
| Flip cap swept through its travel (32 positions) | 0 unexpected contacts |
| Main lid unscrewed along its helix (33 positions) | clear |
| Fusion native interference analysis | 0 results |
| Threaded joints sliced at 36 azimuths | No overlap |
| Clearance checks | 29 of 29 |
| Usable capacity of the CAD water body | 850.0 ml |
| Optical ray geometry, five angles x five fill levels | See OPTICAL_ANALYSIS.md |

## Prototype sequence

| Prototype | Parts | Question it answers |
|---|---|---|
| A. Base fit-check | Enclosure, carrier, brackets, deck, coupons A1 and A2 | Do the real components fit? Does the USB plug go in? Do the buttons click? |
| B. Sensor test collar | Collar (or coupon C3), five cartridges, cover, a plain 82 mm tube | Which angle gives stable, correct readings on water? |
| C. Thread and gasket coupons | C1, C2, lock collar, ring; C3 and lid | Do the threads run? Do the stops and seals work? |
| D. Chamber leak test | Chamber, collar, probe, potted tunnel, lid. No electronics | Is the wet zone tight? |
| E. Complete prototype | Everything | Does it work as a product? |

## Optical tests (Prototype B, then E)

Fill with weighed water in 50 ml steps from 0 to 850 ml. For each cartridge angle log:

| Field | |
|---|---|
| Actual volume (ml, by weight) | |
| Raw distance (mm), 3 bursts | |
| Burst spread (mm) | |
| Corrected distance = raw x cos(angle) | |
| Volume computed by the firmware formula | |
| Error (ml) | |
| Invalid readings out of 48 | |

| ID | Test | Pass criterion |
|---|---|---|
| O-01 | Linearity, each angle, calm water | Error within +/-25 ml from 100 to 850 ml |
| O-02 | Low-level behaviour, 0 to 100 ml | Document the usable lower limit; no criterion yet |
| O-03 | Specular check: same level, 0 against 10 degrees | Signal rate and spread comparable; no step change in distance |
| O-04 | Does the sensor see the floor through the water? Compare a matt white and a matt black floor insert | Reading unchanged by floor colour |
| O-05 | Condensation: fill with 5 degree C water in a warm room, 30 min | Fewer than 5 percent invalid readings |
| O-06 | Droplets: shake, stand 10 s, measure | Reading within 5 mm of the calm value |
| O-07 | Window crosstalk calibration with the window fitted | Calibration completes; 40 mm target reads 40 +/-5 mm |
| O-08 | Tilt 5 and 10 degrees on a wedge | Firmware spread limit rejects or the error stays within 30 ml |
| O-09 | Repeatability: remove and refit the cartridge 5 times | Empty distance within +/-2 mm |

## Mechanical tests

| ID | Test | Pass criterion |
|---|---|---|
| M-01 | Main lid on and off 200 times | No thread damage; gasket intact. Dual-lid tests L-01 to L-13 are in DUAL_LID_DESIGN.md |
| M-02 | Lock collar 100 cycles | Runs freely; base does not rotate; keys undamaged |
| M-03 | Base removal with harness connected | Connectors reachable; no wire under tension |
| M-04 | Retaining ring pull-off | Holds 100 N axial without leaving the groove |
| M-05 | Buttons 5000 presses each | Click every time; membrane bond intact |
| M-06 | USB-C insertion 500 cycles, including side load | Board does not move; no solder crack |
| M-07 | Stability: tilt table, empty and full | Record the tip angle (CAD estimate 21 and 20 degrees) |
| M-08 | Drop 0.5 m onto wood, base and side, empty, **no battery** | No cracks; base stays on |
| M-09 | Vibration motor on for 60 s | No rattle; ToF burst spread unchanged |

## Water-ingress tests (start with no electronics and no battery)

| ID | Interface | Method | Pass criterion |
|---|---|---|---|
| W-01 | Chamber wall and floor | Fill, stand 24 h on paper | No damp |
| W-02 | Probe feed-through | As W-01, inspect the dry side | Dry |
| W-03 | Main lid gasket and flip-top seal | Fill, both lids closed, invert 1 h, shake | Dry outside (see also L-03, L-04, L-07) |
| W-04 | Optical window and cartridge seal | Paper in the cartridge pocket, invert 1 h | Paper dry |
| W-05 | Service cover | As W-04 | Paper dry |
| W-06 | Wiring conduit gland | Pour water down the spine channel | Nothing below the floor |
| W-07 | Base seal, carrier O-ring, lens, membrane, USB cover, vent | Empty base with paper inside, immerse 150 mm for 30 min | Paper dry |
| W-08 | USB cover open | Not tested: the port is not sealed when open | - |

## Electrical and thermal tests

| ID | Test | Pass criterion |
|---|---|---|
| E-01 | I2C through the full harness at 100 kHz, scope | Rise time below 1 us; no errors in 10 000 reads |
| E-02 | Charging: cell and board temperature, base closed | Below 45 degrees C at the cell |
| E-03 | Charge current and termination voltage | Within the cell datasheet |
| E-04 | Bluetooth range, bottle full, in the hand and on a table | Usable at 5 m |
| E-05 | Buzzer level through the vent | Audible at 3 m in a quiet room; record dB(A) at 0.3 m |
| E-06 | Standby and active current | Record; compare with the 4 mA average budget |
| E-07 | Battery runtime | Record days |
| E-08 | Probe response, 20 to 5 degree C step | Record the 90 percent time |
| E-09 | Base temperature with 40 degree C water for 1 h | Cell below 40 degrees C |
| E-10 | Hot liquid | Not approved; no test until the design changes |
