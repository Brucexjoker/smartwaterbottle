"""Assembly A - passive removable lid.

Entirely mechanical: a threaded over-cap with a replaceable flat gasket and an
optional encapsulated magnet for future Hall-effect lid detection.  No wires,
contacts or electronics.  The cap skirt lands on the collar shoulder (hard
stop), which fixes both the gasket compression and the closed angle used by the
optional magnet.
"""
from . import cadkit as ck


def build_lid(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("01_LID_ASSEMBLY/Passive_Lid")
    part = ck.Part(comp, "Passive_Lid", ctx.log)
    fillet = p.lid_top_fillet
    k = fillet * 0.2929          # 45 degree point of the fillet arc
    lip_in = d.r_i - 1.1
    lip_out = d.r_i - 0.3
    part.revolve([
        (d.lid_f_minor, d.z_sh),
        (d.r_o - 0.6, d.z_sh),
        (d.r_o, d.z_sh + 0.6),
        (d.r_o, d.z_top - fillet),
        ("arc", (d.r_o - k, d.z_top - k), (d.r_o - fillet, d.z_top)),
        (0.0, d.z_top),
        (0.0, d.z_lid_under),
        (lip_in, d.z_lid_under),
        (lip_in, d.z_rim + 0.15),
        (lip_out, d.z_rim + 0.15),
        (lip_out, d.z_lid_under),
        (d.lid_f_minor, d.z_lid_under),
    ], "Lid_Profile")

    # grip flutes, kept above the magnet pocket
    flutes = None
    count = 36
    for index in range(count):
        position = ck.polar(d.r_o + 0.55, 360.0 * index / count)
        flute = ck.zcyl(position[0], position[1], d.z_sh + 4.0, d.z_top - fillet - 0.5, 1.1)
        flutes = flute if flutes is None else ck.union(flutes, flute)
    part.cut(flutes, "grip flutes")
    # pocket for the optional magnet, closed with an epoxy plug after assembly
    part.cut(ck.radial_box(ctx.HALL_ANGLE, d.lid_f_root + 0.45, d.r_o - 0.5, 4.3, d.z_sh - 1.0, d.z_sh + 2.9),
             "magnet pocket")

    # female thread (cut): starts below the skirt and stops short of the top plate
    z_first = d.lid_thread_z0 - p.thread_pitch
    turns = d.lid_thread_turns + 1.3
    profile = ck.thread_profile(d.lid_f_minor, z_first, d.lid_f_root - d.lid_f_minor,
                                p.thread_crest + 0.2, 0.05)
    part.thread("lid_thread", d.lid_f_minor, z_first, p.thread_pitch, turns, profile, ck.CUT)
    body = part.done()
    ctx.paint(body, "shell", ctx.SHELL)
    return body


def build_gasket(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("01_LID_ASSEMBLY/Lid_Gasket")
    gasket = ck.ztube(d.z_rim, d.z_lid_under, d.r_i + 0.2, d.lid_f_minor - 0.15)
    body = ck.add_base_body(comp, gasket, "Lid_Gasket_solid", "Lid_Gasket")
    ctx.paint(body, "seal", ctx.SEAL)


def build_magnet(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("01_LID_ASSEMBLY/Optional_Encapsulated_Magnet")
    magnet = ck.radial_box(ctx.HALL_ANGLE, d.lid_f_root + 0.5, d.r_o - 0.55, 4.0, d.z_sh + 0.7, d.z_sh + 2.7)
    body = ck.add_base_body(comp, magnet, "Lid_Magnet_solid", "Lid_Magnet_4x2x1p6")
    ctx.paint(body, "metal", ctx.METAL)
    plug = ck.radial_box(ctx.HALL_ANGLE, d.lid_f_root + 0.5, d.r_o - 0.55, 4.0, d.z_sh, d.z_sh + 0.7)
    plug_body = ck.add_base_body(comp, plug, "Magnet_Plug_solid", "Magnet_Epoxy_Plug")
    ctx.paint(plug_body, "seal", ctx.SEAL)


def build(ctx):
    build_lid(ctx)
    build_gasket(ctx)
    build_magnet(ctx)
