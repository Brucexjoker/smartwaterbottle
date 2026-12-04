"""Assembly D - removable bottom electronics enclosure and its retention.

Nonrotating_Base_Enclosure  sleeve with the UI flat, USB opening, neck, key slots
Rotating_Locking_Collar     union nut: threads onto the chamber skirt, pulls the base up
Collar_Retaining_Ring       split ring in the neck groove that the collar lip bears on
Base_Seal                   face gasket between neck and chamber land (hard-stopped)

Why a union nut: the collar is the only part that turns.  It is captive on the
base neck (lip under the retaining ring) and threads onto the chamber skirt, so
the enclosure - with the display, buttons, USB port and all wiring - moves
straight up and down, guided by three anti-rotation keys.  The wiring harness
is never twisted.

The electronics carrier loads into the sleeve from below (see
electronics_carrier.py); that is what lets the display and switches sit hard
against the front wall while still being assembled on the bench.
"""
from . import cadkit as ck
from . import parameters


def build_enclosure(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("04_BASE_MECHANICAL_ASSEMBLY/Nonrotating_Base_Enclosure")
    part = ck.Part(comp, "Nonrotating_Base_Enclosure", ctx.log)
    fillet = p.base_bottom_fillet
    k = fillet * 0.2929
    part.revolve([
        (d.r_base_in, 0.0),
        (d.r_o - fillet, 0.0),
        ("arc", (d.r_o - k, k), (d.r_o, fillet)),
        (d.r_o, d.z_shoulder - 0.6),
        (d.r_o - 0.6, d.z_shoulder),
        (d.r_neck_out, d.z_shoulder),
        (d.r_neck_out, d.z_ring0 - 0.1),
        (d.r_groove, d.z_ring0 - 0.1),
        (d.r_groove, d.z_ring1 + 0.1),
        (d.r_neck_out, d.z_ring1 + 0.1),
        (d.r_neck_out, d.z_neck_seat),
        (d.r_stop_rim, d.z_neck_seat),
        (d.r_stop_rim, d.z_land),
        (d.r_neck_in, d.z_land),
        (d.r_neck_in, d.z_roof),
        (d.r_base_in, d.z_roof),
    ], "Base_Enclosure_Profile")

    # ---- additions ----
    pad = ck.box(-22.0, 22.0, -(d.r_base_in + 0.1), d.y_pad, d.z_ui0, d.z_roof + 0.1)
    ck.within(pad, d.r_base_in + 0.1)
    part.add(pad, "UI wall pad")
    for angle in parameters.SCREW_ANGLES:
        boss = ck.radial_box(angle, p.screw_circle_r - 2.8, d.r_base_in + 0.2, 7.0, d.z_boss0, d.z_boss1)
        part.add(ck.within(boss, d.r_base_in + 0.1), "carrier screw boss")
    rib_offset = p.key_width / 2.0 + p.key_clearance + 1.25
    for angle in parameters.KEY_ANGLES:
        for side in (-1, 1):
            rib = ck.radial_box(angle, d.r_neck_in - 2.8, d.r_neck_in + 0.1, 2.5,
                                d.z_shoulder + 4.0, d.z_land - 0.8, t_offset=side * rib_offset)
            part.add(rib, "key slot rib")

    # ---- UI flat, display window, button membrane ----
    far = -(d.r_o + 10.0)
    part.cut(ck.box(-23.0, 23.0, far, d.y_flat, d.z_ui0, d.z_ui1), "UI flat")
    zc = p.oled_center_z
    part.cut(ck.box(-(p.lens_l / 2 + 0.15), p.lens_l / 2 + 0.15, far, d.y_lens_floor,
                    zc - p.lens_h / 2 - 0.15, zc + p.lens_h / 2 + 0.15), "display lens pocket")
    part.cut(ck.box(-p.lens_opening_l / 2, p.lens_opening_l / 2, far, d.y_pad + 0.1,
                    zc - p.lens_opening_h / 2, zc + p.lens_opening_h / 2), "display opening")
    zb = p.button_center_z
    mem_half_l = p.button_pitch + p.button_w / 2 + 1.75
    mem_half_h = p.button_h / 2 + 0.65
    part.cut(ck.box(-mem_half_l, mem_half_l, far, d.y_mem_floor, zb - mem_half_h, zb + mem_half_h),
             "button membrane pocket")
    for x in d.button_x:
        part.cut(ck.box(x - p.button_w / 2 - 0.3, x + p.button_w / 2 + 0.3, far, d.y_relief,
                        zb - p.button_h / 2 - 0.3, zb + p.button_h / 2 + 0.3), "button travel relief")
        part.cut(ck.box(x - 3.5, x + 3.5, far, d.y_pad + 0.1, zb - 1.8, zb + 1.8), "actuator window")

    # ---- USB-C opening (right side) and cover recess ----
    part.cut(ck.box(d.r_base_in - 0.3, d.r_o + 10, -p.usb_opening_w / 2, p.usb_opening_w / 2,
                    d.usb_z - p.usb_opening_h / 2, d.usb_z + p.usb_opening_h / 2), "USB-C opening")
    part.cut(ck.box(d.r_o - 1.0, d.r_o + 10, -p.usb_opening_w / 2 - 1.8, p.usb_opening_w / 2 + 1.8,
                    d.usb_z - p.usb_opening_h / 2 - 1.5, d.usb_z + p.usb_opening_h / 2 + 1.5), "USB cover recess")

    # ---- acoustic ports (left side) behind a vent membrane ----
    for dz in (-1.6, 0.0, 1.6):
        part.cut(ck.radial_cyl(p.buzzer_angle, d.r_base_in - 1.0, d.r_o + 2.0, p.buzzer_z + dz, 0.6),
                 "acoustic port")
    # ---- heat-set insert holes for the carrier screws (M2.5) ----
    for angle in parameters.SCREW_ANGLES:
        x, y, _z = ck.polar(p.screw_circle_r, angle)
        part.cut(ck.zcyl(x, y, d.z_boss0 - 0.5, d.z_boss0 + 5.0, 1.8), "carrier insert hole")
    body = part.done()
    ctx.paint(body, "shell", ctx.SHELL)
    return body


def build_lock_collar(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("04_BASE_MECHANICAL_ASSEMBLY/Rotating_Locking_Collar")
    part = ck.Part(comp, "Rotating_Locking_Collar", ctx.log)
    part.revolve([
        (d.r_lip, d.z_lc0),
        (d.r_o - 0.5, d.z_lc0),
        (d.r_o, d.z_lc0 + 0.5),
        (d.r_o, d.z_lc1 - 0.5),
        (d.r_o - 0.5, d.z_lc1),
        (d.lock_f_minor, d.z_lc1),
        (d.lock_f_minor, d.z_lip_top),
        (d.r_lip, d.z_lip_top),
    ], "Lock_Collar_Profile")
    # the female thread starts one pitch below the male start; it must not cut into the lip
    assert d.lock_thread_z0 - p.thread_pitch - (p.thread_crest / 2 + p.thread_depth + 0.3) >= d.z_lip_top - 0.6
    flutes = None
    count = 40
    for index in range(count):
        position = ck.polar(d.r_o + 0.5, 360.0 * index / count)
        flute = ck.zcyl(position[0], position[1], d.z_lc0 + 1.2, d.z_lc1 - 1.2, 1.0)
        flutes = flute if flutes is None else ck.union(flutes, flute)
    part.cut(flutes, "grip flutes")
    z_first = d.lock_thread_z0 - p.thread_pitch
    turns = d.lock_thread_turns + 1.0 + 1.4
    profile = ck.thread_profile(d.lock_f_minor, z_first, d.lock_f_root - d.lock_f_minor,
                                p.thread_crest + 0.2, 0.05)
    part.thread("lock_thread", d.lock_f_minor, z_first, p.thread_pitch, turns, profile, ck.CUT)
    body = part.done()
    ctx.paint(body, "accent", ctx.ACCENT)
    return body


def build_retaining_ring(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("04_BASE_MECHANICAL_ASSEMBLY/Collar_Retaining_Ring")
    ring = ck.ztube(d.z_ring0, d.z_ring1, d.r_ring_in, d.r_ring_out)
    ck.cut(ring, ck.radial_box(90.0, d.r_ring_in - 2, d.r_ring_out + 2, 2.5, d.z_ring0 - 1, d.z_ring1 + 1))
    body = ck.add_base_body(comp, ring, "Collar_Retaining_Ring_solid", "Collar_Retaining_Ring")
    ctx.paint(body, "bracket", ctx.BRACKET)


def build_base_seal(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("04_BASE_MECHANICAL_ASSEMBLY/Base_Seal")
    seal = ck.ztube(d.z_neck_seat, d.z_land, d.r_stop_rim + 0.1, d.r_neck_out - 0.2)
    body = ck.add_base_body(comp, seal, "Base_Seal_solid", "Base_Seal")
    ctx.paint(body, "seal", ctx.SEAL)


def build(ctx):
    build_enclosure(ctx)
    build_lock_collar(ctx)
    build_retaining_ring(ctx)
    build_base_seal(ctx)
