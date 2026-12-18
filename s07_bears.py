"""Continuous contours redrawn from the six supplied views in assets/."""

from math import atan2, cos, degrees, pi, radians, sin

import numpy as np
import skia as sk

from s07_meadow import W, color, glow, ink, oval
from s07_pose import arm, mix, smooth

# Fills sampled and shaded for the moonlight. One outline per silhouette.
OUT = ["411719", "522b25"]
BASE = ["fffcf5", "eab18f"]
BRIGHT = ["fffffc", "ffdab0"]
SHADE = ["c6bfd3", "ba776e"]
SHELL = ["eee6ed", "d79780"]
INK = ["3b1010", "42201c"]


def shade(x, y, radius, b, dark=False):
    tones = (BASE, SHELL, SHADE) if dark else (BRIGHT, BASE, SHELL)
    return sk.GradientShader.MakeRadial((x, y), radius, [color(t[b]) for t in tones], [0, 0.62, 1])


def paint(c, path, b, fill, width=8):
    c.drawPath(path, ink(fill))
    c.drawPath(path, ink(OUT[b], 1, width))


def disk(x, y, w, h):
    return sk.Path().addOval(sk.Rect.MakeXYWH(x - w, y - h, w * 2, h * 2))


def shadow(c, p):
    glow(c, p.x, p.y + 5, 220 * p.scale, 47 * p.scale, "152944", 0.69)
    for f in p.feet.values():
        u = 1 - f.lift / 63
        glow(
            c,
            f.x,
            f.floor,
            (64 + 25 * u) * p.scale,
            (17 + 6 * u) * p.scale,
            "18203d",
            0.22 + 0.73 * u,
        )
        if u > 0.7:
            oval(c, f.x, f.floor, 37 * p.scale, 5 * p.scale, "252132", (u - 0.7) * 1.7)


def local(c, p):
    c.save()
    c.translate(p.x, p.y)
    c.scale(p.scale, p.scale)
    c.translate(0, p.dy)


def leg(p, side):
    f = p.feet[side]
    fx = (f.x - p.x) / p.scale
    fy = (f.floor - f.lift - p.y) / p.scale - p.dy
    dx = side * (61 - 14 * p.turn)
    # A bent leg and a rolling sole, joined to the hip before stroking.
    knee = 0.49 * (dx + fx) + f.lift * 0.46
    ky = min(-53, fy - 39)
    foot = sk.Path().moveTo(-33, -33).cubicTo(-34, -9, -28, 0, -6, 0)
    foot.cubicTo(20, 0, 38, -1, 38, -22).cubicTo(38, -43, 18, -57, 0, -56)
    foot.cubicTo(-21, -56, -32, -53, -33, -33).close()
    foot.transform(sk.Matrix.RotateDeg(f.roll, (0, -21)))
    foot.offset(fx, fy)
    thigh = sk.Path().moveTo(dx - 42, -116)
    thigh.cubicTo(dx - 48, -81, knee - 31, ky, fx - 32, fy - 27)
    thigh.lineTo(fx + 34, fy - 24).cubicTo(knee + 34, ky, dx + 30, -90, dx + 45, -116).close()
    path = sk.Op(thigh, foot, sk.PathOp.kUnion_PathOp)
    return path, fx, fy


def torso(c, p):
    b = p.brown
    local(c, p)
    q = p.lean
    if p.turn > 0.02:
        y = -92 - 7 * p.bob + 3 * sin(9 * p.t)
        x = -76 - 43 * p.turn
        paint(c, disk(x, y, 24, 24), b, shade(x - 5, y - 12, 33, b))
    # Seamless union keeps the pelvis attached during extreme leg bends.
    body = sk.Path().moveTo(q - 75, -261)
    body.cubicTo(q - 127, -200, -129, -119, -105, -81)
    belly = -45 - 21 * p.energy
    body.cubicTo(-73, belly, 77, belly, 106, -83)
    body.cubicTo(131, -127, q + 116, -212, q + 74, -267).close()
    for side in (1, -1):
        limb, x, y = leg(p, side)
        if side > 0:
            shape = limb
        else:
            shape = sk.Op(body, limb, sk.PathOp.kUnion_PathOp)
        paint(c, shape, b, shade(22, -188, 211, b, side > 0))
        c.save()
        c.clipPath(limb, doAntiAlias=True)
        c.translate(x, y)
        c.rotate(p.feet[side].roll, 0, -21)
        if not b:
            oval(c, 0, 9, 65, 26, INK[b])
        else:
            oval(c, 0, 5, 61, 14, "a76055", 0.33)
        c.restore()
    c.save()
    c.clipPath(body, doAntiAlias=True)
    # Contact shadow from the chin. Yier's dark bow tracks the collar.
    glow(c, q - 13, -250, 211, 91, "772925", 0.34)
    if not b:
        oval(c, q, -243, 116, 24, INK[b])
        bx = q + 95 * sin(radians(p.yaw))
        c.translate(bx, -226)
        c.rotate(5 * p.sway)
        for k in (-1, 1):
            c.save()
            c.rotate(-k * 24)
            oval(c, k * 11, 14, 17, 26, INK[b])
            c.restore()
    c.restore()
    c.restore()


def tube(start, elbow, palm, wrap):
    # Interpolate centreline on either side of the elbow. Variable-width
    # normals give the forearm a rounded paw and a narrower inside bend.
    a, m, b = map(np.array, (start, elbow, palm))
    u = np.linspace(0, 1, 25)[:, None]
    axis = b - a
    length = max(1, np.linalg.norm(axis))
    ortho = np.array([-axis[1], axis[0]]) / length
    bend = np.clip(np.dot(m - (a + b) / 2, ortho), -length * 0.21, length * 0.21)
    ctrl = (a + b) / 2 + ortho * bend * 2
    pts = (1 - u) ** 2 * a + 2 * u * (1 - u) * ctrl + u**2 * b
    if wrap:
        # Rounded elbow with two shorter, separately articulated segments.
        def cubic(x0, x1, x2, x3):
            v = np.linspace(0, 1, 13)[:, None]
            return (
                (1 - v) ** 3 * x0 + 3 * (1 - v) ** 2 * v * x1 + 3 * (1 - v) * v**2 * x2 + v**3 * x3
            )

        first = cubic(a, a + [46, 36], m - [51, 0], m)
        second = cubic(m, m + [93, 0], b - [63, 7], b)
        pts = mix(pts, np.vstack([first, second[1:]]), wrap)
    d = np.gradient(pts, axis=0)
    n = np.hstack([-d[:, 1:], d[:, :1]]) / np.linalg.norm(d, axis=1)[:, None].clip(0.01)
    rad = 37 - 6 * np.sin(u * np.pi) + 2 * u - 6 * wrap * np.exp(-(((u - 0.79) / 0.1) ** 2))
    left, right = pts + n * rad, pts - n * rad
    curve = sk.Path().moveTo(*left[0])
    for pt in left[1:]:
        curve.lineTo(*pt)
    # Two quarter turns, preserving a soft pad at the wrist.
    tip = n[-1] * 39
    along = np.array([tip[1], -tip[0]])
    curve.cubicTo(*(b + tip + 0.55 * along), *(b + along + 0.55 * tip), *(b + along))
    curve.cubicTo(*(b + along - 0.55 * tip), *(b - tip + 0.55 * along), *(b - tip))
    for pt in right[-2::-1]:
        curve.lineTo(*pt)
    tip = n[0] * 37
    back = np.array([-tip[1], tip[0]])
    curve.cubicTo(*(a - tip + 0.55 * back), *(a + back - 0.55 * tip), *(a + back))
    curve.cubicTo(*(a + back + 0.55 * tip), *(a + tip + 0.55 * back), *(a + tip))
    return curve.close()


def forelimb(c, p, side, other):
    local(c, p)
    b = p.brown
    start, elbow, end = arm(p, side)
    # In the settled embrace the target belongs to the partner, not the
    # reaching bear. Project that point into the shoulder's coordinates.
    goal = W - other.x + end[0] - 262
    end = (
        mix(end[0], (goal - p.x) / p.scale, p.close),
        end[1] + p.close * (other.y + other.dy - p.y - p.dy),
    )
    curve = tube(start, elbow, end, p.close)
    if side == -1:
        c.save()
        c.translate(0, 9)
        c.drawPath(curve, ink("582334", 0.16))
        c.restore()
    fill = sk.GradientShader.MakeLinear(
        [(0, elbow[1] - 48), (0, elbow[1] + 57)],
        [
            color(codes[b])
            for codes in (
                BASE if side > 0 else BRIGHT,
                SHELL if side > 0 else BASE,
                SHADE if side > 0 else SHELL,
            )
        ],
    )
    paint(c, curve, b, fill, 7.5)
    if side < 0:
        # Lose the seam on the inside of the shoulder as the arm rotates.
        x0, y0 = start
        c.save()
        # Integrate the upper arm with the shoulder rather than outlining a joint.
        c.clipPath(disk(p.lean, -152, 109, 91), doAntiAlias=True)
        glow(c, x0 - 14, y0 - 12, 65, 57, BASE[b], 0.97)
        c.restore()
    if side == -1 and p.close > 0:
        x, y = end
        a = mix(degrees(atan2(y - elbow[1], x - elbow[0])), 6, p.close)
        c.translate(x, y)
        c.rotate(a)
        glow(c, 5, -11, 32, 17, BRIGHT[b], p.close * 0.62)
        # A tiny curved wrist crease and two short fingertip marks.
        c.drawPath(
            sk.Path().moveTo(-33, 18).quadTo(-26, 24, -24, 31), ink(OUT[b], p.close * 0.52, 3.8)
        )
        for off in (-9, 8):
            c.drawPath(
                sk.Path().moveTo(28, off).quadTo(33, off - 1, 36, off),
                ink(OUT[b], p.close * 0.68, 3.8),
            )
    c.restore()


def skull(p):
    # Cheek pivots are in head space. Turning brings the near ear forward,
    # tapers the far side and moves the muzzle around the facial cylinder.
    u = sin(radians(p.face))
    w = 194 - 26 * u * u
    path = sk.Path().moveTo(0, -171)
    path.cubicTo(-128, -171, -w - 14, -80, -w, 55)
    path.cubicTo(-w - 12, 155, -130, 166, 0, 166)
    path.cubicTo(112, 166, w + 6, 150, w + 1 + 8 * u, 75)
    path.cubicTo(w + 5 + 7 * u, 64, w - 2, 57, w, 45)
    path.cubicTo(w + 14, -74, 122, -171, 0, -171)
    return path


def head_position(p):
    path = skull(p)
    path.transform(sk.Matrix.RotateDeg(p.tilt))
    edge = (path.computeTightBounds().right() + 4) * p.scale
    seam = 540.55 + (1 if p.brown else -1) * 5 * p.rest
    # A soft stop on approach, followed by tangency. No squash or scaling.
    limit = seam - edge
    gap = limit - p.head_x
    gap = 0.5 * (gap + (gap * gap + 225) ** 0.5)
    x = limit - (gap + 12 * p.follow) * (1 - p.face_close)
    return x, p.head_y, edge


def ear(c, p, x, y, r):
    b = p.brown
    path = disk(x, y, r, r)
    paint(c, path, b, shade(x - 9, y - 20, r * 1.6, b) if b else INK[b], 7.5)
    if b:
        oval(c, x, y + 2, r * 0.66, r * 0.68, "583025")
        oval(c, x, y + 7, r * 0.48, r * 0.49, "7a4231", 0.6)


def eye(c, p, x, y, factor):
    b = p.brown
    v = p.blink
    crinkle = p.hold * (0.5 + 0.5 * sin(p.t * 4.4 + b))
    c.save()
    c.translate(x, y + 5 * v)
    c.scale(factor, 1)
    if v < 0.97:
        oval(c, 0, 0, 18 - 2 * v, 18 * (1 - v), INK[b])
        oval(c, -4, -6 * (1 - v), 4 * (1 - v), 4 * (1 - v), "fff9e2", 0.94)
        oval(c, 7, 5 * (1 - v), 2 * (1 - v), 2 * (1 - v), "fff9e2", 0.69)
    if v > 0.14:
        k = smooth(0.14, 0.83, v)
        curve = sk.Path().moveTo(-20, 4 * v).quadTo(0, -(17 + 7 * crinkle) * v, 20, 4 * v)
        c.drawPath(curve, ink(INK[b], k, 7.4))
    c.restore()


def face(c, p):
    b = p.brown
    u = radians(p.face)
    joy = smooth(0.39, 1.27, p.t)
    for side in [-1, 1]:
        a = u + side * 0.845
        x, y = 184 * sin(a), 99 - 12 * joy + 3 * sin(p.phase * pi)
        rx = 39 * max(0.02, cos(a) * 1.32) * (1 - smooth(1.43, 1.74, abs(a)))
        if abs(a) < 1.74:
            tone = "ffcb74" if b else "f4978b"
            glow(c, x, y, rx * 1.85, 66, tone, 0.27 + 0.31 * p.close)
            oval(c, x, y, rx, 36, tone, 0.57 + 0.2 * joy)
            for dx in [-0.27, 0.02, 0.31]:
                c.drawLine(
                    x + dx * rx,
                    y - 2,
                    x + (dx - 0.08) * rx,
                    y + 5,
                    ink("fff5c8", 0.8 * joy * smooth(8, 19, rx), 3),
                )
        a = u + side * 0.44
        if abs(a) < 1.56:
            eye(c, p, 181 * sin(a), 42 - 8 * joy - 4 * p.reach, min(1, 1.24 * cos(a)))
    c.save()
    c.translate(181 * sin(u), 44 - 8 * joy + 3 * p.close)
    c.scale(cos(u) ** 0.72, 1)
    smile = p.smile + 0.55 * p.hold * sin(pi * smooth(4.35, 5.55, p.t - 0.19 * b)) ** 2
    if smile > 0.05:
        oval(c, 0, 9 + 10 * smile, 12 + 5 * smile, 16 * smile, INK[b])
        oval(c, 0, 9 + 17 * smile, 10 * smile, 5 * smile, "ff9485")
    mouth = sk.Path().moveTo(-21, 0).cubicTo(-21, 13, -8, 15, 0, 3)
    mouth.cubicTo(9, 15, 21, 13, 21, 0)
    c.drawPath(mouth, ink(INK[b], 1, 6.8))
    c.restore()


def head(c, p):
    b = p.brown
    x, y, _ = head_position(p)
    c.save()
    c.translate(x, y)
    c.scale(p.scale, p.scale)
    c.rotate(p.tilt)
    u = sin(radians(p.face))
    ear(c, p, 139 - 53 * u * u, -129 - 19 * u + 2 * p.sway, 38 + 5 * b)
    ex = -144 + 122 * u * u + 12 * u
    ey = -129 - 29 * u + 3.4 * p.sway
    ear(c, p, ex, ey, 39 + 6 * b)
    path = skull(p)
    paint(c, path, b, shade(-43, -79, 274, b))
    c.save()
    c.clipPath(path, doAntiAlias=True)
    glow(c, -106, -123, 159, 96, "ffe8b4", 0.28)
    c.drawPath(path, ink("fff1bd", 0.46, 19))
    c.drawPath(path, ink(OUT[b], 1, 8))
    face(c, p)
    c.restore()
    c.restore()
