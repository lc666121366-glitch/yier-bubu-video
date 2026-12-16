"""Run from repository root. One frame is 1/24 s. Each shot spans eight beats."""

from math import ceil, cos, exp, pi, sin, tau
from functools import lru_cache
import numpy as np
import skia as sk
from worlds import (
    H,
    W,
    background,
    cloud,
    cream,
    dot,
    glow,
    heart,
    ink,
    lantern,
    line,
    local,
    oval,
    path,
    spark,
    star,
    table,
    twinkle,
    white,
)
from rig_v2 import Actor, bitmap
from lyrics import LINES, SHOT, FPS
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import subprocess as sp
import sys, time


def ease(a, b, x):
    q = min(1, max(0, (x - a) / (b - a)))
    return q * q * (3 - 2 * q)


def pulse(b, x, w):
    return exp(-(((b - x) / w) ** 2))


def eyes(b, *at):
    v = min(abs(b - a) for a in at)
    return 2 if v < 0.102 else 1 if v < 0.165 else 0


def steps(p, a=1):
    return dict(
        legs=(a * 47 * sin(p), -a * 47 * sin(p)),
        lift=(a * 42 * max(0, cos(p)), a * 42 * max(0, -cos(p))),
    )


def shadow(c, x, y, r, opacity=0.24):
    oval(c, x, y, r, 27, "73313c", opacity * 0.56)
    oval(c, x, y, r * 0.76, 16, "73313c", opacity * 0.48)


def marks(c, x, y, d=0):
    local(c, x, y, d)
    for i in [-1, 0, 1]:
        line(c, 17 * i, -20, 34 * i, -54 + 9 * abs(i), cream, 16)
        line(c, 17 * i, -20, 34 * i, -54 + 9 * abs(i), "ff8243", 8)
    c.restore()


def hello(c, b):
    # A greeting across two depth planes on the winding path.
    q = ease(0.4, 5.3, b)
    p = pi * 2 * (b - 0.5)
    a = 1 - ease(4.5, 5.55, b)
    x = 834 - 44 * sin(q * pi) - 32 * q
    y = 921 + 286 * q
    h = 320 + 208 * q
    shadow(c, x, y, 0.24 * h)
    Actor(
        "b",
        x,
        y,
        h,
        lean=-5 * a + 3 * sin(p / 2),
        tilt=6 * cos(p / 2) + 4,
        arms=(
            34 + 47 * cos(p) * a + (1 - a) * (95 + 35 * sin(p)),
            -34 + 48 * cos(p) * a + (1 - a) * 23 * cos(p),
        ),
        blink=eyes(b, 1.8, 4.2, 6.8),
        jump=23 * a * abs(sin(p)),
        squash=0.024 * cos(2 * p),
        **steps(p, 0.17 + 0.73 * a)
    ).draw(c)
    x = 342 + 12 * sin(b * 2.35) + 56 * pulse(b, 2.3, 0.52)
    y = 1357
    shadow(c, x, y, 184)
    wave = ease(0.4, 1.24, b) * (1 - ease(5.85, 7.36, b))
    Actor(
        "y",
        x,
        y,
        689,
        lean=3 * sin(2.35 * b) - 3 * wave,
        tilt=9 * sin(b * 1.72) - 3,
        arms=(20 + 18 * sin(b * 3), -17 - wave * (101 + 32 * sin(p))),
        reach=(1, 1 + 0.42 * wave),
        legs=(6 + 13 * cos(3 * b), -14 + 22 * cos(3 * b)),
        lift=(13 * max(0, cos(3 * b)), 28 * max(0, -cos(3 * b))),
        blink=eyes(b, 0.42, 2.85, 5.61, 7.42),
        squash=0.024 * sin(b * pi),
    ).draw(c)
    if 0.81 < b < 2.44:
        marks(c, 542, 687 + 22 * cos(p), 24)
    for j in range(3):
        v = (b * 0.36 + j * 0.31) % 1
        heart(
            c,
            576 + 55 * sin(6 * v + j),
            840 - 426 * v,
            36 * sin(pi * v),
            17 * sin(5 * v),
        )
    for i in range(17):
        x = (98 * i + 63 * b + 48 * sin(2 * b + i)) % 1150 - 35
        y = (i * 478 + 90 * b) % 1970
        local(c, x, y, b * 98 + i * 57)
        oval(c, 0, 0, 6 + 3 * cos(b * 5 + i), 16, "ff9c9b", 0.92)
        c.restore()


def orbit(c, b):
    twinkle(c, b, 78, 0, 1840)
    for j in range(5):
        v = (b * 0.39 + 0.27 * j) % 1
        x = 1390 - 1800 * v
        y = 160 + 264 * j + 515 * v
        for k in range(22):
            dot(c, x + k * 10, y - k * 2.86, 7 - 0.29 * k, cream, 1 - k / 22)
        spark(c, x, y, 33)
    for j in [1, 0]:
        p = b * 1.75 + pi * j
        x = [345, 761][j] + 28 * sin(p)
        y = [1268, 804][j] + 77 * cos(p)
        h = [601, 495][j]
        l = sin(p * 1.6)
        local(c, x, y, 9 * l)
        glow(c, 0, -12, 285, "ffda64", 0.57)
        star(c, 0, 4, h * 0.37, 14, "ffaf47")
        star(c, 0, -10, h * 0.36, 14, "ffe586")
        c.restore()
        # Palm-to-palm wish opens into a two-arm reach.
        open_ = ease(1.7 + j * 0.55, 3.8 + j * 0.55, b) * (1 - ease(6, 7.75, b))
        a = -78 + open_ * (208 + 24 * sin(4 * b)) + 8 * sin(5 * p)
        Actor(
            "yb"[j],
            x,
            y - 32,
            h,
            lean=4 * sin(p),
            tilt=8 * cos(p),
            arms=(a, -a + 8 * sin(p)),
            reach=(1.15, 1.15),
            legs=(32 * l + 19, 32 * l - 19),
            lift=(20 + 19 * l, 20 - 19 * l),
            blink=(
                2
                if 0.45 + j * 0.5 < b < 2 + j * 0.5
                else eyes(b, 4 + j * 0.7, 6.68 + j * 0.66)
            ),
            nod=11 * sin(2 * p),
        ).draw(c)
    q = ease(0, 7, b)
    x = 430 + 225 * q + 75 * sin(b * 1.4)
    y = 393 + 514 * q - 95 * sin(pi * q)
    glow(c, x, y, 168, "fff997")
    heart(c, x, y, 58 + 12 * sin(pi * b), 17 * sin(b), "ff6a96")


def bounce(c, b):
    twinkle(c, b, 42)
    for i in range(7):
        local(
            c,
            540 + 446 * cos(i * pi / 6),
            867 - 435 * sin(i * pi / 6) + 14 * cos(3 * b + i),
            10 * sin(b + i),
        )
        star(c, 0, 0, 27, 0, cream)
        c.restore()
    for j in [0, 1]:
        u = b - j * 0.33
        d = 1 - j * 2
        x0 = 232
        jump = 0
        sq = 0
        air = 0
        for k, start in enumerate([0.55, 2.58, 4.46]):
            t = (u - start) / 1.16
            x0 += [44, 46, 32][k] * ease(0, 1, t)
            arc = 4 * max(0, t * (1 - t))
            jump += arc * [222, 306, 155][k]
            air += arc
            sq += (
                -0.14 * pulse(t, -0.11, 0.12)
                + 0.108 * pulse(t, 0.11, 0.14)
                - 0.052 * arc
                - 0.147 * pulse(t, 1.05, 0.108)
                + 0.038 * pulse(t, 1.24, 0.12)
            )
        x = 540 + (x0 - 540) * d
        y = 1236
        shadow(c, x, y, 147 - 0.22 * jump, 0.22 - jump * 0.00043)
        s = sin(4.6 * u)
        Actor(
            "yb"[j],
            x,
            y,
            558,
            "rl"[j],
            tilt=d * (2 * s + 8 * air - 3 * ease(5.7, 7, b)),
            lean=d * (6 * air + 1.6 * s + 1),
            arms=((28 - 110 * air + 22 * s), (-22 + 128 * air - 23 * s)),
            legs=(17 + 43 * air + 9 * s, -12 - 37 * air + 11 * s),
            lift=(22 * air + 8 * s, 15 * air - 7 * s),
            jump=jump,
            squash=sq + 0.012 * s,
            blink=eyes(u, 0.35, 1.78, 3.78, 5.64, 7.55),
        ).draw(c)
    for i in range(5):
        t = (b - 5.24 - 0.24 * i) / 2.11
        if 0 < t < 1:
            heart(
                c, 540 + (i - 2) * 79 * t, 865 - 442 * t, 53 * sin(pi * t), i * 12 - 24
            )
    for x in [9, 1047]:
        cloud(c, x, 1367 + 14 * sin(b * 2 + x), 202, "fff2ef")


def talk(c, b):
    for j in range(2):
        d = 1 - 2 * j
        x = 227 + j * 626
        p = b * pi + j * pi
        active = (sin(p * 0.5 - 0.4) + 1) * 0.5
        gest = active * (52 + 36 * cos(p * 2))
        Actor(
            "yb"[j],
            x,
            1203,
            554,
            "rl"[j],
            lean=d * (2 + 9 * active),
            tilt=d * (8 * sin(p) - 4),
            nod=13 * active * cos(2 * p),
            arms=(d * (-30 - gest), (43 + gest)),
            legs=(23 + 39 * sin(p), -24 + 35 * sin(p + 0.7)),
            lift=(26 + 14 * sin(p), 23 - 12 * sin(p)),
            blink=eyes(b, 1.44 + j * 0.5, 4 + j, 6.41 + j),
        ).draw(c)
    table(c)
    for j in range(5):
        u = (b - 1.42 * j) / 2.19
        if 0 < u < 1:
            d = 1 - 2 * (j % 2)
            local(
                c,
                540 - d * (131 - 57 * u),
                526 - 175 * u,
                5 * sin(6 * u),
                min(1.02, 1.16 * sin(pi * u) ** 0.38),
            )
            path(c, [(-44 * d, 31), (-116 * d, 118), (34 * d, 61)], cream)
            oval(c, 0, 0, 136, 92, cream)
            if j in [1, 4]:
                heart(c, 0, 0, 55, 10)
            elif j == 2:
                for m in [-1, 0, 1]:
                    dot(c, m * 52, 11 * sin(12 * u + m), 13, ink)
            else:
                line(c, -26, 31, -26, -33, ink, 13)
                line(c, -26, -33, 39, -50, ink, 16)
                line(c, 39, -50, 39, 12, ink, 13)
                for x, y in [(-43, 33), (21, 19)]:
                    oval(c, x, y, 24, 17, ink)
            c.restore()


def portraits(c, b):
    for j, (x, y, d) in enumerate([(357, 458, -9), (729, 1012, 10)]):
        local(c, x, y, d)
        p = b * pi + j * pi
        smile = 0.5 - 0.5 * cos(p * 0.5)
        a = 38 + smile * 131
        Actor(
            "yb"[j],
            -13 + 13 * sin(p),
            272,
            611,
            lean=2 * sin(p),
            tilt=12 * sin(0.5 * p + 0.5),
            arms=(a + 10 * sin(p), -a + 16 * cos(p)),
            legs=(20 + 32 * cos(p), -15 + 33 * cos(p)),
            lift=(22 + 18 * cos(p), 18 - 14 * cos(p)),
            reach=(1.24, 1.24),
            blink=(
                3
                if smile > 0.82
                else eyes(b, 0.25 + j * 0.4, 2.97 + j * 0.6, 5 + j * 0.2, 7 + j * 0.2)
            ),
            nod=9 * cos(p),
        ).draw(c)
        c.restore()
    for j in range(2):
        x, y = [(886, 326), (189, 1085)][j]
        heart(c, x, y, 106 + 12 * sin(b * pi + j), (-14 + 28 * j) + 9 * sin(b * 2))
        for i in range(5):
            spark(
                c,
                x + 145 * cos(i * 1.257),
                y + 142 * sin(i * 1.257),
                21 + 15 * sin(4 * b + i),
            )


def dream(c, b):
    twinkle(c, b, 29, 203, 661)
    p = b * pi * 0.8
    # One leg tucked up, then the other as sleep arrives.
    sleep = ease(3.9, 6.34, b)
    x = 398 + 16 * sin(p) + 20 * sleep
    shadow(c, x, 1335, 171)
    Actor(
        "y",
        x,
        1337,
        674,
        lean=5 * sin(p) - 4,
        tilt=8 * cos(p) - 11 * sleep,
        arms=(49 + 118 * (0.5 + 0.5 * sin(p)), -146 + 66 * cos(p)),
        legs=(45 + 30 * cos(p), -43 + 30 * cos(p + 0.24)),
        lift=(14 + 29 * max(0, cos(p)), 19 + 28 * max(0, -cos(p))),
        blink=2 if sleep > 0.61 or 1.31 < b < 2.32 else eyes(b, 0.72, 3.18, 4.41),
        nod=21 * sleep + 9 * cos(p),
        squash=0.017 * sin(b * pi),
    ).draw(c)
    x = 763 + 23 * sin(1.75 * b)
    y = 470 + 46 * cos(1.62 * b)
    for i in range(3):
        dot(
            c, 536 + 55 * i, 791 - i * 55 + 14 * sin(p + i), 13 + i * 11, "fff9ef", 0.94
        )
    glow(c, x, y, 398, "ffdbfa", 0.42)
    for i in range(12):
        dot(
            c,
            x + 198 * sin(i * pi / 6),
            y + 211 * cos(i * pi / 6),
            87 + 6 * cos(p + i),
            cream,
        )
    dot(c, x, y, 224, cream)
    Actor(
        "b",
        x,
        y + 201,
        443,
        tilt=10 * sin(p),
        lean=4 * cos(p),
        arms=(128 + 38 * cos(2 * p), -29 + 37 * sin(p)),
        legs=(25 + 19 * sin(p), -24 + 17 * cos(p)),
        lift=(13 * cos(p), -12 * cos(p)),
        blink=3 if 2.2 < b < 3.41 else eyes(b, 0.84, 4.22, 6.55),
    ).draw(c)
    heart(c, x + 163, y - 157, 45 + 7 * cos(p), 12)


def waltz(c, b):
    for j in range(5):
        x = (217 * j + 92 * b) % 1290 - 105
        y = 181 + 112 * (j % 3) + 33 * cos(b + j)
        h = 26 + 13 * cos(b * 5 + j)
        path(
            c,
            [
                (x - 51, y - h),
                (x - 22, y - h + 5, x, y),
                (x + 18, y - h + 5, x + 51, y - h),
            ],
            white,
            8,
        )
    for j in range(14):
        spark(
            c,
            (j * 83 + 21 * b) % 1080,
            828 + (j * 33) % 244,
            19 + 11 * cos(j + 3 * b),
            white,
        )
    seq = []
    for j in range(2):
        q = ease(0.2, 7.79, b)
        ang = pi * (2 * q + j)
        x = 540 - 304 * cos(ang)
        z = sin(ang)
        y = 1190 + 186 * z
        h = 512 + 145 * z
        v = (2 - 0.5 * j) * b / 8 + 0.06 * sin(b * pi / 2) + 0.5 * j
        # Phase-select actual front / profile / back exposures each quarter turn.
        pg = v * 4
        view = "frbl"[round(pg) % 4]
        phase = b * pi * 1.5 + j * pi
        actor = Actor(
            "yb"[j],
            x,
            y,
            h,
            view,
            lean=7 * cos(ang),
            tilt=7 * sin(phase),
            turn=1 - 0.146 * abs(sin(pi * pg)),
            arms=(74 + 45 * sin(phase), -78 + 48 * cos(phase)),
            jump=61 * abs(sin(phase)),
            blink=eyes(b, 1.33, 4.89, 6.72),
            squash=0.042 * sin(2 * phase),
            **steps(phase, 0.88)
        )
        seq.append((y, actor))
    for y, a in sorted(seq, key=lambda pair: pair[0]):
        shadow(c, a.x, y, a.h * 0.26)
        a.draw(c)
    for j in range(13):
        u = (j / 13 + b * 0.34) % 1
        if u < 0.56:
            spark(
                c,
                540 + 421 * cos(tau * u),
                1066 + 295 * sin(tau * u),
                29 * sin(pi * u / 0.56),
                cream,
            )


def hug(c, b):
    for i in range(9):
        lantern(
            c,
            89 + i * 115 + 34 * sin(0.73 * b + i),
            1078 - ((i * 379 + 82 * b) % 1280),
            18 + i % 3 * 7,
        )
    twinkle(c, b, 46)
    q = ease(0.1, 3.68, b)
    snug = ease(2.87, 4.62, b)
    sway = 3 * sin(3 * b) * snug
    pair = []
    for j in range(2):
        d = 1 - j * 2
        p = pi * 2 * b + j * pi
        x = 540 - d * (286 - 100 * q - 52 * snug) + 18 * sin(3 * b) * snug
        h = [628, 708][j]
        y = 1375
        shadow(c, x, y, 158)
        a = 1 - snug
        k = sin(b * 3 + j)
        lift = (25 + 19 * k) * snug
        actor = Actor(
            "yb"[j],
            x,
            y,
            h,
            ("f" if j and b > 2.93 else "rl"[j]),
            yaw=round(76 * snug * j),
            lean=d * (4 * a + 11 * snug) + sway,
            tilt=d * (-5 + 3 * k - (21 + 11 * j) * snug),
            arms=(
                (-36 + 43 * sin(p)) * a + (-109 + 188 * j + 8 * k) * snug,
                (36 - 48 * sin(p)) * a + (55 + 21 * k) * snug,
            ),
            legs=(
                37 * sin(p) * a + (43 if j == 0 else 6) * snug + 14 * k * snug,
                -37 * sin(p) * a - (39 if j == 1 else 5) * snug + 11 * k * snug,
            ),
            lift=(
                max(0, cos(p)) * 35 * a + lift * (1 - j),
                max(0, -cos(p)) * 35 * a + lift * j,
            ),
            reach=(1 + (0.54 - 0.31 * j) * snug, 1 + 0.32 * snug),
            jump=25 * a * abs(sin(p)),
            blink=2 if b > 3.32 + j * 0.29 else eyes(b, 0.7 + j, 2.66 + j * 0.45),
            squash=0.02 * sin(b * pi) - 0.055 * pulse(b, 3.6, 0.24),
        )
        pair.append(actor)
    pair[1].draw(c)
    pair[0].draw(c)
    if b > 2.93:
        pair[1].draw(c, "left")
    for i in range(12):
        u = (b - 2.81 - i * 0.22) / 3
        if 0 < u < 1:
            x = 540 + sin(i * 4.32) * u * 418
            y = 774 - 788 * u
            heart(
                c, x, y, (23 + 21 * (i % 3)) * sin(pi * u), i * 52 % 60 - 30, "ff8c94"
            )
    if b > 3.13:
        scale = ease(3.13, 4.2, b)
        glow(c, 540, 448, 254, "ffed88", 0.43 * scale)
        heart(c, 540, 448, (98 + 10 * cos(b * pi)) * scale, 7 * sin(3 * b))
        for j in range(9):
            spark(
                c,
                540 + scale * 159 * cos(tau * j / 9),
                448 + scale * 159 * sin(tau * j / 9),
                scale * (17 + 14 * sin(j + b * 4)),
            )


@lru_cache(None)
def subtitle(i):
    font = ImageFont.truetype("fonts/Chorus.ttf", 77)
    a = Image.new("RGBA", (W, 267))
    d = ImageDraw.Draw(a)
    for row, txt in enumerate(LINES[i].splitlines()):
        for sw, color, dy in [
            (10, "#7e293759", 7),
            (9, "#fffae7", 0),
            (2, "#733444" if not row else "#b72f50", 0),
        ]:
            for j, ch in enumerate(txt):
                x = 540 + 82 * (j - (len(txt) - 1) / 2)
                d.text(
                    (x, 69 + row * 107 + dy),
                    ch,
                    fill=color,
                    font=font,
                    anchor="mm",
                    stroke_width=sw,
                    stroke_fill=color,
                )
    return bitmap(np.asarray(a))


def frame(n):
    i, f = divmod(n, SHOT)
    s = sk.Surface(W, H)
    c = s.getCanvas()
    c.drawImage(background(i), 0, 0)
    [hello, orbit, bounce, talk, portraits, dream, waltz, hug][i](c, 8 * f / SHOT)
    c.drawImage(subtitle(i), 0, 1441)
    return s.makeImageSnapshot()


def proof(indices, columns=4, w=270):
    h = w * 16 // 9
    surf = sk.Surface(w * columns, h * ceil(len(indices) / columns))
    for j, n in enumerate(indices):
        surf.getCanvas().drawImage(
            frame(n).resize(w, h, sk.SamplingOptions(sk.CubicResampler.Mitchell())),
            w * (j % columns),
            h * (j // columns),
        )
    surf.makeImageSnapshot().save("work/proof.jpg", sk.kJPEG, 95)


def render():
    from score import compose

    Path("work/final").mkdir(parents=True, exist_ok=True)
    Path("output").mkdir(exist_ok=True)
    compose("work/final/v2.wav")
    dst = Path("work/final/xiaojiuwo-chorus-v2.mp4")
    args = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "bgra",
        "-s",
        "1080x1920",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        "work/final/v2.wav",
        "-vf",
        "scale=out_color_matrix=bt709,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-threads",
        "3",
        "-g",
        str(SHOT),
        "-af",
        "loudnorm=I=-14:TP=-1.5:LRA=11",
        "-ar",
        "48000",
        "-c:a",
        "aac",
        "-b:a",
        "224k",
        "-movflags",
        "+faststart",
        str(dst),
    ]
    now = time.time()
    with sp.Popen(args, stdin=sp.PIPE) as proc:
        for n in range(8 * SHOT):
            proc.stdin.write(frame(n).toarray(colorType=sk.kBGRA_8888_ColorType))
            if (n + 1) % 46 == 0:
                print(n + 1, round(time.time() - now, 1), flush=True)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg failed")
    dst.replace("output" / Path(dst.name))


if __name__ == "__main__":
    if "--proof" in sys.argv:
        proof([i * SHOT + 81 for i in range(8)], 4, 342)
    else:
        render()
