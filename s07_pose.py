"""Stage coordinates in pixels. +x points towards the other bear in each local view."""

import itertools
from dataclasses import dataclass
from math import cos, pi, radians, sin
from types import SimpleNamespace

from scipy.interpolate import PchipInterpolator

FPS, DURATION = 30, 6
HEART = 4.36
TOUCH = 3.78


def smooth(a, b, x):
    u = min(1.0, max(0.0, (x - a) / (b - a)))
    return u * u * (3 - 2 * u)


def mix(a, b, u):
    return a + (b - a) * u


# A diagonal run-in followed by a short weight transfer and a closing step.
# The path interpolates *between* plants. Feet only move during swing.
TIMES = [0, 0.47, 0.90, 1.32, 1.74, 2.18, 2.69, 3.22]
X = [202, 228, 259, 292, 330, 368, 398, 409]
Y = [1114, 1152, 1196, 1241, 1285, 1326, 1356, 1365]
root_x = PchipInterpolator(TIMES, X)
root_y = PchipInterpolator(TIMES, Y)
arc = [39, 43, 45, 44, 42, 36, 27]


@dataclass
class Foot:
    x: float
    floor: float
    lift: float
    roll: float


def step(t, side, brown):
    # The leading paw differs, and the final two steps progressively shorten.
    first = 1 if brown else -1
    prev = Foot(202 + side * 50, 1114, 0, 0)
    for i, (start, end) in enumerate(itertools.pairwise(TIMES)):
        if side != first * (-1) ** i:
            continue
        lead = [0.49, 0.5, 0.5, 0.5, 0.46, 0.25, 0][i]
        x = X[i + 1] + lead * (X[i + 1] - X[i])
        y = Y[i + 1] + lead * (Y[i + 1] - Y[i])
        spread = [49, 49, 49, 45, 38, 33, 33][i]
        if i >= 5:
            x, y = X[-1], Y[-1]
        plant = Foot(x + side * spread, y - side * (5 + 9 * smooth(2, 5, i)), 0, 0)
        if t < start:
            break
        if t < end:
            f = (t - start) / (end - start)
            sweep = smooth(0.015, 0.895, f)
            h = sin(pi * smooth(0.018, 0.996, f)) ** 0.81
            return Foot(
                mix(prev.x, plant.x, sweep) + h * (12 + 2 * i),
                mix(prev.floor, plant.floor, sweep),
                h * arc[i] * (0.88 if side > 0 else 1),
                19 * sin(2 * pi * f) * h**0.5,
            )
        prev = plant
    return prev


def pose(t, brown):
    delta = 0.28 if brown else 0.44
    u = min(3.22, max(0, t - delta))
    phase = sum(min(1, max(0, (u - a) / (b - a))) for a, b in itertools.pairwise(TIMES))
    energy = smooth(-0.1, 0.37, t - delta) * (1 - smooth(2.42, 3.22, u))
    bob = (1 - cos(2 * pi * phase)) * 0.5 * energy
    sway = cos(pi * phase) * energy * (-1 if brown else 1)
    turn = smooth(1.27, 2.91, u)
    follow = smooth(1.46, 3.01, u)
    reach = smooth(2.21, 3.34, t - (0.1 if brown else 0))
    close = smooth(3.12, 3.98, t - (0.08 if brown else 0))
    hold = smooth(3.78, 4.24, t)
    breathe = sin((t - 3.85) * 4.1)
    rest = hold * sin((t - 3.84) * 2.87)
    dip = 12 * smooth(0.02, delta, t) * (1 - smooth(0, 0.29, u)) + 11 * sin(pi * close)
    x, y = float(root_x(u)), float(root_y(u))
    scale = 0.785 + 0.215 * (y - 1114) / 251
    lean = 7 * sway + 6 * energy - 6 * reach + (1 if brown else -1) * rest * 5
    # Position of the pelvis is independent of swing-foot clearance.
    x += (3 * sway + 2.5 * rest * (-1 if brown else 1)) * scale
    dy = dip - 19 * bob - 4 * hold * breathe
    yaw = 7 + smooth(0.02, 0.84, t - delta + 0.24) * 24 + 44 * turn + 7 * sway
    look = -9 + 43 * smooth(0, 0.78, t - (0.14 if not brown else 0))
    face = look + 31 * smooth(1.51, 2.73, u) - 32 * smooth(2.91, 3.91, t)
    tilt = (
        -2 * smooth(0.1, 0.79, t)
        + 4 * sin(phase * pi - 0.47) * energy
        - 1 * follow
        - 4 * close
        + (1 if brown else -1) * rest * 3
    )
    nod = -10 * sin(pi * reach) + 5 * sin(pi * close) + 3.6 * sin(2 * pi * phase - 1.1) * energy
    head_y = y + scale * (-404 + dy + nod + (-2 if brown else 2))
    # Anticipate contact. The renderer solves the last few pixels using the
    # tangent of the rotated cheek, without altering either face contour.
    head_x = x + scale * (lean * 0.76 - 63 * follow)
    face_close = smooth(3.28, TOUCH, t)
    blink = max(
        [
            1 - smooth(0, 0.118, abs(t - k))
            for k in ((0.27, 1.82, 3.15) if brown else (0.11, 1.31, 2.62))
        ]
    )
    blink = max(blink, smooth(3.44, 3.78, t - (0.12 if brown else 0)))
    smile = smooth(0.42, 1.16, t) * (0.78 + 0.18 * sin(5 * t)) * (1 - smooth(3.03, 3.72, t))
    feet = {s: step(u, s, brown) for s in (-1, 1)}
    return SimpleNamespace(**locals())


def arm(p, side):
    # Shoulder, elbow and palm. Far arms curl behind the opposite ribcage.
    # Near arms occupy two different heights. Elbows lead the inward turn.
    near = side < 0
    q = radians(p.yaw)
    swing = -side * p.sway
    root = side * 88 * cos(q) + p.lean - 2 * p.reach
    sy = -217 - side * 7 * sin(q) + 6 * swing + (69 if p.brown and near else 8) * p.reach
    ex = root + side * 24 * cos(q) + swing * 49
    ey = sy + 61 - 16 * abs(swing)
    hx = ex + swing * 52 + 15 * sin(q)
    hy = ey + 54 - 23 * abs(swing)
    lift = p.reach
    wrap = p.close
    level = 1 if p.brown == near else -1
    ex = mix(ex, 55 if near else 98, lift)
    ey = mix(ey, -189 + level * 39, lift)
    hx = mix(hx, 137 if near else 166, lift)
    hy = mix(hy, -194 + level * 28, lift)
    # Back contact is measured in partner space and follows their breathing.
    root += (31 if near else 0) * wrap
    ex = mix(ex, (101 if p.brown else 151) if near else 147, wrap)
    ey = mix(ey, -116 + level * 49, wrap)
    hx = mix(hx, 327 if near else 330, wrap)
    hy = mix(hy, -164 + level * 33, wrap)
    # Small settling motion in the elbow and a stroke along the back.
    ey += 5 * p.hold * sin(4 * p.t + level)
    hy += 7 * p.hold * sin(3.9 * (p.t - 4.1) + level * 0.72)
    return (root, sy), (ex, ey), (hx, hy)
