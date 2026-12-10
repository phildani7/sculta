"""Cybercab-inspired 2-seat robotaxi toy (no logos). One piece, no supports, Bambu A1 mini.

Print rules baked into the geometry:
  * flat underside, whole car sits on the bed (body skirt goes to z=0)
  * every outward-leaning face is < 45 deg from vertical
  * wheels: axis Y, centre at 0.7*R so the bottom is cut flat where the
    surface reaches 45 deg -> no wheel overhang steeper than 45 deg
  * details (windows, doors, light bars, wheel covers) are shallow engravings
"""
import math

L_HALF = 75.0        # body half-length (150 mm car)
W_HALF = 28.0        # body half-width
WR = 12.0            # wheel radius
WZ = 0.7 * WR        # wheel centre height
WHEEL_OUT = 31.0     # wheel outer face |y|
WB_HALF = 48.0       # half wheelbase


def f(v):
    return f"{v:.3f}"


def pts(seq):
    return "[" + ", ".join(f"({f(a)}, {f(b)})" for a, b in seq) + "]"


# --- side profile (x, z): low nose, long windshield, roof peak, fastback ---
side = [(-73.5, 0), (73.5, 0), (75.5, 4), (76.5, 8.5), (75.5, 11.5), (68, 15.5),
        (52, 21), (36, 23.5), (31, 23.8), (8, 37.5), (-6, 39), (-20, 37.8),
        (-42, 31.5), (-62, 24.5), (-72, 22), (-75.5, 17), (-75.5, 8), (-74.5, 3)]


def ccw(poly):
    a = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
            for i in range(len(poly)))
    return poly if a > 0 else list(reversed(poly))


def inset(poly, d):
    """Miter-offset a CCW polygon inward by d."""
    poly = ccw(poly)
    n = len(poly)
    out = []
    for i in range(n):
        p0, p1, p2 = poly[i - 1], poly[i], poly[(i + 1) % n]
        lines = []
        for a, b in ((p0, p1), (p1, p2)):
            dx, dy = b[0] - a[0], b[1] - a[1]
            ln = math.hypot(dx, dy)
            nx, ny = -dy / ln, dx / ln          # inward (left) normal
            lines.append(((a[0] + nx * d, a[1] + ny * d), (dx, dy)))
        (q1, d1), (q2, d2) = lines
        den = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(den) < 1e-9:
            out.append((p1[0] + (q1[0] - p0[0]) * 0 + q1[0] - p0[0] if False else q2[0], q2[1]))
            continue
        t = ((q2[0] - q1[0]) * d2[1] - (q2[1] - q1[1]) * d2[0]) / den
        out.append((q1[0] + d1[0] * t, q1[1] + d1[1] * t))
    return out

# --- plan view (x, y): rounded nose & tail (superellipse corners) ---
n = 14
front = []
for i in range(n + 1):
    t = (math.pi / 2) * i / n
    front.append((L_HALF - 12 + 12 * math.cos(t) ** 0.7 + 1, W_HALF - 10 + 10 * math.sin(t) ** 0.7))
rear = [(-x, y) for x, y in front]
outline = ([(x, -y) for x, y in reversed(front)] + front                # front corners, -y -> +y
           + list(reversed(rear)) + [(x, -y) for x, y in rear])          # rear corners, +y -> -y
# order: CCW check -> fix below in sculta by abs() of area is not available; compute here
area = sum(outline[i][0] * outline[(i + 1) % len(outline)][1] - outline[(i + 1) % len(outline)][0] * outline[i][1]
           for i in range(len(outline)))
if area < 0:
    outline.reverse()

# --- cross section (y, z): full-width lower body, tumblehome greenhouse ---
sect = [(-W_HALF, 0), (W_HALF, 0), (W_HALF, 20.5), (W_HALF - 2.5, 24.5),
        (W_HALF - 9, 39.5), (-(W_HALF - 9), 39.5), (-(W_HALF - 2.5), 24.5), (-W_HALF, 20.5)]

S = ['units("mm")']
# three-view intersection
S.append(f"_side = extrude2d({pts(side)}, -40, 40) | rot(90, 0, 0)")
S.append(f"_plan = extrude2d({pts(outline)}, -1, 45)")
S.append(f"_sect = extrude2d({pts(sect)}, -90, 90) | rot(90, 0, 90)")
S.append("_body = _side | intersect(_plan) | intersect(_sect)")
# report what the rotations did (sanity)

# wheel wells: shallow recess, then flattened wheels
wells = ", ".join(f"({f(x)}, {f(s * (W_HALF + 1.5))}, {f(WZ)})" for x in (-WB_HALF, WB_HALF) for s in (-1, 1))
S.append(f"_well = cyl({WR + 1.3}, 3.0, segs=64, axis=y)")
wheels = ", ".join(f"({f(x)}, {f(s * (WHEEL_OUT - 2.5))}, {f(WZ)})" for x in (-WB_HALF, WB_HALF) for s in (-1, 1))
S.append(f"_wheel = cyl({WR}, 5.0, segs=72, axis=y)")
# --- wheel faces: V-groove cover ring + countersunk hub (walls ~39 deg from vertical) ---
# ring stays above the bed: outer edge r=7.35 < wheel centre height 8.4
K = 1.25  # dr/dz of every engraved wall on a vertical face -> 38.7 deg overhang
def vring(r_apex, depth):
    return [(r_apex - (depth + 0.5) * K, 0.5), (r_apex, -depth), (r_apex + (depth + 0.5) * K, 0.5)]
ring = vring(6.6, 0.6)
hub = [(0, 0.5), ((2.0 + 0.5) * K, 0.5), (0, -2.0)]
S.append(f"_ringC = revolve({pts(ring)}, segs=72)")
S.append(f"_hubC = revolve({pts(hub)}, segs=40)")
S.append("_floor = box(200, 200, 20, z0=-20)")
cuts = []
for x in (-WB_HALF, WB_HALF):
    cuts.append(f"_ringC | rot(-90, 0, 0) | move({f(x)}, {f(WHEEL_OUT)}, {f(WZ)})")
    cuts.append(f"_ringC | rot(90, 0, 0) | move({f(x)}, {f(-WHEEL_OUT)}, {f(WZ)})")
    cuts.append(f"_hubC | rot(-90, 0, 0) | move({f(x)}, {f(WHEEL_OUT)}, {f(WZ)})")
    cuts.append(f"_hubC | rot(90, 0, 0) | move({f(x)}, {f(-WHEEL_OUT)}, {f(WZ)})")
S.append("_wheelCuts = union([" + ", ".join(cuts) + "])")
S.append(
    "car = _body"
    f"\n  | add(_wheel, at=[{wheels}])"
    "\n  | cut(_wheelCuts)"
    "\n  | cut(_floor)"
)

# --- glass: 0.6 mm recesses, cut by flared cutters built in each surface's own frame ---
# Cutter walls flare FLARE deg outward from the surface normal -> every rim is a blunt
# ~120 deg edge (no knife-edge lips) and no wall overhangs more than 45 deg.
G = 0.6
FLARE = 32.0
S.append(f"_sideIn = extrude2d({pts(inset(side, G))}, -40, 40) | rot(90, 0, 0)")
S.append(f"_sectIn = extrude2d({pts(inset(sect, G))}, -90, 90) | rot(90, 0, 90)")
S.append(f"_planIn = extrude2d({pts(inset(outline, G))}, -1, 45)")
S.append("_bodyIn = _sideIn | intersect(_sectIn) | intersect(_planIn)")


def flared(poly_uv):
    """loft from 1.5 mm below the surface to 3 mm above, flaring outward."""
    t = math.tan(math.radians(FLARE))
    secs = [(-1.5, inset(poly_uv, 1.5 * t)), (3.0, inset(poly_uv, -3.0 * t))]
    return "loft([" + ", ".join(f"({h}, {pts(p)})" for h, p in secs) + "])"


def on_profile(x):
    for (x0, z0), (x1, z1) in zip(side, side[1:] + side[:1]):
        if min(x0, x1) <= x <= max(x0, x1) and z0 > 1 and z1 > 1:
            return z0 + (z1 - z0) * (x - x0) / (x1 - x0)


# windshield: plane from (31, 23.8) to (8, 37.5)
ang = math.degrees(math.atan2(37.5 - 23.8, 31 - 8))
c = math.cos(math.radians(ang))
xc = 20.0
shield_uv = [((28 - xc) / c, -20.5), ((28 - xc) / c, 20.5), ((12 - xc) / c, 16.5), ((12 - xc) / c, -16.5)]
S.append(f"_shield = {flared(shield_uv)} | rot(0, {f(ang)}, 0) | move({f(xc)}, 0, {f(on_profile(xc))})")
# rear glass: fastback, approx plane through x=-25 .. -59
z25, z59 = on_profile(-25), on_profile(-59)
ang = math.degrees(math.atan2(z25 - z59, 34))
c = math.cos(math.radians(ang))
xc = -42.0
rear_uv = [((-25 - xc) / c, 15.5), ((-25 - xc) / c, -15.5), ((-59 - xc) / c, -20.5), ((-59 - xc) / c, 20.5)]
S.append(f"_rearg = {flared(rear_uv)} | rot(0, {f(-ang)}, 0) | move({f(xc)}, 0, {f((z25 + z59) / 2)})")
# side windows on the tumblehome face
TUMBLE = math.degrees(math.atan(6.5 / 15.0))
ct = math.cos(math.radians(TUMBLE))
win = [(20, 27.0), (7, 34.5), (-8, 35.8), (-22, 34.5), (-38, 30.0), (-16, 26.0)]
wx = sum(p[0] for p in win) / len(win)
wz = sum(p[1] for p in win) / len(win)
y_face = (W_HALF - 2.5) - (wz - 24.5) * math.tan(math.radians(TUMBLE))
winL = [(x - wx, -(z - wz) / ct) for x, z in win]     # local v points down the face for this rotation
winR = [(x - wx, (z - wz) / ct) for x, z in win]
R = 90 - TUMBLE
S.append(f"_winL = {flared(winL)} | rot({f(-R)}, 0, 0) | move({f(wx)}, {f(y_face)}, {f(wz)})")
S.append(f"_winR = {flared(winR)} | rot({f(R)}, 0, 0) | move({f(wx)}, {f(-y_face)}, {f(wz)})")
S.append("_glass = union([_shield, _rearg, _winL, _winR]) | cut(_bodyIn)")
S.append("car = car | cut(_glass)")

# --- light bars: triangular grooves, top wall 39 deg from vertical ---
def groove(xf, z0, d, outward):
    o = outward
    tri = [(xf - o * d, z0), (xf + o * 1.0, z0 + (d + 1.0) * K), (xf + o * 1.0, z0 - (d + 1.0) * 0.6)]
    return ccw(tri)
S.append(f"_lightF = extrude2d({pts(groove(76.0, 7.0, 0.7, 1))}, -16, 16) | rot(90, 0, 0)")
S.append(f"_lightR = extrude2d({pts(groove(-75.5, 12.0, 0.7, -1))}, -16, 16) | rot(90, 0, 0)")
S.append("car = car | cut(_lightF) | cut(_lightR)")

# --- door seams: 0.6 mm slots with pointed tops ---
seam_cuts = []
for x in (30.5, -26.0):
    poly = ccw([(x - 0.3, 7.0), (x + 0.3, 7.0), (x + 0.3, 18.0), (x, 18.4), (x - 0.3, 18.0)])
    seam_cuts.append(f"extrude2d({pts(poly)}, {-(W_HALF + 1.6)}, {-(W_HALF - 0.6)}) | rot(90, 0, 0)")
    seam_cuts.append(f"extrude2d({pts(poly)}, {W_HALF - 0.6}, {W_HALF + 1.6}) | rot(90, 0, 0)")
S.append("car = car | cut(union([" + ", ".join(seam_cuts) + "]))")
S.append('car = car | mat("champagne", color=(0.80, 0.70, 0.50), metallic=0.85, roughness=0.3)')

open("robotaxi.sculta", "w").write("\n".join(S) + "\n")
print("wrote robotaxi.sculta")
