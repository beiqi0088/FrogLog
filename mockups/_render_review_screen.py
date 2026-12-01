# -*- coding: utf-8 -*-
"""复习页整屏效果图：统计独立卡 + AnkiDroid 实色评分条。"""
from PIL import Image, ImageDraw, ImageFont

S = 3
REG = "/usr/share/fonts/opentype/noto-cjk-otf/NotoSansCJKsc-Regular.otf"
BOLD = "/usr/share/fonts/opentype/noto-cjk-otf/NotoSansCJKsc-Bold.otf"

BG = (201, 224, 240)
INK = (42, 38, 34)
MUT = (140, 133, 121)
DOT = (207, 201, 188)
CARD = (255, 255, 255)
QBG = (252, 239, 241)
ABG = (240, 247, 228)
QTAG = (195, 58, 80)
ATAG = (76, 139, 84)

STATS = [("新", "2", (142, 43, 60)), ("学", "0", (111, 106, 46)), ("复", "2", (139, 107, 82))]
SOLID = [("重来", "1 分钟", (178, 59, 54)), ("困难", "7 分钟", (111, 111, 111)),
         ("记住", "11 分钟", (79, 156, 79)), ("轻松", "4 天", (66, 143, 191))]

Q_TEXT = ["降低期待能带来哪些好处？"]
A_TEXT = ["事情落空的概率会减少很多。当进展超过",
          "预期，人生反而平添一些惊喜——这就是",
          "原文说的「幸福的秘诀」。放下高期待不",
          "是随波逐流，而是把能做的做好、把无法",
          "掌控的放下。"]


def F(size, bold=False):
    return ImageFont.truetype(BOLD if bold else REG, int(size * S))


def text(d, xy, s, f, fill, anchor="la"):
    d.text(xy, s, font=f, fill=fill, anchor=anchor)


def tag(d, x, y, label, color):
    w, h = 78, 26
    d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S], radius=(h / 2 - 2) * S,
                        fill=color)
    text(d, ((x + 16) * S, (y + h / 2) * S), "•", F(12, True), (255, 255, 255), anchor="lm")
    text(d, ((x + 30) * S, (y + h / 2) * S), label, F(12.5, True), (255, 255, 255), anchor="lm")


W, H = 450, 900
img = Image.new("RGB", (W * S, H * S), BG)
d = ImageDraw.Draw(img)

# ---- 顶部标题栏 ----
text(d, (22 * S, 58 * S), "‹", F(30), INK, anchor="lm")
text(d, (56 * S, 58 * S), "第一章 关于人性", F(20, True), INK, anchor="lm")
d.rounded_rectangle([300 * S, 42 * S, 378 * S, 74 * S], radius=16 * S, fill=(246, 226, 230))
text(d, (339 * S, 58 * S), "04:40", F(14, True), (196, 58, 80), anchor="mm")
d.rounded_rectangle([392 * S, 44 * S, 420 * S, 72 * S], radius=7 * S, outline=INK,
                    width=int(1.6 * S))
for i in range(3):
    yy = (52 + i * 7) * S
    d.line([401 * S, yy, 411 * S, yy], fill=INK, width=int(1.4 * S))

# ---- 问题卡 ----
d.rounded_rectangle([24 * S, 108 * S, 426 * S, 268 * S], radius=16 * S, fill=QBG)
tag(d, 40, 124, "问题", QTAG)
text(d, (40 * S, 190 * S), Q_TEXT[0], F(17.5), INK)

# ---- 回答卡 ----
d.rounded_rectangle([24 * S, 286 * S, 426 * S, 566 * S], radius=16 * S, fill=ABG)
tag(d, 40, 302, "回答", ATAG)
for i, line in enumerate(A_TEXT):
    text(d, (40 * S, (352 + i * 32) * S), line, F(17.5), INK)

# ---- 底部：统计独立胶囊卡 ----
sy, sh = 742, 40
d.rounded_rectangle([20 * S, sy * S, 430 * S, (sy + sh) * S], radius=sh / 2 * S, fill=CARD)

fm_l, fm_v = F(11.5), F(15, True)
parts = []
for k, v, c in STATS:
    wk = d.textlength(k, font=fm_l)
    wv = d.textlength(v, font=fm_v)
    parts.append((k, v, c, wk, wv))
gap, dotw = 16 * S, 12 * S
total = sum(wk + 3 * S + wv for _k, _v, _c, wk, wv in parts) + gap * 2 + dotw * 2
x = W * S / 2 - total / 2
yy = (sy + 9) * S
for i, (k, v, c, wk, wv) in enumerate(parts):
    text(d, (x, yy), k, fm_l, MUT)
    x += wk + 3 * S
    text(d, (x, yy), v, fm_v, c)
    x += wv
    if i < 2:
        text(d, (x + 2 * S, yy), "·", F(13, True), DOT)
        x += dotw + gap

# ---- 底部：AnkiDroid 风格实色评分条（全宽） ----
top, bh = 794, 64
n = 4
tw = W / n
for i, (name, hint, c) in enumerate(SOLID):
    x0 = i * tw
    d.rectangle([x0 * S, top * S, (x0 + tw) * S, (top + bh) * S], fill=c)
    cxx = (x0 + tw / 2) * S
    text(d, (cxx, (top + 20) * S), hint, F(11.5), (245, 245, 245), anchor="mm")
    text(d, (cxx, (top + 42) * S), name, F(17, True), (255, 255, 255), anchor="mm")

# ---- 系统手势条 ----
d.rounded_rectangle([170 * S, 884 * S, 280 * S, 890 * S], radius=3 * S, fill=(120, 130, 138))

img.save("/workspace/mockups/review-new-look.png")
img.resize((W * 2, H * 2), Image.LANCZOS).save("/workspace/mockups/review-new-look@2x.png")
print("saved", img.size)
