"""Illustrated sets for the eight shots. Static layers are cached at delivery size."""

import skia as sk
from random import Random
from math import sin, cos, pi
from functools import lru_cache
import numpy as np

W, H = 1080, 1920
cream = "fff7de"
gold = "ffd36a"
red = "f35b71"
ink = "903e51"
white = "ffffff"


def col(f, a=1):
    return (int(min(1, max(0, a)) * 255) << 24) | int(f, 16)


def paint(f, a=1, w=0):
    p = sk.Paint(AntiAlias=True)
    if isinstance(f, str):
        p.setColor(col(f, a))
    else:
        p.setShader(f)
        p.setAlphaf(a)
    if w:
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeWidth(w)
        p.setStrokeCap(sk.Paint.kRound_Cap)
        p.setStrokeJoin(sk.Paint.kRound_Join)
    return p


def grad(y, z, *fs):
    return sk.GradientShader.MakeLinear([(0, y), (0, z)], [col(f) for f in fs])


def oval(c, x, y, u, v, f, a=1, w=0):
    c.drawOval(sk.Rect.MakeXYWH(x - u, y - v, u * 2, v * 2), paint(f, a, w))


def dot(c, x, y, r, f, a=1, w=0):
    oval(c, x, y, r, r, f, a, w)


def box(c, x, y, u, v, f, r=0, a=1, w=0):
    c.drawRoundRect(sk.Rect.MakeXYWH(x, y, u, v), r, r, paint(f, a, w))


def line(c, x, y, u, v, f, w=4, a=1):
    c.drawLine(x, y, u, v, paint(f, a, w))


def path(c, pts, f, w=0, a=1):
    p = sk.Path().moveTo(*pts[0])
    for z in pts[1:]:
        {2: p.lineTo, 4: p.quadTo, 6: p.cubicTo}[len(z)](*z)
    if not w:
        p.close()
    c.drawPath(p, paint(f, a, w))


def glow(c, x, y, r, f, a=0.6):
    dot(
        c,
        x,
        y,
        r,
        sk.GradientShader.MakeRadial(
            (x, y), r, [col(f, a), col(f, 0.38 * a), col(f, 0)], [0, 0.4, 1]
        ),
    )


def local(c, x, y, d=0, s=1):
    c.save()
    c.translate(x, y)
    c.rotate(d)
    c.scale(s, s)


def heart(c, x, y, r, d=0, f=red):
    local(c, x, y, d, r / 50)
    path(
        c,
        [
            (0, 46),
            (-16, 31, -66, 2, -45, -30),
            (-34, -46, -11, -43, 0, -25),
            (13, -46, 36, -44, 46, -28),
            (63, 4, 19, 32, 0, 46),
        ],
        f,
    )
    oval(c, -24, -23, 10, 5, white, 0.65)
    c.restore()


def star(c, x, y, r, d=0, f=gold):
    local(c, x, y, d, r)
    pts = [
        (
            sin(i * pi / 5) * (0.57 if i % 2 else 1),
            -cos(i * pi / 5) * (0.57 if i % 2 else 1),
        )
        for i in range(10)
    ]
    path(c, pts, f)
    path(c, pts + [pts[0]], f, 0.14)
    c.restore()


def spark(c, x, y, r, f=cream, a=1):
    if r <= 0:
        return
    local(c, x, y, 0, r)
    path(
        c,
        [
            (0, -1),
            (0.1, -0.12, 0.73, 0),
            (0.1, 0.09, 0, 1),
            (-0.1, 0.09, -0.73, 0),
            (-0.1, -0.12, 0, -1),
        ],
        f,
        a=a,
    )
    c.restore()


def twinkle(c, t, n=32, top=0, bottom=1450):
    rng = Random(n)
    for i in range(n):
        x = rng.uniform(15, 1065)
        y = rng.uniform(top, bottom)
        v = 0.5 + 0.5 * sin(t * rng.uniform(2, 5) + i)
        spark(c, x, y, rng.uniform(6, 23) * v, white)


def flower(c, x, y, r, f=cream):
    for j in range(5):
        dot(
            c, x + 0.59 * r * sin(j * 1.257), y + 0.59 * r * cos(j * 1.257), r * 0.47, f
        )
    dot(c, x, y, r * 0.33, "ffb649")


def cloud(c, x, y, r, f=white, a=1):
    local(c, x, y, 0, r / 150)
    path(
        c,
        [
            (-140, 25),
            (-166, 25, -171, -34, -107, -31),
            (-101, -67, -60, -67, -46, -56),
            (-24, -126, 74, -96, 82, -36),
            (134, -52, 180, 24, 131, 25),
        ],
        f,
        a=a,
    )
    c.restore()


def lace(c, y, r, f):
    for i in range(-1, int(W / (r * 2)) + 2):
        dot(c, 2 * r * i, y, r, f)
        dot(c, 2 * r * i, y + 0.62 * r, 0.14 * r, "ffd1a6")


def sky(c, *colors):
    box(c, 0, 0, W, H, grad(0, H, *colors))


def hill(c, x, y, r, h, f):
    oval(c, x, y, r, h, f)


def bush(c, rng, x, y, r, f, flowers=True):
    dot(c, x, y, r, f)
    for j in range(15):
        a = j * 2 * pi / 15
        u = x + r * 0.88 * sin(a)
        v = y + r * 0.88 * cos(a)
        dot(c, u, v, r * rng.uniform(0.16, 0.33), f)
    for j in range(23):
        u = x + r * rng.uniform(-0.88, 0.88)
        v = y + r * rng.uniform(-0.76, 0.76)
        if flowers and j % 5 == 1:
            flower(c, u, v, r * 0.085, rng.choice([cream, "ffe59a", "ffafad"]))
        else:
            local(c, u, v, rng.uniform(-65, 65))
            oval(c, 0, 0, 0.033 * r, 0.073 * r, cream, 0.32)
            c.restore()


def garden(c, rng):
    sky(c, "66ced5", "fff4c2", "f9e9a1")
    glow(c, 770, 300, 370, "fff7bd")
    dot(c, 770, 300, 106, "fff6c1")
    for i in range(4):
        cloud(
            c,
            [60, 470, 990, 700][i],
            [426, 230, 540, 640][i],
            [240, 154, 230, 160][i],
            cream,
            0.86,
        )
    hill(c, 200, 1190, 1300, 572, "a2d785")
    hill(c, 900, 1200, 850, 510, "7dc89d")
    box(c, 705, 564, 195, 166, "fff1c8", 5)
    box(c, 840, 466, 31, 86, "ba6654")
    path(c, [(660, 570), (804, 424), (951, 570)], "ef745c")
    path(c, [(660, 570), (804, 424), (951, 570)], "ce5c51", 13)
    box(c, 770, 622, 68, 124, "71b6a3", 34)
    dot(c, 804, 533, 21, cream)
    dot(c, 804, 533, 13, "78bfb7")
    for i in range(8):
        bush(c, rng, i * 163, 761, rng.randint(71, 143), "59b793", False)
    box(c, 0, 840, W, 1080, grad(840, H, "b5df82", "eced9e", "90ce86"))
    path(
        c,
        [
            (796, 801),
            (976, 1021, -140, 976, -220, 1865),
            (1273, 1965),
            (1206, 1106, 949, 1073, 846, 801),
        ],
        grad(800, H, "fff2bd", "ffd6a8"),
    )
    for x in range(-20, 1100, 82):
        if 570 < x < 960:
            continue
        box(c, x, 709, 55, 208, "fffae2", 26)
    for x, w in [(0, 574), (930, 155)]:
        for y in [760, 849]:
            box(c, x, y, w, 23, "ffe5b8")
    for i in range(140):
        x = rng.randint(0, W)
        y = rng.randint(930, H)
        oval(c, x, y, rng.randint(4, 23), rng.randint(2, 7), cream, 0.65)
    for x, y, r in [
        (8, 944, 180),
        (1060, 924, 130),
        (0, 128, 255),
        (285, -60, 184),
        (1086, 33, 226),
    ]:
        bush(c, rng, x, y, r, "459c78")
    for x, y, r in [(20, 0, 180), (257, 0, 130), (1065, -6, 155)]:
        bush(c, rng, x, y, r, "77c470")
    for i in range(55):
        x = (
            rng.choice([rng.uniform(-20, 125), rng.uniform(951, 1100)])
            if i < 28
            else rng.uniform(0, W)
        )
        y = rng.uniform(1280, H) if i < 28 else rng.uniform(1800, 1940)
        r = rng.uniform(17, 61)
        line(c, x, y, x + 12, y + 175, "5caa7d", 9)
        local(c, x, y + 92, -43)
        oval(c, 0, 0, 17, 45, "65b881")
        c.restore()
        flower(c, x, y, r, rng.choice(["fffdf2", "ff89a0", "fff2b0", "ffad6e"]))


def space(c, rng):
    sky(c, "211d58", "4b469d", "815db8", "e9a5c9")
    for j in range(160):
        x = rng.uniform(-200, 1260)
        y = 450 + x * 0.65 + rng.gauss(0, 115)
        glow(c, x, y, rng.uniform(48, 247), "8ebded", 0.09)
    for j in range(500):
        dot(
            c,
            rng.random() * W,
            rng.random() * H,
            rng.uniform(0.8, 4),
            cream,
            rng.random(),
        )
    for j in range(4):
        local(c, 515, 890, -32)
        oval(c, 0, 0, 950 + 92 * j, 310 + 124 * j, "ffdfbb", 0.33, 2)
        c.restore()
    local(c, 208, 297, -23)
    glow(c, 0, 0, 287, "f5aec4", 0.35)
    oval(c, 0, 0, 227, 49, "fdb1b8", 1, 21)
    dot(c, 0, 0, 129, grad(-130, 130, "ffdf90", "ff92a7", "ba70b5"))
    c.save()
    c.clipPath(sk.Path().addCircle(0, 0, 129))
    for y, w in [(-73, 22), (-45, 6), (78, 35)]:
        box(c, -135, y, 270, w, cream, a=0.27)
    c.restore()
    path(c, [(-227, 0), (-227, 70, 227, 70, 227, 0)], "ffe4a0", 21)
    c.restore()
    for x, y, r in [(988, 1210, 74), (136, 1680, 45), (560, 144, 26)]:
        dot(c, x, y, r, grad(y - r, y + r, "96f1f0", "7b73c8"))
    for i in range(12):
        star(c, rng.randint(0, W), rng.randint(0, H), rng.uniform(8, 21), i * 40, cream)


def pink(c, rng):
    sky(c, "f390b5", "ffd2bc", "ffe9c9", "ffb1b8")
    for i, f in enumerate(["fa7a98", "ffa979", "ffe89e", "9dd9bb", "8bc8e3", "baa5e3"]):
        dot(c, 532, 924, 650 - i * 42, f, 0.9, 45)
    glow(c, 536, 475, 370, cream, 0.65)
    for j in range(3):
        for i in range(10):
            x = rng.randint(0, W)
            y = rng.randint(68, 310) if j == 0 else rng.randint(755, 1150)
            if j and abs(x - 540) < 240:
                y += 135
            r = rng.uniform(119, 260)
            dot(c, x, y, r, grad(y - r, y + r, "fff9eb", "ffd2dc", "ffacca"), 0.89)
    for j in range(90):
        x = rng.randrange(W)
        y = rng.randrange(1100, 2100)
        r = rng.uniform(105, 245)
        dot(c, x, y, r, grad(y - r, y + r, "fff9eb", "ffd3df", "fda1b3"))
    for j in range(35):
        x, y = rng.randrange(W), rng.randrange(H)
        dot(c, x, y, rng.uniform(7, 24), white, 0.46)


def cafe(c, rng):
    sky(c, "fec8a4", "ffe2b7")
    for i in range(12):
        box(c, i * 95, 0, 22, 1210, "fff1cc", a=0.42)
    box(c, 65, 191, 950, 887, "bf7361", 128)
    box(c, 85, 217, 910, 848, grad(245, 1000, "8ed7e1", "fff1cc"), 115)
    cloud(c, 290, 529, 198)
    cloud(c, 714, 401, 165)
    for i in range(13):
        x = 95 + i * 67
        y = rng.randint(590, 768)
        box(c, x, y, 61, 321, "ceb6a1", 9)
        for j in range(4):
            box(c, x + 18, y + 15 + 50 * j, 21, 25, cream, 6)
    for x in [323, 732]:
        box(c, x, 200, 22, 866, cream)
    box(c, 66, 550, 941, 25, cream)
    box(c, 0, 960, W, 300, "ac635a")
    box(c, 0, 980, W, 260, "8fcec1")
    for i in range(17):
        box(c, 68 * i, 988, 64, 233, "71b8aa", 28)
    box(c, 0, 1210, W, 800, "fff1ce")
    for j, y in enumerate([1210, 1260, 1325, 1410, 1520, 1660, 1830]):
        z = [1260, 1325, 1410, 1520, 1660, 1830, 2040][j]
        for i in range(-6, 7):
            if (i + j) % 2:
                continue
            path(
                c,
                [
                    (540 + i * (y - 760) * 0.25, y),
                    (540 + (i + 1) * (y - 760) * 0.25, y),
                    (540 + (i + 1) * (z - 760) * 0.25, z),
                    (540 + i * (z - 760) * 0.25, z),
                ],
                "f8be9f",
            )
    for x in [193, 887]:
        oval(c, x, 1330, 180, 28, "cd836b", 0.36)
        for d in [-1, 1]:
            line(c, x + d * 90, 1123, x + d * 114, 1310, "975957", 29)
        box(c, x - 208, 1062, 416, 90, "c54e55", 45)
        box(c, x - 208, 1061, 416, 65, "fa796a", 36)
    for i in range(10):
        x = i * 120 - 60
        f = cream if i % 2 else "ec5960"
        box(c, x, 0, 120, 204, f)
        dot(c, x + 60, 205, 60, f)
    for x in [139, 941]:
        line(c, x, 0, x, 324, "934c46", 7)
        glow(c, x, 390, 154, "ffef9f")
        dot(c, x, 396, 48, "fff5b4")
        path(c, [(x - 90, 385), (x - 63, 272, x + 63, 272, x + 90, 385)], "e15c45")
        oval(c, x, 385, 90, 12, "ffad65")


def table(c):
    oval(c, 540, 1332, 160, 29, "a65e54", 0.36)
    box(c, 508, 1030, 64, 308, "935059", 26)
    oval(c, 540, 1318, 131, 27, "b56855")
    box(c, 309, 1014, 462, 68, "aa5b48", 32)
    oval(c, 540, 1019, 232, 42, "ffc56b")
    oval(c, 540, 1000, 168, 28, cream)
    box(c, 438, 899, 204, 101, "ff8985", 18)
    box(c, 438, 949, 204, 20, cream)
    for i in range(7):
        dot(c, 454 + i * 29, 912, 17, cream)
    oval(c, 540, 903, 102, 18, cream)
    for x in [495, 540, 585]:
        dot(c, x, 884, 23, "e54252")
        dot(c, x - 7, 875, 7, "ffafb1")


def album(c, rng):
    sky(c, "ffb89a", "ff977f")
    for j in range(18):
        box(c, 66 * j, 0, 31, H, "fff4ce", a=0.21)
    for j in range(30):
        box(c, 0, 66 * j, W, 31, "fff4ce", a=0.21)
    for i in range(90):
        x = rng.randrange(W)
        y = rng.randrange(H)
        if i % 3:
            flower(c, x, y, rng.uniform(7, 27), cream)
        else:
            heart(c, x, y, rng.uniform(21, 46), rng.randint(-35, 35), "e75663")
    for x, y, d, f, g in [
        (357, 458, -9, "9bddd3", "dbf4cf"),
        (729, 1012, 10, "ffbbca", "ffe8c9"),
    ]:
        local(c, x, y, d)
        box(c, -315, -356, 662, 765, "8a3c48", 28, 0.27)
        box(c, -328, -382, 656, 764, "fffaef", 25)
        box(c, -302, -354, 604, 654, grad(-354, 310, f, g), 15)
        for i in range(52):
            dot(
                c,
                rng.randrange(-285, 291),
                rng.randrange(-340, 295),
                rng.uniform(5, 14),
                white,
                0.44,
            )
        for i in range(3):
            heart(c, -57 + i * 57, 339, 17, 0, "fa9395")
        local(c, 0, -379, 4)
        box(c, -125, -37, 250, 74, "ffdc73", 3, 0.88)
        for j in range(6):
            dot(c, -99 + 40 * j, 0, 10, cream)
        c.restore()
        c.restore()


def room(c, rng):
    sky(c, "493767", "957199", "e899aa")
    for j in range(40):
        x = rng.randrange(W)
        y = rng.randrange(1090)
        star(c, x, y, rng.uniform(6, 23), 25, "c79bb6")
    box(c, 79, 115, 916, 955, "513457", 184)
    box(c, 100, 141, 876, 915, grad(140, 986, "232059", "464896", "f497a3"), 165)
    for i in range(145):
        dot(
            c,
            rng.randint(165, 909),
            rng.randint(203, 966),
            rng.uniform(1, 4),
            cream,
            0.8,
        )
    glow(c, 379, 424, 289, "ffdd86", 0.56)
    path(
        c,
        [
            (432, 234),
            (177, 176, 121, 550, 391, 566),
            (470, 568, 536, 496, 542, 436),
            (408, 514, 281, 337, 432, 234),
        ],
        "ffeb9e",
    )
    for j in range(13):
        x = 100 + j * 66
        y = rng.randrange(686, 860)
        box(c, x, y, 70, 200, "483460", 6)
        for h in range(4):
            for k in range(2):
                box(
                    c,
                    x + 12 + k * 29,
                    y + h * 39 + 12,
                    14,
                    24,
                    "ffd890",
                    3,
                    rng.random(),
                )
    box(c, 91, 664, 900, 30, "ca8792")
    box(c, 554, 140, 27, 836, "ca8792")
    for d in [1, -1]:
        c.save()
        if d < 0:
            c.translate(1080, 0)
            c.scale(-1, 1)
        path(
            c,
            [
                (0, 0),
                (392, 0),
                (274, 76, 293, 505, 106, 712),
                (170, 820, 215, 1002, 227, 1100),
                (0, 1100),
            ],
            "ae6c96",
        )
        path(c, [(212, 0), (172, 443, 65, 719), (123, 904, 122, 1076)], "ce87ab", 51)
        line(c, 0, 726, 125, 695, gold, 37)
        c.restore()
    for x in [54, 1026]:
        box(c, x - 28, 925, 56, 410, "944c61", 24)
        dot(c, x, 920, 52, "f5ac72")
    box(c, 0, 980, W, 380, "ab596f", 100)
    box(c, 0, 1010, W, 350, "ef9396", 79)
    for x in [294, 843]:
        local(c, x, 1153, -8 if x < 500 else 12)
        box(c, -264, -115, 528, 230, "ffe5c7", 81)
        box(c, -242, -96, 484, 192, "ffc2a8", 60, 1, 7)
        c.restore()
    box(c, -25, 1268, 1130, 770, grad(1268, H, "a69cde", "665195"), 100)
    for j in range(7):
        for i in range(8):
            star(c, i * 155 + 76 * (j % 2), 1333 + j * 111, 20, 16, "e4c4e6")
    box(c, 0, 1350, W, 82, "e9b9d1", 35)
    lace(c, 1423, 43, "e9b9d1")


def pier(c, rng):
    sky(c, "5bbde6", "ffe9cb")
    for j in range(8):
        cloud(
            c,
            rng.randint(0, W),
            rng.randint(100, 650),
            rng.randint(140, 337),
            white,
            0.77,
        )
    for j in range(2):
        hill(c, 970 + j * 170, 866, 558, 284 - j * 40, ["7cc3bb", "55a5ac"][j])
    box(c, 0, 792, W, 1200, grad(792, 1700, "60c7ce", "1484a6", "4ac6ca"))
    for i in range(130):
        oval(
            c,
            rng.randint(0, W),
            rng.randint(800, 1700),
            rng.randint(10, 95),
            rng.randint(2, 7),
            "b8ffff",
            rng.uniform(0.1, 0.77),
        )
    hill(c, 124, 810, 247, 89, "649ba2")
    local(c, 199, 752)
    for j in range(5):
        h = 95 - j * 8
        path(
            c,
            [
                (-h, -72 * j),
                (-h + 8, -72 * (j + 1)),
                (h - 8, -72 * (j + 1)),
                (h, -72 * j),
            ],
            cream if j % 2 == 0 else "ea5652",
        )
        if j % 2 == 0:
            box(c, -15, -72 * j - 53, 30, 40, "376287", 14)
    box(c, -80, -382, 160, 29, "2f5879", 8)
    box(c, -43, -470, 86, 88, "ffc36a")
    for x in [-44, 0, 44]:
        line(c, x, -470, x, -382, "2f5879", 9)
    path(c, [(-75, -470), (0, -545), (75, -470)], "d7484d")
    line(c, 0, -546, 0, -624, "2f5879", 7)
    path(c, [(0, -622), (104, -588), (0, -563)], "f45858")
    c.restore()
    path(c, [(120, 955), (960, 955), (1445, 1920), (-365, 1920)], "935663")
    for yy in [955, 1021]:
        box(c, 122, yy, 836, 61, "eaa577")
    for j, y in enumerate([1090, 1164, 1254, 1362, 1492, 1648, 1836]):
        z = y + round(74 * 1.202**j) - 5
        u = 125 - 0.59 * (y - 1090)
        v = 125 - 0.59 * (z - 1090)
        path(
            c,
            [(u, y), (1080 - u, y), (1080 - v, z), (v, z)],
            ["e49c70", "f6b77f"][j % 2],
        )
        for i in range(11):
            x = rng.uniform(u + 30, 1040 - u)
            k = rng.uniform(y + 6, z - 10)
            oval(c, x, k, 27, 3, "b06b56", 0.46)
    for d in [1, -1]:
        x = 540 - 432 * d
        path(c, [(x, 936), (x + 18 * d, 1114, x - 136 * d, 1149)], cream, 19)
        box(c, x - 41, 868, 82, 337, "ab6060", 29)
        oval(c, x, 884, 41, 20, "ffc997")
        for y in [940, 969]:
            box(c, x - 48, y, 96, 23, cream, 12)


def lantern(c, x, y, r):
    local(c, x, y, 0, r / 51)
    glow(c, 0, 0, 154, "ffb051", 0.7)
    box(c, -45, -69, 90, 132, grad(-69, 63, "ff6c5a", "ffe9a1", "ff934e"), 22)
    oval(c, 0, 54, 38, 10, "ff6742")
    oval(c, 0, 52, 30, 7, "fff6a0")
    line(c, 0, 62, 0, 88, "ffa451", 5)
    c.restore()


def finale(c, rng):
    sky(c, "46245d", "b0447d", "ff966f", "ffcc76")
    for j in range(80):
        dot(c, rng.randrange(W), rng.randrange(1010), rng.uniform(1, 5), cream, 0.65)
    for i in range(3):
        for j in range(22):
            x = j * 65 - 80
            y = 825 + i * 110 - 165 * cos(x * 0.006) - rng.randrange(5, 94)
            hill(c, x, y + 330, 191, 360, ["c96079", "9d4268", "752c55"][i])
    for j in range(32):
        x = rng.randrange(W)
        y = rng.randint(722, 1120)
        glow(c, x, y, 45, "ffb687")
        dot(c, x, y, 6, "ffe097")
    box(c, 0, 1100, W, 820, grad(1100, H, "ffbf75", "cc5965", "9f3658"))
    for i in range(125):
        oval(
            c,
            rng.randrange(W),
            rng.randint(1110, H),
            rng.uniform(5, 58),
            rng.uniform(1, 6),
            "fff092",
            rng.random() * 0.7,
        )
    for x in range(-20, W + 25, 118):
        box(c, x - 14, 987, 28, 292, "7c3454", 10)
    box(c, 0, 1170, W, 63, "702849")
    for y in [1007, 1170]:
        box(c, 0, y, W, 31, "fa8064", 12)
    for x in [55, 1025]:
        box(c, x - 36, 960, 72, 296, "a3374b", 11)
        dot(c, x, 924, 39, "ffc47a")
    oval(c, 540, 1410, 1051, 229, "892c46")
    oval(c, 540, 1390, 1051, 193, grad(1200, 1570, "ffbc82", "ec7063"))
    for d in [1, -1]:
        x = 540 + 550 * d
        for i in range(63):
            u = x - d * rng.uniform(0, 510)
            v = rng.uniform(-165, 338) - abs(x - u) * 0.64
            dot(
                c,
                u,
                v,
                rng.uniform(36, 117),
                rng.choice(["853061", "a33865", "cb4b73"]),
            )
            flower(c, u, v + 92, rng.uniform(12, 44), rng.choice(["ff9f91", "ff667c"]))
        for j in range(2):
            u = x - d * (86 + 129 * j)
            v = 367 - 181 * j
            line(c, u, 0, u, v, gold, 3)
            lantern(c, u, v, 69 - j * 20)


@lru_cache(2)
def background(i):
    surf = sk.Surface(W, H)
    [garden, space, pink, cafe, album, room, pier, finale][i](
        surf.getCanvas(), Random(412 + i)
    )
    arr = surf.toarray()
    noise = np.random.default_rng(i).normal(0, 3.8, (H, W, 1)).astype("int16")
    arr[:, :, :3] = np.clip(arr[:, :, :3] + noise, 0, 255)
    return sk.Image.fromarray(arr, colorType=sk.kBGRA_8888_ColorType, copy=True)
