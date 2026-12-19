"""Recompute rig coverage and inspect every decoded picture in the two silent takes."""

import csv
import json
import subprocess as sp
from pathlib import Path

import cv2 as cv
import numpy as np
import skia as sk
from PIL import Image, ImageDraw

from duo_motion import FRAMES, LAND, pair
from duo_sky import backdrop, caption
from duo_take import H, W, paint_part
from lyrics import LINES

SELECT = {
    2: [0, 38, 69, 83, 115, 157, 213, 221, 246, 269, 302, 305],
    3: [0, 60, 84, 151, 155, 167, 171, 181, 190, 214, 238, 284],
}
PARTS = ["far_arm", "far_leg", "body", "near_leg", "near_arm", "head"]


def masks(p):
    surface = sk.Surface(580, 910)
    canvas = surface.getCanvas()
    canvas.translate(0, -430)
    layers = []
    for part in range(6):
        canvas.clear(sk.ColorTRANSPARENT)
        paint_part(canvas, p, part)
        # Exclude soft shadows. The samples are measured on the composited
        # part itself, before the next layer can hide a broken joint.
        layers.append(
            (np.asarray(surface.makeImageSnapshot())[:, :, 3] > 128).astype("uint8")
        )
    return layers


def geometry(p, prev, row):
    prefix = "b_" if p.b else "y_"

    def add(name, value):
        row[prefix + name] = round(float(value), 4)

    def x(v):
        return W - v if p.b else v

    add("hip_y", p.hip)
    add("neck_x", x(p.hx))
    add("neck_y", p.neck)
    add("blink", p.blink)
    assert min(f.lift for f in p.feet) == 0
    for i, (foot, arm) in enumerate(zip(p.feet, p.arms)):
        name = "near_" if i else "far_"
        add(name + "x", x(foot.x))
        add(name + "lift", foot.lift)
        add(name + "reach", arm[2, 0] - arm[0, 0])
        add(name + "arm_length", np.linalg.norm(np.diff(arm, axis=0), axis=1).sum())
        if prev and not (foot.lift or prev.feet[i].lift):
            assert (foot.x, foot.y, foot.roll) == (prev.feet[i].x, prev.feet[i].y, 0)
    layers = masks(p)
    for name, m in zip(PARTS, layers):
        if name != "body":
            add(name + "_overlap", cv.countNonZero(m & layers[2]))
    total = np.bitwise_or.reduce(layers)
    _n, _, stats, _ = cv.connectedComponentsWithStats(total)
    add("islands_px", sum(stats[1:, 4]) - max(stats[1:, 4]))
    add("edge", cv.boundingRect(total)[0])
    # Enclosed negative space in the opaque union. Includes genuine air
    # between legs and arms, so keep values for review, not a pass/fail.
    _, _, holes, _ = cv.connectedComponentsWithStats(1 - total)
    add("holes_px", sum(holes[1:, 4]) - max(holes[1:, 4]))
    return total, layers[5]


def inspect_rig(shot):
    results = []
    last = None
    Path("work").mkdir(exist_ok=True)
    with open(f"work/{shot}.masks", "wb") as fp:
        for i in range(FRAMES[shot]):
            row = {"frame": i}
            poses = pair(shot, i)
            heads = []
            for p in poses:
                mask, h = geometry(p, last[p.b] if last else None, row)
                heads.append(h)
                fp.write(np.packbits(mask).tobytes())
                if shot == 3 and i in LAND[p.b][1:3]:
                    near = (LAND[p.b].index(i) - 1 + p.b) % 2
                    reach = [a[2, 0] - a[0, 0] for a in p.arms]
                    assert reach[near] < 0 < reach[1 - near]
            span = [
                np.where(h.any(1), h.shape[1] - 1 - h[:, ::-1].argmax(1), -W)
                for h in heads
            ]
            row["head_gap"] = int((W - 1 - span[0] - span[1]).min())
            results.append(row)
            last = poses
            if i % 50 == 0:
                print("rig", shot, i, flush=True)
    with open(f"work/{shot}.json", "w") as fp:
        json.dump(results, fp)
    return results


def shadow(gray, shot, i, poses):
    # Compare visible ground in the encoded take to the same unshadowed set.
    # Skip transition occlusions. Prefer the near foot during double support.
    if i >= (296 if shot == 2 else 263):
        return ["", ""]
    s = sk.Surface(W, H)
    backdrop(s.getCanvas(), shot, i, poses)
    base = cv.cvtColor(np.asarray(s.makeImageSnapshot()), cv.COLOR_BGRA2GRAY)
    values = []
    for p in poses:
        foot = min(p.feet[::-1], key=lambda q: q.lift)
        x, y = round(W - foot.x if p.b else foot.x), round(foot.y)
        roi = np.s_[y + 3 : y + 9, x - 18 : x + 18]
        values.append(round(float(base[roi].mean() - gray[roi].mean()), 3))
    return values


def check_beats(shot, rows, masks):
    # Independent of the stars, cloud wipe, subtitles and compression. Even
    # a one-frame hold of a whole silhouette will be reported here.
    for b, actor in enumerate(("y", "b")):
        changes = [
            int(np.bitwise_count(masks[i, b] ^ masks[i - 1, b]).sum())
            for i in range(1, len(rows))
        ]
        assert min(changes) > 0, (shot, actor, changes.index(0) + 1)
        print(shot, actor, "minimum changed silhouette pixels", min(changes))
        contacts = []
        for i in range(1, len(rows)):
            for foot in ("near", "far"):
                k = f"{actor}_{foot}_lift"
                if rows[i - 1][k] > 0 and rows[i][k] == 0:
                    contacts.append((i, foot))
        if shot == 2:
            assert contacts == ([] if b else [(221, "near")])
            assert rows[78 if b else 83][actor + "_blink"] == 1
        else:
            steps = ["near", "far"] if b else ["far", "near"]
            expected = [(76 if b else 70, "far"), *zip(LAND[b][1:], steps * 2)]
            assert contacts == expected, (actor, contacts)
            for foot in ("near", "far"):
                k = f"{actor}_{foot}_x"
                assert abs(rows[-1][k] - rows[0][k]) == 104
            assert min(r["head_gap"] for r in rows[220:]) > 0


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
    ) == (W, H, "30/1", FRAMES[shot])
    cues = Path("docs/xiaojiuwo/vocal-cues.csv").read_text(encoding="utf-8-sig")
    entries = [r for r in csv.reader(cues.splitlines()) if r[0] == f"S0{shot}"]
    assert "".join(r[2] for r in entries) == LINES[shot - 1].replace("\n", "")
    assert int(entries[0][9]) == len(rows)
    core = caption(shot)[1] > 246
    masks = np.memmap(
        f"work/{shot}.masks",
        dtype="uint8",
        mode="r",
        shape=(len(rows), 2, 910 * 580 // 8),
    )
    check_beats(shot, rows, masks)
    cap = cv.VideoCapture(str(video))
    sheet = Image.new("RGB", (4 * 270, 3 * 480))
    prev = None
    for i, row in enumerate(rows):
        ok, bgr = cap.read()
        assert ok and abs(cap.get(cv.CAP_PROP_POS_MSEC) - i * 1000 / 30) < 0.2
        gray = cv.cvtColor(bgr, cv.COLOR_BGR2GRAY)
        row["subtitle"] = round(float((gray[1454:1698][core] > 203).mean()), 6)
        row["y_shadow"], row["b_shadow"] = shadow(gray, shot, i, pair(shot, i))
        row["frame_mad"] = row["y_mad"] = row["b_mad"] = ""
        if prev is not None:
            diff = cv.absdiff(gray, prev)
            row["frame_mad"] = round(cv.mean(diff)[0], 6)
            for b, key in enumerate(["y_mad", "b_mad"]):
                mask = np.unpackbits(masks[i, b]).reshape(910, 580)
                roi = diff[430:1340, :: -1 if b else 1][:, :580]
                row[key] = round(cv.mean(roi, mask)[0], 6)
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
    assert not cap.read()[0]
    cap.release()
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
    for key in rows[0]:
        vals = [r[key] for r in rows if r[key] != ""]
        print(shot, key, min(vals), max(vals))
        if key.endswith(("_mad", "_overlap", "_shadow", "_edge", "gap")):
            assert min(vals) > 0, key
        if key.endswith("islands_px"):
            assert max(vals) == 0, key
    assert min(r["subtitle"] for r in rows) > 0.99


if __name__ == "__main__":
    for shot in FRAMES:
        inspect_video(shot, inspect_rig(shot))
