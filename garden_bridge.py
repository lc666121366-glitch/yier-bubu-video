"""Render silent portrait cuts, reusing the hug study's original-sheet skins."""

import subprocess
from pathlib import Path

import cv2 as cv
import numpy as np
import skia as sk

from garden_bridge_pose import COUNTS, poses
from hug_study import draw, lower_body, sleeve
from s07_layers import head
from s07_meadow import W, H, glow, oval
from s07_pose import FPS, smooth


def layers(p):
    far, body, origin = lower_body(p)
    return [
        sleeve(p.b, p.arms[0]),
        (far, origin),
        (body, origin),
        sleeve(p.b, p.arms[1], p.push, shoulder_allowance=p.allowance),
        (head(p.b, p.blink, p.turn), (-400, -540)),
    ]


def stage(c, p):
    if p.b:
        c.translate(W, 0)
        c.scale(-1, 1)
    c.scale(p.s, p.s)


def ground(c, p):
    feet = p.feet
    k0, k1 = [1 - smooth(0, 39, f.lift) for f in feet]
    y = (k0 * feet[0].floor + k1 * feet[1].floor) / (k0 + k1)
    glow(c, p.x, y, 310, 60, "18253e", 0.75)
    for f in feet:
        k = 1 - smooth(0, 49, f.lift)
        glow(c, f.x, f.floor, 149, 48 - 18 * k, "191636", 0.31 + 0.64 * k)
        glow(c, f.x, f.floor, 110, 18, "151229", 0.87 * k)
        oval(c, f.x, f.floor, 65, 6, "180f22", 0.54 * k**3)


def render(shot, i):
    from garden_bridge_art import background, finish

    pair = poses(shot, i)
    parts = [layers(p) for p in pair]
    surface = sk.Surface(W, H)
    c = surface.getCanvas()
    background(c, shot, i)
    for j in range(-1, 5):
        for p in pair[::-1] if j == 3 else pair:
            c.save()
            stage(c, p)
            if j == -1:
                ground(c, p)
            else:
                layer, origin = parts[p.b][j]
                if j == 4:
                    c.translate(p.hx, p.neck)
                    c.rotate(p.angle)
                    c.scale(-1, 1)
                if j == 3:
                    # Soften the contact shadow towards the open shoulder.
                    shade = np.zeros_like(layer)
                    shade[..., :3] = (69, 26, 32)
                    y, x = np.indices(layer.shape[:2], dtype="f")
                    rx, ry = p.arms[1][0] - origin
                    weight = np.clip((np.hypot(x - rx, y - ry) - 60) / 260, 0, 0.30)
                    shade[..., 3] = cv.GaussianBlur(layer[..., 3], (25, 25), 5) * weight
                    draw(c, shade, (origin[0], origin[1] + 6))
                draw(
                    c,
                    layer,
                    origin,
                    shade=0.14 if j < 2 else 0,
                    cast=72 if j == 4 else 0,
                )
            c.restore()
    finish(c, shot, i)
    return surface.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)


def encode(shot):
    tmp = Path("work") / f"{shot}-rig.mp4"
    tmp.parent.mkdir(exist_ok=True)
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
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "14",
        "-threads",
        "2",
        "-preset",
        "fast",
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
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        for i in range(COUNTS[shot]):
            proc.stdin.write(render(shot, i).tobytes())
    if proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, args)
    tmp.replace(Path("output") / tmp.name)


if __name__ == "__main__":
    for shot in COUNTS:
        encode(shot)
