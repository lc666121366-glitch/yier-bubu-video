"""One continuous take. Screen units except for joint rotations in degrees."""

import itertools
from math import atan2, cos, hypot, pi, radians, sin
from types import SimpleNamespace

import numpy as np
from scipy.interpolate import PchipInterpolator

from s07_layers import outline
from s07_pose import mix, smooth

CONTACT = 3.79
HOLD = 4.08
TIMES = [0, 0.45, 0.90, 1.36, 1.86, 2.44, 3.10]
XS = [211, 234, 264, 298, 331, 362, 376]
YS = [1176, 1208, 1247, 1288, 1329, 1360, 1371]
path = PchipInterpolator(TIMES, np.stack((XS, YS), 1))


def size(y):
    return 0.642 + 0.179 * (y - 1176) / 195


def step(u, b, near):
    # Far soles land on a slightly higher track. Both support coordinates
    # are invariant until toe-off, independent of the pelvis or head.
    lane = -1 if near else 1

    def mark(i):
        lead = [0, 0.47, 0.47, 0.44, 0.38, 0, 0][i]
        j = 6 if i == 5 else i
        x = XS[j] + lead * (XS[j] - XS[j - 1])
        y = YS[j] + lead * (YS[j] - YS[j - 1])
        s = size(y)
        return np.array(
            [
                x + lane * [62, 44, 45, 46, 53, 63, 63][i] * s,
                y - (0 if near else 13 * s),
                s,
            ]
        )

    prev = mark(0)
    for i, (start, end) in enumerate(itertools.pairwise(TIMES)):
        if near != (i % 2 == b):
            continue
        target = mark(i + 1)
        if u < end:
            f = min(1, max(0, (u - start - 0.028) / (end - start - 0.05)))
            lift = sin(pi * f) ** 1.55 if 0 < f < 1 else 0
            x, y, s = prev + (target - prev) * smooth(0.04, 0.96, f)
            angle = sin(2 * pi * f) * lift**0.45 * 20
            return SimpleNamespace(
                x=x + lift * (8 - 17 * cos(pi * f)),
                y=y,
                s=s,
                lift=lift * [41, 52, 55, 53, 43, 29][i] + 2 * abs(sin(radians(angle))),
                roll=angle,
            )
        prev = target
    return SimpleNamespace(x=prev[0], y=prev[1], s=prev[2], lift=0.0, roll=0.0)


def actor(t, b):
    delay = 0.13 if b else 0.26
    u = min(3.1, max(0, t - delay))
    phase = np.interp(u, TIMES, range(7))
    energy = smooth(-0.10, 0.28, t - delay) * (1 - smooth(2.19, 3.14, u))
    swing = cos(pi * phase) * energy * (-1 if b else 1)
    bob = (1 - cos(2 * pi * phase)) / 2
    raise_arm = smooth(2.04, 3.12, t - delay * 0.6)
    wrap = smooth(2.86, 3.94, t - 0.09 * b)
    press = smooth(3.3, 4.04, t)
    settle = smooth(3.72, 4.29, t)
    breath = sin((t - 4.1) * 4.5) * settle
    sway = sin((t - 4.02) * 3.2) * settle * (1 - 2 * b)
    x, y = map(float, path(u))
    s = size(y)
    x += 1.8 * sway
    feet = [step(u, b, False), step(u, b, True)]
    prep = 12 * smooth(0, delay, t) * (1 - smooth(0, 0.26, u))
    dip = prep - 24 * bob * energy + 12 * sin(pi * press) - 4 * breath
    hip = y + s * (dip - 174)
    lean = 3.5 * energy + 2 * swing - 3 * press + 1.6 * sway
    nod = 3.8 * energy * sin(2 * pi * phase - 1.3) - 7 * sin(pi * raise_arm) + breath
    neck = hip + s * (-150 + nod + (-6 if b else 3))
    angle = -1 - 3 * sin(pi * raise_arm) + 2.5 * swing - 8 * press + 2.3 * sway
    blink = max(
        smooth(0.135, 0.015, abs(t - k)) for k in ((0.33, 1.88) if b else (0.13, 1.48))
    )
    blink = max(blink, smooth(3.36, 3.8, t - 0.09 * b))
    turn = round(4 + 33 * smooth(2.74, 3.98, t))
    return SimpleNamespace(**locals())


def pair(t):
    poses = [actor(t, b) for b in (0, 1)]
    # Align the contact tangent by scanning rotated silhouettes on shared
    # scanlines. The head bones remain rigid all the way through the hold.
    Y = np.arange(660, 1190)
    faces = []
    for p in poses:
        x, y = outline(p.b)
        a = radians(p.angle)
        X = p.s * (cos(a) * x - sin(a) * y)
        h = p.neck + p.s * (sin(a) * x + cos(a) * y)
        faces.append(np.interp(Y, h, X, left=-900, right=-900))
    tangent = int(np.argmax(faces[0] + faces[1]))
    # Screen space separation falls to zero on the last weight transfer.
    gap = 245 * (1 - smooth(-0.62, CONTACT, t)) ** 1.05
    for p, f in zip(poses, faces):
        target = 540 - f[tangent] + p.sway * 4 + 1 + (1 - 2 * p.b) * -12
        # The neck shifts back as the chest comes forward.
        start = p.x + 5 + 4 * p.swing
        turn = smooth(0.04, 1.58, t)
        p.hx = mix(start, target - gap / 2, turn)
        p.contact_y = int(Y[tangent])
    return poses


def joints(p, q, near):
    """Project each shoulder, elbow and palm into the actor's forward frame."""
    b = p.b
    s = p.s
    a, w = p.raise_arm, p.wrap
    level = (1 if b else -1) if near else 0
    swing = p.swing * (1 if near else -1)
    sx = p.x + s * mix(-32 if near else 96, 99 if near else 111, a)
    sy = p.hip + s * mix(-65 + 4 * swing, -51 + level * 44, a)
    # Interpolate arm angle, not Cartesian endpoints. A linear blend
    # would shorten a backward swing almost to zero on the way up.
    dx, dy = swing * 112 + 17, 95 - 41 * abs(swing)
    theta = mix(atan2(dy, dx), -0.065, a)
    length = s * mix(hypot(dx, dy), 154, a)
    px = sx + length * cos(theta)
    py = sy + length * sin(theta)
    # Anchor to the other actor's back plane, independent of breathing.
    px = mix(px, 1080 - q.x + s, w)
    py = mix(py, q.hip + s * (-46 + level * 54 + 7 * p.breath), w)
    if not near:
        # Keep the far arms low enough to preserve a sliver of air
        # between the chests and below the cheeks.
        sy += a * s * 4
        py += a * s * 6
    axis = np.array([px - sx, py - sy])
    chord = np.linalg.norm(axis)
    normal = np.array([-axis[1], axis[0]]) / chord
    # Bound curvature by the local radius of the original paw.
    bend = min(
        mix(mix(5, 28, a), 46 + level + 4 * p.breath - 9 * (not near), w) * s,
        chord**2 / (8 * 74 * s),
    )
    ex, ey = (sx, sy) + axis * (0.5 - 0.034 * w) + normal * bend
    return np.array([(sx, sy), (ex, ey), (px, py)])
