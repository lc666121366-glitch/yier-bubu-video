"""Decode the final file and compare the finished frames and local joint motion."""

from pathlib import Path
from hashlib import sha256
import subprocess as sp
import json, re
import cv2 as cv
import numpy as np
from chorus_v2 import (
    LINES,
    SHOT,
    FPS,
    subtitle,
    Actor,
    hello,
    orbit,
    bounce,
    talk,
    portraits,
    dream,
    waltz,
    hug,
)
import skia as sk
from unittest.mock import patch

movie = Path("output/xiaojiuwo-chorus-v2.mp4")
EXPECTED = """我还在寻找一个依靠和一个拥抱
谁替我祈祷替我烦恼为我生气为我闹
幸福开始有预兆缘分让我们慢慢紧靠
然后孤单被吞没了无聊变得有话聊有变化了
小酒窝长睫毛是你最美的记号
我每天睡不着想念你的微笑
你不知道你对我多么重要
有了你生命完整的刚好""".splitlines()
assert EXPECTED == [s.replace("\n", "") for s in LINES]
cv.setNumThreads(1)


def check_joints():
    # Log local joint parameters before the common root, camera or world motion.
    # A repeated whole-body slide would give zero for all four angular ranges.
    canvas = sk.Surface(1, 1).getCanvas()
    for i, scene in enumerate(
        [hello, orbit, bounce, talk, portraits, dream, waltz, hug]
    ):
        rows = {"y": [], "b": []}

        def capture(actor, canvas, only=None):
            if only is None:
                rows[actor.key[0]].append(
                    [*actor.arms, *actor.legs, actor.tilt, actor.blink]
                )

        with patch.object(Actor, "draw", capture):
            for j in range(SHOT):
                scene(canvas, 8 * j / SHOT)
        for who, data in rows.items():
            assert len(data) == SHOT
            data = np.array(data)
            span = np.ptp(data, axis=0)
            print(
                i + 1,
                who,
                "arm, leg and head angles (degrees of travel), eye states:",
                np.round(span[:5], 1),
                np.unique(data[:, 5]),
            )
            assert min(span[:5]) > 5 and span[5] > 0
            for start in range(SHOT - FPS + 1):
                angles = np.ptp(data[start : start + FPS, :4], axis=0)
                assert min(angles) > 2, (
                    i,
                    who,
                    start,
                    angles,
                )


def sheet(ims, columns):
    return cv.vconcat(
        [cv.hconcat(ims[j : j + columns]) for j in range(0, len(ims), columns)]
    )


def scan():
    streams = json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(movie)]
        )
    )["streams"]
    v, a = streams
    assert (v["width"], v["height"], v["avg_frame_rate"], v["codec_name"]) == (
        1080,
        1920,
        "24/1",
        "h264",
    )
    assert (a["codec_name"], a["channels"], a["sample_rate"]) == ("aac", 2, "48000")
    assert all(abs(float(s["duration"]) - 46) < 0.002 for s in streams)
    print(movie, movie.stat().st_size, "bytes", sha256(movie.read_bytes()).hexdigest())
    print("1080 × 1920, 24 fps, 46.000 s, AAC stereo 48 kHz")
    cap = cv.VideoCapture(str(movie))
    prev = None
    seen = set()
    changes = []
    sec = []
    stills = []
    n = 0
    masks = []
    score = [[] for i in LINES]
    for i in range(8):
        pixels = subtitle(i).toarray(colorType=sk.kRGBA_8888_ColorType)
        masks.append((pixels[:, :, 1] < 65) & (pixels[:, :, 3] > 250))
    while True:
        ok, f = cap.read()
        if not ok:
            break
        i, j = divmod(n, SHOT)
        gray = cv.cvtColor(f[590:1400, 50:1030], cv.COLOR_BGR2GRAY)
        seen.add(sha256(gray).digest())
        if prev is not None:
            changes.append(
                cv.countNonZero(
                    cv.threshold(cv.absdiff(gray, prev), 10, 255, cv.THRESH_BINARY)[1]
                )
            )
        prev = gray
        score[i].append((f[1441:1708, :, 1][masks[i]] < 140).mean())
        if n % FPS == 0:
            small = cv.resize(f, (225, 400), interpolation=cv.INTER_AREA)
            cv.rectangle(small, (0, 0), (46, 21), (40, 30, 50), -1)
            cv.putText(
                small,
                "%02ds" % (n // FPS),
                (6, 15),
                cv.FONT_HERSHEY_SIMPLEX,
                0.46,
                (255, 255, 255),
                1,
                cv.LINE_AA,
            )
            sec.append(small)
        if j == [78, 6, 56, 31, 34, 104, 89, 116][i]:
            stills.append(cv.resize(f, (405, 720), interpolation=cv.INTER_AREA))
        n += 1
    cap.release()
    print(
        "Frames, distinct action crops, minimum pixels changed by >10 luma levels:",
        n,
        len(seen),
        min(changes),
    )
    assert len(seen) == n == 46 * FPS and min(changes) > 100
    for i, scores in enumerate(score):
        print(
            i + 1,
            EXPECTED[i],
            len(scores),
            "frames, minimum glyph coverage %.2f%%" % (min(scores) * 100),
        )
        assert len(scores) == 138 and min(scores) > 0.966
    assert len(sec) == 46
    Path("work").mkdir(exist_ok=True)
    cv.imwrite(
        "output/seconds-v2.jpg",
        sheet(sec + [np.zeros_like(sec[0])] * 2, 6),
        [cv.IMWRITE_JPEG_QUALITY, 94],
    )
    for i in range(2):
        rows = sec[i * 24 : i * 24 + 24]
        while len(rows) < 24:
            rows.append(np.zeros_like(rows[0]))
        cv.imwrite(
            f"work/seconds{i}.jpg", sheet(rows, 6), [cv.IMWRITE_JPEG_QUALITY, 95]
        )
    cv.imwrite(
        "output/storyboard-v2.jpg", sheet(stills, 4), [cv.IMWRITE_JPEG_QUALITY, 95]
    )
    log = sp.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-i",
            str(movie),
            "-vf",
            "freezedetect=n=-55dB:d=0.25",
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        check=True,
        text=True,
    ).stderr
    assert "freeze_start" not in log
    print("No freeze >= 0.25 s at -55 dB")
    summary = log.split("Summary:")[-1].split("[out#")[0].strip()
    print(summary)
    assert abs(float(re.search(r"I:\s+(-?[\d.]+) LUFS", summary)[1]) + 14) < 0.5


if __name__ == "__main__":
    check_joints()
    scan()
