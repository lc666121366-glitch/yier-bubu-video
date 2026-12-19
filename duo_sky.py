"""Pigment washes, floating star terraces and the shared rainbow cloud wipe."""

from functools import lru_cache
from math import cos, pi, sin
from random import Random

import cv2 as cv
import numpy as np
import skia as sk
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from lyrics import LINES
from s07_meadow import (
    H,
    W,
    bitmap,
    color,
    flower,
    glow,
    ink,
    lights,
    meadow,
    oval,
    paper,
    star,
)
from s07_pose import smooth

SPECTRUM = ["ff9aaa", "ffc586", "fff6a9", "a0ecc4", "8ce3fa", "a7aeff", "ddacff"]


@lru_cache(None)
def caption(shot):
    mask = Image.new("L", (W, 244))
    draw = ImageDraw.Draw(mask)
    font = ImageFont.truetype("fonts/Chorus.ttf", 70)
    for i, line in enumerate(LINES[shot - 1].splitlines()):
        for j, ch in enumerate(line):
            draw.text(
                (540 + (j - (len(line) - 1) / 2) * 74, 68 + 102 * i),
                ch,
                255,
                font=font,
                anchor="mm",
                stroke_width=1,
            )
    layer = Image.new("RGBA", mask.size, (16, 26, 66))
    layer.putalpha(
        mask.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(6))
    )
    layer.paste((255, 248, 217, 255), (0, 0, W, 244), mask)
    return bitmap(np.asarray(layer)), np.asarray(mask)


def grad(y0, y1, *tones):
    return sk.GradientShader.MakeLinear([(0, y0), (0, y1)], [color(t) for t in tones])


def grain(s, seed, fine=4, coarse=5):
    """Keep paint variation on the art itself, never animated camera noise."""
    a = s.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)
    h, w = a.shape[:2]
    rng = np.random.default_rng(seed)

    def noise(k):
        return cv.resize(
            rng.standard_normal((h // k, w // k), dtype="f"),
            (w, h),
            interpolation=cv.INTER_CUBIC,
        )

    fleck = fine * noise(1) + 2 * noise(4) + coarse * (0.5 * noise(14) + noise(42))
    a[:, :, :3] = np.clip(a[:, :, :3] + fleck[..., None], 0, 255)
    return bitmap(a)


def planet(c, x, y, r, tilt, tones, ring=False):
    c.save()
    c.translate(x, y)
    c.rotate(tilt)
    glow(c, 0, 0, r * 2.7, r * 2.7, tones[1], 0.29)

    def bands():
        for k, w, hue, a in [
            (1.96, 0.034, "ffebcf", 0.83),
            (1.81, 0.16, "ffe2a3", 0.9),
            (1.69, 0.048, "fff9da", 1),
            (1.52, 0.045, "ffc8c2", 0.74),
        ]:
            oval(c, 0, 0, r * k, r * k * 0.182, hue, a, r * w)

    if ring:
        bands()
    c.save()
    c.clipPath(sk.Path().addCircle(0, 0, r), doAntiAlias=True)
    oval(c, 0, 0, r, r, grad(-r, r, *tones))
    rng = Random(87)
    for i in range(24):
        dy = rng.uniform(-1, 0.9) * r
        path = sk.Path().moveTo(-r, dy).quadTo(0, dy + r * 0.32, r, dy)
        c.drawPath(
            path,
            ink(
                rng.choice(tones), rng.uniform(0.09, 0.26), rng.uniform(0.01, 0.12) * r
            ),
        )
    shade = sk.GradientShader.MakeRadial(
        (-0.28 * r, -0.5 * r),
        1.5 * r,
        [color("fffad9", 0.48), color("fffacd", 0), color("622976", 0.42)],
        [0, 0.54, 1],
    )
    oval(c, 0, 0, r, r, shade)
    oval(c, 0, 0, r, r, "fffacc", 0.76, r * 0.034)
    c.restore()
    if ring:
        c.clipRect(sk.Rect.MakeLTRB(-3 * r, 0, 3 * r, r))
        bands()
    c.restore()


def platform(c, x, y, flip):
    c.save()
    c.translate(x, y + 5)
    c.scale(flip, 1)
    glow(c, 0, 9, 355, 168, "ffe6a1", 0.64)
    pts = []
    for i in range(10):
        a = pi * (i / 5 + 0.5) + 0.19
        r = 264 if i % 2 == 0 else 143
        pts.append(np.array([r * cos(a), 0.48 * r * sin(a)]))
    path = sk.Path()
    for i, p in enumerate(pts):
        u = p * 0.87 + pts[i - 1] * 0.13
        v = p * 0.87 + pts[(i + 1) % 10] * 0.13
        (path.lineTo if i else path.moveTo)(*u)
        path.quadTo(*p, *v)
    path.close()
    for j in range(25, 0, -1):
        c.save()
        c.translate(0, j)
        c.drawPath(path, ink("d67975" if j > 21 else "ffa964" if j > 9 else "ffc470"))
        c.restore()
    c.drawPath(path, ink(grad(-105, 116, "ffdb7b", "fff2ab", "ffcb6e")))
    c.drawPath(path, ink("fff9d1", 1, 5))
    c.scale(0.935, 0.89)
    c.drawPath(path, ink("fffbe5", 0.83, 1.8))
    rng = Random(212)
    for a, b in [(-174, 0), (152, -39), (-122, 40), (92, 50), (-39, 91)]:
        for i in range(7):
            xx, yy = a + rng.uniform(-20, 20), b + rng.uniform(-10, 10)
            r = rng.uniform(1, 3)
            oval(c, xx, yy, r, r, "fffbe5", 0.83)
        star(c, a, b, 11, "fffef4", 1)
    for xx, yy in ((-173, -13), (160, -56)):
        for i in range(5):
            flower(
                c,
                xx + rng.uniform(-29, 27),
                yy + rng.uniform(-8, 7),
                rng.uniform(4, 11),
                rng.choice(["fffef8", "ff9890", "c7bfff"]),
                rng.uniform(-50, 50),
            )
    c.restore()


def rainbow(c):
    glow(c, 540, 799, 680, 600, "fff0bf", 0.4)
    for j, hue in enumerate(SPECTRUM):
        r = 660 - j * 26
        oval(c, 540, 965, r, r, hue, 0.23, 50)
        oval(c, 540, 965, r, r, hue, 0.68, 26)
    for r in [690, 472]:
        oval(c, 540, 965, r, r, "fff7d4", 0.63, 2)
    for i in range(33):
        a = pi * (1.22 + i * 0.017)
        x, y = 540 + 703 * cos(a), 965 + 703 * sin(a)
        if i % 4 == 0:
            star(c, x, y, 13, "fffbe2", 0.9)
        else:
            oval(c, x, y, 2, 2, "fffde1", 0.85)


def cloudbank(c, x, y, size, top, base, seed):
    """Build a scalloped bank with smaller, translucent tufts along its rim."""
    rng = Random(seed)
    c.save()
    c.translate(x, y)
    c.scale(size, size)
    for j in range(2):
        u = -350
        while u < 350:
            r = rng.uniform(48, 142) / (1 + 0.48 * j)
            v = 0.0011 * u * u + 70 * j + rng.uniform(-22, 22)
            h = r * 0.84
            oval(c, u, v, r + 2, h + 3, top, 0.64)
            oval(c, u, v, r, h, grad(v - h, v + 0.64 * h, top, base))
            oval(c, u, v, r * 0.81, h * 0.85, top, 0.12)
            u += r * 0.86
    c.restore()


@lru_cache(None)
def setting(shot):
    s = sk.Surface(W, H)
    c = s.getCanvas()
    c.drawImage(paper(), 0, 0)
    rng = Random(503)
    for i in range(2150):
        x = rng.uniform(0, W)
        y = rng.uniform(0, 825) if i < 980 else 734 - x * 0.64 + rng.gauss(0, 102)
        r = 0.28 + 2.2 * rng.random() ** 3
        if r > 2.16:
            glow(c, x, y, r * 6, r * 6, "fffbb1", 0.33)
        oval(c, x, y, r, r, "fff9da", rng.uniform(0.25, 0.97))
    meadow(c)
    if shot == 2:
        for y in (329, 398, 780):
            arc = sk.Path().moveTo(-10, y + 310).quadTo(655, y - 158, 1120, y - 211)
            c.drawPath(arc, ink("ffeecd", 0.28, 1.4))
        planet(c, 265, 321, 125, -21, ("ffdf98", "ff948d", "bf6eb1"), True)
        planet(c, 881, 180, 51, 19, ("a8f4ec", "7ccddd", "6e74bc"))
        planet(c, 88, 585, 25, 11, ("fde9d2", "ffcdac", "ec81a1"))
        platform(c, 292, 1240, 1)
        platform(c, 788, 1090, -1)
    else:
        c.save()
        c.clipRect(sk.Rect.MakeLTRB(0, 0, W, 1360))
        rainbow(c)
        planet(c, 539, 635, 46, -15, ("ffffd7", "ffedb9", "ffbca8"))
        for i, (x, y, z) in enumerate(
            [
                (7, 560, 0.83),
                (1060, 509, 0.9),
                (148, 795, 1.4),
                (860, 770, 1.33),
                (66, 1014, 1.1),
                (1050, 990, 1.1),
                (520, 1107, 1.73),
            ]
        ):
            cloudbank(
                c,
                x,
                y,
                z,
                "fff2de" if i % 2 else "ffe9ee",
                "c8a9d8" if i < 4 else "a2b3df",
                91 + i,
            )
        c.restore()
    return grain(s, 110 + shot, 2.4, 3.8)


@lru_cache(None)
def cloud_layer(cream):
    s = sk.Surface(W, 1200)
    c = s.getCanvas()
    c.clear(sk.ColorTRANSPARENT)
    top = "fff9e9" if cream else "fff0e4"
    base = "f2c5bd" if cream else "bba9da"
    c.drawRect(
        sk.Rect.MakeXYWH(0, 260, W, 940),
        ink(grad(260, 544, base, "7b8abf", "354674", "25355b")),
    )
    for i, x in enumerate((55, 522, 1031)):
        cloudbank(c, x, 210 if i != 1 else 260, 1.17, top, base, 13 + i)
    c.drawRect(
        sk.Rect.MakeXYWH(0, 277, W, 923),
        ink(
            sk.GradientShader.MakeLinear(
                [(0, 277), (0, 517)],
                [color(base, 0), color("5d69a0", 0.98), color("25355b")],
            )
        ),
    )
    if not cream:
        glow(c, 540, 287, 760, 102, "ffedc7", 0.88)
        for i, hue in enumerate(SPECTRUM):
            line = (
                sk.Path()
                .moveTo(-15, 268 + i * 7)
                .quadTo(461, 371 + i * 7, 1100, 265 + i * 7)
            )
            c.drawPath(line, ink(hue, 0.55, 7))
    else:
        for x, y, r in [(119, 238, 104), (500, 207, 133), (919, 260, 116)]:
            a = np.linspace(0, pi * 2.46, 110)
            rad = r * np.linspace(1, 0.09, len(a))
            curl = sk.Path()
            for j, (t, d) in enumerate(zip(a, rad)):
                (curl.lineTo if j else curl.moveTo)(
                    x + d * cos(t), y + 0.79 * d * sin(t)
                )
            c.drawPath(curl, ink("fffef5", 0.86, 11))
    return grain(s, 867 + cream, 3, 5)


def bank(c, cream, y):
    # The cloud moves past a fixed foreground of wildflowers. Feather into
    # the grass above the text so that neither a bitmap edge nor drifting
    # flowers cross the lettering.
    bounds = sk.Rect.MakeLTRB(0, y, W, 1530)
    if y >= 1530:
        return
    c.saveLayer(bounds, None)
    c.drawImage(cloud_layer(cream), 0, y)
    fade = ink(
        sk.GradientShader.MakeLinear(
            [(0, 1370), (0, 1500)], [color("ffffff"), color("ffffff", 0)]
        )
    )
    fade.setBlendMode(sk.BlendMode.kDstIn)
    c.drawRect(sk.Rect.MakeWH(W, H), fade)
    c.restore()


def spark(c, x, y, r, k):
    glow(c, x, y, 6 * r, 6 * r, "ffdd86", 0.46 * k)
    glow(c, x, y, 2 * r, 2 * r, "ffec9f", 0.78 * k)
    star(c, x, y, r, "fffdf1", k)


def backdrop(c, shot, f, poses):
    c.drawImage(setting(shot), 0, 0)
    t = f / 30
    lights(c, t if shot == 2 else t + 10.2)
    if shot == 2:
        x = 540 + 16 * sin(t * 1.6)
        y = 530 + 218 * smooth(0, 74, f) + 45 * sin(t * 1.8)
        k = smooth(249, 295, f)
        spark(c, x, y, 34 + 9 * cos(t * 4), 1 - k)
        for i in range(16):
            u = k ** (0.85 + 0.07 * (i % 4))
            spark(
                c,
                x + (-1) ** i * (154 + 38 * i) * u,
                y - u * (132 + 205 * sin(8 * i)),
                8 + (i % 4) * 4,
                sin(pi * k),
            )
        for x, y, r in [
            (70, 398, 23),
            (454, 248, 17),
            (854, 137, 12),
            (286, 1397, 11),
            (966, 1066, 15),
        ]:
            spark(c, x, y, r, 0.67 + 0.33 * sin(t * 3 + x))
    else:
        bank(c, False, 1010)
        for p in poses:
            u = (f - 70 - 6 * p.b) / 33
            if 0 <= u <= 1:
                x = 808 if p.b else 272
                k = sin(pi * u) ** 0.7
                for j, hue in enumerate(SPECTRUM):
                    r = 48 + u * 122 + 3 * j
                    oval(c, x, 1293, r, 0.26 * r, hue, k * 0.88, 3)
                for j in range(7):
                    a = j * pi / 6
                    spark(c, x + r * cos(a), 1293 - 135 * u * sin(a), 12, k)
        spark(c, 540, 635, 12, 0.66 + 0.31 * sin(3 * t))


def foreground(c, shot, f):
    if shot == 2 and f >= 296:
        bank(c, False, 1480 - 720 * smooth(295, 305, f))
    if shot == 3 and f >= 263:
        bank(c, True, 1070 - 310 * smooth(262, 284, f))
    c.drawImage(caption(shot)[0], 0, 1454)
