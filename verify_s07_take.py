"""Audit the delivered stream, original packet timing and isolated rig layers."""

import csv
import json
import subprocess as sp
from itertools import pairwise
from math import hypot
from pathlib import Path

import cv2 as cv
import numpy as np
import skia as sk
from PIL import Image, ImageDraw, ImageFont

import s07 as previous
from lyrics import LINES
from s07_blocking import HOLD, TIMES, XS, YS, joints, pair
from s07_meadow import H, W, caption, night
from s07_pose import DURATION, FPS, HEART
from s07_take import SOURCE, TARGET, body, face, frame

COUNT = DURATION * FPS
SAMPLES = [0, 15, 28, 43, 56, 70, 82, 92, 102, 115, 126, 150]


def probe(path, *opts):
    return json.loads(
        sp.check_output(["ffprobe", "-v", "error", "-of", "json", *opts, str(path)])
    )


def packets(path):
    return probe(
        path,
        "-select_streams",
        "a",
        "-show_packets",
        "-show_data_hash",
        "sha256",
        "-show_entries",
        "packet=pts,dts,duration,size,data_hash",
    )["packets"]


def old_mask(t):
    # For A/B measurement only. No part of this layer enters the new shot.
    surf = sk.Surface(W, H)
    c = surf.getCanvas()
    actors = [previous.pose(t, b) for b in (False, True)]
    for p in actors:
        c.save()
        if p.brown:
            c.translate(W, 0)
            c.scale(-1, 1)
        previous.forelimb(c, p, 1, actors[not p.brown])
        previous.torso(c, p)
        previous.forelimb(c, p, -1, actors[not p.brown])
        previous.head(c, p)
        c.restore()
    return surf.makeImageSnapshot().toarray()[:, :, 3] > 127


def layer(p, draw):
    surf = sk.Surface(710, 950)
    c = surf.getCanvas()
    c.translate(0, -490)
    draw(c, p)
    return surf.makeImageSnapshot().toarray()[:, :, 3] > 127


def gap(masks, lo, hi):
    rights = [
        np.where(mask[lo - 490 : hi - 490], np.arange(mask.shape[1]), -1).max(1)
        for mask in masks
    ]
    return int(W - 2 - max(sum(rights)))


def width(m):
    return int(np.max(m.sum(1)))


def gait():
    for b in [0, 1]:
        speeds = []
        for i, (start, end) in enumerate(pairwise(TIMES)):
            a = pair(end + pair(0)[b].delay)
            p = a[b]
            raised = i % 2 == b
            if i < 4:
                for near in (False, True):
                    shoulder, _, palm = joints(p, a[1 - b], near)
                    assert (palm[0] - shoulder[0]) * (-1 if near == raised else 1) > 40
            speeds.append(
                round(hypot(XS[i + 1] - XS[i], YS[i + 1] - YS[i]) / (end - start), 1)
            )
        assert all(u > v for u, v in pairwise(speeds[2:]))
    print("路径速度 px/s", speeds)


def audit():
    gait()
    vid, aud = probe(TARGET, "-show_streams")["streams"]
    assert (vid["width"], vid["height"], vid["avg_frame_rate"], vid["codec_name"]) == (
        W,
        H,
        "30/1",
        "h264",
    )
    assert all(
        float(s["duration"]) == 6 and float(s["start_time"]) == 0 for s in (vid, aud)
    )
    assert (aud["sample_rate"], aud["channels"], aud["time_base"]) == (
        "48000",
        2,
        "1/48000",
    )
    audio = packets(TARGET)
    assert audio and audio == packets(SOURCE)
    print("原唱包、时间戳、时长逐包相等", len(audio))
    assert LINES[6].replace("\n", "") == "你不知道你对我多么重要"
    cap = caption().toarray(colorType=sk.kRGBA_8888_ColorType)
    letters = (cap[:, :, 0] > 240) & (cap[:, :, 3] > 248)
    assert letters.sum() > 8000
    bg = cv.cvtColor(
        night().toarray(colorType=sk.kRGBA_8888_ColorType), cv.COLOR_RGBA2GRAY
    )
    board = Image.new("RGB", (3 * 522, 4 * 636), "#171f3b")
    font = ImageFont.load_default(size=23)
    prior = last = None
    rows = []
    plants = [[], []]
    read = cv.VideoCapture(str(TARGET))
    for i in range(COUNT):
        ok, bgr = read.read()
        assert ok, i
        gray = cv.cvtColor(bgr, cv.COLOR_BGR2GRAY)
        t = i / FPS
        poses = pair(t)
        mask = frame(t, poses, bare=True)[:, :, 3] > 127
        old = old_mask(t)
        x, y, w, h = cv.boundingRect(mask.view("uint8"))
        assert 0 < x and x + w < W and y + h < 1490
        row = {
            "frame": i,
            "time_s": t,
            "group_width": w,
            "group_height": h,
            "area_pct": mask.mean() * 100,
            "prior_pct": old.mean() * 100,
            "caption_pct": 100 * (gray[1490:1664][letters] > 208).mean(),
        }
        if prior is not None:
            d = cv.absdiff(gray, prior)
            row.update(frame_MAD=d.mean(), actor_MAD=d[mask].mean())
        prior = gray
        blue, green, red = cv.split(bgr[345:624, 414:667])
        row["heart_pixels"] = np.count_nonzero(
            (red > 232) & (green < 151) & (blue < 171)
        )
        faces = [layer(p, face) for p in poses]
        torsos = [layer(p, body) for p in poses]
        row.update(cheek_gap=gap(faces, 740, 1060), chest_gap=gap(torsos, 1110, 1260))
        for b, p in enumerate(poses):
            key = "b_" if b else "y_"
            q = poses[1 - b]
            row[key + "hip_y"] = p.hip
            row[key + "bob_px"] = p.s * p.dip
            assert min(f.lift for f in p.feet) == 0
            samples = []
            for j, f in enumerate(p.feet):
                prefix = key + ("near_" if j else "far_")
                row[prefix + "lift"] = f.lift
                row[prefix + "x"] = W - f.x if b else f.x
                row[prefix + "ground_y"] = f.y
                if f.lift == 0:
                    if last is not None:
                        prev = last[b].feet[j]
                        if prev.lift == 0:
                            assert (f.x, f.y, f.s) == (prev.x, prev.y, prev.s)
                        else:
                            plants[b].append((i, j))
                    x0, y0 = round(row[prefix + "x"]), round(f.y)
                    roi = np.s_[y0 + 3 : y0 + 10, x0 - 24 : x0 + 24]
                    visible = ~mask[roi]
                    if visible.sum() > 30:
                        samples.append(
                            bg[roi][visible].mean() - gray[roi][visible].mean()
                        )
                    assert gray[y0 - 4 : y0 + 5, x0 - 10 : x0 + 10].min() < 94
            row[key + "shadow_drop"] = min(samples)
            shoulder, elbow, palm = joints(p, q, True)
            length = np.linalg.norm(elbow - shoulder) + np.linalg.norm(palm - elbow)
            row[key + "arm_px"] = length
            row[key + "arm_over_body"] = length / width(torsos[b])
            row[key + "elbow_drop"] = elbow[1] - (palm[1] + shoulder[1]) / 2
            row[key + "swing"] = palm[0] - shoulder[0]
            if t >= HOLD:
                for near in (True, False):
                    _, _, tip = joints(p, q, near)
                    col = round(W - tip[0] - 22)
                    assert col < q.x and torsos[1 - b][round(tip[1]) - 490, col], (
                        i,
                        b,
                        near,
                    )
                # Encoded coat colour on the back-facing half of the palm.
                xx, yy = round(palm[0] + 22), round(palm[1])
                xx = W - xx if b else xx
                patch = bgr[yy - 5 : yy + 6, xx - 5 : xx + 6].mean((0, 1))
                assert patch[2] - patch[0] > 48 if b else patch[0] > 212, (i, b, patch)
        last = poses
        rows.append(row)
        if i in SAMPLES:
            j = SAMPLES.index(i)
            thumb = Image.fromarray(
                cv.cvtColor(bgr[357:1667], cv.COLOR_BGR2RGB)
            ).resize((516, 626), Image.Resampling.LANCZOS)
            ImageDraw.Draw(thumb).text(
                (12, 10),
                f"F{i:03d}   {t:.2f} s",
                fill="#fffbda",
                font=font,
                stroke_width=1,
                stroke_fill="#232649",
            )
            board.paste(thumb, (j % 3 * 522 + 3, j // 3 * 636 + 5))
    assert not read.read()[0]
    read.release()
    for strikes in plants:
        print("落脚帧及近侧标志", strikes)
        assert len(strikes) == 6 and all(a[1] != b[1] for a, b in pairwise(strikes))

    def values(k, items=rows):
        return np.array([r[k] for r in items if k in r])

    hold = [r for r in rows if r["time_s"] >= HOLD]
    for key in rows[-1]:
        if key.endswith(("_x", "ground_y")):
            continue
        a = values(key)
        h = values(key, hold)
        print(
            key,
            "all",
            *(round(float(v), 3) for v in (a.min(), a.mean(), a.max())),
            "hold",
            *(round(float(v), 3) for v in (h.min(), h.mean(), h.max())),
        )
    visible = np.where(values("heart_pixels") > 20)[0]
    print("首个红心", visible[0], "贴脸帧", np.where(values("cheek_gap") <= 0)[0][0])
    assert HEART <= visible[0] / FPS < HEART + 0.15 and list(visible) == list(
        range(visible[0], COUNT)
    )
    assert min(values("caption_pct")) > 98 and min(values("actor_MAD")) > 0.05
    assert (
        min(values("chest_gap", hold)) > 0 and max(abs(values("cheek_gap", hold))) <= 4
    )
    for b in ("y_", "b_"):
        assert min(values(b + "shadow_drop")) > 15
        assert max(values(b + "arm_over_body", hold)) < 1
        assert min(values(b + "elbow_drop", hold)) > 20
    freeze = sp.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-i",
            str(TARGET),
            "-an",
            "-vf",
            "freezedetect=n=-60dB:d=0.25",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        check=True,
    )
    assert b"freeze_start" not in freeze.stderr
    board.save("output/S07-rig-frames.jpg", quality=94)
    with Path("output/S07-rig-audit.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[-1], lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(v, 5) for k, v in row.items()})


if __name__ == "__main__":
    audit()
