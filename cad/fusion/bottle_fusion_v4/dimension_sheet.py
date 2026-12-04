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

    dim_v(-56, 0, d.z_top, "overall %.1f" % d.total_height, -1)
    dim_v(52, 0, d.z_shoulder, "base %.0f" % p.base_height)
    dim_v(52, d.z_lc0, d.z_lc1, "lock collar %.1f" % p.lock_collar_height)
    dim_v(76, 0, d.z_land, "dry module %.0f" % d.z_land)
    dim_v(52, d.z_floor, d.z_fill, "water column %.1f\n= %.0f ml" % (d.fill_height, p.capacity_ml))
    dim_v(52, d.z_fill, d.z_sensor, "optical clearance %.0f" % p.optical_clearance)
    dim_v(76, d.z_cb, d.z_rim, "sensor collar %.0f" % p.upper_collar_height)
    dim_v(52, d.z_sh, d.z_top, "lid %.1f" % d.lid_height)
    dim_h(122, -d.r_i, d.r_i, "bore %.0f" % p.chamber_id)
    dim_h(102, -d.r_ch, d.r_ch, "body %.0f" % (2 * d.r_ch))
    dim_h(d.z_top + 4, -d.r_o, d.r_o, "bands %.0f" % p.band_od)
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
    ax.set_ylim(-8, d.z_top + 14)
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
    return out


if __name__ == "__main__":
    print(main())
