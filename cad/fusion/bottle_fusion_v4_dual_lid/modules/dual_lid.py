"""Assembly A - dual lid: removable main lid with a hinged flip-top drinking cap.

Everything here is mechanical.  No wire, contact or sensor is in either lid; the
ToF sensor stays in the fixed collar underneath.

Layout seen from above (lid angles: 0 = spout, 180 = hinge side):
    front  (-Y)  drinking spout, snap latch, thumb tab
    centre       hinge axis (along X); the cap swings up and back, away from the face
    rear   (+Y)  opening stop; underneath, in the fixed collar, the ToF pod
    225 deg      lanyard eyelet on the lid skirt (rear-left quadrant)

Fixed with the main lid : top plate, threaded skirt, gasket, spout, hinge supports, latch catch,
                          opening stop, pin, pin plug and detents, eyelet, vent boss
Moves with the flip cap : cap, thumb tab, seal, latch arm, knuckle, vent seal

The main lid print is the union of all rigid fixed bodies; the flip cap print is the union of
the rigid moving bodies (see export.PRINT_GROUPS).
"""
import math

from . import cadkit as ck

MAIN_LID = "01_DUAL_LID_ASSEMBLY/Main_Removable_Lid"
MOVING = ["Flip_Top_Lid", "Flip_Top_Thumb_Tab", "Flip_Top_Seal", "Flip_Top_Latch", "Hinge_Knuckles",
          "Optional_Air_Vent_Seal"]
VENT_XY = (12.5, -9.0)
DETENT_RADIUS = 2.3


def hinge_origin(d):
    return (0.0, d.hinge_y, d.hinge_z)


def opened(body, d, angle_deg):
    """Copy of a flip-cap body rotated open by ``angle_deg`` about the hinge axis."""
    return ck.rotated(body, hinge_origin(d), (-1.0, 0.0, 0.0), angle_deg)


def open_frame(angle_deg):
    """Directions (in the YZ plane) of the cap's top normal and front direction when opened."""
    theta = math.radians(angle_deg)
    normal = (0.0, math.sin(theta), math.cos(theta))
    front = (0.0, -math.cos(theta), math.sin(theta))
    return normal, front


def build_main_lid(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp(MAIN_LID)
    part = ck.Part(comp, "Main_Removable_Lid", ctx.log)
    fillet = p.lid_top_fillet
    k = fillet * 0.2929
    lip_in = d.r_i - 1.1
    lip_out = d.r_i - 0.3
    part.revolve([
        (0.0, d.z_lid_under),
        (lip_in, d.z_lid_under),
        (lip_in, d.z_rim + 0.15),
        (lip_out, d.z_rim + 0.15),
        (lip_out, d.z_lid_under),
        (d.r_o, d.z_lid_under),
        (d.r_o, d.z_top - fillet),
        ("arc", (d.r_o - k, d.z_top - k), (d.r_o - fillet, d.z_top)),
        (0.0, d.z_top),
    ], "Main_Lid_Top_Profile")
    part.cut(ck.zcyl(0, d.spout_y, d.z_lid_under - 2.0, d.z_top + 1.0, p.spout_inner_diameter / 2.0), "spout opening")
    part.cut(ck.zcyl(VENT_XY[0], VENT_XY[1], d.z_lid_under - 2.0, d.z_top + 1.0, p.vent_diameter / 2.0), "air vent bore")
    body = part.done()
    ctx.paint(body, "shell", ctx.SHELL)

    # hinge supports: two cheeks on a common base (reinforced root), blind pin hole on the -X side
    half_k = p.hinge_knuckle_width / 2.0
    x_in = half_k + p.hinge_clearance
    x_out = x_in + p.hinge_support_width
    r_cheek = p.hinge_knuckle_radius + 0.2
    supports = ck.box(-x_out, x_out, d.hinge_y - r_cheek, d.hinge_y + 9.6, d.z_top, d.z_top + 1.5)
    for side in (-1, 1):
        xa, xb = sorted((side * x_in, side * x_out))
        ck.union(supports, ck.box(xa, xb, d.hinge_y - r_cheek, d.hinge_y + r_cheek, d.z_top, d.hinge_z))
        ck.union(supports, ck.cyl((xa, d.hinge_y, d.hinge_z), (xb, d.hinge_y, d.hinge_z), r_cheek))
    pin_r = p.hinge_pin_diameter / 2.0
    ck.cut(supports, ck.cyl((-x_out + 1.0, d.hinge_y, d.hinge_z), (-x_in + 1.0, d.hinge_y, d.hinge_z), pin_r))
    ck.cut(supports, ck.cyl((x_in - 1.0, d.hinge_y, d.hinge_z), (x_out + 1.0, d.hinge_y, d.hinge_z), pin_r))
    supports_body = ck.add_base_body(comp, supports, "Main_Lid_Hinge_Supports_solid", "Main_Lid_Hinge_Supports")
    ctx.paint(supports_body, "shell", ctx.SHELL)

    # latch catch: a rib on the lid with a lip the cap's snap arm hooks under
    lat = latch_geometry(d)
    catch = ck.box(-5.0, 5.0, lat["rib_front"], lat["rib_back"], d.z_top, lat["lip_z1"])
    ck.union(catch, ck.box(-5.0, 5.0, lat["lip_front"], lat["rib_front"] + 0.1, lat["lip_z0"], lat["lip_z1"]))
    catch_body = ck.add_base_body(comp, catch, "Latch_Catch_solid", "Latch_Catch")
    ctx.paint(catch_body, "shell", ctx.SHELL)
    return body


def latch_geometry(d):
    p = d.p
    arm_in = d.cap_front_y + p.latch_arm_thickness
    nub_tip = arm_in + p.latch_engagement + 0.2
    rib_front = nub_tip + 0.2
    rib_back = min(rib_front + 2.5, d.spout_y - p.spout_outer_diameter / 2.0 - 0.3)
    nub_z0 = d.z_top + 0.25
    nub_z1 = nub_z0 + 0.9
    return {"arm_in": arm_in, "nub_tip": nub_tip, "lip_front": nub_tip - p.latch_engagement,
            "rib_front": rib_front, "rib_back": rib_back, "nub_z0": nub_z0, "nub_z1": nub_z1,
            "lip_z0": nub_z1 + 0.2, "lip_z1": nub_z1 + 1.35}


def build_thread_skirt(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("01_DUAL_LID_ASSEMBLY/Main_Lid_Thread")
    part = ck.Part(comp, "Main_Lid_Thread", ctx.log)
    part.revolve([
        (d.lid_f_minor, d.z_sh),
        (d.r_o - 0.6, d.z_sh),
        (d.r_o, d.z_sh + 0.6),
        (d.r_o, d.z_lid_under),
        (d.lid_f_minor, d.z_lid_under),
    ], "Main_Lid_Skirt_Profile")
    flutes = None
    count = 36
    for index in range(count):
        azimuth = 360.0 * index / count
        gap = abs((azimuth - d.lanyard_azimuth + 180.0) % 360.0 - 180.0)
        if gap < 14.0:
            continue                      # plain wall under the lanyard eyelet root
        position = ck.polar(d.r_o + 0.55, azimuth)
        flute = ck.zcyl(position[0], position[1], d.z_sh + 1.6, d.z_lid_under - 0.8, 1.1)
        flutes = flute if flutes is None else ck.union(flutes, flute)
    part.cut(flutes, "grip flutes")
    z_first = d.lid_thread_z0 - p.thread_pitch
    turns = d.lid_thread_turns + 1.3
    profile = ck.thread_profile(d.lid_f_minor, z_first, d.lid_f_root - d.lid_f_minor, p.thread_crest + 0.2, 0.05)
    part.thread("lid_thread", d.lid_f_minor, z_first, p.thread_pitch, turns, profile, ck.CUT)
    body = part.done()
    ctx.paint(body, "shell", ctx.SHELL)

    gasket_comp = ctx.comp("01_DUAL_LID_ASSEMBLY/Main_Lid_Gasket")
    gasket = ck.ztube(d.z_rim, d.z_lid_under, d.r_i + 0.2, d.lid_f_minor - 0.15)
    gasket_body = ck.add_base_body(gasket_comp, gasket, "Main_Lid_Gasket_solid", "Main_Lid_Gasket")
    ctx.paint(gasket_body, "seal", ctx.SEAL)
    return body


def build_spout(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("01_DUAL_LID_ASSEMBLY/Drinking_Spout")
    ri = p.spout_inner_diameter / 2.0
    ro = p.spout_outer_diameter / 2.0
    edge = min(1.3, (ro - ri) / 2.0 - 0.1)       # rounded lip: both edges of the rim
    k = edge * 0.2929
    part = ck.Part(comp, "Drinking_Spout", ctx.log)
    part.revolve([
        (ri, d.z_top),
        (ro, d.z_top),
        (ro, d.z_spout_top - edge),
        ("arc", (ro - k, d.z_spout_top - k), (ro - edge, d.z_spout_top)),
        (ri + edge, d.z_spout_top),
        ("arc", (ri + k, d.z_spout_top - k), (ri, d.z_spout_top - edge)),
    ], "Drinking_Spout_Profile", axis_y=d.spout_y)
    body = part.done()
    ctx.paint(body, "shell", ctx.SHELL)

    vent_comp = ctx.comp("01_DUAL_LID_ASSEMBLY/Optional_Air_Vent")
    vent = ck.zcyl(VENT_XY[0], VENT_XY[1], d.z_top, d.z_spout_top, 3.0)
    ck.cut(vent, ck.zcyl(VENT_XY[0], VENT_XY[1], d.z_top - 1.0, d.z_spout_top + 1.0, p.vent_diameter / 2.0))
    vent_body = ck.add_base_body(vent_comp, vent, "Air_Vent_Boss_solid", "Air_Vent_Boss")
    ctx.paint(vent_body, "shell", ctx.SHELL)
    return body


def build_flip_lid(ctx):
    d, p = ctx.d, ctx.p
    half_w = p.flip_lid_width / 2.0
    half_k = p.hinge_knuckle_width / 2.0
    r_k = p.hinge_knuckle_radius
    rear_y = d.hinge_y - r_k - 0.4
    ri = p.spout_inner_diameter / 2.0

    cap_comp = ctx.comp("01_DUAL_LID_ASSEMBLY/Flip_Top_Lid")
    cap = ck.rrect(-half_w, half_w, d.cap_front_y, rear_y, d.z_cap0, d.z_cap1, 5.0)
    ck.union(cap, ck.zcyl(0, d.spout_y, d.z_cap0 - 3.4, d.z_cap0 + 0.1, 2.5))        # seal retaining stud
    cap_body = ck.add_base_body(cap_comp, cap, "Flip_Top_Lid_solid", "Flip_Top_Lid")
    ctx.paint(cap_body, "accent", ctx.ACCENT)

    tab_comp = ctx.comp("01_DUAL_LID_ASSEMBLY/Flip_Top_Thumb_Tab")
    tab = ck.rrect(-7.0, 7.0, d.cap_front_y - p.thumb_tab_projection, d.cap_front_y + 3.0,
                   d.z_cap1 - 2.0, d.z_cap1, 2.5)
    ck.cut(tab, ck.box(-8.0, 8.0, d.cap_front_y, d.cap_front_y + 4.0, d.z_cap1 - 3.0, d.z_cap1 + 1.0))
    tab_body = ck.add_base_body(tab_comp, tab, "Flip_Top_Thumb_Tab_solid", "Flip_Top_Thumb_Tab")
    ctx.paint(tab_body, "accent", ctx.ACCENT)

    seal_comp = ctx.comp("01_DUAL_LID_ASSEMBLY/Flip_Top_Seal")
    seal = ck.zcyl(0, d.spout_y, d.z_spout_top, d.z_cap0, p.spout_outer_diameter / 2.0 - 0.3)
    ck.union(seal, ck.zcyl(0, d.spout_y, d.z_spout_top - 3.0, d.z_spout_top + 0.1, ri - 0.2))    # plug in the bore
    ck.cut(seal, ck.zcyl(0, d.spout_y, d.z_cap0 - 3.4, d.z_cap0 + 1.0, 2.5))
    seal_body = ck.add_base_body(seal_comp, seal, "Flip_Top_Seal_solid", "Flip_Top_Seal")
    ctx.paint(seal_body, "seal", ctx.SEAL)

    lat = latch_geometry(d)
    latch_comp = ctx.comp("01_DUAL_LID_ASSEMBLY/Flip_Top_Latch")
    latch = ck.box(-5.0, 5.0, d.cap_front_y, lat["arm_in"], lat["nub_z0"], d.z_cap0)
    ck.union(latch, ck.box(-5.0, 5.0, lat["arm_in"] - 0.1, lat["nub_tip"], lat["nub_z0"], lat["nub_z1"]))
    latch_body = ck.add_base_body(latch_comp, latch, "Flip_Top_Latch_solid", "Flip_Top_Latch_Arm")
    ctx.paint(latch_body, "accent", ctx.ACCENT)

    knuckle_comp = ctx.comp("01_DUAL_LID_ASSEMBLY/Hinge_Knuckles")
    knuckle = ck.cyl((-half_k, d.hinge_y, d.hinge_z), (half_k, d.hinge_y, d.hinge_z), r_k)
    ck.union(knuckle, ck.box(-half_k, half_k, rear_y, d.hinge_y, d.z_cap0, d.z_cap1))
    bore_r = (p.hinge_pin_diameter + p.hinge_clearance) / 2.0
    ck.cut(knuckle, ck.cyl((-half_k - 1, d.hinge_y, d.hinge_z), (half_k + 1, d.hinge_y, d.hinge_z), bore_r))
    theta = math.radians(p.flip_lid_open_angle)
    # detent dimples: one under the bump when closed, one that arrives there when fully open
    dimples = [(0.0, -DETENT_RADIUS), (DETENT_RADIUS * math.sin(theta), -DETENT_RADIUS * math.cos(theta))]
    for dy, dz in dimples:
        for side in (-1, 1):
            ck.cut(knuckle, ck.cyl((side * (half_k + 0.1), d.hinge_y + dy, d.hinge_z + dz),
                                   (side * (half_k - 0.5), d.hinge_y + dy, d.hinge_z + dz), 0.85))
    knuckle_body = ck.add_base_body(knuckle_comp, knuckle, "Flip_Lid_Knuckle_solid", "Flip_Lid_Knuckle")
    ctx.paint(knuckle_body, "accent", ctx.ACCENT)

    pad_comp = ctx.comp("01_DUAL_LID_ASSEMBLY/Optional_Air_Vent_Seal")
    pad = ck.zcyl(VENT_XY[0], VENT_XY[1], d.z_spout_top, d.z_cap0, 3.0)
    pad_body = ck.add_base_body(pad_comp, pad, "Air_Vent_Seal_solid", "Air_Vent_Seal_Pad")
    ctx.paint(pad_body, "seal", ctx.SEAL)


def build_hinge_hardware(ctx):
    d, p = ctx.d, ctx.p
    half_k = p.hinge_knuckle_width / 2.0
    x_in = half_k + p.hinge_clearance
    x_out = x_in + p.hinge_support_width
    pin_r = p.hinge_pin_diameter / 2.0

    pin_comp = ctx.comp("01_DUAL_LID_ASSEMBLY/Hinge_Pin")
    pin = ck.cyl((-x_out + 1.0, d.hinge_y, d.hinge_z), (x_out - 2.0, d.hinge_y, d.hinge_z), pin_r)
    pin_body = ck.add_base_body(pin_comp, pin, "Hinge_Pin_solid", "Hinge_Pin")
    ctx.paint(pin_body, "metal", ctx.METAL)

    retention = ctx.comp("01_DUAL_LID_ASSEMBLY/Hinge_Retention_Features")
    plug = ck.cyl((x_out - 2.0, d.hinge_y, d.hinge_z), (x_out, d.hinge_y, d.hinge_z), pin_r)
    plug_body = ck.add_base_body(retention, plug, "Hinge_Pin_Retaining_Plug_solid", "Hinge_Pin_Retaining_Plug")
    ctx.paint(plug_body, "bracket", ctx.BRACKET)
    for side, name in ((-1, "Left"), (1, "Right")):
        bump = ck.cyl((side * x_in, d.hinge_y, d.hinge_z - DETENT_RADIUS),
                      (side * (half_k - 0.3), d.hinge_y, d.hinge_z - DETENT_RADIUS), 0.6)
        bump_body = ck.add_base_body(retention, bump, "Hinge_Detent_Bump_%s_solid" % name, "Hinge_Detent_Bump_%s" % name)
        ctx.paint(bump_body, "bracket", ctx.BRACKET)

    # opening stop: a face square to the cap top at the open angle, on a column tied to the support base
    stop_comp = ctx.comp("01_DUAL_LID_ASSEMBLY/Hinge_Opening_Stop")
    normal, front = open_frame(p.flip_lid_open_angle)
    r_k = p.hinge_knuckle_radius
    origin = hinge_origin(d)
    reach = r_k + 0.05 + 1.5          # stop face 0.05 mm beyond the cap top, block 3 mm thick
    along = 3.2                        # centre of the contact strip along the cap
    center = tuple(origin[i] + normal[i] * reach + front[i] * along for i in range(3))
    stop = ck.obox(center, (1.0, 0.0, 0.0), front, 12.0, 4.0, 3.0)
    ck.union(stop, ck.box(-6.0, 6.0, d.hinge_y + r_k + 1.4, d.hinge_y + 9.6, d.z_top + 1.5, d.hinge_z + 0.5))
    ck.cut(stop, ck.cyl((-7.0, d.hinge_y, d.hinge_z), (7.0, d.hinge_y, d.hinge_z), r_k + 0.35))
    stop_body = ck.add_base_body(stop_comp, stop, "Hinge_Opening_Stop_solid", "Hinge_Opening_Stop")
    ctx.paint(stop_body, "shell", ctx.SHELL)


def eyelet_solid(d):
    """Lanyard eyelet in its own frame (projecting along +X), then turned to its azimuth."""
    p = d.p
    r0 = d.r_o
    half_w = p.lanyard_eyelet_width / 2.0
    r1 = r0 + p.lanyard_eyelet_projection
    z_mid = (d.z_sh + d.z_lid_under) / 2.0
    z0 = z_mid - p.lanyard_eyelet_thickness / 2.0
    z1 = z_mid + p.lanyard_eyelet_thickness / 2.0
    lug = ck.box(r0 - 0.7, r0 + 6.0, -half_w, half_w, z0, z1)
    ck.union(lug, ck.rrect(r0 + 3.0, r1, -half_w, half_w, z0, z1, 3.0))
    fillet = p.lanyard_root_fillet
    for z_face, direction in ((z1, 1.0), (z0, -1.0)):
        z_far = z_face + direction * fillet
        block = ck.box(r0 - 0.7, r0 + fillet, -half_w, half_w, min(z_face, z_far), max(z_face, z_far))
        ck.cut(block, ck.cyl((r0 + fillet, -half_w - 1.0, z_far), (r0 + fillet, half_w + 1.0, z_far), fillet))
        ck.union(lug, block)
    # stadium-shaped opening with full-radius ends
    hole_r = p.lanyard_hole_height / 2.0
    hole_x = r1 - p.lanyard_bar_width - hole_r
    half_len = p.lanyard_hole_width / 2.0 - hole_r
    hole = ck.box(hole_x - hole_r, hole_x + hole_r, -half_len, half_len, z0 - 4.0, z1 + 4.0)
    for y in (-half_len, half_len):
        ck.union(hole, ck.zcyl(hole_x, y, z0 - 4.0, z1 + 4.0, hole_r))
    ck.cut(lug, hole)
    ck.cut(lug, ck.zcyl(0, 0, d.z_sh - 5.0, d.z_top + 5.0, r0))        # conform to the lid wall
    return ck.moved(lug, about_z_deg=d.lanyard_azimuth)


def build_eyelet(ctx):
    comp = ctx.comp("01_DUAL_LID_ASSEMBLY/Integrated_Lanyard_Eyelet")
    body = ck.add_base_body(comp, eyelet_solid(ctx.d), "Integrated_Lanyard_Eyelet_solid", "Integrated_Lanyard_Eyelet")
    ctx.paint(body, "shell", ctx.SHELL)


def build_hinge_joint(ctx):
    """Rigid group for the moving parts and a revolute as-built joint with 0..open-angle limits."""
    d, p = ctx.d, ctx.p
    assembly = ctx.occurrences["01_DUAL_LID_ASSEMBLY"].component
    moving = [ctx.occurrences["01_DUAL_LID_ASSEMBLY/" + name] for name in MOVING]
    group = adsk.core.ObjectCollection.create()
    for occurrence in moving:
        group.add(occurrence)
    rigid = assembly.rigidGroups.add(group, False)
    rigid.name = "Flip_Top_Moving_Parts"

    pin_body = ctx.leaf_bodies("01_DUAL_LID_ASSEMBLY/Hinge_Pin")[0]
    pin_proxy = pin_body.createForAssemblyContext(ctx.occurrences["01_DUAL_LID_ASSEMBLY/Hinge_Pin"])
    edge = None
    for index in range(pin_proxy.edges.count):
        candidate = pin_proxy.edges.item(index)
        if candidate.geometry.curveType == adsk.core.Curve3DTypes.Circle3DCurveType:
            edge = candidate
            break
    geometry = adsk.fusion.JointGeometry.createByCurve(edge, adsk.fusion.JointKeyPointTypes.CenterKeyPoint)
    joints = assembly.asBuiltJoints
    joint_input = joints.createInput(ctx.occurrences["01_DUAL_LID_ASSEMBLY/Flip_Top_Lid"],
                                     ctx.occurrences[MAIN_LID], geometry)
    joint_input.setAsRevoluteJointMotion(adsk.fusion.JointDirections.ZAxisJointDirection)
    joint = joints.add(joint_input)
    joint.name = "Flip_Top_Hinge"
    # find which rotation sense opens the cap, then limit the joint to closed .. open stop
    motion = adsk.fusion.RevoluteJointMotion.cast(joint.jointMotion)
    cap = ctx.root_occurrence("01_DUAL_LID_ASSEMBLY/Flip_Top_Lid")
    z_closed = cap.boundingBox.maxPoint.z
    motion.rotationValue = 0.35
    adsk.doEvents()
    positive_opens = cap.boundingBox.maxPoint.z > z_closed + 0.02
    motion.rotationValue = 0.0
    adsk.doEvents()
    open_limit = math.radians(p.flip_lid_open_angle)
    limits = motion.rotationLimits
    limits.isMinimumValueEnabled = True
    limits.isMaximumValueEnabled = True
    limits.minimumValue = 0.0 if positive_opens else -open_limit
    limits.maximumValue = open_limit if positive_opens else 0.0
    ctx.hinge_joint = joint
    ctx.hinge_rigid_group = rigid
    ctx.hinge_open_sign = 1.0 if positive_opens else -1.0
    ctx.log("    joint %s: revolute about the hinge pin, limits %.0f .. %.0f deg; rigid group %s (%d parts)"
            % (joint.name, math.degrees(limits.minimumValue), math.degrees(limits.maximumValue), rigid.name, len(moving)))


def build(ctx):
    build_main_lid(ctx)
    build_thread_skirt(ctx)
    build_spout(ctx)
    build_flip_lid(ctx)
    build_hinge_hardware(ctx)
    build_eyelet(ctx)


import adsk.core      # noqa: E402  (used by build_hinge_joint only)
import adsk.fusion    # noqa: E402
