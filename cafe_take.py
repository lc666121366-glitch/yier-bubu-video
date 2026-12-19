"""Compose S04 and S05 with the S02/S03 layer renderer and silent encoder."""

import skia as sk
from cafe_art import WINDOWS, backdrop, sticker, tabletop
from cafe_pose import FRAMES, pair
from duo_sky import caption
from duo_take import paint_part, render
from s07_meadow import W, H, glow
from s07_pose import smooth


def orient(c, b):
    if b:
        c.translate(W, 0)
        c.scale(-1, 1)


def seat_shadow(c, p):
    glow(c, p.x - 44, 1146, 168, 26, "501033", 0.88)
    for foot in p.feet:
        glow(c, foot.x + 4, 1169, 95, 49, "531035", 0.67)


def paw_shadow(c, p):
    x, y = p.arms[1][2]
    strength = 1 - smooth(0, 40, 1115 - y)
    glow(c, x + 5, 1146, 91, 19, "732134", 0.2 + 0.65 * strength)


def compose(c, shot, f, poses):
    backdrop(c, shot, f)
    if shot == 4:
        for p in poses:
            c.save()
            orient(c, p.b)
            seat_shadow(c, p)
            for part in range(4):
                paint_part(c, p, part)
            c.restore()
        tabletop(c)
    for p in poses:
        c.save()
        if shot == 5:
            c.clipRect(sk.Rect.MakeXYWH(*WINDOWS[p.b]))
        orient(c, p.b)
        if shot == 4:
            paw_shadow(c, p)
        else:
            paint_part(c, p, 2)
        for part in (4, 5):
            paint_part(c, p, part)
        c.restore()
    if shot == 5:
        sticker(c, f)
    c.drawImage(caption(shot)[0], 0, 1454)


def frame(shot, f):
    s = sk.Surface(W, H)
    compose(s.getCanvas(), shot, f, pair(shot, f))
    return s.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)


if __name__ == "__main__":
    for shot in FRAMES:
        render(shot, frame, FRAMES)
