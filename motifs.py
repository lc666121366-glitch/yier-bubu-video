"""Small moving props and pencil trails that carry the story between poses."""

import io
from functools import lru_cache
from math import cos, pi, sin

import cairosvg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from puppets import paste

HEART = "M50 89 C39 79 4 58 5 32 C6 8 34 1 50 24 C70 -1 96 10 95 33 C94 55 67 77 50 89Z"
SHAPES = {
    "heart": f'<path d="{HEART}" fill="url(#rose)" stroke="#ea6575" stroke-width="1.7"/><path d="M16 33 Q17 22 28 21" fill="none" stroke="#fff1df" stroke-width="5"/>',
    "star": '<path d="M45 10 Q51 0 57 13 L67 32 L90 36 Q101 38 93 47 L76 63 L80 85 Q82 97 70 91 L50 81 L29 91 Q17 96 20 84 L24 62 L7 45 Q-1 35 13 34 L34 31Z" fill="url(#gold)" stroke="#edaa51" stroke-width="2"/><path d="M45 25 L39 37 L25 40" fill="none" stroke="ivory" stroke-width="4"/>',
    "spark": '<path d="M50 0 Q54 45 87 50 Q54 53 50 100 Q46 53 13 50 Q46 45 50 0" fill="#ffffec"/>',
    "petal": '<path d="M50 88 C-8 43 23 -4 49 23 C69 -10 102 37 50 88" fill="#ffabb0" stroke="#fff0db" stroke-width="3"/>',
    "moon": '<path d="M65 6 C17 -7 -12 54 21 84 C44 106 86 91 96 62 C57 82 24 31 65 6Z" fill="url(#gold)" stroke="#fff6c1" stroke-width="2"/><path d="M17 51 Q15 34 29 24" fill="none" stroke="#fffadc" stroke-width="4"/>',
    "mail": f'<rect x="3" y="18" width="94" height="64" rx="8" fill="#fffbed" stroke="#c68168" stroke-width="3"/><path d="M7 79 L40 49 M92 79 L61 49 M6 21 L46 53 Q51 58 55 53 L94 22" fill="none" stroke="#d5947d" stroke-width="3"/><path d="{HEART}" transform="translate(30 34) scale(.4)" fill="url(#rose)"/>',
    "bubble": '<path d="M38 81 Q5 75 5 48 Q3 14 49 13 Q97 11 96 47 Q94 80 61 80 L34 94Z" fill="#fffdf3" stroke="#bc785c" stroke-width="2.2"/>',
    "note": '<path d="M34 14 L85 5 V69 C76 94 43 75 60 60 Q68 54 76 57 V29 L43 35 V80 C34 105 -4 88 16 70 Q23 65 34 67Z" fill="#9379bd"/>',
    "flower": "".join(
        f'<ellipse cx="50" cy="27" rx="14" ry="23" transform="rotate({60 * j} 50 50)" fill="#fffced"/>'
        for j in range(6)
    )
    + '<circle cx="50" cy="50" r="15" fill="url(#gold)"/>',
}


@lru_cache(None)
def icon(kind):
    body = SHAPES[kind]
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="320" height="320">
    <defs>
    <linearGradient id="rose" x2="0.35" y2="1"><stop stop-color="#ffabb0"/><stop offset="1" stop-color="#f05370"/></linearGradient>
    <linearGradient id="gold" x2="0.35" y2="1"><stop stop-color="#fff5a9"/><stop offset="1" stop-color="#ffbb5d"/></linearGradient>
    </defs><g stroke-linecap="round" stroke-linejoin="round">{body}</g></svg>"""
    pic = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode()))).convert("RGBA")
    if kind in ("heart", "star", "moon", "mail", "bubble"):
        shadow = Image.new("RGBA", pic.size, (173, 69, 55, 0))
        shadow.putalpha(
            pic.getchannel("A").filter(ImageFilter.GaussianBlur(7)).point(lambda a: a * 0.21)
        )
        img = Image.new("RGBA", (360, 360))
        img.alpha_composite(shadow, (20, 29))
        img.alpha_composite(pic, (20, 20))
        return img
    return pic


def stamp(im, kind, x, y, r, angle=0, alpha=1):
    if r < 3 or alpha <= 0.005:
        return
    img = icon(kind)
    s = round(r * img.width / 320)
    img = img.resize((s, s), Image.Resampling.BILINEAR)
    if angle:
        img = img.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    paste(im, img, x, y, alpha)


def smooth(t):
    x = max(0, min(1, t))
    return x * x * (3 - 2 * x)


def heartpath(u, r):
    a = 2 * pi * u
    return (
        540 + r * sin(a) ** 3,
        386 - r * (13 * cos(a) - 5 * cos(2 * a) - 2 * cos(3 * a) - cos(4 * a)) / 16,
    )


def trail(im, points, ink, width=4):
    # Draw smooth, round-ended stitches on a twofold supersampled layer.
    pts = np.array(points)
    lo = np.floor(pts.min(axis=0)).astype(int) - width
    hi = np.ceil(pts.max(axis=0)).astype(int) + width
    layer = Image.new("RGBA", tuple(2 * (hi - lo)))
    draw = ImageDraw.Draw(layer)
    draw.line([tuple(a) for a in 2 * (pts - lo)], ink, width=2 * width, joint="curve")
    layer = layer.resize(tuple(hi - lo), Image.Resampling.LANCZOS)
    im.paste(layer, tuple(lo), layer)


def sky(im, i, t):
    # Drifting petals and independent pin lights.
    for j in range(28):
        z = j * 67.837 + i * 11
        x = (z * 67 + 40 * sin(t * 0.71 + j) + t * 12) % 1210 - 65
        y = (z * 53 + t * (23 + 4 * (j % 6))) % 1360 - 60
        if j % 4 == 0 and i not in (1, 5, 6):
            stamp(im, "petal", x, y, 29 + j % 17, 55 * sin(z + t * 1.7), 0.67)
        else:
            stamp(im, "spark", x, y, (24 + j % 19) * (0.65 + 0.37 * sin(2.9 * t + z)), 0, 0.91)
    if i == 0:

        def flight(s):
            return 538 + 362 * sin(0.93 * s - 1.11) * max(0, 1 - s / 5.4), 399 + 95 * sin(
                1.86 * s + 0.56
            )

        for a in np.arange(0, 1.55, 0.106):
            trail(
                im,
                [flight(t - a - b) for b in (0, 0.025, 0.054)],
                (255, 255, 240, round(244 - 138 * a)),
                5,
            )
        stamp(im, "mail", *flight(t), 154, -16 * cos(t * 1.86))
    elif i == 1:
        for j, (x, l) in enumerate([(130, 240), (320, 362), (540, 435), (760, 362), (950, 240)]):
            a = 0.104 * sin(2.2 * t + j * 0.8)
            xx = x + l * sin(a)
            yy = l * cos(a) + 17 * sin(t * 2 + j)
            trail(im, [(x, -5), (xx, yy)], (255, 246, 209, 221), 4)
            stamp(
                im,
                "star" if j != 2 else "heart",
                xx,
                yy,
                90 if j != 2 else 153,
                14 * sin(t * 2 + j),
            )
    elif i == 2:
        for d in (-1, 1):
            u = smooth((t + 0.1) / 3.35)

            def curl(z, d=d):
                return 540 + d * (565 * (1 - z) + 44 * z), 403 + 80 * sin(
                    2 * pi * z
                ) * d + 21 * cos(t * 2 + z)

            for s in np.arange(0, u, 0.044):
                trail(im, [curl(s), curl(s + 0.021)], (220, 111, 113, 188), 5)
            stamp(im, "heart", *curl(u), 103 - 85 * smooth((t - 3.1) / 0.4), 14 * d * sin(t))
        stamp(
            im,
            "heart",
            540,
            390 + 17 * cos(t * 2),
            178 * smooth((t - 3.03) / 0.6),
            7 * sin(t * 2.6),
        )
    elif i == 3:
        for j, (a, x, y) in enumerate(
            [(0.1, 352, 422), (1.38, 717, 342), (2.82, 385, 335), (4.03, 684, 445)]
        ):
            u = t - a
            r = smooth(u / 0.35) * (1 - smooth((u - 1.7) / 0.43))
            if r:
                xx = x + 18 * sin(2.5 * u)
                yy = y + 37 * cos(2 * u)
                stamp(im, "bubble", xx, yy, 203 * r, (-1) ** j * 10)
                stamp(im, "note" if j < 2 else "heart", xx, yy - 5, 94 * r, 10 * sin(3 * u))
    elif i == 4:
        for j in range(9):
            a = 2 * pi * j / 9 + 0.37 * t
            stamp(
                im,
                "flower" if j % 3 else "spark",
                540 + 231 * cos(a),
                398 + 132 * sin(a),
                66 + 18 * sin(a * 3 + 2 * t),
                -38 * t + j * 68,
            )
        stamp(im, "heart", 540, 403 + 16 * sin(t * 3), 172 + 18 * sin(t * 4.4), 7 * sin(t * 2))
    elif i == 5:
        stamp(im, "moon", 534 + 30 * cos(t), 345 + 15 * sin(t * 1.6), 258, 9 * sin(t))
        for j in range(3):
            u = (t - [0.25, 2.1, 3.54][j]) / 0.96
            if -0.2 < u < 1.6:

                def comet(q, j=j):
                    return 1065 - 1120 * q, 80 + 140 * j + 364 * q

                for n in range(8):
                    trail(
                        im,
                        [comet(u - 0.034 * n), comet(u - 0.034 * (n + 1))],
                        (255, 247, 195, 198 - 25 * n),
                        8 - n,
                    )
                stamp(im, "spark", *comet(u), 101, 27)
        for j in range(3):
            stamp(
                im, "star", 334 + j * 187, 456 - 120 * j + 48 * sin(t * 2 + j), 61, 21 * sin(t + j)
            )
    elif i == 6:
        for j, (a, x, y) in enumerate(
            [(-0.1, 310, 363), (0.94, 783, 445), (2, 491, 277), (3.18, 643, 397), (4.15, 409, 451)]
        ):
            u = (t - a) / 1.92
            if 0 < u < 1:
                for k in range(13):
                    z = 2 * pi * k / 13 + j
                    r = (170 + 28 * (k % 2)) * (1 - (1 - u) ** 3)
                    stamp(
                        im,
                        "spark" if k % 3 else "star",
                        x + r * cos(z),
                        y + r * sin(z) + 89 * u * u,
                        45 * (1 - u**2),
                        k * 25,
                    )
                stamp(im, "heart", x, y - 50 * u, 125 * sin(pi * u) ** 0.54, 16 * cos(4 * u))
    else:
        for j in range(38):
            u = smooth((t - j * 0.057) / 0.36)
            stamp(
                im,
                "flower" if j % 2 else "heart",
                *heartpath(j / 38, 205 + 7 * sin(t * 3)),
                41 * u,
                10 * sin(j + t * 2),
            )
        stamp(
            im,
            "heart",
            540,
            400 + 11 * sin(t * 2.5),
            smooth((t - 1.8) / 0.83) * (156 + 12 * cos(5 * t)),
            6 * sin(3 * t),
        )
    # Small divider between the ground plane and the two lines of type.
    for d in (-1, 1):
        trail(
            im,
            [(540 + d * q, 1381 + 2 * cos(q / 23)) for q in range(35, 137, 4)],
            (176, 100, 93, 123),
            3,
        )
    stamp(im, "heart", 540, 1380, 44 + 4 * sin(4 * t))
