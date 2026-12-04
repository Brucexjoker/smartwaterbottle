# Battery safety

> **Dual-lid revision.** This folder is the working copy of V4 with the removable main lid, hinged flip-top spout and lanyard eyelet. The lid is described in `DUAL_LID_DESIGN.md`; where this document mentions the passive lid of V4.0, that file takes precedence. Everything below the lid is unchanged from V4.0.

Scope: one 3.7 V nominal, 2000 mAh lithium-polymer pouch cell in the removable base. Nothing here has been tested.

## Physical protection in the design

| Requirement | Implementation | CAD check |
|---|---|---|
| Dedicated tray | Four walls on the carrier, 0.6 mm clear per side | 0.50 mm measured |
| No compression | Screwed deck 1.2 mm above the cell; a 0.5 mm foam pad under the cell only | 1.20 mm measured |
| Swelling allowance | 1.2 mm (about 10 percent of thickness) before the cell meets the deck | Keep-out body `Battery_Swell_Keepout` |
| No screws above or below | Deck screws are in bosses beside the tray; carrier screws are at the rim, 15 mm outside the cell footprint | Reviewed in plan view |
| No sharp edges | Tray corners are open (clipped to clear the screw bosses), wall tops to be deburred; lead exit notch at the rear | - |
| Insulation | All-plastic tray and deck; cell wrapped in polyimide tape on assembly | - |
| Strain relief | Leads leave through the rear notch and clip to the tray wall before reaching the board | - |
| Thermal isolation from the water | 23 mm of air and plastic between cell and chamber floor; the floor is a separate part from the base | - |
| Pressure | The acoustic vent membrane equalises the sealed base | - |
| Removal | Three deck screws; cell lifts out; finger relief in the left tray wall | - |

## Electrical protection - what is and is not known

| Function | Status |
|---|---|
| Charge control | The Super Mini has an on-board single-cell charger. The part number and charge current on the owner's board are **unverified** (vendor listings quote about 100 mA, more with a jumper) |
| Over-charge, over-discharge, over-current, short-circuit protection | **Do not assume the board provides these.** Vendor information indicates it does not. Use a cell with its own protection circuit module (most 103450 packs with leads have one) and confirm it on the cell's datasheet |
| Charge temperature cut-off | Not present on the board. No NTC is wired |
| Fuel gauge | None. Firmware shows a placeholder 87 percent; the planned divider on GPIO1 gives voltage only |
| Reverse polarity at the BAT pads | Unprotected. Mark polarity on the carrier and use a keyed 2-pin connector |

## Temperature limits (typical for LiPo cells; use the chosen cell's datasheet)

| Condition | Typical limit |
|---|---|
| Charging | 0 to 45 degrees C |
| Discharging | -20 to 60 degrees C |
| Storage | below 35 degrees C preferred |

## Liquid temperature policy

The product is specified for **cold and room-temperature liquids only (5 to 40 degrees C)**.
Hot liquids are not approved. A 90 degree C drink above a 3.5 mm polymer floor would bring the base air above the
charging limit within minutes, and PETG softens near 75 degrees C. Approval for hot liquids would need a measured
base temperature rise, a higher-temperature material and probably an insulated double floor. The firmware already
reads water temperature; a later firmware change could warn above 45 degrees C.

## Rules for the build

1. Use a protected cell from a supplier that provides a datasheet and a UN 38.3 test summary.
2. Charge only with the bottle open on a bench until charging temperature has been measured (VALIDATION_PLAN.md E-02).
3. Never charge below 0 degrees C or straight after the bottle held iced water without letting the base warm up.
4. Do not leave the bottle charging unattended during the prototype phase.
5. Replace the cell if it swells, is dented, or the deck no longer sits flat.
6. Dispose of cells through battery recycling.
