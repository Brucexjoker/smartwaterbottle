"""Geometric analysis of the VL53L0X field of view inside the water chamber.

Pure Python (no Fusion imports).  The sensor sits at radius ``r_s`` on the +Y
side of the bottle, ``depth_to_floor`` above the chamber floor, and is tilted
``angle`` degrees inward (towards -Y) from vertical.

This is ray geometry only.  It predicts where the nominal cone meets the wall
and the water surface; it does not predict signal strength, multipath, window
crosstalk or the behaviour of a specular water surface.  Those need the
measured-volume calibration described in documentation/VALIDATION_PLAN.md.
"""
import math

WATER_INDEX_940NM = 1.327


def _ray_dirs(angle_deg, half_fov_deg, rings=14, spokes=48):
    """Unit direction vectors that sample the cone uniformly in solid angle."""
    tilt = math.radians(angle_deg)
    axis = (0.0, -math.sin(tilt), -math.cos(tilt))
    u = (1.0, 0.0, 0.0)
    v = (0.0, math.cos(tilt), -math.sin(tilt))
    dirs = [axis]
    half = math.radians(half_fov_deg)
    for ring in range(1, rings + 1):
        # equal solid-angle rings
        cos_theta = 1.0 - (1.0 - math.cos(half)) * (ring - 0.5) / rings
        theta = math.acos(cos_theta)
        for spoke in range(spokes):
            phi = 2.0 * math.pi * (spoke + 0.5 * (ring % 2)) / spokes
            sin_t = math.sin(theta)
            dirs.append(tuple(
                math.cos(theta) * axis[k] + sin_t * (math.cos(phi) * u[k] + math.sin(phi) * v[k])
                for k in range(3)))
    return dirs


def _wall_hit_depth(r_s, radius, direction):
    """Depth below the sensor at which a ray from (0, r_s) meets the cylinder wall."""
    dx, dy, dz = direction
    a = dx * dx + dy * dy
    if a < 1e-12:
        return float("inf")
    b = 2.0 * r_s * dy
    c = r_s * r_s - radius * radius
    disc = b * b - 4.0 * a * c
    t = (-b + math.sqrt(disc)) / (2.0 * a)
    return -dz * t


def edge_ray_depths(r_s, radius, angle_deg, half_fov_deg):
    """Wall-hit depths of the two cone edge rays in the tilt plane.

    Returns (near_wall_depth, far_wall_depth); ``inf`` when the edge ray never
    reaches that wall.
    """
    near_angle = math.radians(half_fov_deg - angle_deg)    # outward from vertical
    far_angle = math.radians(half_fov_deg + angle_deg)     # inward from vertical
    near = (radius - r_s) / math.tan(near_angle) if near_angle > 1e-9 else float("inf")
    far = (radius + r_s) / math.tan(far_angle) if far_angle > 1e-9 else float("inf")
    return near, far


def surface_fraction(r_s, radius, angle_deg, half_fov_deg, depth):
    """Fraction of the cone (by solid angle) that reaches a plane at ``depth`` before the wall."""
    dirs = _ray_dirs(angle_deg, half_fov_deg)
    reached = sum(1 for direction in dirs if _wall_hit_depth(r_s, radius, direction) >= depth)
    return reached / len(dirs)


def analyse(r_s, radius, depth_to_floor, clearance, angles, fov_full_deg, fill_fractions=(0.0, 0.25, 0.5, 0.75, 1.0)):
    """Tabulate the optical geometry for each candidate angle and fill level."""
    half = fov_full_deg / 2.0
    water_column = depth_to_floor - clearance
    rows = []
    for angle in angles:
        tilt = math.radians(angle)
        near, far = edge_ray_depths(r_s, radius, angle, half)
        axis_wall = (radius + r_s) / math.tan(tilt) if angle > 0 else float("inf")
        levels = []
        for fraction in fill_fractions:
            depth = depth_to_floor - fraction * water_column     # sensor to target plane
            slant = depth / math.cos(tilt)
            spot_r = r_s - depth * math.tan(tilt)                # signed radial position of the axis hit
            levels.append({
                "fill_fraction": fraction,
                "vertical_distance": depth,
                "axial_distance": slant,
                "cosine_error": slant - depth,
                "spot_radial_position": spot_r,
                "axis_reaches_surface": axis_wall >= depth,
                "cone_fraction_on_surface": surface_fraction(r_s, radius, angle, half, depth),
            })
        rows.append({
            "angle": angle,
            "near_wall_depth": near,
            "far_wall_depth": far,
            "axis_wall_depth": axis_wall,
            "specular_return_inside_fov": angle <= half / 2.0,
            "levels": levels,
        })
    return rows


def offset_sweep(radius, depth_to_floor, clearance, angles, fov_full_deg, offsets):
    """Cone fraction reaching the empty-bottle floor and the full surface for several radial offsets."""
    half = fov_full_deg / 2.0
    table = []
    for r_s in offsets:
        for angle in angles:
            near, far = edge_ray_depths(r_s, radius, angle, half)
            table.append({
                "r_s": r_s,
                "angle": angle,
                "near_wall_depth": near,
                "far_wall_depth": far,
                "fraction_empty": surface_fraction(r_s, radius, angle, half, depth_to_floor),
                "fraction_full": surface_fraction(r_s, radius, angle, half, clearance),
            })
    return table


def fmt(value, digits=1):
    if value == float("inf"):
        return "none"
    return ("%." + str(digits) + "f") % value
