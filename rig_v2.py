"""Cutout rig. Source coordinates use the 864-high mattes in puppets.py."""

from math import sqrt
import numpy as np
import cv2 as cv
import skia as sk
from functools import lru_cache
from puppets import TEXTURES

sample = sk.SamplingOptions(sk.FilterMode.kLinear)


def bitmap(a):
    return sk.Image.fromarray(
        np.ascontiguousarray(a), colorType=sk.kRGBA_8888_ColorType, copy=True
    )


def sheet(key):
    b, _ = TEXTURES[key]
    a = np.zeros((864, 800, 4), np.uint8)
    x = 400 - b.shape[1] // 2
    a[:, x : x + b.shape[1]] = b
    return a


@lru_cache(None)
def head(key, eye, yaw):
    a = sheet(key)
    # Cut through the neck joint, retaining the original scarf and chin.
    contour = {
        "yf": [
            (180, 553),
            (200, 554),
            (216, 560),
            (290, 590),
            (333, 594),
            (335, 647),
            (462, 647),
            (461, 593),
            (535, 583),
            (584, 560),
            (603, 554),
        ],
        "yb": [(190, 549), (225, 555), (302, 580), (500, 582), (576, 555), (602, 549)],
        "bf": [
            (170, 559),
            (190, 562),
            (215, 567),
            (300, 572),
            (520, 572),
            (582, 567),
            (608, 562),
            (624, 559),
        ],
        "bb": [(160, 555), (180, 558), (209, 563), (583, 563), (616, 558), (639, 555)],
        "ys": [
            (212, 542),
            (232, 548),
            (219, 611),
            (242, 622),
            (250, 617),
            (262, 607),
            (271, 631),
            (312, 631),
            (324, 584),
            (540, 570),
            (554, 567),
            (565, 564),
            (567, 541),
        ],
        "bs": [(218, 538), (260, 542), (520, 542), (547, 540), (568, 535)],
    }[key]
    mask = np.zeros(a.shape[:2], np.uint8)
    cv.fillPoly(
        mask,
        [
            np.int32(
                [(0, 0), (0, contour[0][1]), *contour, (800, contour[-1][1]), (800, 0)]
            )
        ],
        255,
        cv.LINE_AA,
    )
    a[:, :, 3] = np.minimum(mask, a[:, :, 3])
    b, eyes = TEXTURES[key]
    if eye:
        for i, (x, y, rx, ry) in enumerate(eyes):
            x += 400 - b.shape[1] // 2
            if eye == 3 and i:
                continue
            patch = a[y - ry - 2 : y + ry + 3, x - rx - 2 : x + rx + 3]
            oc = patch.copy()
            if eye == 1:
                h = len(patch) // 2
                patch[:] = oc[0, 0]
                patch[h // 2 : h // 2 + h] = cv.resize(
                    oc, (patch.shape[1], h), interpolation=cv.INTER_AREA
                )
            else:
                # Curved sleepy lid sticker, with the original eye ink.
                ink = tuple(map(int, oc[ry, rx]))
                patch[:] = oc[0, 0]
                u = np.linspace(-1, 1, 50)
                xy = np.stack(
                    (
                        rx + 2 + u * (rx - 6),
                        ry + 5 + (1 - u**2) * (-11 if eye == 3 else 10),
                    ),
                    1,
                )
                cv.polylines(patch, [xy.astype("int32")], False, ink, 9, cv.LINE_AA)
    if yaw:
        # Carry the eye and mouth stickers with a slight three-quarter head turn.
        cut = a[299:418, 205:602].copy()
        a[299:418, 205:602] = a[299:418, 199:200]
        a[299:418, 205 + yaw : 602 + yaw] = cut
    return bitmap(a[:650])


@lru_cache(None)
def arm(who):
    # Isolate the U-shaped near paw. Reflect its lower arc to close the
    # hidden shoulder cap, which is exposed when the paw crosses the face.
    a = sheet(who + "s")
    x, y = (471, 631) if who == "y" else (424, 620)
    p = a[y:714, x - 78 : x + 78].copy()
    for row in p:
        ids = np.where(row[:, 0] < 140)[0]
        if len(ids):
            row[: ids[0], 3] = 0
            row[ids[-1] + 1 :, 3] = 0
            row[:] = np.roll(row, 78 - (ids[0] + ids[-1]) // 2, axis=0)
        else:
            row[:, 3] = 0
    p = np.concatenate([p[::-1], p])
    return bitmap(p), len(p) / 2


def edges(row):
    return np.where((row[:, 0] < 140) & (row[:, 3] > 0))[0]


@lru_cache(None)
def torso(key):
    a = sheet(key)
    side = key[1] == "s"
    if side:
        x1, x2 = (403, 542) if key == "ys" else (353, 496)
        a[580:720, x1:x2] = a[580:720, x1 - 42 : x1 - 41]
    b = np.zeros_like(a)
    start = dict(yf=606, yb=611, bf=633, bb=620, ys=631, bs=548)[key]
    # Keep the seam allowance under every free-moving joint. Sample the
    # dark outline and coat from intact rows above each covered section.
    for y in range(500, 810):
        row = a[min(740, max(y, start))]
        lo = edges(row[: (325 if side else 251)])[-1]
        hi = edges(row[(499 if side else 545) :])[0] + (499 if side else 545)
        if side and y >= 648 and y < 735:
            b[y] = row
            continue
        if y < 650 and key == "yf":
            row = row.copy()
            row[330:465] = row[310]
        if y >= 735:
            mid = 420 if side else 400
            bottom = 791 if side else 808
            if y >= bottom:
                break
            # Warp the lower seam of the source under the feet.
            z = (y - 735) / (bottom - 735)
            q = sqrt(1 - z * z)
            inner = sqrt(max(0, 1 - ((y - 735) / (bottom - 748)) ** 2))
            l = round(mid - (mid - lo + 13) * q)
            r = round(mid + (hi + 13 - mid) * q)
            li = round(mid - (mid - lo) * inner)
            ri = round(mid + (hi - mid) * inner)
            b[y, l:r] = row[lo - 5]
            b[y, li:ri] = row[li:ri] if y < 741 else row[310]
        else:
            b[y, lo : hi + 1] = row[lo : hi + 1]
            b[y, lo - 12 : lo] = row[lo - 5]
            b[y, hi + 1 : hi + 13] = row[hi + 5]
    if not side and key[1] == "b":
        b[666:760, 343:453] = a[666:760, 343:453]
    if key == "bs":
        b[735:754, 562:] = a[735:754, 562:]
    return bitmap(b[500:, 120:670])


@lru_cache(None)
def foot(key, j):
    a = sheet(key)
    if key[1] == "s":
        l, r, y = (374, 539, 795) if key == "ys" else (338, 503, 784)
        p = a[y:, l:r].copy()
        for i, row in enumerate(p):
            start = round(
                np.interp(i + y, [795, 818, 825, 842, 853], [0, 6, 6, 5, 7])
                if key == "ys"
                else np.interp(i + y, [784, 816, 831, 841, 852], [0, 10, 5, 6, 14])
            )
            row[:start, 3] = 0
            if i < 24:
                row[start : start + 12] = p[0, 6]
        p = np.concatenate([np.repeat(p[:1], y - 753, axis=0), p])
        x = 360 if j == 0 else 446
        scale = 0.81
    else:
        x1, x2 = [(165, 400), (400, 635)][j]
        p = a[753:, x1:x2].copy()
        if j:
            p = p[:, ::-1].copy()
        base = {"yf": 819, "bf": 814, "yb": 811, "bb": 808}[key] - 753
        ref = edges(p[base])[-1]
        for y, row in enumerate(p):
            if y < base:
                end = ref + round(8 * (1 - y / base))
                row[end - 13 : end + 1] = p[base, ref - 13 : ref + 1]
                row[end + 1 :, 3] = 0
                if y > base - 26:
                    row[ref - 30 : end - 13] = row[ref - 37]
            else:
                row[ref + 6 :, 3] = 0
        p = p[:, 28:201]
        if j:
            p = p[:, ::-1].copy()
        x = [284, 516][j]
        scale = 0.94
    # Keep all exposed shoe edges. Blend only the root into the belly.
    yy, xx = np.indices(p.shape[:2])
    p[
        (yy < 30) & (((xx - p.shape[1] / 2) / 87) ** 2 + ((yy - 30) / 30) ** 2 > 1), 3
    ] = 0
    return bitmap(p), x, scale


class Actor:
    def __init__(
        self,
        who,
        x,
        floor,
        h,
        view="f",
        lean=0,
        tilt=0,
        arms=(12, -12),
        legs=(0, 0),
        lift=(0, 0),
        blink=0,
        jump=0,
        squash=0,
        reach=(1, 1),
        nod=0,
        turn=1,
        yaw=0,
    ):
        self.yaw = yaw
        self.key = who + ("s" if view in "lr" else view)
        self.flip = view == "r"
        self.side = view in "lr"
        self.x, self.floor, self.h = x, floor, h
        (
            self.lean,
            self.tilt,
            self.arms,
            self.legs,
            self.lift,
            self.blink,
            self.jump,
            self.squash,
            self.reach,
            self.nod,
            self.turn,
        ) = (lean, tilt, arms, legs, lift, blink, jump, squash, reach, nod, turn)

    def draw(self, c, only=None):
        k = self.key
        sign = -1 if self.flip else 1
        c.save()
        c.translate(self.x, self.floor - self.jump)
        c.scale(
            self.h / 864 * self.turn * sign * (1 - 0.46 * self.squash),
            self.h / 864 * (1 + self.squash),
        )
        c.translate(0, -95)
        c.rotate(self.lean * sign)
        c.translate(-400, -769)

        def paw(j):
            p, half = arm(k[0])
            i = 1 - j if self.flip else j
            x = (
                418 - 235 * max(0, self.reach[i] - 1)
                if self.side
                else (229 if not j else 571)
            )
            if self.side and j == 0:
                x = 353
            if (
                not self.side
                and self.reach[i] > 1.31
                and abs(self.arms[i]) > 75
                and self.arms[i] * (1 - 2 * i) > 0
            ):
                x += (j * 2 - 1) * min(85, (abs(self.arms[i]) - 75) * 1.1)
            c.save()
            c.translate(x, 612 if self.side else 621)
            c.rotate(self.arms[i] * sign)
            c.scale(0.93 if self.side else 0.8, 1.14 * self.reach[i])
            c.drawImage(p, -78, 45 - half, sample)
            c.restore()

        if only == "left":
            paw(0)
            c.restore()
            return
        if only == "paw":
            paw(1)
            c.restore()
            return
        if self.side:
            paw(0)
        c.drawImage(torso(k), 120, 500, sample)
        for j in [0, 1]:
            p, x, s = foot(k, j)
            i = 1 - j if self.flip else j
            c.save()
            c.translate(x, 770 - self.lift[i])
            c.rotate(self.legs[i] * sign)
            c.scale(s, 1)
            c.drawImage(p, -p.width() / 2, -17, sample)
            c.restore()
        c.save()
        c.translate(400, 524 + self.nod)
        c.rotate(self.tilt * sign)
        c.drawImage(head(k, self.blink, self.yaw), -400, -524, sample)
        c.restore()
        if not self.side:
            paw(0)
        paw(1)
        c.restore()
