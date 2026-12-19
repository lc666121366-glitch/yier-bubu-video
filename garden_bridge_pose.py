"""S01 and S08. Work in sheet units, with +x pointing to the other actor."""

from math import cos, pi, radians, sin
from types import SimpleNamespace as Pose

import numpy as np
from scipy.interpolate import PchipInterpolator

from hug_study import pulse
from s07_blocking import pair as s07_pair
from s07_layers import outline
from s07_pose import mix, smooth

COUNTS = {"S08": 134, "S01": 302}
LAST = s07_pair(179 / 30)
# Each row holds frame, pelvis x, ground and perspective scale.
TRACKS = (
    [
        (0, 235, 1270, 0.7),
        (112, 235, 1270, 0.7),
        (136, 274, 1304, 0.7),
        (156, 303, 1330, 0.7),
    ],
    [
        (0, 192, 1150, 0.54),
        (107, 192, 1150, 0.54),
        (125, 226, 1186, 0.573),
        (143, 260, 1228, 0.612),
        (161, 288, 1260, 0.64),
        (182, 303, 1280, 0.66),
    ],
)
PATHS = [PchipInterpolator(t[:, 0], t[:, 1:]) for t in map(np.array, TRACKS)]
# Far, near. Move the foot only between release and plant.
STEPS = (
    ([(18, 36, 279, 1261, 16), (113, 136, 347, 1321, 37)], [(137, 156, 259, 1330, 34)]),
    (
        [(126, 143, 313, 1233, 32), (162, 182, 345, 1271, 26)],
        [(107, 125, 201, 1194, 34), (144, 161, 261, 1280, 34)],
    ),
)


def stride(i, b, near, s):
    _, x, y, start_scale = TRACKS[b][0]
    x += (1 - 2 * near) * round(63 * start_scale)
    y -= 0 if near else round(13 * start_scale)
    if b and not near:
        x += 20  # keep the trailing toe visible through the first transfer
    lift = roll = 0
    for start, end, tx, ty, height in STEPS[b][near]:
        if i <= start:
            break
        if i >= end:
            x, y = tx, ty
            continue
        t = (i - start) / (end - start)
        k = smooth(0.04, 0.95, t)
        arc = sin(pi * t) ** 1.5
        lift = height * arc
        roll = (10 if end == 36 else 20) * sin(2 * pi * t) * arc**0.45
        x = mix(x, tx, k) - 13 * arc * cos(pi * t)
        y = mix(y, ty, k)
        break
    return Pose(x=x / s, floor=y / s, lift=lift / s, roll=roll)


def search(i, b):
    track = TRACKS[b]
    x, y, s = PATHS[b](min(i, track[-1][0]))
    feet = [stride(i, b, n, s) for n in (0, 1)]
    phase = np.interp(i, [r[0] for r in track[1:]], range(len(track) - 1))
    start, end = track[1][0], track[-1][0]
    walking = smooth(start - 10, start + 4, i) * smooth(end + 7, end - 6, i)
    swing = (2 * b - 1) * cos(pi * phase) * walking
    inhale = sin(i * 0.106 - 2 * b)
    shift = sin(i * 0.067 + b)
    look_up = smooth(284, 301, i)
    anticipate = pulse(i, start - 12, start, start + 9)
    landing = pulse(i, end - 4, end + 2, end + 11)
    reach = smooth(226 + 10 * b, 255 + 10 * b, i)
    # Shoulder leads the wave, paw follows in a small arc.
    wave = b * pulse(i, 182, 196, 226)
    greet = (1 - b) * smooth(62, 77, i) * smooth(111, 92, i)
    peek = b * smooth(54, 80, i)
    wonder = (1 - b) * pulse(i, 178, 202, 229)
    dip = 9 * anticipate + 7 * landing - 0.46 * max(f.lift for f in feet)
    dip += 10 * b * (1 - peek) - 9 * wave - 8 * wonder - 4 * inhale - 4 * reach
    hip = y / s - 175 + dip - 13 * b * pulse(i, 114, 125, 133)
    x = x / s + 3 * shift + 6 * walking + 6 * greet + 7 * wave
    neck = hip - (157 if b else 153) + 3 * walking * sin(2 * pi * phase)
    neck += 5 * (1 - b) * pulse(i, 0, 20, 43) - 3 * reach
    hx = x + 7 * walking + 4 * anticipate + 5 * wonder + 3 * shift
    if b:
        angle = 3 - 10 * peek + 7 * smooth(86, 110, i) + 5 * wave - 3 * reach
        turn = 6 + 17 * (1 - peek) + 8 * pulse(i, 160, 184, 207)
        blinks = (88, 169, 218)
    else:
        angle = (
            8 * pulse(i, -16, 20, 43)
            - 6 * pulse(i, 24, 52, 77)
            - 6 * wonder
            - 3 * reach
        )
        turn = 23 - 20 * smooth(54, 64, i) + 9 * pulse(i, 141, 157, 174)
        blinks = (31, 101, 175)
    angle += 2.8 * swing + 0.8 * inhale - (8 if not b else 9) * look_up
    blink = max(pulse(i, k - 5, k, k + 5) for k in blinks)
    blink = max(blink, smooth(252 + 5 * b, 263 + 4 * b, i) * smooth(293, 282, i))
    turn = round(turn + 5 * look_up)
    return Pose(**locals())


def greeting_arm(p, near):
    i, b = p.i, p.b
    g = p.greet if near else 0
    wave = p.wave if near else 0
    reach = p.reach if near else smooth(231 + 10 * b, 257 + 10 * b, i)
    swing = p.swing * (1 if near else -1)
    x = p.x + (-27 if near else 102) + 5 * p.shift
    y = p.hip - 63 - 5 * p.inhale
    x = mix(x, p.hx + 70, g)
    y = mix(y, p.neck + 105, g)
    x = mix(x, p.x + 76, wave)
    y -= 12 * wave
    x = mix(x, p.x + (65 if near else 118), reach)
    y = mix(y, p.hip + (-58 if near else -21), reach)
    theta = 1.39 - 1.06 * swing + 0.095 * p.shift
    length = 94 + 33 * abs(swing)
    theta = mix(theta, 0.135, g)
    length = mix(length, 151, g)
    wave_tip = smooth(185, 198, i) * smooth(227, 211, i) if wave else 0
    theta = mix(theta, -0.13 + 0.59 * pulse(i, 197, 205, 214), wave_tip)
    length = mix(length, 167, wave_tip)
    theta = mix(theta, (-0.06 if near else 0.38) + 0.025 * p.inhale, reach)
    length = mix(length, 171 if near else 158, reach)
    axis = np.array([cos(theta), sin(theta)])
    bend = min(11 + 12 * (g + wave + reach) + 6 * abs(swing), length**2 / 560)
    root = np.array([x, y])
    return (
        root,
        root + 0.5 * length * axis + bend * np.array([-axis[1], axis[0]]),
        root + length * axis,
    )


def embrace(i, b):
    ref = LAST[b]
    s = ref.s
    feet = [Pose(x=f.x / s, floor=f.y / s, lift=0, roll=0) for f in ref.feet]
    settle = smooth(0, 12, i)
    sway = (1 - 2 * b) * (5 * sin(i * pi / 39) * (1 - 0.8 * smooth(60, 85, i)))
    breath = sin(i * 0.104 + 1.9 + 0.3 * b) * settle
    inhale = pulse(i + 4 * b, 29, 39, 54)
    release = smooth(77, 88, i)
    pat = pulse(i - 5 * b, 42, 51, 60)
    push = pulse(i - 5 * b, 51, 60, 72)
    loosen = (1 - b) * pulse(i, 6, 21, 34)
    x = ref.x / s + 0.65 * sway
    hip = ref.hip / s + 4 * settle - 3.8 * breath - 3.8 * inhale + 3 * release
    neck = hip + (ref.neck - ref.hip) / s - 1.7 * inhale
    angle = ref.angle + 0.34 * sway + 1.2 * release - 0.75 * push
    blink, turn = 1, 37
    return Pose(**locals())


def embrace_arm(p, q, near):
    level = (2 * p.b - 1) if near else 0
    root = np.array(
        [
            p.x + (129 if near else 112) - 6 * p.loosen,
            p.hip - 51 + level * 44 - 4 * p.pat + 6 * p.loosen,
        ]
    )
    tip = np.array(
        [
            1080 / p.s - q.x + 5 - 5 * p.push,
            q.hip - 41 + 54 * level - 6.1 * p.pat + 3 * p.push,
        ]
    )
    axis = tip - root
    length = np.linalg.norm(axis)
    bend = 40 - 3 * level + 9 * p.loosen + 8 * p.pat - 9 * p.push - 6 * (not near)
    elbow = root + 0.48 * axis + np.array([-axis[1], axis[0]]) * (bend / length)
    return root, elbow, tip


def poses(shot, i):
    if shot == "S01":
        pair = [search(i, b) for b in (0, 1)]
        for p in pair:
            p.arms = [greeting_arm(p, n) for n in (0, 1)]
            p.push = 0
            p.allowance = 72
        return pair
    pair = [embrace(i, b) for b in (0, 1)]
    profiles = []
    for p in pair:
        x, y = outline(p.b)
        a = radians(p.angle)
        profiles.append(
            np.interp(
                np.arange(700, 1130) / p.s,
                p.neck + x * sin(a) + y * cos(a),
                x * cos(a) - y * sin(a),
                left=-900,
                right=-900,
            )
        )
    tangent = np.argmax(profiles[0] + profiles[1])
    for p, profile in zip(pair, profiles):
        p.hx = (541 - 12 * (1 - 2 * p.b)) / p.s - profile[tangent] + p.sway
        # Extend the upper stroke beneath the chin during the high pat.
        p.allowance = 92
        p.arms = [embrace_arm(p, pair[1 - p.b], n) for n in (0, 1)]
    return pair
