"""Exports: native archive, STEP, STL, test coupons and viewport images.

Printable parts, flexible parts (seals) and reference electronics are exported
to separate folders.  Construction geometry (optical field, keep-outs, water)
is never written to an STL.

Technical drawing sheets cannot be created through the Fusion API; the images
here are viewport captures (elevations, section analyses, exploded view).  The
manual drawing procedure is in documentation/MANUFACTURING_GUIDE.md.
"""
import math
import os
import traceback

import adsk.core
import adsk.fusion

from . import cadkit as ck
from . import dual_lid
from . import parameters

PRINT_ASSEMBLY = "08_PRINT_AND_TEST_PARTS"

# (component path, body name or None for the first body, file stem)
RIGID_PRINTS = [
    ("01_DUAL_LID_ASSEMBLY/Hinge_Retention_Features", "Hinge_Pin_Retaining_Plug", "01_hinge_pin_retaining_plug"),
    ("02_UPPER_SENSOR_ASSEMBLY/Stationary_Sensor_Collar", None, "02_stationary_sensor_collar"),
    ("02_UPPER_SENSOR_ASSEMBLY/Sensor_Service_Cover", "Sensor_Service_Cover", "02_sensor_service_cover"),
    ("03_WATER_CHAMBER/Dry_Wiring_Conduit", "Conduit_Cover", "03_conduit_cover"),
    ("03_WATER_CHAMBER/Temperature_Probe_Seal", "Probe_Gland_Ring", "03_probe_gland_ring"),
    ("04_BASE_MECHANICAL_ASSEMBLY/Rotating_Locking_Collar", None, "04_rotating_locking_collar"),
    ("04_BASE_MECHANICAL_ASSEMBLY/Collar_Retaining_Ring", None, "04_collar_retaining_ring"),
    ("04_BASE_MECHANICAL_ASSEMBLY/Nonrotating_Base_Enclosure", None, "04_nonrotating_base_enclosure"),
    ("04_BASE_MECHANICAL_ASSEMBLY/Internal_Electronics_Carrier", None, "04_internal_electronics_carrier"),
    ("05_USER_INTERFACE/OLED_Mounting_Bracket", None, "05_oled_mounting_bracket"),
    ("05_USER_INTERFACE/UP_Button", "UP_Button_Cap", "05_button_cap_up"),
    ("05_USER_INTERFACE/DOWN_Button", "DOWN_Button_Cap", "05_button_cap_down"),
    ("05_USER_INTERFACE/OK_Button", "OK_Button_Cap", "05_button_cap_ok"),
    ("05_USER_INTERFACE/UP_Button", "UP_Button_Actuator", "05_button_actuator_x3"),
    ("06_ELECTRONICS/ESP32_Mounting_Bracket", None, "06_esp32_mounting_bracket"),
    ("06_ELECTRONICS/Battery_Tray", None, "06_battery_retention_deck"),
    ("06_ELECTRONICS/Buzzer_Mount", None, "06_buzzer_mount"),
    ("06_ELECTRONICS/Motor_Mount", None, "06_motor_mount"),
]
FLEXIBLE_PARTS = [
    ("01_DUAL_LID_ASSEMBLY/Main_Lid_Gasket", None, "main_lid_gasket"),
    ("01_DUAL_LID_ASSEMBLY/Flip_Top_Seal", None, "flip_top_seal"),
    ("01_DUAL_LID_ASSEMBLY/Optional_Air_Vent_Seal", None, "air_vent_seal_pad"),
    ("02_UPPER_SENSOR_ASSEMBLY/Optical_Window_Seal", None, "optical_window_seal"),
    ("02_UPPER_SENSOR_ASSEMBLY/Sensor_Service_Cover", "Sensor_Cover_Gasket", "sensor_cover_gasket"),
    ("04_BASE_MECHANICAL_ASSEMBLY/Base_Seal", None, "base_seal"),
    ("05_USER_INTERFACE/Button_Membrane", None, "button_membrane"),
    ("05_USER_INTERFACE/Display_Gasket", None, "display_gasket"),
    ("06_ELECTRONICS/USB_C_Protective_Cover", None, "usb_c_protective_cover"),
]
STEP_COMPONENTS = list(dict.fromkeys([path for path, _body, _stem in RIGID_PRINTS] + [
    "03_WATER_CHAMBER/Main_Water_Vessel", "03_WATER_CHAMBER/Permanent_Chamber_Floor",
]))
SUB_ASSEMBLIES = ["01_DUAL_LID_ASSEMBLY", "02_UPPER_SENSOR_ASSEMBLY", "03_WATER_CHAMBER",
                  "04_BASE_MECHANICAL_ASSEMBLY", "05_USER_INTERFACE", "06_ELECTRONICS"]


def _body(ctx, path, name=None):
    for body in ctx.leaf_bodies(path):
        if name is None or body.name == name:
            return body
    raise KeyError("%s / %s" % (path, name))


def build_print_bodies(ctx):
    """Merged print bodies and test coupons, derived from the real parts (kept hidden in the design)."""
    d, p = ctx.d, ctx.p
    identity = adsk.core.Matrix3D.create()
    assembly_occ = ctx.top.occurrences.addNewComponent(identity)
    assembly_occ.component.name = PRINT_ASSEMBLY
    ctx.occurrences[PRINT_ASSEMBLY] = assembly_occ

    def source(path, name=None):
        return ck.copy(_body(ctx, path, name))

    vessel = "03_WATER_CHAMBER/Main_Water_Vessel"
    floor = "03_WATER_CHAMBER/Permanent_Chamber_Floor"
    keys = "04_BASE_MECHANICAL_ASSEMBLY/Anti_Rotation_Keys"
    enclosure = "04_BASE_MECHANICAL_ASSEMBLY/Nonrotating_Base_Enclosure"
    collar = "02_UPPER_SENSOR_ASSEMBLY/Stationary_Sensor_Collar"

    lid = "01_DUAL_LID_ASSEMBLY/"
    main_lid = ck.union(
        source(lid + "Main_Removable_Lid", "Main_Removable_Lid"), source(lid + "Main_Lid_Thread"),
        source(lid + "Drinking_Spout"), source(lid + "Main_Removable_Lid", "Main_Lid_Hinge_Supports"),
        source(lid + "Main_Removable_Lid", "Latch_Catch"), source(lid + "Hinge_Opening_Stop"),
        source(lid + "Integrated_Lanyard_Eyelet"), source(lid + "Optional_Air_Vent"),
        source(lid + "Hinge_Retention_Features", "Hinge_Detent_Bump_Left"),
        source(lid + "Hinge_Retention_Features", "Hinge_Detent_Bump_Right"))
    flip_lid = ck.union(source(lid + "Flip_Top_Lid"), source(lid + "Flip_Top_Thumb_Tab"),
                        source(lid + "Flip_Top_Latch"), source(lid + "Hinge_Knuckles"))
    solids = {
        "Main_Lid_Print": main_lid,
        "Flip_Top_Lid_Print": flip_lid,
        "Coupon_L1_Hinge_And_Latch": ck.common(ck.copy(main_lid), ck.box(-20.0, 20.0, d.cap_front_y - 4.0, d.hinge_y + 12.0,
                                                                         d.z_lid_under, d.z_cap1 + 2.0)),
        "Coupon_L2_Lanyard_Eyelet_Pull_Test": ck.common(ck.copy(main_lid), ck.moved(
            ck.box(d.r_o - 9.0, d.r_o + 14.0, -16.0, 16.0, d.z_sh - 1.0, d.z_top + 1.0), about_z_deg=d.lanyard_azimuth)),
        "Chamber_Monolithic_Print": ck.union(source(vessel), source(floor), source(keys)),
        "Coupon_C1_Chamber_Thread_Ring": ck.common(ck.union(source(floor), source(keys)),
                                                    ck.ztube(d.z_skirt0 - 1, d.z_floor, d.r_pocket - 4.0, d.r_o + 5)),
        "Coupon_C2_Base_Neck_And_Key_Slots": ck.common(source(enclosure),
                                                       ck.zcyl(0, 0, d.z_roof - 1.6, d.z_land + 1, d.r_o + 5)),
        "Coupon_C3_Lid_Thread_Neck": ck.common(source(collar), ck.zcyl(0, 0, d.z_sh - 5.0, d.z_rim + 1, d.r_o + 5)),
        "Coupon_A1_Front_UI_Panel": ck.common(source(enclosure),
                                              ck.box(-25.0, 25.0, -(d.r_o + 2), d.y_pad + 2.5, -1.0, d.z_shoulder + 1)),
        "Coupon_A2_USB_Port": ck.common(source(enclosure),
                                        ck.box(d.r_base_in - 6.0, d.r_o + 2, -14.0, 14.0, -1.0, d.usb_z + 9.0)),
    }
    ctx.print_bodies = {}
    for name, solid in solids.items():
        leaf_occ = assembly_occ.component.occurrences.addNewComponent(identity)
        leaf_occ.component.name = name
        body = ck.add_base_body(leaf_occ.component, solid, name + "_solid", name)
        ctx.paint(body, "carrier", ctx.CARRIER)
        ctx.print_bodies[name] = body
        ctx.components[PRINT_ASSEMBLY + "/" + name] = leaf_occ.component
        ctx.occurrences[PRINT_ASSEMBLY + "/" + name] = leaf_occ
    assembly_occ.isLightBulbOn = False


def _stl(manager, body, path, log):
    options = manager.createSTLExportOptions(body, path)
    options.meshRefinement = adsk.fusion.MeshRefinementSettings.MeshRefinementHigh
    options.sendToPrintUtility = False
    ok = manager.execute(options)
    if not ok or not os.path.exists(path):
        raise RuntimeError("STL export failed: " + path)
    log("  stl  %-55s %7.1f kB" % (os.path.relpath(path, os.path.dirname(os.path.dirname(path))), os.path.getsize(path) / 1024.0))


def export_cad(ctx, here, lines):
    log = ctx.log
    out = os.path.join(here, "out")
    for folder in ("fusion", "step", "step/parts", "stl", "stl/cartridges", "stl/coupons", "stl/flexible", "drawings", "renders"):
        os.makedirs(os.path.join(out, folder), exist_ok=True)
    manager = ctx.design.exportManager
    failures = []

    def attempt(label, function):
        try:
            function()
        except Exception as error:
            failures.append(label)
            log("  EXPORT FAILED %s: %s" % (label, str(error).splitlines()[0]))

    attempt("print bodies and coupons", lambda: build_print_bodies(ctx))

    for path, name, stem in RIGID_PRINTS:
        attempt(stem, lambda path=path, name=name, stem=stem: _stl(
            manager, _body(ctx, path, name), os.path.join(out, "stl", stem + ".stl"), log))
    for angle in parameters.CARTRIDGE_ANGLES:
        path = "02_UPPER_SENSOR_ASSEMBLY/ToF_Cartridge_%ddeg" % angle
        attempt("cartridge %d" % angle, lambda path=path, angle=angle: _stl(
            manager, _body(ctx, path), os.path.join(out, "stl", "cartridges", "tof_cartridge_%02ddeg.stl" % angle), log))
    for path, name, stem in FLEXIBLE_PARTS:
        attempt(stem, lambda path=path, name=name, stem=stem: _stl(
            manager, _body(ctx, path, name), os.path.join(out, "stl", "flexible", stem + ".stl"), log))
    for name, body in getattr(ctx, "print_bodies", {}).items():
        folder = "coupons" if name.startswith("Coupon") else ""
        stem = {"Chamber_Monolithic_Print": "03_chamber_monolithic_vessel_floor_keys",
                "Main_Lid_Print": "01_main_lid_with_spout_hinge_supports_eyelet",
                "Flip_Top_Lid_Print": "01_flip_top_lid_with_knuckle_tab_latch"}.get(name, name.lower())
        attempt(name, lambda body=body, folder=folder, stem=stem: _stl(
            manager, body, os.path.join(out, "stl", folder, stem + ".stl"), log))

    def step(component, filename):
        path = os.path.join(out, "step", filename)
        options = manager.createSTEPExportOptions(path, component)
        if not manager.execute(options) or not os.path.exists(path):
            raise RuntimeError("STEP export failed: " + path)
        log("  step %-55s %7.1f kB" % (filename, os.path.getsize(path) / 1024.0))

    attempt("step assembly", lambda: step(ctx.top, "SMART_WATER_BOTTLE_V4_full_with_reference_geometry.step"))
    for name in SUB_ASSEMBLIES:
        attempt("step " + name, lambda name=name: step(ctx.occurrences[name].component, name + ".step"))
    for path in STEP_COMPONENTS:
        leaf = path.split("/")[-1]
        attempt("step " + leaf, lambda path=path, leaf=leaf: step(ctx.components[path], os.path.join("parts", leaf + ".step")))
    for name in ("Chamber_Monolithic_Print", "Main_Lid_Print", "Flip_Top_Lid_Print"):
        attempt("step " + name, lambda name=name: step(ctx.components[PRINT_ASSEMBLY + "/" + name],
                                                       os.path.join("parts", name + ".step")))

    def archive():
        path = os.path.join(out, "fusion", "SMART_WATER_BOTTLE_V4.f3d")
        if os.path.exists(path):
            os.remove(path)
        if not manager.execute(manager.createFusionArchiveExportOptions(path)) or not os.path.exists(path):
            raise RuntimeError("archive export failed")
        log("  f3d  %-55s %7.1f kB" % ("SMART_WATER_BOTTLE_V4.f3d", os.path.getsize(path) / 1024.0))

    attempt("fusion archive", archive)
    log("export failures: %s" % (failures or "none"))
    return not failures


# ----------------------------------------------------------------------------- images
EXPLODE = {
    # leaf path -> (dx, dy, dz) in mm
    "01_DUAL_LID_ASSEMBLY/Main_Removable_Lid": (0, 0, 80), "01_DUAL_LID_ASSEMBLY/Main_Lid_Thread": (0, 0, 80),
    "01_DUAL_LID_ASSEMBLY/Drinking_Spout": (0, 0, 80), "01_DUAL_LID_ASSEMBLY/Hinge_Opening_Stop": (0, 0, 80),
    "01_DUAL_LID_ASSEMBLY/Integrated_Lanyard_Eyelet": (0, 0, 80), "01_DUAL_LID_ASSEMBLY/Optional_Air_Vent": (0, 0, 80),
    "01_DUAL_LID_ASSEMBLY/Main_Lid_Gasket": (0, 0, 62),
    "01_DUAL_LID_ASSEMBLY/Hinge_Pin": (-34, 0, 80), "01_DUAL_LID_ASSEMBLY/Hinge_Retention_Features": (30, 0, 80),
    "01_DUAL_LID_ASSEMBLY/Flip_Top_Lid": (0, 0, 112), "01_DUAL_LID_ASSEMBLY/Flip_Top_Thumb_Tab": (0, 0, 112),
    "01_DUAL_LID_ASSEMBLY/Flip_Top_Latch": (0, 0, 112), "01_DUAL_LID_ASSEMBLY/Hinge_Knuckles": (0, 0, 112),
    "01_DUAL_LID_ASSEMBLY/Flip_Top_Seal": (0, 0, 98), "01_DUAL_LID_ASSEMBLY/Optional_Air_Vent_Seal": (0, 0, 98),
    "02_UPPER_SENSOR_ASSEMBLY/Sensor_Service_Cover": (0, 0, 48),
    "02_UPPER_SENSOR_ASSEMBLY/ToF_Cartridge_ACTIVE": (0, 0, 34),
    "02_UPPER_SENSOR_ASSEMBLY/VL53L0X_Reference": (0, 0, 34), "02_UPPER_SENSOR_ASSEMBLY/Optical_Window": (0, 0, 34),
    "02_UPPER_SENSOR_ASSEMBLY/Optical_Window_Seal": (0, 0, 24),
    "02_UPPER_SENSOR_ASSEMBLY/Stationary_Sensor_Collar": (0, 0, 12), "02_UPPER_SENSOR_ASSEMBLY/Optional_Hall_Sensor": (0, 0, 12),
    "03_WATER_CHAMBER/Dry_Wiring_Conduit": (0, 16, 0),
    "04_BASE_MECHANICAL_ASSEMBLY/Base_Seal": (0, 0, -14),
    "04_BASE_MECHANICAL_ASSEMBLY/Rotating_Locking_Collar": (0, 0, -30),
    "04_BASE_MECHANICAL_ASSEMBLY/Collar_Retaining_Ring": (0, 0, -22),
    "04_BASE_MECHANICAL_ASSEMBLY/Nonrotating_Base_Enclosure": (0, 0, -52),
    "04_BASE_MECHANICAL_ASSEMBLY/Internal_Electronics_Carrier": (0, 0, -108), "04_BASE_MECHANICAL_ASSEMBLY/Carrier_Seal": (0, 0, -108),
    "05_USER_INTERFACE/Display_Window": (0, -22, -52), "05_USER_INTERFACE/Display_Gasket": (0, -14, -52),
    "05_USER_INTERFACE/Button_Membrane": (0, -14, -52),
    "05_USER_INTERFACE/UP_Button": (0, -22, -52), "05_USER_INTERFACE/DOWN_Button": (0, -22, -52), "05_USER_INTERFACE/OK_Button": (0, -22, -52),
    "05_USER_INTERFACE/OLED_Module": (0, 0, -108), "05_USER_INTERFACE/OLED_Mounting_Bracket": (0, 0, -108),
    "05_USER_INTERFACE/Button_Switch_Carrier": (0, 0, -108),
    "06_ELECTRONICS/USB_C_Protective_Cover": (18, 0, -52), "06_ELECTRONICS/Acoustic_Vent_Membrane": (-12, 2, -52),
    "06_ELECTRONICS/Wire_Harness": (0, 30, 0),
}
EXPLODE_DEFAULT = {"06_ELECTRONICS": (0, 0, -108)}


class Studio:
    """Viewport control for repeatable captures."""

    def __init__(self, ctx, folder, log):
        self.ctx = ctx
        self.app = adsk.core.Application.get()
        self.viewport = self.app.activeViewport
        self.folder = folder
        self.log = log
        self.saved = []
        self.failed = []
        self.assemblies = [name for name in ctx.occurrences if "/" not in name]

    # ---- visibility ----
    def show_only(self, assemblies, hide_leaves=(), show_leaves=()):
        ctx = self.ctx
        for name in self.assemblies:
            ctx.occurrences[name].isLightBulbOn = name in assemblies
        active = "02_UPPER_SENSOR_ASSEMBLY/ToF_Cartridge_%ddeg" % int(round(ctx.p.tof_angle))
        for path, occurrence in ctx.occurrences.items():
            if "/" not in path:
                continue
            visible = True
            if "ToF_Cartridge_" in path:
                visible = path == active
            if path.startswith("07_"):
                visible = path in show_leaves
            if path in hide_leaves:
                visible = False
            occurrence.isLightBulbOn = visible

    def product(self, hide_leaves=(), show_leaves=(), extra=()):
        real = ["01_DUAL_LID_ASSEMBLY", "02_UPPER_SENSOR_ASSEMBLY", "03_WATER_CHAMBER", "04_BASE_MECHANICAL_ASSEMBLY",
                "05_USER_INTERFACE", "06_ELECTRONICS"]
        if show_leaves:
            real.append("07_CONSTRUCTION_GEOMETRY")
        self.show_only(real + list(extra), hide_leaves, show_leaves)

    # ---- camera ----
    def camera(self, direction, target, extent, up=(0, 0, 1)):
        camera = self.viewport.camera
        camera.isSmoothTransition = False
        camera.cameraType = adsk.core.CameraTypes.OrthographicCameraType
        length = math.sqrt(sum(v * v for v in direction))
        unit = [v / length for v in direction]
        camera.target = ck.pt(*target)
        camera.eye = ck.pt(target[0] + unit[0] * 900.0, target[1] + unit[1] * 900.0, target[2] + unit[2] * 900.0)
        camera.upVector = ck.vec(*up)
        camera.viewExtents = extent * ck.MM
        camera.isFitView = False
        self.viewport.camera = camera
        adsk.doEvents()

    def shoot(self, name, width=1500, height=1500):
        path = os.path.join(self.folder, name + ".png")
        try:
            self.viewport.refresh()
            adsk.doEvents()
            if self.viewport.saveAsImageFile(path, width, height) and os.path.exists(path):
                self.saved.append(name)
                return
        except Exception as error:
            self.log("  image %s failed: %s" % (name, str(error).splitlines()[0]))
        self.failed.append(name)

    # ---- section analysis ----
    def section(self, plane, distance_mm=0.0, flip=False):
        analyses = self.ctx.design.analyses.sectionAnalyses
        section_input = analyses.createInput(plane, distance_mm * ck.MM)
        if flip:
            section_input.flip = True
        return analyses.add(section_input)

    def end_section(self, analysis):
        """Remove a section analysis and make sure its plane glyph is gone before the next capture."""
        try:
            analysis.isLightBulbOn = False
        except Exception:
            pass
        analysis.deleteMe()
        adsk.doEvents()
        self.viewport.refresh()
        adsk.doEvents()

    # ---- temporary occurrence moves ----
    def move(self, offsets):
        for path, (dx, dy, dz) in offsets.items():
            matrix = adsk.core.Matrix3D.create()
            matrix.translation = adsk.core.Vector3D.create(dx * ck.MM, dy * ck.MM, dz * ck.MM)
            self.ctx.root_occurrence(path).transform2 = matrix
        adsk.doEvents()

    def restore(self, offsets):
        for path in offsets:
            self.ctx.root_occurrence(path).transform2 = adsk.core.Matrix3D.create()
        snapshots = self.ctx.design.snapshots
        if snapshots.hasPendingSnapshot:
            snapshots.revertPendingSnapshot()
        adsk.doEvents()


def explode_offsets(ctx):
    active = "02_UPPER_SENSOR_ASSEMBLY/ToF_Cartridge_%ddeg" % int(round(ctx.p.tof_angle))
    offsets = {}
    for path in ctx.occurrences:
        if "/" not in path or path.startswith("07_") or path.startswith("08_"):
            continue
        if "ToF_Cartridge_" in path and path != active:
            continue
        key = "02_UPPER_SENSOR_ASSEMBLY/ToF_Cartridge_ACTIVE" if path == active else path
        offset = EXPLODE.get(key, EXPLODE_DEFAULT.get(path.split("/")[0]))
        if offset:
            offsets[path] = offset
    return offsets


def export_images(ctx, here, lines):
    log = ctx.log
    d, p = ctx.d, ctx.p
    folder = os.path.join(here, "out", "renders")
    os.makedirs(folder, exist_ok=True)
    studio = Studio(ctx, folder, log)
    root = ctx.root
    mid = d.total_height / 2.0
    whole = (0.0, 0.0, mid)
    whole_extent = d.total_height * 1.12
    base_target = (0.0, 0.0, 22.0)
    top_target = (0.0, 12.0, d.z_sh - 4.0)
    carrier_leaves = ["04_BASE_MECHANICAL_ASSEMBLY/Internal_Electronics_Carrier", "04_BASE_MECHANICAL_ASSEMBLY/Carrier_Seal",
                      "05_USER_INTERFACE/OLED_Module", "05_USER_INTERFACE/OLED_Mounting_Bracket",
                      "05_USER_INTERFACE/Button_Switch_Carrier"] + [
        path for path in ctx.occurrences if path.startswith("06_ELECTRONICS/")
        and path.split("/")[1] not in ("USB_C_Protective_Cover", "Acoustic_Vent_Membrane", "Wire_Harness")]

    def run(label, function):
        try:
            function()
        except Exception:
            studio.failed.append(label)
            log("  view %s failed: %s" % (label, traceback.format_exc().strip().splitlines()[-1]))

    # ------------------------------------------------------------------ overall product
    def overall():
        studio.product()
        for name, direction, up in (("01_front_elevation", (0, -1, 0), (0, 0, 1)), ("02_rear_elevation", (0, 1, 0), (0, 0, 1)),
                                    ("03_left_elevation", (-1, 0, 0), (0, 0, 1)), ("04_right_elevation", (1, 0, 0), (0, 0, 1))):
            studio.camera(direction, whole, whole_extent * 0.55, up)
            studio.shoot(name, 1100, 2000)
        studio.camera((0, 0, 1), (0, 0, d.z_top), 118.0, (0, 1, 0))
        studio.shoot("05_top_view", 1400, 1400)
        studio.camera((0, 0, -1), (0, 0, 0), 118.0, (0, 1, 0))
        studio.shoot("06_bottom_view", 1400, 1400)
        studio.camera((1.0, -1.25, 0.75), whole, whole_extent * 0.68, (0, 0, 1))
        studio.shoot("07_assembled_isometric", 1300, 2000)
        studio.camera((-1.0, 1.25, 0.75), whole, whole_extent * 0.68, (0, 0, 1))
        studio.shoot("08_assembled_isometric_rear", 1300, 2000)

    def exploded():
        studio.product()
        offsets = explode_offsets(ctx)
        studio.move(offsets)
        try:
            studio.camera((1.0, -1.25, 0.6), (0, 0, mid - 15.0), d.total_height * 1.2, (0, 0, 1))
            studio.shoot("09_exploded_isometric", 1500, 2400)
            studio.camera((-1.0, 1.25, 0.6), (0, 0, mid - 15.0), d.total_height * 1.2, (0, 0, 1))
            studio.shoot("10_exploded_isometric_rear", 1500, 2400)
        finally:
            studio.restore(offsets)

    # ------------------------------------------------------------------ upper sensor assembly
    def upper():
        hide_lid = [path for path in ctx.occurrences if path.startswith("01_DUAL_LID_ASSEMBLY/")]
        studio.product(hide_leaves=hide_lid)
        studio.camera((0, 0, 1), (0, 0, d.z_rim), 112.0, (0, 1, 0))
        studio.shoot("20_sensor_rim_top_view_lid_removed", 1500, 1500)
        studio.product(hide_leaves=hide_lid + ["02_UPPER_SENSOR_ASSEMBLY/Sensor_Service_Cover"])
        studio.camera((0.35, -1.0, 1.1), (0, 22.0, d.z_rim - 6.0), 78.0, (0, 0, 1))
        studio.shoot("21_sensor_pod_cover_removed", 1600, 1300)
        # cartridge alone with sensor and window
        studio.show_only(["02_UPPER_SENSOR_ASSEMBLY"], hide_leaves=[
            "02_UPPER_SENSOR_ASSEMBLY/Stationary_Sensor_Collar", "02_UPPER_SENSOR_ASSEMBLY/Sensor_Service_Cover",
            "02_UPPER_SENSOR_ASSEMBLY/Optional_Hall_Sensor"])
        studio.camera((0.7, -1.0, 0.8), (0, d.r_s, d.z_sensor + 3.0), 46.0, (0, 0, 1))
        studio.shoot("22_sensor_cartridge_detail", 1600, 1300)
        studio.camera((0.5, -0.8, -1.0), (0, d.r_s, d.z_sensor + 2.0), 46.0, (0, 0, 1))
        studio.shoot("23_sensor_cartridge_underside_window", 1600, 1300)
        # lid removal
        studio.product()
        lift = {path: (0, 0, 55) for path in hide_lid}
        studio.move(lift)
        try:
            studio.camera((1.0, -1.2, 0.55), (0, 0, d.z_sh + 12.0), 150.0, (0, 0, 1))
            studio.shoot("26_lid_removal_illustration", 1500, 1500)
        finally:
            studio.restore(lift)

    def upper_sections():
        studio.product()
        analysis = studio.section(root.yZConstructionPlane, 0.0)
        try:
            studio.camera((1, 0, 0), (0, 0, mid), whole_extent * 0.55, (0, 0, 1))
            studio.shoot("40_section_longitudinal_tof_and_wiring_channel", 1100, 2000)
            studio.camera((1, 0, 0), (0, d.r_s + 2.0, d.z_sensor + 3.0), 44.0, (0, 0, 1))
            studio.shoot("24_section_sensor_inclination_and_window_seal", 1700, 1300)
            studio.camera((1, 0, 0), (0, d.r_s + 6.0, d.z_sensor - 4.0), 80.0, (0, 0, 1))
            studio.shoot("27_section_wiring_channel_entrance", 1600, 1500)
            studio.camera((1, 0, 0), (0, 0, 24.0), 104.0, (0, 0, 1))
            studio.shoot("42_section_oled_and_button_assembly", 1700, 1300)
            studio.camera((1, 0, 0), (0, -38.0, 17.0), 36.0, (0, 0, 1))
            studio.shoot("34_section_button_and_oled_window_detail", 1500, 1700)
            studio.camera((1, 0, 0), (0, 40.0, 40.0), 34.0, (0, 0, 1))
            studio.shoot("35_section_locking_collar_and_base_seal", 1600, 1500)
            # optical field
            studio.product(show_leaves=["07_CONSTRUCTION_GEOMETRY/ToF_Optical_Field", "07_CONSTRUCTION_GEOMETRY/Water_Maximum_Fill"])
            studio.camera((1, 0, 0), (0, 0, mid), whole_extent * 0.55, (0, 0, 1))
            studio.shoot("25_optical_field_of_view", 1100, 2000)
        finally:
            studio.end_section(analysis)

    # ------------------------------------------------------------------ base assembly
    def base_exterior():
        studio.product()
        studio.camera((0, -1, 0), base_target, 104.0, (0, 0, 1))
        studio.shoot("30_base_front_oled_and_buttons", 1700, 1100)
        studio.camera((1, 0, 0), base_target, 104.0, (0, 0, 1))
        studio.shoot("31_base_right_usb_c", 1700, 1100)
        studio.camera((0, 1, 0), base_target, 104.0, (0, 0, 1))
        studio.shoot("32_base_rear", 1700, 1100)
        studio.camera((-1, 0, 0), base_target, 104.0, (0, 0, 1))
        studio.shoot("33_base_left_acoustic_ports", 1700, 1100)
        studio.camera((0.9, -1.2, 0.45), base_target, 112.0, (0, 0, 1))
        studio.shoot("36_base_isometric_front_right", 1700, 1300)

    def base_internal():
        # top-down with the chamber removed
        studio.show_only(["04_BASE_MECHANICAL_ASSEMBLY", "05_USER_INTERFACE", "06_ELECTRONICS"],
                         hide_leaves=["04_BASE_MECHANICAL_ASSEMBLY/Anti_Rotation_Keys", "06_ELECTRONICS/Wire_Harness"])
        studio.camera((0, 0, 1), (0, 0, 30.0), 106.0, (0, 1, 0))
        studio.shoot("37_base_top_down_chamber_removed", 1500, 1500)
        # internal layout: enclosure, collar and ring hidden
        hidden = ["04_BASE_MECHANICAL_ASSEMBLY/Nonrotating_Base_Enclosure", "04_BASE_MECHANICAL_ASSEMBLY/Rotating_Locking_Collar",
                  "04_BASE_MECHANICAL_ASSEMBLY/Collar_Retaining_Ring", "04_BASE_MECHANICAL_ASSEMBLY/Base_Seal",
                  "04_BASE_MECHANICAL_ASSEMBLY/Anti_Rotation_Keys", "06_ELECTRONICS/Wire_Harness",
                  "06_ELECTRONICS/USB_C_Protective_Cover", "06_ELECTRONICS/Acoustic_Vent_Membrane",
                  "05_USER_INTERFACE/Display_Window", "05_USER_INTERFACE/Display_Gasket", "05_USER_INTERFACE/Button_Membrane",
                  "05_USER_INTERFACE/UP_Button", "05_USER_INTERFACE/DOWN_Button", "05_USER_INTERFACE/OK_Button"]
        studio.show_only(["04_BASE_MECHANICAL_ASSEMBLY", "05_USER_INTERFACE", "06_ELECTRONICS"], hide_leaves=hidden)
        studio.camera((0, 0, 1), (0, 0, 20.0), 100.0, (0, 1, 0))
        studio.shoot("38_internal_electronics_layout_plan", 1500, 1500)
        studio.camera((0.8, -1.0, 0.9), (0, 0, 12.0), 112.0, (0, 0, 1))
        studio.shoot("39_internal_electronics_layout_isometric", 1700, 1400)
        studio.camera((-0.9, 1.0, 0.9), (0, 0, 12.0), 112.0, (0, 0, 1))
        studio.shoot("39b_internal_electronics_layout_isometric_rear", 1700, 1400)
        # battery detail: deck and driver hidden
        studio.show_only(["04_BASE_MECHANICAL_ASSEMBLY", "05_USER_INTERFACE", "06_ELECTRONICS"], hide_leaves=hidden + [
            "06_ELECTRONICS/Battery_Tray", "06_ELECTRONICS/Driver_Circuit_Envelope"])
        studio.camera((-0.3, -1.0, 1.3), (p.batt_center_x, 0, 8.0), 90.0, (0, 0, 1))
        studio.shoot("43_battery_tray_detail_deck_removed", 1700, 1400)
        # carrier removal illustration
        studio.product()
        drop = {path: (0, 0, -62) for path in carrier_leaves}
        studio.move(drop)
        try:
            studio.camera((0.9, -1.2, 0.35), (0, 0, -6.0), 190.0, (0, 0, 1))
            studio.shoot("46_electronics_carrier_removal_illustration", 1600, 1700)
        finally:
            studio.restore(drop)
        # base module removal from the chamber
        studio.product()
        base_paths = [path for path in ctx.occurrences if "/" in path and (
            path.startswith("04_") or path.startswith("05_") or path.startswith("06_"))
            and path.split("/")[1] not in ("Anti_Rotation_Keys", "Wire_Harness", "Rotating_Locking_Collar")]
        lower = {path: (0, 0, -60) for path in base_paths}
        lower["04_BASE_MECHANICAL_ASSEMBLY/Rotating_Locking_Collar"] = (0, 0, -64)
        studio.move(lower)
        try:
            studio.camera((-0.8, 1.2, 0.3), (0, 0, 10.0), 200.0, (0, 0, 1))
            studio.shoot("47_base_module_removal_illustration", 1600, 1700)
        finally:
            studio.restore(lower)

    def base_sections():
        studio.product()
        analysis = studio.section(root.xZConstructionPlane, 0.0)
        try:
            # this section keeps the front half, so it is viewed from the rear: +X (USB side) is on the left
            studio.camera((0, 1, 0), (0, 0, 24.0), 104.0, (0, 0, 1))
            studio.shoot("44_section_esp32_usb_c_alignment_viewed_from_rear", 1700, 1300)
            studio.camera((0, 1, 0), (38.0, 0, 13.0), 36.0, (0, 0, 1))
            studio.shoot("45_section_usb_c_port_detail_viewed_from_rear", 1600, 1500)
            studio.camera((0, 1, 0), (41.0, 0, 38.0), 30.0, (0, 0, 1))
            studio.shoot("48_section_threaded_lower_interface_viewed_from_rear", 1600, 1500)
            studio.camera((0, 1, 0), (0, 0, mid), whole_extent * 0.55, (0, 0, 1))
            studio.shoot("49_section_longitudinal_usb_plane_viewed_from_rear", 1100, 2000)
        finally:
            studio.end_section(analysis)
        # probe plane
        planes = root.constructionPlanes
        plane_input = planes.createInput()
        plane_input.setByAngle(root.zConstructionAxis, adsk.core.ValueInput.createByString("%s deg" % repr(p.probe_angle - 90.0)),
                               root.yZConstructionPlane)
        probe_plane = planes.add(plane_input)
        probe_plane.name = "Section_Plane_Temperature_Probe"
        probe_plane.isLightBulbOn = False
        analysis = studio.section(probe_plane, 0.0)
        try:
            angle = math.radians(p.probe_angle - 90.0)
            direction = (math.cos(angle), math.sin(angle), 0.0)
            studio.camera(direction, (d.probe_x / 2.0, d.probe_y / 2.0, 34.0), 110.0, (0, 0, 1))
            studio.shoot("41_section_temperature_probe_feedthrough", 1700, 1400)
            studio.camera((-direction[0], -direction[1], 0.0), (d.probe_x / 2.0, d.probe_y / 2.0, 34.0), 110.0, (0, 0, 1))
            studio.shoot("41b_section_temperature_probe_feedthrough_reverse", 1700, 1400)
        finally:
            studio.end_section(analysis)
        # horizontal sections
        for name, z in (("50_cross_section_electronics_z%02d" % int(round(d.usb_z)), d.usb_z),
                        ("51_cross_section_electronics_z%02d" % int(round(p.oled_center_z)), p.oled_center_z),
                        ("52_cross_section_threaded_interface_z%02d" % int(round(d.z_skirt0 + 3.0)), d.z_skirt0 + 3.0),
                        ("53_cross_section_sensor_pod_z%03d" % int(round(d.z_sensor + 3.0)), d.z_sensor + 3.0)):
            analysis = studio.section(root.xYConstructionPlane, z)
            try:
                studio.camera((0, 0, 1), (0, 0, z), 106.0, (0, 1, 0))
                studio.shoot(name, 1500, 1500)
            finally:
                studio.end_section(analysis)


    # ------------------------------------------------------------------ dual lid
    lid_paths = [path for path in ctx.occurrences if path.startswith("01_DUAL_LID_ASSEMBLY/")]
    moving_paths = ["01_DUAL_LID_ASSEMBLY/" + name for name in dual_lid.MOVING]
    lid_target = (0.0, -4.0, d.z_top + 4.0)

    def flip_open(angle_deg):
        """Open the flip cap by rotating its occurrences about the hinge axis (restored afterwards)."""
        matrix = adsk.core.Matrix3D.create()
        matrix.setToRotation(math.radians(angle_deg), ck.vec(-1, 0, 0), ck.pt(0.0, d.hinge_y, d.hinge_z))
        for path in moving_paths:
            ctx.root_occurrence(path).transform2 = matrix
        adsk.doEvents()

    def flip_close():
        studio.restore({path: None for path in moving_paths})

    def dual_lid_views():
        studio.product()
        studio.camera((0, 0, 1), (0, 0, d.z_cap1), 122.0, (0, 1, 0))
        studio.shoot("60_dual_lid_top_view", 1500, 1500)
        studio.camera((0.9, -1.2, 0.8), lid_target, 132.0, (0, 0, 1))
        studio.shoot("61_dual_lid_closed_isometric", 1700, 1300)
        studio.camera((-1.1, 1.0, 0.7), lid_target, 132.0, (0, 0, 1))
        studio.shoot("61b_dual_lid_closed_isometric_rear_eyelet", 1700, 1300)
        studio.camera((-0.7, 0.75, 1.1), (ck.polar(d.r_o + 4.0, d.lanyard_azimuth)[0], ck.polar(d.r_o + 4.0, d.lanyard_azimuth)[1], d.z_sh + 6.0), 46.0, (0, 0, 1))
        studio.shoot("67_lanyard_eyelet_detail", 1700, 1300)
        flip_open(p.flip_lid_open_angle)
        try:
            studio.camera((0.9, -1.2, 0.8), (0.0, 4.0, d.z_top + 18.0), 150.0, (0, 0, 1))
            studio.shoot("62_dual_lid_flip_top_open_isometric", 1700, 1500)
            studio.camera((1, 0, 0), (0.0, 0.0, d.z_top + 18.0), 150.0, (0, 0, 1))
            studio.shoot("63_dual_lid_side_view_at_maximum_opening", 1700, 1500)
            studio.camera((0, 0, 1), (0, 0, d.z_cap1), 122.0, (0, 1, 0))
            studio.shoot("60b_dual_lid_top_view_flip_open_spout_visible", 1500, 1500)
        finally:
            flip_close()
        # exploded dual lid
        studio.show_only(["01_DUAL_LID_ASSEMBLY"])
        lid_explode = {path: offset for path, offset in {
            "Main_Lid_Gasket": (0, 0, -16), "Hinge_Pin": (-36, 0, 0), "Hinge_Retention_Features": (30, 0, 0),
            "Flip_Top_Lid": (0, 0, 34), "Flip_Top_Thumb_Tab": (0, 0, 34), "Flip_Top_Latch": (0, 0, 34),
            "Hinge_Knuckles": (0, 0, 34), "Flip_Top_Seal": (0, 0, 17), "Optional_Air_Vent_Seal": (0, 0, 17)}.items()}
        lid_explode = {"01_DUAL_LID_ASSEMBLY/" + name: offset for name, offset in lid_explode.items()}
        studio.move(lid_explode)
        try:
            studio.camera((0.9, -1.2, 0.7), (0.0, 0.0, d.z_top + 10.0), 150.0, (0, 0, 1))
            studio.shoot("68_dual_lid_exploded", 1700, 1600)
        finally:
            studio.restore(lid_explode)
        # main lid removal: the whole assembly lifts off together, the sensor pod stays
        studio.product()
        lift = {path: (0, 0, 55) for path in lid_paths}
        studio.move(lift)
        try:
            studio.camera((1.0, -1.2, 0.55), (0, 0, d.z_sh + 20.0), 170.0, (0, 0, 1))
            studio.shoot("69_main_lid_removal_illustration", 1500, 1600)
        finally:
            studio.restore(lift)

    def dual_lid_sections():
        studio.product()
        analysis = studio.section(root.yZConstructionPlane, 0.0)
        try:
            studio.camera((1, 0, 0), (0, -10.0, d.z_top + 2.0), 96.0, (0, 0, 1))
            studio.shoot("70_section_dual_lid_closed_with_tof_pod", 1900, 1100)
            studio.camera((1, 0, 0), (0, d.hinge_y + 2.0, d.hinge_z - 2.0), 26.0, (0, 0, 1))
            studio.shoot("64_section_hinge_and_opening_stop", 1700, 1400)
            studio.camera((1, 0, 0), (0, d.spout_y, d.z_spout_top - 2.0), 36.0, (0, 0, 1))
            studio.shoot("65_section_drinking_spout_and_flip_top_seal", 1700, 1400)
            studio.camera((1, 0, 0), (0, d.cap_front_y + 2.0, d.z_top + 4.5), 18.0, (0, 0, 1))
            studio.shoot("66_section_latch_and_thumb_tab_detail", 1700, 1400)
            flip_open(p.flip_lid_open_angle)
            try:
                studio.camera((1, 0, 0), (0, 0.0, d.z_top + 12.0), 110.0, (0, 0, 1))
                studio.shoot("71_section_dual_lid_open_with_tof_pod", 1900, 1300)
                studio.camera((1, 0, 0), (0, d.hinge_y + 3.0, d.hinge_z), 26.0, (0, 0, 1))
                studio.shoot("64b_section_hinge_at_opening_stop", 1700, 1400)
            finally:
                flip_close()
        finally:
            studio.end_section(analysis)
        analysis = studio.section(root.xZConstructionPlane, d.hinge_y)
        try:
            studio.camera((0, 1, 0), (0, d.hinge_y, d.hinge_z - 2.0), 44.0, (0, 0, 1))
            studio.shoot("64c_section_along_hinge_pin_viewed_from_rear", 1800, 1200)
        finally:
            studio.end_section(analysis)
        z_eyelet = (d.z_sh + d.z_lid_under) / 2.0
        analysis = studio.section(root.xYConstructionPlane, z_eyelet)
        try:
            position = ck.polar(d.r_o + 2.0, d.lanyard_azimuth)
            studio.camera((0, 0, 1), (position[0], position[1], z_eyelet), 40.0, (0, 1, 0))
            studio.shoot("67b_section_lanyard_eyelet_plan", 1600, 1400)
        finally:
            studio.end_section(analysis)

    # The captures move occurrences freely (exploded views, open cap), so the hinge joint and its rigid
    # group are suppressed while they are taken and restored afterwards.
    constraints = [item for item in (getattr(ctx, "hinge_joint", None), getattr(ctx, "hinge_rigid_group", None)) if item]
    for item in constraints:
        item.isSuppressed = True
    adsk.doEvents()

    # the first capture after a build can come back blank: take and discard one warm-up frame
    studio.product()
    studio.camera((0, -1, 0), whole, whole_extent, (0, 0, 1))
    studio.shoot("_warmup", 400, 400)
    studio.saved = []
    warmup = os.path.join(folder, "_warmup.png")
    if os.path.exists(warmup):
        os.remove(warmup)

    for label, function in (("overall", overall), ("exploded", exploded), ("upper", upper), ("upper sections", upper_sections),
                            ("base exterior", base_exterior), ("base internal", base_internal), ("base sections", base_sections),
                            ("dual lid", dual_lid_views), ("dual lid sections", dual_lid_sections)):
        run(label, function)

    # leave the design in its normal presentation state
    for item in constraints:
        item.isSuppressed = False
    adsk.doEvents()
    studio.product()
    studio.camera((1.0, -1.25, 0.75), whole, whole_extent * 0.9, (0, 0, 1))
    log("images saved: %d, failed: %s" % (len(studio.saved), studio.failed or "none"))
    for name in studio.saved:
        log("  png  " + name)
    return not studio.failed
