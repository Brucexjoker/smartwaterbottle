# Smart Water Bottle v3 - Fusion 360 Python script (mm in, Fusion works in cm internally)
# Four parts, built in ASSEMBLED position (Z up): Base, Body, Cap, Lid.
#
# RUN (Windows): Fusion 360 > Utilities > Add-Ins (Shift+S) > Scripts tab > green "+" >
#   "Script or add-in from device" > pick this folder (cad/fusion/bottle_fusion_v3) > select > Run.
#
# NOTE: this was written from the v3 description (the FreeCAD bottle_v3.py was not available on
# this PC). Dimensions marked ASSUMED are my choices; see the README in this folder.
import adsk.core, adsk.fusion, traceback, math, os, time

# ------------------------------------------------------------------ parameters (mm)
OD          = 105.0     # outside diameter of every part
R           = OD / 2
BODY_WALL   = 4.5       # ASSUMED: thick enough for a 3 mm wire channel with 1.5 mm left
H_TOTAL     = 250.0     # base bottom to cap plate top (spout and lid stand above this)
H_BASE      = 45.0
H_CAP       = 25.0
H_BODY_FULL = H_TOTAL - H_BASE - H_CAP      # 180 mm full-diameter tube section
NECK        = 22.0      # ASSUMED: reduced-diameter neck at each body end that the cap/base slide over
PLATE       = 3.0       # cap top plate and base floor thickness
THR_PITCH   = 4.0
THR_DEPTH   = 2.0
THR_LEN     = 18.0
GAP         = 0.4       # radial thread clearance
R_NECK      = 47.5      # neck outside radius (thread root)
R_BORE_END  = 38.0      # water opening through the neck collars
R_SLEEVE    = R_NECK + GAP          # cap/base inside radius (47.9)
R_RIDGE     = R_NECK + THR_DEPTH    # thread crest (49.5)

N_RINGS     = 5         # 3V3, GND, SDA, SCL, HALL
RING_W      = 1.0
RING_PITCH  = 1.6
RING_R0     = 39.5      # centre radius of ring 0
RING_DEPTH  = 0.8
POGO_D      = 1.5
POGO_DEPTH  = 12.0

CH_ANGLE_Y  = 1         # wire channel on +Y side
CH_W, CH_D  = 6.0, 3.0
COVER_W, COVER_D = 8.0, 0.8
NOTCH_D     = 2.0       # ASSUMED: cap/base sleeve notch depth

TOF_FACE    = "inside"  # "inside": recess cut from the cap's underside, thin skin on top (sensor
                        #           would face UP - physically wrong for a down-looking sensor).
                        # "top":    pocket cut from the outside, skin faces the water (sensor sits
                        #           in the pocket above the skin, looking down).  <- sensor decision
TOF_D       = 14.0
TOF_SKIN    = 0.8
TOF_GROOVE_IN, TOF_GROOVE_OUT, TOF_GROOVE_D = 8.5, 10.0, 1.0

SPOUT_X     = 25.0
BOSS_R, BOSS_H = 9.0, 4.0
DRINK_D     = 5.0
VENT_D      = 1.5
HALL_W, HALL_L = 4.8, 3.8
HALL_SKIN   = 1.0
MAGNET_D, MAGNET_H = 3.2, 1.5
LID_R, LID_T, LID_Z_GAP = 11.0, 3.0, 0.3
HINGE_X     = 39.0
PIN_D       = 1.9       # 1.75 mm filament

BASE_Z0   = 0.0
BODY_Z0   = H_BASE - NECK                   # 23
BODY_LEN  = H_BODY_FULL + 2 * NECK          # 224
BODY_Z1   = BODY_Z0 + BODY_LEN              # 247
CAP_Z0    = H_BASE + H_BODY_FULL            # 225
CAP_CEIL  = CAP_Z0 + H_CAP - PLATE          # 247
CAP_TOP   = CAP_Z0 + H_CAP                  # 250

LOG = []
FAILS = []

app = adsk.core.Application.get()
ui = app.userInterface


def cm(v):
    return v / 10.0


def log(s):
    LOG.append(s)


# ------------------------------------------------------------------ sketch / feature helpers
def _plane(comp, axis, c0):
    base = {'x': comp.yZConstructionPlane, 'y': comp.xZConstructionPlane, 'z': comp.xYConstructionPlane}[axis]
    if abs(c0) < 1e-9:
        return base
    for sign in (1.0, -1.0):
        inp = comp.constructionPlanes.createInput()
        inp.setByOffset(base, adsk.core.ValueInput.createByReal(cm(c0) * sign))
        p = comp.constructionPlanes.add(inp)
        o = p.geometry.origin
        got = {'x': o.x, 'y': o.y, 'z': o.z}[axis]
        if abs(got - cm(c0)) < 1e-6:
            return p
        p.deleteMe()
    raise RuntimeError("could not place plane %s=%s" % (axis, c0))


def _pt3(axis, c0, a, b):
    if axis == 'z':
        return adsk.core.Point3D.create(cm(a), cm(b), cm(c0))
    if axis == 'y':
        return adsk.core.Point3D.create(cm(a), cm(c0), cm(b))
    return adsk.core.Point3D.create(cm(c0), cm(a), cm(b))


class Sk:
    def __init__(self, comp, axis, c0):
        self.comp, self.axis, self.c0 = comp, axis, c0
        self.s = comp.sketches.add(_plane(comp, axis, c0))
        n = self.s.xDirection.crossProduct(self.s.yDirection)
        self.nsign = 1.0 if {'x': n.x, 'y': n.y, 'z': n.z}[axis] > 0 else -1.0

    def pt(self, a, b):
        return self.s.modelToSketchSpace(_pt3(self.axis, self.c0, a, b))

    def circle(self, a, b, r):
        self.s.sketchCurves.sketchCircles.addByCenterRadius(self.pt(a, b), cm(r))

    def rect(self, a1, b1, a2, b2):
        self.s.sketchCurves.sketchLines.addTwoPointRectangle(self.pt(a1, b1), self.pt(a2, b2))

    def poly(self, pts):
        lines = self.s.sketchCurves.sketchLines
        n = len(pts)
        for i in range(n):
            p, q = pts[i], pts[(i + 1) % n]
            lines.addByTwoPoints(self.pt(*p), self.pt(*q))

    def pick(self, area_mm2):
        best, bd = None, 1e18
        for i in range(self.s.profiles.count):
            pr = self.s.profiles.item(i)
            d = abs(pr.areaProperties().area * 100.0 - area_mm2)
            if d < bd:
                best, bd = pr, d
        if best is None:
            raise RuntimeError("no profile")
        return best


def _extrude(sk, profile, length, op, name):
    comp = sk.comp
    ei = comp.features.extrudeFeatures.createInput(profile, op)
    direction = (adsk.fusion.ExtentDirections.PositiveExtentDirection
                 if length * sk.nsign > 0 else adsk.fusion.ExtentDirections.NegativeExtentDirection)
    dist = adsk.fusion.DistanceExtentDefinition.create(adsk.core.ValueInput.createByReal(cm(abs(length))))
    ei.setOneSideExtent(dist, direction)
    return comp.features.extrudeFeatures.add(ei)


CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation


def safe(label, fn):
    try:
        fn()
        return True
    except Exception:
        FAILS.append(label)
        log("FAIL %s: %s" % (label, traceback.format_exc().strip().splitlines()[-1]))
        return False


def cyl(comp, label, axis, c0, length, a, b, r, op):
    def f():
        s = Sk(comp, axis, c0)
        s.circle(a, b, r)
        _extrude(s, s.pick(math.pi * r * r), length, op, label)
    return safe(label, f)


def ring(comp, label, axis, c0, length, a, b, ri, ro, op):
    def f():
        s = Sk(comp, axis, c0)
        s.circle(a, b, ro)
        s.circle(a, b, ri)
        _extrude(s, s.pick(math.pi * (ro * ro - ri * ri)), length, op, label)
    return safe(label, f)


def box(comp, label, axis, c0, length, a1, b1, a2, b2, op):
    def f():
        s = Sk(comp, axis, c0)
        s.rect(a1, b1, a2, b2)
        _extrude(s, s.pick(abs((a2 - a1) * (b2 - b1))), length, op, label)
    return safe(label, f)


def new_comp(name):
    occ = adsk.fusion.Design.cast(app.activeProduct).rootComponent.occurrences.addNewComponent(
        adsk.core.Matrix3D.create())
    occ.component.name = name
    return occ.component


def name_body(comp, name):
    if comp.bRepBodies.count:
        comp.bRepBodies.item(0).name = name


# ------------------------------------------------------------------ helical thread
def thread(comp, label, r_root, z0, length, profile_rz, op):
    """Sweep the (r, dz) profile along a right-hand helix starting at (r_root, 0, z0)."""
    def f():
        tbm = adsk.fusion.TemporaryBRepManager.get()
        turns = length / THR_PITCH
        wire = tbm.createHelixWire(adsk.core.Point3D.create(0, 0, cm(z0)),
                                   adsk.core.Vector3D.create(0, 0, 1),
                                   adsk.core.Point3D.create(cm(r_root), 0, cm(z0)),
                                   cm(THR_PITCH), turns, 0)
        hb = comp.bRepBodies.add(wire)
        s = Sk(comp, 'y', 0)
        s.poly([(r, z0 + dz) for (r, dz) in profile_rz])
        prof = s.s.profiles.item(0)
        path = comp.features.createPath(hb.edges.item(0), True)
        si = comp.features.sweepFeatures.createInput(prof, path, op)
        si.orientation = adsk.fusion.SweepOrientationTypes.PerpendicularOrientationType
        comp.features.sweepFeatures.add(si)
        hb.deleteMe()
    return safe(label, f)


# male ridge (on the body necks) and matching female groove (in cap / base sleeves)
RIDGE = [(R_NECK - 0.2, -1.6), (R_RIDGE, -0.4), (R_RIDGE, 0.4), (R_NECK - 0.2, 1.6)]
GROOVE = [(R_NECK - 0.4, -1.9), (R_RIDGE + GAP, -0.8), (R_RIDGE + GAP, 0.8), (R_NECK - 0.4, 1.9)]


def ring_radii():
    return [RING_R0 + i * RING_PITCH for i in range(N_RINGS)]


def pogo_angles():
    return [math.radians(200 + 25 * i) for i in range(N_RINGS)]


# ------------------------------------------------------------------ BASE
def build_base():
    c = new_comp("Base")
    cyl(c, "base_solid", 'z', BASE_Z0, H_BASE, 0, 0, R, NEW)
    name_body(c, "Base")
    cyl(c, "base_bore", 'z', BASE_Z0 + PLATE, H_BASE - PLATE, 0, 0, R_SLEEVE, CUT)
    # shelf that carries the contact rings (top face at z=23, meets the body's bottom face)
    ring(c, "base_shelf", 'z', 18.0, 5.0, 0, 0, R_BORE_END, R_SLEEVE + 0.05, JOIN)
    # female thread: starts at the deep end (z=25) and runs out through the open rim
    thread(c, "base_groove", R_NECK, BODY_Z0 + 2.0, THR_LEN + THR_PITCH, GROOVE, CUT)
    # contact rings (grooves in the shelf top face)
    for i, rr in enumerate(ring_radii()):
        ring(c, "base_ring%d" % i, 'z', BODY_Z0, -RING_DEPTH, 0, 0, rr - RING_W / 2, rr + RING_W / 2, CUT)
    # DS18B20 probe hole in the floor
    cyl(c, "base_ds18b20", 'z', BASE_Z0, PLATE, 20.0, 0, 3.1, CUT)
    # 0.91" OLED window in the -Y wall (30.5 x 11.8)
    box(c, "base_oled", 'y', -R - 1, 8.0, -15.25, 5.0, 15.25, 16.8, CUT)
    # three buttons in the +X wall
    for k, yy in enumerate((-12.0, 0.0, 12.0)):
        cyl(c, "base_btn%d" % k, 'x', R + 1, -10.0, yy, 10.0, 3.0, CUT)
    # USB-C slot in the -X wall
    box(c, "base_usb", 'x', -R - 1, 10.0, -5.0, 7.0, 5.0, 11.0, CUT)
    # channel notch and feed hole into the bay (+Y)
    box(c, "base_notch", 'z', 12.0, H_BASE - 12.0, -CH_W / 2, R - NOTCH_D, CH_W / 2, R + 1, CUT)
    cyl(c, "base_feed", 'y', R + 1, -9.0, 0.0, 14.0, 2.5, CUT)
    return c


# ------------------------------------------------------------------ BODY
def build_body():
    c = new_comp("Body")
    cyl(c, "body_solid", 'z', BODY_Z0, BODY_LEN, 0, 0, R, NEW)
    name_body(c, "Body")
    ring(c, "neck_bottom", 'z', BODY_Z0, NECK, 0, 0, R_NECK, R + 1, CUT)
    ring(c, "neck_top", 'z', BODY_Z1 - NECK, NECK, 0, 0, R_NECK, R + 1, CUT)
    cyl(c, "bore_main", 'z', H_BASE, H_BODY_FULL, 0, 0, R - BODY_WALL, CUT)
    cyl(c, "bore_bottom_end", 'z', BODY_Z0 + 3.0, NECK - 3.0, 0, 0, R_BORE_END, CUT)   # 3 mm bulkhead stays
    cyl(c, "bore_top_end", 'z', BODY_Z1 - NECK, NECK, 0, 0, R_BORE_END, CUT)
    # male threads
    thread(c, "ridge_bottom", R_NECK, BODY_Z0 + 2.0, THR_LEN, RIDGE, JOIN)
    thread(c, "ridge_top", R_NECK, CAP_Z0 + 2.0, THR_LEN, RIDGE, JOIN)
    # spring-pin holes in both end faces
    rr, an = ring_radii(), pogo_angles()
    for i in range(N_RINGS):
        x, y = rr[i] * math.cos(an[i]), rr[i] * math.sin(an[i])
        cyl(c, "pogo_bottom%d" % i, 'z', BODY_Z0, POGO_DEPTH, x, y, POGO_D / 2, CUT)
        cyl(c, "pogo_top%d" % i, 'z', BODY_Z1, -POGO_DEPTH, x, y, POGO_D / 2, CUT)
    # wire channel (+Y) 6 x 3 over the full-diameter section, with cover-strip recess
    box(c, "wire_channel", 'z', H_BASE, H_BODY_FULL, -CH_W / 2, R - CH_D, CH_W / 2, R + 1, CUT)
    box(c, "cover_recess", 'z', H_BASE, H_BODY_FULL, -COVER_W / 2, R - COVER_D, COVER_W / 2, R + 1, CUT)
    return c


# ------------------------------------------------------------------ CAP
def build_cap():
    c = new_comp("Cap")
    cyl(c, "cap_solid", 'z', CAP_Z0, H_CAP, 0, 0, R, NEW)
    name_body(c, "Cap")
    cyl(c, "cap_bore", 'z', CAP_Z0, H_CAP - PLATE, 0, 0, R_SLEEVE, CUT)
    thread(c, "cap_groove", R_NECK, CAP_Z0 + 2.0 - THR_PITCH, THR_LEN + THR_PITCH, GROOVE, CUT)
    # contact rings in the ceiling
    for i, rr in enumerate(ring_radii()):
        ring(c, "cap_ring%d" % i, 'z', CAP_CEIL, RING_DEPTH, 0, 0, rr - RING_W / 2, rr + RING_W / 2, CUT)
    # ToF window
    if TOF_FACE == "inside":
        cyl(c, "tof_recess", 'z', CAP_CEIL, PLATE - TOF_SKIN, 0, 0, TOF_D / 2, CUT)
        ring(c, "tof_gasket", 'z', CAP_CEIL, TOF_GROOVE_D, 0, 0, TOF_GROOVE_IN, TOF_GROOVE_OUT, CUT)
    else:
        cyl(c, "tof_pocket", 'z', CAP_TOP, -(PLATE - TOF_SKIN), 0, 0, TOF_D / 2, CUT)
    # spout boss, drinking hole, vent
    cyl(c, "boss", 'z', CAP_TOP, BOSS_H, SPOUT_X, 0, BOSS_R, JOIN)
    cyl(c, "drink_hole", 'z', CAP_TOP + BOSS_H, -(BOSS_H + PLATE), SPOUT_X, 0, DRINK_D / 2, CUT)
    cyl(c, "vent", 'z', CAP_TOP + 1.0, -(PLATE + 1.0), -SPOUT_X, 0, VENT_D / 2, CUT)
    # A3144 pocket under the lid magnet, cut from the inside
    hx = SPOUT_X + 5.0
    top_skin = CAP_TOP + BOSS_H - HALL_SKIN
    box(c, "hall_pocket", 'z', CAP_CEIL, top_skin - CAP_CEIL, hx - HALL_W / 2, -HALL_L / 2,
        hx + HALL_W / 2, HALL_L / 2, CUT)
    # hinge posts + pin hole
    z_hi = CAP_TOP + BOSS_H + LID_Z_GAP + LID_T
    for side in (1, -1):
        y1, y2 = (5.0, 8.0) if side > 0 else (-8.0, -5.0)
        box(c, "hinge_post%d" % side, 'z', CAP_TOP, z_hi - CAP_TOP, HINGE_X - 2, y1, HINGE_X + 2, y2, JOIN)
    pin_z = CAP_TOP + BOSS_H + LID_Z_GAP + LID_T / 2
    cyl(c, "cap_pin_hole", 'y', -9.0, 18.0, HINGE_X, pin_z, PIN_D / 2, CUT)
    # wire notch
    box(c, "cap_notch", 'z', CAP_Z0, H_CAP - 0.0, -CH_W / 2, R - NOTCH_D, CH_W / 2, R + 1, CUT)
    return c


# ------------------------------------------------------------------ LID
def build_lid():
    c = new_comp("Lid")
    z0 = CAP_TOP + BOSS_H + LID_Z_GAP
    cyl(c, "lid_disc", 'z', z0, LID_T, SPOUT_X, 0, LID_R, NEW)
    name_body(c, "Lid")
    box(c, "lid_arm", 'z', z0, LID_T, SPOUT_X + LID_R - 1.0, -4.5, HINGE_X + 2, 4.5, JOIN)
    cyl(c, "lid_magnet", 'z', z0, MAGNET_H, SPOUT_X + 5.0, 0, MAGNET_D / 2, CUT)
    cyl(c, "lid_pin_hole", 'y', -9.0, 18.0, HINGE_X, z0 + LID_T / 2, PIN_D / 2, CUT)
    return c


# ------------------------------------------------------------------ report
def body_report(design):
    out = []
    for occ in design.rootComponent.occurrences:
        for b in occ.component.bRepBodies:
            bb = b.boundingBox
            p = b.physicalProperties
            out.append("%-5s solids=%d valid=%s vol=%.1f cm3 bbox z=%.2f..%.2f  xy=+-%.2f"
                       % (b.name, b.lumps.count, b.isSolid, p.volume,
                          bb.minPoint.z * 10, bb.maxPoint.z * 10, bb.maxPoint.x * 10))
    return out


def run(context):
    t0 = time.time()
    here = os.path.dirname(os.path.realpath(__file__))
    try:
        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType)
        design = adsk.fusion.Design.cast(app.activeProduct)
        design.designType = adsk.fusion.DesignTypes.DirectDesignType
        design.fusionUnitsManager.distanceDisplayUnits = adsk.fusion.DistanceUnits.MillimeterDistanceUnits
        log("TOF_FACE=%s" % TOF_FACE)
        build_base()
        build_body()
        build_cap()
        build_lid()
        for line in body_report(design):
            log(line)
        # export
        outdir = os.path.join(here, "out")
        os.makedirs(outdir, exist_ok=True)
        em = design.exportManager
        for occ in design.rootComponent.occurrences:
            safe("stl " + occ.component.name, lambda occ=occ: em.execute(
                em.createSTLExportOptions(occ.component, os.path.join(outdir, "bottle_v3_%s.stl" % occ.component.name.lower()))))
        safe("f3d", lambda: em.execute(em.createFusionArchiveExportOptions(os.path.join(outdir, "bottle_v3.f3d"))))
        app.activeViewport.fit()
    except Exception:
        log("EXCEPTION\n" + traceback.format_exc())
        FAILS.append("exception")
    log("failures: %s" % (FAILS or "none"))
    log("elapsed %.1f s" % (time.time() - t0))
    with open(os.path.join(here, "last_run.log"), "w") as fh:
        fh.write("\n".join(LOG))
    if not os.path.exists(os.path.join(here, "quiet.flag")):
        ui.messageBox("\n".join(LOG[-14:]), "Bottle v3")
