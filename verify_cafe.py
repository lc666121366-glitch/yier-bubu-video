"""Audit the S04/S05 rig separately from the compressed images."""

import csv
import json
from pathlib import Path
import subprocess as sp

import cv2 as cv
import numpy as np
import skia as sk
from PIL import Image, ImageDraw

from cafe_art import WINDOWS, scene, tabletop
from cafe_pose import FRAMES, pair
from duo_sky import caption
from duo_take import W, H, paint_part
from lyrics import LINES

SELECT = {
    4: [0, 38, 53, 75, 113, 151, 166, 221, 236, 246, 279, 293],
    5: [0, 18, 42, 46, 51, 65, 84, 100, 113, 132, 142, 150],
}
PARTS = ["far_arm", "far_leg", "body", "near_leg", "near_arm", "head"]


def region(shot, b):
    # Local, facing right, exactly clipped to the photo aperture in S05.
    if shot == 4:
        return (0, 540, 584, 720)
    x, y, w, h = WINDOWS[b]
    return (W - x - w if b else x), y, w, h


def layer_masks(p, shot):
    x, y, w, h = region(shot, p.b)
    s = sk.Surface(w, h)
    c = s.getCanvas()
    c.translate(-x, -y)
    layers = {}
    for i in (range(6) if shot == 4 else (2, 4, 5)):
        c.clear(sk.ColorTRANSPARENT)
        paint_part(c, p, i)
        layers[PARTS[i]] = (np.asarray(s.makeImageSnapshot())[:, :, 3] > 128).astype(
            "uint8"
        )
    return layers


def counts(mask):
    _, _, stats, _ = cv.connectedComponentsWithStats(mask)
    return int(stats[1:, 4].sum() - stats[1:, 4].max())


def occlusion():
    s = sk.Surface(W, H)
    tabletop(s.getCanvas())
    return (np.asarray(s.makeImageSnapshot())[540:1260, :584, 3] > 128).astype("uint8")


def geometry(shot, p, row, table):
    def add(name, value):
        row[("b_" if p.b else "y_") + name] = round(float(value), 4)

    def x(v):
        return W - v if p.b else v

    add("hip_x", x(p.x))
    add("hip_y", p.hip)
    add("neck_x", x(p.hx))
    add("neck_y", p.neck)
    add("angle", (-1 if p.b else 1) * p.angle)
    add("blink", p.blink)
    for name, a in zip(("far", "near"), p.arms):
        if a is not None:
            add(name + "_arm_length", np.linalg.norm(np.diff(a, axis=0), axis=1).sum())
    add("palm_x", x(p.arms[1][2, 0]))
    add("palm_y", p.arms[1][2, 1])
    if shot == 4:
        for name, foot in zip(("far", "near"), p.feet):
            add(name + "_foot_x", x(foot.x))
            add(name + "_foot_y", foot.y)
    m = layer_masks(p, shot)
    # S05 has no visible shoulder in some frames. Record the cropped area
    # separately from checking the actual joint down below the aperture.
    if shot == 5:
        s = sk.Surface(420, 360)
        c = s.getCanvas()
        c.translate(-210, 180 - p.hip)
        joint = []
        for i in (2, 4):
            c.clear(sk.ColorTRANSPARENT)
            paint_part(c, p, i)
            joint.append(np.asarray(s.makeImageSnapshot())[:, :, 3] > 128)
        add("near_arm_overlap", np.count_nonzero(joint[0] & joint[1]))
    for name, layer in m.items():
        if name != "body" and not (shot == 5 and name == "near_arm"):
            add(name + "_overlap", cv.countNonZero(layer & m["body"]))
    total = np.bitwise_or.reduce(list(m.values()))
    add("islands_px", counts(total))
    add("holes_px", counts(1 - total))
    head = m["head"]
    left, top, w, h = cv.boundingRect(head)
    add(
        "head_margin", min(left, top, head.shape[1] - left - w, head.shape[0] - top - h)
    )
    add("arm_visible_px", cv.countNonZero(m["near_arm"] & (1 - head)))
    if shot == 4:
        total = (total & (1 - table)) | m["near_arm"] | head
        add("foot_visible_px", cv.countNonZero(m["near_leg"] & (1 - table)))
        add("cake_clearance", 477 - sum(cv.boundingRect(m["near_arm"])[::2]))
    return total, head


def inspect_rig(shot):
    Path("work").mkdir(exist_ok=True)
    table = occlusion() if shot == 4 else None
    rows = []
    previous = [None, None]
    with open(f"work/{shot}.masks", "wb") as fp:
        for i in range(FRAMES[shot]):
            row = {"frame": i}
            spans = []
            for p in pair(shot, i):
                mask, h = geometry(shot, p, row, table)
                fp.write(np.packbits(mask).tobytes())
                key = ("b_" if p.b else "y_") + "outline_change"
                row[key] = cv.countNonZero(mask ^ previous[p.b]) if i else ""
                previous[p.b] = mask
                if shot == 4:
                    spans.append(
                        np.where(h.any(1), h.shape[1] - 1 - h[:, ::-1].argmax(1), -W)
                    )
            if shot == 4:
                row["head_gap"] = int((W - 1 - spans[0] - spans[1]).min())
            rows.append(row)
            if i % 50 == 0:
                print("rig", shot, i, flush=True)
    Path(f"work/{shot}.json").write_text(json.dumps(rows))
    return rows


def reference():
    s = sk.Surface(W, H)
    s.getCanvas().drawImage(scene(4), 0, 0)
    tabletop(s.getCanvas())
    return cv.cvtColor(np.asarray(s.makeImageSnapshot()), cv.COLOR_BGRA2GRAY)


def shadow(gray, base, mask, p, row):
    # A local coordinate view of the stool and of the lit table beyond the paw.
    # Mask out the actual arm, foot and body, including a 3px safety border.
    visible = cv.dilate(mask, np.ones((7, 7), np.uint8)) == 0
    x = round(p.arms[1][2, 0])
    for name, l, t, r, b in [
        ("seat", 155, 1147, 196, 1180),
        ("table", x + 10, 1142, x + 45, 1153),
    ]:
        keep = visible[t - 540 : b - 540, l:r]
        assert keep.sum() >= 24
        loss = base[t:b, l:r][keep].mean() - gray[t:b, l:r][keep].mean()
        row[("b_" if p.b else "y_") + name + "_shadow"] = round(float(loss), 4)


def check_cues(shot, rows):
    cues = Path("docs/xiaojiuwo/vocal-cues.csv").read_text(encoding="utf-8-sig")
    entries = [r for r in csv.reader(cues.splitlines()) if r[0] == f"S0{shot}"]
    assert "".join(r[2] for r in entries) == LINES[shot - 1].replace("\n", "")
    assert all(int(r[9]) == len(rows) for r in entries)
    if shot == 4:
        assert rows[221]["y_neck_x"] == 321 and rows[221]["b_neck_x"] == 759
        assert rows[75]["y_near_foot_x"] == rows[0]["y_near_foot_x"]
        assert rows[236]["b_blink"] == rows[246]["y_blink"] == 1
    else:
        assert rows[42]["b_blink"] == rows[51]["b_blink"] == 0
        assert rows[46]["b_blink"] == rows[65]["y_blink"] == 1
        assert rows[18]["y_arm_visible_px"] > 0 and rows[113]["b_arm_visible_px"] > 0
    for actor in ("y_", "b_"):
        for k in ("hip_x", "hip_y"):
            assert len({r[actor + k] for r in rows}) == 1


def inspect_video(shot, rows):
    video = Path(f"output/S0{shot}-rig.mp4")
    info = json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", video]
        )
    )
    (stream,) = info["streams"]
    assert (
        stream["width"],
        stream["height"],
        stream["avg_frame_rate"],
        int(stream["nb_frames"]),
        stream["codec_name"],
        stream["pix_fmt"],
        stream["color_space"],
    ) == (W, H, "30/1", len(rows), "h264", "yuv420p", "bt709")
    check_cues(shot, rows)
    core = caption(shot)[1] > 246
    glyphs = []
    for j, line in enumerate(LINES[shot - 1].splitlines()):
        for k in range(len(line)):
            x = round(540 + 74 * (k - (len(line) - 1) / 2))
            y = 68 + 102 * j
            roi = np.s_[y - 47 : y + 47, x - 37 : x + 37]
            glyphs.append((roi, core[roi]))
    cap = cv.VideoCapture(str(video))
    sheet = Image.new("RGB", (1080, 1440))
    review = Image.new("RGB", (14 * 160, ((len(rows) + 13) // 14) * 72))
    base = reference() if shot == 4 else None
    prev = None
    with open(f"work/{shot}.masks", "rb") as fp:
        for i, row in enumerate(rows):
            ok, bgr = cap.read()
            assert ok
            pts = cap.get(cv.CAP_PROP_POS_MSEC)
            assert abs(pts - i * 1000 / 30) < 0.2
            gray = cv.cvtColor(bgr, cv.COLOR_BGR2GRAY)
            bright = gray[1454:1698] > 203
            row["pts_ms"] = round(pts, 4)
            row["subtitle"] = round(float(bright[core].mean()), 6)
            row["min_glyph"] = round(
                min(float(bright[r][mask].mean()) for r, mask in glyphs), 6
            )
            diff = cv.absdiff(gray, prev) if i else None
            row["frame_mad"] = round(cv.mean(diff)[0], 6) if i else ""
            for p in pair(shot, i):
                x, y, w, h = region(shot, p.b)
                mask = np.unpackbits(
                    np.frombuffer(fp.read(w * h // 8), dtype=np.uint8)
                ).reshape(h, w)
                d = -1 if p.b else 1
                row["b_mad" if p.b else "y_mad"] = (
                    round(cv.mean(diff[y : y + h, ::d][:, x : x + w], mask)[0], 6)
                    if i
                    else ""
                )
                if shot == 4:
                    shadow(gray[:, ::d], base[:, ::d], mask, p, row)
            prev = gray
            if i in SELECT[shot]:
                j = SELECT[shot].index(i)
                thumb = Image.fromarray(
                    cv.resize(bgr, (270, 480), interpolation=cv.INTER_AREA)[:, :, ::-1]
                )
                ImageDraw.Draw(thumb).text(
                    (9, 7),
                    f"S0{shot}   F{i:03}",
                    font_size=15,
                    fill="white",
                    stroke_width=2,
                    stroke_fill="#1a2352",
                )
                sheet.paste(thumb, (j % 4 * 270, j // 4 * 480))
            crop = (
                bgr[812:1244, 60:1020]
                if shot == 4
                else np.hstack([bgr[530:800, 113:713], bgr[1120:1390, 357:957]])
            )
            review.paste(
                Image.fromarray(
                    cv.resize(crop, (160, 72), interpolation=cv.INTER_AREA)[:, :, ::-1]
                ),
                (i % 14 * 160, i // 14 * 72),
            )
        assert not fp.read(1) and not cap.read()[0]
    cap.release()
    review.save(f"work/{shot}-review.jpg", quality=95)
    sheet.save(video.with_name(video.stem + "-frames.jpg"), quality=94)
    with open(video.with_name(video.stem + "-audit.csv"), "w", newline="") as fp:
        table = csv.DictWriter(fp, fieldnames=rows[0].keys(), lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    freeze = sp.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            video,
            "-vf",
            "freezedetect=n=-60dB:d=0.25",
            "-f",
            "null",
            "-",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    assert "freeze_start" not in freeze.stderr
    failures = []
    for k in rows[0]:
        vals = [r[k] for r in rows if r[k] != ""]
        print(shot, k, min(vals), max(vals))
        if (
            k.endswith(
                (
                    "_mad",
                    "_overlap",
                    "_margin",
                    "_gap",
                    "_change",
                    "_shadow",
                    "_clearance",
                )
            )
            and min(vals) <= 0
        ):
            failures.append(k)
        if k.endswith("_islands_px") and max(vals):
            failures.append(k)
    assert not failures, failures
    assert (
        min(r["subtitle"] for r in rows) > 0.99
        and min(r["min_glyph"] for r in rows) > 0.95
    )


if __name__ == "__main__":
    for shot in FRAMES:
        inspect_video(shot, inspect_rig(shot))
