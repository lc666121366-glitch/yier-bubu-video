"""Soft wet-on-wet washes, deckled cloud banks and foreground wildflowers."""

from functools import lru_cache
from math import cos, pi, sin

import cv2 as cv
import numpy as np
from PIL import Image

W, H = 1080, 1920
# zenith, horizon, valley, paper, foliage
PALETTES = [
    ("89c9e6", "fff0cd", "b8d7b2", "fff0cb", "679e84"),
    ("b1abdf", "ffe5de", "dec2d4", "fff0dd", "a27caa"),
    ("80cfcf", "fff6c9", "a8d7b7", "fff0c1", "4b9d8b"),
    ("f7b19d", "ffeaba", "f4bf9e", "fff2d6", "bd775e"),
    ("f694ac", "ffe1ca", "f6b6bd", "ffefd3", "c55e7b"),
    ("46558f", "beaeda", "978ab9", "f6e2eb", "7568a6"),
    ("8e7cb4", "ffd7bf", "d8a4b9", "ffebd4", "9a699a"),
    ("f4a0a9", "fff0ba", "fac3a9", "ffe4cb", "c06476"),
]


def rgb(s):
    return np.array(list(bytes.fromhex(s)), np.float32)


@lru_cache(maxsize=3)
def paper(i):
    rng = np.random.default_rng(180 + i)
    sky, sun, hill, base, green = map(rgb, PALETTES[i])
    y, x = np.mgrid[:H, :W].astype("float32")

    def noise(px):
        return cv.resize(
            rng.standard_normal((H // px + 1, W // px + 1), dtype=np.float32),
            (W, H),
            interpolation=cv.INTER_CUBIC,
        )

    coarse = noise(186) * 0.6 + noise(79) * 0.33 + noise(27) * 0.18
    granule = noise(2) * 1.8 + noise(5) * 1.1 + noise(1) * 3.2
    delta = coarse * 10 + noise(12) * 2 + noise(3) * 0.95
    k = np.clip((y + delta * 3 + 90 * np.cos((x - 540) / 340)) / 1110, 0, 1)[:, :, None]
    paint = sky + k * (sun - sky)

    def wash(a, color):
        paint[:] += np.clip(a, 0, 1)[:, :, None] * (color - paint)

    # Pigment pools lightly on the margins of the cloud silhouettes.
    for cx, cy, r in [
        (36, 410, 178),
        (1040, 246, 153),
        (785, 573, 72),
        (160, 178, 51),
        (1057, 776, 161),
        (-20, 932, 230),
    ]:
        cx += rng.uniform(-60, 60)
        cy += rng.uniform(-100, 100)
        patch = np.zeros((H, W), np.uint8)
        for j in range(13):
            dx = rng.uniform(-1.5, 1.5)
            size = r * rng.uniform(0.25, 0.76) * (1 - 0.35 * abs(dx))
            cv.ellipse(
                patch,
                (int(cx + r * dx), int(cy + abs(dx) * 0.24 * r)),
                (int(size * 1.35), int(size)),
                0,
                0,
                360,
                255,
                -1,
            )
        cv.ellipse(
            patch, (int(cx), int(cy + 0.37 * r)), (int(r * 2), int(r * 0.28)), 0, 0, 360, 255, -1
        )
        fog = cv.resize(
            cv.GaussianBlur(cv.resize(patch, (270, 480)), (0, 0), 3.7), (W, H)
        ) / np.float32(255)
        mist = np.clip((fog - 0.32 + delta * 0.007) * 2.1, 0, 1)
        wash(
            (0.21 * fog + 0.27 * mist) * (1 + 0.12 * coarse),
            rgb("fff9ed") if i != 5 else rgb("aea1cd"),
        )
    # Layered translucent ground washes.
    for j in range(3):
        d = y - (1040 + j * 90) + np.sin(x / 250 + i + j * 2) * 58 + delta * (1.9 - j * 0.42)
        wash((d / 25 + 0.5).clip(0, 1) * (0.35 + j * 0.21), hill)
    wash(((y - 1230) / 380).clip(0, 1) * 0.86, base)
    ink = paint.copy()

    def leaf(cx, cy, dx, dy, width, c):
        a = np.linspace(0, 1, 18)
        length = max(1, np.hypot(dx, dy))
        side = np.sin(a * pi) ** 0.75 * width
        pts = []
        for b in [side * 1.27, -side[::-1] * 0.73]:
            t = a if b[8] > 0 else a[::-1]
            pts.extend(zip(cx + t * dx - dy / length * b, cy + t * dy + dx / length * b))
        cv.fillPoly(ink, [np.int32(pts)], c.tolist())

    def daisy(cx, cy, r, tone):
        a = rng.uniform(0, 3)
        for j in range(6):
            a += pi / 3
            leaf(cx, cy, r * cos(a), r * sin(a), r * 0.33, tone)
        cv.circle(ink, (int(cx), int(cy)), round(0.31 * r), (247, 177, 76), -1)

    for j in range(170):
        xx, yy = rng.uniform(0, W), rng.uniform(1170, 1410)
        if abs(xx - 540) < 410 and rng.random() < 0.66:
            continue
        color = rgb("fffdf1") if j % 3 else green * 0.61 + base * 0.39
        cv.ellipse(
            ink,
            (int(xx), int(yy)),
            (rng.integers(3, 14), rng.integers(2, 5)),
            rng.uniform(-32, 32),
            0,
            360,
            color.tolist(),
            -1,
        )
    for side in [0, 1]:
        for j in range(37):
            xx = rng.uniform(-65, 410)
            yy = 1950 + rng.uniform(-50, 90)
            if j < 9:
                xx, yy = rng.uniform(-35, 58), rng.uniform(1360, 1470)
            length = rng.uniform(88, 418) if j >= 9 else rng.uniform(80, 204)
            length *= 1 - 0.56 * max(0, xx / 410)
            xx = W - xx if side else xx
            dx = rng.uniform(-0.45, 0.56) * length
            tone = green + rng.uniform(0.03, 0.66) * (base - green)
            t = np.linspace(0, 1, 36)
            pts = np.stack((xx + dx * t**1.5, yy - t * length), axis=1)
            cv.polylines(
                ink, [pts.astype("int32")], False, tone.tolist(), max(3, int(length * 0.017))
            )
            for n in range(4):
                z = 1 if n % 2 else -1
                leaf(
                    *pts[6 + 6 * n],
                    z * length * 0.28 + dx * 0.21,
                    -length * rng.uniform(0.11, 0.38),
                    length * 0.075,
                    tone,
                )
            if j % 3:
                daisy(
                    *pts[-1],
                    rng.uniform(0.10, 0.19) * length,
                    rgb(["fffdf0", "ffd48b", "fffdf0", "ff9695"][j % 4]),
                )
    brush = cv.remap(
        ink, x + delta * 0.18, y + delta * 0.19, cv.INTER_LINEAR, borderMode=cv.BORDER_REFLECT
    )
    wash(0.78 + coarse * 0.10, brush)
    for j in range(450):
        xx, yy = rng.integers(W), rng.integers(H)
        r = rng.choice([1, 1, 2, 2, 3, 4, 6])
        color = paint[yy, xx] * 0.57 + rgb("fffae3") * 0.43
        cv.circle(paint, (int(xx), int(yy)), int(r), color.tolist(), -1)
    paint += (coarse * 5 + granule)[:, :, None]
    return Image.fromarray(paint.clip(0, 255).astype("uint8"))
