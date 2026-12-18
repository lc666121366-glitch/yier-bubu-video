"""S07 cutouts in the 800 x 864 coordinates of the repository's original side views."""

from functools import lru_cache

import cv2 as cv
import numpy as np

from rig_v2 import sheet


def sample(a, x, y):
    return cv.remap(a, x.astype("f"), y.astype("f"), cv.INTER_LINEAR)


def matte(a, points):
    mask = np.zeros(a.shape[:2], np.uint8)
    cv.fillPoly(mask, [np.int32(points)], 255, cv.LINE_AA)
    a[..., 3] = np.minimum(mask, a[..., 3])
    return a


@lru_cache(None)
def cut_head(b):
    a = sheet("bs" if b else "ys")
    line = (
        [(217, 541), (254, 546), (320, 553), (452, 554), (526, 547), (548, 541)]
        if b
        else [
            (225, 544),
            (242, 550),
            (213, 622),
            (260, 632),
            (320, 636),
            (316, 579),
            (372, 575),
            (448, 561),
            (482, 561),
            (566, 571),
        ]
    )
    a = matte(a[:640], [(0, 0), (0, line[0][1]), *line, (799, line[-1][1]), (799, 0)])
    if b:
        # The side reference has an open neck. Continue the chin with the
        # lower ink edge of the cheek, using the original pixels.
        y, x = np.mgrid[508:556, 230:566].astype("f")
        d = np.clip((x - 230) / 336, 0, 1)
        bottom = 541 - 6.5 * d + 14 * np.sin(np.pi * d)
        strip = sample(a, np.full_like(x, 230), 541 + y - bottom)
        patch = a[508:556, 230:566]
        patch[y >= bottom - 23] = strip[y >= bottom - 23]
        patch[y > bottom + 1, 3] = 0
    else:
        patch = a[560:636, 219:328]
        patch[patch[:, :, 0] > 150, 3] = 0
        patch[56:, 19:46, 3] = 0
        a[560:581, 328:543, 3][a[560:581, 328:543, 0] > 145] = 0
    return a


@lru_cache(None)
def outline(b):
    # Right-facing coordinates, relative to the neck.
    a = cut_head(b)
    rows = np.arange(60, 526)
    return 400 - (a[rows, :, 3] > 128).argmax(1), rows - 540


def head(b, blink, turn):
    a = cut_head(b).copy()
    # Slide the texture islands as a unit when the pair turn a little
    # towards camera. Do not rescale the silhouette, muzzle or blush.
    cx, cy = (204, 368) if b else (212, 363)
    if blink > 0:
        patch = a[cy - 38 : cy + 39, cx - 31 : cx + 32]
        y, x = np.mgrid[-38:39, -31:32].astype("f")
        # Sample a curved sliver of the original pupil at full closure.
        yy = (y + blink * (7 - 13 * (x / 22) ** 2)) / (1 - 0.84 * blink)
        patch[:] = sample(patch, 31 + x, 38 + np.clip(yy, -37, 37))
    # Only move the features, never the outer ink.
    old = a.copy()
    targets = np.zeros(a.shape[:2], np.uint8)
    for left, top, right, bottom in [
        (115 if b else 132, 377, 158, 410),
        (cx - 31, cy - 38, cx + 32, cy + 39),
        (217, 380, 358, 519),
    ]:
        tile = old[top:bottom, left:right].copy()
        if top == 380:
            mask = (
                tile[:, :, 1].astype(int) - tile[:, :, 2] > 28
                if b
                else tile[:, :, 1] < 233
            )
            if not b:
                mask = (tile[:, :, 0].astype(int) - tile[:, :, 1]) > 18
            mask[:, :4] = False
        else:
            mask = tile[:, :, 0] < 193
        if top == 380:
            mask[:32, :17] = False
        mask = cv.dilate(mask.astype("uint8"), np.ones((4, 4), np.uint8))
        yy, xx = np.nonzero(mask)
        targets[yy + top, xx + left] = 1
    yy, xx = np.nonzero(targets)
    a[yy, xx] = old[yy, 427 + xx % 45]
    a[yy, xx + turn] = old[yy, xx]
    return a


@lru_cache(None)
def trunk(b):
    a = sheet("bs" if b else "ys")
    # Replace the arm under its swinging layer using a neighbouring swatch.
    l, r = (350, 495) if b else (400, 545)
    a[580:720, l:r] = cv.resize(a[580:720, l - 60 : l - 5], (r - l, 140))
    if not b:
        a[610:629, 261:320] = a[610:629, 325:384]
    start = 553 if b else 629
    t = a.copy()
    # Seam allowance behind the scarf and the chin.
    for j in range(493, start):
        shift = round((start - j) * 0.22 + 25 * max(0, (560 - j) / 67) ** 2)
        t[j, :366] = a[start, np.arange(366) - shift]
        t[j, 366:] = a[max(j, 553 if b else 580), 366:]
    # Continue the intact front belly seam under the near hip by reflection.
    l, r = (282, 532) if b else (281, 549)
    y, x = np.mgrid[735:804, l:r].astype("f")
    if b:
        bottom = np.interp(
            x,
            [282, 300, 330, 358, 410, 460, 490, 517, 532],
            [745, 753, 762, 768, 774, 774, 770, 759, 750],
        )
        ref = 320
    else:
        bottom = np.interp(
            x,
            [281, 300, 330, 370, 422, 477, 515, 535, 549],
            [748, 762, 774, 782, 788, 787, 784, 777, 768],
        )
        ref = 342
    top_ink = np.flatnonzero(a[725:, ref, 0] < 140)[0] + 725
    strip = sample(a, np.full_like(x, ref), top_ink + y - bottom)
    strip[y > bottom + 12, 3] = 0
    patch = t[735:804, l:r]
    patch[y > bottom - 6] = strip[y > bottom - 6]
    t[804:, :, 3] = 0
    return t[493:805, 180:660]


@lru_cache(None)
def shoe(b):
    a = sheet("bs" if b else "ys")
    # Duplicate the unobstructed near foot for the far side. Continue the
    # two seams up to the hip with the edges just above the paw.
    l, r, base = (327, 512, 791) if b else (366, 550, 800)
    f = a[710:, l:r].copy()
    for i in range(base - 710):
        f[i] = f[base - 710]
    for i, row in enumerate(f):
        xs = np.flatnonzero(row[:, 0] < 140)
        if len(xs) == 0:
            row[:, 3] = 0
            continue
        row[: xs[0], 3] = 0
        row[xs[-1] + 1 :, 3] = 0
    if b:
        for j in range(125, 142):
            f[j, : round(np.interp(j, [125, 132, 137, 141], [15, 17, 20, 23])), 3] = 0
    else:
        for j in range(97, 133):
            if j < 114:
                f[j, :36] = f[96, :36]
                f[j, : 10 + round(3 * (j - 97) / 17), 3] = 0
            else:
                f[j, :36] = f[134, :36]
    y, _x = np.indices(f.shape[:2])
    f[..., 3] = np.minimum(f[..., 3], np.clip((y - 28) * 12, 0, 255))
    return f


@lru_cache(None)
def paw(b):
    # Straighten the two tilted sides of the U before attaching them to
    # the arm bones. The paw tip, cap, edge ink and coat are source texels.
    a = sheet("bs" if b else "ys")
    y0, c = (605, 423) if b else (628, 469)
    swatch = a[y0:715, c - 82 : c + 82].copy()
    for j, row in enumerate(swatch):
        ink = np.flatnonzero(row[:, 0] < 140)
        if not len(ink):
            row[:, 3] = 0
            continue
        row[: ink[0], 3] = 0
        row[ink[-1] + 1 :, 3] = 0
        row[:] = np.roll(row, 82 - round((ink[0] + ink[-1]) / 2), axis=0)
    return swatch


def sleeve(b, root, elbow, palm, width):
    """Inverse skinning along a quadratic through the three joint centres."""
    a = paw(b)
    start, mid, tip = map(np.array, (root, elbow, palm))
    x0, y0 = np.floor(np.min([start, mid, tip], axis=0) - width * 76).astype(int)
    x1, y1 = np.ceil(np.max([start, mid, tip], axis=0) + width * 76).astype(int)
    yy, xx = np.mgrid[y0:y1, x0:x1].astype("f")
    axis = tip - start
    bend = 4 * (mid - (tip + start) / 2)
    dx, dy = xx - float(start[0]), yy - float(start[1])
    ax, ay = map(float, axis)
    bx, by = map(float, bend)
    t = np.clip((dx * ax + dy * ay) / (ax * ax + ay * ay), 0, 1)
    for _ in range(6):
        x, y = dx - t * (ax + (1 - t) * bx), dy - t * (ay + (1 - t) * by)
        u, v = ax + (1 - 2 * t) * bx, ay + (1 - 2 * t) * by
        speed = np.hypot(u, v)
        t = np.clip(t + (x * u + y * v) / speed**2, 0, 1)
    x, y = dx - t * (ax + (1 - t) * bx), dy - t * (ay + (1 - t) * by)
    u, v = ax + (1 - 2 * t) * bx, ay + (1 - 2 * t) * by
    speed = np.hypot(u, v)
    across = (y * u - x * v) / speed
    along = (x * u + y * v) / speed
    seam = len(a) - 66
    sy = np.where(
        t <= 0,
        -along / width,
        np.where(
            t >= 1, along / width, -seam * np.minimum(1, np.minimum(t, 1 - t) * 5)
        ),
    )
    layer = sample(a, 82 + across / width, np.maximum(0, seam + sy))
    # Keep the shoulder open like the U in the original. The actual
    # shoulder seam fades into the coat inside the torso.
    fade = np.clip(1 + (along + 3) / (width * 10), 0, 1)
    layer[..., 3] = (layer[..., 3] * fade).astype("uint8")
    return layer, (int(x0), int(y0))
