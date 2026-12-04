"""Reference models of the purchased electronic parts (not printed).

Each model is an envelope built from the dimension table in parameters.py.
Dimensions marked PLACEHOLDER there are estimates until the real part is
measured - see component_dimensions.json and documentation/DIMENSIONAL_ANALYSIS.md.
"""
from . import cadkit as ck


def build_esp32(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("06_ELECTRONICS/ESP32_S3_Super_Mini")
    half_w = p.esp_w / 2.0
    pcb = ck.add_base_body(comp, ck.box(d.esp_x0, d.esp_x1, -half_w, half_w, d.esp_z0, d.esp_z1),
                           "ESP32_PCB_solid", "ESP32_S3_PCB")
    ctx.paint(pcb, "pcb", ctx.DARK)
    top = d.esp_z1
    parts = {
        "ESP32_Ceramic_Antenna": ck.box(d.esp_x0 + 0.4, d.esp_x0 + 2.6, -5.0, 1.5, top, top + 1.2),
        "ESP32_S3_SoC": ck.box(d.esp_x0 + 5.0, d.esp_x0 + 12.0, -3.5, 3.5, top, top + 0.9),
        "ESP32_BOOT_Button": ck.box(d.esp_x1 - 10.2, d.esp_x1 - 7.4, -6.0, -3.0, top, top + 1.5),
        "ESP32_RESET_Button": ck.box(d.esp_x1 - 10.2, d.esp_x1 - 7.4, 3.0, 6.0, top, top + 1.5),
        "ESP32_Battery_Pads": ck.box(d.esp_x0 + 4.0, d.esp_x0 + 9.0, -3.0, 3.0, d.esp_z0 - 0.3, d.esp_z0),
    }
    for name, solid in parts.items():
        body = ck.add_base_body(comp, solid, name + "_solid", name)
        ctx.paint(body, "metal", ctx.METAL)

    usb = ctx.comp("06_ELECTRONICS/USB_C_Port")
    shell = ck.box(p.usb_face_r - p.usb_shell_l, p.usb_face_r, -p.usb_shell_w / 2, p.usb_shell_w / 2,
                   top, top + p.usb_shell_h)
    shell_body = ck.add_base_body(usb, shell, "USB_C_Receptacle_solid", "USB_C_Receptacle")
    ctx.paint(shell_body, "metal", ctx.METAL)


def build_battery(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("06_ELECTRONICS/LiPo_Battery")
    cell = ck.box(d.batt_x0, d.batt_x1, d.batt_y0, d.batt_y1, d.batt_z0, d.batt_z1)
    body = ck.add_base_body(comp, cell, "LiPo_Battery_solid", "LiPo_2000mAh_103450_Reference")
    ctx.paint(body, "battery", ctx.BATTERY)


def build_buzzer(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("06_ELECTRONICS/Buzzer")
    r_front = d.r_base_in - 0.8
    buzzer = ck.radial_cyl(p.buzzer_angle, r_front - p.buzzer_h, r_front, p.buzzer_z, p.buzzer_d / 2.0)
    body = ck.add_base_body(comp, buzzer, "Buzzer_solid", "Buzzer_12mm_Reference")
    ctx.paint(body, "membrane", ctx.DARK)


def build_motor(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("06_ELECTRONICS/Vibration_Motor")
    r_front = d.r_base_in - 0.7
    motor = ck.radial_cyl(p.motor_angle, r_front - p.motor_t + 0.05, r_front - 0.05, p.motor_z, p.motor_d / 2.0)
    body = ck.add_base_body(comp, motor, "Vibration_Motor_solid", "Coin_Motor_10mm_Reference")
    ctx.paint(body, "metal", ctx.METAL)


def build_driver(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("06_ELECTRONICS/Driver_Circuit_Envelope")
    cx = p.batt_center_x - 1.0
    z0 = d.z_deck1 + 2.0
    pcb = ck.box(cx - p.driver_l / 2, cx + p.driver_l / 2, -p.driver_w / 2, p.driver_w / 2, z0, z0 + 1.6)
    pcb_body = ck.add_base_body(comp, pcb, "Driver_PCB_solid", "Driver_PCB")
    ctx.paint(pcb_body, "pcb", ctx.PCB)
    envelope = ck.box(cx - p.driver_l / 2, cx + p.driver_l / 2, -p.driver_w / 2, p.driver_w / 2,
                      z0 + 1.6, z0 + 1.6 + p.driver_h)
    envelope_body = ck.add_base_body(comp, envelope, "Driver_Components_solid", "Driver_Component_Envelope")
    ctx.paint(envelope_body, "keepout", ctx.KEEPOUT, 0.35)


def build_connectors(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("06_ELECTRONICS/Wiring_Connectors")
    z0 = 22.4
    board = ck.add_base_body(comp, ck.box(-12.5, 12.5, 29.8, 37.3, z0, z0 + 1.2),
                             "Connector_Board_solid", "Connector_Board")
    ctx.paint(board, "pcb", ctx.PCB)
    parts = {
        "Header_7P_ToF_Hall": ck.box(-11.0, 1.0, 31.0, 35.3, z0 + 1.2, z0 + 5.8),
        "Header_3P_DS18B20": ck.box(4.0, 11.0, 31.0, 35.3, z0 + 1.2, z0 + 5.8),
        "Plug_7P_ToF_Hall": ck.box(-11.0, 1.0, 31.0, 35.3, z0 + 5.8, z0 + 10.0),
        "Plug_3P_DS18B20": ck.box(4.0, 11.0, 31.0, 35.3, z0 + 5.8, z0 + 10.0),
    }
    for name, solid in parts.items():
        body = ck.add_base_body(comp, solid, name + "_solid", name)
        ctx.paint(body, "connector", ctx.CONNECTOR)


def harness_solids(ctx):
    """Named transient solids of the chamber wiring harness (ribbon envelope)."""
    d, p = ctx.d, ctx.p
    half = p.conduit_w / 2.0 - 0.7
    y0 = d.conduit_r0 + 0.2
    y1 = d.conduit_r1 - 0.6
    z_tunnel = (d.z_tunnel0 + d.z_tunnel1) / 2.0
    chase_y0 = d.r_s + p.tof_pcb_w / 2.0 + 0.45
    drop_y0 = d.r_pocket - 5.0
    return {
        "Harness_Conduit_Run": ck.box(-half, half, y0, y1, z_tunnel - 0.5, d.z_port0 + 1.2),
        "Harness_Tunnel_Run": ck.box(-half, half, drop_y0, y1, z_tunnel - 0.5, z_tunnel + 0.5),
        "Harness_Base_Pigtail": ck.box(-half, half, drop_y0, drop_y0 + 1.0, 32.4 + 0.2, z_tunnel + 0.5),
        "Harness_Port_Run": ck.box(-half, half, chase_y0, y1, d.z_port0 + 0.2, d.z_port0 + 1.2),
        "Harness_Cartridge_Rise": ck.box(-half, half, chase_y0, chase_y0 + 1.0, d.z_port0 + 0.2, d.z_cart1 - 2.0),
    }


def build_harness(ctx):
    comp = ctx.comp("06_ELECTRONICS/Wire_Harness")
    harness = None
    for solid in harness_solids(ctx).values():
        harness = solid if harness is None else ck.union(harness, solid)
    body = ck.add_base_body(comp, harness, "Wire_Harness_solid", "Wire_Harness_7_Conductor")
    ctx.paint(body, "harness", ctx.HARNESS)


def build(ctx):
    build_esp32(ctx)
    build_battery(ctx)
    build_buzzer(ctx)
    build_motor(ctx)
    build_driver(ctx)
    build_connectors(ctx)
    build_harness(ctx)
