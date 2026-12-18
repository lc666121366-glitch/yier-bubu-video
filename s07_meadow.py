"""Watercolour washes, wildflowers and night lights for the S07 long take."""

from functools import lru_cache
from math import cos, pi, sin
from random import Random

import cv2 as cv
import numpy as np
import skia as sk
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from lyrics import LINES

W, H = 1080, 1920
TAU = 2 * pi
cv.setNumThreads(1)


def color(code, alpha=1):
    return int(code, 16) | (round(255 * min(1, max(0, alpha))) << 24)


def ink(c, a=1, w=0):
    p = sk.Paint(AntiAlias=True)
    if isinstance(c, str):
        p.setColor(color(c, a))
    else:
        p.setShader(c)
        p.setAlphaf(a)
    if w:
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeWidth(w)
        p.setStrokeCap(sk.Paint.kRound_Cap)
        p.setStrokeJoin(sk.Paint.kRound_Join)
    return p


def oval(canvas, x, y, rx, ry, c, a=1, w=0):
    canvas.drawOval(sk.Rect.MakeXYWH(x - rx, y - ry, 2 * rx, 2 * ry), ink(c, a, w))


def glow(canvas, x, y, rx, ry, c, a):
    canvas.save()
    canvas.translate(x, y)
    canvas.scale(rx, ry)
    shader = sk.GradientShader.MakeRadial(
        (0, 0), 1, [color(c, k) for k in (1, 0.52, 0.12, 0)], [0, 0.28, 0.61, 1]
    )
    oval(canvas, 0, 0, 1, 1, shader, a)
    canvas.restore()


def star(canvas, x, y, r, c, a):
    canvas.save()
    canvas.translate(x, y)
    canvas.scale(r * 0.73, r)
    path = sk.Path().moveTo(0, -1)
    for px, py in [(1, 0), (0, 1), (-1, 0), (0, -1)]:
        path.quadTo(0, 0, px, py)
    canvas.drawPath(path, ink(c, a))
    canvas.restore()


def bitmap(data):
    return sk.Image.fromarray(np.ascontiguousarray(data), colorType=sk.kRGBA_8888_ColorType)


def paper():
    rng = np.random.default_rng(705)
    yy, xx = np.mgrid[:H, :W].astype("f")

    def wash(size):
        return cv.resize(
            rng.standard_normal((H // size + 1, W // size + 1), dtype="f"),
            (W, H),
            interpolation=cv.INTER_CUBIC,
        )

    def mix(field, tone):
        weight = np.clip(field, 0, 1)[..., None]
        paint[:] += (np.float32(list(bytes.fromhex(tone))) - paint) * weight

    fleck = wash(5) * 0.11 + wash(2) * 0.08
    medium = wash(33) * 0.29 + wash(13) * 0.17 + fleck
    fog = wash(168) * 0.51 + wash(85) * 0.31 + medium
    stops = [0, 325, 595, 810, 950, 1140, 1400, 1920]
    tones = ["192057", "293f87", "557ec1", "c792bf", "ffceaa", "abe4cb", "648f98", "1f2651"]
    colors = np.array([list(bytes.fromhex(s)) for s in tones])
    height = yy + 34 * fog + 62 * np.cos((xx - 490) / 360)
    paint = np.stack([np.interp(height, stops, col) for col in colors.T], -1).astype("f")
    # Galactic dust and broken brush edges.
    spine = yy + xx * 0.64 - 734 + 80 * fog
    mix(np.exp(-((spine / 195) ** 2)) * (0.35 + 0.29 * fog), "80cdea")
    mix(np.exp(-(((spine + 84) / 93) ** 2)) * (0.24 + 0.27 * medium), "e3c2ff")
    mix(np.exp(-(((spine - 74) / 68) ** 2)) * (0.25 + 0.35 * fog), "a1fff1")
    for offset, level, hue, opacity in [
        (0, 668, "ccb9ea", 0.44),
        (1, 740, "ffcfdb", 0.6),
        (3, 808, "ffe5cf", 0.76),
    ]:
        edge = level + np.cos(xx / 190 + offset) * 49 - 100 * ((xx - 570) / 510) ** 2
        ridge = np.maximum(0, np.cos(xx / 48 + offset + fog * 0.35)) ** 0.45 * 45
        d = yy - edge + ridge - 22 * fog
        mix(np.clip(d / 16, 0, 1) * np.exp(-abs(d) / 100) * opacity, hue)
    for j, (base, hue) in enumerate(
        [
            (949, "987db3"),
            (997, "736fa3"),
            (1041, "536997"),
            (1090, "397489"),
            (1149, "529996"),
            (1217, "80b9a2"),
        ]
    ):
        d = yy - base + np.sin(xx / 197 + j * 2) * 41 + medium * 14 + fog * 9
        mix((d / 8 + 0.4).clip(0, 1) * (0.71 + 0.1 * medium), hue)
    mix((yy - 1230 + 52 * fog) / 320, "295877")
    mix((yy - 1380 + 55 * medium) / 350, "1d3056")
    mix(
        np.exp(-(((xx - 536) / 430) ** 2) - ((yy - 1318) / 122) ** 2) * (0.71 + 0.15 * medium),
        "a3d8ac",
    )
    paint += (fog * 7 + medium * 8 + wash(1) * 3.3)[..., None]
    return bitmap(cv.cvtColor(paint.clip(0, 255).astype("uint8"), cv.COLOR_RGB2RGBA))


def flower(c, x, y, r, tone, lean=0):
    c.save()
    c.translate(x, y)
    c.rotate(lean)
    c.scale(r, r * 0.84)
    for i in range(7):
        c.rotate(360 / 7)
        oval(c, 0, -0.62, 0.249, 0.52, tone, 0.91)
        oval(c, 0.05, -0.48, 0.082, 0.32, "fff3c9", 0.42)
    oval(c, 0, 0, 0.36, 0.34, "f9ac54")
    oval(c, -0.06, -0.1, 0.24, 0.21, "ffec8b")
    c.restore()


def leaves(c, x, y, dx, dy, w, hue, opacity):
    path = sk.Path().moveTo(x, y)
    path.quadTo(x + dx * 0.38 - w, y + dy * 0.66, x + dx, y + dy)
    path.quadTo(x + dx * 0.6 + w, y + dy * 0.58, x, y)
    c.drawPath(path, ink(hue, opacity))


def meadow(c):
    rng = Random(87)
    U = rng.uniform
    for _ in range(4100):
        y = U(1110, 1920)
        x = U(-12, W + 12)
        edge = abs(x - 540) / 540
        size = (y - 1000) / 920
        if y > 1415 and edge < 0.77 and y < 1750 and rng.random() < 0.9:
            continue
        r = U(0.3, 1.6) * size
        hue = rng.choice(["325d80", "317877", "46878d", "8cc5a9", "accda2", "183f63"])
        if y > 1420:
            hue = rng.choice(["25466a", "102548", "267076", "426690", "185262"])
        leaves(c, x, y, r * U(-42, 42), -r * U(16, 108), r * U(3, 14), hue, U(0.24, 0.84))
        if rng.random() < 0.13:
            oval(
                c,
                x,
                y,
                r * U(2, 7),
                r * 3,
                rng.choice(["fff0af", "acd8ed", "ffe0dd"]),
                U(0.31, 0.9),
            )
    for _ in range(390):
        x, y = U(-20, 1100), U(1130, 1960)
        if abs(x - 540) < 446 and 1410 < y < 1820:
            continue
        r = ((y - 1010) / 920) ** 1.39 * U(6, 29)
        dx, dy = U(-2, 2) * r, -U(2, 7) * r
        c.drawPath(
            sk.Path().moveTo(x, y).quadTo(x, y + dy * 0.62, x + dx, y + dy),
            ink("78b1a0", 0.75, 0.21 * r),
        )
        leaves(c, x, y, dx + r * 2, dy * 0.6, 0.68 * r, "63a594", 0.86)
        flower(
            c,
            x + dx,
            y + dy,
            r,
            rng.choice(["fef4d4", "feaea9", "bfaaff", "ffdae0", "ffda8b"]),
            U(-40, 40),
        )


@lru_cache(None)
def night():
    s = sk.Surface(W, H)
    c = s.getCanvas()
    c.drawImage(paper(), 0, 0)
    rng = Random(503)
    U = rng.uniform
    for i in range(2150):
        x = U(0, W)
        y = U(0, 825) if i < 980 else 734 - x * 0.64 + rng.gauss(0, 102)
        r = 0.28 + 2.2 * rng.random() ** 3
        if r > 2.16:
            glow(c, x, y, r * 6, r * 6, "fffbb1", 0.33)
        oval(c, x, y, r, r, "fff9da", U(0.25, 0.97))
    glow(c, 239, 306, 262, 262, "ffcf83", 0.28)
    glow(c, 239, 306, 135, 135, "ffeeb6", 0.59)
    moon = sk.Op(
        sk.Path().addCircle(239, 306, 74),
        sk.Path().addCircle(266, 281, 70),
        sk.PathOp.kDifference_PathOp,
    )
    c.drawPath(moon, ink("fff4ba"))
    c.drawPath(moon, ink("fffce3", 0.9, 3))
    meadow(c)
    return s.makeImageSnapshot()


def lights(c, t):
    rng = Random(786)
    U = rng.uniform
    for j in range(50):
        x, y = U(0, 1080), U(23, 773)
        if (x - 239) ** 2 + (y - 306) ** 2 < 110**2:
            continue
        k = 0.62 + 0.36 * sin(t * U(1.7, 4.2) + U(0, TAU))
        r = U(6, 22) * k
        glow(c, x, y, r * 2, r * 2, "fff6a1", k * 0.42)
        star(c, x, y, r, "fff9cc", k)
    u = (t - 0.6) / 1.45
    if 0 < u < 1:
        x, y = 1160 - 866 * u, 90 + 401 * u
        a = sin(pi * u) ** 2
        grad = sk.GradientShader.MakeLinear(
            [(x, y), (x + 289, y - 134)], [color("fffdd6"), color("fbeac7", 0)]
        )
        c.drawLine(x, y, x + 289, y - 134, ink(grad, a, 3))
        star(c, x, y, 15, "fffed0", a)
        glow(c, x, y, 39, 39, "ffdd86", a * 0.8)
    for j in range(72):
        x = U(0, 1080) + 25 * cos(U(0, TAU) + t)
        y = U(860, 1510) + 36 * sin(U(0, TAU) + t * 0.85)
        k = 0.58 + 0.4 * cos(t * U(1.6, 3) + U(0, TAU))
        r = U(2, 6)
        glow(c, x, y, r * 6, r * 6, "fff073", k * 0.73)
        oval(c, x, y, r * k, r * k, "fffca0", k)


@lru_cache(None)
def caption():
    mask = Image.new("L", (W, 174))
    draw = ImageDraw.Draw(mask)
    font = ImageFont.truetype("fonts/Chorus.ttf", 70)
    for i, ch in enumerate(LINES[6].replace("\n", "")):
        draw.text(
            (540 + (i - 5) * 78 + (-9 if i < 4 else 9), 83),
            ch,
            255,
            font=font,
            anchor="mm",
            stroke_width=1,
        )
    layer = Image.new("RGBA", mask.size, (16, 26, 66))
    layer.putalpha(mask.filter(ImageFilter.MaxFilter(11)).filter(ImageFilter.GaussianBlur(6)))
    layer.paste((255, 248, 217, 255), (0, 0, W, 174), mask)
    return bitmap(np.asarray(layer))
