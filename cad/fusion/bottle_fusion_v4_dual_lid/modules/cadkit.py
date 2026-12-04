"""Small Fusion 360 geometry toolkit used by every V4 module.

Conventions
-----------
* All arguments are millimetres / degrees; the Fusion API works in centimetres,
  the conversion happens only here (``MM``).
* Transient solids are made with ``TemporaryBRepManager`` (boxes, cylinders,
  cones, tori in any orientation) and combined with booleans.
* A printed part is a ``Part``: usually a named sketch revolved about Z, then
  named groups of transient tool bodies joined / cut through Base + Combine
  features, and helical thread sweeps.  Reference parts are single base features.
"""
import math

import adsk.core
import adsk.fusion

MM = 0.1

JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
CUT = adsk.fusion.FeatureOperations.CutFeatureOperation
NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation

_UNION = adsk.fusion.BooleanTypes.UnionBooleanType
_DIFF = adsk.fusion.BooleanTypes.DifferenceBooleanType
_COMMON = adsk.fusion.BooleanTypes.IntersectionBooleanType


def tbm():
    return adsk.fusion.TemporaryBRepManager.get()


def pt(x, y, z):
    return adsk.core.Point3D.create(x * MM, y * MM, z * MM)


def vec(x, y, z):
    return adsk.core.Vector3D.create(x, y, z)


# --------------------------------------------------------------------------- transient solids
def obox(center, x_dir, y_dir, size_x, size_y, size_z):
    """Box centred on ``center`` with its X/Y sides along the given directions."""
    box_def = adsk.core.OrientedBoundingBox3D.create(
        pt(*center), vec(*x_dir), vec(*y_dir), size_x * MM, size_y * MM, size_z * MM)
    return tbm().createBox(box_def)


def box(x0, x1, y0, y1, z0, z1):
    """Axis-aligned box from its extents."""
    return obox(((x0 + x1) / 2.0, (y0 + y1) / 2.0, (z0 + z1) / 2.0), (1, 0, 0), (0, 1, 0),
                abs(x1 - x0), abs(y1 - y0), abs(z1 - z0))


def cyl(p1, p2, r1, r2=None):
    """Cylinder (or cone when r2 differs) between two points."""
    return tbm().createCylinderOrCone(pt(*p1), r1 * MM, pt(*p2), (r1 if r2 is None else r2) * MM)


def zcyl(x, y, z0, z1, r):
    return cyl((x, y, z0), (x, y, z1), r)


def ztube(z0, z1, r_in, r_out):
    """Ring centred on the Z axis."""
    outer = zcyl(0, 0, z0, z1, r_out)
    return cut(outer, zcyl(0, 0, z0 - 1.0, z1 + 1.0, r_in))


def torus(center, axis, major, minor):
    return tbm().createTorus(pt(*center), vec(*axis), major * MM, minor * MM)


def copy(body):
    return tbm().copy(body)


def union(target, *tools):
    for tool in tools:
        tbm().booleanOperation(target, tool, _UNION)
    return target


def cut(target, *tools):
    for tool in tools:
        tbm().booleanOperation(target, tool, _DIFF)
    return target


def common(target, tool):
    tbm().booleanOperation(target, tool, _COMMON)
    return target


def rotated(body, origin, axis, angle_deg):
    """Return a copy of a body rotated about an axis through ``origin`` (mm)."""
    matrix = adsk.core.Matrix3D.create()
    matrix.setToRotation(math.radians(angle_deg), vec(*axis), pt(*origin))
    result = copy(body)
    tbm().transform(result, matrix)
    return result


def moved(body, dx=0.0, dy=0.0, dz=0.0, about_z_deg=0.0):
    """Return a copy of a body rotated about the Z axis, then translated (mm)."""
    matrix = adsk.core.Matrix3D.create()
    if about_z_deg:
        matrix.setToRotation(math.radians(about_z_deg), vec(0, 0, 1), pt(0, 0, 0))
    shift = adsk.core.Matrix3D.create()
    shift.translation = adsk.core.Vector3D.create(dx * MM, dy * MM, dz * MM)
    matrix.transformBy(shift)
    result = copy(body)
    tbm().transform(result, matrix)
    return result


def polar(radius, angle_deg, z=0.0):
    angle = math.radians(angle_deg)
    return (radius * math.cos(angle), radius * math.sin(angle), z)


def radial_dirs(angle_deg):
    """(radial, tangential) unit vectors for an azimuth."""
    angle = math.radians(angle_deg)
    return (math.cos(angle), math.sin(angle), 0.0), (-math.sin(angle), math.cos(angle), 0.0)


def radial_box(angle_deg, r0, r1, width, z0, z1, t_offset=0.0):
    """Box spanning r0..r1 along an azimuth, ``width`` tangentially, z0..z1."""
    radial, tangent = radial_dirs(angle_deg)
    r_mid = (r0 + r1) / 2.0
    center = (radial[0] * r_mid + tangent[0] * t_offset,
              radial[1] * r_mid + tangent[1] * t_offset,
              (z0 + z1) / 2.0)
    return obox(center, radial, tangent, abs(r1 - r0), width, abs(z1 - z0))


def radial_cyl(angle_deg, r0, r1, z, radius, t_offset=0.0):
    """Cylinder whose axis is radial at the given azimuth and height."""
    radial, tangent = radial_dirs(angle_deg)
    p1 = (radial[0] * r0 + tangent[0] * t_offset, radial[1] * r0 + tangent[1] * t_offset, z)
    p2 = (radial[0] * r1 + tangent[0] * t_offset, radial[1] * r1 + tangent[1] * t_offset, z)
    return cyl(p1, p2, radius)


def rrect(x0, x1, y0, y1, z0, z1, r):
    """Vertical prism with a rounded-rectangle footprint."""
    body = box(x0 + r, x1 - r, y0, y1, z0, z1)
    union(body, box(x0, x1, y0 + r, y1 - r, z0, z1))
    for cx in (x0 + r, x1 - r):
        for cy in (y0 + r, y1 - r):
            union(body, zcyl(cx, cy, z0, z1, r))
    return body


def within(body, radius, z0=-50.0, z1=400.0):
    """Clip a transient body to a cylinder about the Z axis."""
    return common(body, zcyl(0, 0, z0, z1, radius))


def volume_ml(body):
    """Volume of a (transient or model) body in millilitres (= cm^3)."""
    return body.volume


# --------------------------------------------------------------------------- model features
def add_base_body(comp, temp_body, feature_name, body_name=None):
    """Insert a transient body into a component through a named base feature."""
    feature = comp.features.baseFeatures.add()
    feature.startEdit()
    comp.bRepBodies.add(temp_body, feature)
    feature.finishEdit()
    feature.name = feature_name
    body = feature.bodies.item(0)
    if body_name:
        body.name = body_name
    return body


class Part:
    """Builds one named body inside a component."""

    def __init__(self, comp, name, log=None):
        self.comp = comp
        self.name = name
        self.body = None
        self._pending = []
        self._log = log

    # ---- starting solid ----
    def revolve(self, profile, sketch_name=None, axis_y=None):
        """Revolve a closed (r, z) profile 360 degrees about a vertical axis.

        ``profile`` is a list of (r, z) points; an entry ("arc", (r_mid, z_mid), (r_end, z_end))
        draws a three-point arc from the previous point.  By default the axis is the Z axis and
        the sketch lies on the XZ plane.  With ``axis_y`` the axis is the vertical line through
        (0, axis_y) and the sketch lies on the YZ plane (used for the off-centre drinking spout).
        """
        comp = self.comp
        offset = axis_y is not None
        sketch = comp.sketches.add(comp.yZConstructionPlane if offset else comp.xZConstructionPlane)
        sketch.name = sketch_name or (self.name + "_profile")
        sketch.isComputeDeferred = True

        def sk(r, z):
            if offset:
                return sketch.modelToSketchSpace(pt(0.0, axis_y + r, z))
            return sketch.modelToSketchSpace(pt(r, 0.0, z))

        lines = sketch.sketchCurves.sketchLines
        arcs = sketch.sketchCurves.sketchArcs
        # the first segment closes the loop from the last point back to the first
        previous = profile[-1][2] if profile[-1][0] == "arc" else profile[-1]
        for entry in profile:
            if entry[0] == "arc":
                arcs.addByThreePoints(sk(*previous), sk(*entry[1]), sk(*entry[2]))
                previous = entry[2]
            else:
                lines.addByTwoPoints(sk(*previous), sk(*entry))
                previous = entry
        sketch.isComputeDeferred = False
        if sketch.profiles.count != 1:
            raise RuntimeError("%s: expected one closed profile, found %d" % (sketch.name, sketch.profiles.count))
        revolves = comp.features.revolveFeatures
        axis = comp.zConstructionAxis
        if offset:
            z_values = [(entry[2] if entry[0] == "arc" else entry)[1] for entry in profile]
            axis = lines.addByTwoPoints(sk(0.0, min(z_values) - 2.0), sk(0.0, max(z_values) + 2.0))
            axis.isConstruction = True
        revolve_input = revolves.createInput(sketch.profiles.item(0), axis, NEW)
        revolve_input.setAngleExtent(False, adsk.core.ValueInput.createByString("360 deg"))
        feature = revolves.add(revolve_input)
        feature.name = self.name + "_revolve"
        self.body = feature.bodies.item(0)
        self.body.name = self.name
        sketch.isVisible = False
        return self

    def solid(self, temp_body):
        """Start from a transient body."""
        self.body = add_base_body(self.comp, temp_body, self.name + "_solid", self.name)
        return self

    # ---- queued boolean details ----
    def add(self, temp_body, label="add"):
        self._pending.append(("join", temp_body, label))
        return self

    def cut(self, temp_body, label="cut"):
        self._pending.append(("cut", temp_body, label))
        return self

    def flush(self):
        """Apply queued joins / cuts in order, batching consecutive operations of one kind."""
        index = 0
        batch_number = 0
        while index < len(self._pending):
            kind = self._pending[index][0]
            labels = []
            tool = None
            while index < len(self._pending) and self._pending[index][0] == kind:
                _kind, temp_body, label = self._pending[index]
                tool = temp_body if tool is None else union(tool, temp_body)
                labels.append(label)
                index += 1
            batch_number += 1
            feature_name = "%s_%s%d" % (self.name, kind, batch_number)
            tool_body = add_base_body(self.comp, tool, feature_name + "_tools", feature_name + "_tool")
            tools = adsk.core.ObjectCollection.create()
            tools.add(tool_body)
            combines = self.comp.features.combineFeatures
            combine_input = combines.createInput(self.body, tools)
            combine_input.operation = JOIN if kind == "join" else CUT
            combine_input.isKeepToolBodies = False
            feature = combines.add(combine_input)
            feature.name = feature_name
            if self._log:
                self._log("    %s: %s" % (feature_name, ", ".join(labels)))
        self._pending = []
        self._refresh()
        return self

    def _refresh(self):
        """Re-resolve the body after features that may replace it."""
        bodies = self.comp.bRepBodies
        for index in range(bodies.count):
            candidate = bodies.item(index)
            if candidate.name == self.name and candidate.isSolid:
                self.body = candidate
                return
        raise RuntimeError("body %s lost" % self.name)

    # ---- helical thread ----
    def thread(self, label, r_ref, z_start, pitch, turns, profile, operation):
        """Sweep a closed (r, z) profile along a right-hand helix.

        ``profile`` is given for azimuth 0 at the start of the helix; ``r_ref`` is the helix radius.
        """
        self.flush()
        comp = self.comp
        # Path helix plus a parallel guide-rail helix: the rail fixes the profile orientation,
        # so the section stays radial for the whole length (a plain perpendicular sweep twists).
        r_rail = max(r for r, _z in profile)
        helix_bodies = []
        for suffix, radius in (("path", r_ref), ("rail", r_rail)):
            wire = tbm().createHelixWire(pt(0, 0, z_start), vec(0, 0, 1), pt(radius, 0, z_start),
                                         pitch * MM, turns, 0)
            helix_feature = comp.features.baseFeatures.add()
            helix_feature.startEdit()
            comp.bRepBodies.add(wire, helix_feature)
            helix_feature.finishEdit()
            helix_feature.name = "%s_%s_helix_%s" % (self.name, label, suffix)
            helix_body = helix_feature.bodies.item(0)
            helix_body.name = "%s_%s_helix_%s" % (self.name, label, suffix)
            helix_bodies.append(helix_body)
        helix_body, rail_body = helix_bodies

        sketch = comp.sketches.add(comp.xZConstructionPlane)
        sketch.name = "%s_%s_profile" % (self.name, label)
        lines = sketch.sketchCurves.sketchLines
        sketch_points = [sketch.modelToSketchSpace(pt(r, 0.0, z)) for r, z in profile]
        for index in range(len(sketch_points)):
            lines.addByTwoPoints(sketch_points[index], sketch_points[(index + 1) % len(sketch_points)])
        path = comp.features.createPath(helix_body.edges.item(0), False)
        sweeps = comp.features.sweepFeatures
        sweep_input = sweeps.createInput(sketch.profiles.item(0), path, operation)
        sweep_input.guideRail = comp.features.createPath(rail_body.edges.item(0), False)
        sweep_input.profileScaling = adsk.fusion.SweepProfileScalingOptions.SweepProfileNoScalingOption
        sweep_input.participantBodies = [self.body]
        feature = sweeps.add(sweep_input)
        feature.name = "%s_%s_sweep" % (self.name, label)
        sketch.isVisible = False
        for index, wire_body in enumerate((helix_body, rail_body)):
            comp.features.removeFeatures.add(wire_body).name = "%s_%s_helix_remove%d" % (self.name, label, index + 1)
        self._refresh()
        return self

    def done(self):
        self.flush()
        return self.body


def thread_profile(r_root, z_center, depth, crest, overlap, outward=True):
    """Trapezoid with 45 degree flanks.

    outward=True : ridge standing on a cylinder of radius r_root (male thread).
    outward=False: the same shape used as a cutting tool reaching outward to r_root + depth.
    ``overlap`` buries the profile base into the parent body so the sweep fuses cleanly.
    """
    half_crest = crest / 2.0
    half_base = half_crest + depth + overlap
    r0 = r_root - overlap
    r1 = r_root + depth
    return [(r0, z_center - half_base), (r1, z_center - half_crest),
            (r1, z_center + half_crest), (r0, z_center + half_base)]


# --------------------------------------------------------------------------- appearance
_APPEARANCE_CACHE = {}


def _base_appearance(app):
    libraries = app.materialLibraries
    for library_name in ("Fusion Appearance Library", "Fusion 360 Appearance Library"):
        library = libraries.itemByName(library_name)
        if not library:
            continue
        for candidate in ("Plastic - Matte (White)", "Plastic - Matte (Yellow)", "ABS (White)"):
            appearance = library.appearances.itemByName(candidate)
            if appearance:
                return appearance
    return None


def colour(design, name, rgb):
    """Return (creating on first use) a solid-colour appearance in the design."""
    key = (design.parentDocument.name, name)
    cached = _APPEARANCE_CACHE.get(key)
    if cached and cached.isValid:
        return cached
    existing = design.appearances.itemByName("SWB_" + name)
    if existing:
        _APPEARANCE_CACHE[key] = existing
        return existing
    base = _base_appearance(adsk.core.Application.get())
    if not base:
        return None
    appearance = design.appearances.addByCopy(base, "SWB_" + name)
    for index in range(appearance.appearanceProperties.count):
        prop = adsk.core.ColorProperty.cast(appearance.appearanceProperties.item(index))
        if prop and prop.name in ("Color", "Colour"):
            prop.value = adsk.core.Color.create(rgb[0], rgb[1], rgb[2], 255)
            break
    _APPEARANCE_CACHE[key] = appearance
    return appearance


def paint(design, body, name, rgb, opacity=1.0):
    """Apply a named colour (and optional transparency) to a body; cosmetic only."""
    try:
        appearance = colour(design, name, rgb)
        if appearance:
            body.appearance = appearance
        if opacity < 1.0:
            body.opacity = opacity
    except Exception:  # appearance libraries differ between installations
        pass
