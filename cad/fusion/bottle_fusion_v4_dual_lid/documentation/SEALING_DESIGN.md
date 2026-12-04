# Sealing design

> **Dual-lid revision.** This folder is the working copy of V4 with the removable main lid, hinged flip-top spout and lanyard eyelet. The lid is described in `DUAL_LID_DESIGN.md`; where this document mentions the passive lid of V4.0, that file takes precedence. Everything below the lid is unchanged from V4.0.

Design intent: keep drinking water in the wet zone and keep splash, rain and brief immersion out of the dry zone.
Target for later testing: IP67 for the electronics module with the USB cover closed. **No ingress rating is claimed.**
None of these seals has been leak tested. Printed threads are never relied on to seal.

## Principles used

- Face gaskets are compressed to a **hard stop** (lid skirt on the collar shoulder, neck rim on the chamber land,
  cover on its standoffs), so compression does not depend on how hard the user tightens.
- The carrier uses a **radial O-ring** because it is inserted axially and has no clamp force to spare.
- Anything that never needs to open is **bonded or potted** (window, probe gland, harness gland, lens, membrane).
- Seals are modelled at their compressed size, so the interference check covers them.

## Tolerances that matter

| Feature | Nominal | Tolerance to hold on a print | Check on |
|---|---|---|---|
| Face-gasket compression (lid, base, cartridge) | 23 to 27 percent | +/-0.15 mm on the stop height (one layer at 0.15 mm) | Coupons C2, C3, Prototype B |
| O-ring gland depth (carrier) | 1.25 mm for a 1.5 mm ring | +/-0.08 mm on radius; bore must be round and smooth | Prototype A |
| Sealing land flatness | - | 0.1 mm; print the land as a first layer or sand it flat | All |
| Bore finish for the radial seal | - | Layer lines run around the bore (good); seam must be sanded | Prototype A |

## Seal register

### S01 Lid to collar rim

| | |
|---|---|
| Component | `Lid_Gasket` |
| Seal type | Flat face gasket |
| Proposed material | Food-grade silicone, 50 Shore A |
| Geometry | ID 82.4 / OD 86.4 x 1.5 mm free |
| Compression | 26.7 % (to 1.10 mm) at the skirt hard stop |
| Retention | Seated in the lid corner behind a retaining lip |
| Replacement | Pull out, press in a new ring |

### S02 Cartridge to pod aperture (optical window)

| | |
|---|---|
| Component | `Optical_Window_Seal` |
| Seal type | Flat frame gasket |
| Proposed material | Food-grade silicone, 40 Shore A |
| Geometry | Frame 27.2 x 13.3 mm, 1.0 mm free |
| Compression | 25.0 % (to 0.75 mm), set by cartridge height under the cover |
| Retention | Trapped under the cartridge flange |
| Replacement | Remove cover and cartridge, lift out |

### S03 Window to cartridge

| | |
|---|---|
| Component | `Optical_Window` |
| Seal type | Bonded joint |
| Proposed material | Clear PMMA window, food-contact epoxy or UV acrylic adhesive |
| Geometry | Window 9.5 x 6.5 x 1.0 mm on a ledge at least 1.3 mm wide |
| Compression | Not applicable (adhesive) |
| Retention | Adhesive |
| Replacement | Replace the cartridge |

### S04 Service cover to pod

| | |
|---|---|
| Component | `Sensor_Cover_Gasket` |
| Seal type | Flat frame gasket |
| Proposed material | Food-grade silicone, 40 Shore A |
| Geometry | Frame around the well, 0.6 mm compressed |
| Compression | Set by two standoffs under the cover (target 25 % of a 0.8 mm sheet) |
| Retention | 2 x M2.5 countersunk A2 screws into heat-set inserts |
| Replacement | Undo two screws |

### S05 Temperature probe through the floor

| | |
|---|---|
| Component | `Temperature_Probe_Seal` |
| Seal type | O-ring plus bonded gland |
| Proposed material | EPDM or silicone O-ring 6 x 2.0 mm, food-contact epoxy |
| Geometry | Counterbore dia 10.2 x 2.8 mm on the dry side |
| Compression | 20 % axial under the gland ring |
| Retention | Gland ring bonded to the boss (permanent) |
| Replacement | Not serviceable by the user; replace by cutting the gland bond |

### S06 Harness through the floor ring

| | |
|---|---|
| Component | `Conduit_Potted_Gland` |
| Seal type | Potted cable gland |
| Proposed material | Neutral-cure silicone or polyurethane potting |
| Geometry | 7.0 x 1.8 mm tunnel, 5 mm potted length |
| Compression | Not applicable (potted) |
| Retention | Adhesion plus tunnel walls |
| Replacement | Cut out and re-pot when the harness is replaced |

### S07 Base enclosure to chamber

| | |
|---|---|
| Component | `Base_Seal` |
| Seal type | Flat face gasket |
| Proposed material | Silicone, 40 Shore A |
| Geometry | ID 79.0 / OD 82.8 x 1.5 mm free |
| Compression | 23.3 % (to 1.15 mm), limited by the neck stop rim |
| Retention | Sits on the neck seat outside the stop rim |
| Replacement | Lift off with the base removed |

### S08 Carrier to base enclosure

| | |
|---|---|
| Component | `Carrier_Seal` |
| Seal type | Radial O-ring |
| Proposed material | NBR or silicone O-ring, 1.5 mm section |
| Geometry | Groove 2.0 mm wide x 1.0 mm deep in the carrier rim, bore dia 89.2 |
| Compression | 17 % radial (gland depth 1.25 mm) |
| Retention | Groove |
| Replacement | Remove four screws, slide the carrier out |

### S09 Carrier screws

| | |
|---|---|
| Component | `(BOM item)` |
| Seal type | O-ring under each screw head |
| Proposed material | NBR O-ring 2.5 x 1 mm |
| Geometry | Counterbore dia 5.2 x 1.6 mm |
| Compression | By screw torque |
| Retention | Screw head |
| Replacement | With the screw |

### S10 Display window

| | |
|---|---|
| Component | `Display_Gasket` |
| Seal type | Adhesive gasket |
| Proposed material | Die-cut acrylic foam tape (VHB type), 0.25 mm |
| Geometry | Frame 31 x 10 mm around a 25 x 7.6 mm opening |
| Compression | Adhesive bond, 3 mm minimum land |
| Retention | Adhesive |
| Replacement | Heat, peel, re-tape |

### S11 Buttons

| | |
|---|---|
| Component | `Button_Membrane` |
| Seal type | Continuous bonded membrane |
| Proposed material | Silicone sheet 0.6 mm, silicone adhesive |
| Geometry | One sheet over three actuator windows, bonded on a continuous land |
| Compression | Not applicable (bonded) |
| Retention | Adhesive in a pocket |
| Replacement | Peel and re-bond |

### S12 USB-C port

| | |
|---|---|
| Component | `USB_C_Protective_Cover` |
| Seal type | Push-in plug |
| Proposed material | Silicone or TPU 60 Shore A |
| Geometry | Plug 13.1 x 7.1 mm with a flush flange |
| Compression | 0.15 mm interference per side (printed TPU: tune on a coupon) |
| Retention | Friction, optional tether |
| Replacement | Pull out |

Protects only while closed. The port is not sealed with the cover open.

### S13 Buzzer ports

| | |
|---|---|
| Component | `Acoustic_Vent_Membrane` |
| Seal type | Adhesive acoustic vent |
| Proposed material | ePTFE acoustic vent membrane, adhesive ring |
| Geometry | 8 mm patch over 3 x dia 1.2 mm ports |
| Compression | Adhesive |
| Retention | Adhesive on the inside wall |
| Replacement | Peel and replace |


## Leak paths considered and how each is closed

| Path | Closed by |
|---|---|
| Mouth to outside | S01 lid gasket |
| Water to sensor PCB through the pod aperture | S02 cartridge seal, S03 window bond |
| Splash in the mouth to the pod well | S04 cover gasket |
| Water through the floor at the probe | S05 O-ring and bonded gland |
| Spine channel to the base | S06 potted gland |
| Collar thread to the base | S07 base seal |
| Under the bottle into the base | S08 carrier O-ring, S09 screw O-rings |
| Front panel | S10 lens gasket, S11 membrane |
| USB opening | S12 cover (closed only) |
| Buzzer ports | S13 vent membrane, which also equalises pressure for the sealed base |
| Chamber-to-collar joint | Bonded lap joint, 8 mm, 0.15 mm glue line (permanent) |
| Through the printed wall itself | Not a seal problem: see MANUFACTURING_GUIDE.md (wall count, liner or coating) |

## Dual-lid seals

### S14 Flip cap to drinking spout

| | |
|---|---|
| Component | `Flip_Top_Seal` |
| Seal type | Compression disc with a plug that enters the spout bore |
| Proposed material | Food-grade silicone, 40 Shore A |
| Geometry | Disc dia 25.4 x 1.5 mm free, plug dia 19.6 x 3 mm, 5 mm centre hole |
| Compression | 27 percent (to 1.1 mm), set by the latch position |
| Retention | Pushed onto a 5 mm stud under the cap |
| Replacement | Pull off, push on |

Independent of the main lid gasket (S01). The rounded spout rim is the sealing land: sand it smooth.

### S15 Air vent (optional)

| | |
|---|---|
| Component | `Optional_Air_Vent_Seal` |
| Seal type | Flat pad closing a 1.5 mm vent on a 6 mm boss |
| Proposed material | Food-grade silicone, 40 Shore A, self-adhesive or bonded |
| Compression | Same travel as S14 |
| Replacement | Peel and replace |

Leak paths added by the dual lid: spout bore (S14), vent (S15). The hinge, latch and eyelet do not penetrate the lid.
