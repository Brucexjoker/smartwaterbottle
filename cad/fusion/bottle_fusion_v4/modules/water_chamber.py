"""Assembly C - main water chamber.

Main_Water_Vessel        cylindrical tube, rear spine with the dry wiring channel, collar spigot
Permanent_Chamber_Floor  sealed floor, floor ring with wire tunnel, sealing land, threaded skirt
Dry_Wiring_Conduit       removable channel cover strip and the potted cable gland
Temperature_Probe        DS18B20 stainless probe (reference)
Temperature_Probe_Seal   O-ring and bonded gland ring

The vessel, the floor and the anti-rotation keys are printed (or welded) as one
watertight part; they are separate components so each can be inspected and so a
production design can mould them separately.  See export.PRINT_GROUPS.
"""
from . import cadkit as ck
from . import parameters

GREY = (150, 170, 185)
FROST = (205, 220, 230)


def build_vessel(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("03_WATER_CHAMBER/Main_Water_Vessel")
    part = ck.Part(comp, "Main_Water_Vessel", ctx.log)
    part.revolve([
        (d.r_i, d.z_floor),
        (d.r_ch, d.z_floor),
        (d.r_ch, d.z_cb),
        (d.r_spigot, d.z_cb),
        (d.r_spigot, d.z_lap1),
        (d.r_i, d.z_lap1),
    ], "Vessel_Wall_Profile")

    half = p.spine_w / 2.0
    spine_z0 = d.z_step
    spine = ck.box(-half, half, d.r_ch - 1.5, d.r_o + 1.0, spine_z0, d.z_cb)
    ck.within(spine, d.r_o)
    ck.cut(spine, ck.zcyl(0, 0, spine_z0 - 1, d.z_floor, d.r_ch))            # beside the floor part: touch only
    ck.cut(spine, ck.zcyl(0, 0, d.z_floor, d.z_cb + 1, d.r_ch - 0.1))        # beside the wall: fuse
    part.add(spine, "rear spine")
    # collar anti-rotation key on the spigot (front)
    part.add(ck.radial_box(270.0, d.r_spigot - 0.2, d.r_spigot + 1.05, 4.0, d.z_cb, d.z_lap1), "collar key")
    # maximum fill bead (0.6 mm tall, just above the fill line)
    part.add(ck.ztube(d.z_fill, d.z_fill + 0.6, d.r_i - p.fill_bead, d.r_i + 0.1), "max fill bead")

    half_w = p.conduit_w / 2.0
    part.cut(ck.box(-half_w, half_w, d.conduit_r0, d.conduit_r1, spine_z0 - 1, d.z_cb + 1), "wiring channel")
    cover_half = p.conduit_cover_w / 2.0
    part.cut(ck.box(-cover_half, cover_half, d.conduit_r1, d.r_o + 2, spine_z0 - 1, d.z_cb + 1), "cover recess")
    bay_z1 = d.z_cb - 8.0
    part.cut(ck.box(-4.5, 4.5, d.conduit_r0, d.conduit_r1, bay_z1 - 20.0, bay_z1), "sensor splice bay")
    body = part.done()
    ctx.paint(body, "vessel", FROST, 0.45)
    ctx.vessel_body = body
    return body


def build_floor(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("03_WATER_CHAMBER/Permanent_Chamber_Floor")
    part = ck.Part(comp, "Permanent_Chamber_Floor", ctx.log)
    fillet = p.floor_fillet_r
    k = fillet * 0.2929          # 45 degree point of the concave floor fillet
    part.revolve([
        (0.0, d.z_pocket),
        (d.r_pocket, d.z_pocket),
        (d.r_pocket, d.z_land),
        (d.r_skirt_in, d.z_land),
        (d.r_skirt_in, d.z_skirt0),
        (d.lock_root, d.z_skirt0),
        (d.lock_root, d.z_step),
        (d.r_ch, d.z_step),
        (d.r_ch, d.z_floor),
        (d.r_i, d.z_floor),
        (d.r_i, d.z_floor + fillet),
        ("arc", (d.r_i - k, d.z_floor + k), (d.r_i - fillet, d.z_floor)),
        (0.0, d.z_floor),
    ], "Floor_Profile")
    # dry-side probe boss
    boss_z0 = d.z_pocket - 3.5
    part.add(ck.zcyl(d.probe_x, d.probe_y, boss_z0, d.z_pocket + 0.1, 7.0), "probe boss")
    part.cut(ck.zcyl(d.probe_x, d.probe_y, boss_z0 - 1, d.z_floor + 1, p.probe_d / 2.0 + 0.15), "probe bore")
    part.cut(ck.zcyl(d.probe_x, d.probe_y, boss_z0 - 1, boss_z0 + 2.8, p.probe_d / 2.0 + 2.1), "probe O-ring counterbore")
    # wire tunnel from the rear channel to the dry pocket, and the bottom of the channel
    half_w = p.conduit_w / 2.0
    part.cut(ck.box(-half_w, half_w, d.r_pocket - 6.0, d.conduit_r1 + 0.1, d.z_tunnel0, d.z_tunnel1), "wire tunnel")
    part.cut(ck.box(-half_w, half_w, d.conduit_r0, d.r_ch + 1, d.z_tunnel0, d.z_floor + 1), "channel foot")
    # the tunnel always opens downward into the dry pocket, whatever the collar height
    part.cut(ck.box(-half_w, half_w, d.r_pocket - 6.0, d.r_pocket - 1.5, min(d.z_pocket, d.z_tunnel0) - 0.2, d.z_tunnel1),
             "tunnel exit")

    # male thread for the rotating lock collar
    z_first = d.z_skirt0 + d.thread_base / 2.0 + 0.3
    z_last = d.z_lc1 - d.thread_base / 2.0 - 0.1
    turns = (z_last - z_first) / p.thread_pitch
    d.lock_thread_turns = turns
    d.lock_thread_z0 = z_first
    profile = ck.thread_profile(d.lock_root, z_first, p.thread_depth, p.thread_crest, 0.15)
    part.thread("lock_thread", d.lock_root, z_first, p.thread_pitch, turns, profile, ck.JOIN)
    # lead-in chamfer on the skirt mouth
    lead = ck.cyl((0, 0, d.z_skirt0 - 0.01), (0, 0, d.z_skirt0 + 1.2), d.r_skirt_in + 1.0, d.r_skirt_in)
    part.cut(lead, "skirt lead-in")
    body = part.done()
    ctx.paint(body, "floor", GREY, 0.85)
    ctx.floor_body = body
    return body


def build_keys(ctx):
    """Anti-rotation keys: lugs under the sealing land (printed with the chamber)."""
    d, p = ctx.d, ctx.p
    comp = ctx.comp("04_BASE_MECHANICAL_ASSEMBLY/Anti_Rotation_Keys")
    r0 = d.r_neck_in - 0.2 - p.key_radial
    r1 = d.r_neck_in - 0.2
    keys = None
    for angle in parameters.KEY_ANGLES:
        lug = ck.radial_box(angle, r0, r1, p.key_width, d.z_land - p.key_height, d.z_land)
        keys = lug if keys is None else ck.union(keys, lug)
    body = ck.add_base_body(comp, keys, "Anti_Rotation_Keys_solid", "Anti_Rotation_Keys")
    ctx.paint(body, "floor", GREY)
    return body


def build_conduit(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("03_WATER_CHAMBER/Dry_Wiring_Conduit")
    cover_half = p.conduit_cover_w / 2.0 - 0.15
    spine_z0 = d.z_step
    cover = ck.box(-cover_half, cover_half, d.conduit_r1 + 0.05, d.r_o + 2, spine_z0 + 0.2, d.z_cb - 0.2)
    ck.within(cover, d.r_o)
    body = ck.add_base_body(comp, cover, "Conduit_Cover_solid", "Conduit_Cover")
    ctx.paint(body, "shell", ctx.SHELL)

    # potted cable gland in the tunnel: the permanent wet/dry boundary for the harness
    half_w = p.conduit_w / 2.0 - 0.05
    gland = ck.box(-half_w, half_w, d.r_pocket + 0.5, d.r_pocket + 5.5, d.z_tunnel0 + 0.05, d.z_tunnel1 - 0.05)
    ck.cut(gland, ctx.harness_tunnel_envelope())
    seal = ck.add_base_body(comp, gland, "Conduit_Potted_Gland_solid", "Conduit_Potted_Gland")
    ctx.paint(seal, "seal", ctx.SEAL)
    return body


def build_probe(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("03_WATER_CHAMBER/Temperature_Probe")
    z_top = d.z_floor + p.probe_wet
    z_bottom = z_top - p.probe_l
    probe = ck.zcyl(d.probe_x, d.probe_y, z_bottom, z_top, p.probe_d / 2.0)
    body = ck.add_base_body(comp, probe, "DS18B20_Probe_solid", "DS18B20_Probe")
    ctx.paint(body, "metal", ctx.METAL)
    cable = ck.zcyl(d.probe_x, d.probe_y, z_bottom - 5.0, z_bottom, 2.0)
    cable_body = ck.add_base_body(comp, cable, "DS18B20_Cable_solid", "DS18B20_Cable_Stub")
    ctx.paint(cable_body, "membrane", ctx.DARK)

    seal_comp = ctx.comp("03_WATER_CHAMBER/Temperature_Probe_Seal")
    boss_z0 = d.z_pocket - 3.5
    cs = p.probe_oring_cs
    oring_z = boss_z0 + 2.8 - cs * 0.4
    # O-ring drawn as its compressed rectangular section
    oring = ck.zcyl(d.probe_x, d.probe_y, oring_z - cs * 0.4, oring_z + cs * 0.4, p.probe_d / 2.0 + cs)
    ck.cut(oring, ck.zcyl(d.probe_x, d.probe_y, oring_z - cs, oring_z + cs, p.probe_d / 2.0 + 0.05))
    oring_body = ck.add_base_body(seal_comp, oring, "Probe_O_Ring_solid", "Probe_O_Ring")
    ctx.paint(oring_body, "seal", ctx.SEAL)
    gland = ck.zcyl(d.probe_x, d.probe_y, boss_z0, oring_z - cs * 0.4, p.probe_d / 2.0 + 2.0)
    ck.cut(gland, ck.zcyl(d.probe_x, d.probe_y, boss_z0 - 1, boss_z0 + 4, p.probe_d / 2.0 + 0.15))
    gland_body = ck.add_base_body(seal_comp, gland, "Probe_Gland_Ring_solid", "Probe_Gland_Ring")
    ctx.paint(gland_body, "bracket", ctx.BRACKET)
    return body


def build(ctx):
    build_vessel(ctx)
    build_floor(ctx)
    build_keys(ctx)
    build_conduit(ctx)
    build_probe(ctx)
