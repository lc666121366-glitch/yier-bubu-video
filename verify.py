"""Decode the delivery file, check motion and match the actual caption pixels."""

import json
import subprocess as sp
from hashlib import sha256

import cv2 as cv
import numpy as np

from lyrics import FPS, LINES, SHOT, Y, caption

EXPECTED = """我还在寻找一个依靠和一个拥抱
谁替我祈祷替我烦恼为我生气为我闹
幸福开始有预兆缘分让我们慢慢紧靠
然后孤单被吞没了无聊变得有话聊有变化了
小酒窝长睫毛是你最美的记号
我每天睡不着想念你的微笑
你不知道你对我多么重要
有了你生命完整的刚好""".splitlines()
assert EXPECTED == [s.replace("\n", "") for s in LINES]
name = "output/xiaojiuwo-chorus.mp4"
cv.setNumThreads(1)
streams = json.loads(
    sp.check_output(["ffprobe", "-v", "error", "-show_streams", "-of", "json", name])
)["streams"]
v, a = streams
assert (v["width"], v["height"], v["r_frame_rate"]) == (1080, 1920, "24/1")
assert (a["codec_name"], a["channels"], a["sample_rate"]) == ("aac", 2, "48000")
assert all(abs(float(s["duration"]) - 46) < 0.002 for s in streams)
print("1080 × 1920, 24 fps, 46.000 s, AAC stereo 48 kHz")
vid = cv.VideoCapture(name)
last = None
motion = []
scores = [[] for _ in LINES]
content = set()
n = 0
while True:
    ok, frame = vid.read()
    if not ok:
        break
    i, j = divmod(n, SHOT)
    # Test the central action area separately, excluding the moving sky and lyrics.
    crop = frame[640:1290, 40:1040]
    gray = cv.cvtColor(crop, cv.COLOR_BGR2GRAY)
    content.add(sha256(gray).digest())
    if last is not None:
        motion.append(
            cv.countNonZero(cv.threshold(cv.absdiff(gray, last), 10, 255, cv.THRESH_BINARY)[1])
        )
    last = gray
    if 6 <= j <= SHOT - 6:
        text = frame[Y : Y + 244, :, 1]
        alpha = np.asarray(caption(i))
        ink = (alpha[:, :, 0] < 130) & (alpha[:, :, 3] > 200)
        # Match dark strokes against the same locally typeset glyph mask.
        scores[i].append(float((text[ink] < 146).mean()))
    n += 1
vid.release()
assert n == FPS * 46 == len(content)
print("Unique decoded character regions:", len(content), "of", n)
print("Minimum number of changed pixels in consecutive regions (delta > 10):", min(motion))
assert min(motion) > 100
for i, row in enumerate(scores):
    print(f"{i + 1} {EXPECTED[i]}  {len(row)} frames, worst ink coverage {min(row):.2%}")
    assert min(row) > 0.966
log = sp.run(
    [
        "ffmpeg",
        "-hide_banner",
        "-nostats",
        "-i",
        name,
        "-vf",
        "freezedetect=n=-55dB:d=0.5",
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
print("No freeze ≥ 0.5 seconds at -55 dB")
print(log.split("Summary:")[-1].split("[out#")[0].strip())
