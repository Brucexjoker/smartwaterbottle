# Assembly guide

> **Dual-lid revision.** This folder is the working copy of V4 with the removable main lid, hinged flip-top spout and lanyard eyelet. The lid is described in `DUAL_LID_DESIGN.md`; where this document mentions the passive lid of V4.0, that file takes precedence. Everything below the lid is unchanged from V4.0.

Untested: this sequence was worked out on the CAD model. Record any step that does not work as written.
Tools: soldering iron with heat-set insert tip, 1.5 mm and 2 mm hex or PH0 driver, tweezers, feeler gauge.

## A. Chamber (once)

1. Print the chamber (`03_chamber_monolithic_vessel_floor_keys.stl`). Leak test it empty of everything (VALIDATION_PLAN W-01).
2. Probe: push the DS18B20 up through the floor boss from the dry side until 10 mm stands above the wet floor.
   Fit the O-ring into the counterbore, press in the gland ring with food-contact epoxy. Run a small bead of
   food-grade silicone around the probe on the wet side. Cure.
3. Harness: thread seven wires down the spine channel and through the floor tunnel, leaving 60 mm below the floor
   and 40 mm above the spine. Pot 5 mm of the tunnel. Crimp the 7-pin plug on the lower end and the inline
   connector on the upper end. Crimp the 3-pin plug on the probe cable.
4. Collar: fit two M2.5 heat-set inserts in the pod. Pass the upper harness through the collar wall bore and out
   of the port into the well. Apply adhesive to the lap joint, engage the front key, press the collar home, cure.
5. Clip the conduit cover into the spine.

## B. Sensor cartridge

1. Bond the window into the cartridge recess (from the outside, onto the ledge). Check the recess is clean.
2. Solder a 60 mm seven-wire pigtail to the breakout (no header). Place the breakout sensor-down on the seat,
   fix with two M2 self-tapping screws through its mounting holes. Check the air gap with a feeler (0.3 to 0.5 mm).
3. Lay the window seal on the well floor (cut-out over the key rib). Lower the cartridge in, wires in the rear chase.
4. Join the pigtail to the harness in the splice bay. Fit the cover gasket and cover, two M2.5 x 6 countersunk screws.

## C. Electronics carrier (on the bench)

1. Fit four M2.5 heat-set inserts in the enclosure bosses (from below).
2. Peg the buzzer cradle and motor pocket into the carrier. Snap in the buzzer; stick the motor in its pocket with its own adhesive pad.
3. Screw the switch board to the bulkhead. Fit the OLED into its bracket and screw the bracket to the bulkhead, slots central.
4. Lay the cell in the tray on its foam pad, leads to the rear. Screw down the deck (three M2 x 8). Screw the driver board to the deck posts.
5. Solder the cell leads to the BAT pads through a keyed 2-pin connector. Place the ESP32 on its rails against the end stop; fit the thrust bracket (two M2 x 8).
6. Screw the connector board to the rear shelf. Wire everything to the pin map in WIRING_ARCHITECTURE.md. Fit the carrier O-ring.
7. Power up and run the firmware sensor test before closing anything.

## D. Enclosure

1. Bond the display lens with its adhesive gasket. Bond the button membrane; bond the three actuators to its back
   through the windows and the three caps to its front. Stick the acoustic vent membrane over the ports inside.
2. Drop the lock collar over the neck, then spring the retaining ring into the neck groove. Lay the base seal on the neck seat.
3. Slide the carrier up into the enclosure (display forward). Check through the lens that the display is centred;
   if not, withdraw, move the bracket in its slots, repeat. Fit four M2.5 x 10 screws with O-rings.
4. Press the USB cover in.

## E. Final

1. Plug the 7-pin and 3-pin connectors into the base, fold the loop under the chamber.
2. Offer the base up with the display at the front; the three keys allow one orientation only.
3. Turn the lock collar until it stops. Do not force past the stop.
4. Assemble the dual lid (DUAL_LID_DESIGN.md, Assembly), fit the main gasket and screw the lid on to its stop; the spout finishes at the front.
5. Calibrate (Settings > Calibrate) with measured volumes.
