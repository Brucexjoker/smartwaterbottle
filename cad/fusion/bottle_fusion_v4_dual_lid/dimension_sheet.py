"""Draw out/drawings/v4_dimension_sheet.png from design_parameters.json.

Run with ordinary Python (needs matplotlib), not inside Fusion:

    python dimension_sheet.py

This is a schematic drawn from the parameter set, for quick reference.  It is
not a Fusion drawing-workspace sheet and not a substitute for one.
"""
import math
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon, Rectangle

HERE = os.path.dirname(os.path.realpath(__file__))
sys.path.insert(0, os.path.join(HERE, "modules"))
import parameters  # noqa: E402

RED = "#b00020"


def draw_section(ax, d):
    p = d.p
    shell, wet, seal, dark = "#5b6270", "#cfdbe3", "#e0562a", "#3a3f49"

    def block(y0, y1, z0, z1, colour, edge="#222"):
        ax.add_patch(Rectangle((y0, z0), y1 - y0, z1 - z0, facecolor=colour, edgecolor=edge, linewidth=0.8))

    for side in (-1, 1):
        block(side * d.r_i, side * d.r_ch, d.z_floor, d.z_cb, wet)
        block(side * d.r_i, side * d.r_o, d.z_cb, d.z_sh, shell)
        block(side * d.r_i, side * d.lid_root, d.z_sh, d.z_rim, shell)
        block(side * d.lid_f_minor, side * d.r_o, d.z_sh, d.z_top, dark)
        block(side * d.r_base_in, side * d.r_o, 0, d.z_shoulder, shell)
        block(side * d.r_neck_in, side * d.r_neck_out, d.z_shoulder, d.z_land, shell)
        block(side * d.lock_f_minor, side * d.r_o, d.z_lc0, d.z_lc1, "#7d8796")
        block(side * d.r_skirt_in, side * d.lock_root, d.z_skirt0, d.z_step, wet)
        block(side * (d.r_stop_rim + 0.1), side * (d.r_neck_out - 0.2), d.z_neck_seat, d.z_land, seal, seal)
    block(-d.r_ch, d.r_ch, d.z_pocket, d.z_floor, wet)
    block(-d.r_o, d.r_o, d.z_lid_under, d.z_top, dark)
    block(-d.r_carrier, d.r_carrier, d.z_plate0, d.z_plate1, "#d6d6d0")
    block(d.pod_y0, d.r_i, d.z_pb, d.z_pt, shell)
    block(d.r_ch, d.r_o, d.z_step, d.z_cb, "#8a93a1")
    block(d.conduit_r0, d.conduit_r1, d.z_tunnel0, d.z_port1, "#f58c1e", "#f58c1e")
    block(d.batt_y0, d.batt_y1, d.batt_z0, d.batt_z1, "#4c62aa")
    block(d.y_flat, d.y_pad, d.z_ui0, d.z_ui1, "#2a2d33")
    ax.add_patch(Rectangle((-d.r_i, d.z_floor), 2 * d.r_i, d.fill_height, facecolor="#2878e6", alpha=0.18, edgecolor="none"))
    ax.plot([-d.r_i, d.r_i], [d.z_fill, d.z_fill], color="#2878e6", linewidth=1.2)

    tilt = math.radians(p.tof_angle)
    half = math.radians(p.tof_fov_full / 2)
    apex = (d.r_s, d.z_sensor)
    depth = d.z_sensor - d.z_floor
    cone = [apex, (apex[0] - depth * math.tan(tilt + half), d.z_floor), (apex[0] - depth * math.tan(tilt - half), d.z_floor)]
    ax.add_patch(Polygon(cone, closed=True, facecolor="#f5d020", alpha=0.3, edgecolor="#b89b00", linewidth=0.8))
    ax.plot([apex[0], apex[0] - depth * math.tan(tilt)], [apex[1], d.z_floor], color="#b89b00", linestyle="--", linewidth=1)
    ax.plot(*apex, marker="s", color="#108040", markersize=6)

    def dim_v(y, z0, z1, label, side=1):
        ax.annotate("", xy=(y, z0), xytext=(y, z1), arrowprops={"arrowstyle": "<->", "color": RED, "linewidth": 0.9})
        ax.text(y + side * 2, (z0 + z1) / 2, label, color=RED, fontsize=8.5, va="center", ha="left" if side > 0 else "right")

    def dim_h(z, y0, y1, label):
        ax.annotate("", xy=(y0, z), xytext=(y1, z), arrowprops={"arrowstyle": "<->", "color": RED, "linewidth": 0.9})
        ax.text((y0 + y1) / 2, z + 2.5, label, color=RED, fontsize=8.5, ha="center")

    dim_v(-56, 0, d.total_height, "overall %.1f" % d.total_height, -1)
    dim_v(52, 0, d.z_shoulder, "base %.0f" % p.base_height)
    dim_v(52, d.z_lc0, d.z_lc1, "lock collar %.1f" % p.lock_collar_height)
    dim_v(76, 0, d.z_land, "dry module %.0f" % d.z_land)
    dim_v(52, d.z_floor, d.z_fill, "water column %.1f\n= %.0f ml" % (d.fill_height, p.capacity_ml))
    dim_v(52, d.z_fill, d.z_sensor, "optical clearance %.0f" % p.optical_clearance)
    dim_v(76, d.z_cb, d.z_rim, "sensor collar %.0f" % p.upper_collar_height)
    dim_v(52, d.z_sh, d.z_top, "main lid %.1f" % d.lid_height)
    block(d.cap_front_y, d.hinge_y, d.z_cap0, d.z_cap1, "#8892a4")
    block(d.spout_y - p.spout_outer_diameter / 2, d.spout_y + p.spout_outer_diameter / 2, d.z_top, d.z_spout_top, shell)
    dim_h(122, -d.r_i, d.r_i, "bore %.0f" % p.chamber_id)
    dim_h(102, -d.r_ch, d.r_ch, "body %.0f" % (2 * d.r_ch))
    dim_h(d.total_height + 4, -d.r_o, d.r_o, "bands %.0f" % p.band_od)
    dim_h(d.z_pb - 9, d.r_s, d.r_i, "%.1f" % (d.r_i - d.r_s))
    notes = [
        ("VL53L0X, %.0f deg inward\n(cartridges 0-20 deg)" % p.tof_angle, (d.r_s, d.z_sensor), (-34, d.z_sensor - 22)),
        ("25 deg nominal field", (2, 150), (-36, 176)),
        ("dry wiring channel\n(rear spine, removable cover)", (d.conduit_r0 + 1, 140), (-2, 76)),
        ("permanent chamber floor", (0, d.z_floor - 1.5), (-38, 60)),
        ("base seal (hard stop)", (-d.r_neck_out + 1, d.z_land - 0.5), (-100, 50)),
        ("OLED + 3 buttons (front)", (d.y_flat, 16), (-100, 24)),
        ("LiPo cell", (-10, 8), (-100, 9)),
        ("maximum fill line", (-30, d.z_fill), (-38, d.z_fill + 6)),
    ]
    for label, xy, xytext in notes:
        ax.annotate(label, xy=xy, xytext=xytext, fontsize=8.5, arrowprops={"arrowstyle": "-", "color": "#444", "linewidth": 0.7})
    ax.set_xlim(-108, 116)
    ax.set_ylim(-8, d.total_height + 14)
    ax.set_aspect("equal")
    ax.set_title("Longitudinal section at X = 0 (front on the left, rear on the right)", fontsize=11)
    ax.set_xlabel("Y (mm)")
    ax.set_ylabel("Z (mm)")
    ax.grid(True, linewidth=0.3, alpha=0.5)


def draw_plan(ax, d):
    p = d.p
    ax.add_patch(Circle((0, 0), d.r_o, facecolor="#eef0f2", edgecolor="#222", linewidth=1.2))
    ax.add_patch(Circle((0, 0), d.r_base_in, facecolor="white", edgecolor="#555", linewidth=0.8))
    ax.add_patch(Circle((0, 0), d.r_neck_in, facecolor="none", edgecolor="#999", linestyle="--", linewidth=0.8))

    def item(x0, x1, y0, y1, colour, label):
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor=colour, edgecolor="#222", linewidth=0.8, alpha=0.9))
        ax.text((x0 + x1) / 2, (y0 + y1) / 2, label, fontsize=8, ha="center", va="center")

    item(d.batt_x0, d.batt_x1, d.batt_y0, d.batt_y1, "#9fb0e0",
         "LiPo\n%.0f x %.0f x %.0f\n(driver PCB above)" % (p.batt_w, p.batt_l, p.batt_t))
    item(d.esp_x0, d.esp_x1, -p.esp_w / 2, p.esp_w / 2, "#7fc79a", "ESP32-S3\nSuper Mini")
    item(p.usb_face_r - p.usb_shell_l, p.usb_face_r, -p.usb_shell_w / 2, p.usb_shell_w / 2, "#c8c8cc", "USB")
    x0 = p.oled_pcb_offset_x - p.oled_pcb_l / 2
    item(x0, x0 + p.oled_pcb_l, d.y_glass, d.y_oled_back, "#222", "")
    ax.text(0, d.y_oled_back + 2.4, "OLED 0.91 inch", fontsize=8, ha="center")
    for name, x in zip(("UP", "DOWN", "OK"), d.button_x):
        item(x - p.button_w / 2, x + p.button_w / 2, d.y_flat - 0.8, d.y_flat + 0.6, "#f0c040", "")
        ax.text(x, d.y_flat - 4.2, name, fontsize=8, ha="center")
    item(-12.5, 12.5, 29.8, 37.3, "#e9e3c8", "connectors 7p + 3p")
    for angle, radius, size, label, dy in ((p.buzzer_angle, d.r_base_in - 0.8 - p.buzzer_h / 2, 6.0, "buzzer", 9.0),
                                           (p.motor_angle, d.r_base_in - 2.0, 5.0, "motor", -8.5)):
        cx, cy = radius * math.cos(math.radians(angle)), radius * math.sin(math.radians(angle))
        ax.add_patch(Circle((cx, cy), size, facecolor="#d9a0c8", edgecolor="#222", linewidth=0.8))
        ax.text(cx + 3, cy + dy, label, fontsize=8, ha="center")
    for angle in parameters.SCREW_ANGLES:
        cx, cy = p.screw_circle_r * math.cos(math.radians(angle)), p.screw_circle_r * math.sin(math.radians(angle))
        ax.add_patch(Circle((cx, cy), 1.6, facecolor="#444", edgecolor="none"))
    ax.add_patch(Circle((d.probe_x, d.probe_y), 3.0, facecolor="#b0b0b0", edgecolor="#222", linewidth=0.8))
    ax.text(d.probe_x + 12, d.probe_y + 3, "DS18B20\n(on chamber)", fontsize=7.5, ha="center")
    ax.annotate("", xy=(d.r_o + 1, 0), xytext=(d.r_o + 14, 0), arrowprops={"arrowstyle": "->", "color": RED})
    ax.text(d.r_o + 15, 0, "USB plug\n(right, 90 deg)", fontsize=8.5, color=RED, va="center")
    ax.text(0, -d.r_o - 8, "FRONT (0 deg): display above UP / DOWN / OK", fontsize=9.5, ha="center", color=RED)
    ax.text(0, d.r_o + 5, "REAR (180 deg): wiring spine, service connectors", fontsize=9.5, ha="center", color=RED)
    ax.text(-d.r_o - 4, 0, "LEFT\n(270 deg)", fontsize=9, ha="right", va="center", color=RED)
    ax.set_xlim(-78, 92)
    ax.set_ylim(-64, 60)
    ax.set_aspect("equal")
    ax.set_title("Base electronics layout from above (bore %.1f; neck opening %.1f dashed; dots = carrier screws)"
                 % (2 * d.r_base_in, 2 * d.r_neck_in), fontsize=10.5)
    ax.set_xlabel("X (mm)")
    ax.set_ylabel("Y (mm)")
    ax.grid(True, linewidth=0.3, alpha=0.5)


def draw_lid_side(ax, d):
    """Dual lid: section at X = 0, closed, with the open position outlined."""
    p = d.p
    dark, shell, accent, seal = "#3a3f49", "#5b6270", "#8892a4", "#e0562a"

    def block(y0, y1, z0, z1, colour, **kwargs):
        ax.add_patch(Rectangle((y0, z0), y1 - y0, z1 - z0, facecolor=colour, edgecolor="#222", linewidth=0.8, **kwargs))

    ri, ro = p.spout_inner_diameter / 2, p.spout_outer_diameter / 2
    for side in (-1, 1):
        block(side * d.lid_f_minor, side * d.r_o, d.z_sh, d.z_lid_under, dark)
        block(side * d.r_i, side * d.lid_root, d.z_sh, d.z_rim, shell)
    block(-d.r_o, d.spout_y - ri, d.z_lid_under, d.z_top, dark)
    block(d.spout_y + ri, d.r_o, d.z_lid_under, d.z_top, dark)
    for y0, y1 in ((d.spout_y - ro, d.spout_y - ri), (d.spout_y + ri, d.spout_y + ro)):
        block(y0, y1, d.z_top, d.z_spout_top, shell)
    block(d.spout_y - ro + 0.3, d.spout_y + ro - 0.3, d.z_spout_top, d.z_cap0, seal)
    rear = d.hinge_y - p.hinge_knuckle_radius - 0.4
    block(d.cap_front_y, rear, d.z_cap0, d.z_cap1, accent)
    block(d.cap_front_y - p.thumb_tab_projection, d.cap_front_y, d.z_cap1 - 2.0, d.z_cap1, accent)
    block(d.cap_front_y, d.cap_front_y + p.latch_arm_thickness, d.z_top + 0.25, d.z_cap0, accent)
    ax.add_patch(Circle((d.hinge_y, d.hinge_z), p.hinge_knuckle_radius, facecolor=accent, edgecolor="#222", linewidth=0.8))
    ax.add_patch(Circle((d.hinge_y, d.hinge_z), p.hinge_pin_diameter / 2, facecolor="#c8c8cc", edgecolor="#222", linewidth=0.8))
    block(d.pod_y0, d.r_i, d.z_pb, d.z_pt, shell)
    ax.text((d.pod_y0 + d.r_i) / 2, (d.z_pb + d.z_pt) / 2, "ToF pod\n(fixed)", fontsize=8, ha="center", va="center", color="white")
    theta = math.radians(p.flip_lid_open_angle)
    corners = [(d.cap_front_y, d.z_cap0), (rear, d.z_cap0), (rear, d.z_cap1), (d.cap_front_y, d.z_cap1)]
    turned = []
    for y, z in corners:
        dy, dz = y - d.hinge_y, z - d.hinge_z
        turned.append((d.hinge_y + dy * math.cos(theta) + dz * math.sin(theta), d.hinge_z - dy * math.sin(theta) + dz * math.cos(theta)))
    ax.add_patch(Polygon(turned, closed=True, facecolor="none", edgecolor=RED, linestyle="--", linewidth=1.1))
    ax.text(turned[0][0] + 2, turned[0][1] + 1, "open %.0f deg (stop)" % p.flip_lid_open_angle, color=RED, fontsize=8.5)

    def dim_v(y, z0, z1, label, side=1):
        ax.annotate("", xy=(y, z0), xytext=(y, z1), arrowprops={"arrowstyle": "<->", "color": RED, "linewidth": 0.9})
        ax.text(y + side * 1.5, (z0 + z1) / 2, label, color=RED, fontsize=8.5, va="center", ha="left" if side > 0 else "right")

    def dim_h(z, y0, y1, label):
        ax.annotate("", xy=(y0, z), xytext=(y1, z), arrowprops={"arrowstyle": "<->", "color": RED, "linewidth": 0.9})
        ax.text((y0 + y1) / 2, z + 1.2, label, color=RED, fontsize=8.5, ha="center")

    dim_v(-58, d.z_sh, d.z_top, "main lid %.1f" % d.lid_height, -1)
    dim_v(-66, d.z_sh, d.z_cap1, "lid assembly %.1f" % d.lid_assembly_height, -1)
    dim_v(52, d.z_top, d.z_spout_top, "spout %.0f" % p.spout_height)
    dim_v(52, d.z_cap0, d.z_cap1, "cap %.1f" % p.flip_lid_thickness)
    dim_h(d.z_cap1 + 3.5, d.cap_front_y, d.hinge_y, "flip lid length %.0f" % p.flip_lid_length)
    dim_h(d.z_cap1 + 8.5, d.cap_front_y - p.thumb_tab_projection, d.cap_front_y, "tab %.0f" % p.thumb_tab_projection)
    dim_h(d.z_top - 8.5, d.spout_y - ri, d.spout_y + ri, "bore %.0f" % p.spout_inner_diameter)
    dim_h(d.z_sh - 6, d.spout_y - ro, d.spout_y + ro, "spout OD %.0f" % p.spout_outer_diameter)
    ax.annotate("hinge pin dia %.1f" % p.hinge_pin_diameter, xy=(d.hinge_y, d.hinge_z), xytext=(12, d.hinge_z + 12), fontsize=8.5,
                arrowprops={"arrowstyle": "-", "color": "#444", "linewidth": 0.7})
    ax.annotate("snap latch, %.1f mm engagement" % p.latch_engagement, xy=(d.cap_front_y + 1, d.z_top + 1), xytext=(-74, d.z_top - 14),
                fontsize=8.5, arrowprops={"arrowstyle": "-", "color": "#444", "linewidth": 0.7})
    ax.annotate("flip-top seal + plug", xy=(d.spout_y, d.z_spout_top + 0.5), xytext=(-30, d.z_cap1 + 16), fontsize=8.5,
                arrowprops={"arrowstyle": "-", "color": "#444", "linewidth": 0.7})
    ax.set_xlim(-80, 72)
    ax.set_ylim(d.z_pb - 14, d.z_cap1 + 48)
    ax.set_aspect("equal")
    ax.set_title("Dual lid, section at X = 0 (front / spout on the left, hinge side and ToF pod on the right)", fontsize=10.5)
    ax.set_xlabel("Y (mm)")
    ax.set_ylabel("Z (mm)")
    ax.grid(True, linewidth=0.3, alpha=0.5)


def draw_eyelet(ax, d):
    """Lanyard eyelet in its own frame: radial to the right, tangential up."""
    p = d.p
    half_w = p.lanyard_eyelet_width / 2
    proj = p.lanyard_eyelet_projection
    hole_r = p.lanyard_hole_height / 2
    hole_x = proj - p.lanyard_bar_width - hole_r
    half_len = p.lanyard_hole_width / 2 - hole_r
    ax.add_patch(Rectangle((-6, -14), 6, 28, facecolor="#3a3f49", edgecolor="#222"))
    ax.text(-3, 0, "lid wall", rotation=90, color="white", fontsize=8.5, ha="center", va="center")
    ax.add_patch(Rectangle((0, -half_w), proj, 2 * half_w, facecolor="#8892a4", edgecolor="#222", linewidth=1.0))
    ax.add_patch(Rectangle((hole_x - hole_r, -half_len), 2 * hole_r, 2 * half_len, facecolor="white", edgecolor="#222", linewidth=1.0))
    for y in (-half_len, half_len):
        ax.add_patch(Circle((hole_x, y), hole_r, facecolor="white", edgecolor="#222", linewidth=1.0))
    ax.add_patch(Rectangle((hole_x - hole_r + 0.05, -half_len), 2 * hole_r - 0.1, 2 * half_len, facecolor="white", edgecolor="none"))

    def dim(p0, p1, label, offset=(0, 0), **kwargs):
        ax.annotate("", xy=p0, xytext=p1, arrowprops={"arrowstyle": "<->", "color": RED, "linewidth": 0.9})
        ax.text((p0[0] + p1[0]) / 2 + offset[0], (p0[1] + p1[1]) / 2 + offset[1], label, color=RED, fontsize=9, ha="center", va="center", **kwargs)

    dim((0, half_w + 2.0), (proj, half_w + 2.0), "projection %.0f" % proj, (0, 1.2))
    dim((proj + 2.0, -half_w), (proj + 2.0, half_w), "width %.0f" % p.lanyard_eyelet_width, (1.4, 0), rotation=90)
    dim((hole_x, -p.lanyard_hole_width / 2), (hole_x, p.lanyard_hole_width / 2), "%.0f" % p.lanyard_hole_width, (-1.0, 0), rotation=90)
    dim((hole_x - hole_r, -half_w - 2.0), (hole_x + hole_r, -half_w - 2.0), "%.0f" % p.lanyard_hole_height, (0, -1.3))
    dim((hole_x + hole_r, -half_w - 5.0), (proj, -half_w - 5.0), "bar %.0f" % p.lanyard_bar_width, (0, -1.3))
    dim((0, -half_w - 8.0), (hole_x - hole_r, -half_w - 8.0), "land %.0f" % (hole_x - hole_r), (0, -1.3))
    notes = ("thickness %.1f (vertical)\nroot fillet R%.1f above and below\nopening ends full radius R%.1f\n"
             "break external edges R%.1f after printing\nposition: %.0f deg on the lid (0 = spout, 180 = hinge)"
             % (p.lanyard_eyelet_thickness, p.lanyard_root_fillet, hole_r, p.lanyard_edge_fillet, p.lanyard_angular_position))
    ax.text(proj + 6, 0, notes, fontsize=9, va="center")
    ax.set_xlim(-8, proj + 42)
    ax.set_ylim(-half_w - 11, half_w + 6)
    ax.set_aspect("equal")
    ax.set_title("Integrated lanyard eyelet, plan view (radial to the right)", fontsize=10.5)
    ax.set_xlabel("radial (mm)")
    ax.set_ylabel("tangential (mm)")
    ax.grid(True, linewidth=0.3, alpha=0.5)


def lid_sheet(d):
    figure, (side, eyelet) = plt.subplots(1, 2, figsize=(18, 9.5), gridspec_kw={"width_ratios": [1.35, 1.0]})
    draw_lid_side(side, d)
    draw_eyelet(eyelet, d)
    figure.suptitle("Smart Water Bottle V4 dual lid - dimension sheet drawn from design_parameters.json "
                    "(schematic, not a Fusion drawing-workspace sheet)", fontsize=12)
    figure.tight_layout(rect=(0, 0, 1, 0.96))
    out = os.path.join(HERE, "out", "drawings", "v4_dual_lid_dimension_sheet.png")
    figure.savefig(out, dpi=110)
    plt.close(figure)
    return out


def main():
    d = parameters.derive(parameters.load(os.path.join(HERE, "design_parameters.json")))
    figure, (section, plan) = plt.subplots(1, 2, figsize=(18, 12.5), gridspec_kw={"width_ratios": [1.0, 1.05]})
    draw_section(section, d)
    draw_plan(plan, d)
    figure.suptitle("Smart Water Bottle V4 - dimension sheet drawn from design_parameters.json "
                    "(schematic, not a Fusion drawing-workspace sheet)", fontsize=12)
    figure.tight_layout(rect=(0, 0, 1, 0.97))
    out = os.path.join(HERE, "out", "drawings", "v4_dimension_sheet.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    figure.savefig(out, dpi=110)
    plt.close(figure)
    return out, lid_sheet(d)


if __name__ == "__main__":
    print(main())
