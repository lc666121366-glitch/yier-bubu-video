"""Seated conversation and two separate portrait poses, in S07 local coordinates."""

from math import cos, degrees, radians, sin
from types import SimpleNamespace as Pose

from duo_motion import arm, key, peak
from s07_pose import smooth

FRAMES = {4: 294, 5: 151}


def seated(f, b):
    # The chair is the support. Rotate the hanging foot around a fixed knee.
    breath = sin(0.103 * f + 1.6 * b)
    smile = 246 - 10 * b
    nod = peak(f, 151 + 15 * b, radius=10)
    sway = key(f - smile, (4, 0), (14, 17), (25, -7), (38, 0))
    swing = (1 - b) * key(f, (0, 0), (17, -9), (38, 24), (57, -10), (75, 0)) + sway
    p = Pose(b=b, s=0.68, x=294, hip=1086 if b else 1081, feet=[])
    for near in (False, True):
        angle = radians(swing if near else 0.32 * sway)
        x, y = (234, 1214) if near else (316, 1202)
        p.feet.append(
            Pose(
                x=x + 82 * sin(angle),
                y=y - 82 * (1 - cos(angle)),
                lift=0,
                roll=-0.74 * degrees(angle),
                s=0.68,
            )
        )
    if b:
        lead = key(
            f,
            (0, 303),
            (26, 300),
            (39, 302),
            (61, 319),
            (89, 308),
            (115, 313),
            (144, 302),
            (166, 315),
            (188, 308),
            (203, 306),
            (221, 321),
            (236, 304),
            (265, 311),
            (293, 304),
        )
        pitch = key(
            f,
            (0, 9),
            (23, 11),
            (39, -2),
            (58, 4),
            (77, -3),
            (96, 0),
            (118, 4),
            (142, -4),
            (158, -2),
            (182, -1),
            (202, 0),
            (221, 2),
            (238, -6),
            (264, 2),
            (293, -1),
        )
        p.turn = key(
            f,
            (0, 22),
            (19, 26),
            (33, 5),
            (65, 11),
            (90, 6),
            (117, 18),
            (140, 4),
            (172, 9),
            (214, 4),
            (249, 15),
            (288, 7),
        )
        blink = peak(f, 29, 92, 181, radius=5)
        flip = key(
            f,
            (36, 0),
            (53, 1),
            (67, 0.57),
            (83, 0),
            (98, 0),
            (113, 0.76),
            (129, 0),
            (151, 0),
            (164, 0.32),
            (177, 0),
            (202, 0),
            (219, 0.29),
            (242, 0),
        )
        offer = smooth(146, 169, f) - 0.73 * smooth(231, 259, f)
        direction = 34 - 43 * flip - 4 * offer
        length = 86 + 9 * flip + 10 * offer
        forward = 23 + 4 * flip + 13 * offer
    else:
        lead = key(
            f,
            (0, 303),
            (22, 307),
            (49, 299),
            (75, 306),
            (92, 303),
            (109, 294),
            (132, 304),
            (151, 317),
            (169, 308),
            (192, 313),
            (203, 309),
            (221, 321),
            (235, 317),
            (248, 301),
            (273, 310),
            (293, 305),
        )
        pitch = key(
            f,
            (0, 6),
            (22, 11),
            (43, 7),
            (62, 8),
            (75, -3),
            (91, -1),
            (111, 6),
            (132, -3),
            (143, -2),
            (165, -3),
            (184, 1),
            (203, -2),
            (221, 2),
            (233, 1),
            (248, -6),
            (265, 2),
            (293, 0),
        )
        p.turn = key(
            f,
            (0, 19),
            (28, 29),
            (60, 23),
            (73, 4),
            (91, 6),
            (105, 35),
            (120, 24),
            (129, 5),
            (165, 9),
            (186, 6),
            (216, 4),
            (250, 16),
            (281, 7),
        )
        blink = max(peak(f, 32, 175, radius=5), peak(f, 113, radius=10))
        tap = key(
            f,
            (0, 0),
            (12, 1),
            (22, 0),
            (26, 0.15),
            (33, 0),
            (70, 0),
            (79, 0.43),
            (91, 0),
            (123, 0),
            (139, 0.48),
            (152, 0),
            (202, 0),
            (219, 0.57),
            (239, 0),
        )
        offer = smooth(131, 151, f) - 0.82 * smooth(237, 267, f)
        direction = 34 - 24 * tap - 4 * offer
        length = 86 + 11 * offer
        forward = 24 + 14 * offer
    p.hx = lead
    p.neck = (
        980
        + 2.7 * breath
        + 9 * nod
        + 5 * peak(f, 221, radius=14)
        - 5 * peak(f, smile, radius=12)
    )
    p.angle = pitch + 8 * nod + 0.78 * breath * (1 - peak(f, 221, radius=13))
    p.lean = (lead - 303) * 0.19 + 1.2 * breath
    p.blink = max(blink, smooth(smile - 8, smile, f))
    p.arms = [
        arm(p, False, 85, 66, drop=6),
        arm(
            p,
            True,
            direction + 0.7 * breath,
            length,
            forward,
            1067 - p.hip + 39 + 0.9 * breath,
            10,
        ),
    ]
    return p


def portrait(f, b):
    breath = sin(0.127 * f + 2 * b)
    lift = smooth(80, 100, f) if b else smooth(0, 18, f) - smooth(103, 125, f)
    tip = peak(f, 113 if b else 18, radius=18)
    p = Pose(b=b, s=0.79, x=424, hip=1456 if b else 841)
    p.hx = 424 + 3 * lift + 1.8 * breath
    p.neck = (1340 if b else 710) + 3 * breath - 4 * lift + 3 * tip
    p.lean = 2 * lift + 1.2 * breath
    if b:
        p.turn = key(
            f,
            (0, 23),
            (22, 12),
            (38, 6),
            (62, 13),
            (85, 6),
            (107, 12),
            (128, 7),
            (150, 12),
        )
        p.angle = key(
            f,
            (0, -2),
            (22, -4),
            (39, -9),
            (55, -4),
            (80, -7),
            (96, -2),
            (113, -10),
            (132, -4),
            (150, -6),
        )
        blink = smooth(42, 46, f) - smooth(46, 51, f)
    else:
        p.turn = key(
            f,
            (0, 17),
            (17, 7),
            (33, 12),
            (57, 18),
            (76, 24),
            (84, 4),
            (117, 10),
            (150, 6),
        )
        p.angle = key(
            f,
            (0, 1),
            (18, 9),
            (33, 4),
            (51, 6),
            (71, 9),
            (82, 8),
            (97, 0),
            (117, 5),
            (135, 3),
            (150, 5),
        )
        blink = peak(f, 65, radius=6)
    p.angle += 0.8 * breath
    p.blink = max(blink, smooth(111 + 6 * b, 123 + 6 * b, f))
    # Only the near arm enters the aperture. Lift along an arc to the chin.
    p.arms = [
        None,
        arm(
            p,
            True,
            49 - (76 if b else 78) * lift + 1.3 * breath,
            90 + (18 if b else 8) * lift,
            21 + (19 if b else 68) * lift,
            (5 if b else 27) * (1 - lift) - lift + 2 * breath,
            12,
        ),
    ]
    return p


def pair(shot, f):
    return [(seated if shot == 4 else portrait)(f, b) for b in (0, 1)]
