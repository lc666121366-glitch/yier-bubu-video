"""Frame choreography for the two shots. Local x increases towards the partner."""

from functools import lru_cache
from math import cos, pi, radians, sin
from types import SimpleNamespace as Pose

import numpy as np
from scipy.interpolate import PchipInterpolator

from s07_pose import smooth

FRAMES = {2: 306, 3: 285}
LAND = ((134, 151, 167, 181, 208), (138, 155, 171, 190, 214))


@lru_cache(None)
def curve(keys):
    return PchipInterpolator(*zip(*keys))


def key(f, *keys):
    return float(curve(keys)(np.clip(f, keys[0][0], keys[-1][0])))


def peak(f, *centres, radius=4):
    return max(smooth(radius, 0, abs(f - t)) for t in centres)


def foot(shot, f, b, near, y, s):
    x = (292 if shot == 2 else 230) + (-42 if near else 42)
    floor = y if near else y - 9
    # (toe-off, plant, horizontal travel, clearance, toe roll)
    swings = []
    if shot == 2:
        if not b and near:
            swings.append((203, 221, 0, 12, 8))
    else:
        if not near:
            swings.append((51 + 6 * b, 70 + 6 * b, 0, 26, 12))
        for i, (start, end) in enumerate(zip(LAND[b], LAND[b][1:])):
            if near == (i + b) % 2:
                swings.append(
                    (
                        start,
                        end,
                        (42, 64, 62, 40)[i],
                        (35, 38, 31, 20)[i],
                        (16, 18, 14, 9)[i],
                    )
                )
    lift = roll = 0
    for start, end, travel, height, angle in swings:
        if f <= start:
            break
        if f >= end:
            x += travel
            continue
        u = (f - start) / (end - start)
        h = sin(pi * u) ** 1.5
        lift = height * h
        roll = angle * sin(2 * pi * u) * h**0.45
        x += travel * smooth(0.06, 0.94, u) + (5 - 10 * cos(pi * u)) * h * (travel > 0)
        break
    return Pose(x=x, y=floor, lift=lift, roll=roll, s=s)


def arm(p, near, direction, length, forward=0, drop=0, curl=8):
    """Pose along an angular arc, keeping the wrist outside the shoulder."""
    sx = p.x + (-22 if near else 62) + forward + p.lean * 0.8
    sy = p.hip - 39 + drop
    a = radians(direction)
    axis = np.array([cos(a), sin(a)])
    normal = np.array([-axis[1], axis[0]])
    shoulder = np.array([sx, sy])
    elbow = shoulder + axis * length * 0.5 + normal * min(curl, length**2 / 355)
    return np.array([shoulder, elbow, shoulder + axis * length])


def stars(f, b):
    s = 0.65 if b else 0.66
    y = 1090 if b else 1240
    p = Pose(b=b, s=s, y=y, feet=[foot(2, f, b, n, y, s) for n in (False, True)])
    breath = sin(f * 0.096 + b * 1.6)
    u = f - 5 * (1 - b)
    prayer = smooth(58, 78, u) * (1 - smooth(108, 150, u))
    nod = peak(u, 80, radius=17)
    stomp = peak(f, 222, radius=6) * (1 - b)
    surprise = peak(f, 226, radius=13) * b
    tilt = peak(f, 213, radius=23) * (1 - b)
    smile = smooth(260 + 6 * b, 269 + 6 * b, f)
    if b:
        x = key(
            f,
            (0, 292),
            (41, 296),
            (80, 290),
            (117, 294),
            (161, 305),
            (202, 303),
            (226, 286),
            (249, 301),
            (272, 296),
            (305, 292),
        )
        pitch = key(
            f,
            (0, -2),
            (36, 6),
            (61, 4),
            (81, 11),
            (112, 4),
            (158, 8),
            (198, 5),
            (225, -3),
            (251, 8),
            (276, 3),
            (305, 6),
        )
    else:
        x = key(
            f,
            (0, 292),
            (40, 295),
            (78, 292),
            (118, 289),
            (166, 285),
            (191, 291),
            (211, 303),
            (222, 288),
            (243, 286),
            (271, 299),
            (305, 292),
        )
        pitch = key(
            f,
            (0, 3),
            (36, -7),
            (56, -5),
            (83, 6),
            (108, 2),
            (135, 7),
            (171, 10),
            (195, 3),
            (213, -4),
            (223, 4),
            (236, 1),
            (266, -8),
            (285, -5),
            (305, -3),
        )
    p.x = x + 1.25 * breath
    p.lean = (x - 292) * 0.35 + 0.9 * breath + 2.5 * prayer
    dip = (
        5 * prayer
        + 3 * nod
        + 8 * stomp
        - 6 * tilt
        - 6 * surprise
        - 5 * peak(f, 269, radius=14)
    )
    p.hip = y - 115 + dip + 2.6 * breath
    p.neck = p.hip - (99 if b else 105) + 4 * nod + 1.6 * sin(0.096 * f + b - 0.7)
    p.hx = p.x + p.lean * 0.8 - 10 * tilt
    p.angle = pitch + sin(0.083 * f + 0.7 * b) * 1.25
    p.turn = key(
        f,
        (0, 29),
        (25, 6),
        (64, 12),
        (90, 17),
        (132, 6 if b else 22),
        (187, 11),
        (215, 6 if b else 37),
        (235, 11 if b else 32),
        (263, 4),
        (305, 13),
    )
    p.blink = max(
        peak(f, *((45, 174, 240) if b else (14, 156, 197))),
        smooth(72, 78, u) * (1 - smooth(110 if b else 99, 122 if b else 107, f)),
        smile,
    )
    # The far paw arrives first. Its darker outside edge stays visible.
    back = smooth(54, 69, u) * (1 - smooth(109, 151, u))
    front = smooth(62, 78, u) * (1 - smooth(107, 148, u))
    if b:
        reach = smooth(111, 157, f) * (1 - smooth(193, 224, f))
        tease = smooth(229, 247, f) * (1 - smooth(271, 300, f))
        arc = key(f, (231, 0), (246, -23), (260, 8), (272, -4), (292, 0))
        direction = 83 - 81 * front - 64 * reach - 59 * tease + arc - 22 * surprise
        length = 67 + 32 * front + 44 * reach + 25 * tease
        forward = 56 * front + 79 * reach + 63 * tease + 17 * surprise
        drop = 10 * front + 18 * reach + 10 * tease
    else:
        offer = smooth(4, 38, f) * (1 - smooth(49, 72, f))
        sad = smooth(111, 148, f) * (1 - smooth(167, 198, f))
        tuck = peak(f, 221, radius=28)
        spread = smooth(241, 269, f) * (1 - 0.24 * smooth(276, 305, f))
        direction = 90 - 43 * offer - 84 * front - 28 * sad + 42 * tuck - 85 * spread
        length = 65 + 16 * offer + 34 * front + 10 * sad + 35 * spread
        forward = 29 * offer + 56 * front + 29 * sad - 9 * tuck + 53 * spread
        drop = 14 * front + 12 * spread - 7 * tuck
    near = arm(p, True, direction + 2 * breath, length, forward, drop, 11)
    far = arm(
        p,
        False,
        82 - 86 * back - 45 * smile + 3 * breath,
        65 + 19 * back + 15 * smile,
        11 * back + 5 * smile,
        5 * back + 8 * smile,
    )
    p.arms = [far, near]
    return p


def clouds(f, b):
    s = 0.66
    p = Pose(b=b, s=s, y=1300, feet=[foot(3, f, b, n, 1300, s) for n in (False, True)])
    times = LAND[b]
    x = key(f, (times[0] - 6, 230), *zip(times[1:], (257, 290, 317, 334)))
    phase = np.interp(f, times, range(5))
    stride = sin(pi * phase) ** 2
    swing = key(
        f,
        (116, 0),
        (times[0], -0.75),
        (times[1], 1),
        (times[2], -0.54),
        (times[3], 0.38),
        (times[4], 0),
    ) * (1 - 2 * b)
    t = f - 6 * b
    tap = peak(t, 60, radius=18)
    rebound = peak(t, 82, radius=14)
    crouch = key(f + 5 * b, (0, 0), (12, 10), (28, -5), (44, 0))
    settle = smooth(194, 220, f)
    breath = sin(0.108 * f + 1.5 * b)
    lean = key(
        t,
        (0, 1),
        (14, 4),
        (34, -2),
        (61, -4),
        (73, 4),
        (89, -2),
        (122, 1),
        (144, 4),
        (178, 2),
        (207, 0),
        (218, 0),
    )
    p.x = x - 8 * tap + 2 * breath * (1 - settle)
    p.lean = lean + 2 * swing + 0.85 * breath
    dip = (
        crouch
        - 5 * tap
        + 6 * peak(t, 71, radius=5)
        - 6 * rebound
        + 5 * peak(t, 128, radius=9)
    )
    p.hip = 1185 + dip - stride * (15 - 8 * smooth(2, 4, phase)) + 2.5 * breath
    p.hx = p.x + 0.85 * p.lean * (1 - settle) + 0.9 * breath
    # Make room for the back of Bubu’s head as he looks up.
    p.hx += 7 * b * peak(t, 86, radius=23)
    p.neck = p.hip - 105 + 1.2 * sin(f * 0.11 + b - 1) + 2 * swing
    pitch = key(
        t,
        (0, 4),
        (13, 8),
        (37, -2),
        (58, 8),
        (72, 5),
        (85, -3 if b else -6),
        (115, 1),
        (131, 3),
        (154, -2),
        (185, 1),
        (207, 0),
        (220, 1),
    )
    p.angle = pitch + 1.8 * swing + (0.95 - 0.38 * settle) * breath
    p.turn = key(
        t,
        (0, 25),
        (24, 7),
        (44, 10),
        (59, 24),
        (76, 7),
        (103, 10),
        (134, 5),
        (181, 9),
        (220, 4),
    )
    p.blink = max(
        peak(f, *((18, 67, 113, 164) if b else (11, 49, 102, 174))),
        smooth(219 + 8 * b, 227 + 8 * b, f),
    )
    # Start with a backswing, then offset opposite arms by the gait phase.
    wind = peak(f + 4 * b, 29, radius=27)
    ready = peak(t, 84, radius=28)
    fold = smooth(173 + b * 5, 218, f)
    near = arm(
        p,
        True,
        89 + 40 * wind - 34 * tap - 48 * ready - 56 * swing - 66 * fold + 2 * breath,
        66 + 14 * abs(swing) + 15 * fold + 8 * ready,
        22 * ready + 34 * fold + 10 * swing,
        13 * fold,
    )
    far = arm(
        p,
        False,
        83 - 35 * wind + 30 * tap + 54 * swing + 16 * fold - 2 * breath,
        64 + 11 * abs(swing),
        -10 * swing - 10 * fold,
    )
    p.arms = [far, near]
    return p


def pair(shot, f):
    return [(stars if shot == 2 else clouds)(f, b) for b in (0, 1)]
