"""Check the motion study against the original layers and decoded video."""

import json
import subprocess

import cv2 as cv
import numpy as np
import skia as sk

from hug_study import COUNT, FPS, TARGET, H, W, arm, draw, lower_body, poses
from s07_layers import cut_head, trunk


def silhouette(p):
    # Match the compositor in each actor's forward-facing coordinates.
    surface = sk.Surface(1050, 700)
    c = surface.getCanvas()
    c.clear(sk.ColorTRANSPARENT)
    c.translate(p.hx, p.neck)
    c.rotate(p.angle)
    c.scale(-1, 1)
    draw(c, cut_head(p.b), (-400, -540))
    mask = surface.makeImageSnapshot().toarray()[..., 3] > 127
    assert not (mask[0].any() or mask[:, 0].any())
    return np.where(mask, np.arange(mask.shape[1]), -1).max(1)


def check():
    info = subprocess.check_output(
        ["ffprobe", "-v", "error", "-of", "json", "-show_streams", str(TARGET)]
    )
    (stream,) = json.loads(info)["streams"]
    assert (
        stream["width"],
        stream["height"],
        stream["codec_name"],
        stream["avg_frame_rate"],
    ) == (W, H, "h264", f"{FPS}/1")
    assert float(stream["duration"]) == COUNT / FPS <= 3
    video = cv.VideoCapture(str(TARGET))
    last = previous = None
    steps = [[], []]
    starts = [[f.x for f in p.feet] for p in poses(0)]
    ratios = [[], []]
    gaps, deltas = [], []
    press = [[], []]
    for i in range(COUNT):
        ok, bgr = video.read()
        assert ok, i
        gray = cv.cvtColor(bgr, cv.COLOR_BGR2GRAY)
        if previous is not None:
            deltas.append(cv.absdiff(gray, previous).mean())
        previous = gray
        pair = poses(i)
        gaps.append(W - 2 - max(sum(map(silhouette, pair))))
        for b, p in enumerate(pair):
            q = pair[1 - b]
            assert min(f.lift for f in p.feet) == 0
            for j, f in enumerate(p.feet):
                if f.lift or last is None:
                    continue
                old = last[b].feet[j]
                if not old.lift:
                    assert (f.x, f.floor, f.roll) == (old.x, old.floor, 0)
                else:
                    steps[b].append((i, j, f.x - starts[b][j]))
                    starts[b][j] = f.x
            far, body, (x0, y0) = lower_body(p)
            # The visible ankle should form one connected component with the trunk.
            assert (
                cv.connectedComponents((body[..., 3] > 127).astype("uint8"))[0] == 2
            ), (i, b)
            for j, layer in enumerate((far, body)):
                f = p.feet[j]
                if not f.lift:
                    x, y = round(f.x) - x0, f.floor - y0
                    assert layer[y - 4 : y, x - 10 : x + 10, 3].max() > 127
            if i < 53:
                continue
            root, elbow, palm = arm(p, q, True)
            press[b].append(palm[1] - q.hip)
            length = np.linalg.norm(elbow - root) + np.linalg.norm(palm - elbow)
            ratios[b].append(length / (trunk(b)[..., 3] > 127).sum(1).max())
            for near in (True, False):
                # Reproject the back half of each palm into the partner's trunk.
                x, y = arm(p, q, near)[2]
                u = W - x - 22
                collar = np.clip((q.hip - y - 63) / 130, 0, 1) ** 2
                col = (222 if q.b else 235) + q.x - u + collar * (q.hx - q.x) * 0.46
                assert (
                    u < q.x and trunk(q.b)[round(197 + y - q.hip), round(col), 3] > 127
                )
            x, y = np.rint(palm + [22, 0]).astype(int)
            x = W - 1 - x if b else x
            blue, _, red = bgr[y - 5 : y + 6, x - 5 : x + 6].mean((0, 1))
            assert red - blue > 48 if b else blue > 212, (i, b)
        last = pair
    assert not video.read()[0]
    video.release()
    assert min(deltas) > 0
    assert all([j for _, j, _ in row] == [1, 0, 1] for row in steps)
    peaks = [(53 + int(np.argmin(r)), 53 + int(np.argmax(r))) for r in press]
    assert peaks == [(63, 70), (68, 75)]
    print("lift and press", peaks)
    assert max(gaps[53:]) <= 0 and min(gaps) >= -6
    for row in ratios:
        # Below the smallest hold ratio in the S07 reference report.
        assert max(row) < 0.78
    print("steps (frame, near, dx)", steps)
    print("arm/body", [(float(min(r)), float(max(r))) for r in ratios])
    print(
        "cheek contact",
        next(i for i, g in enumerate(gaps) if g <= 0),
        "hold gap",
        min(gaps[53:]),
        max(gaps[53:]),
    )
    print("min frame MAD", min(deltas))


if __name__ == "__main__":
    check()
