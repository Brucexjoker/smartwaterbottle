"""Assembly B - stationary upper sensor collar and the ToF cartridges.

The VL53L0X sits in a pod at the rear (+Y) of the fixed collar, pointing down
and inward.  The breakout, the optical window and the tilt angle all live in an
interchangeable cartridge that drops into a vertical well from above:

    service cover (2 screws, gasket)
      -> cartridge top                       (hard stop)
      -> cartridge flange on the window seal (controlled compression)
      -> well floor ledge around the optical aperture

Every cartridge has the same outside shape; only the internal seat angle
changes, so a new angle never needs a new collar.  The wires leave the well
through a dry port under the lid shoulder and drop through the collar wall into
the rear wiring channel.  Nothing electrical crosses the lid joint.
"""
import math

from . import cadkit as ck
from . import parameters


def sensor_frame(d, angle_deg):
    """Sensor origin and unit vectors for a tilt angle.

    Returns (origin, axis, x_dir, u_dir): ``axis`` is the optical axis (down and
    inward, towards -Y), ``u_dir`` lies in the PCB plane along the board width.
    """
    tilt = math.radians(angle_deg)
    origin = (0.0, d.r_s, d.z_sensor)
    axis = (0.0, -math.sin(tilt), -math.cos(tilt))
    u_dir = (0.0, math.cos(tilt), -math.sin(tilt))
    return origin, axis, (1.0, 0.0, 0.0), u_dir


def along(origin, axis, distance):
    return tuple(origin[k] + axis[k] * distance for k in range(3))


def build_collar(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("02_UPPER_SENSOR_ASSEMBLY/Stationary_Sensor_Collar")
    part = ck.Part(comp, "Stationary_Sensor_Collar", ctx.log)
    chamfer = 0.6
    part.revolve([
        (d.r_socket, d.z_cb),
        (d.r_o - chamfer, d.z_cb),
        (d.r_o, d.z_cb + chamfer),
        (d.r_o, d.z_sh - chamfer),
        (d.r_o - chamfer, d.z_sh),
        (d.lid_root, d.z_sh),
        (d.lid_root, d.z_rim - 0.5),
        (d.lid_root - 0.5, d.z_rim),
        (d.r_i + 0.5, d.z_rim),
        (d.r_i, d.z_rim - 0.5),
        (d.r_i, d.z_lap1),
        (d.r_socket, d.z_lap1),
    ], "Collar_Profile")

    # ---- sensor pod ----
    pod = ck.box(-d.pod_half, d.pod_half, d.pod_y0, d.r_i + 1.0, d.z_pb, d.z_pt)
    ck.within(pod, d.r_i + 0.2)
    part.add(pod, "sensor pod")
    for side in (-1, 1):
        part.add(ck.zcyl(side * d.cover_screw_x, d.r_s, d.z_pt - 0.1, d.z_pt + p.cover_gasket, 2.3),
                 "cover standoff")
    half_l = p.well_l / 2.0
    part.cut(ck.rrect(-half_l, half_l, d.well_y0, d.well_y1, d.z_wf, d.z_pt + 2.0, p.well_corner_r),
             "cartridge well")
    part.cut(ck.box(-6.0, 6.0, d.r_s - 4.8, d.r_s + 4.8, d.z_pb - 1.0, d.z_wf + 0.1), "optical aperture")
    # orientation key so a cartridge cannot be fitted backwards
    part.add(ck.box(7.4, 8.6, d.well_y0 - 0.1, d.well_y0 + 0.9, d.z_wf, d.z_pt), "cartridge key rib")

    # ---- dry wire path: well port -> vertical bore in the collar wall -> spine channel ----
    half_w = p.conduit_w / 2.0
    part.cut(ck.box(-half_w, half_w, d.well_y1 - 0.5, d.conduit_r1, d.z_port0, d.z_port1), "wire port")
    part.cut(ck.box(-half_w, half_w, d.conduit_r0, d.conduit_r1, d.z_cb - 1.0, d.z_port1), "vertical wire bore")
    # optional Hall sensor pocket beside the wire bore, just under the lid shoulder
    part.cut(ck.radial_box(ctx.HALL_ANGLE, d.conduit_r0 + 0.1, d.conduit_r1 - 0.1, 6.2, d.z_port1 - 3.5, d.z_port1),
             "hall sensor pocket")
    # heat-set insert holes for the service cover screws (M2.5)
    for side in (-1, 1):
        part.cut(ck.zcyl(side * d.cover_screw_x, d.r_s, d.z_pt - 5.0, d.z_pt + 2.0, 1.8), "cover insert hole")
    # groove for the vessel anti-rotation key
    part.cut(ck.radial_box(270.0, d.r_spigot - 0.2, d.r_spigot + 1.25, 4.4, d.z_cb - 1.0, d.z_lap1 + 0.2),
             "vessel key groove")

    # ---- male thread for the lid ----
    z_first = d.z_sh + d.thread_base / 2.0 + 0.4
    z_last = d.z_rim - d.thread_base / 2.0 - 0.6
    turns = (z_last - z_first) / p.thread_pitch
    d.lid_thread_turns = turns
    d.lid_thread_z0 = z_first
    profile = ck.thread_profile(d.lid_root, z_first, p.thread_depth, p.thread_crest, 0.15)
    part.thread("lid_thread", d.lid_root, z_first, p.thread_pitch, turns, profile, ck.JOIN)
    body = part.done()
    ctx.paint(body, "shell", ctx.SHELL)
    return body


def cartridge_solid(ctx, angle_deg):
    """Transient solid of one cartridge (identical exterior for every angle)."""
    d, p = ctx.d, ctx.p
    origin, axis, x_dir, u_dir = sensor_frame(d, angle_deg)
    fit = p.cartridge_fit
    half_l = p.well_l / 2.0 - fit
    half_w = p.well_w / 2.0 - fit + 0.05
    body = ck.rrect(-half_l, half_l, d.r_s - half_w, d.r_s + half_w, d.z_cart0, d.z_cart1,
                    p.well_corner_r - fit)

    # snout that carries the window down into the pod aperture, trimmed to the window plane
    window_outer = p.window_air_gap + p.window_t
    snout = ck.box(-5.6, 5.6, d.r_s - 4.4, d.r_s + 4.4, d.z_pb, d.z_cart0 + 0.1)
    beyond = ck.obox(along(origin, axis, window_outer + 15.0), x_dir, u_dir, 60.0, 60.0, 30.0)
    ck.cut(snout, beyond)
    if snout.volume > 1e-6:
        ck.union(body, snout)

    # PCB pocket: everything behind the tilted seat plane, inside vertical walls
    pocket = ck.box(-(p.tof_pcb_l / 2.0 + 0.25), p.tof_pcb_l / 2.0 + 0.25,
                    d.r_s - (p.tof_pcb_w / 2.0 + 0.55), d.r_s + (p.tof_pcb_w / 2.0 + 0.55),
                    d.z_pb - 2.0, d.z_cart1 + 2.0)
    behind = ck.obox(along(origin, axis, -(p.tof_pkg_h + 15.0)), x_dir, u_dir, 60.0, 60.0, 30.0)
    ck.common(pocket, behind)
    ck.cut(body, pocket)

    # optical bore through the seat, then the window recess
    bore_len = p.tof_pkg_h + p.window_air_gap + 0.1
    bore = ck.obox(along(origin, axis, -p.tof_pkg_h - 0.05 + bore_len / 2.0), x_dir, u_dir,
                   p.tof_pkg_l + 2.0, p.tof_pkg_w + 1.6, bore_len)
    ck.cut(body, bore)
    recess = ck.obox(along(origin, axis, p.window_air_gap + 5.0), x_dir, u_dir,
                     p.window_l + 0.2, p.window_w + 0.2, 10.0)
    ck.cut(body, recess)

    # wire chase up the rear wall (strain-relieved by the cover pad) and the orientation key groove
    half_w_ch = p.conduit_w / 2.0
    ck.cut(body, ck.box(-half_w_ch, half_w_ch, d.r_s + p.tof_pcb_w / 2.0 + 0.25, d.r_s + half_w + 1.0,
                        d.z_cart0 - 1.0, d.z_cart1 + 1.0))
    ck.cut(body, ck.box(7.2, 8.8, d.r_s - half_w - 1.0, d.r_s - half_w + 1.05, d.z_cart0 - 1.0, d.z_cart1 + 1.0))
    return body


def build_cartridges(ctx):
    d, p = ctx.d, ctx.p
    for angle in parameters.CARTRIDGE_ANGLES:
        comp = ctx.comp("02_UPPER_SENSOR_ASSEMBLY/ToF_Cartridge_%ddeg" % angle)
        body = ck.add_base_body(comp, cartridge_solid(ctx, angle), "ToF_Cartridge_%ddeg_solid" % angle,
                                "ToF_Cartridge_%ddeg" % angle)
        ctx.paint(body, "bracket", ctx.BRACKET)
        active = abs(angle - p.tof_angle) < 0.01
        ctx.set_active("02_UPPER_SENSOR_ASSEMBLY/ToF_Cartridge_%ddeg" % angle, active)


def build_sensor_reference(ctx):
    d, p = ctx.d, ctx.p
    origin, axis, x_dir, u_dir = sensor_frame(d, p.tof_angle)
    comp = ctx.comp("02_UPPER_SENSOR_ASSEMBLY/VL53L0X_Reference")
    pcb = ck.obox(along(origin, axis, -(p.tof_pkg_h + p.tof_pcb_t / 2.0)), x_dir, u_dir,
                  p.tof_pcb_l, p.tof_pcb_w, p.tof_pcb_t)
    pcb_body = ck.add_base_body(comp, pcb, "VL53L0X_PCB_solid", "VL53L0X_Breakout_PCB")
    ctx.paint(pcb_body, "pcb", ctx.PCB)
    package = ck.obox(along(origin, axis, -p.tof_pkg_h / 2.0), x_dir, u_dir, p.tof_pkg_l, p.tof_pkg_w, p.tof_pkg_h)
    package_body = ck.add_base_body(comp, package, "VL53L0X_Package_solid", "VL53L0X_Package")
    ctx.paint(package_body, "membrane", ctx.DARK)

    window_comp = ctx.comp("02_UPPER_SENSOR_ASSEMBLY/Optical_Window")
    window = ck.obox(along(origin, axis, p.window_air_gap + p.window_t / 2.0), x_dir, u_dir,
                     p.window_l, p.window_w, p.window_t)
    window_body = ck.add_base_body(window_comp, window, "Optical_Window_solid", "Optical_Window")
    ctx.paint(window_body, "window", ctx.WINDOW, 0.5)


def build_window_seal(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("02_UPPER_SENSOR_ASSEMBLY/Optical_Window_Seal")
    half_l = p.well_l / 2.0 - 0.4
    half_w = p.well_w / 2.0 - 0.35
    seal = ck.rrect(-half_l, half_l, d.r_s - half_w, d.r_s + half_w, d.z_wf, d.z_cart0, p.well_corner_r - 0.3)
    ck.cut(seal, ck.box(-6.4, 6.4, d.r_s - 5.2, d.r_s + 5.2, d.z_wf - 1.0, d.z_cart0 + 1.0))
    # clear the cartridge key rib
    ck.cut(seal, ck.box(7.0, 9.0, d.well_y0 - 1.0, d.well_y0 + 1.3, d.z_wf - 1.0, d.z_cart0 + 1.0))
    body = ck.add_base_body(comp, seal, "Optical_Window_Seal_solid", "Optical_Window_Seal")
    ctx.paint(body, "seal", ctx.SEAL)


def build_service_cover(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("02_UPPER_SENSOR_ASSEMBLY/Sensor_Service_Cover")
    r_cover = d.r_i - 0.4
    cover = ck.box(-(d.pod_half - 0.5), d.pod_half - 0.5, d.pod_y0 + 0.3, d.r_i, d.z_cart1, d.z_cover1)
    ck.within(cover, r_cover)
    # strain-relief pad that presses the harness into the cartridge wire chase
    pad_y0 = d.r_s + p.tof_pcb_w / 2.0 + 0.45
    ck.union(cover, ck.box(-3.0, 3.0, pad_y0, pad_y0 + 1.0, d.z_cart1 - 1.0, d.z_cart1 + 0.1))
    for side in (-1, 1):
        x = side * d.cover_screw_x
        ck.cut(cover, ck.zcyl(x, d.r_s, d.z_cart1 - 1.0, d.z_cover1 + 1.0, 1.4))
        ck.cut(cover, ck.cyl((x, d.r_s, d.z_cover1 + 0.01), (x, d.r_s, d.z_cover1 - 1.2), 2.6, 1.4))
    body = ck.add_base_body(comp, cover, "Sensor_Service_Cover_solid", "Sensor_Service_Cover")
    ctx.paint(body, "shell", ctx.SHELL)

    half_l = p.well_l / 2.0
    gasket = ck.rrect(-(half_l + 1.2), half_l + 1.2, d.well_y0 - 1.4, d.well_y1 + 1.4, d.z_pt, d.z_cart1,
                      p.well_corner_r + 1.2)
    ck.within(gasket, r_cover)
    ck.cut(gasket, ck.rrect(-(half_l + 0.1), half_l + 0.1, d.well_y0 - 0.1, d.well_y1 + 0.1,
                            d.z_pt - 1.0, d.z_cart1 + 1.0, p.well_corner_r))
    gasket_body = ck.add_base_body(comp, gasket, "Sensor_Cover_Gasket_solid", "Sensor_Cover_Gasket")
    ctx.paint(gasket_body, "seal", ctx.SEAL)


def build_hall(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("02_UPPER_SENSOR_ASSEMBLY/Optional_Hall_Sensor")
    sensor = ck.radial_box(ctx.HALL_ANGLE, d.conduit_r0 + 0.3, d.conduit_r1 - 0.3, 3.0,
                           d.z_port1 - 3.0, d.z_port1 - 0.2, t_offset=-1.2)
    body = ck.add_base_body(comp, sensor, "Hall_Sensor_solid", "Hall_Sensor_SOT23_Reference")
    ctx.paint(body, "membrane", ctx.DARK)


def optical_field(ctx, angle_deg, full_angle_deg, length):
    """Transient cone for a field of view, clipped to the inside of the chamber."""
    d = ctx.d
    origin, axis, _x_dir, _u_dir = sensor_frame(d, angle_deg)
    radius = length * math.tan(math.radians(full_angle_deg / 2.0))
    cone = ck.cyl(origin, along(origin, axis, length), 0.05, radius)
    clip = ck.zcyl(0, 0, d.z_floor, d.z_sensor + 5.0, d.r_i)
    return ck.common(cone, clip)


def build(ctx):
    build_collar(ctx)
    build_cartridges(ctx)
    build_sensor_reference(ctx)
    build_window_seal(ctx)
    build_service_cover(ctx)
    build_hall(ctx)
