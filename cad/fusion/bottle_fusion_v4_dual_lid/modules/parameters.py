"""Design parameters for the Smart Water Bottle V4.

All lengths are millimetres and all angles are degrees.  This module is pure
Python (no Fusion imports) so the same numbers drive the CAD build, the optical
analysis and the generated documentation.

Workflow: edit ``design_parameters.json`` (or the PARAMETERS table below) and
re-run ``bottle_fusion_v4.py``.  Every parameter is also published as a Fusion
user parameter (prefix ``swb_``) for reference inside the design.

Coordinate system (assembled position): Z up, Z = 0 on the table.
Front (OLED + buttons) = -Y, right (USB-C) = +X, rear (ToF pod, wiring conduit,
service connectors) = +Y, left (buzzer, vibration motor) = -X.
"""
import json
import math
import os

# (name, value, unit, group, comment)
PARAMETERS = [
    # ---------------------------------------------------------------- envelope
    ("capacity_ml", 850.0, "", "envelope", "Nominal usable water capacity (ml) at the maximum fill line"),
    ("chamber_id", 82.0, "mm", "envelope", "Internal water chamber diameter"),
    ("chamber_wall", 4.5, "mm", "envelope", "Main chamber wall thickness"),
    ("band_od", 94.0, "mm", "envelope", "Outside diameter of the lid, upper collar, lock collar and base"),
    ("optical_clearance", 40.0, "mm", "envelope", "Sensor emitting face to maximum fill line"),
    ("floor_thickness", 3.5, "mm", "envelope", "Permanent chamber floor thickness (centre)"),
    ("floor_ring_height", 8.0, "mm", "envelope", "Height of the floor ring that carries the wire tunnel"),
    ("floor_fillet_r", 6.0, "mm", "envelope", "Internal floor-to-wall fillet radius (cleanability)"),
    ("fill_bead", 0.4, "mm", "envelope", "Radial height of the internal maximum-fill bead"),
    # ------------------------------------------------------------ base / collar
    ("base_height", 30.0, "mm", "base", "Visible height of the non-rotating base enclosure"),
    ("base_wall", 2.4, "mm", "base", "Base enclosure wall thickness"),
    ("base_roof", 2.4, "mm", "base", "Base enclosure shoulder (roof) thickness"),
    ("base_bottom_fillet", 1.5, "mm", "base", "Outside bottom edge radius"),
    ("lock_collar_height", 12.6, "mm", "base", "Height of the rotating locking collar"),
    ("lock_collar_gap", 0.4, "mm", "base", "Running gap between base shoulder and collar"),
    ("lock_lip_height", 2.2, "mm", "base", "Collar inward lip thickness (bears on the retaining ring)"),
    ("neck_od", 83.2, "mm", "base", "Base neck outside diameter (inside the collar)"),
    ("neck_wall", 3.0, "mm", "base", "Base neck wall thickness"),
    ("neck_height", 10.0, "mm", "base", "Base neck height above the shoulder (to the stop rim)"),
    ("ring_section", 1.8, "mm", "base", "Retaining ring axial thickness"),
    ("ring_radial", 2.6, "mm", "base", "Retaining ring radial width"),
    ("ring_groove_depth", 1.1, "mm", "base", "Retaining ring groove depth in the neck"),
    ("key_width", 6.0, "mm", "base", "Anti-rotation key width"),
    ("key_radial", 2.4, "mm", "base", "Anti-rotation key radial thickness"),
    ("key_height", 5.5, "mm", "base", "Anti-rotation key engagement height"),
    ("key_clearance", 0.2, "mm", "base", "Clearance per side between key and slot ribs"),
    # ------------------------------------------------------------------ threads
    ("thread_pitch", 3.0, "mm", "threads", "Thread pitch (lid and lock collar), single start"),
    ("thread_depth", 1.0, "mm", "threads", "Thread radial depth"),
    ("thread_crest", 0.6, "mm", "threads", "Thread crest flat width (45 degree flanks, support-free)"),
    ("thread_clearance", 0.35, "mm", "threads", "Radial and flank clearance between printed threads"),
    ("lock_thread_root_r", 43.6, "mm", "threads", "Chamber skirt male thread root radius"),
    ("lid_thread_root_r", 43.0, "mm", "threads", "Collar neck male thread root radius"),
    # ---------------------------------------------------------- upper collar/lid
    ("upper_collar_height", 34.0, "mm", "upper", "Stationary sensor collar height (incl. lid neck)"),
    ("collar_lap", 8.0, "mm", "upper", "Bonded lap joint length collar-to-chamber"),
    ("lid_neck_height", 9.0, "mm", "upper", "Threaded neck height under the lid"),
    ("lid_top_thickness", 3.2, "mm", "upper", "Lid top plate thickness"),
    # ----------------------------------------------------------------- dual lid
    ("spout_inner_diameter", 20.0, "mm", "dual_lid", "Drinking spout bore"),
    ("spout_outer_diameter", 26.0, "mm", "dual_lid", "Drinking spout outside diameter"),
    ("spout_height", 7.0, "mm", "dual_lid", "Spout height above the main lid top"),
    ("spout_offset", 26.0, "mm", "dual_lid", "Spout centre distance from the lid axis (towards the front)"),
    ("flip_lid_width", 32.0, "mm", "dual_lid", "Flip-top cap width"),
    ("flip_lid_length", 44.0, "mm", "dual_lid", "Flip-top cap length, hinge axis to front edge"),
    ("flip_lid_thickness", 3.5, "mm", "dual_lid", "Flip-top cap thickness"),
    ("flip_lid_open_angle", 120.0, "deg", "dual_lid", "Opening angle at the mechanical stop"),
    ("hinge_pin_diameter", 2.5, "mm", "dual_lid", "Hinge pin diameter (stainless or PEEK)"),
    ("hinge_clearance", 0.3, "mm", "dual_lid", "Hinge clearance: axial per side and on the knuckle bore diameter"),
    ("hinge_knuckle_width", 14.0, "mm", "dual_lid", "Flip-lid centre knuckle width"),
    ("hinge_knuckle_radius", 3.2, "mm", "dual_lid", "Knuckle outside radius"),
    ("hinge_support_width", 6.0, "mm", "dual_lid", "Width of each main-lid hinge support"),
    ("latch_engagement", 0.6, "mm", "dual_lid", "Snap latch overlap"),
    ("latch_arm_thickness", 1.0, "mm", "dual_lid", "Snap latch arm thickness"),
    ("thumb_tab_projection", 4.0, "mm", "dual_lid", "Thumb tab projection beyond the cap front"),
    ("spout_gasket_thickness", 1.5, "mm", "seals", "Flip-top seal free thickness"),
    ("spout_gasket_compressed", 1.1, "mm", "seals", "Flip-top seal thickness when latched"),
    ("vent_diameter", 1.5, "mm", "dual_lid", "Optional air vent bore"),
    ("lanyard_hole_width", 8.0, "mm", "dual_lid", "Lanyard opening length (tangential)"),
    ("lanyard_hole_height", 4.0, "mm", "dual_lid", "Lanyard opening width (radial)"),
    ("lanyard_eyelet_thickness", 4.5, "mm", "dual_lid", "Eyelet lug thickness (vertical)"),
    ("lanyard_eyelet_width", 14.0, "mm", "dual_lid", "Eyelet external width (tangential)"),
    ("lanyard_eyelet_projection", 10.0, "mm", "dual_lid", "Eyelet external projection from the lid wall"),
    ("lanyard_bar_width", 4.0, "mm", "dual_lid", "Width of the eyelet outer bar the lanyard bears on"),
    ("lanyard_root_fillet", 2.5, "mm", "dual_lid", "Root fillet radius, eyelet to lid wall (above and below)"),
    ("lanyard_edge_fillet", 1.2, "mm", "dual_lid", "External edge radius to apply when finishing (not modelled)"),
    ("lanyard_angular_position", 225.0, "deg", "dual_lid", "Eyelet position on the lid: 0 = spout, 180 = hinge"),
    ("lid_top_fillet", 2.5, "mm", "upper", "Lid top outside edge radius"),
    ("lid_gasket_thickness", 1.5, "mm", "seals", "Lid gasket free thickness"),
    ("lid_gasket_compressed", 1.1, "mm", "seals", "Lid gasket thickness at the hard stop"),
    # ------------------------------------------------------------------ ToF pod
    ("tof_angle", 10.0, "deg", "tof", "Active cartridge inclination, inward from vertical"),
    ("tof_radial_offset", 30.5, "mm", "tof", "Sensor optical centre distance from the bottle axis"),
    ("tof_fov_full", 25.0, "deg", "tof", "Nominal VL53L0X full field of view (datasheet)"),
    ("tof_exclusion_full", 35.0, "deg", "tof", "ST cover-window exclusion cone, full angle"),
    ("tof_pcb_l", 25.0, "mm", "tof", "VL53L0X breakout length - PLACEHOLDER, measure the real board"),
    ("tof_pcb_w", 10.7, "mm", "tof", "VL53L0X breakout width - PLACEHOLDER, measure the real board"),
    ("tof_pcb_t", 1.6, "mm", "tof", "VL53L0X breakout PCB thickness - PLACEHOLDER"),
    ("tof_pkg_l", 4.4, "mm", "tof", "VL53L0X package length (ST datasheet)"),
    ("tof_pkg_w", 2.4, "mm", "tof", "VL53L0X package width (ST datasheet)"),
    ("tof_pkg_h", 1.0, "mm", "tof", "VL53L0X package height (ST datasheet)"),
    ("window_l", 9.5, "mm", "tof", "Optical window length"),
    ("window_w", 6.5, "mm", "tof", "Optical window width"),
    ("window_t", 1.0, "mm", "tof", "Optical window thickness (clear PMMA, >90 % at 940 nm)"),
    ("window_air_gap", 0.4, "mm", "tof", "Air gap sensor face to window (ST: 0.5 mm max)"),
    ("well_l", 28.0, "mm", "tof", "Cartridge well tangential length"),
    ("well_w", 14.0, "mm", "tof", "Cartridge well radial width"),
    ("well_corner_r", 2.1, "mm", "tof", "Cartridge well corner radius"),
    ("pod_floor", 1.5, "mm", "tof", "Pod floor thickness under the cartridge"),
    ("pod_wall", 2.0, "mm", "tof", "Pod wall thickness on the mouth side"),
    ("cartridge_fit", 0.2, "mm", "tof", "Clearance per side cartridge-to-well"),
    ("window_seal_thickness", 1.0, "mm", "seals", "Cartridge (window) gasket free thickness"),
    ("window_seal_compressed", 0.75, "mm", "seals", "Cartridge gasket thickness at the hard stop"),
    ("cover_thickness", 2.0, "mm", "tof", "Sensor service cover thickness"),
    ("cover_gasket", 0.6, "mm", "seals", "Service cover gasket compressed thickness"),
    # ------------------------------------------------------------ wiring conduit
    ("conduit_w", 7.0, "mm", "wiring", "Dry wiring channel width"),
    ("conduit_d", 1.8, "mm", "wiring", "Dry wiring channel depth"),
    ("conduit_floor_r", 44.2, "mm", "wiring", "Radius of the channel floor (leaves 3.2 mm of wet wall)"),
    ("conduit_cover_w", 10.0, "mm", "wiring", "Removable conduit cover width"),
    ("spine_w", 14.0, "mm", "wiring", "Rear spine width that houses the channel"),
    # -------------------------------------------------------------------- seals
    ("base_seal_thickness", 1.5, "mm", "seals", "Base face gasket free thickness"),
    ("base_seal_compressed", 1.15, "mm", "seals", "Base gasket thickness at the hard stop"),
    ("carrier_oring_cs", 1.5, "mm", "seals", "Carrier radial O-ring cross-section"),
    ("probe_oring_cs", 2.0, "mm", "seals", "Temperature probe O-ring cross-section"),
    # --------------------------------------------------------------- OLED / UI
    ("ui_flat_y", 42.5, "mm", "ui", "Distance of the flattened UI face from the axis"),
    ("ui_wall", 3.5, "mm", "ui", "Wall thickness behind the UI flat"),
    ("oled_pcb_l", 38.0, "mm", "ui", "OLED PCB length - PLACEHOLDER, measure the real module"),
    ("oled_pcb_h", 12.0, "mm", "ui", "OLED PCB height - PLACEHOLDER"),
    ("oled_pcb_t", 1.2, "mm", "ui", "OLED PCB thickness - PLACEHOLDER"),
    ("oled_glass_l", 30.0, "mm", "ui", "OLED glass length - PLACEHOLDER"),
    ("oled_glass_h", 11.5, "mm", "ui", "OLED glass height - PLACEHOLDER"),
    ("oled_glass_t", 1.4, "mm", "ui", "OLED glass thickness - PLACEHOLDER"),
    ("oled_active_l", 22.4, "mm", "ui", "OLED active area length (panel datasheet 22.384)"),
    ("oled_active_h", 5.6, "mm", "ui", "OLED active area height (panel datasheet 5.584)"),
    ("oled_pcb_offset_x", 3.5, "mm", "ui", "PCB centre offset so the active area is centred"),
    ("oled_center_z", 20.5, "mm", "ui", "Height of the display centre above the table"),
    ("lens_l", 31.0, "mm", "ui", "Display window (lens) length"),
    ("lens_h", 10.0, "mm", "ui", "Display window (lens) height"),
    ("lens_t", 1.0, "mm", "ui", "Display window thickness"),
    ("lens_gasket_t", 0.25, "mm", "seals", "Display adhesive gasket thickness"),
    ("lens_opening_l", 25.0, "mm", "ui", "Through opening length behind the lens"),
    ("lens_opening_h", 7.6, "mm", "ui", "Through opening height behind the lens"),
    ("button_w", 9.0, "mm", "ui", "Button cap width"),
    ("button_h", 5.2, "mm", "ui", "Button cap height"),
    ("button_pitch", 12.5, "mm", "ui", "Button centre-to-centre spacing"),
    ("button_center_z", 10.0, "mm", "ui", "Height of the button row centre above the table"),
    ("button_travel", 0.45, "mm", "ui", "Travel stop (0.25 mm switch travel + 0.2 mm over-travel)"),
    ("button_proud", 0.6, "mm", "ui", "Cap height above the flat face"),
    ("membrane_t", 0.6, "mm", "ui", "Silicone button membrane thickness"),
    ("switch_size", 6.0, "mm", "ui", "Tactile switch body size (6 x 6)"),
    ("switch_body_h", 3.5, "mm", "ui", "Tactile switch body height"),
    ("switch_plunger_h", 0.8, "mm", "ui", "Tactile switch plunger height above the body"),
    # -------------------------------------------------------------- electronics
    ("esp_l", 23.5, "mm", "electronics", "ESP32-S3 Super Mini length - vendor value, measure"),
    ("esp_w", 18.0, "mm", "electronics", "ESP32-S3 Super Mini width - vendor value, measure"),
    ("esp_t", 1.6, "mm", "electronics", "ESP32-S3 Super Mini PCB thickness - PLACEHOLDER"),
    ("esp_pcb_z", 9.4, "mm", "electronics", "Underside height of the controller PCB"),
    ("usb_shell_w", 8.94, "mm", "electronics", "USB-C receptacle shell width"),
    ("usb_shell_h", 3.26, "mm", "electronics", "USB-C receptacle shell height"),
    ("usb_shell_l", 7.35, "mm", "electronics", "USB-C receptacle shell length"),
    ("usb_overhang", 1.2, "mm", "electronics", "Receptacle overhang beyond the PCB edge - PLACEHOLDER"),
    ("usb_face_r", 43.8, "mm", "electronics", "Radius of the receptacle front face"),
    ("usb_opening_w", 13.4, "mm", "electronics", "Wall opening width (12.35 mm max overmold + clearance)"),
    ("usb_opening_h", 7.4, "mm", "electronics", "Wall opening height (6.5 mm max overmold + clearance)"),
    ("batt_t", 10.0, "mm", "electronics", "LiPo thickness - 103450 reference, use the cell drawing"),
    ("batt_w", 34.0, "mm", "electronics", "LiPo width - 103450 reference"),
    ("batt_l", 52.0, "mm", "electronics", "LiPo length incl. protection PCB - 103450 reference"),
    ("batt_center_x", -10.0, "mm", "electronics", "Battery centre X"),
    ("batt_clearance", 0.6, "mm", "electronics", "Tray clearance per side around the cell"),
    ("batt_swell", 1.2, "mm", "electronics", "Free height above the cell for swelling"),
    ("buzzer_d", 12.0, "mm", "electronics", "Buzzer diameter - PLACEHOLDER"),
    ("buzzer_h", 8.5, "mm", "electronics", "Buzzer height - PLACEHOLDER"),
    ("buzzer_angle", 168.0, "deg", "electronics", "Buzzer azimuth (0 = +X, 90 = rear)"),
    ("buzzer_z", 18.0, "mm", "electronics", "Buzzer axis height"),
    ("motor_d", 10.0, "mm", "electronics", "Coin vibration motor diameter - PLACEHOLDER"),
    ("motor_t", 2.7, "mm", "electronics", "Coin vibration motor thickness - PLACEHOLDER"),
    ("motor_angle", 196.0, "deg", "electronics", "Motor azimuth"),
    ("motor_z", 13.0, "mm", "electronics", "Motor axis height"),
    ("driver_l", 30.0, "mm", "electronics", "Driver / future custom PCB length"),
    ("driver_w", 24.0, "mm", "electronics", "Driver / future custom PCB width"),
    ("driver_h", 7.0, "mm", "electronics", "Driver component height envelope"),
    ("probe_d", 6.0, "mm", "electronics", "DS18B20 probe diameter (typical 6 mm, measure)"),
    ("probe_l", 30.0, "mm", "electronics", "DS18B20 probe length (typical 30 mm, measure)"),
    ("probe_wet", 10.0, "mm", "electronics", "Probe length exposed to water"),
    ("probe_r", 27.0, "mm", "electronics", "Probe radial position"),
    ("probe_angle", 135.0, "deg", "electronics", "Probe azimuth"),
    # ------------------------------------------------------------------ carrier
    ("carrier_plate", 2.0, "mm", "carrier", "Carrier bottom plate thickness"),
    ("carrier_recess", 0.5, "mm", "carrier", "Plate recess above the standing ring"),
    ("carrier_rim_height", 6.0, "mm", "carrier", "Top of the carrier sealing rim"),
    ("carrier_fit", 0.25, "mm", "carrier", "Radial clearance carrier-to-enclosure bore"),
    ("screw_circle_r", 41.2, "mm", "carrier", "Carrier retaining screw circle radius (4 x M2.5)"),
    # ------------------------------------------------------------- manufacturing
    ("fit_clearance", 0.3, "mm", "manufacturing", "General FDM sliding-fit clearance"),
    ("bond_gap", 0.15, "mm", "manufacturing", "Adhesive gap in bonded lap joints"),
]

CARTRIDGE_ANGLES = [0, 5, 10, 15, 20]
SCREW_ANGLES = [45.0, 135.0, 225.0, 315.0]
KEY_ANGLES = [20.0, 160.0, 270.0]


class Params(dict):
    """Dictionary with attribute access."""

    def __getattr__(self, name):
        try:
            return self[name]
        except KeyError as error:
            raise AttributeError(name) from error

    def __setattr__(self, name, value):
        self[name] = value


def defaults():
    return Params({name: value for name, value, _unit, _group, _comment in PARAMETERS})


def load(json_path=None):
    """Return the parameter set, applying overrides from design_parameters.json."""
    values = defaults()
    if json_path and os.path.exists(json_path):
        with open(json_path, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        for name, entry in data.get("parameters", {}).items():
            if name in values:
                values[name] = float(entry["value"] if isinstance(entry, dict) else entry)
    return values


def save(values, json_path):
    """Write the parameter set (with units and comments) to JSON."""
    data = {
        "description": "Smart Water Bottle V4 design parameters. Lengths in mm, angles in degrees. "
                       "Edit a value and re-run bottle_fusion_v4.py to regenerate the model.",
        "parameters": {},
    }
    for name, _value, unit, group, comment in PARAMETERS:
        data["parameters"][name] = {"value": values[name], "unit": unit, "group": group, "comment": comment}
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2)


def fillet_ring_volume(radius, fillet):
    """Volume (mm^3) removed from a cylinder of the given radius by a floor fillet."""
    area = (1.0 - math.pi / 4.0) * fillet * fillet
    centroid_r = radius - 0.2234 * fillet
    return 2.0 * math.pi * centroid_r * area


def derive(p):
    """Compute every derived dimension and Z level from the parameter set."""
    d = Params()
    d.p = p
    d.r_i = p.chamber_id / 2.0
    d.r_ch = d.r_i + p.chamber_wall
    d.r_o = p.band_od / 2.0

    # ---- base enclosure, neck, retaining ring, lock collar ----
    d.z_shoulder = p.base_height
    d.r_base_in = d.r_o - p.base_wall
    d.z_roof = d.z_shoulder - p.base_roof
    d.r_neck_out = p.neck_od / 2.0
    d.r_neck_in = d.r_neck_out - p.neck_wall
    d.z_land = d.z_shoulder + p.neck_height            # chamber sealing land = neck stop rim
    d.z_neck_seat = d.z_land - p.base_seal_compressed   # gasket seat on the neck
    d.r_stop_rim = d.r_neck_in + 0.8                     # inner stop rim outer radius
    d.z_lc0 = d.z_shoulder + p.lock_collar_gap
    d.z_lc1 = d.z_lc0 + p.lock_collar_height
    d.z_lip_top = d.z_lc0 + p.lock_lip_height
    d.r_lip = d.r_neck_out + p.fit_clearance
    d.z_ring0 = d.z_lip_top
    d.z_ring1 = d.z_ring0 + p.ring_section
    d.r_ring_in = d.r_neck_out - p.ring_groove_depth + 0.1
    d.r_ring_out = d.r_ring_in + p.ring_radial
    d.r_groove = d.r_neck_out - p.ring_groove_depth

    # ---- threads ----
    d.lock_root = p.lock_thread_root_r
    d.lock_major = d.lock_root + p.thread_depth
    d.lock_f_minor = d.lock_root + p.thread_clearance
    d.lock_f_root = d.lock_major + p.thread_clearance
    d.r_skirt_in = d.r_neck_out + 0.4
    d.z_skirt0 = d.z_ring1 + 1.0
    d.lid_root = p.lid_thread_root_r
    d.lid_major = d.lid_root + p.thread_depth
    d.lid_f_minor = d.lid_root + p.thread_clearance
    d.lid_f_root = d.lid_major + p.thread_clearance
    d.thread_base = p.thread_crest + 2.0 * p.thread_depth   # 45 degree flanks

    # ---- chamber floor ----
    d.z_step = d.z_lc1 + 0.5                             # chamber shoulder above the collar (running gap)
    d.z_tunnel0 = d.z_step + 0.6
    d.z_tunnel1 = d.z_tunnel0 + p.conduit_d
    # the wet floor always keeps at least 2.1 mm of solid above the wire tunnel
    d.z_floor = max(d.z_land + p.floor_ring_height, d.z_tunnel1 + 2.1)
    d.z_pocket = d.z_floor - p.floor_thickness
    d.r_pocket = d.r_neck_in - 2.6
    d.conduit_r0 = p.conduit_floor_r
    d.conduit_r1 = p.conduit_floor_r + p.conduit_d

    # ---- probe ----
    d.probe_x = p.probe_r * math.cos(math.radians(p.probe_angle))
    d.probe_y = p.probe_r * math.sin(math.radians(p.probe_angle))
    d.probe_volume = math.pi * (p.probe_d / 2.0) ** 2 * p.probe_wet

    # ---- water column (analytic; verified against the CAD body in validation) ----
    area = math.pi * d.r_i ** 2
    bead_volume = 2.0 * math.pi * (d.r_i - p.fill_bead / 2.0) * p.fill_bead * 0.6 * 0.0  # bead sits above the line
    lost = fillet_ring_volume(d.r_i, p.floor_fillet_r) + d.probe_volume + bead_volume
    d.fill_height = (p.capacity_ml * 1000.0 + lost) / area
    d.z_fill = d.z_floor + d.fill_height
    d.ideal_height = p.capacity_ml * 1000.0 / area

    # ---- ToF sensor and pod ----
    d.z_sensor = d.z_fill + p.optical_clearance          # sensor emitting face (on axis)
    d.r_s = p.tof_radial_offset
    max_tilt = math.radians(max(CARTRIDGE_ANGLES))
    d.tilt_drop = (p.tof_pcb_w / 2.0) * math.sin(max_tilt)
    d.seat_min = 1.2
    d.z_cart0 = d.z_sensor + p.tof_pkg_h - d.tilt_drop - d.seat_min   # cartridge underside
    d.z_wf = d.z_cart0 - p.window_seal_compressed                      # well floor (gasket seat)
    d.z_pb = d.z_wf - p.pod_floor                                      # pod underside
    d.z_cart1 = d.z_sensor + p.tof_pkg_h + p.tof_pcb_t + d.tilt_drop + 2.7   # cartridge top
    d.z_pt = d.z_cart1 - p.cover_gasket                                # pod top
    d.z_cover1 = d.z_cart1 + p.cover_thickness
    d.well_y0 = d.r_s - p.well_w / 2.0
    d.well_y1 = d.r_s + p.well_w / 2.0
    d.pod_y0 = d.well_y0 - p.pod_wall
    d.pod_half = p.well_l / 2.0 + 6.5
    d.cover_screw_x = p.well_l / 2.0 + 3.6
    d.z_port0 = d.z_cart0 + 0.07
    d.z_port1 = d.z_port0 + 1.6

    # ---- upper collar and lid ----
    d.z_sh = d.z_port1 + 1.2                              # lid shoulder
    d.z_rim = d.z_sh + p.lid_neck_height
    if d.z_rim < d.z_cover1 + 0.6:
        d.z_rim = d.z_cover1 + 0.6
        d.z_sh = d.z_rim - p.lid_neck_height
    d.z_cb = d.z_rim - p.upper_collar_height              # collar bottom = chamber shoulder
    d.z_lap1 = d.z_cb + p.collar_lap
    d.r_spigot = d.r_i + 2.25
    d.r_socket = d.r_spigot + p.bond_gap
    d.z_lid_under = d.z_rim + p.lid_gasket_compressed
    d.z_top = d.z_lid_under + p.lid_top_thickness
    d.lid_height = d.z_top - d.z_sh

    # ---- dual lid: spout at the front (-Y), hinge on the lid centre line, cap opens towards the rear ----
    d.spout_y = -p.spout_offset
    d.z_spout_top = d.z_top + p.spout_height
    d.z_cap0 = d.z_spout_top + p.spout_gasket_compressed          # cap underside when latched
    d.z_cap1 = d.z_cap0 + p.flip_lid_thickness
    d.hinge_y = 0.0
    d.hinge_z = d.z_cap0 + (p.flip_lid_thickness - p.hinge_knuckle_radius)   # knuckle top flush with the cap top
    d.cap_front_y = d.hinge_y - p.flip_lid_length
    d.lanyard_azimuth = (270.0 + p.lanyard_angular_position) % 360.0
    d.lid_assembly_height = d.z_cap1 - d.z_sh
    d.total_height = d.z_cap1

    # ---- UI stack (front, -Y) ----
    d.y_flat = -p.ui_flat_y
    d.y_pad = d.y_flat + p.ui_wall                         # inner face of the UI wall
    d.y_lens_floor = d.y_flat + p.lens_t + p.lens_gasket_t
    d.y_mem_floor = d.y_flat + p.membrane_t
    d.y_relief = d.y_mem_floor + p.button_travel
    d.y_glass = d.y_pad + 0.2
    d.y_oled_pcb = d.y_glass + p.oled_glass_t
    d.y_oled_back = d.y_oled_pcb + p.oled_pcb_t
    d.y_switch_tip = d.y_pad
    d.y_switch_body = d.y_switch_tip + p.switch_plunger_h
    d.y_switch_pcb = d.y_switch_body + p.switch_body_h
    d.y_bulkhead = d.y_switch_pcb + 1.6
    d.z_ui0 = 6.5
    d.z_ui1 = d.z_roof - 0.4
    d.button_x = [-p.button_pitch, 0.0, p.button_pitch]

    # ---- carrier ----
    d.z_plate0 = p.carrier_recess
    d.z_plate1 = p.carrier_recess + p.carrier_plate
    d.r_carrier = d.r_base_in - p.carrier_fit
    d.z_boss0 = p.carrier_rim_height + 0.4
    d.z_boss1 = d.z_boss0 + 6.0

    # ---- battery ----
    d.batt_x0 = p.batt_center_x - p.batt_w / 2.0
    d.batt_x1 = p.batt_center_x + p.batt_w / 2.0
    d.batt_y0 = -p.batt_l / 2.0
    d.batt_y1 = p.batt_l / 2.0
    d.batt_z0 = d.z_plate1 + 0.5
    d.batt_z1 = d.batt_z0 + p.batt_t
    d.z_deck0 = d.batt_z1 + p.batt_swell
    d.z_deck1 = d.z_deck0 + 1.6

    # ---- ESP32 / USB ----
    d.esp_x1 = p.usb_face_r - p.usb_overhang
    d.esp_x0 = d.esp_x1 - p.esp_l
    d.esp_z0 = p.esp_pcb_z
    d.esp_z1 = d.esp_z0 + p.esp_t
    d.usb_z = d.esp_z1 + p.usb_shell_h / 2.0
    return d


def summary(d):
    """Key results used by the documentation and the validation report."""
    p = d.p
    return {
        "chamber_id": p.chamber_id,
        "chamber_od": 2 * d.r_ch,
        "band_od": p.band_od,
        "ideal_cylinder_height": round(d.ideal_height, 2),
        "fill_height": round(d.fill_height, 2),
        "z_floor": round(d.z_floor, 2),
        "z_fill": round(d.z_fill, 2),
        "z_sensor": round(d.z_sensor, 2),
        "z_lid_shoulder": round(d.z_sh, 2),
        "z_rim": round(d.z_rim, 2),
        "total_height": round(d.total_height, 2),
        "lid_height": round(d.lid_height, 2),
        "lid_assembly_height": round(d.lid_assembly_height, 2),
        "z_main_lid_top": round(d.z_top, 2),
        "z_spout_top": round(d.z_spout_top, 2),
        "z_hinge_axis": round(d.hinge_z, 2),
        "base_visible_height": p.base_height,
        "lock_collar_height": p.lock_collar_height,
        "dry_module_height": round(d.z_land, 2),
        "upper_collar_bottom": round(d.z_cb, 2),
        "sensor_to_floor": round(d.z_sensor - d.z_floor, 2),
    }
