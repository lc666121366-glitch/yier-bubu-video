"""Render silent S02 and S03, using only the S07 original-sheet rig."""

import subprocess
from functools import lru_cache
from pathlib import Path

import cv2 as cv
import numpy as np
import skia as sk

from duo_motion import FRAMES, pair
from s07_layers import head, sleeve, trunk
from s07_meadow import H, W
from s07_take import ground, leg, put


def expression(p):
    # Shift eyes, mouth and blush together with subpixel sampling. Keep the
    # outside ink (including the small projecting nose) fixed at the profile.
    layer = head(p.b, p.blink, 0)
    if not p.b:
        layer[630:, :, 3] = 0
    # The mouth sits just inside the ink. A rectangular shift would also
    # move part of the chin. Restrict the matte to the three texture islands.
    patch = layer[300:525, 90:410]
    mask = np.zeros(patch.shape[:2], np.uint8)
    if p.b:
        mask[79:111, 26:62] = 1
        mask[92:111, 24:26] = 1
        mask[30:106, 84:142] = 1
        mask[80:218, 128:262] |= (
            patch[80:218, 128:262, 1].astype(int) - patch[80:218, 128:262, 2] > 35
        )
    else:
        mask[75:103, 46:69] = 1
        mask[78:103, 44:46] = 1
        mask[82:103, 42:44] = 1
        mask[22:104, 91:151] = 1
        mask[86:217, 131:258] |= (
            patch[86:217, 131:258, 0].astype(int) - patch[86:217, 131:258, 1] > 7
        )
    old = patch.copy()
    yy, xx = np.nonzero(mask)
    patch[yy, xx] = layer[300 + yy, 428 + xx % 40]
    # Fractional sampling within the island, including one texel of padding.
    offset = int(p.turn)
    a = p.turn - offset
    patch[yy, xx + offset] = cv.addWeighted(
        old[yy, xx], 1 - a, old[yy, xx - mask[yy, xx - 1]], a, 0
    )
    return layer


@lru_cache(None)
def coat(b):
    layer = trunk(b)
    if b:
        return layer
    # The last 1–2 texels beneath the extended belly ink are pale. At
    # toe-off these form a white line over the dark shoe. Bleed the ink
    # into those texels only, preserving the original matte and S07.
    layer = layer.copy()
    for x in range(101, 369):
        col = layer[:, x]
        end = np.flatnonzero(col[:, 3] > 128)[-1]
        for y in range(min(end + 2, len(col) - 1), end - 3, -1):
            if col[y, 0] > 110 and col[end - 4, 0] < 110:
                col[y, :3] = col[end - 4, :3]
    return layer


def paint_part(c, p, part):
    if part == 2:
        put(c, coat(p.b), p.x, p.hip, p.lean, -p.s, p.s, (222 if p.b else 235, 197))
    elif part in (1, 3):
        leg(c, p, part == 3)
    elif part == 5:
        put(c, expression(p), p.hx, p.neck, p.angle, -p.s, p.s, (400, 540), 64)
    else:
        near = part == 4
        layer, origin = sleeve(p.b, *p.arms[near], p.s * 0.86)
        put(c, layer, *origin, shadow=21 if near else 0, dark=0 if near else 0.15)


def actors(c, poses, shadows=True):
    for p in poses:
        c.save()
        if p.b:
            c.translate(W, 0)
            c.scale(-1, 1)
        if shadows:
            ground(c, p)
        for part in range(6):
            paint_part(c, p, part)
        c.restore()


def frame(shot, f):
    from duo_sky import backdrop, foreground

    surface = sk.Surface(W, H)
    c = surface.getCanvas()
    poses = pair(shot, f)
    backdrop(c, shot, f, poses)
    actors(c, poses)
    foreground(c, shot, f)
    return surface.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)


def render(shot, draw_frame=frame, counts=FRAMES):
    tmp = Path(f"work/S0{shot}-rig.mp4")
    tmp.parent.mkdir(exist_ok=True)
    spec = (
        "ffmpeg -v error -y -f rawvideo -pix_fmt rgba -s 1080x1920 -r 30 -i pipe:0 "
        "-an -c:v libx264 -preset fast -crf 14 -threads 2 -vf "
        "scale=out_color_matrix=bt709,format=yuv420p -colorspace bt709 "
        "-color_primaries bt709 -color_trc bt709 -movflags +faststart"
    )
    with subprocess.Popen([*spec.split(), str(tmp)], stdin=subprocess.PIPE) as proc:
        for i in range(counts[shot]):
            proc.stdin.write(memoryview(draw_frame(shot, i)))
            if i % 50 == 0:
                print(shot, i, flush=True)
    if proc.returncode:
        raise RuntimeError(f"ffmpeg failed on S0{shot}")
    tmp.replace(Path("output") / tmp.name)


if __name__ == "__main__":
    for shot in FRAMES:
        render(shot)
