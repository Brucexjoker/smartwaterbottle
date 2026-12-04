"""Assembly hierarchy, build context and construction geometry.

All components are built in assembled position in root coordinates (every
occurrence keeps an identity transform), so a body's component coordinates are
its world coordinates.
"""
import math
import time
import traceback

import adsk.core
import adsk.fusion

from . import cadkit as ck
from . import component_models
from . import electronics_base
from . import electronics_carrier
from . import parameters
from . import dual_lid
from . import sealing
from . import upper_sensor
from . import user_interface
from . import water_chamber

ROOT_NAME = "SMART_WATER_BOTTLE_V4"

HIERARCHY = [
    ("01_DUAL_LID_ASSEMBLY", ["Main_Removable_Lid", "Main_Lid_Thread", "Main_Lid_Gasket", "Drinking_Spout",
                              "Flip_Top_Lid", "Flip_Top_Thumb_Tab", "Flip_Top_Seal", "Flip_Top_Latch",
                              "Hinge_Knuckles", "Hinge_Pin", "Hinge_Retention_Features", "Hinge_Opening_Stop",
                              "Integrated_Lanyard_Eyelet", "Optional_Air_Vent", "Optional_Air_Vent_Seal"]),
    ("02_UPPER_SENSOR_ASSEMBLY", ["Stationary_Sensor_Collar"]
     + ["ToF_Cartridge_%ddeg" % angle for angle in parameters.CARTRIDGE_ANGLES]
     + ["VL53L0X_Reference", "Optical_Window", "Optical_Window_Seal", "Sensor_Service_Cover", "Optional_Hall_Sensor"]),
    ("03_WATER_CHAMBER", ["Main_Water_Vessel", "Permanent_Chamber_Floor", "Dry_Wiring_Conduit",
                          "Temperature_Probe", "Temperature_Probe_Seal"]),
    ("04_BASE_MECHANICAL_ASSEMBLY", ["Rotating_Locking_Collar", "Collar_Retaining_Ring", "Nonrotating_Base_Enclosure",
                                     "Base_Seal", "Anti_Rotation_Keys", "Internal_Electronics_Carrier", "Carrier_Seal"]),
    ("05_USER_INTERFACE", ["OLED_Module", "OLED_Mounting_Bracket", "Display_Window", "Display_Gasket",
                           "UP_Button", "DOWN_Button", "OK_Button", "Button_Membrane", "Button_Switch_Carrier"]),
    ("06_ELECTRONICS", ["ESP32_S3_Super_Mini", "ESP32_Mounting_Bracket", "LiPo_Battery", "Battery_Tray",
                        "Buzzer", "Buzzer_Mount", "Acoustic_Vent_Membrane", "Vibration_Motor", "Motor_Mount",
                        "Driver_Circuit_Envelope", "USB_C_Port", "USB_C_Protective_Cover",
                        "Wiring_Connectors", "Wire_Harness"]),
    ("07_CONSTRUCTION_GEOMETRY", ["ToF_Optical_Field", "Antenna_Keepout", "Battery_Keepout", "USB_Plug_Keepout",
                                  "Button_Travel_Keepout", "Water_Maximum_Fill", "Assembly_Clearance_Envelopes"]),
]

CONSTRUCTION_ASSEMBLY = "07_CONSTRUCTION_GEOMETRY"


class Context:
    """Shared state for one build."""

    SHELL = (52, 56, 64)
    ACCENT = (88, 96, 110)
    SEAL = (224, 84, 40)
    METAL = (190, 192, 198)
    DARK = (28, 28, 32)
    BRACKET = (236, 190, 70)
    PCB = (24, 112, 64)
    BATTERY = (76, 98, 170)
    CARRIER = (214, 214, 208)
    WINDOW = (120, 205, 235)
    KEEPOUT = (230, 60, 200)
    HARNESS = (245, 140, 30)
    CONNECTOR = (240, 236, 220)
    WATER = (40, 120, 230)
    HALL_ANGLE = 82.0

    def __init__(self, design, p, log_lines):
        self.design = design
        self.root = design.rootComponent
        self.p = p
        self.d = parameters.derive(p)
        self.lines = log_lines
        self.components = {}
        self.occurrences = {}
        self.failures = []
        self.t0 = time.time()

    def log(self, message):
        self.lines.append("[%6.1f s] %s" % (time.time() - self.t0, message))

    def create_hierarchy(self):
        """root -> SMART_WATER_BOTTLE_V4 -> seven assemblies -> leaf components."""
        identity = adsk.core.Matrix3D.create()
        top_occ = self.root.occurrences.addNewComponent(identity)
        top_occ.component.name = ROOT_NAME
        self.top = top_occ.component
        self.top_occurrence = top_occ
        for assembly_name, leaves in HIERARCHY:
            assembly_occ = self.top.occurrences.addNewComponent(identity)
            assembly_occ.component.name = assembly_name
            self.occurrences[assembly_name] = assembly_occ
            for leaf in leaves:
                leaf_occ = assembly_occ.component.occurrences.addNewComponent(identity)
                leaf_occ.component.name = leaf
                path = assembly_name + "/" + leaf
                self.components[path] = leaf_occ.component
                self.occurrences[path] = leaf_occ

    def comp(self, path):
        return self.components[path]

    def set_active(self, path, active):
        """Show or hide a leaf occurrence (used for the alternative ToF cartridges)."""
        self.occurrences[path].isLightBulbOn = active

    def leaf_bodies(self, path):
        """Bodies of a leaf component (component space equals world space: all transforms are identity)."""
        component = self.components[path]
        return [component.bRepBodies.item(index) for index in range(component.bRepBodies.count)]

    def root_occurrence(self, path):
        """The leaf occurrence in the context of the root component (for assembly-level analysis)."""
        if not hasattr(self, "_root_occurrences"):
            self._root_occurrences = {}
            all_occurrences = self.root.allOccurrences
            for index in range(all_occurrences.count):
                occurrence = all_occurrences.item(index)
                self._root_occurrences[occurrence.component.name] = occurrence
        return self._root_occurrences[path.split("/")[-1]]

    def paint(self, body, name, rgb, opacity=1.0):
        ck.paint(self.design, body, name, rgb, opacity)

    def harness_tunnel_envelope(self):
        return component_models.harness_solids(self)["Harness_Tunnel_Run"]

    def step(self, label, function):
        """Run one build step; record (do not hide) a failure and continue."""
        try:
            function(self)
            self.log("built " + label)
        except Exception:
            self.failures.append(label)
            self.log("FAILED %s\n%s" % (label, traceback.format_exc()))


def register_user_parameters(ctx):
    """Publish every design parameter as a Fusion user parameter (prefix swb_)."""
    user_parameters = ctx.design.userParameters
    for name, _default, unit, group, comment in parameters.PARAMETERS:
        value = ctx.p[name]
        if unit == "mm":
            expression, units = "%s mm" % repr(float(value)), "mm"
        elif unit == "deg":
            expression, units = "%s deg" % repr(float(value)), "deg"
        else:
            expression, units = repr(float(value)), ""
        user_parameters.add("swb_" + name, adsk.core.ValueInput.createByString(expression), units,
                            "[%s] %s" % (group, comment))
    derived = parameters.summary(ctx.d)
    for name in ("fill_height", "z_floor", "z_fill", "z_sensor", "total_height", "lid_height", "lid_assembly_height"):
        user_parameters.add("swb_derived_" + name, adsk.core.ValueInput.createByString("%s mm" % derived[name]),
                            "mm", "[derived] computed by parameters.derive(); reference only")


def water_solid(ctx):
    """Transient solid of the water at the maximum fill line (usable capacity)."""
    d, p = ctx.d, ctx.p
    water = ck.zcyl(0, 0, d.z_floor, d.z_fill, d.r_i)
    ck.cut(water, ck.copy(ctx.floor_body))          # real floor incl. fillet
    ck.cut(water, ck.copy(ctx.vessel_body))         # real wall
    ck.cut(water, ck.zcyl(d.probe_x, d.probe_y, d.z_floor - 6.0, d.z_floor + p.probe_wet, p.probe_d / 2.0))
    return water


def build_construction(ctx):
    d, p = ctx.d, ctx.p
    base = CONSTRUCTION_ASSEMBLY + "/"

    def add(component, solid, name, rgb, opacity):
        body = ck.add_base_body(ctx.comp(base + component), solid, name + "_solid", name)
        ctx.paint(body, "construction_" + name, rgb, opacity)
        return body

    depth = d.z_sensor - d.z_floor
    add("ToF_Optical_Field", upper_sensor.optical_field(ctx, p.tof_angle, p.tof_fov_full, depth * 1.6),
        "ToF_Field_%gdeg_FoV_at_%gdeg_tilt" % (p.tof_fov_full, p.tof_angle), (250, 220, 40), 0.25)
    add("ToF_Optical_Field", upper_sensor.optical_field(ctx, p.tof_angle, p.tof_exclusion_full, 30.0),
        "ToF_Window_Exclusion_Cone_%gdeg" % p.tof_exclusion_full, (250, 120, 40), 0.3)

    water = water_solid(ctx)
    ctx.water_volume_ml = ck.volume_ml(water)
    add("Water_Maximum_Fill", water, "Water_At_Maximum_Fill", ctx.WATER, 0.3)

    add("Antenna_Keepout", ck.box(d.esp_x0 - 5.0, d.esp_x0 + 3.0, -p.esp_w / 2, p.esp_w / 2, d.esp_z0 - 4.0, d.esp_z1 + 6.0),
        "Antenna_Keepout", ctx.KEEPOUT, 0.25)
    add("Battery_Keepout", ck.box(d.batt_x0 - 0.4, d.batt_x1 + 0.4, d.batt_y0 - 0.4, d.batt_y1 + 0.4,
                                  d.batt_z0, d.batt_z1 + p.batt_swell - 0.1),
        "Battery_Swell_Keepout", ctx.KEEPOUT, 0.25)
    plug_x0 = p.usb_face_r + 0.5
    plug = ck.box(plug_x0, plug_x0 + 22.0, -6.175, 6.175, d.usb_z - 3.25, d.usb_z + 3.25)
    ck.union(plug, ck.cyl((plug_x0 + 21.0, 0, d.usb_z), (plug_x0 + 45.0, 0, d.usb_z), 2.2))
    add("USB_Plug_Keepout", plug, "USB_Plug_Overmold_And_Cable", ctx.KEEPOUT, 0.25)
    travel = None
    zb = p.button_center_z
    for x in d.button_x:
        stroke = ck.box(x - p.button_w / 2, x + p.button_w / 2, d.y_flat - p.button_proud - 6.0, d.y_flat - p.button_proud,
                        zb - p.button_h / 2, zb + p.button_h / 2)
        travel = stroke if travel is None else ck.union(travel, stroke)
    add("Button_Travel_Keepout", travel, "Button_Finger_Access", ctx.KEEPOUT, 0.25)
    # envelopes that must stay clear for assembly / servicing
    add("Assembly_Clearance_Envelopes",
        ck.zcyl(0, 0, d.z_roof, d.z_pocket - 0.2, d.r_neck_in - 3.2),
        "Service_Loop_And_Connector_Access", (60, 200, 120), 0.15)
    add("Assembly_Clearance_Envelopes",
        ck.zcyl(0, 0, -60.0, -0.5, d.r_o),
        "Base_Module_Withdrawal_Path", (60, 200, 120), 0.12)
    ctx.set_visible_assembly(CONSTRUCTION_ASSEMBLY, False)


def _set_visible_assembly(self, assembly_name, visible):
    self.occurrences[assembly_name].isLightBulbOn = visible


Context.set_visible_assembly = _set_visible_assembly


def build_all(ctx):
    ctx.create_hierarchy()
    ctx.log("hierarchy created: %d components" % len(ctx.components))
    ctx.step("user parameters", register_user_parameters)
    ctx.step("03 water chamber", water_chamber.build)
    ctx.step("02 upper sensor assembly", upper_sensor.build)
    ctx.step("01 dual lid", dual_lid.build)
    ctx.step("01 flip-top hinge joint", dual_lid.build_hinge_joint)
    ctx.step("04 base enclosure and lock collar", electronics_base.build)
    ctx.step("04 electronics carrier and mounts", electronics_carrier.build)
    ctx.step("05 user interface", user_interface.build)
    ctx.step("06 electronics reference models", component_models.build)
    ctx.step("seals and covers", sealing.build)
    ctx.step("07 construction geometry", build_construction)
    return ctx
