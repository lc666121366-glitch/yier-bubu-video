"""Read-only inventory by default. A silent conform requires an approved S07 replacement."""

import argparse
import csv
import json
import subprocess as sp
from fractions import Fraction
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from lyrics import LINES

cv.setNumThreads(1)


def windows():
    with open("docs/xiaojiuwo/vocal-cues.csv", encoding="utf-8-sig") as src:
        rows = list(csv.reader(src))[1:]
    start = int(rows[0][10])
    last = 0
    for i in range(1, 9):
        cue = [r for r in rows if r[0] == f"S{i:02}"]
        if "".join(r[2] for r in cue) != LINES[i - 1].replace("\n", ""):
            raise ValueError(f"S{i:02} 歌词与逐字表不一致")
        a, b = int(cue[0][10]), int(cue[0][11])
        p, q = [((t - start) * 30 + 500) // 1000 for t in (a, b)]
        if p != last or q - p != int(cue[0][9]):
            raise ValueError("逐字表与总帧界不符")
        last = q
        yield i, dict(
            in_ms=a, tail_ms=int(cue[-1][4]), out_ms=b, first=p, end=q, target=q - p
        )


def caption_core(i):
    # Independently typeset only the glyph cores. S07 has an extra phrase gap.
    mask = Image.new("L", (1080, 244))
    draw = ImageDraw.Draw(mask)
    font = ImageFont.truetype("fonts/Chorus.ttf", 70)
    lines = LINES[i - 1].splitlines() if i < 7 else [LINES[i - 1].replace("\n", "")]
    for j, line in enumerate(lines):
        for k, ch in enumerate(line):
            x = 540 + (k - (len(line) - 1) / 2) * (74 if i < 7 else 78)
            if i == 7:
                x += -9 if k < 4 else 9
            y = 119 + (j - (len(lines) - 1) / 2) * 102
            draw.text((x, y), ch, font=font, fill=255, anchor="mm", stroke_width=1)
    return np.asarray(mask) > 246


def inspect(path, i):
    data = json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(path)]
        )
    )
    streams = data["streams"]
    (v,) = [s for s in streams if s["codec_type"] == "video"]
    audio = [s["codec_name"] for s in streams if s["codec_type"] == "audio"]
    meta = dict(
        size=f'{v["width"]}x{v["height"]}',
        fps=v["avg_frame_rate"],
        duration=float(v["duration"]),
        audio=",".join(audio) or "无",
    )
    if meta["size"] != "1080x1920" or Fraction(meta["fps"]) != 30:
        raise ValueError(str(meta))
    mask = caption_core(i)
    cap = cv.VideoCapture(str(path))
    scores = []
    while True:
        ok, img = cap.read()
        if not ok:
            break
        if abs(cap.get(cv.CAP_PROP_POS_MSEC) - len(scores) * 1000 / 30) > 0.2:
            raise ValueError("非连续 30 fps 时间戳")
        gray = cv.cvtColor(img[1454:1698], cv.COLOR_BGR2GRAY)
        scores.append(float((gray[mask] > 214).mean()))
    cap.release()
    n = len(scores)
    if n != int(v["nb_frames"]) or abs(n / 30 - meta["duration"]) > 0.001:
        raise ValueError("解码长度异常")
    # The last eight frames of S08 intentionally dissolve the type.
    core = scores[:-8] if i == 8 else scores
    meta.update(frames=n, checked=len(core), min_caption_pct=round(100 * min(core), 3))
    if i == 8:
        meta["fade"] = scores[-1] < 0.05 and all(
            a >= b for a, b in zip(scores[-9:], scores[-8:])
        )
    return meta


def conform(paths, out):
    # Independent video decoders with one time base. No source audio, handles or dissolves.
    args = ["ffmpeg", "-v", "error", "-n"]
    for path in paths:
        args += ["-i", str(path)]
    graph = ";".join(f"[{j}:v:0]setsar=1,settb=1/30,setpts=N[v{j}]" for j in range(8))
    graph += (
        ";"
        + "".join(f"[v{j}]" for j in range(8))
        + "concat=n=8:v=1:a=0,settb=1/30,setpts=N[v]"
    )
    sp.run(
        [
            *args,
            "-filter_complex",
            graph,
            "-map",
            "[v]",
            "-an",
            "-r",
            "30",
            "-c:v",
            "libx264",
            "-crf",
            "14",
            "-pix_fmt",
            "yuv420p",
            "-colorspace",
            "bt709",
            "-color_trc",
            "bt709",
            "-color_primaries",
            "bt709",
            "-movflags",
            "+faststart",
            str(out),
        ],
        check=True,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--approved-s07", type=Path, help="经母带校准、重排并验收的 S07 文件"
    )
    parser.add_argument(
        "--silent-out", type=Path, help="显式生成新的无声检查版，任一缺口会阻断"
    )
    args = parser.parse_args()
    paths = []
    ready = True
    for i, window in windows():
        path = Path(f"output/S{i:02}-rig.mp4")
        if i == 7 and args.approved_s07:
            path = args.approved_s07
        paths.append(path)
        row = dict(shot=f"S{i:02}", path=str(path), **window)
        issues = []
        if not path.is_file():
            issues.append("待产出")
        else:
            try:
                row.update(inspect(path, i))
                if row["frames"] != window["target"]:
                    issues.append("帧数与原曲窗口不符")
                if row["min_caption_pct"] < 98 or not row.get("fade", True):
                    issues.append("复核字幕")
                if i == 7 and not args.approved_s07:
                    issues.append("样片待母带校准")
            except (ValueError, KeyError, sp.CalledProcessError) as err:
                issues.append(str(err))
        row["issues"] = issues
        print(json.dumps(row, ensure_ascii=False), flush=True)
        ready = ready and not issues
    if not ready:
        raise SystemExit(2)
    if args.silent_out:
        conform(paths, args.silent_out)


if __name__ == "__main__":
    main()
