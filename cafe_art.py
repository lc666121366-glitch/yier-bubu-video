"""Painted sets, conversation bubbles and the matching Polaroid borders."""

from functools import lru_cache
from math import cos, sin, pi
from random import Random

import skia as sk

from duo_sky import grain, spark
from s07_meadow import W, H, glow, star
from s07_meadow import flower as daisy, leaves
from s07_pose import smooth
from worlds import box, cloud, cream, dot, flower, grad, heart, line, local, oval, path

CARDS = ((115, 215, 640, 630), (325, 855, 640, 585))
WINDOWS = ((139, 239, 592, 561), (349, 879, 592, 511))
PAPER = "fff8e9"


def shop(c, rng):
    box(c, 0, 0, W, H, grad(0, H, "fcbb8e", "fce5b3", "915863"))
    for i in range(24):
        box(c, 48 * i, 0, 17, 1100, "fff7ce", a=0.28)
    for pad, hue in [
        (0, "9b4d51"),
        (10, "e49062"),
        (20, "ffe5b9"),
        (32, "9b5b54"),
        (42, grad(120, 870, "345287", "8185bc", "ffa19a", "ffe6ba")),
    ]:
        box(c, 22 + pad, 89 + pad, 1036 - 2 * pad, 990, hue, 235 - pad)
    glow(c, 470, 720, 620, 470, "fff9ae", 0.68)
    for i in range(65):
        x, y = rng.uniform(100, 975), rng.uniform(231, 664)
        dot(c, x, y, rng.uniform(1, 3.8), cream, rng.random())
    for i in range(5):
        cloud(
            c, 207 + 170 * i, 597 + 30 * cos(i * 4), 110 + 24 * sin(i), "ffedcc", 0.23
        )
    for j in range(2):
        for i in range(10):
            x = 67 + 96 * i + 18 * j
            y = rng.randint(742, 803) + 112 * j
            hue = (
                rng.choice(["866290", "776495", "a86585", "965b73"])
                if not j
                else "574974"
            )
            box(c, x, y, 93, 260, hue, 5)
            path(c, [(x - 5, y), (x + 40, y - 54), (x + 97, y)], hue)
            box(c, x + 64, y - 46, 15, 51, hue)
            for k in range(6):
                xx, yy = x + 12 + 26 * (k % 3), y + 13 + 42 * (k // 3)
                box(c, xx, yy, 14, 24, "ffe28f" if rng.random() < 0.66 else "684e7a", 6)
                glow(c, xx + 7, yy + 12, 31, 42, "ffd785", 0.4)
    for x in (191, 889):
        line(c, x, 192, x, 971, "964c5f", 30)
        line(c, x, 192, x, 971, "ffd597", 19)
        line(c, x - 6, 192, x - 6, 971, "fff7ce", 6)
    box(c, 0, 932, W, 302, grad(932, 1204, "65bbb1", "2e6577"))
    for i in range(18):
        box(c, 61 * i, 960, 57, 246, "317578", 24, 0.45)
        dot(c, 61 * i + 28, 989, 6, "84ccba")
    for y, h, t in [(914, 38, "99504f"), (911, 16, "ffd18c"), (1198, 24, "573758")]:
        box(c, 0, y, W, h, t)
    box(c, 0, 1222, W, 710, grad(1222, 1820, "ac6c71", "48365a", "30284b"))
    for j, y in enumerate([1222, 1269, 1335, 1425, 1557, 1737]):
        z = [1269, 1335, 1425, 1557, 1737, 1960][j]
        for i in range(-9, 9):
            if (i + j) % 2:
                path(
                    c,
                    [
                        (540 + k * (h - 936) * 0.31, h)
                        for k, h in [(i, y), (i + 1, y), (i + 1, z), (i, z)]
                    ],
                    "ffd49c",
                    a=0.105,
                )
    # Padded stools and their floor contact shadows.
    for x in (237, 843):
        glow(c, x, 1358, 265, 50, "3a1c3e", 0.86)
        for side in (-1, 1):
            foot = x + 105 * side
            oval(c, foot, 1356, 38, 7, "43203b", 0.68)
            line(c, x + side * 72, 1180, foot, 1346, "68334a", 32)
            line(c, x + side * 72, 1180, foot, 1346, "af5b4b", 21)
            line(c, foot - side * 3, 1332, foot, 1346, "f4af65", 24)
        box(c, x - 148, 1144, 296, 62, "723549", 30)
        box(
            c,
            x - 159,
            1115,
            318,
            76,
            grad(1115, 1191, "ffa488", "ed5664", "ad3454"),
            34,
        )
        box(c, x - 155, 1115, 310, 52, "fca382", 27, 0.95, 5)
        for i in range(-7, 8):
            line(c, x + i * 17 - 4, 1177, x + i * 17 + 2, 1177, "ffb385", 2)
    # Scalloped shop awning.
    for i in range(9):
        x = i * 120
        tone = ("fff2cf", "ef6971")[i % 2]
        dot(c, x + 60, 190, 60, "682958", 0.28)
        box(c, x, 0, 120, 168, grad(0, 170, ("f9c99c", "cc4662")[i % 2], tone))
        dot(c, x + 60, 168, 60, tone)
        line(c, x, 136, x + 120, 136, "a24d50", 6, 0.24)
        line(c, x, 143, x + 120, 143, "ffffff", 4, 0.51)
        for k in range(17):
            dot(
                c,
                x + 60 - 49 * cos(pi * k / 16),
                168 + 49 * sin(pi * k / 16),
                2.6,
                ("d27d64", "fff5cf")[i % 2],
            )
        if i % 2:
            flower(c, x + 60, 177, 19)
        else:
            heart(c, x + 60, 178, 16)
    for x in (112, 968):
        line(c, x, 0, x, 315, "803852", 7)
        glow(c, x, 399, 221, 233, "ffd390", 0.9)
        dot(c, x, 395, 39, "ffec9f")
        dot(c, x, 398, 32, "fffdda")
        box(c, x - 17, 294, 34, 41, "98514b", 11)
        path(
            c,
            [(x - 76, 384), (x - 57, 273, x + 57, 273, x + 76, 384)],
            grad(313, 384, "f6a05c", "df4a51"),
        )
        oval(c, x, 384, 76, 10, "ffbd6d")
        oval(c, x, 386, 64, 6, "ffffb7")
        path(c, [(x - 51, 355), (x - 38, 329, x - 28, 328)], "ffebae", 6)
        flower(c, x, 349, 14)

    for i in range(120):
        x = rng.uniform(-50, 1130)
        edge = abs(x - 540) / 540
        y = rng.uniform(1900 - 200 * edge**3, 1960)
        dx = rng.uniform(-80, 80)
        leaves(
            c,
            x + dx,
            1970,
            -dx,
            y - 1970,
            30,
            rng.choice(["227377", "61ac92", "33687a"]),
            0.82,
        )
        if i % 6 == 0:
            daisy(c, x, y, 15 + 25 * edge, rng.choice([cream, "ffb6a4", "ffe2b4"]), dx)


def tabletop(c):
    glow(c, 540, 1366, 246, 52, "371733", 0.78)
    oval(c, 540, 1363, 128, 24, "66354b")
    oval(c, 540, 1355, 128, 22, "eda361")
    oval(c, 540, 1351, 121, 18, "a65750")
    path(
        c,
        [
            (439, 1350),
            (531, 1330, 504, 1155),
            (576, 1155),
            (549, 1330, 641, 1350),
            (540, 1367, 439, 1350),
        ],
        "85414a",
    )
    line(c, 526, 1224, 526, 1319, "db7a54", 10)
    oval(c, 540, 1259, 35, 10, "ffbd66")
    oval(c, 540, 1190, 223, 40, "813c51")
    box(c, 317, 1147, 446, 45, "ab4c50")
    oval(c, 540, 1178, 223, 40, "ee9665")
    oval(c, 540, 1172, 223, 40, "a85453")
    oval(c, 540, 1152, 223, 43, "ffc477")
    oval(c, 540, 1146, 223, 42, grad(1104, 1188, "f7c88e", "ffedc2", "f6b377"))
    oval(c, 540, 1146, 208, 35, "da7d5e", 0.72, 3)
    glow(c, 540, 1155, 158, 29, "af4a54", 0.76)
    oval(c, 540, 1150, 98, 17, "af5962")
    oval(c, 540, 1145, 99, 17, "fffcdf")
    oval(c, 540, 1145, 87, 12, "6cb9ac", 1, 3)
    # Strawberry sponge with a spiral of cream matching the cloud curl.
    oval(c, 540, 1143, 68, 11, "c57252")
    for y, h, t in [
        (1086, 56, "ba624e"),
        (1085, 51, "fc9e61"),
        (1104, 17, "ffedef"),
        (1109, 6, "e9475b"),
    ]:
        box(c, 477, y, 126, h, t, 6)
        oval(c, 540, y + h - 2, 63, 8, t)
    for i in range(8):
        x = 485 + 16 * i
        dot(c, x, 1087 + 4 * sin(i), 10, "ffebcf")
    oval(c, 540, 1084, 64, 12, "fffce5")
    for x in (500, 580):
        dot(c, x, 1074, 14, "ea354d")
        dot(c, x - 3, 1069, 4, "ffbba5")
        oval(c, x + 7, 1060, 8, 4, "459669")
    path(
        c,
        [
            (514, 1086),
            (516, 1071, 538, 1079, 540, 1058),
            (548, 1075, 565, 1069, 566, 1086),
        ],
        "fffdea",
    )
    path(c, [(525, 1084), (554, 1076, 543, 1069)], "ffc5a0", 3)


def bubble(c, x, y, s, kind, side):
    if s < 0.003:
        return
    local(c, x, y, 0, s)
    glow(c, 0, 0, 185, 138, "ffd28b", 0.45)
    oval(c, 0, 6, 104, 75, "633768", 0.34)
    for r, dx, dy in [(14, 36, 77), (7, 51, 100)]:
        dot(c, dx * side, dy, r, PAPER)
    oval(c, 0, 0, 104, 75, grad(-76, 76, "fffef2", "ffe8cc"))
    oval(c, 0, 0, 96, 67, "ffb2a1", 0.84, 3)
    if kind == "note":
        local(c, 0, 0, -12)
        for xx in (-25, 21):
            oval(c, xx - 7, 22, 17, 13, "da4464")
            line(c, xx + 7, 22, xx + 7, -30, "da4464", 9)
        line(c, -18, -29, 28, -29, "da4464", 14)
        c.restore()
    elif kind == "heart":
        heart(c, 0, 0, 39, -9)
    c.restore()


def talk(c, f):
    bubble(c, 338, 443 + 6 * sin(f * 0.11), 0.82 * (1 - smooth(38, 71, f)), "empty", -1)
    join = smooth(249, 277, f)
    for side, begin, kind in [(-1, 131, "heart"), (1, 97, "note")]:
        pop = smooth(begin, begin + 13, f) + 0.1 * sin(
            pi * smooth(begin + 7, begin + 23, f)
        )
        k = smooth(143 if side < 0 else 161, 153 if side < 0 else 171, f)
        x = 540 + side * (203 - 165 * join)
        y = 443 + 8 * sin(0.097 * f + side) + join * side * 15
        bubble(c, x, y, pop * (0.93 + 0.08 * k) * (1 - smooth(256, 279, f)), kind, side)
        for d in (-1, 1):
            spark(
                c,
                x + 101 * d,
                y - 65 + 20 * d,
                16 + 6 * sin(0.2 * f + d),
                k * (1 - join),
            )
    merge = smooth(262, 280, f)
    if merge:
        u = smooth(284, 293, f)
        w, h = 254 + 386 * u, 158 + 472 * u
        x, y = 540 - 105 * u, 448 + 82 * u
        glow(c, x, y, 182, 117, "ffca87", merge * (1 - u))
        box(c, x - w / 2, y - h / 2, w, h, cream, 65 - 53 * u, 0.24 * merge * (1 - u))
        box(
            c,
            x - w / 2 + 12 * u,
            y - h / 2 + 12 * u,
            w - 24 * u,
            h - 24 * u,
            PAPER,
            65 - 53 * u,
            merge,
            12 + 12 * u,
        )
        if u < 1:
            heart(c, x, y, 39 * merge * (1 - u))


def album(c, rng):
    box(c, 0, 0, W, H, grad(0, H, "373159", "89547a", "c37585", "50365c", "30264e"))
    for i in range(31):
        for horizontal in (True, False):
            x, y, w, h = (0, 66 * i, W, 27) if horizontal else (66 * i, 0, 27, H)
            box(c, x, y, w, h, "ffd6b3", a=0.074)
            box(
                c,
                x + 35,
                y + 35,
                w if horizontal else 2,
                2 if horizontal else h,
                "ffbca4",
                a=0.15,
            )
    for i in range(65):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        glow(c, x, y, 100, 100, "ffac96", 0.13)
        dot(c, x, y, rng.uniform(2, 7), "ffedba", 0.56)
    for x, y, r, d in [
        (900, 375, 70, 15),
        (825, 494, 30, -21),
        (198, 1211, 64, -18),
        (126, 1062, 29, 18),
    ]:
        heart(c, x + 4, y + 12, r + 10, d, "622d4b")
        heart(c, x, y, r + 10, d, PAPER)
        heart(c, x, y, r, d, "f1516b")
    for x, y, r in [
        (926, 649, 38),
        (843, 685, 18),
        (153, 933, 37),
        (50, 1003, 15),
        (806, 129, 20),
        (277, 1330, 23),
        (79, 131, 29),
    ]:
        flower(c, x, y, r)
    for j in range(111):
        x = j * 10
        y = 1710 + 136 * sin(pi * x / W)
        dot(c, x, y, 2, "ffd698", 0.85)
        if j % 18 == 0:
            glow(c, x, y + 34, 80, 80, "ffbc69", 0.3)
            line(c, x, y, x, y + 32, "ffde91", 3)
            star(c, x, y + 34, 27, "fff0b0", 0.98)
    for b, (x, y, w, h) in enumerate(CARDS):
        for k in range(1, 21):
            box(c, x + 9 - k, y + 17 - k, w + 2 * k, h + 2 * k, "281b38", 12 + k, 0.039)
        box(c, x, y + 5, w, h, "e9b5a7", 12)
        box(c, x, y, w, h, PAPER, 12)
        a, t, u, v = WINDOWS[b]
        tones = ("ff987f", "ffd8a9") if b else ("4cb7c2", "c6f4cf")
        box(c, a, t, u, v, grad(t, t + v, *tones))
        for _ in range(83):
            xx, yy = rng.uniform(a + 24, a + u - 24), rng.uniform(t + 24, t + v - 24)
            r = rng.uniform(4, 23)
            dot(c, xx, yy, r, "fffeec", rng.uniform(0.09, 0.4))
        for j in (-1, 0, 1):
            heart(
                c, x + w / 2 + 37 * j, y + h - 22, 11, 0, ("ff9e92", "ea5674")[j == 0]
            )
        box(c, a, t, u, v, "783655", a=0.28, w=2)
        local(c, x + (135 if not b else 149), y + 5, -12 if not b else -9)
        box(c, -102, -23, 210, 56, "773b44", a=0.19)
        box(c, -105, -28, 210, 56, "ffc75f", a=0.88)
        for j in range(-4, 5):
            dot(c, 22 * j, 0, 6, PAPER, 0.92)
        c.restore()


def sticker(c, f):
    t = smooth(132, 142, f)
    for i in range(7):
        u = smooth(132, 142, f - i * 0.65)
        if 132 <= f <= 147:
            spark(
                c,
                726 + 159 * u,
                816 + 84 * u - 56 * sin(pi * u),
                23 - i * 3,
                (1 - i * 0.1) * smooth(128, 132, f) * (1 - smooth(142, 147, f)),
            )
    r = 21 + 15 * smooth(142, 150, f)
    glow(c, 885, 900, r * 4, r * 4, "ffdd86", 0.25 + 0.73 * t)
    dot(c, 885, 903, r + 5, "aa565b", 0.66)
    dot(c, 885, 900, r + 5, PAPER)
    dot(c, 885, 900, r, grad(900 - r, 900 + r, "fffbd4", "ffbd50"))
    star(c, 885, 900, 17, "fffdee", 1 - t)
    for x, y, z in [(10, 4, 6), (-6, 13, 4), (-9, -12, 8)]:
        dot(c, 885 + x, 900 + y, z, "ffec92", 0.8 * t)


@lru_cache(None)
def scene(shot):
    s = sk.Surface(W, H)
    (shop if shot == 4 else album)(s.getCanvas(), Random(120 + shot))
    return grain(s, 853 + shot, 5, 4)


def backdrop(c, shot, f):
    c.drawImage(scene(shot), 0, 0)
    if shot == 4:
        for x in (112, 968):
            glow(c, x, 401, 147, 141, "ffdd87", 0.58 + 0.12 * sin(f * 0.085 + x))
        talk(c, f)
    rng = Random(892)
    for i in range(28):
        x, y = rng.uniform(40, 1040), rng.uniform(254, 786 if shot == 4 else 1420)
        star(
            c,
            x,
            y + 7 * sin(f * 0.058 + i),
            rng.uniform(4, 15),
            "fffada",
            0.55 + 0.45 * sin(i + f * 0.092),
        )
    for x, y, r in (
        [(539, 323, 17), (234, 500, 11), (869, 551, 13)]
        if shot == 4
        else [
            (820, 295, 18),
            (908, 551, 27),
            (104, 1139, 23),
            (224, 1013, 17),
            (808, 775, 13),
        ]
    ):
        spark(c, x, y, r, 0.63 + 0.32 * sin(x + f * 0.111))
