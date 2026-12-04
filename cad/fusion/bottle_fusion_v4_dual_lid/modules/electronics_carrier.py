"""Assembly E - internal electronics carrier and its bolt-on retainers.

The carrier is the floor of the electronics module.  Everything electronic is
assembled on it on the bench, then it slides up into the base enclosure from
below and is held by four M2.5 screws into heat-set inserts.  A radial O-ring
on its rim seals the joint.

Layout (plan view, front = -Y):
    front   OLED bracket and three-switch board on the bulkhead
    right   ESP32-S3 Super Mini on rails, USB-C facing +X, thrust bracket
    centre  battery tray (cell flat on the floor, long axis front-to-rear)
            with a screwed deck above it for the driver / future custom PCB
    rear    connector shelf for the chamber harness (reached through the neck)
    left    buzzer cradle and vibration-motor pocket against the outer wall
"""
from . import cadkit as ck
from . import parameters

DECK_BOSSES = [(13.2, 20.0), (13.2, -20.0), (-20.0, 31.5)]
DRIVER_POSTS = [(-24.0, 10.0), (-24.0, -10.0), (2.0, 10.0), (2.0, -10.0)]


def mount_peg_positions(angle, radius, spread):
    return [ck.polar(radius, angle - spread), ck.polar(radius, angle + spread)]


def build_carrier(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("04_BASE_MECHANICAL_ASSEMBLY/Internal_Electronics_Carrier")
    z1 = d.z_plate1
    low = z1 - 0.1
    body = ck.zcyl(0, 0, d.z_plate0, z1, d.r_carrier)
    # sealing rim with the radial O-ring groove
    ck.union(body, ck.ztube(low, p.carrier_rim_height, d.r_carrier - 2.35, d.r_carrier))
    for angle in parameters.SCREW_ANGLES:
        x, y, _z = ck.polar(p.screw_circle_r, angle)
        ck.union(body, ck.within(ck.zcyl(x, y, low, d.z_boss0, 3.2), d.r_carrier))

    # battery tray walls
    c = p.batt_clearance
    wall = 1.6
    tray_top = d.batt_z1 + 0.6
    tray = ck.box(d.batt_x0 - c - wall, d.batt_x1 + c + wall, d.batt_y0 - c - wall, d.batt_y1 + c + wall, low, tray_top)
    ck.cut(tray, ck.box(d.batt_x0 - c, d.batt_x1 + c, d.batt_y0 - c, d.batt_y1 + c, z1, tray_top + 5))
    ck.cut(tray, ck.box(-4.0, 6.0, d.batt_y1, d.batt_y1 + c + wall + 1, z1 + 3.5, tray_top + 5))     # lead exit
    ck.cut(tray, ck.box(d.batt_x0 - c - wall - 1, d.batt_x0, -9.0, 9.0, z1 + 3.5, tray_top + 5))    # finger relief
    ck.within(tray, p.screw_circle_r - 3.2)      # keep the tray corners clear of the enclosure screw bosses
    ck.union(body, tray)
    for x, y in DECK_BOSSES:
        ck.union(body, ck.zcyl(x, y, low, d.z_deck0, 2.8))

    # ESP32 rails, side fences, end stop and bracket pads
    rail_y0 = p.esp_w / 2.0 - 1.6
    rail_y1 = p.esp_w / 2.0 + 1.9
    for side in (-1, 1):
        ck.union(body, ck.box(d.esp_x0 - 0.2, d.esp_x1 - 1.2, side * rail_y0, side * rail_y1, low, d.esp_z0))
        ck.union(body, ck.box(d.esp_x0 - 0.2, d.esp_x1 - 6.6, side * (p.esp_w / 2.0 + 0.15), side * rail_y1,
                              d.esp_z0 - 0.1, d.esp_z1 + 0.2))
        ck.union(body, ck.box(d.esp_x1 - 6.4, d.esp_x1 - 1.2, side * rail_y1, side * (rail_y1 + 2.7), low, d.esp_z0))
    ck.union(body, ck.box(d.esp_x0 - 1.8, d.esp_x0 - 0.15, -rail_y1, rail_y1, low, d.esp_z1 + 0.6))

    # front bulkhead (carries the switch board and the OLED bracket) with gussets to the tray
    bulk_top = d.z_roof - 0.3
    ck.union(body, ck.box(-22.0, 24.5, d.y_bulkhead, d.y_bulkhead + 2.0, low, bulk_top))
    tray_front = d.batt_y0 - c - wall
    for x in (-16.0, 6.0):
        ck.union(body, ck.box(x - 0.8, x + 0.8, d.y_bulkhead + 1.9, tray_front + 0.1, low, d.batt_z1))

    # rear connector bracket and shelf
    ck.union(body, ck.box(-13.0, 13.0, 30.2, 31.8, low, 22.4))
    ck.union(body, ck.box(-13.0, 13.0, 29.5, 37.5, 20.9, 22.4))
    for x in (-12.2, 12.2):
        ck.union(body, ck.box(x - 0.8, x + 0.8, 31.7, 37.5, 14.0, 21.0))

    # cable clips between the battery tray and the controller
    tray_out = d.batt_x1 + c + wall
    for y in (-6.0, 6.0):
        ck.union(body, ck.box(tray_out - 0.1, tray_out + 1.9, y - 1.0, y + 1.0, low, tray_top))
        ck.union(body, ck.box(tray_out + 0.4, tray_out + 1.9, y - 1.0, y + 1.0, tray_top - 0.1, tray_top + 3.5))

    # ---- cuts ----
    cs = p.carrier_oring_cs
    groove_depth = 1.0
    ck.cut(body, ck.ztube(p.carrier_rim_height / 2.0 + 0.2, p.carrier_rim_height / 2.0 + 0.2 + cs + 0.5,
                          d.r_carrier - groove_depth, d.r_carrier + 1.0))
    for angle in parameters.SCREW_ANGLES:
        x, y, _z = ck.polar(p.screw_circle_r, angle)
        ck.cut(body, ck.zcyl(x, y, d.z_plate0 - 1, d.z_boss0 + 1, 1.4))
        ck.cut(body, ck.zcyl(x, y, d.z_plate0 - 1, d.z_plate0 + 1.6, 2.6))
    for x, y in DECK_BOSSES:
        ck.cut(body, ck.zcyl(x, y, d.z_deck0 - 7.0, d.z_deck0 + 1, 0.85))
    for side in (-1, 1):
        ck.cut(body, ck.zcyl(d.esp_x1 - 3.8, side * (rail_y1 + 1.35), d.esp_z0 - 6.0, d.esp_z0 + 1, 0.85))
    for x, y, _z in (mount_peg_positions(p.buzzer_angle, 37.5, 7.0) + mount_peg_positions(p.motor_angle, 39.2, 5.5)):
        ck.cut(body, ck.zcyl(x, y, z1 - 1.5, z1 + 1, 1.6))
    result = ck.add_base_body(comp, body, "Internal_Electronics_Carrier_solid", "Internal_Electronics_Carrier")
    ctx.paint(result, "carrier", ctx.CARRIER)
    return result


def build_battery_deck(ctx):
    """Battery_Tray component: the screwed retention deck (the tray walls are part of the carrier)."""
    d, p = ctx.d, ctx.p
    comp = ctx.comp("06_ELECTRONICS/Battery_Tray")
    c = p.batt_clearance
    wall = 1.6
    deck = ck.box(d.batt_x0 - c - wall, d.batt_x1 + c + wall, d.batt_y0 - c - wall, d.batt_y1 + c + wall,
                  d.z_deck0, d.z_deck1)
    ck.within(deck, p.screw_circle_r - 3.2)      # the deck passes the enclosure screw bosses during insertion
    for x, y in DECK_BOSSES:
        ck.union(deck, ck.zcyl(x, y, d.z_deck0, d.z_deck1, 3.2))
        bridge_x0 = min(x, d.batt_x1 + c + wall) if x > 0 else x - 2.0
        bridge_x1 = max(x, d.batt_x1 + c + wall) if x > 0 else x + 2.0
        bridge_y0 = y - 2.5 if x > 0 else d.batt_y1 + c + wall - 0.1
        bridge_y1 = y + 2.5 if x > 0 else y
        ck.union(deck, ck.box(bridge_x0, bridge_x1, bridge_y0, bridge_y1, d.z_deck0, d.z_deck1))
    for x, y in DRIVER_POSTS:
        ck.union(deck, ck.zcyl(x, y, d.z_deck1 - 0.1, d.z_deck1 + 2.0, 1.8))
    for x, y in DECK_BOSSES:
        ck.cut(deck, ck.zcyl(x, y, d.z_deck0 - 1, d.z_deck1 + 1, 1.15))
    # ventilation / inspection slots over the cell
    for y in (-14.0, 0.0, 14.0):
        ck.cut(deck, ck.box(p.batt_center_x - 9.0, p.batt_center_x + 9.0, y - 1.5, y + 1.5, d.z_deck0 - 1, d.z_deck1 + 1))
    body = ck.add_base_body(comp, deck, "Battery_Retention_Deck_solid", "Battery_Retention_Deck")
    ctx.paint(body, "bracket", ctx.BRACKET)


def build_esp_bracket(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("06_ELECTRONICS/ESP32_Mounting_Bracket")
    shell_top = d.esp_z1 + p.usb_shell_h
    rail_y1 = p.esp_w / 2.0 + 1.9
    x0 = d.esp_x1 - 6.0
    x1 = d.esp_x1 - 1.6
    bracket = ck.box(x0 - 1.1, x1, -(rail_y1 + 2.5), rail_y1 + 2.5, shell_top + 0.15, shell_top + 2.15)
    for side in (-1, 1):
        ck.union(bracket, ck.box(x0, x1, side * (rail_y1 + 0.2), side * (rail_y1 + 2.5), d.esp_z0, shell_top + 0.2))
    # thrust lip directly behind the receptacle shell: takes the plug insertion force
    shell_back = p.usb_face_r - p.usb_shell_l
    ck.union(bracket, ck.box(shell_back - 0.95, shell_back - 0.1, -2.0, 2.0, d.esp_z1 + 0.05, shell_top + 0.2))
    for side in (-1, 1):
        ck.cut(bracket, ck.zcyl(d.esp_x1 - 3.8, side * (rail_y1 + 1.35), d.esp_z0 - 1, shell_top + 3, 1.15))
    body = ck.add_base_body(comp, bracket, "ESP32_Mounting_Bracket_solid", "ESP32_Mounting_Bracket")
    ctx.paint(body, "bracket", ctx.BRACKET)


def build_buzzer_mount(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("06_ELECTRONICS/Buzzer_Mount")
    angle = p.buzzer_angle
    z1 = d.z_plate1
    rim_top = p.carrier_rim_height + 0.2
    r_front = d.r_base_in - 0.8
    r_back = r_front - p.buzzer_h
    top = p.buzzer_z + 3.5
    mount = ck.within(ck.radial_box(angle, r_back - 2.3, d.r_carrier - 2.6, 15.0, z1, top), d.r_carrier - 2.55)
    ck.union(mount, ck.radial_box(angle, r_back - 2.3, r_front - 0.2, 15.0, rim_top, top))
    ck.cut(mount, ck.radial_cyl(angle, r_back - 0.05, d.r_o, p.buzzer_z, p.buzzer_d / 2.0 + 0.15))
    ck.cut(mount, ck.radial_box(angle, r_back - 3.0, r_back + 0.5, 3.0, p.buzzer_z - 1.0, top + 1))     # lead slot
    for x, y, _z in mount_peg_positions(angle, 37.5, 7.0):
        ck.union(mount, ck.zcyl(x, y, z1 - 1.4, z1 + 0.1, 1.5))
    body = ck.add_base_body(comp, mount, "Buzzer_Mount_solid", "Buzzer_Mount")
    ctx.paint(body, "bracket", ctx.BRACKET)


def build_motor_mount(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("06_ELECTRONICS/Motor_Mount")
    angle = p.motor_angle
    z1 = d.z_plate1
    rim_top = p.carrier_rim_height + 0.2
    r_front = d.r_base_in - 0.7
    r_back = r_front - p.motor_t
    top = p.motor_z + p.motor_d / 2.0 + 0.8
    mount = ck.radial_box(angle, r_back - 1.9, r_front, 13.0, rim_top, top)
    ck.union(mount, ck.within(ck.radial_box(angle, r_back - 4.2, d.r_carrier - 2.6, 13.0, z1, rim_top + 0.1),
                              d.r_carrier - 2.55))
    ck.cut(mount, ck.radial_cyl(angle, r_back - 0.05, d.r_o, p.motor_z, p.motor_d / 2.0 + 0.15))
    ck.cut(mount, ck.radial_box(angle, r_back - 0.05, d.r_o, 3.0, p.motor_z, top + 1))                  # lead slot
    for x, y, _z in mount_peg_positions(angle, 39.2, 5.5):
        ck.union(mount, ck.zcyl(x, y, z1 - 1.4, z1 + 0.1, 1.5))
    body = ck.add_base_body(comp, mount, "Motor_Mount_solid", "Motor_Mount")
    ctx.paint(body, "bracket", ctx.BRACKET)


def build(ctx):
    build_carrier(ctx)
    build_battery_deck(ctx)
    build_esp_bracket(ctx)
    build_buzzer_mount(ctx)
    build_motor_mount(ctx)
