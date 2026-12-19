"""Audit encoded S06, visible contact, and pre-occlusion layer coverage."""

import csv
import json
import subprocess as sp
from pathlib import Path

import cv2 as cv
import numpy as np
import skia as sk
from PIL import Image, ImageDraw

from s06_take import (
    FRAMES,
    W,
    H,
    bedding,
    bubble,
    sleeper,
    visitor,
    paint_part,
    caption,
)
from s06_room import duvet, lens
from lyrics import LINES

BASE = Path("output/S06-rig")
KEYS = [0, 27, 47, 65, 78, 94, 102, 108, 112, 114, 118, 132, 142, 159, 166, 175]


def silhouette(p, f, row, delta):
    prefix = "b_" if p.b else "y_"

    def save(name, value):
        row[prefix + name] = round(float(value), 5)

    # Work in rig space, before layering the duvet or clipping to the bubble.
    top = 300 if p.b else 510
    s = sk.Surface(605, 500 if p.b else 810)
    c = s.getCanvas()
    c.translate(0, -top)
    masks = {}
    for part in ([0, 2, 4, 5] if p.b else [2, 4, 5]):
        c.clear(0)
        paint_part(c, p, part)
        masks[part] = (np.asarray(s.makeImageSnapshot())[:, :, 3] > 128).astype("uint8")
    union = np.bitwise_or.reduce(list(masks.values()))
    assert not (union[[0, -1]].any() or union[:, [0, -1]].any())
    for i, name in ((0, "far"), (4, "near"), (5, "head")):
        if i in masks:
            save(name + "_body_px", cv.countNonZero(masks[i] & masks[2]))
    for m, name in [(union, "islands_px"), (1 - union, "holes_px")]:
        area = cv.connectedComponentsWithStats(m)[2][1:, 4]
        save(name, area.sum() - area.max())
    save("hip_y", p.hip)
    save("neck_y", p.neck)
    save("blink", p.blink)
    arm = p.arms[1]
    save("palm_x", W - arm[-1, 0] if p.b else arm[-1, 0])
    save("palm_y", arm[-1, 1])
    length = np.linalg.norm(np.diff(arm, axis=0), axis=1).sum()
    save("arm_px", length)
    save("arm_ratio", length / masks[2].sum(axis=1).max())
    if delta is not None:
        roi = delta[top : top + s.height(), :: -1 if p.b else 1][:, : s.width()]
        save("head_mad", cv.mean(roi, masks[5])[0])
    if p.b:
        x, y, r = lens(f)
        v, u = np.nonzero(masks[5])
        save("head_clearance_px", r - np.hypot(W - 1 - u - x, v + top - y).max())
    return masks[4], top


def audit():
    path = BASE.with_suffix(".mp4")
    (stream,) = json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", path]
        )
    )["streams"]
    assert (
        stream["width"],
        stream["height"],
        stream["avg_frame_rate"],
        int(stream["nb_frames"]),
    ) == (W, H, "30/1", FRAMES)
    assert LINES[5] == "我每天睡不着\n想念你的微笑"
    mask = caption(6)[1] > 246
    cover = duvet().toarray(colorType=sk.kRGBA_8888_ColorType)
    base = cv.cvtColor(cover, cv.COLOR_RGBA2GRAY)
    cap = cv.VideoCapture(str(path))
    prev = None
    sheet = Image.new("RGB", (4 * 270, 4 * 480))
    rows = []
    for f in range(FRAMES):
        ok, bgr = cap.read()
        assert ok
        ms = cap.get(cv.CAP_PROP_POS_MSEC)
        assert abs(ms - f * 1000 / 30) < 0.2
        gray = cv.cvtColor(bgr, cv.COLOR_BGR2GRAY)
        row = dict(frame=f, pts_ms=round(ms, 4), bubble=round(bubble(f), 5))
        for name, part in (("upper", slice(0, 119)), ("lower", slice(119, None))):
            row[name + "_caption_pct"] = round(
                100 * (gray[1454:1698][part][mask[part]] > 214).mean(), 5
            )
        delta = None if prev is None else cv.absdiff(gray, prev)
        if f:
            row["frame_mad"] = round(cv.mean(delta)[0], 6)
        prev = gray
        p = sleeper(f)
        paw, top = silhouette(p, f, row, delta)
        if bubble(f):
            silhouette(visitor(f), f, row, delta)
        # Compare six rows of visible cloth just below the near paw to the
        # corresponding unshadowed swatch. Exclude the end colour transition.
        dx = round(p.arms[1][-1, 0])
        x = np.arange(dx - 15, dx + 16)
        y = top + len(paw) - 1 - paw[::-1, x].argmax(axis=0)
        edge = 1110 + round(bedding(f))
        row["paw_on_quilt_px"] = int(
            np.median(y - edge - (cover[:, x, 3] > 128).argmax(axis=0))
        )
        if not p.lift and f <= 165:
            v = y + np.arange(3, 9)[:, None]
            assert (cover[v - edge, x, 3] > 250).all()
            row["shadow_drop"] = round(
                float(base[v - edge, x].mean() - gray[v, x].mean()), 4
            )
        rows.append(row)
        if f in KEYS:
            j = KEYS.index(f)
            img = Image.fromarray(
                cv.resize(bgr, (270, 480), interpolation=cv.INTER_AREA)[:, :, ::-1]
            )
            ImageDraw.Draw(img).text(
                (12, 8),
                f"S06   F{f:03}",
                font_size=16,
                stroke_width=2,
                stroke_fill="#1c1c50",
                fill="white",
            )
            sheet.paste(img, (j % 4 * 270, j // 4 * 480))
    assert not cap.read()[0]
    cap.release()
    sheet.save(str(BASE) + "-frames.jpg", quality=95)
    fields = dict.fromkeys(k for row in rows for k in row)
    with open(str(BASE) + "-audit.csv", "w", newline="") as fp:
        table = csv.DictWriter(fp, fields, lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    for k in fields:
        vals = [row[k] for row in rows if k in row]
        print(k, len(vals), min(vals), max(vals))
    assert all(r["frame_mad"] > 0 and r["y_head_mad"] > 0 for r in rows[1:])
    assert all(r["shadow_drop"] > 0 for r in rows if "shadow_drop" in r)
    assert all(min(r["upper_caption_pct"], r["lower_caption_pct"]) > 99 for r in rows)
    assert all(r[k] > 0 for r in rows for k in r if k.endswith("_body_px"))
    freeze = sp.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            path,
            "-vf",
            "freezedetect=n=-60dB:d=0.25",
            "-f",
            "null",
            "-",
        ],
        stderr=sp.PIPE,
        check=True,
    )
    assert b"freeze_start" not in freeze.stderr


if __name__ == "__main__":
    audit()
