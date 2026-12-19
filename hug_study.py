"""One motion test, in side-sheet pixels. Run from the repository root."""

import subprocess
from functools import lru_cache
from math import cos, pi, radians, sin
from pathlib import Path
from types import SimpleNamespace

import cv2 as cv
import numpy as np
import skia as sk
from scipy.interpolate import PchipInterpolator

from rig_v2 import bitmap
from s07_layers import head, outline, paw, sample, shoe, trunk
from s07_pose import mix, smooth

W, H, GROUND = 1800, 1080, 964
FPS, COUNT = 30, 87
TARGET = Path("output/hug-study.mp4")
# Local +x is forward for both actors. Only the compositor mirrors Bubu.
PATH = PchipInterpolator([0, 4, 16, 30, 44, 51], [407, 400, 502, 646, 710, 720])


def pulse(f, start, peak, end):
    return smooth(start, peak, f) * smooth(end, peak, f)


def stride(f, near):
    x = 343 if near else 461
    floor = GROUND if near else GROUND - 15
    lift = roll = 0
    steps = [(4, 16, 554, 51), (31, 44, 654, 45)] if near else [(17, 30, 783, 66)]
    for start, end, goal, height in steps:
        if f <= start:
            break
        if f >= end:
            x = goal
            continue
        t = (f - start) / (end - start)
        arc = sin(pi * t) ** 1.45
        roll = 19 * sin(2 * pi * t) * arc**0.45
        lift = height * arc
        x += (goal - x) * smooth(0.04, 0.95, t) - 15 * arc * cos(pi * t)
    return SimpleNamespace(x=x, floor=floor, lift=lift, roll=roll)


def actor(frame, b):
    f = frame - 3 * (1 - b)
    feet = [stride(f, n) for n in (False, True)]
    phase = np.interp(f, [4, 16, 30, 44], [0, 1, 2, 3])
    swing = cos(pi * phase)
    open_arm = smooth(16, 35, f)
    close = smooth(32, 51, frame)
    pat = pulse(frame - 5 * b, 55, 63, 70)
    push = pulse(frame - 5 * b, 63, 70, 79)
    settle = pulse(frame, 43, 51, 60)
    breath = sin((frame - 51 - 3 * b) * pi / 19) * smooth(51, 61, frame)
    sway = (1 - 2 * b) * sin((frame - 49) * pi / 23) * smooth(45, 55, frame)
    x = float(PATH(np.clip(f, 0, 51))) + 4 * sway
    bounce = max(foot.lift for foot in feet) * 0.45
    hip = GROUND - 175 + 12 * pulse(f, -2, 4, 10) - bounce + 10 * settle - 4 * breath
    neck = hip - 147 - 6 * b - 5 * sin(pi * open_arm) + 4 * sin(2 * pi * phase)
    angle = 2.4 * swing * (1 - open_arm) - 5 * open_arm - 5 * close + 1.7 * sway
    blink = max(pulse(f, -1, 4, 9), smooth(38, 47, frame - 2 * b))
    turn = round(4 + 29 * smooth(25, 51, frame))
    return SimpleNamespace(**locals())


def poses(frame):
    pair = [actor(frame, b) for b in (0, 1)]
    # Find cheek contact on common scan lines, even during the answering pat.
    profile = []
    for p in pair:
        a = radians(p.angle)
        x, y = outline(p.b)
        profile.append(
            np.interp(
                np.arange(300, 680),
                p.neck + x * sin(a) + y * cos(a),
                x * cos(a) - y * sin(a),
                left=-900,
                right=-900,
            )
        )
    span = max(profile[0] + profile[1])
    gap = 170 * (max(0, 46 - frame) / 26) ** 2
    for p in pair:
        target = (W - span) / 2 + (1 - 2 * p.b) * -12 + 5 * p.sway + 1.5
        target -= gap / 2
        p.hx = mix(p.x + 3 * p.swing, target, smooth(16, 25, frame))
    return pair


def arm(p, q, near):
    """Shoulder travel, projected elbow and wrist; palm follows the partner."""
    lift = p.open_arm
    wrap = smooth(34, 51, p.frame - 2 * p.b)
    level = 2 * p.b - 1 if near else 0
    swing = p.swing * (1 if near else -1)
    root = np.array(
        [
            p.x + mix(-35 if near else 92, 116, lift),
            p.hip + mix(-63, -52 + level * 47, lift) - 9 * p.pat,
        ]
    )
    if not near:
        lift *= 0.68
        root[0] -= 33 * p.open_arm
    angle = mix(pi / 2 - 0.88 * swing, 0.02 + level * 0.18, lift)
    palm = root + mix(87, 146, lift) * np.array([cos(angle), sin(angle)])
    # Anchor past the partner’s centre line and alternate pressure.
    target = np.array(
        [W - q.x + 9 - 5 * p.push, q.hip - 40 + level * 54 - 14 * p.pat + 3 * p.push]
    )
    palm += wrap * (target - palm)
    axis = palm - root
    length = np.linalg.norm(axis)
    drop = min(
        6 + 13 * lift + (16 - 4 * level) * wrap + 11 * p.pat - 9 * p.push,
        length**2 / 550,
    )
    elbow = root + 0.5 * axis + np.array([-axis[1], axis[0]]) * (drop / length)
    return root, elbow, palm


def sleeve(b, joints, press=0, shoulder_allowance=72):
    """Skin the original U-shaped paw along a bent arm, with a deformable tip."""
    root, elbow, palm = joints
    x0, y0 = np.floor(np.min(joints, axis=0) - 98).astype(int)
    x1, y1 = np.ceil(np.max(joints, axis=0) + 75).astype(int)
    y, x = np.mgrid[y0:y1, x0:x1].astype("f")
    x -= root[0]
    y -= root[1]
    ax, ay = map(float, palm - root)
    bx, by = map(float, 4 * (elbow - (root + palm) / 2))
    t = np.clip((x * ax + y * ay) / (ax * ax + ay * ay), 0, 1)
    for _ in range(7):
        dx, dy = x - t * (ax + (1 - t) * bx), y - t * (ay + (1 - t) * by)
        u, v = ax + (1 - 2 * t) * bx, ay + (1 - 2 * t) * by
        along = (dx * u + dy * v) / (u * u + v * v)
        t = np.clip(t + along, 0, 1)
    speed = np.hypot(u, v)
    across = (dy * u - dx * v) / speed
    along = along * speed
    a = paw(b)
    seam = len(a) - 66
    width = 0.94 if b else 0.98
    # A short compression at the end of the pat flattens the contact edge.
    line = (
        seam * np.maximum(0, 4 * t - 3)
        + np.maximum(0, along) * (1 + 0.16 * press) / width
    )
    width *= 1 + 0.06 * press * np.clip(3 * t - 2, 0, 1)
    layer = sample(a, 82 + across / width, line)
    # Open shoulder. Round the two ends of the ink separately and let the
    # uninked coat bleed into the torso behind them.
    root_y = t * speed + np.minimum(along, 0)
    # On the high arm carry the upper stroke back under the scarf.
    join = smooth(110, 185, ax) * (not b)
    edge = root_y + shoulder_allowance * join * np.clip((12 - across) / 43, 0, 1)
    cap = np.hypot(np.maximum(0, 6 - edge), np.abs(across) - 53)
    fade = np.maximum(
        np.clip((edge + 15) / 20, 0, 1) * (np.abs(across) < 46),
        np.clip(6.8 - cap, 0, 1),
    )
    alpha = layer[..., 3]
    # Continue the original side stroke around each rounded end.
    end = (edge < 6) & (cap < 7)
    layer[end, :3] = a[0, 28, :3]
    layer[(edge < 6) & ~end, :3] = a[0, 82, :3]
    alpha[:] = np.where(edge < 6, 255 * fade, alpha)
    # Filtering in premultiplied space keeps clipped outline pixels from
    # bleeding into the transparent half of the shoulder.
    color = cv.GaussianBlur(layer[..., :3] * alpha[..., None].astype("f"), (5, 5), 0.78)
    alpha[:] = cv.GaussianBlur(alpha, (5, 5), 0.78)
    layer[..., :3] = np.clip(color / np.maximum(alpha[..., None], 1), 0, 255)
    return layer, (x0, y0)


def leg(p, near, x, y):
    """Bind the upper shin to the hip and preserve the sole around its pivot."""
    f = p.feet[near]
    a = radians(f.roll)
    dx, dy = x - f.x, y - f.floor + f.lift
    foot_x = dx * cos(a) + dy * sin(a)
    foot_y = dy * cos(a) - dx * sin(a)
    hip_x = p.x + (-60 if near else 60)
    blend = np.clip((-dy - 20) / 148, 0, 1)
    blend = 0.60 * blend + 0.40 * blend * blend * (3 - 2 * blend)
    offset = foot_x + blend * (x - hip_x - foot_x)
    tex = shoe(p.b)
    leg = sample(
        tex, 92 - offset / 0.86, np.maximum(54, 154 + foot_y + blend * (dy - foot_y))
    )
    # The source shoe borders white paper. Replace only the antialiasing
    # fringe with the ink sampled from the same ankle.
    leg[leg[..., 3] < 220, :3] = tex[67, 17, :3]
    leg = cv.GaussianBlur(leg, (5, 5), 0.7)
    leg[y < p.hip - 30] = 0
    return leg


def lower_body(p):
    """Join the near shin and belly at their outer contour, below the tail."""
    x0, y0 = round(p.x) - 300, round(p.hip) - 200
    y, x = np.mgrid[y0 : y0 + 420, x0 : x0 + 600].astype("f")
    # Follow the neck with the upper chest while the pelvis finishes its step.
    collar = np.clip((p.hip - y - 63) / 130, 0, 1) ** 2
    body = sample(
        trunk(p.b),
        (222 if p.b else 235) + p.x - x + collar * (p.hx - p.x) * 0.46,
        197 + y - p.hip,
    )
    far = leg(p, False, x, y)
    near = leg(p, True, x, y)
    # Remove ink lying inside the union. Retain original boot and toes.
    inside = cv.distanceTransform((body[..., 3] > 127).astype("uint8"), cv.DIST_L2, 5)
    sole = p.feet[1].floor - p.feet[1].lift
    depth = cv.distanceTransform((near[..., 3] > 127).astype("uint8"), cv.DIST_L2, 5)
    erase = np.clip((inside - 13) / 3, 0, 1) * np.clip((sole - y - 39) / 12, 0, 1)
    shaft = np.clip((depth - 15) / 4, 0, 1)
    alpha = near[..., 3] / 255
    alpha *= (1 - erase * (1 - shaft)) * np.clip((y - p.hip + 36) / 30, 0, 1)
    weight = alpha[..., None]
    body[..., :3] = body[..., :3] * (1 - weight) + near[..., :3] * weight
    body[..., 3] = np.maximum(body[..., 3], alpha * 255)
    return far, body, (x0, y0)


@lru_cache(None)
def backdrop():
    y, x = np.mgrid[:H, :W].astype("f")
    r = np.hypot((x - W / 2) / W, (y - 450) / H)
    color = np.array([255, 246, 226]) - r[..., None] * [24, 44, 25]
    color += np.clip((y[..., None] - 710) / 295, 0, 1) * [-19, -5, 10]
    color += np.random.default_rng(12).normal(0, 0.92, (H, W, 1))
    return bitmap(np.dstack((color, np.full_like(x, 255))).clip(0, 255).astype("uint8"))


def shadow(c, x, y, w, h, opacity):
    c.save()
    c.translate(float(x), float(y))
    c.scale(w, h)
    colors = [
        sk.ColorSetARGB(round(opacity * k), 83, 36, 54) for k in (1, 0.62, 0.15, 0)
    ]
    shader = sk.GradientShader.MakeRadial((0, 0), 1, colors, [0, 0.36, 0.73, 1])
    c.drawCircle(0, 0, 1, sk.Paint(Shader=shader))
    c.restore()


def draw(c, layer, origin, shade=0, cast=0):
    paint = sk.Paint(AntiAlias=True)
    if cast:
        paint.setImageFilter(
            sk.ImageFilters.DropShadow(0, 5, 5, 5, sk.ColorSetARGB(cast, 65, 24, 36))
        )
    if shade:
        layer[..., :3] = layer[..., :3] * (1 - shade)
    c.drawImage(
        bitmap(layer),
        *map(float, origin),
        sk.SamplingOptions(sk.FilterMode.kLinear),
        paint,
    )


def render(frame):
    pair = poses(frame)
    surface = sk.Surface(W, H)
    c = surface.getCanvas()
    c.drawImage(backdrop(), 0, 0)
    for stage in range(5):
        for p in pair[::-1] if stage == 3 else pair:
            q = pair[1 - p.b]
            c.save()
            if p.b:
                c.translate(W, 0)
                c.scale(-1, 1)
            if stage == 0:
                shadow(c, p.x, GROUND - 4, 296, 39, 52)
                for f in p.feet:
                    k = 1 - smooth(0, 57, f.lift)
                    shadow(c, f.x, f.floor, 130, 23, 45 + 55 * k)
                    shadow(c, f.x, f.floor, 89, 10, 137 * k)
            elif stage == 1:
                draw(c, *sleeve(p.b, arm(p, q, False)), shade=0.13)
            elif stage == 2:
                far, body, origin = lower_body(p)
                draw(c, far, origin, shade=0.14)
                draw(c, body, origin)
            elif stage == 3:
                joints = arm(p, q, True)
                layer, origin = sleeve(p.b, joints, p.push)
                # Restrict contact shadow to the lower edge and the palm.
                shade = np.zeros_like(layer)
                shade[..., :3] = (69, 26, 32)
                y, x = np.indices(layer.shape[:2], dtype="f")
                rx, ry = joints[0] - origin
                distance = np.hypot(x - rx, y - ry)
                shade[..., 3] = cv.GaussianBlur(layer[..., 3], (25, 25), 5) * np.clip(
                    (distance - 70) / 280, 0, 0.29
                )
                draw(c, shade, (origin[0], origin[1] + 5))
                draw(c, layer, origin)
            else:
                c.translate(p.hx, p.neck)
                c.rotate(p.angle)
                c.scale(-1, 1)
                draw(c, head(p.b, p.blink, p.turn), (-400, -540), cast=66)
            c.restore()
    return surface.makeImageSnapshot().toarray(colorType=sk.kRGBA_8888_ColorType)


def main():
    tmp = Path("work") / TARGET.name
    tmp.parent.mkdir(exist_ok=True)
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgba",
        "-s",
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "pipe:0",
        "-c:v",
        "libx264",
        "-crf",
        "13",
        "-threads",
        "4",
        "-vf",
        "scale=out_color_matrix=bt709,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_primaries",
        "bt709",
        "-color_trc",
        "bt709",
        "-movflags",
        "+faststart",
        str(tmp),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as proc:
        for frame in range(COUNT):
            proc.stdin.write(render(frame).tobytes())
    if proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, args)
    tmp.replace(TARGET)


if __name__ == "__main__":
    main()
