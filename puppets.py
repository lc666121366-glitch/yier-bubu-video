"""Inverse skinning on six original, checksum-pinned textures."""

from functools import lru_cache
from hashlib import sha256
from math import cos, exp, radians, sin
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image

cv.setNumThreads(1)
NAMES = ["yf", "ys", "yb", "bf", "bs", "bb"]
FILES = {}
for entry in Path("sources.sha256").read_text().splitlines():
    digest, name = entry.split()
    assert sha256(Path(name).read_bytes()).hexdigest() == digest, name
    FILES[NAMES[len(FILES)]] = name

# Landmarks in normalized reference sheet coordinates.
EYES = {
    "yf": [(599, 675, 55, 55), (1051, 677, 55, 55)],
    "ys": [(488, 707, 40, 57)],
    "bf": [(586, 808, 48, 48), (1008, 808, 48, 48)],
    "bs": [(315, 523, 24, 34)],
}


def ease(x):
    y = np.clip(x, 0, 1)
    return y * y * (3 - 2 * y)


def texture(key):
    rgb = cv.cvtColor(cv.imread(FILES[key]), cv.COLOR_BGR2RGB)
    # The longest external dark outline confines the matte. Retain all enclosed
    # white regions, including the dog's face, feet and tail.
    dark = (cv.cvtColor(rgb, cv.COLOR_RGB2GRAY) < 146).astype("uint8")
    shape = max(
        cv.findContours(dark, cv.RETR_EXTERNAL, cv.CHAIN_APPROX_SIMPLE)[0], key=cv.contourArea
    )
    x, y, w, h = cv.boundingRect(shape)
    assert h > len(rgb) * 0.75 and w > len(rgb) * 0.54
    mask = cv.drawContours(np.zeros_like(dark), [shape], 0, 255, -1)
    rgba = np.dstack((rgb, cv.GaussianBlur(mask, (5, 5), 0.85)))
    scale = 864 / h
    b = cv.resize(rgba[y : y + h, x : x + w], (round(w * scale), 864), interpolation=cv.INTER_AREA)
    ref = 1080 if key in ["bs", "bb"] else 1600
    k = len(rgb) / ref
    eyes = [
        (
            round((cx * k - x) * scale),
            round((cy * k - y) * scale),
            round(rx * k * scale),
            round(ry * k * scale),
        )
        for cx, cy, rx, ry in EYES.get(key, [])
    ]
    return b, eyes


TEXTURES = {k: texture(k) for k in NAMES}


@lru_cache(60)
def blink(key, level):
    img, eyes = TEXTURES[key]
    if level == 0 or not eyes:
        return img
    result = img.copy()
    for x, y, w, h in eyes:
        left, right = x - w - 4, x + w + 5
        src = img[y - h - 4 : y + h + 5, left:right]
        slim = cv.resize(
            src,
            (src.shape[1], max(5, round(len(src) * (1 - 0.89 * level / 10)))),
            interpolation=cv.INTER_AREA,
        )
        pad = (len(src) - len(slim)) // 2
        patch = result[y - h - 4 : y + h + 5, left:right]
        patch[:pad] = src[0]
        patch[pad : pad + len(slim)] = slim
        patch[pad + len(slim) :] = src[-1]
    return result


def paste(canvas, layer, x, y, alpha=1.0):
    if alpha <= 0:
        return
    a = layer.getchannel("A")
    if alpha < 0.999:
        a = a.point(lambda z: z * alpha)
    canvas.paste(layer, (round(x - layer.width / 2), round(y - layer.height / 2)), a)


@lru_cache(1)
def shade():
    y, x = np.mgrid[-52:52, -218:218]
    fall = np.exp(-((x / 123) ** 2 + (y / 19) ** 2) * 1.5)
    layer = Image.new("RGBA", (436, 104), (109, 54, 46))
    layer.putalpha(Image.fromarray((fall * 105).astype("uint8")))
    return layer


# Low-resolution deformation field, interpolated at full render resolution.
G = 5
V, U = (np.mgrid[:174, :168].astype("float32") + 0.5) * G


def actor(
    key,
    x,
    t,
    *,
    floor=1274,
    size=572,
    flip=False,
    lean=0,
    tilt=0,
    jump=0,
    squash=0,
    stride=0,
    swing=0,
    paw=0,
    turn=0,
    yaw=0,
    nod=0,
    blink_at=(),
):
    phase = t * 3.13 + (0 if key[0] == "y" else 1.03)
    eye = max([10 * exp(-(((t - a) / 0.063) ** 2)) for a in blink_at] + [0])
    tex = blink(key, round(eye))
    shadow = shade().resize((round(435 * size / 572 / (1 + jump / 380)), 98))
    ground = (shadow, x, floor - 1, 0.88 / (1 + jump / 87))
    # Root balances over the planted foot. Positive lean moves the head right.
    px, py = round(x - 420), round(floor - jump - 727)
    u, v = (U + px - x) / size, (V + py - floor + jump) / size
    angle = radians(lean + 1.05 * sin(phase * 0.81))
    u, v = (
        cos(angle) * u + sin(angle) * v,
        -sin(angle) * u * ease((-v - 0.02) / 0.23) + cos(angle) * v,
    )
    u *= (-1 if flip else 1) * (1 - 0.52 * squash + 0.11 * turn)
    v /= 1 - squash + 0.009 * sin(phase)
    # Feet leave the ground alternately. The supporting ankle stays planted.
    q = ease((v + 0.184) / 0.141)
    split = np.tanh((u + (0.056 if key[1] == "s" else 0)) * 25)
    u -= q * (0.039 * stride * split + jump * 0.00011 * split)
    v += q * (0.036 * np.maximum(0, split * stride) + jump * 0.000075)
    # Chest, shoulder and neck have different weights.
    shoulder = ease((-v - 0.195) / 0.228)
    neck = radians(tilt + 1.38 * sin(phase * 1.07 - 0.43)) * (-1 if flip else 1) * shoulder
    du, dv = u, v + 0.352
    u = np.cos(neck) * du + np.sin(neck) * dv
    v = -np.sin(neck) * du + np.cos(neck) * dv - 0.352 - shoulder * nod / size
    # Delayed ear response to impact, head tilt and breeze.
    ear = ease((-v - 0.786) / 0.18)
    v += ear * (0.009 * np.sin(phase * 2 + u * 5) + 0.013 * swing * u)
    u += ear * (0.006 * sin(phase - 0.9) - 0.009 * stride)
    if key[1] == "f" and yaw:
        # Keep outline fixed and carry facial landmarks into a quarter turn.
        u -= yaw * 0.105 * ease((0.397 - np.abs(u)) / 0.201) * np.exp(-(((v + 0.54) / 0.247) ** 4))
    if key[1] == "s":
        arm_x = 0.081 if key == "ys" else 0.026
        weight = np.exp(-(((u - arm_x) / 0.122) ** 4) - ((v + 0.217) / 0.115) ** 4)
        u -= weight * (0.037 * swing + 0.029 * paw)
        v += weight * (0.014 * abs(swing) + 0.032 * paw)
        v -= (
            ease((u - 0.189) / 0.084)
            * np.exp(-(((v + 0.191) / 0.085) ** 2))
            * 0.018
            * sin(phase * 2)
        )
    else:
        arm = ease((np.abs(u) - 0.162) / 0.086) * np.exp(-(((v + 0.211) / 0.103) ** 4))
        action = swing * np.sign(u) + paw
        u -= arm * np.sign(u) * (0.021 * action + 0.007)
        v += arm * (0.032 * action + 0.009)
        if key[1] == "b":
            u -= (
                0.016 * sin(phase * 1.67) * np.exp(-((u / 0.093) ** 2) - ((v + 0.179) / 0.071) ** 2)
            )
    # Single resampling from the texture after composing all joint transforms.
    uv = np.dstack((tex.shape[1] * 0.5 + u * 864, (v + 1) * 864))
    mapping = cv.resize(uv, (840, 870), interpolation=cv.INTER_CUBIC)
    layer = cv.remap(tex, mapping, None, cv.INTER_LINEAR, borderMode=cv.BORDER_CONSTANT)
    img = Image.fromarray(layer)
    return img, px, py, ground


def couple(canvas, left, right):
    layers = [actor(**pose) for pose in (left, right)]
    # A unilateral contact constraint keeps both profiles readable. Measure
    # their silhouettes in a horizontal band around the snout, in screen space.
    shift = 0
    if left["key"] == "ys" and right["key"] == "bs" and right["x"] - left["x"] < 470:
        edges = []
        for j, (img, x, y, _) in enumerate(layers):
            alpha = np.asarray(img.getchannel("A"))[910 - y : 1040 - y] > 120
            if j:
                edge = x + np.argmax(alpha, axis=1)
            else:
                edge = x + img.width - 1 - np.argmax(alpha[:, ::-1], axis=1)
            edges.append(edge)
        gap = int((edges[1] - edges[0]).min())
        shift = max(0, round((-gap - 7) / 2))
    for j, (_, _, _, (shadow, x, y, opacity)) in enumerate(layers):
        paste(canvas, shadow, x + (2 * j - 1) * shift, y, opacity)
    for j in (1, 0):
        img, x, y, _ = layers[j]
        canvas.paste(img, (x + (2 * j - 1) * shift, y), img)
