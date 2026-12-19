"""Moonlit bedroom. Positions are local (+x towards the partner), frames zero-based."""

import subprocess
from math import sin
from pathlib import Path
from types import SimpleNamespace

import skia as sk

from duo_motion import arm, key
from duo_take import paint_part
from duo_sky import caption, spark
from s07_meadow import W, H, glow, ink
from s07_pose import smooth
from s06_room import room, duvet, glints, mobile, dream, rim, pillow, mist

FRAMES = 176


def bubble(f):
    return smooth(93, 102, f) * smooth(166, 154, f)


def bedding(f):
    return 3 * sin(f * 0.104 - 1.4) + 4 * smooth(10, 34, f) - 6 * smooth(46, 61, f)


def sleeper(f):
    breath = sin(f * 0.104 - 1.4)
    gaze = key(
        f,
        (0, 0),
        (31, -1),
        (44, -0.95),
        (51, 0.33),
        (59, 0.25),
        (71, 1),
        (86, 0.85),
        (102, 1.2),
        (121, 0.18),
        (145, 0),
        (175, 0.1),
    )
    follow = key(
        f,
        (0, 0),
        (39, -1),
        (56, 0.26),
        (65, 0.21),
        (77, 1),
        (92, 0.74),
        (110, 1),
        (132, -0.25),
        (175, 0.1),
    )
    p = SimpleNamespace(
        b=False,
        s=0.82,
        x=315,
        hip=1170,
        hx=315 + 12 * gaze + 2 * sin(f * 0.078),
        neck=1040 + 1.7 * breath - 6 * gaze + 4 * smooth(126, 144, f),
        lean=4.5 * follow,
        angle=-2 - 8 * gaze + 1.1 * sin(f * 0.15),
        turn=key(
            f,
            (0, 13),
            (31, 26),
            (43, 25),
            (48, 10),
            (62, 14),
            (67, 3),
            (90, 8),
            (100, 4),
            (118, 19),
            (145, 14),
            (175, 20),
        ),
        blink=max(smooth(9, 27, f) * smooth(47, 41, f), smooth(134, 142, f)),
    )
    # The hesitant first lift stops short. The second follows the dream wave.
    lift = key(
        f,
        (0, 0),
        (59, 0),
        (78, 0.76),
        (89, 0.56),
        (104, 0.48),
        (114, 1),
        (121, 0.69),
        (135, 0),
        (175, 0),
    )
    p.lift = lift
    p.arms = [
        None,
        arm(
            p,
            True,
            26 - 49 * lift + 1.4 * breath,
            111 + 25 * lift,
            41 + 8 * lift,
            3 + bedding(f) + 3 * follow,
            13,
        ),
    ]
    return p


def visitor(f):
    nod = key(
        f,
        (94, 0),
        (106, -0.35),
        (112, 0),
        (118, 1),
        (126, -0.08),
        (138, 0.25),
        (166, 0),
    )
    sway = sin((f - 98) * 0.103)
    p = SimpleNamespace(
        b=True,
        s=0.45,
        x=264 + 4 * sway,
        hip=681 - 4 * sway,
        hx=264 + 6 * sway + 4 * nod,
        neck=615 - 6 * sway + 10 * nod,
        angle=3 + 10 * nod - 4 * smooth(123, 135, f),
        lean=4 * nod + 2 * sway,
        turn=key(f, (94, 23), (104, 7), (114, 6), (123, 20), (140, 9), (166, 16)),
        blink=max(smooth(101, 94, f), smooth(125, 132, f)),
    )
    wave = key(
        f,
        (94, 0),
        (100, 0),
        (108, 1),
        (112, 0.71),
        (116, 0.66),
        (127, 0.25),
        (166, 0.25),
    )
    chest = smooth(117, 129, f)
    p.arms = [
        arm(p, False, 81 + 4 * sway, 51, -22, 14, 5),
        arm(
            p,
            True,
            68 - 91 * wave - 45 * chest,
            54 + 22 * wave,
            18 + 36 * wave - 10 * chest,
            20 + 6 * nod - 13 * chest,
            8,
        ),
    ]
    return p


def frame(f):
    s = sk.Surface(W, H)
    c = s.getCanvas()
    c.drawImage(room(), 0, 0)
    glints(c, f)
    mobile(c, f)
    p = sleeper(f)
    # Hold the silhouette opaque until the hard cut. Dissolve soft furnishings
    # towards the sky colour without exposing the hidden hips or legs.
    fade = smooth(165, 175, f)
    c.drawImage(pillow(), 0, 0, paint=sk.Paint(Alphaf=1 - 0.95 * fade))
    glow(c, p.hx - 133, p.neck - 83, 305, 304, "4a2955", 0.65)
    paint_part(c, p, 2)
    c.save()
    c.translate(0, bedding(f))
    c.drawImage(duvet(), 0, 1110)
    if fade:
        c.saveLayerAlpha(None, round(225 * fade))
        c.drawImage(duvet(), 0, 1110)
        wash = ink("29366a")
        wash.setBlendMode(sk.BlendMode.kSrcIn)
        c.drawPaint(wash)
        c.restore()
    c.restore()
    x, y = p.arms[1][-1]
    weight = smooth(0.57, 0.03, p.lift)
    glow(c, x, y + 44 + 28 * p.lift, 100, 27, "30224f", 0.74 * weight)
    glow(c, x, y + 44, 68, 12, "30224f", 0.82 * weight)
    paint_part(c, p, 4)
    paint_part(c, p, 5)
    k = bubble(f)
    if k:
        v = visitor(f)
        c.saveLayerAlpha(None, round(255 * k))
        path = dream(c, f)
        c.save()
        c.clipPath(path, doAntiAlias=True)
        c.translate(W, 0)
        c.scale(-1, 1)
        for part in (0, 2, 4, 5):
            paint_part(c, v, part)
        c.restore()
        mist(c, path, f)
        rim(c, f)
        c.restore()
    for x, y in [(252, 514), (890, 523), (51, 1020), (912, 1120)]:
        spark(c, x, y, 23, smooth(157, 175, f))
    c.drawImage(caption(6)[0], 0, 1454)
    return s.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)


if __name__ == "__main__":
    tmp = Path("work/S06-rig.mp4")
    tmp.parent.mkdir(exist_ok=True)
    spec = (
        "ffmpeg -v error -y -f rawvideo -pix_fmt rgba -s 1080x1920 -r 30 -i pipe:0 "
        "-an -c:v libx264 -preset fast -crf 14 -threads 2 -vf "
        "scale=out_color_matrix=bt709,format=yuv420p -colorspace bt709 "
        "-color_primaries bt709 -color_trc bt709 -movflags +faststart"
    )
    with subprocess.Popen([*spec.split(), str(tmp)], stdin=subprocess.PIPE) as proc:
        for i in range(FRAMES):
            proc.stdin.write(memoryview(frame(i)))
    if proc.returncode:
        raise RuntimeError("ffmpeg failed")
    tmp.replace(Path("output") / tmp.name)
