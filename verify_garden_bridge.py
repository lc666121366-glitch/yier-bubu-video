"""Audit each exported frame and the corresponding unoccluded rig mattes."""

import csv
import json
import subprocess
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import skia as sk

from garden_bridge import layers, stage
from garden_bridge_art import lyric
from garden_bridge_pose import COUNTS, poses
from hug_study import draw
from s07_layers import trunk
from s07_meadow import W, H
from s07_pose import FPS

OUT = Path("output")
TOP = 560
PICKS = {
    "S08": [0, 11, 21, 32, 42, 51, 56, 60, 65, 86, 125, 133],
    "S01": [
        0,
        27,
        77,
        88,
        115,
        125,
        136,
        146,
        151,
        156,
        161,
        182,
        196,
        207,
        228,
        251,
        267,
        285,
        294,
        301,
    ],
}


def masks(p):
    parts = layers(p)
    out = []
    for j, (layer, origin) in enumerate(parts):
        surface = sk.Surface(W, 860)
        c = surface.getCanvas()
        c.clear(sk.ColorTRANSPARENT)
        c.translate(0, -TOP)
        stage(c, p)
        if j == 4:
            c.translate(p.hx, p.neck)
            c.rotate(p.angle)
            c.scale(-1, 1)
        draw(c, layer, origin)
        out.append(
            (surface.makeImageSnapshot().toarray()[..., 3] > 127).astype("uint8")
        )
    return out


def check_mattes(i, p, m):
    far, foot, body, near, face = m
    # Body includes the near ankle. Count separate opaque islands and
    # enclosed clear holes; ignore single-pixel antialiasing residue.
    for a in (body, far, near, foot):
        x, y, w, h = cv.boundingRect(a)
        stats = cv.connectedComponentsWithStats(a[y : y + h, x : x + w])[2]
        assert np.count_nonzero(stats[1:, cv.CC_STAT_AREA] > 3) == 1, (i, p.b, stats)
    overlap = [cv.countNonZero(body & piece) for piece in (far, foot, near, face)]
    assert min(overlap) > 150, (i, p.b, overlap)
    whole = body | foot | far | near | face
    assert not (
        whole[:, 0].any() or whole[:, -1].any() or whole[0].any() or whole[-1].any()
    ), (i, p.b)
    holes = cv.connectedComponentsWithStats(1 - whole)[2][2:, 4]
    # Check the translucent shoulder end against the coat behind it.
    x, y = np.rint(p.arms[1][0] * p.s).astype(int)
    if p.b:
        x = W - 1 - x
    assert body[y - TOP, x], (i, p.b, "shoulder")
    for f, leg in zip(p.feet, (foot, body)):
        x = round(f.x * p.s)
        if p.b:
            x = W - 1 - x
        y = round((f.floor - f.lift) * p.s) - TOP
        assert leg[y - 6 : y + 2, x - 7 : x + 8].any(), (i, p.b, "foot")
    return min(overlap), int(max(holes, default=0)), whole


def geometry(shot):
    last = None
    landings = [[], []]
    for i in range(COUNTS[shot]):
        pair = poses(shot, i)
        mattes = [masks(p) for p in pair]
        profiles = []
        row = dict(frame=i)
        bodies = []
        for p, m, name in zip(pair, mattes, ["y", "b"]):
            overlap, hole, whole = check_mattes(i, p, m)
            bodies.append(whole)
            face = m[4][:, ::-1] if p.b else m[4]
            profiles.append(np.where(face, np.arange(W), -1).max(1))
            row[name + "_overlap_min_px2"] = overlap
            row[name + "_hole_max_px2"] = hole
            row[name + "_hip_y"] = p.hip * p.s
            assert min(f.lift for f in p.feet) == 0
            for j, f in enumerate(p.feet):
                tag = name + ("_near_" if j else "_far_")
                row[tag + "x"] = W - f.x * p.s if p.b else f.x * p.s
                row[tag + "ground"] = f.floor * p.s
                row[tag + "lift"] = f.lift * p.s
                if last and not f.lift:
                    prev = last[p.b]
                    old = prev.feet[j]
                    if old.lift:
                        landings[p.b].append((i, j))
                    else:
                        assert abs(old.x * prev.s - f.x * p.s) < 1e-6
                        assert (
                            abs(old.floor * prev.s - f.floor * p.s) < 1e-6
                            and f.roll == 0
                        )
            root, elbow, tip = p.arms[1]
            row[name + "_palm_x"] = W - tip[0] * p.s if p.b else tip[0] * p.s
            row[name + "_palm_y"] = tip[1] * p.s
            length = np.linalg.norm(root - elbow) + np.linalg.norm(elbow - tip)
            row[name + "_arm_ratio"] = length / (trunk(p.b)[..., 3] > 127).sum(1).max()
            row[name + "_bend_px"] = (elbow[1] - (root[1] + tip[1]) / 2) * p.s
            if shot == "S08":
                q = pair[1 - p.b]
                row[name + "_palm_rel_y"] = (tip[1] - q.hip) * p.s
                for joints in p.arms:
                    x, y = joints[2]
                    u = W / p.s - x - 22
                    collar = np.clip((q.hip - y - 63) / 130, 0, 1) ** 2
                    col = (222 if q.b else 235) + q.x - u + collar * (q.hx - q.x) * 0.46
                    assert (
                        u < q.x
                        and trunk(q.b)[round(197 + y - q.hip), round(col), 3] > 127
                    )
                assert row[name + "_arm_ratio"] < 0.78 and row[name + "_bend_px"] > 15
        row["cheek_gap_px"] = int(W - 2 - max(sum(profiles)))
        if shot == "S08":
            assert -6 <= row["cheek_gap_px"] <= 0, (i, row["cheek_gap_px"])
        else:
            assert not (bodies[0] & bodies[1]).any(), i
        last = pair
        yield row
    if shot == "S01":
        assert landings == [
            [(36, 0), (136, 0), (156, 1)],
            [(125, 1), (143, 0), (161, 1), (182, 0)],
        ]
    else:
        assert landings == [[], []]
    print(shot, "plants", landings, flush=True)


def decoded(shot):
    target = OUT / f"{shot}-rig.mp4"
    probe = ["ffprobe", "-v", "error", "-of", "json", "-show_streams", str(target)]
    (stream,) = json.loads(subprocess.check_output(probe))["streams"]
    assert (
        stream["width"],
        stream["height"],
        stream["codec_name"],
        stream["avg_frame_rate"],
        int(stream["nb_frames"]),
    ) == (W, H, "h264", "30/1", COUNTS[shot])
    assert abs(float(stream["duration"]) - COUNTS[shot] / FPS) < 1e-6
    video = cv.VideoCapture(str(target))
    core = lyric(shot)[1] > 242
    previous = None
    sheet = Image.new("RGB", (4 * 405, ((len(PICKS[shot]) + 3) // 4) * 331), "#111b36")
    font = ImageFont.load_default(size=22)
    for i in range(COUNTS[shot]):
        ok, frame = video.read()
        assert ok, i
        gray = cv.cvtColor(frame, cv.COLOR_BGR2GRAY)
        assert abs(video.get(cv.CAP_PROP_POS_MSEC) - i * 1000 / FPS) < 0.3
        row = dict(frame=i)
        if previous is not None:
            diff = cv.absdiff(previous, gray)
            row["mad"] = diff.mean()
            row["actor_box_mad"] = diff[650:1384, 30:1050].mean()
            assert row["actor_box_mad"] > 0
        else:
            row.update(mad="", actor_box_mad="")
        previous = gray
        if shot == "S08":
            for p in poses(shot, i):
                x, y = np.rint((p.arms[1][2] + [22, 0]) * p.s).astype(int)
                if p.b:
                    x = W - 1 - x
                blue, _, red = frame[y - 4 : y + 5, x - 4 : x + 5].mean((0, 1))
                assert red - blue > 48 if p.b else blue > 210, (i, p.b)
        patch = gray[1443:1703][core]
        row["text_luma"] = patch.mean()
        if shot == "S01" or i <= 125:
            row["text_bright_pct"] = 100 * (patch > 214).mean()
            assert row["text_bright_pct"] > 97, (shot, i, row)
        else:
            row["text_bright_pct"] = ""
        if i in PICKS[shot]:
            j = PICKS[shot].index(i)
            x, y = (j % 4) * 405, (j // 4) * 331
            pic = Image.fromarray(cv.cvtColor(frame[575:1415], cv.COLOR_BGR2RGB))
            sheet.paste(pic.resize((405, 315), Image.Resampling.LANCZOS), (x, y))
            d = ImageDraw.Draw(sheet)
            d.rounded_rectangle(
                (x + 4, y + 3, x + 79, y + 31), radius=6, fill="#182343"
            )
            d.text((x + 12, y + 2), f"F{i:03}", font=font, fill="#ffeabd")
        yield row
    assert not video.read()[0]
    video.release()
    # Full frames show the transition and the in-picture typography.
    video = cv.VideoCapture(str(target))
    for j, k in enumerate([0, 65, 133] if shot == "S08" else [0, 136, 301]):
        video.set(cv.CAP_PROP_POS_FRAMES, k)
        ok, frame = video.read()
        assert ok
        if j == 0:
            all_pics = Image.new("RGB", (sheet.width, sheet.height + 976), "#111b36")
            all_pics.paste(sheet, (0, 976))
        pic = Image.fromarray(cv.cvtColor(frame, cv.COLOR_BGR2RGB))
        all_pics.paste(pic.resize((540, 960), Image.Resampling.LANCZOS), (540 * j, 0))
    video.release()
    all_pics.save(OUT / f"{shot}-rig-frames.jpg", quality=93, subsampling=0)


def report(shot, measurements, video):
    assert len(measurements) == len(video) == COUNTS[shot]
    rows = []
    for a, b in zip(measurements, video):
        assert a["frame"] == b["frame"]
        rows.append(
            {
                k: round(float(v), 5) if isinstance(v, (float, np.floating)) else v
                for k, v in (a | b).items()
            }
        )
    if shot == "S08":
        for name, delay in zip(("y", "b"), (0, 5)):
            height = [r[name + "_palm_rel_y"] for r in rows]
            assert (np.argmin(height), np.argmax(height)) == (51 + delay, 60 + delay)
        assert max(np.diff([r["text_luma"] for r in rows[125:]])) < 0
    else:
        # Positive x means forward in either character's local rig.
        for b, steps in enumerate(
            [[(136, 0), (156, 1)], [(125, 1), (143, 0), (161, 1), (182, 0)]]
        ):
            for i, plant in steps:
                p = poses(shot, i)[b]
                for near, (root, _, tip) in enumerate(p.arms):
                    sign = -1 if near == plant else 1
                    assert (tip[0] - root[0]) * p.s * sign > 20, (i, b, near)
    with (OUT / f"{shot}-rig-audit.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(shot)
    for k in rows[0]:
        data = [r[k] for r in rows if r[k] != ""]
        print(k, min(data), max(data))


if __name__ == "__main__":
    for shot in COUNTS:
        report(shot, list(geometry(shot)), list(decoded(shot)))
