"""Painted scenery and type. Actor layers are composited between passes."""

from functools import lru_cache
from math import sin, cos, pi
from random import Random

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import skia as sk

from lyrics import LINES
from s07 import heart
from s07_meadow import (
    W,
    H,
    bitmap,
    color,
    flower,
    glow,
    ink,
    leaves,
    lights,
    night,
    oval,
    star,
)
from s07_pose import smooth


@lru_cache(None)
def lyric(shot):
    mask = Image.new("L", (W, 260))
    d = ImageDraw.Draw(mask)
    font = ImageFont.truetype("fonts/Chorus.ttf", 70)
    lines = LINES[0].splitlines() if shot == "S01" else [LINES[7].replace("\n", "")]
    for j, line in enumerate(lines):
        for k, ch in enumerate(line):
            x = 540 + (k - (len(line) - 1) / 2) * (74 if shot == "S01" else 78)
            y = 130 + (j - (len(lines) - 1) / 2) * 102
            d.text((x, y), ch, 255, font=font, anchor="mm", stroke_width=1)
    layer = Image.new("RGBA", mask.size, (16, 26, 66))
    layer.putalpha(
        mask.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(6))
    )
    layer.paste((255, 248, 217, 255), (0, 0, W, 260), mask)
    return bitmap(np.asarray(layer)), np.asarray(mask)


def gradient(y1, y2, *tones):
    return sk.GradientShader.MakeLinear([(0, y1), (0, y2)], list(map(color, tones)))


def box(c, x, y, w, h, r, tone, opacity=1):
    c.drawRoundRect(sk.Rect.MakeXYWH(x, y, w, h), r, r, ink(tone, opacity))


def texture(surface, seed):
    a = surface.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)
    h, w = a.shape[:2]
    rng = np.random.default_rng(seed)
    field = sum(
        k
        * cv.resize(
            rng.standard_normal((h // r, w // r), dtype="f"),
            (w, h),
            interpolation=cv.INTER_CUBIC,
        )
        for k, r in [(6, 27), (4, 7), (3, 2), (3, 1)]
    )
    a[..., :3] = np.clip(a[..., :3] + field[..., None], 0, 255)
    return bitmap(a)


@lru_cache(None)
def bridge():
    s = sk.Surface(W, H)
    c = s.getCanvas()
    c.clear(sk.ColorTRANSPARENT)
    rng = Random(231)
    u = rng.uniform
    # Rosewood rails, brass collars, then the arch and lamplit water.
    for x in range(0, 1150, 93):
        y = 1028 + 0.00021 * (x - 540) ** 2
        box(c, x - 10, y, 20, 278, 6, "633756")
        box(c, x - 8, y, 5, 270, 2, "fe9986", 0.63)
    for y in [1030, 1170]:
        rail = sk.Path().moveTo(-20, y + 65).quadTo(540, y - 65, 1100, y + 65)
        for dy, width, tone in [
            (12, 35, "542e54"),
            (0, 31, "b05162"),
            (-9, 8, "ffbe8e"),
        ]:
            c.save()
            c.translate(0, dy)
            c.drawPath(rail, ink(tone, 1, width))
            c.restore()
    for x in [59, 1021]:
        box(c, x - 30, 994, 60, 292, 9, "65314f")
        box(c, x - 24, 994, 38, 289, 6, "c95c60")
        for y in [1010, 1032, 1198]:
            box(c, x - 34, y, 68, 11, 4, "ffb676")
        oval(c, x, 970, 37, 35, "ffb070")
    box(c, 0, 1310, W, 610, 0, gradient(1310, 1920, "c5849d", "534774", "203053"))
    for _ in range(530):
        x, y = u(0, W), u(1430, H)
        oval(
            c,
            x,
            y,
            u(4, 64),
            u(0.7, 3.8),
            rng.choice(["feb7a8", "8a92c9", "473060"]),
            u(0.12, 0.42),
        )
    for y, r, tone in [
        (1507, 291, "31264b"),
        (1484, 277, "703455"),
        (1462, 266, "ed896f"),
        (1460, 250, gradient(1210, 1560, "f0a27d", "965778", "442d5a")),
    ]:
        oval(c, 540, y, 1280, r, tone)
    for x in range(-120, 1230, 78):
        offset = x - 540
        y = 1210 + offset**2 * 0.00008
        c.drawLine(x, y, x + offset * 0.32, 1437 + y - 1210, ink("6e3d60", 0.48, 3))
        c.drawLine(
            x + 4, y, x + offset * 0.32 + 4, 1437 + y - 1210, ink("ffd49d", 0.32, 2)
        )
    for dy in [0, 5, 11]:
        c.drawPath(
            sk.Path().moveTo(-10, 1475 + dy).quadTo(540, 1405 + dy, 1090, 1475 + dy),
            ink("fca378", 0.74 if dy == 0 else 0.19, 4),
        )
    return texture(s, 456)


def lantern(c, x, y, size, angle, k):
    c.save()
    c.translate(x, y)
    c.scale(size, size)
    c.rotate(angle)
    c.drawLine(0, 0, 0, 39, ink("e1996c", 1, 3))
    glow(c, 0, 100, 154, 168, "ff9346", 0.64 * k)
    for j in range(-2, 3):
        c.drawLine(j * 3, 158, j * 5, 199 - abs(j) * 3, ink("ff9250", 0.94, 4))
    box(c, -25, 30, 50, 136, 9, "aa4c51")
    box(c, -49, 39, 98, 116, 39, gradient(39, 155, "f76668", "ffcd82", "f97254"))
    for j in [-1, 1]:
        c.drawPath(
            sk.Path().moveTo(j * 18, 41).quadTo(j * 49, 94, j * 18, 153),
            ink("b9464d", 0.42, 3),
        )
    for v in [39, 155]:
        box(c, -26, v - 3, 52, 6, 3, "ffdc8c")
    glow(c, 0, 96, 79, 91, "fff386", k)
    star(c, 0, 96, 23, "fffbd9", 0.94)
    c.restore()


def bridge_lamps(c, i, fade):
    t = i / 30
    rng = Random(904)
    for d in (-1, 1):
        wire = sk.Path().moveTo(540 + d * 560, 280).quadTo(540 + d * 315, 559, 540, 581)
        c.drawPath(wire, ink("4a3356", 0.71 * fade, 5))
        c.drawPath(wire, ink("ffd898", 0.89 * fade, 2))
        for j in range(1, 13 if d == 1 else 12):
            u = j / 12
            x = 540 + d * ((1 - u) ** 2 * 560 + 630 * (1 - u) * u)
            y = (1 - u) ** 2 * 280 + 1118 * u * (1 - u) + 581 * u * u
            k = smooth(43 + j * 1.65, 50 + j * 1.65, i)
            v = (0.27 + 0.68 * k + 0.05 * sin(3 * t + j)) * fade
            glow(c, x, y, 53, 53, "ffb44d", v)
            glow(c, x, y, 23, 23, "fff186", v)
            oval(c, x, y, 7, 7, "fff4ac", v)
            if j in [2, 6]:
                lantern(c, x, y, 1 if j == 2 else 0.58, 5 * sin(2 * t + d + j), v)
            elif j % 2 == 0:
                star(c, x, y, 16, "ffffcc", v)
        glow(
            c,
            540 + d * 480,
            970,
            152,
            152,
            "ffb54d",
            fade * (0.78 + 0.1 * sin(t * 4 + d)),
        )
        glow(c, 540 + d * 480, 970, 54, 54, "fff6a0", fade)
        glow(c, 540 + d * 470, 1300, 283, 150, "ffbe63", 0.54 * fade)
        for j in range(60):
            y = rng.uniform(1690, 1920)
            x = 540 + d * rng.uniform(299, 510) + 16 * sin(y + 2 * t)
            oval(
                c,
                x,
                y,
                rng.uniform(6, 50),
                rng.uniform(1, 4),
                "ffd793",
                fade * (0.31 + 0.27 * sin(y + 3 * t)),
            )


def background(c, shot, i):
    c.drawImage(night(), 0, 0)
    if shot == "S01":
        garden(c, i)
        lights(c, i / 30)
    else:
        blend = smooth(0, 11, i)
        fade = smooth(133, 125, i)
        lights(c, (179 + i) / 30)
        c.drawImage(bridge(), 0, 0, paint=sk.Paint(Alphaf=blend))
        c.saveLayerAlpha(None, round(255 * blend * fade))
        bridge_lamps(c, i, 1)
        c.restore()


def finish(c, shot, i):
    if shot == "S01":
        foreground(c, i)
        alpha = 1
    else:
        alpha = smooth(133, 125, i)
        c.saveLayerAlpha(None, round(255 * alpha * (1 - 0.83 * smooth(81, 124, i))))
        c.translate(0, -95)
        heart(c, (179 + i) / 30)
        c.restore()
    c.drawImage(lyric(shot)[0], 0, 1443, paint=sk.Paint(Alphaf=alpha))


@lru_cache(None)
def path():
    # The path widens on the near bank. Preserve the underlying paper grain.
    s = sk.Surface(W, 650)
    c = s.getCanvas()
    c.clear(sk.ColorTRANSPARENT)
    c.translate(0, -920)
    rng = Random(31)
    u = rng.uniform
    lane = sk.Path().moveTo(567, 1012)
    lane.cubicTo(751, 1044, 432, 1083, 621, 1110).cubicTo(
        921, 1149, 881, 1241, 1310, 1484
    )
    lane.lineTo(-200, 1498).cubicTo(245, 1260, 123, 1165, 494, 1110)
    lane.cubicTo(351, 1073, 686, 1055, 530, 1012).close()
    c.save()
    c.clipPath(lane, doAntiAlias=True)
    box(
        c,
        0,
        1000,
        W,
        510,
        0,
        gradient(1010, 1480, "ffd7a3", "ffe5b6", "e0b3a5", "193257"),
        0.8,
    )
    for _ in range(510):
        x, y = u(0, W), u(1017, 1450)
        r = (y - 1000) / 450
        oval(
            c,
            x,
            y,
            u(2, 31) * r,
            u(0.7, 5) * r,
            rng.choice(["fff0c1", "ec956e", "8481a3"]),
            u(0.12, 0.49),
        )
    c.restore()
    for _ in range(1050):
        x = u(0, W)
        y = u(1010, 1440)
        if lane.contains(x, y) and rng.random() < 0.985:
            continue
        r = (y - 953) / 431
        hue = rng.choice(["286076", "79ba98", "477d82", "acd99b"])
        leaves(c, x, y, u(-32, 32) * r, -u(22, 76) * r, 11 * r, hue, u(0.4, 0.91))
        if rng.random() < 0.21:
            flower(
                c,
                x,
                y - 25 * r,
                u(7, 22) * r,
                rng.choice(["ffd393", "ffe8cc", "fa939b", "bca3ff"]),
                u(-30, 30),
            )
    a = texture(s, 542).toarray(colorType=sk.kRGBA_8888_ColorType)
    a[..., 3] = a[..., 3] * np.clip((1483 - 920 - np.arange(650)[:, None]) / 103, 0, 1)
    return bitmap(a)


def bouquet(c, rng, x, y, r):
    u = rng.uniform
    for _ in range(11):
        a = u(-1.3, 1.3)
        w = u(0.67, 1.15) * r
        leaves(
            c,
            x,
            y,
            w * sin(a),
            -w * cos(a),
            w * 0.28,
            rng.choice(["295a78", "3c8790", "55a293", "86bb98", "286276"]),
            0.94,
        )
    for _ in range(4):
        dx, dy = u(-0.7, 0.7) * r, u(-0.98, -0.3) * r
        flower(
            c,
            x + dx,
            y + dy,
            u(0.11, 0.23) * r,
            rng.choice(["ffa8aa", "ffcd82", "ffeecc", "c2aafa", "ffdeee"]),
            u(-50, 50),
        )


@lru_cache(None)
def thicket():
    # Tall flowering spray, rooted off screen at lower right.
    s = sk.Surface(570, 670)
    c = s.getCanvas()
    c.clear(sk.ColorTRANSPARENT)
    rng = Random(89)
    c.translate(-580, -620)
    for j in range(5):
        for k in range(6):
            x = 756 + 76 * k + rng.uniform(-15, 15)
            y = 832 + j * 78 + rng.uniform(-13, 13)
            oval(c, x, y, 83, 90, ["447988", "407887", "337783", "275e71", "315971"][j])
            bouquet(c, rng, x, y + 34, rng.uniform(98, 136))
    for j in range(10):
        bouquet(c, rng, 748 + j * 41, rng.uniform(1189, 1259), rng.uniform(78, 116))
    return texture(s, 70)


@lru_cache(None)
def blossom_border():
    s = sk.Surface(W, H)
    c = s.getCanvas()
    c.clear(sk.ColorTRANSPARENT)
    rng = Random(125)
    u = rng.uniform
    # Blossoms fringe the sky. Leave the bright band and crescent open.
    for side in [0, 1]:
        c.save()
        if side:
            c.translate(W, 0)
            c.scale(-1, 1)
        for _ in range(86):
            x = u(-80, 378 if side else 261)
            y = u(-86, 363 * (1 - x / 360) ** 3)
            r = u(25, 82)
            oval(
                c,
                x,
                y,
                r,
                r * 0.75,
                rng.choice(["412d60", "613766", "9d5577", "d5758c"]),
                u(0.28, 0.65),
            )
        for _ in range(420):
            x = u(-30, 347 if side else 260)
            y = u(-60, 315 * (1 - x / 360) ** 3 + 76)
            r = u(4, 24)
            tone = rng.choice(["ed8d9f", "ffafa8", "bc628a", "f59ca7", "ffd9bd"])
            if rng.random() < 0.14:
                flower(c, x, y, r, tone, u(-30, 30))
            else:
                oval(c, x, y, 0.84 * r, 0.56 * r, tone, u(0.28, 0.79))
        for j in range(9):
            bouquet(
                c,
                rng,
                u(-54, 15) if not side else u(-25, 38),
                u(1276 if not side else 1175, 1430),
                u(93, 169),
            )
        c.restore()
    return texture(s, 89)


def garden(c, i):
    c.drawImage(path(), 0, 920)
    glow(c, 546, 1028, 218, 101, "ffdc99", 0.5)
    rng = Random(62)
    for j in range(26):
        u = rng.random()
        t = i / 30
        x = rng.uniform(0, 1080) + 61 * sin(t * 0.71 + j)
        y = (rng.uniform(0, 1900) + (49 + u * 52) * t) % 1900 - 40
        c.save()
        c.translate(x, y)
        c.rotate(120 * sin(t + j))
        oval(
            c, 0, 0, (3 + 7 * u), 1 + 4 * abs(sin(t * 2 + j)), "ffc7bf", 0.4 + 0.55 * u
        )
        c.restore()


def foreground(c, i):
    k = smooth(53, 110, i)
    c.save()
    c.translate(1150, 1310)
    c.rotate(14 * k + 1.3 * sin(i * 0.112) + 3 * sin(pi * k))
    c.translate(239 * k, 16 * k)
    c.scale(1 - 0.12 * k, 1)
    c.translate(-1150, -1310)
    c.drawImage(thicket(), 580, 620)
    c.restore()
    c.drawImage(blossom_border(), 0, 0)
    if i >= 244:
        t = smooth(285, 301, i)
        v = smooth(244, 272, i)
        x = 540 + (15 * sin(i * 0.22) - 3) * (1 - t)
        y = 1174 - 644 * t + 12 * cos(0.19 * i) * (1 - t)
        for j in range(1, 14):
            z = smooth(285, 301, i - j * 0.52)
            glow(
                c,
                x + sin(j * 0.45) * 9,
                1174 - 644 * z,
                21,
                21,
                "ffc660",
                0.4 * (1 - j / 14) * t,
            )
        r = v * (18 + 3 * sin(i * 0.36) + 14 * t)
        glow(c, x, y, r * 4, r * 4, "ffac41", 0.88)
        glow(c, x, y, r * 2, r * 2, "fff39c", 1)
        star(c, x, y, r, "fffdd7", 1)
