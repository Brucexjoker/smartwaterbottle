# Optical analysis of the side-mounted, inward-tilted VL53L0X

> **Dual-lid revision.** This folder is the working copy of V4 with the removable main lid, hinged flip-top spout and lanyard eyelet. The lid is described in `DUAL_LID_DESIGN.md`; where this document mentions the passive lid of V4.0, that file takes precedence. Everything below the lid is unchanged from V4.0.

Method: ray geometry (`modules/optics.py`) on the as-built CAD dimensions, plus the construction bodies
`ToF_Optical_Field` (25 degree cone, clipped to the chamber) and the 35 degree window exclusion cone.
**This is geometry, not a ranging measurement.** It shows where the nominal cone goes. It cannot show how
strong the return is, how the sensor weights multiple targets, or how water behaves as a target.

## Geometry

| Item | Value |
|---|---|
| Sensor optical centre | 30.5 mm from the axis, 10.5 mm from the near wall |
| Sensor face to floor (empty) | 201.37 mm |
| Sensor face to maximum fill | 40 mm |
| Field of view modelled | 25 degrees full angle (ST nominal). Not narrowed anywhere |
| Chamber | 82 mm bore |

A 25 degree cone is 89 mm wide after 201 mm, wider than the 82 mm bore. **No sensor position or
angle keeps the whole nominal cone off the wall for an empty bottle of these proportions**, including a centred,
vertical sensor (86 percent reaches the floor). The useful question is which arrangement loses least.

## Result for each cartridge

Depths are below the sensor face. "Cone on target" is the share of the cone (by solid angle) that reaches the
liquid surface before any wall, at empty / 25 / 50 / 75 / 100 percent fill.

| Angle (deg) | Near-wall edge ray meets wall at (mm) | Far-wall edge ray meets wall at (mm) | Axis meets far wall at (mm) | Cone on target, percent (0 / 25 / 50 / 75 / 100) | Specular return from calm water inside the receiver cone |
|---|---|---|---|---|---|
| 0 | 47 | 323 | never | 51 / 59 / 68 / 83 / 100 | yes |
| 5 | 80 | 227 | 817 | 74 / 84 / 92 / 100 / 100 | yes |
| 10 | 240 | 173 | 405 | 81 / 100 / 100 / 100 / 100 | no |
| 15 | never | 137 | 267 | 58 / 85 / 100 / 100 / 100 | no |
| 20 | never | 112 | 196 | 36 / 59 / 95 / 100 / 100 | no |

Reading the table:

- **0 degrees**: the near wall enters the cone only 47 mm below the sensor. Half the cone is on the wall when empty.
- **10 degrees** (initial choice): the near wall is cleared down to 240 mm, beyond the floor; the far wall enters at
  173 mm. The whole cone is on the liquid from 25 percent fill upward and 81 percent of it reaches the floor when empty.
  This is the geometric optimum for this radial offset.
- **15 and 20 degrees**: the near wall is never touched, but the far wall enters early and the beam axis itself
  meets the far wall above the floor at 20 degrees (196 mm against 201 mm). 20 degrees cannot measure an empty bottle correctly.

## Radial offset

Share of the cone (percent) reaching the floor of an empty bottle:

| Sensor radius (mm) | 0 deg | 5 deg | 10 deg | 15 deg | 20 deg |
|---|---|---|---|---|---|
| 0.0 | 86 | 68 | 44 | 24 | 7 |
| 20.0 | 65 | 84 | 69 | 46 | 25 |
| 26.0 | 57 | 80 | 76 | 54 | 32 |
| 30.5 | 51 | 74 | 81 | 58 | 36 |
| 34.0 | 47 | 70 | 82 | 63 | 40 |
| 37.0 | 43 | 66 | 79 | 66 | 43 |

Moving the sensor inward helps small angles and hurts large ones. At 10 degrees the result is nearly flat from
26 to 37 mm, so the offset was set by packaging: 30.5 mm is the furthest out the 25 x 10.7 mm breakout fits
under the lid thread. A centred sensor would be best at 0 degrees but would sit in the middle of the mouth.

## The specular-surface risk (the main open question)

Calm water is a mirror for 940 nm light at these angles. A vertical sensor receives its own reflection.
A sensor tilted by more than about a quarter of the receiver field (about 6 degrees) does not: the reflected
beam leaves on the other side of the normal. At 10 degrees and above the sensor therefore depends on diffuse
return, which may come from the surface (weak), from the floor seen through the water, or from the walls.
If the floor through the water dominates, the reading is long: the optical path in water is about 1.33 times the
depth, so each millimetre of water adds about 0.33 mm, a level error that grows with fill.

Geometry cannot settle this. It is the reason the angle is a cartridge and not a moulded feature, and the first
thing Prototype B must answer. If tilted readings are unusable the 0 and 5 degree cartridges remain available,
at the cost of near-wall light.

Fallbacks, in order of preference: (1) the 0 or 5 degree cartridge with a matt black band on the near wall
below the pod; (2) a thin floating diffuse target disc; (3) a sensor with a programmable region of interest
(VL53L1X or VL53L4CD), which needs a firmware driver change and is outside this mechanical revision.

## Other effects

| Effect | Assessment | Mitigation in the design |
|---|---|---|
| Near-wall reflection | Dominant at 0 to 5 degrees | Tilt; matt, dark wall finish near the pod |
| Far-wall reflection | Dominant at 15 to 20 degrees, low levels | Use 10 degrees; multi-point calibration |
| Floor fillet and probe | The beam footprint covers them when nearly empty; the steel probe tip is a bright target 10 mm above the floor | Probe wet length reduced to 10 mm; calibrate "empty" in the real bottle |
| Window crosstalk | Window parallel to the sensor, 0.4 mm gap, 1.0 mm PMMA: inside ST guidance | Run the ST crosstalk calibration with the window fitted |
| Window in the 35 degree exclusion cone | Aperture and recess checked in CAD: no part inside the cone except the window | - |
| Condensation and droplets | Window is recessed up to 3 mm above the pod underside and faces down | Hydrophobic coating; wipe with a brush; compare burst spread before and after |
| Mounting tolerance | 1 degree of tilt error moves the floor spot 3.5 mm and changes the cosine factor by 0.3 percent at 10 degrees | Seat is one printed surface; calibrate per bottle |
| Bottle tilt and motion | Existing firmware already rejects bursts with more than 12 mm spread | Unchanged |
| Opposite-wall specular glint | Possible on a glossy wall | Matt internal finish |

## Distance correction

For an ideal axial return, `D_vertical = D_measured * cos(angle)`. Axial distance and cosine error (mm) at
empty / 25 / 50 / 75 / 100 percent:

| Angle (deg) | Empty | 25 % | 50 % | 75 % | 100 % |
|---|---|---|---|---|---|
| 0 | 201.4 (+0.0) | 161.0 (+0.0) | 120.7 (+0.0) | 80.3 (+0.0) | 40.0 (+0.0) |
| 5 | 202.1 (+0.8) | 161.6 (+0.6) | 121.1 (+0.5) | 80.6 (+0.3) | 40.2 (+0.2) |
| 10 | 204.5 (+3.1) | 163.5 (+2.5) | 122.5 (+1.9) | 81.6 (+1.2) | 40.6 (+0.6) |
| 15 | 208.5 (+7.1) | 166.7 (+5.7) | 124.9 (+4.3) | 83.2 (+2.8) | 41.4 (+1.4) |
| 20 | 214.3 (+12.9) | 171.4 (+10.3) | 128.4 (+7.7) | 85.5 (+5.2) | 42.6 (+2.6) |

At 10 degrees the error is 3.1 mm when empty and 0.6 mm when full. One millimetre of level is 5.28 ml,
so ignoring the correction would cost up to about 16 ml in absolute level.

**No firmware change is needed for a first test.** The firmware computes volume from the difference between the
calibrated empty distance and the current distance. Because both are measured along the same tilted axis, the
cosine factor acts as a scale of cos(10 degrees) = 0.985 on that difference, a 1.5 percent volume error
(about 13 ml at full). It can be removed without touching the code by entering an effective diameter of
82 * sqrt(0.985) = 81.4 mm in the existing Diameter setting. Only do this after the measured-volume calibration
confirms the readings actually follow the cosine model.

## Conclusion

Geometrically, 10 degrees at a 30.5 mm offset is the best of the five cartridges and is the built configuration.
The range from 25 percent fill upward is geometrically clean. Readings below about 25 percent, and any tilted
reading from a calm specular surface, are **not demonstrated** and must be measured before the firmware is touched.
