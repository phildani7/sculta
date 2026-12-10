"""Generate Sculta scripts for a 5-gear teaching toy (Bambu A1 mini, one plate, no supports).

Outputs:
  assembly.sculta - gears mounted on the base (preview + mesh check)
  plate.sculta    - every part laid flat for printing on a 180x180 bed
"""
import math

M = 1.5           # module (mm)  -> tooth pitch 4.71 mm, fine for a 0.4 nozzle
H = 6.0           # gear thickness
EXTRA_CD = 0.25   # extra centre distance per mesh -> FDM backlash
PEG_R = 3.5       # axle peg radius (7 mm)
BORE_R = 3.80     # gear bore radius (7.6 mm) -> 0.3 mm radial play
BASE_T = 3.0      # base plate thickness
BOSS_R, BOSS_H = 6.0, 1.2   # washer boss under each gear (keeps faces off the plate)
GEAR_Z0 = BASE_T + BOSS_H + 0.05            # gear bottom when mounted
# --- retaining clip (stopper) -------------------------------------------------
NECK_R = 2.6      # groove radius in the peg (5.2 mm)
CLIP_T = 1.6      # clip thickness
SHOULDER = GEAR_Z0 + H + 1.1                # clip rests here: clears raised labels/pointer
NECK_TOP = SHOULDER + CLIP_T + 0.2
CLIP_RI = 2.65    # clip hole (snug on the neck)
CLIP_RO = 7.5
CLIP_GAP = 4.3    # opening < neck diameter 5.2 -> snaps on
PEG_TOP = NECK_TOP + 0.9 + 1.0 + 1.0        # 45deg ramp, plain band, lead-in cone
# --- stand feet (for vertical use) -------------------------------------------
FOOT_W, FOOT_D, FOOT_H = 50.0, 34.0, 14.0
SLOT_W, SLOT_DEPTH = BASE_T + 0.3, 5.0
FOOT_X = 38.0

# name, teeth, angle (deg) of the step from the previous gear
CHAIN = [
    ("driver", 32, None),
    ("g16",    16, 35),
    ("g24",    24, -35),
    ("g12",    12, 40),
    ("output", 20, -40),
]


def rp(z):
    return M * z / 2


def root_r(z):
    return rp(z) - 1.25 * M


def outer_r(z):
    return rp(z) + M


# ---- assembled positions + phase-matched rotations --------------------------
pos, rot = [], []
for i, (name, z, step) in enumerate(CHAIN):
    if i == 0:
        pos.append((0.0, 0.0))
        rot.append(0.0)
        continue
    pz = CHAIN[i - 1][1]
    cd = rp(pz) + rp(z) + EXTRA_CD
    th = math.radians(step)
    px, py = pos[-1]
    pos.append((px + cd * math.cos(th), py + cd * math.sin(th)))
    # gear i-1 phase (in pitches) at the contact direction; gear i needs p1+p2 = 0.5
    p1 = ((step - rot[-1]) * pz / 360.0) % 1.0
    # p2 = ((step + 180 - r2) * z / 360) % 1 == 0.5 - p1
    r2 = step + 180.0 - (0.5 - p1) * 360.0 / z
    rot.append(r2 % 360.0)

# centre the chain on the base
xs = [p[0] for p in pos]
ys = [p[1] for p in pos]
minx = min(x - outer_r(c[1]) for x, c in zip(xs, CHAIN))
maxx = max(x + outer_r(c[1]) for x, c in zip(xs, CHAIN))
miny = min(y - outer_r(c[1]) for y, c in zip(ys, CHAIN))
maxy = max(y + outer_r(c[1]) for y, c in zip(ys, CHAIN))
MARGIN = 6.0
BASE_W = (maxx - minx) + 2 * MARGIN
BASE_D = (maxy - miny) + 2 * MARGIN
cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
pos = [(x - cx, y - cy) for x, y in pos]


def f(v):
    return f"{v:.3f}"


def gear_part(name, z, x, y, z0, r_deg):
    """Gear lying flat: bore, raised tooth-count label, crank (driver) or pointer (output)."""
    rr = root_r(z)
    # built-in font strokes are ~height/7 wide: 6.3 mm text -> 0.9 mm strokes (>= 2 nozzle widths).
    # Gears under 20 teeth have no room for that, so they stay unlabelled (count the teeth!).
    lbl_h = 6.3
    lbl_c = rr * 0.55
    lines = [f"{name} = gear({z}, module={M}, h={H}, z0=0)",
             f"  | cut(cyl({BORE_R}, {H + 4}, segs=64, z0=-2))",
             ]
    if z >= 20:
        lines.append(f"  | add(text3d(\"{z}\", height={lbl_h}, depth=0.8) | move(0, {f(lbl_c)}, {H - 0.2}))")
    if name == "driver":   # crank knob, prints upright, no overhang
        lines.append(f"  | add(cyl(3.5, 14, segs=48, z0={H - 0.2}) | move({f(-rr * 0.72)}, 0, 0))")
        lines.append(f"  | add(cone(3.5, 2.6, 1.2, segs=48) | move({f(-rr * 0.72)}, 0, {H - 0.2 + 14 + 0.6}))")
    if name == "output":   # arrow pointer so kids can count output turns
        a, b = rr * 0.35, rr * 0.92
        lines.append(f"  | add(extrude2d([({f(-2.2)}, {f(-a)}), ({f(2.2)}, {f(-a)}), (0, {f(-b)})], {H - 0.2}, {H + 0.8}))")
    lines.append(f"  | rot(0, 0, {f(r_deg)})")
    lines.append(f"  | move({f(x)}, {f(y)}, {f(z0)})")
    return "\n".join(lines)


COLORS = {
    "driver": (0.93, 0.33, 0.25), "g16": (0.98, 0.72, 0.15), "g24": (0.30, 0.70, 0.35),
    "g12": (0.20, 0.55, 0.90), "output": (0.60, 0.35, 0.80),
}


# one turned profile per peg (r, z): no stacked primitives -> no hidden ledges
PEG_PROFILE = "[" + ", ".join(f"({f(r)}, {f(z)})" for r, z in [
    (PEG_R, BASE_T - 0.2), (PEG_R, SHOULDER), (NECK_R, SHOULDER), (NECK_R, NECK_TOP),
    (PEG_R, NECK_TOP + 0.9), (PEG_R, PEG_TOP - 1.0), (PEG_R - 0.8, PEG_TOP)]) + "]"


def base_part(ox=0.0, oy=0.0):
    pegs = ", ".join(f"({f(x)}, {f(y)}, 0)" for x, y in pos)
    return "\n".join([
        f"base = box({f(BASE_W)}, {f(BASE_D)}, {BASE_T}, z0=0)",
        "  | bevel(vertical, 8, segs=6)",
        f"  | add(cyl({BOSS_R}, {BOSS_H + 0.2}, segs=48, z0={BASE_T - 0.2}), at=[{pegs}])",
        f"  | add(revolve({PEG_PROFILE}, segs=48), at=[{pegs}])",
        f"  | move({f(ox)}, {f(oy)}, 0)",
        '  | mat("base", color=(0.92, 0.92, 0.88), roughness=0.6)',
    ])


# C-clip drawn as one closed outline (outer arc CCW, inner arc back) -> no boolean slivers.
# Radial opening: half-angle from the gap at the hole (4.3 mm < 5.2 mm neck -> snaps on).
_ha = math.asin((CLIP_GAP / 2) / CLIP_RI)
_a0, _a1 = math.pi / 2 + _ha, math.pi / 2 - _ha + 2 * math.pi
_N = 56
_outer = [(CLIP_RO * math.cos(_a0 + (_a1 - _a0) * i / _N), CLIP_RO * math.sin(_a0 + (_a1 - _a0) * i / _N)) for i in range(_N + 1)]
_inner = [(CLIP_RI * math.cos(_a0 + (_a1 - _a0) * i / _N), CLIP_RI * math.sin(_a0 + (_a1 - _a0) * i / _N)) for i in range(_N, -1, -1)]
CLIP_OUTLINE = "[" + ", ".join(f"({f(px)}, {f(py)})" for px, py in _outer + _inner) + "]"


def clip_part(name, x, y, z0, r_deg=0.0):
    return "\n".join([
        f"{name} = extrude2d({CLIP_OUTLINE}, 0, {CLIP_T})",
        f"  | rot(0, 0, {f(r_deg)})",
        f"  | move({f(x)}, {f(y)}, {f(z0)})",
        f'  | mat("clip", color=(0.95, 0.95, 0.95), roughness=0.5)',
    ])


def foot_part(name, x, y, z0=0.0):
    return "\n".join([
        f"{name} = box({FOOT_W}, {FOOT_D}, {FOOT_H}, z0=0)",
        "  | bevel(vertical, 5, segs=4)",
        f"  | cut(box({FOOT_W + 2}, {SLOT_W}, {SLOT_DEPTH + 1}, z0={FOOT_H - SLOT_DEPTH}))",
        f"  | move({f(x)}, {f(y)}, {f(z0)})",
        '  | mat("foot", color=(0.35, 0.35, 0.38), roughness=0.6)',
    ])


def script(mode):
    """mode: 'flat' (assembled, lying), 'vertical' (assembled, standing in feet), 'plate' (print layout)."""
    out = ['units("mm")']
    names = [c[0] for c in CHAIN]
    if mode in ("flat", "vertical"):
        out.append(base_part())
        for (name, z, _), (x, y), r in zip(CHAIN, pos, rot):
            out.append(gear_part(name, z, x, y, GEAR_Z0, r))
            out.append(f'{name} = {name} | mat("{name}", color={COLORS[name]}, roughness=0.45)')
        for i, (x, y) in enumerate(pos):
            out.append(clip_part(f"clip{i + 1}", x, y, SHOULDER, 90 * i))
        parts = ["base"] + names + [f"clip{i + 1}" for i in range(len(pos))]
        if mode == "vertical":
            dz = BASE_D / 2 + (FOOT_H - SLOT_DEPTH)
            for p in parts:
                out.append(f"{p} = {p} | rot(90, 0, 0) | move(0, 0, {f(dz)})")
            out.append(foot_part("foot1", -FOOT_X, -BASE_T / 2))
            out.append(foot_part("foot2", FOOT_X, -BASE_T / 2))
            out += ["clearance(foot1, base)", "clearance(foot1, driver)", "clearance(foot2, output)"]
        out += [f"clearance({a}, {b})" for a, b in zip(names, names[1:])]
        out += [f"clearance(clip{i + 1}, {n})" for i, n in enumerate(names)]
        out += [f"clearance(clip{i + 1}, base)" for i in range(len(pos))]
    else:
        # 180 x 180 bed, origin at plate centre. Base along the back, gears in front.
        by = 90 - 5 - BASE_D / 2
        out.append(base_part(0, by))
        front = 90 - 5 - BASE_D - 6          # y of base front edge minus gap
        r1 = ["driver", "g24", "output"]
        r2 = ["g16", "g12"]
        zmap = {c[0]: c[1] for c in CHAIN}

        def row(names, ytop):
            widths = [2 * outer_r(zmap[n]) for n in names]
            gap = 6.0
            total = sum(widths) + gap * (len(names) - 1)
            x = -total / 2
            hmax = max(widths)
            res = []
            for n, w in zip(names, widths):
                res.append((n, x + w / 2, ytop - hmax / 2))
                x += w + gap
            return res, ytop - hmax - 6
        place1, ynext = row(r1, front)
        place2, _ = row(r2, ynext)
        for n, x, y in place1 + place2:
            out.append(gear_part(n, zmap[n], x, y, 0, 0))
            out.append(f'{n} = {n} | mat("{n}", color={COLORS[n]}, roughness=0.45)')
        # clips: columns either side of the front gear row
        for i, (x, y) in enumerate([(77, 2), (77, -15), (77, -32), (-77, 2), (-77, -15)]):
            out.append(clip_part(f"clip{i + 1}", x, y, 0))
        out.append(foot_part("foot1", -55, -67))
        out.append(foot_part("foot2", 55, -67))
    if mode == "plate":
        out = [ln for ln in out if "mat(" not in ln or not ln.startswith(tuple(n + " = " for n in names))]
        out = ["\n".join(l for l in blk.split("\n") if "| mat(" not in l) for blk in out]
    return "\n".join(out) + "\n"


for mode, fn in (("flat", "assembly.sculta"), ("vertical", "assembly_vertical.sculta"), ("plate", "plate.sculta")):
    open(fn, "w").write(script(mode))

print(f"base {BASE_W:.1f} x {BASE_D:.1f} mm")
for (n, z, _), (x, y), r in zip(CHAIN, pos, rot):
    print(f"{n:7s} {z:3d}T  OD {2*outer_r(z):5.1f}  at ({x:7.2f},{y:7.2f})  rot {r:6.2f}")
print(f"overall ratio driver:output = {CHAIN[0][1]}/{CHAIN[-1][1]} -> output turns {CHAIN[0][1]/CHAIN[-1][1]:.2f}x per crank turn")
