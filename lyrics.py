"""One couplet per shot. Newlines only affect screen layout."""

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter, ImageFont

LINES = [
    "我还在寻找\n一个依靠和一个拥抱",
    "谁替我祈祷替我烦恼\n为我生气为我闹",
    "幸福开始有预兆\n缘分让我们慢慢紧靠",
    "然后孤单被吞没了\n无聊变得有话聊有变化了",
    "小酒窝长睫毛\n是你最美的记号",
    "我每天睡不着\n想念你的微笑",
    "你不知道\n你对我多么重要",
    "有了你\n生命完整的刚好",
]
FPS, SHOT, Y = 24, 138, 1420


@lru_cache(None)
def caption(i):
    font = ImageFont.truetype("fonts/Chorus.ttf", 70)
    mask = Image.new("L", (1080, 244))
    draw = ImageDraw.Draw(mask)
    for row, line in enumerate(LINES[i].splitlines()):
        for col, c in enumerate(line):
            x = 540 + (col - (len(line) - 1) / 2) * 74
            draw.text((x, 68 + 102 * row), c, 255, font=font, anchor="mm", stroke_width=1)
    edge = mask.filter(ImageFilter.MaxFilter(9))
    halo = edge.filter(ImageFilter.GaussianBlur(10))
    card = Image.new("RGBA", mask.size, (255, 250, 242, 0))
    card.putalpha(halo.point(lambda v: v * 0.77))
    card.paste((255, 251, 242, 246), (0, 0, *mask.size), edge)
    card.paste((85, 48, 46, 255), (0, 0, *mask.size), mask)
    return card
