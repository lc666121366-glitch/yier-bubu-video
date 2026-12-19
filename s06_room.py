"""S06 painted window, brass mobile, quilt and dream lens."""

from functools import lru_cache
from math import cos, sin, pi
from random import Random

import skia as sk

from s07_meadow import W, H, ink, oval, star, glow, paper, color
from duo_sky import grad, grain, spark
from garden_bridge_art import box
from s07_pose import smooth


def crescent(c, x, y, r, tone, a=1):
    path = sk.Op(
        sk.Path().addCircle(x, y, r),
        sk.Path().addCircle(x + 0.38 * r, y - 0.32 * r, 0.94 * r),
        sk.PathOp.kDifference_PathOp,
    )
    c.drawPath(path, ink(tone, a))


def charm(c, x, y, r, tone, a=1):
    p = sk.Path()
    for i in range(10):
        theta = pi * i / 5
        d = r if not i % 2 else 0.55 * r
        p.lineTo(x + d * sin(theta), y - d * cos(theta)) if i else p.moveTo(x, y - d)
    c.drawPath(p.close(), ink(tone, a))
    c.drawPath(p, ink(tone, a, r * 0.13))


@lru_cache(None)
def room():
    s = sk.Surface(W, H)
    c = s.getCanvas()
    c.drawImage(paper(), 0, 0)
    c.drawRect(
        sk.Rect.MakeWH(W, H),
        ink(grad(0, 1150, "191852", "323177", "3c5a99", "744f85"), 0.61),
    )
    glow(c, 852, 1002, 660, 600, "ffb67e", 0.38)
    rng = Random(601)
    U = rng.uniform
    for _ in range(930):
        x, y = U(0, W), U(0, 970)
        r = 0.45 + 1.9 * rng.random() ** 3
        oval(c, x, y, r, r, "fff3cc", U(0.19, 0.96))
    # A lit village below the window, in two overlapping planes.
    for j in range(2):
        x = 0
        while x < W:
            w = U(47, 113)
            y = U(974, 1030) + j * 68
            hue = rng.choice(
                ("596293", "59528e", "66588e") if not j else ("404479", "383e70")
            )
            path = (
                sk.Path().moveTo(x, 1140).lineTo(x, y).lineTo(x + w * 0.5, y - w * 0.39)
            )
            c.drawPath(path.lineTo(x + w, y).lineTo(x + w, 1140).close(), ink(hue))
            for u in range(2):
                if rng.random() < 0.66:
                    box(c, x + w * (0.23 + u * 0.36), y + 7, 9, 16, 3, "ffda87", 0.88)
                    glow(c, x + w * (0.23 + u * 0.36), y + 12, 35, 34, "ffbd7d", 0.52)
            x += w - 4
    glow(c, 885, 900, 237, 237, "ffab62", 0.69)
    glow(c, 885, 900, 119, 119, "ffe58f", 0.77)
    crescent(c, 885, 900, 62, "fff8c4")
    # Arch and soft curtain folds.
    arch = sk.Path().moveTo(173, 1120).lineTo(173, 529)
    arch.cubicTo(173, -89, 1089, -89, 1089, 529).lineTo(1089, 1120)
    wall = sk.Path().addRect(sk.Rect.MakeWH(W, 1140))
    c.drawPath(
        sk.Op(wall, sk.Path(arch).close(), sk.PathOp.kDifference_PathOp),
        ink(grad(0, 1100, "402c59", "ad7586", "714b70")),
    )
    for width, tone in [
        (97, "352653"),
        (83, "946389"),
        (59, "613f6b"),
        (42, "ffbf99"),
        (37, "845475"),
        (16, "452c5d"),
    ]:
        c.drawPath(arch, ink(tone, 1, width))
    for j in range(4):
        x = 430 - j * 100
        p = sk.Path().moveTo(-20, -20).lineTo(x, -20)
        p.cubicTo(x - 25, 360, 114 - j * 22, 516, 92 - j * 24, 616)
        p.quadTo(151 - j * 42, 769, 185 - j * 42, 1135).lineTo(-20, 1135)
        c.drawPath(p, ink(grad(0, 810, "553962", "a66986", "754776", "3b3169")))
        c.drawPath(p, ink("ffd4bb", 0.56, 6))
        c.drawPath(p, ink("ffd3bf", 0.14, 31))
    for y, h, tone in [
        (1109, 170, "392e5b"),
        (1114, 16, "efab99"),
        (1130, 52, "8d5871"),
        (1151, 5, "59375b"),
    ]:
        box(c, 0, y, W, h, 0, tone)
    glow(c, 114, 527, 394, 578, "ffab76", 0.3)
    return grain(s, 605, 3, 3)


def glints(c, f):
    rng = Random(63)
    for _ in range(41):
        x, y = rng.uniform(300, 1015), rng.uniform(200, 969)
        a = 0.57 + 0.39 * sin(rng.uniform(0.044, 0.109) * f + x)
        spark(c, x, y, rng.uniform(4, 15) * (0.51 + 0.49 * a), a)
    # A meteor passes just after the eyes open.
    t = (f - 44) / 39
    if 0 < t < 1:
        x, y = 1110 - 658 * t, 213 + 303 * t
        a = sin(pi * t) ** 2
        g = sk.GradientShader.MakeLinear(
            [(x, y), (x + 206, y - 95)], [color("fff9cc"), color("fffdeb", 0)]
        )
        c.drawLine(x, y, x + 206, y - 95, ink(g, a, 3))
        spark(c, x, y, 18, a)
    glow(c, 885, 900, 177, 177, "fff596", 0.18 + 0.1 * sin(f * 0.09))


def mobile(c, f):
    for j, (x, y, r) in enumerate(
        [(62, 206, 33), (199, 389, 62), (327, 227, 29), (463, 310, 19)]
    ):
        c.save()
        c.translate(x, 0)
        c.rotate(2.1 * sin(f * 0.049 + j * 0.84))
        c.drawLine(0, 0, 0, y, ink("ffdb9d", 0.87, 2))
        for k in (64, 96):
            oval(c, 0, y - r - k, 5, 6, "ffe2a3")
        glow(c, 0, y, r * 3.4, r * 3.4, "ffbd6d", 0.62 + 0.1 * sin(f * 0.11 + j))
        c.translate(0, y)
        c.rotate(9 * sin(f * 0.049 + j * 0.84))
        charm(c, 0, 0, r, "ffbe66")
        charm(c, 0, -2, r * 0.89, "fff1ac")
        star(c, -r * 0.25, -r * 0.18, r * 0.31, "ffffff", 1)
        c.restore()


@lru_cache(None)
def pillow():
    s = sk.Surface(W, H)
    c = s.getCanvas()
    c.clear(0)
    # Piping and pinched corners.
    c.translate(-17, 96)
    c.rotate(-10, 229, 921)
    p = sk.Path().moveTo(-95, 658).quadTo(-121, 571, -36, 613)
    p.cubicTo(73, 670, 249, 563, 403, 636).quadTo(511, 572, 471, 705)
    p.quadTo(553, 889, 466, 1235).lineTo(-160, 1290).close()
    for tone, w in [("452e62", 19), ("f9bbbc", 10), ("905f90", 4)]:
        c.drawPath(p, ink(tone, 1, w))
    c.drawPath(p, ink(grad(604, 1265, "ffeed9", "f2bcce", "aa8cbb", "776ca8")))
    c.drawPath(p, ink("fff9de", 0.37, 16))
    for i in range(8):
        x = 7 + 62 * i
        c.drawLine(x, 642, x - 47, 1200, ink("fff7ec", 0.24, 21))
    return grain(s, 621, 2, 2)


@lru_cache(None)
def duvet():
    s = sk.Surface(W, 850)
    c = s.getCanvas()
    c.clear(0)
    edge = sk.Path().moveTo(-40, 63).cubicTo(135, 12, 315, 124, 559, 71)
    edge.cubicTo(774, 22, 939, -11, 1120, 48)
    shape = sk.Path(edge).lineTo(1120, 850).lineTo(-40, 850).close()
    c.drawPath(
        shape, ink(grad(0, 810, "75c1cc", "517ab1", "354c8b", "293265", "181c49"))
    )
    c.save()
    c.clipPath(shape, doAntiAlias=True)
    for sign in (-1, 1):
        for x in range(-1300, 2200, 208):
            line = (
                sk.Path().moveTo(x, 0).quadTo(x + sign * 260, 483, x + sign * 765, 850)
            )
            c.drawPath(line, ink("172858", 0.11, 21))
            c.drawPath(line, ink("14224d", 0.22, 5))
            c.drawPath(line, ink("99ecf7", 0.19, 2))
    for j in range(5):
        for i in range(6):
            x = 35 + 209 * i + 99 * (j % 2)
            y = 212 + 148 * j + 19 * sin(x * 0.006 + j * 0.65)
            a = 0.21 if 340 < y < 600 else 0.63
            if (i + j) % 3 == 1:
                crescent(c, x, y, 20, "ffe1a0", a)
            else:
                charm(c, x, y, 14, "b5e9f1", a)
            star(c, x + 39, y - 14, 10, "ffe9a8", a)
    glow(c, 370, 441, 570, 370, "152058", 0.6)
    glow(c, 917, 131, 488, 350, "7af5f0", 0.33)
    c.restore()
    # Rolled cuff with a dashed embroidered seam.
    for y, width, tone, a in [
        (66, 132, "15184b", 0.28),
        (56, 109, "313665", 1),
        (56, 101, "a6e2eb", 1),
        (62, 87, grad(10, 208, "98dbed", "85bfdf", "6d84bc"), 1),
        (16, 8, "fff5df", 0.62),
        (98, 6, "504d81", 0.75),
    ]:
        c.save()
        c.translate(0, y)
        c.drawPath(edge, ink(tone, a, width))
        c.restore()
    c.translate(0, 80)
    stitch = ink("fff4d9", 0.93, 3)
    stitch.setPathEffect(sk.DashPathEffect.Make([12, 10], 0))
    c.drawPath(edge, stitch)
    return grain(s, 609, 3, 3)


def lens(f):
    return 821 + 4 * sin(f * 0.067), 541 + 6 * sin(f * 0.103), 201 + 3 * cos(f * 0.123)


def dream(c, f):
    x, y, r = lens(f)
    for j, (u, v, size) in enumerate([(568, 815, 10), (594, 778, 19), (632, 730, 31)]):
        v += 6 * sin(0.1 * f + j)
        oval(c, u, v, size, size, "ffe1fb", 0.44)
        oval(c, u, v, size, size, "fffadd", 0.83, 2)
        oval(c, u - 3, v - size * 0.55, size * 0.35, size * 0.19, "ffffff", 0.95)
    glow(c, x, y, 349, 342, "ffb7c8", 0.73)
    oval(
        c, x, y, r, r, grad(y - r, y + r, "a1ecff", "fff5da", "ffcbbb", "dbacdf"), 0.90
    )
    return sk.Path().addCircle(x, y, r)


def rim(c, f):
    x, y, r = lens(f)
    oval(c, x, y, r, r, "fff7d9", 0.43, 16)
    oval(c, x, y, r, r, "ffffee", 0.93, 4)
    for start, length, w in [(198, 29, 8), (234, 5, 6), (22, 28, 5)]:
        d = r - 10
        c.drawArc(
            sk.Rect.MakeXYWH(x - d, y - d, 2 * d, 2 * d),
            start,
            length,
            False,
            ink("fffefa", 0.83, w),
        )
    for angle in (0.58, 2.52, 4.07, 5.51):
        spark(
            c,
            x + r * cos(angle),
            y + r * sin(angle),
            21 + 6 * sin(f * 0.16 + angle * 4),
            1,
        )


def mist(c, path, f):
    c.save()
    c.clipPath(path, doAntiAlias=True)
    for j in range(2):
        for i in range(6):
            x = 650 + 68 * i + 9 * sin(f * 0.055 + j)
            y = 732 + 28 * j - 37 * ((x - 821) / 170) ** 2 + 5 * cos(3 * i + 0.05 * f)
            oval(
                c,
                x,
                y,
                61,
                36,
                grad(y - 36, y + 5, "fff9eb", "f7cfdf" if not j else "e5b4df"),
            )
    c.restore()
