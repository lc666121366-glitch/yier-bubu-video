"""Render S07 from the supplied sheets and stream-copy the locked vocal."""

import subprocess as sp
from math import sin
from pathlib import Path

import cv2 as cv
import numpy as np
import skia as sk

from s07 import heart
from s07_blocking import joints, pair, smooth
from s07_layers import head, shoe, sleeve, trunk
from s07_meadow import H, W, bitmap, caption, glow, lights, night, oval
from s07_pose import DURATION, FPS

TARGET = Path("output/S07-rig.mp4")
SOURCE = Path("output/S07-vocal.mp4")
FILTER = sk.SamplingOptions(sk.CubicResampler.Mitchell())


def put(c, layer, x, y, angle=0, sx=1, sy=1, anchor=(0, 0), shadow=0, dark=0):
    c.save()
    c.translate(float(x), float(y))
    c.rotate(float(angle))
    c.scale(float(sx), float(sy))
    c.translate(-float(anchor[0]), -float(anchor[1]))
    if dark:
        layer = layer.copy()
        layer[:, :, :3] = (layer[:, :, :3] * (1 - dark)).astype("uint8")
    paint = sk.Paint(AntiAlias=True)
    if shadow:
        paint.setImageFilter(
            sk.ImageFilters.DropShadow(0, 6, 6, 6, sk.ColorSetARGB(shadow, 51, 24, 49))
        )
    c.drawImage(bitmap(layer), 0, 0, FILTER, paint)
    c.restore()


def ground(c, p):
    x, y, s = p.x, p.y, p.s
    mid = sum(f.y * (1 - smooth(0, 20, f.lift)) for f in p.feet) / sum(
        1 - smooth(0, 20, f.lift) for f in p.feet
    )
    y = 0.4 * y + 0.6 * mid
    glow(c, x, y - 4, 328 * s, 74 * s, "17233c", 0.83)
    glow(c, x - 49 * s, y, 254 * s, 43 * s, "281b3a", 0.78)
    for f in p.feet:
        k = 1 - smooth(0, 39, f.lift)
        glow(c, f.x, f.y + 2, 164 * s, (54 - 21 * k) * s, "151229", 0.34 + 0.66 * k**4)
        glow(c, f.x, f.y, 123 * s, 21 * s, "171228", 0.92 * k)
        oval(c, f.x, f.y, 65 * s, 7 * s, "151027", 0.66 * k**4)


def leg(c, p, near):
    f = p.feet[near]
    s = f.s
    # Keep the bottom of the original paw attached to the floor marker.
    cut = shoe(p.b)
    # Skin the top of the shin towards its hip while leaving the sole
    # rigid. Counter-rotate at the knee during the foot roll.
    cut = cv.copyMakeBorder(cut, 0, 0, 100, 100, cv.BORDER_CONSTANT)
    dy, dx = np.indices(cut.shape[:2], dtype="f")
    hip = p.x + p.s * (-60 if near else 60)
    knee = (hip - f.x) / s - 95 * sin(np.deg2rad(f.roll))
    dx += np.clip((111 - dy) / 74, 0, 1) ** 1.4 * knee / 0.85
    cut = cv.remap(cut, dx, dy, cv.INTER_LINEAR, borderMode=cv.BORDER_CONSTANT)
    put(
        c,
        cut,
        f.x,
        f.y - f.lift,
        f.roll,
        -s * 0.85,
        s,
        (192, 154),
        0,
        0 if near else 0.18,
    )


def body(c, p):
    put(c, trunk(p.b), p.x, p.hip, p.lean, -p.s, p.s, (235 if not p.b else 222, 197))


def arm(c, p, q, near):
    positions = joints(p, q, near)
    layer, origin = sleeve(p.b, *positions, p.s * (0.86 + 0.038 * p.wrap))
    put(c, layer, *origin, shadow=65 if near else 0, dark=0 if near else 0.14)


def face(c, p):
    put(c, head(p.b, p.blink, p.turn), p.hx, p.neck, p.angle, -p.s, p.s, (400, 540), 86)


def frame(t, poses=None, bare=False):
    poses = pair(t) if poses is None else poses
    s = sk.Surface(W, H)
    c = s.getCanvas()
    if not bare:
        c.drawImage(night(), 0, 0)
        lights(c, t)
    else:
        c.clear(sk.ColorTRANSPARENT)
    for stage in range(7):
        for p in poses[::-1] if stage == 5 else poses:
            c.save()
            if p.b:
                c.translate(W, 0)
                c.scale(-1, 1)
            q = poses[1 - p.b]
            if stage == 0 and not bare:
                ground(c, p)
            if stage == 1:
                arm(c, p, q, False)
            if stage == 2:
                leg(c, p, False)
            if stage == 3:
                body(c, p)
            if stage == 4:
                leg(c, p, True)
            if stage == 5:
                arm(c, p, q, True)
            if stage == 6:
                face(c, p)
            c.restore()
    if not bare:
        c.save()
        c.translate(0, -95)
        heart(c, t)
        c.restore()
        c.drawImage(caption(), 0, 1490)
    return s.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)


def render():
    Path("work").mkdir(exist_ok=True)
    tmp = Path("work/S07-rig.mp4")
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgba",
        "-s",
        "1080x1920",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-i",
        str(SOURCE),
        "-map",
        "0:v",
        "-map",
        "1:a",
        "-c:a",
        "copy",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "14",
        "-threads",
        "2",
        "-vf",
        "scale=out_color_matrix=bt709,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-movflags",
        "+faststart",
        str(tmp),
    ]
    with sp.Popen(args, stdin=sp.PIPE) as proc:
        for i in range(DURATION * FPS):
            proc.stdin.write(frame(i / FPS).tobytes())
    if proc.returncode:
        raise sp.CalledProcessError(proc.returncode, args)
    tmp.replace(TARGET)


if __name__ == "__main__":
    render()
