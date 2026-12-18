"""Render only S07. Run from the repository root."""

import argparse
import subprocess as sp
from math import pi, sin
from pathlib import Path

import skia as sk

from s07_bears import forelimb, head, shadow, torso
from s07_meadow import H, W, caption, glow, ink, lights, night, star
from s07_pose import DURATION, FPS, HEART, pose, smooth


def heart(c, t):
    if t <= HEART:
        return
    u = t - HEART
    k = smooth(0, 0.32, u) + 0.16 * sin(pi * smooth(0.12, 0.49, u)) + 0.06 * sin(8 * u)
    y = 663 - 94 * smooth(0, 0.83, u) - 16 * u
    c.save()
    c.translate(540 + 11 * sin(4 * u), y)
    c.rotate(7 * sin(u * 4))
    c.scale(k, k)
    glow(c, 0, 0, 144, 135, "ff9c8b", 0.65)
    h = sk.Path().moveTo(0, 59)
    h.cubicTo(-38, 32, -89, -15, -53, -47).cubicTo(-33, -62, -10, -54, 0, -33)
    h.cubicTo(16, -63, 49, -62, 61, -38).cubicTo(82, -3, 31, 37, 0, 59)
    c.drawPath(h, ink("ff7283"))
    c.drawPath(h, ink("fff4cd", 1, 5))
    c.drawPath(sk.Path().moveTo(-44, -19).quadTo(-42, -33, -31, -35), ink("ffe3bf", 1, 8))
    for j in [-1, 1]:
        star(c, 100 * j, -21 * j, 16 + 6 * sin(8 * u + j), "fff3b7", 0.96)
    c.restore()


def frame(t):
    s = sk.Surface(W, H)
    c = s.getCanvas()
    c.drawImage(night(), 0, 0)
    lights(c, t)
    pair = [pose(t, b) for b in (False, True)]
    for draw in (shadow, 1, torso, -1, head):
        for p in pair:
            c.save()
            if p.brown:
                c.translate(W, 0)
                c.scale(-1, 1)
            if isinstance(draw, int):
                forelimb(c, p, draw, pair[not p.brown])
            else:
                draw(c, p)
            c.restore()
    heart(c, t)
    c.drawImage(caption(), 0, 1490)
    return s.makeImageSnapshot()


def render(audio=None, start=0.0):
    """Write a silent review print, or mux a specified original soundtrack."""
    Path("work").mkdir(exist_ok=True)
    Path("output").mkdir(exist_ok=True)
    tmp = Path("work/S07-render.mp4")
    target = Path("output/S07-vocal.mp4" if audio else "output/S07-motion.mp4")
    args = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgba",
        "-video_size",
        f"{W}x{H}",
        "-framerate",
        str(FPS),
        "-i",
        "pipe:0",
    ]
    if audio:
        args += [
            "-ss",
            str(start),
            "-t",
            str(DURATION),
            "-i",
            str(audio),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:a",
            "aac",
            "-b:a",
            "224k",
            "-ar",
            "48000",
        ]
    args += [
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "15",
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
    with sp.Popen(args, stdin=sp.PIPE) as encoder:
        for i in range(FPS * DURATION):
            rgb = frame(i / FPS).toarray(colorType=sk.kRGBA_8888_ColorType)
            encoder.stdin.write(rgb.tobytes())
    if encoder.returncode:
        raise sp.CalledProcessError(encoder.returncode, args)
    if audio:
        duration = sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "stream=duration",
                "-of",
                "csv=p=0",
                str(tmp),
            ]
        )
        if float(duration) < DURATION - 0.03:
            raise ValueError("The selected excerpt ends before the shot does")
    tmp.replace(target)
    print(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audio", type=Path, help="Source containing the original chorus")
    parser.add_argument("--start", type=float, default=0, help="Start of the sung line, in seconds")
    options = parser.parse_args()
    render(options.audio, options.start)
