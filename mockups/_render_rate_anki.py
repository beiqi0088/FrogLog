# -*- coding: utf-8 -*-
"""复习页底部新样式效果图：统计单独成卡 + AnkiDroid 风格实色评分条。"""
from PIL import Image, ImageDraw, ImageFont

S = 3
REG = "/usr/share/fonts/opentype/noto-cjk-otf/NotoSansCJKsc-Regular.otf"
BOLD = "/usr/share/fonts/opentype/noto-cjk-otf/NotoSansCJKsc-Bold.otf"

PAGE = (201, 224, 240)
CARD = (255, 255, 255)
INK = (42, 38, 34)
MUT = (140, 133, 121)
DOT = (207, 201, 188)

# 当前浅色块（现状）
PASTEL = [
    ("重来", "1 分钟", (178, 58, 44), (251, 233, 230)),
    ("困难", "7 分钟", (169, 107, 16), (251, 240, 220)),
    ("记住", "11 分钟", (42, 108, 70), (231, 242, 234)),
    ("轻松", "4 天", (11, 138, 97), (226, 244, 236)),
]
# AnkiDroid 风格实色块
SOLID = [
    ("重来", "1 分钟", (178, 59, 54)),
    ("困难", "7 分钟", (111, 111, 111)),
    ("记住", "11 分钟", (79, 156, 79)),
    ("轻松", "4 天", (66, 143, 191)),
]
STATS = [("新", "2", (142, 43, 60)), ("学", "0", (111, 106, 46)), ("复", "2", (139, 107, 82))]


def F(size, bold=False):
    return ImageFont.truetype(BOLD if bold else REG, int(size * S))


def text(d, xy, s, f, fill, anchor="la"):
    d.text(xy, s, font=f, fill=fill, anchor=anchor)


def draw_stats(d, cx, y):
    fm_l, fm_v = F(11.5), F(15, True)
    parts = []
    for k, v, c in STATS:
        wk = d.textlength(k, font=fm_l)
        wv = d.textlength(v, font=fm_v)
        parts.append((k, v, c, wk, wv))
    gap, dotw = 16 * S, 12 * S
    total = sum(wk + 3 * S + wv for _k, _v, _c, wk, wv in parts) + gap * 2 + dotw * 2
    x = cx - total / 2
    y = y * S
    for i, (k, v, c, wk, wv) in enumerate(parts):
        text(d, (x, y), k, fm_l, MUT)
        x += wk + 3 * S
        text(d, (x, y), v, fm_v, c)
        x += wv
        if i < 2:
            text(d, (x + 2 * S, y), "·", F(13, True), DOT)
            x += dotw + gap


def panel(mode, title, caption):
    W, H = 450, 204
    img = Image.new("RGB", (W * S, H * S), PAGE)
    d = ImageDraw.Draw(img)
    text(d, (20 * S, 12 * S), title, F(15, True), INK)

    cx, cw, r = 20, 410, 20
    cy = 46
    if mode == "now":
        ch = 112
        d.rounded_rectangle([cx * S, cy * S, (cx + cw) * S, (cy + ch) * S],
                            radius=r * S, fill=CARD)
        draw_stats(d, W / 2 * S, cy + 12)
        top = cy + 44
        n, gapx = 4, 0
        tw = (cw - gapx * (n - 1)) / n
        for i, (name, hint, c, pale) in enumerate(PASTEL):
            x0 = cx + i * (tw + gapx)
            r0 = r if i == 0 else (r if i == n - 1 else 0)
            if i == 0 or i == n - 1:
                # 只保留外侧下角圆角：先整块圆角，再把上/内侧的圆角补方
                d.rounded_rectangle([x0 * S, top * S, (x0 + tw) * S, (cy + ch) * S],
                                    radius=r0 * S, fill=pale)
                d.rectangle([x0 * S, top * S, (x0 + tw) * S, (top + r) * S], fill=pale)
                if i == 0:
                    d.rectangle([(x0 + tw - r) * S, top * S, (x0 + tw) * S, (cy + ch) * S], fill=pale)
                else:
                    d.rectangle([x0 * S, top * S, (x0 + r) * S, (cy + ch) * S], fill=pale)
            else:
                d.rectangle([x0 * S, top * S, (x0 + tw) * S, (cy + ch) * S], fill=pale)
            cxx = (x0 + tw / 2) * S
            my = (top + cy + ch) / 2
            text(d, (cxx, (my - 9) * S), name, F(16, True), c, anchor="mm")
            text(d, (cxx, (my + 11) * S), hint, F(10.5, True), c, anchor="mm")
        # 红框标注「统计行被包在卡片里」
        d.rectangle([cx * S, cy * S, (cx + cw) * S, (top - 6) * S],
                    outline=(217, 83, 79), width=int(1.5 * S))

    elif mode == "new":
        # 1) 统计单独成一张白卡
        sh = 40
        d.rounded_rectangle([cx * S, cy * S, (cx + cw) * S, (cy + sh) * S],
                            radius=sh / 2 * S, fill=CARD)
        draw_stats(d, W / 2 * S, cy + 9)

        # 2) 下面全宽实色评分条（AnkiDroid 风格）
        top = cy + sh + 12
        bh = 64
        n = 4
        tw = W / n
        for i, (name, hint, c) in enumerate(SOLID):
            x0 = i * tw
            d.rectangle([x0 * S, top * S, (x0 + tw) * S, (top + bh) * S], fill=c)
            cxx = (x0 + tw / 2) * S
            text(d, (cxx, (top + 20) * S), hint, F(11.5), (255, 255, 255, 220), anchor="mm")
            text(d, (cxx, (top + 42) * S), name, F(17, True), (255, 255, 255), anchor="mm")

    text(d, (20 * S, (H - 26) * S), caption, F(10.5), MUT)
    return img.resize((W, H), Image.LANCZOS)


panels = [
    panel("now", "现状 · 统计被包在白色评分卡里",
          "白卡顶部是统计行，下面是浅色块；整条看起来是一张卡"),
    panel("new", "新效果 · 统计独立成卡 + AnkiDroid 实色评分条",
          "统计单独一张白色胶囊卡；下方四块实色、方角、全宽、无间隙，时间在上、档位在下"),
]
W, H = panels[0].size
out = Image.new("RGB", (W, H * len(panels) + 6), PAGE)
for i, p in enumerate(panels):
    out.paste(p, (0, i * (H + 3)))
out.save("/workspace/mockups/rate-anki-mock.png")
out.resize((out.width * 2, out.height * 2), Image.LANCZOS).save(
    "/workspace/mockups/rate-anki-mock@2x.png")
print("saved", out.size)
