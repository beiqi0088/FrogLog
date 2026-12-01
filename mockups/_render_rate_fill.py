# -*- coding: utf-8 -*-
"""复习页底部评分条「铺满」效果图（PIL 渲染，仅出图）。"""
from PIL import Image, ImageDraw, ImageFont, ImageChops

S = 3  # 超采样
REG = "/usr/share/fonts/opentype/noto-cjk-otf/NotoSansCJKsc-Regular.otf"
BOLD = "/usr/share/fonts/opentype/noto-cjk-otf/NotoSansCJKsc-Bold.otf"

PAGE = (201, 224, 240)
CARD = (255, 255, 255)
INK = (42, 38, 34)
MUT = (140, 133, 121)
GREEN = (42, 108, 70)
RED = (217, 83, 79)

RATES = [
    ("重来", "10 分钟", (178, 58, 44), (251, 233, 230)),
    ("困难", "15 分钟", (169, 107, 16), (251, 240, 220)),
    ("记住", "1 天", (42, 108, 70), (231, 242, 234)),
    ("轻松", "1 天", (11, 138, 97), (226, 244, 236)),
]


def F(size, bold=False):
    return ImageFont.truetype(BOLD if bold else REG, int(size * S))


def text(d, xy, s, f, fill, anchor="la"):
    d.text(xy, s, font=f, fill=fill, anchor=anchor)


def panel(mode, title, caption, ch=150):
    W, H = 450, 240
    img = Image.new("RGB", (W * S, H * S), PAGE)
    d = ImageDraw.Draw(img)
    text(d, (20 * S, 12 * S), title, F(15, True), INK)

    cx, cy, cw, r = 20, 46, 410, 20
    d.rounded_rectangle([cx * S, cy * S, (cx + cw) * S, (cy + ch) * S],
                        radius=r * S, fill=CARD)

    # 统计行
    y = (cy + 12) * S
    parts = [("新", "0", MUT), ("学", "4", GREEN), ("复", "0", MUT)]
    fm_l, fm_v = F(12), F(15, True)
    seg = []
    for k, v, c in parts:
        wk = d.textlength(k, font=fm_l)
        wv = d.textlength(v, font=fm_v)
        seg.append((k, v, c, wk, wv))
    gap, dotw = 16 * S, 12 * S
    total = sum(wk + 3 * S + wv for _k, _v, _c, wk, wv in seg) + gap * 2 + dotw * 2
    x = (W * S - total) / 2
    for i, (k, v, c, wk, wv) in enumerate(seg):
        text(d, (x, y), k, fm_l, MUT)
        x += wk + 3 * S
        text(d, (x, y), v, fm_v, c)
        x += wv
        if i < 2:
            text(d, (x + 2 * S, y), "·", F(13, True), (207, 201, 188))
            x += dotw + gap

    top = cy + 44
    if mode == "now":
        row = [cx + 12, top, cw - 24, 48]
        n, gapx, rad = 4, 5, 13
        tw = (row[2] - gapx * (n - 1)) / n
        for i, (name, hint, c, pale) in enumerate(RATES):
            x0 = row[0] + i * (tw + gapx)
            d.rounded_rectangle([x0 * S, top * S, (x0 + tw) * S, (top + 48) * S],
                                radius=rad * S, fill=pale)
            cxx = (x0 + tw / 2) * S
            text(d, (cxx, (top + 15) * S), name, F(16, True), c, anchor="mm")
            text(d, (cxx, (top + 35) * S), hint, F(10.5, True), c, anchor="mm")
        # 红框：红框区里还是一片白
        d.rectangle([cx * S, top * S, (cx + cw) * S, (cy + ch) * S],
                    outline=RED, width=int(1.5 * S))
        text(d, ((cx + cw - 6) * S, (cy + ch - 20) * S), "白边 + 白条",
             F(10, True), RED, anchor="rs")
    elif mode == "fillA":
        group = Image.new("RGBA", img.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(group)
        n = 4
        tw = cw / n
        for i, (name, hint, c, pale) in enumerate(RATES):
            x0 = cx + i * tw
            gd.rectangle([x0 * S, top * S, (x0 + tw) * S, (cy + ch) * S], fill=pale)
            cxx = (x0 + tw / 2) * S
            my = (top + cy + ch) / 2
            text(gd, (cxx, (my - 9) * S), name, F(16, True), c, anchor="mm")
            text(gd, (cxx, (my + 11) * S), hint, F(10.5, True), c, anchor="mm")
        mask = Image.new("L", img.size, 0)
        md = ImageDraw.Draw(mask)
        md.rounded_rectangle([cx * S, top * S, (cx + cw) * S, (cy + ch) * S],
                             radius=r * S, fill=255)
        md.rectangle([cx * S, top * S, (cx + cw) * S, (top + r) * S], fill=255)
        img.paste(group, (0, 0), ImageChops.multiply(mask, group.split()[-1]))
        d = ImageDraw.Draw(img)
    else:  # fillB
        group = Image.new("RGBA", img.size, (0, 0, 0, 0))
        gd = ImageDraw.Draw(group)
        n, gapx, rad = 4, 8, 14
        tw = (cw - gapx * (n - 1)) / n
        for i, (name, hint, c, pale) in enumerate(RATES):
            x0 = cx + i * (tw + gapx)
            gd.rounded_rectangle([x0 * S, top * S, (x0 + tw) * S, (cy + ch) * S],
                                 radius=rad * S, fill=pale)
            cxx = (x0 + tw / 2) * S
            my = (top + cy + ch) / 2
            text(gd, (cxx, (my - 9) * S), name, F(16, True), c, anchor="mm")
            text(gd, (cxx, (my + 11) * S), hint, F(10.5, True), c, anchor="mm")
        mask = Image.new("L", img.size, 0)
        md = ImageDraw.Draw(mask)
        md.rounded_rectangle([cx * S, cy * S, (cx + cw) * S, (cy + ch) * S],
                             radius=r * S, fill=255)
        img.paste(group, (0, 0), ImageChops.multiply(mask, group.split()[-1]))
        d = ImageDraw.Draw(img)

    text(d, (20 * S, (cy + ch + 12) * S), caption, F(10.5), MUT)
    return img.resize((W, H), Image.LANCZOS)


panels = [
    panel("now", "现状 · 红框里大片留白", "四块浮在白卡中间：左右 12px、块间 5px、下方还有一条白边"),
    panel("fillA", "方案 A · 完全铺满（推荐）", "四块贴边零间隙、铺到卡片底部，外侧底角跟随卡片圆角；块高 48", ch=112),
    panel("fillB", "方案 B · 铺满宽度、保留呼吸", "去掉左右与底部白边，块间留 8px，四个圆角保留", ch=112),
]

W, H = panels[0].size
out = Image.new("RGB", (W, H * len(panels) + 8), PAGE)
for i, p in enumerate(panels):
    out.paste(p, (0, i * (H + 4)))
out.save("/workspace/mockups/rate-fill-mock.png")
out.resize((out.width * 2, out.height * 2), Image.LANCZOS).save("/workspace/mockups/rate-fill-mock@2x.png")
print("saved", out.size)
