"""Decode the review print and check the mechanics independently of frame hashes."""

import argparse
import json
import subprocess as sp
from itertools import pairwise
from math import hypot
from pathlib import Path

import cv2 as cv
import numpy as np
import skia as sk
from PIL import Image, ImageDraw, ImageFont

from lyrics import LINES
from s07_bears import head_position, torso
from s07_meadow import H, W, caption
from s07_pose import DURATION, FPS, HEART, TIMES, TOUCH, arm, pose, root_x, root_y


def mechanics():
    for b in (False, True):
        offset = pose(0, b).delta
        lifts = []
        supports = []
        speeds = []
        for i, (a, z) in enumerate(pairwise(TIMES)):
            samples = [pose(t + offset, b) for t in np.linspace(a, z, 41)[1:-1]]
            mid = samples[len(samples) // 2]
            raised = max(mid.feet, key=lambda s: mid.feet[s].lift)
            planted = -raised
            supports.append(planted)
            lifts.append(round(mid.feet[raised].lift, 1))
            assert lifts[-1] > 22
            for p in samples:
                foot = p.feet[planted]
                assert foot == mid.feet[planted] and foot.lift == 0, ("slip", i)
            # At the first four strikes the leading leg's arm trails its
            # shoulder. The other arm leads, before the reach takes over.
            if i < 4:
                strike = pose(offset + z, b)
                for side in (-1, 1):
                    shoulder, _, palm = arm(strike, side)
                    assert (palm[0] - shoulder[0]) * (-1 if side == raised else 1) > 35
                assert strike.dy - mid.dy > 9
            speeds.append(round(hypot(root_x(z) - root_x(a), root_y(z) - root_y(a)) / (z - a), 1))
        assert all(a == -b for a, b in pairwise(supports))
        assert all(a > b for a, b in pairwise(speeds[-4:]))
        print("布布" if b else "一二", "每步中点脚底离地 px", lifts, "收步速度 px/s", speeds[-4:])
    # Measure painted torso silhouettes before compositing the arms on top.
    gaps = []
    for i in range(FPS * DURATION):
        t = i / FPS
        pair = [pose(t, b) for b in (False, True)]
        edges = [head_position(p) for p in pair]
        gap = W - sum(x + r for x, _, r in edges)
        assert gap >= -1.11
        if t >= TOUCH:
            assert -1.11 <= gap <= 0
        if min(p.close for p in pair) < 1:
            continue
        masks = []
        for p in pair:
            s = sk.Surface(660, 400)
            c = s.getCanvas()
            c.translate(0, -1040)
            torso(c, p)
            masks.append(s.makeImageSnapshot().toarray()[:, :, 3] > 127)
        widths = [np.where(mask[125:185])[1].max() for mask in masks]
        gaps.append(W - 1 - sum(widths))
        assert gaps[-1] > 0
        for p in pair:
            for side in (-1, 1):
                shoulder, elbow, hand = arm(p, side)
                assert elbow[1] > max(hand[1], shoulder[1]) + 18
                # Map the palm back into the other bear's torso mask.
                other = pair[not p.brown]
                col = round(other.x - (hand[0] - 262))
                row = round(other.y + other.dy + hand[1] - 1040)
                assert col < other.x - 55 and masks[not p.brown][row, col]
    print("环抱时胸部轮廓间距 px", min(gaps), max(gaps))


def check(file):
    streams = json.loads(
        sp.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", file])
    )["streams"]
    (video,) = [s for s in streams if s["codec_type"] == "video"]
    audio = [s for s in streams if s["codec_type"] == "audio"]
    assert video["codec_name"] == "h264" and video["pix_fmt"] == "yuv420p"
    assert (video["width"], video["height"]) == (W, H)
    assert video["avg_frame_rate"] == f"{FPS}/1" and float(video["duration"]) == DURATION
    if file.stem.endswith("vocal"):
        assert audio and float(audio[0]["duration"]) >= DURATION - 0.03
    print(file, W, H, FPS, DURATION, "音轨数", len(audio))
    assert LINES[6].replace("\n", "") == "你不知道你对我多么重要"
    cap = caption().toarray(colorType=sk.kRGBA_8888_ColorType)
    letters = (cap[:, :, 0] > 240) & (cap[:, :, 3] > 248)
    assert letters.sum() > 8000
    shots = [0, 21, 34, 48, 66, 85, 96, 106, 114, 124, 139, 153]
    board = Image.new("RGB", (3 * 522, 4 * 506), "#19234b")
    font = ImageFont.load_default(size=24)
    read = cv.VideoCapture(str(file))
    prev = None
    coverage = []
    heart = []
    diffs = []
    contact = []
    for i in range(FPS * DURATION):
        ok, bgr = read.read()
        assert ok, i
        gray = cv.cvtColor(bgr, cv.COLOR_BGR2GRAY)
        coverage.append((gray[1490:1664][letters] > 208).mean())
        assert coverage[-1] > 0.98, (i, coverage[-1])
        crop = gray[630:1390, 43:1037]
        if prev is not None:
            diffs.append(cv.absdiff(crop, prev).mean())
        prev = crop
        blue, green, red = cv.split(bgr[450:709, 430:650])
        red_pixels = np.count_nonzero((red > 232) & (green < 151) & (blue < 171))
        if red_pixels > 20:
            heart.append(i)
        for brown in (False, True):
            p = pose(i / FPS, brown)
            if i / FPS >= 4.07:
                # The foreground palms must also be visible on the encoded back.
                other = pose(i / FPS, not brown)
                _, _, hand = arm(p, -1)
                x = round(W - other.x + hand[0] - 262)
                x = W - x if brown else x
                y = round(other.y + other.dy + hand[1])
                patch = bgr[y - 6 : y + 7, x - 6 : x + 7].mean(axis=(0, 1))
                assert patch[2] - patch[0] > 48 if brown else patch[0] > 215, (i, patch)
            for foot in p.feet.values():
                if foot.lift > 0.01:
                    continue
                x = round(W - foot.x if brown else foot.x)
                y = round(foot.floor)
                # The dark outline of the loaded sole must touch this spot.
                contact.append(np.min(gray[y - 4 : y + 6, x - 9 : x + 10]) < 94)
        if i in shots:
            j = shots.index(i)
            thumb = Image.fromarray(cv.cvtColor(bgr[410:1440], cv.COLOR_BGR2RGB)).resize(
                (516, 492), Image.Resampling.LANCZOS
            )
            d = ImageDraw.Draw(thumb)
            d.text(
                (13, 9),
                f"{i / FPS:.2f} s",
                fill="#fffbda",
                font=font,
                stroke_width=1,
                stroke_fill="#323761",
            )
            board.paste(thumb, (j % 3 * 522 + 3, j // 3 * 506 + 7))
    assert not read.read()[0]
    read.release()
    print(
        "解码帧数",
        len(coverage),
        "最低字幕匹配率",
        f"{min(coverage):.2%}",
        "人物区最小相邻帧平均灰度差",
        round(min(diffs), 3),
    )
    print("支撑脚接触", sum(contact), "/", len(contact), "首次检测到红心", heart[0], heart[0] / FPS)
    assert min(diffs) > 0.05 and all(contact)
    assert HEART <= heart[0] / FPS < HEART + 0.145
    assert heart == list(range(heart[0], FPS * DURATION))
    assert all(pose(HEART - 0.25, b).close == 1 for b in [False, True])
    board.save(file.with_name("S07-frames.jpg"), quality=94, subsampling=0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file", nargs="?", type=Path, default=Path("output/S07-motion.mp4"))
    mechanics()
    check(parser.parse_args().file)
