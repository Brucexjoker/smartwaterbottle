"""Front user interface: OLED behind a sealed lens, three buttons under one membrane.

Stack through the front wall (outside -> inside):

  display : lens | adhesive gasket | wall opening | OLED glass | OLED PCB | bracket | bulkhead
  buttons : cap | silicone membrane | travel relief | actuator in the wall window
            | tactile switch plunger | switch | switch board | bulkhead

The membrane is one continuous sheet bonded into a pocket on the outside, so
the three actuator windows are never open to the outside.  Button travel is
limited by the relief depth behind the membrane, not by the switch.
Left to right, seen from the front: UP, DOWN, OK.
"""
from . import cadkit as ck

BUTTON_NAMES = ["UP_Button", "DOWN_Button", "OK_Button"]


def build_oled(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("05_USER_INTERFACE/OLED_Module")
    zc = p.oled_center_z
    x0 = p.oled_pcb_offset_x - p.oled_pcb_l / 2.0
    x1 = p.oled_pcb_offset_x + p.oled_pcb_l / 2.0
    pcb = ck.box(x0, x1, d.y_oled_pcb, d.y_oled_back, zc - p.oled_pcb_h / 2, zc + p.oled_pcb_h / 2)
    pcb_body = ck.add_base_body(comp, pcb, "OLED_PCB_solid", "OLED_PCB")
    ctx.paint(pcb_body, "pcb", ctx.PCB)
    glass = ck.box(x0 + 0.5, x0 + 0.5 + p.oled_glass_l, d.y_glass, d.y_oled_pcb,
                   zc - p.oled_glass_h / 2, zc + p.oled_glass_h / 2)
    glass_body = ck.add_base_body(comp, glass, "OLED_Glass_solid", "OLED_Glass")
    ctx.paint(glass_body, "membrane", ctx.DARK)
    header = ck.box(x1 - 4.5, x1 - 0.5, d.y_oled_back, d.y_oled_back + 1.4, zc - 5.0, zc + 5.0)
    header_body = ck.add_base_body(comp, header, "OLED_Solder_Joints_solid", "OLED_Solder_Joint_Envelope")
    ctx.paint(header_body, "metal", ctx.METAL)


def build_oled_bracket(ctx):
    d, p = ctx.d, ctx.p
    comp = ctx.comp("05_USER_INTERFACE/OLED_Mounting_Bracket")
    zc = p.oled_center_z
    x0 = p.oled_pcb_offset_x - p.oled_pcb_l / 2.0
    x1 = p.oled_pcb_offset_x + p.oled_pcb_l / 2.0
    y_plate = d.y_oled_back + 1.6
    z0 = zc - p.oled_pcb_h / 2 - 1.2
    z1 = zc + p.oled_pcb_h / 2 + 0.8
    bracket = ck.box(x0 - 2.0, x1 + 2.0, y_plate, d.y_bulkhead, z0, z1)
    ck.union(bracket, ck.box(x0, x1, d.y_oled_pcb - 0.1, y_plate + 0.1, z0, zc - p.oled_pcb_h / 2 - 0.1))      # lower shelf
    ck.union(bracket, ck.box(x0, x1, d.y_oled_pcb - 0.1, y_plate + 0.1, zc + p.oled_pcb_h / 2 + 0.1, z1))      # upper shelf
    for xa, xb in ((x0 - 2.0, x0 - 0.2), (x1 + 0.2, x1 + 1.7)):
        ck.union(bracket, ck.box(xa, xb, d.y_oled_pcb + 0.5, y_plate + 0.1, z0, z1))                         # end tabs
    ck.union(bracket, ck.box(x0 + 0.2, x0 + 4.0, d.y_oled_back, y_plate + 0.1, zc - 5.5, zc + 5.5))           # back pad
    # slotted screw holes: +/-1.5 mm adjustment in X to centre the active area on the window
    for x in (x0 + 9.0, x1 - 9.0):
        ck.cut(bracket, ck.box(x - 2.6, x + 2.6, y_plate - 1, d.y_bulkhead + 1, zc - 1.1, zc + 1.1))
    body = ck.add_base_body(comp, bracket, "OLED_Mounting_Bracket_solid", "OLED_Mounting_Bracket")
    ctx.paint(body, "bracket", ctx.BRACKET)


def build_window(ctx):
    d, p = ctx.d, ctx.p
    zc = p.oled_center_z
    comp = ctx.comp("05_USER_INTERFACE/Display_Window")
    lens = ck.box(-p.lens_l / 2, p.lens_l / 2, d.y_flat, d.y_flat + p.lens_t, zc - p.lens_h / 2, zc + p.lens_h / 2)
    lens_body = ck.add_base_body(comp, lens, "Display_Window_solid", "Display_Window")
    ctx.paint(lens_body, "window", ctx.WINDOW, 0.45)
    gasket_comp = ctx.comp("05_USER_INTERFACE/Display_Gasket")
    gasket = ck.box(-p.lens_l / 2, p.lens_l / 2, d.y_flat + p.lens_t, d.y_lens_floor,
                    zc - p.lens_h / 2, zc + p.lens_h / 2)
    ck.cut(gasket, ck.box(-p.lens_opening_l / 2, p.lens_opening_l / 2, d.y_flat, d.y_lens_floor + 1,
                          zc - p.lens_opening_h / 2, zc + p.lens_opening_h / 2))
    gasket_body = ck.add_base_body(gasket_comp, gasket, "Display_Gasket_solid", "Display_Gasket")
    ctx.paint(gasket_body, "seal", ctx.SEAL)


def build_buttons(ctx):
    d, p = ctx.d, ctx.p
    zb = p.button_center_z
    membrane_comp = ctx.comp("05_USER_INTERFACE/Button_Membrane")
    half_l = p.button_pitch + p.button_w / 2 + 1.6
    half_h = p.button_h / 2 + 0.5
    membrane = ck.box(-half_l, half_l, d.y_flat, d.y_mem_floor, zb - half_h, zb + half_h)
    membrane_body = ck.add_base_body(membrane_comp, membrane, "Button_Membrane_solid", "Button_Membrane")
    ctx.paint(membrane_body, "membrane", ctx.DARK)
    for name, x in zip(BUTTON_NAMES, d.button_x):
        comp = ctx.comp("05_USER_INTERFACE/" + name)
        cap = ck.box(x - p.button_w / 2, x + p.button_w / 2, d.y_flat - p.button_proud, d.y_flat,
                     zb - p.button_h / 2, zb + p.button_h / 2)
        cap_body = ck.add_base_body(comp, cap, name + "_Cap_solid", name + "_Cap")
        ctx.paint(cap_body, "accent", ctx.ACCENT)
        actuator = ck.box(x - 3.1, x + 3.1, d.y_mem_floor, d.y_pad, zb - 1.5, zb + 1.5)
        actuator_body = ck.add_base_body(comp, actuator, name + "_Actuator_solid", name + "_Actuator")
        ctx.paint(actuator_body, "bracket", ctx.BRACKET)


def build_switch_carrier(ctx):
    d, p = ctx.d, ctx.p
    zb = p.button_center_z
    comp = ctx.comp("05_USER_INTERFACE/Button_Switch_Carrier")
    board = ck.box(-19.0, 19.0, d.y_switch_pcb, d.y_bulkhead, zb - 3.3, zb + 3.2)
    board_body = ck.add_base_body(comp, board, "Switch_Board_solid", "Switch_Board")
    ctx.paint(board_body, "pcb", ctx.PCB)
    half = p.switch_size / 2.0
    for name, x in zip(("UP", "DOWN", "OK"), d.button_x):
        switch = ck.box(x - half, x + half, d.y_switch_body, d.y_switch_pcb, zb - half, zb + half)
        ck.union(switch, ck.cyl((x, d.y_switch_tip, zb), (x, d.y_switch_body + 0.05, zb), 1.7))
        switch_body = ck.add_base_body(comp, switch, "Tactile_Switch_%s_solid" % name, "Tactile_Switch_%s" % name)
        ctx.paint(switch_body, "metal", ctx.METAL)


def build(ctx):
    build_oled(ctx)
    build_oled_bracket(ctx)
    build_window(ctx)
    build_buttons(ctx)
    build_switch_carrier(ctx)
