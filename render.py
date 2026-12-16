"""Render 8 continuous shots, 12-frame overlaps and local Chinese type."""

import itertools
import subprocess as sp
from math import cos, exp, pi, sin
from pathlib import Path

from PIL import Image

from garden import paper
from lyrics import FPS, LINES, SHOT, Y, caption
from motifs import sky, smooth, stamp
from puppets import couple, paste
from score import compose

MOVIE = Path("output/xiaojiuwo-chorus.mp4")


def key(t, *pairs):
    value = pairs[0][1]
    for (a, v), (b, w) in itertools.pairwise(pairs):
        value += (w - v) * smooth((t - a) / (b - a))
    return value


def bump(t, a, w):
    return exp(-(((t - a) / w) ** 2))


def pose(i, t, j):
    """Blocking and performance, t in seconds relative to the lyric cut."""
    d = 1 if j == 0 else -1
    name = "y" if not j else "b"
    size = 566 + 9 * j
    floor = 1279
    view = "f"
    flip = False
    tilt = lean = nod = paw = swing = stride = turn = jump = squash = yaw = 0.0
    blinks = [[0.71, 2.38, 4.87], [1.21, 3.54, 5.34]]
    blink_at = [s + 0.15 * sin(i * 1.7 + s) for s in blinks[j]]

    def hop(start, duration, height):
        nonlocal jump, squash, paw
        u = (t - start) / duration
        air = max(0, 4 * u * (1 - u))
        jump += height * air
        weight = min(1, height / 69)
        squash += weight * (
            0.062 * bump(t, start - 0.074, 0.093)
            + 0.071 * bump(t, start + duration + 0.047, 0.10)
            - 0.021 * air
        )
        paw += air * 0.59 * weight

    def step(a, b, cycles):
        nonlocal stride, swing, jump
        u = max(0, min(1, (t - a) / (b - a)))
        env = sin(pi * u) ** 0.52
        stride = sin(2 * pi * u * cycles) * env
        swing = -stride * 0.86
        jump += abs(stride) * 18

    def facing(initial, *changes):
        nonlocal view, flip, turn, yaw
        v = initial
        prev = initial
        for a, w in changes:
            if prev == "f" and t < a:
                yaw += (1 if w == ">" else -1) * bump(t, a, 0.16)
            if w == "f" and t >= a:
                yaw += (1 if prev == ">" else -1) * bump(t, a, 0.16)
            prev = w
            if t >= a:
                v = w
            turn = max(turn, bump(t, a, 0.115))
        view = "s" if v in "<>" else v
        flip = v == ">"

    if i == 0:
        if not j:
            x = key(t, (0, 403), (1.2, 349), (2.32, 312), (3.61, 321), (4.97, 344))
            facing("f", (1.66, ">"))
            lean = key(t, (0, -4), (0.64, -8), (1.54, 4), (2.4, 1), (3.6, -4), (4.68, 3), (5.4, 1))
            tilt = key(t, (0, -4), (0.66, 6), (1.6, 4), (2.9, -6), (4.2, 3), (4.74, 5), (5.62, 1))
            step(0.2, 1.34, 1.05)
            hop(1.38, 0.54, 68)
            hop(3.55, 0.56, 63)
        else:
            x = key(t, (1.24, 1325), (3.52, 811), (4.92, 744))
            facing("<")
            step(1.32, 3.81, 3.21)
            lean = -3.6 * sin(smooth((t - 1.42) / 3.3) * pi) + 2 * bump(t, 3.58, 0.2)
            tilt = 4 * cos(t * 3) - 4 * bump(t, 4.8, 0.56)
            hop(3.98, 0.49, 46)
        nod = 10 * sin(3 * t + j)
    elif i == 1:
        x = 540 - d * (244 + 12 * cos(3 * t + j))
        a = t - j * 0.56
        tilt = d * key(
            a,
            (-0.5, 0),
            (0.56, 7),
            (1.32, -5),
            (2.09, 3),
            (2.51, -7),
            (3.14, 5),
            (4.25, -3),
            (5.55, 5),
        )
        lean = d * (2.3 * sin(3 * a) + 1.4)
        paw = 0.29 + 0.43 * sin(5 * a)
        swing = 0.6 * d * cos(3.7 * a)
        nod = 14 * sin(a * 4.4)
        hop(1.27 + 0.54 * j, 0.5, 59 + 24 * j)
        hop(3.44 - 0.35 * j, 0.54, 96 - 32 * j)
        hop(4.61, 0.62, 74 + 21 * j)
    elif i == 2:
        facing(">" if not j else "<")
        x = 540 - d * key(
            t, (-0.2, 312), (0.81, 297), (2, 251), (3.32, 202), (4.1, 194), (5.3, 196)
        )
        step(0.23 + j * 0.15, 3.41, 2.38 + j * 0.29)
        lean = d * (2.1 * sin(1.69 * t + 0.29 * j) + 1.6)
        tilt = d * key(t, (0, -4), (1.3, 4), (2.4, -3), (3.42, 5), (3.97, -1), (4.61, 3), (5.5, 0))
        nod = 9 * cos(t * 3.4 + j) + 9 * bump(t, 3.71, 0.42)
        paw = 0.58 * smooth((t - 2.6) / 0.83)
        swing += 0.27 * cos(t * 2.7 + j)
        blink_at = [1.11 + j * 0.16, 3.89 + j * 0.17, 5.09 + 0.22 * j]
    elif i == 3:
        facing(">" if not j else "<")
        x = 540 - d * (256 + 9 * cos(t * 3.1 + j))
        for k, a in enumerate([0.15, 0.84, 2.77, 3.58] if not j else [1.32, 2.01, 4.01, 4.69]):
            w = bump(t, a + 0.24, 0.25)
            lean += d * 4.1 * w
            tilt += d * (-6 if k % 2 else 5) * w
            nod += w * 19
            swing += w * 0.86
            if k in [1, 2]:
                hop(a, 0.43, 43 + j * 16)
        tilt += 3.8 * sin(t * 3 + j)
        lean -= 1.1 * cos(t * 2.9)
        paw += 0.42 * cos(t * 5 + j)
    elif i == 4:
        size += 14
        x = 540 - d * key(t, (0, 258), (1.63, 246), (2.97, 255), (4.52, 233), (5.67, 227))
        tilt = d * key(
            t, (-0.2, 3), (0.63, -6), (1.44, 6), (2.2, -4), (3.16, 4), (4.24, -3), (5.4, 5)
        )
        lean = d * (2.8 * sin(t * 2.67 + j * 0.3) + 1.4)
        nod = 11 * sin(t * 4.34 + j)
        swing = 0.66 * d * sin(t * 3.57)
        paw = 0.38 + 0.25 * cos(t * 4.2)
        hop(0.32 + j * 0.67, 0.57, 84)
        hop(2.52 - j * 0.39, 0.51, 58)
        step(3.3, 4.78, 1.58)
    elif i == 5:
        facing("b", (2.17 + j * 0.71, ">" if not j else "<"))
        x = 540 - d * key(t, (0, 236), (2.3, 251), (3.58, 227), (5.53, 202))
        lean = d * (1.9 * sin(t * 2.14 + j) + 1)
        tilt = d * key(
            t, (0, -5), (0.89, 2), (1.83, -5), (2.92, 2), (3.81, -7), (4.86, 5), (5.62, 1)
        )
        nod = 8 * cos(t * 2.08 + j) + 17 * bump(t, 4.47 + j * 0.27, 0.42)
        swing = 0.46 * cos(t * 2 + j)
        hop(1.91 + j * 0.71, 0.51, 42)
        step(3.48, 5.26, 1.3)
        blink_at = [3.87 + 0.34 * j, 4.57 + 0.26 * j, 5.36 + 0.15 * j]
    elif i == 6:
        # A partner dance. Each goes through all four orientations while aloft.
        s = 1.02 + j * 1.54
        facing(
            "f",
            (s, ">" if not j else "<"),
            (s + 0.24, "b"),
            (s + 0.49, "<" if not j else ">"),
            (s + 0.73, "f"),
        )
        hop(s - 0.16, 1.04, 147)
        x = 540 - d * (256 - 19 * sin(t * 2 + j) - 14 * bump(t, s + 0.37, 0.32))
        tilt = 5.8 * sin(2.83 * t + j)
        lean = d * (3.25 * sin(2.24 * t + 0.6 * j) + 1)
        swing = 0.6 * sin(3 * t + j)
        stride = 0.54 * sin((t - s) * 6) * bump(t, s + 0.35, 0.6)
        hop(4.08, 0.72, 106 + 22 * j)
        nod = 7 * sin(t * 4.4)
    else:
        x = 540 - d * key(
            t, (-0.3, 278), (1.17, 246), (2.81, 212), (3.43, 218), (4.7, 210), (5.86, 212)
        )
        step(0.08 + j * 0.22, 1.59, 1.32)
        hop(1.72 + j * 0.14, 0.68, 114 - 14 * j)
        tilt = d * key(
            t, (0, -3), (0.96, 4), (1.93, -6), (2.86, 6), (3.51, 0), (4.29, 5), (5.83, 2)
        )
        lean = d * (2.16 + 1.67 * sin(t * 2.88 + j * 0.39))
        swing += d * 0.36 * cos(t * 3.81)
        paw += 0.57 * smooth((t - 2.14) / 0.81) + 0.22 * sin(t * 3)
        nod = 8 * cos(t * 3.02 + j) + 9 * bump(t, 3.08, 0.37)
        blink_at = [0.87 + 0.33 * j, 2.72 + j * 0.19, 4.49 + j * 0.36]
    return {
        "key": name + view,
        "x": x,
        "t": t + i * 5.75,
        "flip": flip,
        "lean": lean,
        "tilt": tilt,
        "nod": nod,
        "size": size,
        "floor": floor,
        "stride": stride,
        "swing": swing,
        "paw": paw,
        "turn": turn,
        "yaw": yaw,
        "jump": jump,
        "squash": squash,
        "blink_at": [a + i * 5.75 for a in blink_at],
    }


def shot(i, f):
    im = paper(i).copy()
    t = f / FPS
    sky(im, i, t)
    couple(im, pose(i, t, 0), pose(i, t, 1))
    # Lift a small heart at the moment of contact.
    if i in (0, 2, 7):
        a = {0: 4.19, 2: 3.37, 7: 2.66}[i]
        u = (t - a) / 1.62
        if 0 < u < 1:
            stamp(
                im,
                "heart",
                542 + 28 * sin(6 * u),
                804 - u * 278,
                76 * sin(pi * u) ** 0.62,
                14 * sin(6 * u),
            )
    # Fade type separately so lines do not double during dissolves.
    strength = (smooth((f + 1) / 6) if i else 1) * (smooth((SHOT - f) / 6) if i < 7 else 1)
    paste(im, caption(i), 540, Y + 122, strength)
    return im


def frame(n):
    i, f = divmod(n, SHOT)
    if f < 6 and i > 0:
        return Image.blend(shot(i - 1, f + SHOT), shot(i, f), smooth((f + 6) / 12))
    if f >= SHOT - 6 and i < 7:
        return Image.blend(shot(i, f), shot(i + 1, f - SHOT), smooth((f - SHOT + 6) / 12))
    return shot(i, f)


def main():
    MOVIE.parent.mkdir(exist_ok=True)
    Path("work").mkdir(exist_ok=True)
    compose("work/score.wav")
    temp = Path("work/render.mp4")
    args = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1080x1920",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        "work/score.wav",
        "-vf",
        "scale=out_color_matrix=bt709,format=yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "16",
        "-threads",
        "3",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-colorspace",
        "bt709",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-movflags",
        "+faststart",
        str(temp),
    ]
    with sp.Popen(args, stdin=sp.PIPE) as encoder:
        for n in range(SHOT * len(LINES)):
            if n % SHOT == 0:
                print(f"Shot {n // SHOT + 1}/8", flush=True)
            encoder.stdin.write(frame(n).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("ffmpeg failed")
    temp.replace(MOVIE)


if __name__ == "__main__":
    main()
