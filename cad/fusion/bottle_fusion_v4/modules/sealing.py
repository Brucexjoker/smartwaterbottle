"""Seals that are not built with their host part, plus the seal register.

Seals modelled elsewhere: Lid_Gasket (passive_lid), Optical_Window_Seal and
Sensor_Cover_Gasket (upper_sensor), Temperature_Probe_Seal and the potted
conduit gland (water_chamber), Base_Seal (electronics_base), Display_Gasket and
Button_Membrane (user_interface).

Every gasket is modelled at its compressed (hard-stop) thickness so the
interference check stays meaningful.  ``seal_register`` returns the design data
for documentation/SEALING_DESIGN.md.
"""
from . import cadkit as ck


def build_carrier_seal(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("04_BASE_MECHANICAL_ASSEMBLY/Carrier_Seal")
    cs = p.carrier_oring_cs
    z = p.carrier_rim_height / 2.0 + 0.2 + (cs + 0.5) / 2.0
    # drawn as its compressed section: fills the gland radially, free axially
    ring = ck.ztube(z - cs / 2.0, z + cs / 2.0, d.r_carrier - 1.0 + 0.02, d.r_base_in - 0.02)
    body = ck.add_base_body(comp, ring, "Carrier_Seal_solid", "Carrier_O_Ring")
    ctx.paint(body, "seal", ctx.SEAL)


def build_usb_cover(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("06_ELECTRONICS/USB_C_Protective_Cover")
    half_w = p.usb_opening_w / 2.0
    half_h = p.usb_opening_h / 2.0
    plug = ck.box(d.r_base_in + 0.05, d.r_o - 0.9, -half_w + 0.15, half_w - 0.15,
                  d.usb_z - half_h + 0.15, d.usb_z + half_h - 0.15)
    flange = ck.box(d.r_o - 1.0, d.r_o + 2.0, -half_w - 1.65, half_w + 1.65,
                    d.usb_z - half_h - 1.35, d.usb_z + half_h + 1.35)
    ck.within(flange, d.r_o)
    ck.union(plug, flange)
    body = ck.add_base_body(comp, plug, "USB_C_Protective_Cover_solid", "USB_C_Protective_Cover")
    ctx.paint(body, "membrane", ctx.DARK)


def build_acoustic_membrane(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("06_ELECTRONICS/Acoustic_Vent_Membrane")
    membrane = ck.ztube(p.buzzer_z - 4.0, p.buzzer_z + 4.0, d.r_base_in - 0.3, d.r_base_in - 0.02)
    ck.common(membrane, ck.radial_box(p.buzzer_angle, d.r_base_in - 4.0, d.r_base_in + 1.0, 8.0,
                                      p.buzzer_z - 4.0, p.buzzer_z + 4.0))
    body = ck.add_base_body(comp, membrane, "Acoustic_Vent_Membrane_solid", "Acoustic_Vent_Membrane")
    ctx.paint(body, "seal", ctx.SEAL)


def seal_register(d):
    """Design data for every sealing interface (used by the documentation)."""
    p = d.p

    def squeeze(free, compressed):
        return round(100.0 * (free - compressed) / free, 1)

    return [
        {"interface": "Lid to collar rim", "component": "Lid_Gasket", "type": "Flat face gasket",
         "material": "Food-grade silicone, 50 Shore A",
         "geometry": "ID %.1f / OD %.1f x %.1f mm free" % (2 * (d.r_i + 0.2), 2 * (d.lid_f_minor - 0.15), p.lid_gasket_thickness),
         "compression": "%.1f %% (to %.2f mm) at the skirt hard stop" % (squeeze(p.lid_gasket_thickness, p.lid_gasket_compressed), p.lid_gasket_compressed),
         "retention": "Seated in the lid corner behind a retaining lip", "replacement": "Pull out, press in a new ring"},
        {"interface": "Cartridge to pod aperture (optical window)", "component": "Optical_Window_Seal", "type": "Flat frame gasket",
         "material": "Food-grade silicone, 40 Shore A",
         "geometry": "Frame %.1f x %.1f mm, %.1f mm free" % (p.well_l - 0.8, p.well_w - 0.7, p.window_seal_thickness),
         "compression": "%.1f %% (to %.2f mm), set by cartridge height under the cover" % (squeeze(p.window_seal_thickness, p.window_seal_compressed), p.window_seal_compressed),
         "retention": "Trapped under the cartridge flange", "replacement": "Remove cover and cartridge, lift out"},
        {"interface": "Window to cartridge", "component": "Optical_Window", "type": "Bonded joint",
         "material": "Clear PMMA window, food-contact epoxy or UV acrylic adhesive",
         "geometry": "Window %.1f x %.1f x %.1f mm on a ledge at least 1.3 mm wide" % (p.window_l, p.window_w, p.window_t),
         "compression": "Not applicable (adhesive)", "retention": "Adhesive", "replacement": "Replace the cartridge"},
        {"interface": "Service cover to pod", "component": "Sensor_Cover_Gasket", "type": "Flat frame gasket",
         "material": "Food-grade silicone, 40 Shore A",
         "geometry": "Frame around the well, %.1f mm compressed" % p.cover_gasket,
         "compression": "Set by two standoffs under the cover (target 25 % of a 0.8 mm sheet)",
         "retention": "2 x M2.5 countersunk A2 screws into heat-set inserts", "replacement": "Undo two screws"},
        {"interface": "Temperature probe through the floor", "component": "Temperature_Probe_Seal", "type": "O-ring plus bonded gland",
         "material": "EPDM or silicone O-ring %.0f x %.1f mm, food-contact epoxy" % (p.probe_d, p.probe_oring_cs),
         "geometry": "Counterbore dia %.1f x 2.8 mm on the dry side" % (p.probe_d + 4.2),
         "compression": "20 % axial under the gland ring", "retention": "Gland ring bonded to the boss (permanent)",
         "replacement": "Not serviceable by the user; replace by cutting the gland bond"},
        {"interface": "Harness through the floor ring", "component": "Conduit_Potted_Gland", "type": "Potted cable gland",
         "material": "Neutral-cure silicone or polyurethane potting",
         "geometry": "%.1f x %.1f mm tunnel, 5 mm potted length" % (p.conduit_w, p.conduit_d),
         "compression": "Not applicable (potted)", "retention": "Adhesion plus tunnel walls",
         "replacement": "Cut out and re-pot when the harness is replaced"},
        {"interface": "Base enclosure to chamber", "component": "Base_Seal", "type": "Flat face gasket",
         "material": "Silicone, 40 Shore A",
         "geometry": "ID %.1f / OD %.1f x %.1f mm free" % (2 * (d.r_stop_rim + 0.1), 2 * (d.r_neck_out - 0.2), p.base_seal_thickness),
         "compression": "%.1f %% (to %.2f mm), limited by the neck stop rim" % (squeeze(p.base_seal_thickness, p.base_seal_compressed), p.base_seal_compressed),
         "retention": "Sits on the neck seat outside the stop rim", "replacement": "Lift off with the base removed"},
        {"interface": "Carrier to base enclosure", "component": "Carrier_Seal", "type": "Radial O-ring",
         "material": "NBR or silicone O-ring, %.1f mm section" % p.carrier_oring_cs,
         "geometry": "Groove %.1f mm wide x 1.0 mm deep in the carrier rim, bore dia %.1f" % (p.carrier_oring_cs + 0.5, 2 * d.r_base_in),
         "compression": "%.0f %% radial (gland depth %.2f mm)" % (100 * (p.carrier_oring_cs - (1.0 + p.carrier_fit)) / p.carrier_oring_cs, 1.0 + p.carrier_fit),
         "retention": "Groove", "replacement": "Remove four screws, slide the carrier out"},
        {"interface": "Carrier screws", "component": "(BOM item)", "type": "O-ring under each screw head",
         "material": "NBR O-ring 2.5 x 1 mm", "geometry": "Counterbore dia 5.2 x 1.6 mm",
         "compression": "By screw torque", "retention": "Screw head", "replacement": "With the screw"},
        {"interface": "Display window", "component": "Display_Gasket", "type": "Adhesive gasket",
         "material": "Die-cut acrylic foam tape (VHB type), %.2f mm" % p.lens_gasket_t,
         "geometry": "Frame %.0f x %.0f mm around a %.0f x %.1f mm opening" % (p.lens_l, p.lens_h, p.lens_opening_l, p.lens_opening_h),
         "compression": "Adhesive bond, 3 mm minimum land", "retention": "Adhesive", "replacement": "Heat, peel, re-tape"},
        {"interface": "Buttons", "component": "Button_Membrane", "type": "Continuous bonded membrane",
         "material": "Silicone sheet %.1f mm, silicone adhesive" % p.membrane_t,
         "geometry": "One sheet over three actuator windows, bonded on a continuous land",
         "compression": "Not applicable (bonded)", "retention": "Adhesive in a pocket", "replacement": "Peel and re-bond"},
        {"interface": "USB-C port", "component": "USB_C_Protective_Cover", "type": "Push-in plug",
         "material": "Silicone or TPU 60 Shore A",
         "geometry": "Plug %.1f x %.1f mm with a flush flange" % (p.usb_opening_w - 0.3, p.usb_opening_h - 0.3),
         "compression": "0.15 mm interference per side (printed TPU: tune on a coupon)",
         "retention": "Friction, optional tether", "replacement": "Pull out",
         "note": "Protects only while closed. The port is not sealed with the cover open."},
        {"interface": "Buzzer ports", "component": "Acoustic_Vent_Membrane", "type": "Adhesive acoustic vent",
         "material": "ePTFE acoustic vent membrane, adhesive ring", "geometry": "8 mm patch over 3 x dia 1.2 mm ports",
         "compression": "Adhesive", "retention": "Adhesive on the inside wall", "replacement": "Peel and replace"},
    ]


def build(ctx):
    build_carrier_seal(ctx)
    build_usb_cover(ctx)
    build_acoustic_membrane(ctx)
