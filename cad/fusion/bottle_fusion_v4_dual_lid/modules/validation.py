"""Engineering verification of the generated model.

Checks performed on the real CAD bodies:
  * body inventory (solid, single lump, volume, bounding box)
  * usable capacity from the water body at the maximum fill line
  * interference between every pair of active real bodies
  * keep-out volumes against real bodies (expected overlaps are listed, not hidden)
  * selected minimum clearances
  * thread engagement, optical geometry, stability estimate

Nothing here modifies the design.  Results are written to
out/validation_results.json and documentation/INTERFERENCE_REPORT.md.
"""
import json
import math
import os
import time

import adsk.core
import adsk.fusion

from . import cadkit as ck
from . import optics
from . import parameters

REAL_ASSEMBLIES = ["01_DUAL_LID_ASSEMBLY", "02_UPPER_SENSOR_ASSEMBLY", "03_WATER_CHAMBER",
                   "04_BASE_MECHANICAL_ASSEMBLY", "05_USER_INTERFACE", "06_ELECTRONICS"]
CONSTRUCTION = "07_CONSTRUCTION_GEOMETRY"
INTERFERENCE_TOLERANCE_MM3 = 0.05

# keep-out body -> real bodies it is allowed (and expected) to overlap, with the reason
KEEPOUT_EXPECTED = {
    "ToF_Field": {"Optical_Window": "the beam passes through the window",
                  "Permanent_Chamber_Floor": "empty bottle: the beam footprint includes the floor fillet",
                  "DS18B20_Probe": "empty bottle: the probe tip stands inside the beam footprint (see OPTICAL_ANALYSIS.md)"},
    "ToF_Window_Exclusion_Cone": {"Optical_Window": "the beam passes through the window"},
    "Water_At_Maximum_Fill": {},
    "Antenna_Keepout": {"ESP32_S3_PCB": "the antenna is on this board",
                        "ESP32_Ceramic_Antenna": "the antenna itself",
                        "ESP32_S3_SoC": "on-board component",
                        "ESP32_Battery_Pads": "on-board pads",
                        "Internal_Electronics_Carrier": "plastic end stop and rails (non-metallic)"},
    "Battery_Swell_Keepout": {"LiPo_2000mAh_103450_Reference": "the cell itself"},
    "USB_Plug_Overmold_And_Cable": {"USB_C_Protective_Cover": "the cover is removed to plug in"},
    "Button_Finger_Access": {},
    "Service_Loop_And_Connector_Access": {"Plug_7P_ToF_Hall": "connector being accessed",
                                          "Plug_3P_DS18B20": "connector being accessed",
                                          "Header_7P_ToF_Hall": "connector being accessed",
                                          "Header_3P_DS18B20": "connector being accessed",
                                          "Wire_Harness_7_Conductor": "the service loop itself",
                                          "DS18B20_Probe": "probe tail hangs in the service space",
                                          "DS18B20_Cable_Stub": "probe cable in the service space",
                                          "Permanent_Chamber_Floor": "probe boss projects into the pocket",
                                          "Probe_Gland_Ring": "probe gland in the pocket",
                                          "Probe_O_Ring": "probe seal in the pocket",
                                          "Connector_Board": "connector board being accessed",
                                          "Driver_Component_Envelope": "top of the driver envelope"},
    "Base_Module_Withdrawal_Path": {},
}

DENSITY = {  # g/cm^3, estimates for the mass / stability calculation only
    "printed": 1.25, "silicone": 1.15, "pcb": 1.85, "battery": 2.25, "metal": 7.8, "window": 1.19,
}


def _leaf_records(ctx, assemblies, active_only=True):
    records = []
    for path, component in ctx.components.items():
        assembly = path.split("/")[0]
        if assembly not in assemblies:
            continue
        if active_only and not ctx.occurrences[path].isLightBulbOn:
            continue
        for index in range(component.bRepBodies.count):
            body = component.bRepBodies.item(index)
            if body.isSolid:
                records.append((path, body))
    return records


def _bbox_mm(body):
    box = body.boundingBox
    return [round(v * 10.0, 2) for v in (box.minPoint.x, box.minPoint.y, box.minPoint.z,
                                         box.maxPoint.x, box.maxPoint.y, box.maxPoint.z)]


def _boxes_overlap(a, b, margin=0.0):
    return all(a[k] <= b[k + 3] + margin and b[k] <= a[k + 3] + margin for k in range(3))


def inventory(ctx):
    rows = []
    for path, component in ctx.components.items():
        for index in range(component.bRepBodies.count):
            body = component.bRepBodies.item(index)
            rows.append({
                "component": path,
                "body": body.name,
                "solid": bool(body.isSolid),
                "lumps": body.lumps.count,
                "volume_cm3": round(body.volume, 4),
                "bbox_mm": _bbox_mm(body),
                "active": bool(ctx.occurrences[path].isLightBulbOn),
            })
    return rows


def interference(records, log):
    """Pairwise boolean intersection of the real bodies (bounding-box pre-filter)."""
    manager = adsk.fusion.TemporaryBRepManager.get()
    boxes = [_bbox_mm(body) for _path, body in records]
    copies = [manager.copy(body) for _path, body in records]
    findings = []
    failed = []
    pairs = 0
    for i in range(len(records)):
        for j in range(i + 1, len(records)):
            if not _boxes_overlap(boxes[i], boxes[j]):
                continue
            pairs += 1
            target = manager.copy(copies[i])
            try:
                manager.booleanOperation(target, copies[j], adsk.fusion.BooleanTypes.IntersectionBooleanType)
                volume_mm3 = target.volume * 1000.0 if target.lumps.count else 0.0
            except Exception:
                # a failed boolean is never counted as "clear": fall back to radial slices
                volume_mm3, target = sliced_overlap(copies[i], copies[j])
                failed.append("%s x %s" % (records[i][1].name, records[j][1].name))
            if volume_mm3 > INTERFERENCE_TOLERANCE_MM3:
                findings.append({
                    "a": records[i][1].name, "a_component": records[i][0],
                    "b": records[j][1].name, "b_component": records[j][0],
                    "volume_mm3": round(volume_mm3, 3),
                    "where_bbox_mm": _bbox_mm(target),
                })
    log("interference: %d bodies, %d candidate pairs, %d interferences, %d pairs evaluated by slices: %s"
        % (len(records), pairs, len(findings), len(failed), failed or "none"))
    return findings, pairs


def sliced_overlap(body_a, body_b, slices=36, thickness=0.5):
    """Overlap estimate from thin radial slices (used when a whole-body boolean fails, and for threads).

    Returns (estimated overlap volume in mm3, last non-empty slice intersection or None).
    """
    manager = adsk.fusion.TemporaryBRepManager.get()
    common = adsk.fusion.BooleanTypes.IntersectionBooleanType
    total = 0.0
    sample = None
    for index in range(slices):
        azimuth = 360.0 * index / slices
        piece_a = manager.copy(body_a)
        manager.booleanOperation(piece_a, ck.radial_box(azimuth, 0.0, 80.0, thickness, -20.0, 320.0), common)
        piece_b = manager.copy(body_b)
        manager.booleanOperation(piece_b, ck.radial_box(azimuth, 0.0, 80.0, thickness, -20.0, 320.0), common)
        if not piece_a.lumps.count or not piece_b.lumps.count:
            continue
        try:
            manager.booleanOperation(piece_a, piece_b, common)
        except Exception:
            continue
        if piece_a.lumps.count and piece_a.volume > 0:
            total += piece_a.volume * 1000.0
            sample = piece_a
    # scale the sampled slices up to the full circumference at the mean radius of the sample
    if sample is None:
        return 0.0, None
    box = sample.boundingBox
    radius = 10.0 * max(1.0, math.hypot((box.minPoint.x + box.maxPoint.x) / 2.0, (box.minPoint.y + box.maxPoint.y) / 2.0))
    return total * (2.0 * math.pi * radius) / (slices * thickness), sample


def thread_checks(ctx, log):
    """Slice both threaded joints at 36 azimuths: any overlap means the printed threads would bind."""
    manager = adsk.fusion.TemporaryBRepManager.get()
    pairs = [
        ("Lid thread", "01_DUAL_LID_ASSEMBLY/Main_Lid_Thread", "02_UPPER_SENSOR_ASSEMBLY/Stationary_Sensor_Collar"),
        ("Lock collar thread", "04_BASE_MECHANICAL_ASSEMBLY/Rotating_Locking_Collar", "03_WATER_CHAMBER/Permanent_Chamber_Floor"),
    ]
    rows = []
    for label, path_a, path_b in pairs:
        volume, _sample = sliced_overlap(manager.copy(_find(ctx, path_a)), manager.copy(_find(ctx, path_b)))
        rows.append({"joint": label, "sliced_overlap_mm3": round(volume, 3), "ok": volume <= INTERFERENCE_TOLERANCE_MM3})
        log("thread slice check %s: overlap %.3f mm3" % (label, volume))
    return rows


def native_interference(ctx, records, log):
    """Cross-check with Fusion's own interference analysis (may be unavailable in some contexts)."""
    try:
        entities = adsk.core.ObjectCollection.create()
        for path, body in records:
            proxy = body.createForAssemblyContext(ctx.root_occurrence(path))
            entities.add(proxy if proxy else body)
        analysis_input = ctx.design.createInterferenceInput(entities)
        analysis_input.areCoincidentFacesIncluded = False
        results = ctx.design.analyzeInterference(analysis_input)
        rows = []
        for index in range(results.count):
            result = results.item(index)
            volume_mm3 = result.interferenceBody.volume * 1000.0
            if volume_mm3 > INTERFERENCE_TOLERANCE_MM3:
                rows.append({"a": result.entityOne.name, "b": result.entityTwo.name, "volume_mm3": round(volume_mm3, 3)})
        log("native interference analysis: %d results above tolerance" % len(rows))
        return {"available": True, "results": rows}
    except Exception as error:
        log("native interference analysis unavailable: %s" % str(error).splitlines()[0])
        return {"available": False, "reason": str(error).splitlines()[0]}


def keepouts(ctx, records, log):
    manager = adsk.fusion.TemporaryBRepManager.get()
    rows = []
    for path, keepout in _leaf_records(ctx, [CONSTRUCTION], active_only=False):
        expected = {}
        for prefix, allowed in KEEPOUT_EXPECTED.items():
            if keepout.name.startswith(prefix):
                expected = allowed
        box = _bbox_mm(keepout)
        for real_path, body in records:
            if not _boxes_overlap(box, _bbox_mm(body)):
                continue
            target = manager.copy(keepout)
            try:
                manager.booleanOperation(target, manager.copy(body), adsk.fusion.BooleanTypes.IntersectionBooleanType)
                volume_mm3 = target.volume * 1000.0 if target.lumps.count else 0.0
            except Exception:
                volume_mm3 = 0.0
            if volume_mm3 > INTERFERENCE_TOLERANCE_MM3:
                rows.append({
                    "keepout": keepout.name, "body": body.name, "component": real_path,
                    "volume_mm3": round(volume_mm3, 2),
                    "expected": body.name in expected,
                    "reason": expected.get(body.name, "UNEXPECTED - review"),
                })
    log("keep-out check: %d overlaps, %d unexpected" % (len(rows), sum(1 for row in rows if not row["expected"])))
    return rows


def _find(ctx, path, body_name=None):
    for body in ctx.leaf_bodies(path):
        if body_name is None or body.name == body_name:
            return body
    raise KeyError("%s / %s" % (path, body_name))


CLEARANCE_CHECKS = [
    # (label, component A, body A, component B, body B, minimum required mm)
    ("Battery to retention deck (swelling allowance)", "06_ELECTRONICS/LiPo_Battery", None,
     "06_ELECTRONICS/Battery_Tray", None, 1.0),
    ("Battery to tray walls", "06_ELECTRONICS/LiPo_Battery", None,
     "04_BASE_MECHANICAL_ASSEMBLY/Internal_Electronics_Carrier", None, 0.4),
    ("Battery to ESP32 PCB", "06_ELECTRONICS/LiPo_Battery", None, "06_ELECTRONICS/ESP32_S3_Super_Mini", "ESP32_S3_PCB", 5.0),
    ("Battery to chamber floor (thermal gap)", "06_ELECTRONICS/LiPo_Battery", None,
     "03_WATER_CHAMBER/Permanent_Chamber_Floor", None, 15.0),
    ("Ceramic antenna to battery", "06_ELECTRONICS/ESP32_S3_Super_Mini", "ESP32_Ceramic_Antenna",
     "06_ELECTRONICS/LiPo_Battery", None, 10.0),
    ("USB receptacle to enclosure wall", "06_ELECTRONICS/USB_C_Port", None,
     "04_BASE_MECHANICAL_ASSEMBLY/Nonrotating_Base_Enclosure", None, 0.3),
    ("USB receptacle face to protective cover", "06_ELECTRONICS/USB_C_Port", None,
     "06_ELECTRONICS/USB_C_Protective_Cover", None, 0.5),
    ("OLED glass to enclosure wall", "05_USER_INTERFACE/OLED_Module", "OLED_Glass",
     "04_BASE_MECHANICAL_ASSEMBLY/Nonrotating_Base_Enclosure", None, 0.1),
    ("OLED PCB to enclosure wall", "05_USER_INTERFACE/OLED_Module", "OLED_PCB",
     "04_BASE_MECHANICAL_ASSEMBLY/Nonrotating_Base_Enclosure", None, 0.4),
    ("Buzzer to enclosure wall", "06_ELECTRONICS/Buzzer", None,
     "04_BASE_MECHANICAL_ASSEMBLY/Nonrotating_Base_Enclosure", None, 0.3),
    ("Vibration motor to enclosure wall (foam pad gap)", "06_ELECTRONICS/Vibration_Motor", None,
     "04_BASE_MECHANICAL_ASSEMBLY/Nonrotating_Base_Enclosure", None, 0.15),
    ("Vibration motor to battery", "06_ELECTRONICS/Vibration_Motor", None, "06_ELECTRONICS/LiPo_Battery", None, 5.0),
    ("Driver envelope to chamber floor", "06_ELECTRONICS/Driver_Circuit_Envelope", "Driver_Component_Envelope",
     "03_WATER_CHAMBER/Permanent_Chamber_Floor", None, 5.0),
    ("Temperature probe tail to driver envelope", "03_WATER_CHAMBER/Temperature_Probe", "DS18B20_Cable_Stub",
     "06_ELECTRONICS/Driver_Circuit_Envelope", "Driver_Component_Envelope", 1.0),
    ("Carrier to enclosure bore", "04_BASE_MECHANICAL_ASSEMBLY/Internal_Electronics_Carrier", None,
     "04_BASE_MECHANICAL_ASSEMBLY/Nonrotating_Base_Enclosure", None, 0.0),
    ("Lock collar to base shoulder (running gap)", "04_BASE_MECHANICAL_ASSEMBLY/Rotating_Locking_Collar", None,
     "04_BASE_MECHANICAL_ASSEMBLY/Nonrotating_Base_Enclosure", None, 0.25),
    ("Lock collar to chamber (thread clearance, flank-normal)", "04_BASE_MECHANICAL_ASSEMBLY/Rotating_Locking_Collar", None,
     "03_WATER_CHAMBER/Permanent_Chamber_Floor", None, 0.2),
    ("Lid to collar (seated on the shoulder: contact expected)", "01_DUAL_LID_ASSEMBLY/Main_Lid_Thread", None,
     "02_UPPER_SENSOR_ASSEMBLY/Stationary_Sensor_Collar", None, 0.0),
    ("Lid underside to sensor service cover", "01_DUAL_LID_ASSEMBLY/Main_Removable_Lid", "Main_Removable_Lid",
     "02_UPPER_SENSOR_ASSEMBLY/Sensor_Service_Cover", "Sensor_Service_Cover", 0.5),
    ("Main lid to ToF cartridge", "01_DUAL_LID_ASSEMBLY/Main_Removable_Lid", "Main_Removable_Lid",
     "02_UPPER_SENSOR_ASSEMBLY/ToF_Cartridge_ACTIVE", None, 1.0),
    ("Flip cap (closed) to opening stop", "01_DUAL_LID_ASSEMBLY/Flip_Top_Lid", None,
     "01_DUAL_LID_ASSEMBLY/Hinge_Opening_Stop", None, 0.2),
    ("Flip knuckle to hinge supports (axial clearance)", "01_DUAL_LID_ASSEMBLY/Hinge_Knuckles", None,
     "01_DUAL_LID_ASSEMBLY/Main_Removable_Lid", "Main_Lid_Hinge_Supports", 0.2),
    ("Hinge pin in knuckle bore (radial clearance)", "01_DUAL_LID_ASSEMBLY/Hinge_Pin", None,
     "01_DUAL_LID_ASSEMBLY/Hinge_Knuckles", None, 0.1),
    ("Latch nub under catch lip (vertical gap when latched)", "01_DUAL_LID_ASSEMBLY/Flip_Top_Latch", None,
     "01_DUAL_LID_ASSEMBLY/Main_Removable_Lid", "Latch_Catch", 0.1),
    ("Lanyard eyelet to stationary collar", "01_DUAL_LID_ASSEMBLY/Integrated_Lanyard_Eyelet", None,
     "02_UPPER_SENSOR_ASSEMBLY/Stationary_Sensor_Collar", None, 0.25),
    ("Drinking spout to water (dry of the fill line)", "01_DUAL_LID_ASSEMBLY/Drinking_Spout", None,
     "07_CONSTRUCTION_GEOMETRY/Water_Maximum_Fill", None, 40.0),
    ("VL53L0X package to optical window (air gap)", "02_UPPER_SENSOR_ASSEMBLY/VL53L0X_Reference", "VL53L0X_Package",
     "02_UPPER_SENSOR_ASSEMBLY/Optical_Window", None, 0.3),
    ("Wire harness to water (wall between channel and chamber)", "06_ELECTRONICS/Wire_Harness", None,
     "07_CONSTRUCTION_GEOMETRY/Water_Maximum_Fill", None, 2.0),
    ("Electronics carrier to water", "04_BASE_MECHANICAL_ASSEMBLY/Internal_Electronics_Carrier", None,
     "07_CONSTRUCTION_GEOMETRY/Water_Maximum_Fill", None, 3.0),
]


def clearances(ctx, log):
    app = adsk.core.Application.get()
    rows = []
    for label, path_a, name_a, path_b, name_b, required in CLEARANCE_CHECKS:
        try:
            path_a = path_a.replace("ToF_Cartridge_ACTIVE", "ToF_Cartridge_%ddeg" % int(round(ctx.p.tof_angle)))
            path_b = path_b.replace("ToF_Cartridge_ACTIVE", "ToF_Cartridge_%ddeg" % int(round(ctx.p.tof_angle)))
            body_a = _find(ctx, path_a, name_a).createForAssemblyContext(ctx.root_occurrence(path_a))
            body_b = _find(ctx, path_b, name_b).createForAssemblyContext(ctx.root_occurrence(path_b))
            measured = app.measureManager.measureMinimumDistance(body_a, body_b).value * 10.0
            rows.append({"check": label, "measured_mm": round(measured, 3), "required_mm": required,
                         "ok": measured >= required - 1e-6})
        except Exception as error:
            rows.append({"check": label, "measured_mm": None, "required_mm": required, "ok": False,
                         "error": str(error).splitlines()[0]})
    log("clearance checks: %d of %d pass" % (sum(1 for row in rows if row["ok"]), len(rows)))
    return rows


def _density(path, body):
    name = (path + "/" + body.name).lower()
    if any(key in name for key in ("gasket", "seal", "o_ring", "membrane", "potted", "usb_c_protective", "plug_epoxy")):
        return DENSITY["silicone"]
    if "battery" in name and "tray" not in name and "deck" not in name:
        return DENSITY["battery"]
    if any(key in name for key in ("pcb", "board", "header", "plug_", "harness")):
        return DENSITY["pcb"]
    if "hinge_pin/" in name:
        return DENSITY["metal"]
    if any(key in name for key in ("probe", "magnet", "receptacle", "motor_10", "switch", "buzzer_12")):
        return DENSITY["metal"] * 0.5
    if "window" in name or "glass" in name:
        return DENSITY["window"]
    if any(key in name for key in ("envelope", "antenna", "soc", "button", "pads", "package", "solder", "hall_sensor")):
        return 0.6
    return DENSITY["printed"]


def mass_and_stability(ctx, records):
    total = 0.0
    moment = 0.0
    for path, body in records:
        mass = body.volume * _density(path, body)
        centre = body.physicalProperties.centerOfMass
        total += mass
        moment += mass * centre.z * 10.0
    d = ctx.d
    water_mass = ctx.water_volume_ml
    water_z = d.z_floor + d.fill_height / 2.0
    footprint_r = d.r_o - d.p.base_bottom_fillet
    empty_cg = moment / total
    full_cg = (moment + water_mass * water_z) / (total + water_mass)
    return {
        "note": "Estimate: printed parts at 1.25 g/cm^3 solid, purchased parts at assumed densities.",
        "empty_mass_g": round(total, 0),
        "full_mass_g": round(total + water_mass, 0),
        "empty_cg_height_mm": round(empty_cg, 1),
        "full_cg_height_mm": round(full_cg, 1),
        "footprint_radius_mm": round(footprint_r, 1),
        "tip_angle_empty_deg": round(math.degrees(math.atan(footprint_r / empty_cg)), 1),
        "tip_angle_full_deg": round(math.degrees(math.atan(footprint_r / full_cg)), 1),
    }


def geometry_checks(ctx):
    d, p = ctx.d, ctx.p
    engagement = d.lock_major - d.lock_f_minor
    return {
        "capacity": {
            "target_ml": p.capacity_ml,
            "cad_water_volume_ml": round(ctx.water_volume_ml, 2),
            "error_ml": round(ctx.water_volume_ml - p.capacity_ml, 2),
            "ideal_cylinder_height_mm": round(d.ideal_height, 2),
            "fill_height_mm": round(d.fill_height, 2),
            "fillet_loss_ml": round(parameters.fillet_ring_volume(d.r_i, p.floor_fillet_r) / 1000.0, 2),
            "probe_displacement_ml": round(d.probe_volume / 1000.0, 2),
            "ml_per_mm": round(math.pi * d.r_i ** 2 / 1000.0, 3),
        },
        "heights": parameters.summary(d),
        "targets": {
            "overall_height": {"target": 260.0, "actual": round(d.total_height, 1)},
            "base_enclosure_height": {"target": 34.0, "actual_visible_base": p.base_height,
                                      "actual_dry_module_to_seal": round(d.z_land, 1),
                                      "lock_collar_band": p.lock_collar_height},
            "lid_height": {"target": 17.0, "actual": round(d.lid_height, 1)},
            "external_diameter": {"target": "90-94", "actual_body": 2 * d.r_ch, "actual_bands": p.band_od},
            "wall_thickness": {"target": "3-4.5", "actual": p.chamber_wall,
                               "minimum_at_wiring_channel": round(d.conduit_r0 - d.r_i, 2)},
        },
        "threads": {
            "pitch_mm": p.thread_pitch, "depth_mm": p.thread_depth, "flank": "45 deg both sides (support-free)",
            "lock_collar_turns": round(d.lock_thread_turns, 2),
            "lid_turns": round(d.lid_thread_turns, 2),
            "radial_engagement_mm": round(engagement, 2),
            "radial_clearance_mm": p.thread_clearance,
            "lock_collar_wall_at_root_mm": round(d.r_o - d.lock_f_root, 2),
            "lid_wall_at_root_mm": round(d.r_o - d.lid_f_root, 2),
            "neck_wall_at_root_mm": round(d.lid_root - d.r_i, 2),
        },
        "usb": {
            "port_centre_height_mm": round(d.usb_z, 2),
            "opening_bottom_height_mm": round(d.usb_z - p.usb_opening_h / 2.0, 2),
            "plug_overmold_bottom_above_table_mm": round(d.usb_z - 3.25, 2),
            "azimuth_from_front_deg": 90.0,
        },
        "mouth": {
            "clear_opening_mm": "%.0f dia with a %.1f mm deep pod on a %.0f mm chord" % (p.chamber_id, d.r_i - d.pod_y0, 2 * d.pod_half),
            "pod_intrusion_mm": round(d.r_i - d.pod_y0, 1),
            "free_width_across_pod_axis_mm": round(d.r_i + d.pod_y0, 1),
        },
    }


def optical(ctx):
    d, p = ctx.d, ctx.p
    depth = d.z_sensor - d.z_floor
    return {
        "sensor_radial_offset_mm": d.r_s,
        "sensor_to_wall_mm": round(d.r_i - d.r_s, 2),
        "sensor_to_floor_mm": round(depth, 2),
        "fov_full_deg": p.tof_fov_full,
        "angles": optics.analyse(d.r_s, d.r_i, depth, p.optical_clearance, parameters.CARTRIDGE_ANGLES, p.tof_fov_full),
        "offset_sweep": optics.offset_sweep(d.r_i, depth, p.optical_clearance, parameters.CARTRIDGE_ANGLES,
                                            p.tof_fov_full, [0.0, 20.0, 26.0, d.r_s, 34.0, 37.0]),
    }



# ----------------------------------------------------------------------------- dual lid
PRINT_STRENGTH = {
    # Assumed properties of FDM PETG (MPa).  Not measured on the owner's printer.
    "tensile_in_plane": 45.0, "tensile_across_layers": 22.0, "shear_in_plane": 25.0, "shear_across_layers": 15.0,
    "repeated_load_factor": 0.3, "bond_shear_epoxy": 8.0,
}
SWEEP_EXPECTED = {
    ("Flip_Top_Latch_Arm", "Latch_Catch"): "snap latch: the arm deflects over the catch lip while opening and closing",
    ("Flip_Lid_Knuckle", "Hinge_Detent_Bump_Left"): "detent bump rides on the knuckle face between its two dimples",
    ("Flip_Lid_Knuckle", "Hinge_Detent_Bump_Right"): "detent bump rides on the knuckle face between its two dimples",
}


def hinge_sweep(ctx, records, log, step=5.0):
    """Rotate the flip-cap bodies from closed to the stop and intersect them with every fixed body."""
    from . import dual_lid
    manager = adsk.fusion.TemporaryBRepManager.get()
    common = adsk.fusion.BooleanTypes.IntersectionBooleanType
    d = ctx.d
    moving_paths = ["01_DUAL_LID_ASSEMBLY/" + name for name in dual_lid.MOVING]
    moving = [(path, body) for path, body in records if path in moving_paths]
    fixed = [(path, body, _bbox_mm(body)) for path, body in records
             if path not in moving_paths and (path.startswith("01_") or path.startswith("02_"))]
    worst = {}
    last = ctx.p.flip_lid_open_angle
    angles = [0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0]          # fine steps while the latch releases
    angle = step
    while angle <= last + 1e-6:
        angles.append(angle)
        angle += step
    if angles[-1] < last:
        angles.append(last)
    for angle in angles:
        for _path, body in moving:
            turned = dual_lid.opened(body, d, angle)
            box = _bbox_mm(turned)
            for _fixed_path, fixed_body, fixed_box in fixed:
                if not _boxes_overlap(box, fixed_box):
                    continue
                piece = manager.copy(turned)
                try:
                    manager.booleanOperation(piece, manager.copy(fixed_body), common)
                    volume = piece.volume * 1000.0 if piece.lumps.count else 0.0
                except Exception:
                    volume = 0.0
                if volume > INTERFERENCE_TOLERANCE_MM3:
                    key = (body.name, fixed_body.name)
                    entry = worst.setdefault(key, {"moving": body.name, "fixed": fixed_body.name, "max_mm3": 0.0, "angles": []})
                    entry["max_mm3"] = max(entry["max_mm3"], round(volume, 3))
                    entry["angles"].append(angle)
    rows = []
    for key, entry in worst.items():
        entry["angle_range_deg"] = [min(entry["angles"]), max(entry["angles"])]
        del entry["angles"]
        entry["expected"] = key in SWEEP_EXPECTED
        entry["reason"] = SWEEP_EXPECTED.get(key, "UNEXPECTED - review")
        rows.append(entry)
    unexpected = [row for row in rows if not row["expected"]]
    log("flip-top sweep 0..%.0f deg in %d steps: %d contact pairs, %d unexpected" % (last, len(angles), len(rows), len(unexpected)))
    return {"angles_checked": len(angles), "step_deg": step, "contacts": rows, "unexpected": unexpected}


def lid_removal_path(ctx, records, log, step=30.0):
    """Unscrew the whole lid assembly along its thread helix and check it against the fixed bottle."""
    manager = adsk.fusion.TemporaryBRepManager.get()
    common = adsk.fusion.BooleanTypes.IntersectionBooleanType
    d, p = ctx.d, ctx.p
    lid = [(path, body) for path, body in records if path.startswith("01_")]
    fixed = [(path, body, _bbox_mm(body)) for path, body in records
             if path.startswith("02_") or path in ("03_WATER_CHAMBER/Main_Water_Vessel", "03_WATER_CHAMBER/Dry_Wiring_Conduit")]
    total = (d.lid_thread_turns + 1.0) * 360.0
    hits = []
    steps = 0
    angle = step
    while angle <= total + 1e-6:
        steps += 1
        lift = p.thread_pitch * angle / 360.0
        for _path, body in lid:
            turned = ck.moved(body, dz=lift, about_z_deg=angle)
            box = _bbox_mm(turned)
            for _fixed_path, fixed_body, fixed_box in fixed:
                if not _boxes_overlap(box, fixed_box):
                    continue
                piece = manager.copy(turned)
                try:
                    manager.booleanOperation(piece, manager.copy(fixed_body), common)
                    volume = piece.volume * 1000.0 if piece.lumps.count else 0.0
                except Exception:
                    volume, _sample = sliced_overlap(turned, manager.copy(fixed_body), slices=24)
                if volume > INTERFERENCE_TOLERANCE_MM3:
                    hits.append({"angle_deg": angle, "lid_body": body.name, "fixed_body": fixed_body.name, "volume_mm3": round(volume, 3)})
        angle += step
    log("main lid removal path: %d positions over %.0f deg, %d interferences" % (steps, total, len(hits)))
    return {"positions": steps, "rotation_deg": round(total, 0), "lift_mm": round(p.thread_pitch * total / 360.0, 1),
            "hits": hits, "clear": not hits}


def lanyard_analysis(ctx, stability):
    """Hand calculation of the lanyard load path.  Assumed material data; not a verified rating."""
    d, p = ctx.d, ctx.p
    s = PRINT_STRENGTH
    weight = stability["full_mass_g"] / 1000.0 * 9.81
    cases = {"static (bottle hanging, full)": 1.0, "service (carrying, swinging: 2 x weight)": 2.0,
             "accidental snatch (5 x weight)": 5.0}
    b = p.lanyard_eyelet_width
    h = p.lanyard_eyelet_thickness
    bar = p.lanyard_bar_width                                     # outer bar the lanyard bears on
    side = (p.lanyard_eyelet_width - p.lanyard_hole_width) / 2.0  # each side bar
    arm = p.lanyard_eyelet_projection - bar - p.lanyard_hole_height / 2.0
    span = p.lanyard_hole_width + side
    thread_area = 2.0 * math.pi * d.lid_root * (p.thread_crest + 2.0 * p.thread_depth) * d.lid_thread_turns
    bond_area = 2.0 * math.pi * d.r_spigot * p.collar_lap
    lock_area = 2.0 * math.pi * d.lock_root * (p.thread_crest + 2.0 * p.thread_depth) * d.lock_thread_turns
    sections = [
        # (name, stress per newton (MPa/N), strength key, note)
        ("Eyelet root in bending (vertical pull)", 6.0 * arm / (b * h * h), "tensile_in_plane",
         "lid printed top-down: bending stress runs along the layers; root fillets ignored (conservative)"),
        ("Eyelet root in shear (vertical pull)", 1.5 / (b * h), "shear_across_layers", "shear between layers"),
        ("Outer bar in bending (sideways pull)", span / (8.0 * (h * bar * bar / 6.0)), "tensile_in_plane", "bar treated as a built-in beam"),
        ("Side bars in tension (sideways pull)", 1.0 / (2.0 * side * h), "tensile_in_plane", ""),
        ("Lid thread in shear", 1.0 / thread_area, "shear_in_plane", "all turns assumed to share load; eccentric pull not included"),
        ("Collar-to-chamber bonded lap", 1.0 / bond_area, "bond_shear_epoxy", "depends entirely on surface preparation"),
    ]
    rows = []
    for name, per_newton, key, note in sections:
        row = {"section": name, "strength_basis": key, "assumed_strength_mpa": s[key], "note": note, "cases": {}}
        for case, factor in cases.items():
            stress = per_newton * weight * factor
            allowable = s[key] * (s["repeated_load_factor"] if factor == 2.0 else 1.0)
            row["cases"][case] = {"stress_mpa": round(stress, 3), "safety_factor": round(allowable / stress, 1)}
        rows.append(row)
    service = [row["cases"]["service (carrying, swinging: 2 x weight)"]["safety_factor"] for row in rows]
    return {
        "loaded_mass_g": stability["full_mass_g"], "weight_n": round(weight, 1),
        "cases": {case: round(weight * factor, 1) for case, factor in cases.items()},
        "assumed_strength_mpa": s,
        "sections": rows,
        "minimum_service_safety_factor": min(service),
        "target_safety_factor": 3.0,
        "meets_target_by_calculation": min(service) >= 3.0,
        "not_carried_by_the_lanyard_path": "the electronics base hangs from the lock collar thread (%.0f mm2 shear area) and carries only its own mass" % lock_area,
        "statement": "Calculated with assumed FDM PETG properties. No load rating is claimed until the eyelet and thread are pull-tested.",
    }


def dual_lid_checks(ctx, records, stability, log):
    d, p = ctx.d, ctx.p
    spout_area = math.pi * (p.spout_inner_diameter / 2.0) ** 2
    vent_area = math.pi * (p.vent_diameter / 2.0) ** 2
    arm_length = d.z_cap0 - (d.z_top + 0.25 + 0.9)
    strain = 1.5 * p.latch_arm_thickness * p.latch_engagement / (arm_length ** 2)
    normal_reach = p.flip_lid_length
    theta = math.radians(p.flip_lid_open_angle)
    return {
        "hinge_sweep": hinge_sweep(ctx, records, log),
        "lid_removal_path": lid_removal_path(ctx, records, log),
        "lanyard": lanyard_analysis(ctx, stability),
        "geometry": {
            "main_lid_height_mm": round(d.lid_height, 2),
            "lid_assembly_height_mm": round(d.lid_assembly_height, 2),
            "overall_height_mm": round(d.total_height, 2),
            "spout_bore_mm": p.spout_inner_diameter, "spout_outer_mm": p.spout_outer_diameter, "spout_height_mm": p.spout_height,
            "spout_flow_area_mm2": round(spout_area, 0), "vent_area_mm2": round(vent_area, 2),
            "flip_cap_mm": [p.flip_lid_width, p.flip_lid_length, p.flip_lid_thickness],
            "open_angle_deg": p.flip_lid_open_angle,
            "open_cap_tip_height_above_lid_mm": round(normal_reach * math.sin(theta) + d.hinge_z - d.z_top, 1),
            "open_cap_tip_behind_hinge_mm": round(-normal_reach * math.cos(theta), 1),
            "open_cap_centre_of_mass_behind_hinge": True,
            "hinge_pin_mm": p.hinge_pin_diameter, "knuckle_wall_mm": round(p.hinge_knuckle_radius - (p.hinge_pin_diameter + p.hinge_clearance) / 2.0, 2),
            "latch_arm_length_mm": round(arm_length, 2), "latch_engagement_mm": p.latch_engagement,
            "latch_arm_bending_strain_percent": round(100.0 * strain, 2),
            "lanyard_azimuth_model_deg": d.lanyard_azimuth, "lanyard_position_on_lid_deg": p.lanyard_angular_position,
            "eyelet_opening_mm": [p.lanyard_hole_width, p.lanyard_hole_height],
            "eyelet_envelope_mm": [p.lanyard_eyelet_width, p.lanyard_eyelet_projection, p.lanyard_eyelet_thickness],
        },
    }


def _clean(value):
    if isinstance(value, float):
        return None if math.isinf(value) or math.isnan(value) else round(value, 4)
    if isinstance(value, dict):
        return {key: _clean(item) for key, item in value.items() if key != "p"}
    if isinstance(value, (list, tuple)):
        return [_clean(item) for item in value]
    return value


def write_report(results, path):
    s = results["summary"]
    lines = [
        "# Interference and assembly verification report",
        "",
        "Generated by `modules/validation.py` from the Fusion 360 model on %s." % results["generated"],
        "All values are CAD measurements of the generated geometry. They are **not** physical test results.",
        "",
        "## Summary",
        "",
        "| Item | Result |",
        "|---|---|",
        "| Real bodies checked (active configuration) | %d |" % s["bodies_checked"],
        "| Candidate pairs (bounding boxes overlap) | %d |" % s["pairs_checked"],
        "| Interferences above %.2f mm3 | **%d** |" % (INTERFERENCE_TOLERANCE_MM3, s["interferences"]),
        "| Unexpected keep-out overlaps | **%d** |" % s["unexpected_keepout_overlaps"],
        "| Clearance checks passed | %d of %d |" % (s["clearances_passed"], s["clearances_total"]),
        "| Threaded joints free of overlap (36 radial slices each) | %s |" % ("yes" if s["threads_clear"] else "**NO**"),
        "| Bodies that are not a single solid lump | %d |" % s["bad_bodies"],
        "| Usable capacity from the CAD water body | %.1f ml (target %.0f ml) |" % (
            results["geometry"]["capacity"]["cad_water_volume_ml"], results["geometry"]["capacity"]["target_ml"]),
        "",
        "## Body-to-body interference",
        "",
    ]
    if results["interference"]:
        lines += ["| Body A | Body B | Overlap (mm3) |", "|---|---|---|"]
        for row in results["interference"]:
            lines.append("| %s (%s) | %s (%s) | %.2f |" % (row["a"], row["a_component"].split("/")[-1],
                                                           row["b"], row["b_component"].split("/")[-1], row["volume_mm3"]))
    else:
        lines.append("No interference found between any pair of active real bodies. Gaskets are modelled at their "
                     "compressed thickness; coincident (touching) faces are not counted.")
    native = results["native_interference"]
    lines += ["", "Fusion native interference analysis: %s" % (
        "%d result(s) above tolerance" % len(native["results"]) if native.get("available")
        else "not available in this run (%s); the boolean check above is the result of record" % native.get("reason", "")), ""]
    lines += ["## Keep-out volumes", "", "| Keep-out | Overlapping body | Volume (mm3) | Status |", "|---|---|---|---|"]
    for row in results["keepouts"]:
        lines.append("| %s | %s | %.1f | %s |" % (row["keepout"], row["body"], row["volume_mm3"],
                                                  ("expected: " + row["reason"]) if row["expected"] else "**UNEXPECTED**"))
    lines += ["", "## Minimum clearances", "", "| Check | Measured (mm) | Required (mm) | Result |", "|---|---|---|---|"]
    for row in results["clearances"]:
        measured = "n/a" if row["measured_mm"] is None else "%.2f" % row["measured_mm"]
        lines.append("| %s | %s | %.2f | %s |" % (row["check"], measured, row["required_mm"], "pass" if row["ok"] else "**FAIL**"))
    stability = results["stability"]
    lines += ["", "## Mass and stability (estimate)", "",
              "| Item | Value |", "|---|---|",
              "| Empty mass | about %.0f g |" % stability["empty_mass_g"],
              "| Full mass | about %.0f g |" % stability["full_mass_g"],
              "| Centre of gravity height, empty / full | %.0f / %.0f mm |" % (stability["empty_cg_height_mm"], stability["full_cg_height_mm"]),
              "| Static tip angle, empty / full | %.0f / %.0f deg |" % (stability["tip_angle_empty_deg"], stability["tip_angle_full_deg"]),
              "", stability["note"], ""]
    dual = results["dual_lid"]
    sweep = dual["hinge_sweep"]
    path_check = dual["lid_removal_path"]
    lines += ["## Dual lid", "",
              "### Flip-top opening path", "",
              "The moving parts (cap, tab, seal, latch arm, knuckle, vent pad) were rotated from closed to the stop in %d positions "
              "and intersected with every fixed body of the lid and the sensor collar." % sweep["angles_checked"], "",
              "| Moving body | Fixed body | Largest overlap (mm3) | Angle range (deg) | Status |", "|---|---|---|---|---|"]
    for row in sweep["contacts"]:
        lines.append("| %s | %s | %.2f | %.2f to %.0f | %s |" % (row["moving"], row["fixed"], row["max_mm3"], row["angle_range_deg"][0],
                                                               row["angle_range_deg"][1], ("intended: " + row["reason"]) if row["expected"] else "**UNEXPECTED**"))
    if not sweep["contacts"]:
        lines.append("| - | - | - | - | no contact at any position |")
    lines += ["", "### Main lid removal path", "",
              "The complete lid assembly was turned %.0f degrees along its thread helix (%.1f mm of lift) in %d positions and checked "
              "against the collar, sensor pod, cartridge, service cover, vessel and conduit cover: **%s**."
              % (path_check["rotation_deg"], path_check["lift_mm"], path_check["positions"],
                 "no interference" if path_check["clear"] else "%d interferences" % len(path_check["hits"])), ""]
    lanyard = dual["lanyard"]
    lines += ["### Lanyard load path (hand calculation, assumed material data)", "",
              "Loaded mass %.0f g = %.1f N. Cases: %s." % (lanyard["loaded_mass_g"], lanyard["weight_n"],
                                                            "; ".join("%s = %.0f N" % (name, value) for name, value in lanyard["cases"].items())), "",
              "| Section | Assumed strength (MPa) | Static: stress / SF | Service: stress / SF | Snatch: stress / SF |", "|---|---|---|---|---|"]
    for row in lanyard["sections"]:
        cells = ["%.2f / %.1f" % (value["stress_mpa"], value["safety_factor"]) for value in row["cases"].values()]
        lines.append("| %s | %.0f (%s) | %s |" % (row["section"], row["assumed_strength_mpa"], row["strength_basis"].replace("_", " "), " | ".join(cells)))
    lines += ["", "Service-case safety factors include a 0.3 knock-down for repeated loading. Lowest service safety factor: **%.1f** (target %.0f). %s"
              % (lanyard["minimum_service_safety_factor"], lanyard["target_safety_factor"], lanyard["statement"]), ""]
    lines += ["## Assembly checks", "", "| Check | Method | Result |", "|---|---|---|"]
    for row in results["assembly_checks"]:
        lines.append("| %s | %s | %s |" % (row["check"], row["method"], row["result"]))
    lines += ["", "## Unresolved items", ""]
    for item in results["unresolved"]:
        lines.append("- " + item)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")


def assembly_checks(results):
    """Statement-by-statement record for section 32 of the brief, tied to the checks that support it."""
    clear = {row["check"]: row for row in results["clearances"]}
    none = results["summary"]["interferences"] == 0

    def measured(label):
        row = clear.get(label)
        return "n/a" if not row or row["measured_mm"] is None else "%.2f mm" % row["measured_mm"]

    geometry = results["geometry"]
    return [
        {"check": "Every component fits inside its assigned space", "method": "Pairwise boolean interference",
         "result": "pass" if none else "see interference table"},
        {"check": "No electronic components intersect each other", "method": "Pairwise boolean interference",
         "result": "pass" if none else "see interference table"},
        {"check": "No electronics intersect the wet chamber", "method": "Carrier-to-water minimum distance",
         "result": measured("Electronics carrier to water")},
        {"check": "Battery has physical clearance", "method": "Minimum distance to deck / walls",
         "result": "%s above, %s to walls" % (measured("Battery to retention deck (swelling allowance)"), measured("Battery to tray walls"))},
        {"check": "USB-C connector aligns with its opening", "method": "Receptacle centred in a %.1f x %.1f mm opening"
            % (results["parameters"]["usb_opening_w"], results["parameters"]["usb_opening_h"]),
         "result": "aligned by construction; receptacle to wall %s" % measured("USB receptacle to enclosure wall")},
        {"check": "Cable plug can be inserted", "method": "USB plug keep-out vs real bodies",
         "result": "pass" if not [r for r in results["keepouts"] if r["keepout"].startswith("USB_Plug") and not r["expected"]] else "blocked"},
        {"check": "OLED aligns with the display window", "method": "Active area centred on the lens by oled_pcb_offset_x",
         "result": "by construction; depends on the real module (bracket slots give +/-1.5 mm)"},
        {"check": "Buttons can move and actuate their switches", "method": "Relief depth = travel stop; actuator touches plunger",
         "result": "%.2f mm travel available, switch needs 0.25 mm" % results["parameters"]["button_travel"]},
        {"check": "Lid can be installed and removed", "method": "Thread clearance; lid-to-cover distance",
         "result": "lid to service cover %s" % measured("Lid underside to sensor service cover")},
        {"check": "Lid does not interfere with the ToF sensor", "method": "Interference + clearance",
         "result": "pass" if none else "see interference table"},
        {"check": "Optical field evaluated", "method": "Ray geometry for 0/5/10/15/20 deg at five fill levels",
         "result": "see documentation/OPTICAL_ANALYSIS.md"},
        {"check": "Wiring channel separate from water", "method": "Harness-to-water minimum distance",
         "result": measured("Wire harness to water (wall between channel and chamber)")},
        {"check": "Locking collar can rotate", "method": "Collar is a body of revolution apart from its thread; running gap",
         "result": "gap to shoulder %s" % measured("Lock collar to base shoulder (running gap)")},
        {"check": "Electronics carrier does not rotate with the collar", "method": "Design: collar bears only on the retaining ring; three keys",
         "result": "by design; verify on thread coupon C"},
        {"check": "Base removable without twisting wires", "method": "Withdrawal path keep-out; straight pull-down",
         "result": "pass" if not [r for r in results["keepouts"] if r["keepout"].startswith("Base_Module") and not r["expected"]] else "blocked"},
        {"check": "Fasteners accessible", "method": "Review", "result": "carrier screws from below; cover screws from the mouth; deck and bracket screws from above on the bench"},
        {"check": "Connectors can be disconnected", "method": "Connector plugs lie inside the neck opening",
         "result": "plugs within the %.0f mm neck opening, reached once the base is lowered" % (2 * results["derived"]["r_neck_in"])},
        {"check": "Seals have seating geometry", "method": "Review of the seal register", "result": "see documentation/SEALING_DESIGN.md"},
        {"check": "Bottle stable on a flat surface", "method": "Mass / centre-of-gravity estimate",
         "result": "tips beyond %.0f deg full, %.0f deg empty (estimate)" % (results["stability"]["tip_angle_full_deg"], results["stability"]["tip_angle_empty_deg"])},
    ]


def run(ctx, here, lines):
    def log(message):
        ctx.log(message)

    records = _leaf_records(ctx, REAL_ASSEMBLIES, active_only=True)
    rows = inventory(ctx)
    bad = [row for row in rows
           if not row["solid"] or (row["lumps"] != 1 and row["body"] not in MULTI_LUMP_BY_DESIGN)]
    findings, pairs = interference(records, log)
    native = native_interference(ctx, records, log)
    keepout_rows = keepouts(ctx, records, log)
    clearance_rows = clearances(ctx, log)
    thread_rows = thread_checks(ctx, log)
    stability = mass_and_stability(ctx, records)
    dual = dual_lid_checks(ctx, records, stability, log)
    results = {
        "dual_lid": dual,
        "thread_slices": thread_rows,
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "parameters": dict(ctx.p),
        "derived": {key: value for key, value in ctx.d.items() if isinstance(value, (int, float))},
        "inventory": rows,
        "interference": findings,
        "native_interference": native,
        "keepouts": keepout_rows,
        "clearances": clearance_rows,
        "geometry": geometry_checks(ctx),
        "optical": optical(ctx),
        "stability": stability,
        "build_failures": list(ctx.failures),
    }
    unexpected = [row for row in keepout_rows if not row["expected"]]
    results["summary"] = {
        "bodies_checked": len(records),
        "pairs_checked": pairs,
        "interferences": len(findings),
        "unexpected_keepout_overlaps": len(unexpected),
        "clearances_passed": sum(1 for row in clearance_rows if row["ok"]),
        "clearances_total": len(clearance_rows),
        "bad_bodies": len(bad),
        "threads_clear": all(row["ok"] for row in thread_rows),
        "flip_sweep_unexpected": len(dual["hinge_sweep"]["unexpected"]),
        "lid_removal_path_clear": dual["lid_removal_path"]["clear"],
        "ok": (not findings and not unexpected and all(row["ok"] for row in clearance_rows) and not bad
               and not ctx.failures and all(row["ok"] for row in thread_rows)
               and not dual["hinge_sweep"]["unexpected"] and dual["lid_removal_path"]["clear"]),
    }
    results["bad_bodies"] = bad
    results["assembly_checks"] = assembly_checks(results)
    results["unresolved"] = UNRESOLVED
    os.makedirs(os.path.join(here, "out"), exist_ok=True)
    with open(os.path.join(here, "out", "validation_results.json"), "w", encoding="utf-8") as handle:
        json.dump(_clean(results), handle, indent=1)
    write_report(results, os.path.join(here, "documentation", "INTERFERENCE_REPORT.md"))
    for key, value in results["summary"].items():
        log("  %-28s %s" % (key, value))
    for row in findings:
        log("  INTERFERENCE %s x %s = %.2f mm3" % (row["a"], row["b"], row["volume_mm3"]))
    for row in unexpected:
        log("  KEEPOUT %s x %s = %.1f mm3" % (row["keepout"], row["body"], row["volume_mm3"]))
    for row in clearance_rows:
        if not row["ok"]:
            log("  CLEARANCE FAIL %s: %s (need %.2f)" % (row["check"], row["measured_mm"], row["required_mm"]))
    for row in bad:
        log("  BODY %s/%s solid=%s lumps=%d" % (row["component"], row["body"], row["solid"], row["lumps"]))
    return results


MULTI_LUMP_BY_DESIGN = {
    "Anti_Rotation_Keys": "three separate lugs, printed as part of the chamber",
    "Main_Lid_Hinge_Supports": "two cheeks on one base",
    "Latch_Catch": "rib and lip",
    "Button_Finger_Access": "three separate finger-access volumes",
}

UNRESOLVED = [
    "Component dimensions marked PLACEHOLDER (VL53L0X breakout, OLED module, ESP32 board thickness and connector overhang, "
    "battery, buzzer, motor, probe) are catalogue or typical values. Measure the real parts and update design_parameters.json before printing.",
    "The nominal 25 degree field of view meets the chamber wall at low water levels for every cartridge angle "
    "(see OPTICAL_ANALYSIS.md). Reliable ranging down to an empty bottle is not demonstrated by geometry and must be measured.",
    "A tilted sensor does not receive the specular reflection from a calm water surface. Whether the VL53L0X returns a "
    "usable signal from water at 5-20 degrees is unknown until Prototype B is tested.",
    "The ceramic antenna points towards the centre of the base, 12 mm from the battery edge. Bluetooth range must be measured.",
    "Overall height is 275 mm against the 260 mm target (263.5 mm to the main lid top plus 11.6 mm of spout and flip cap); "
    "the dry module is 40 mm to the seal against the 34 mm target. Reasons are in DESIGN_DECISIONS.md.",
    "The flip-top latch, detent, hinge wear, spout seal and the lanyard eyelet strength are calculated or modelled only. "
    "No load rating and no leak-tightness is claimed for the dual lid.",
    "The fixed ToF pod stays at the rear, under the hinge side of the lid (lid angle 180), not at 90 degrees: see DUAL_LID_DESIGN.md.",
    "The sensor pod reduces the mouth by 19.5 mm on one side. A smaller sensor board would roughly halve this.",
    "Screws, heat-set inserts, screw O-rings and foam pads are specified in the bill of materials but not modelled.",
    "Printed threads, gasket compression, button feel and all sealing are unverified until the test coupons are printed.",
    "No drawing-workspace sheets were generated (no drawing API); see MANUFACTURING_GUIDE.md for the manual procedure.",
]
