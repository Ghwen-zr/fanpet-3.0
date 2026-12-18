"""生成 3.0 对话气泡资源（四向尾巴）：4 张底板 + 1 张带字版 + 逐字宽度表。

与旧版的区别：
  * 底板按 up / down / left / right 四个方向各画一张，尾巴永远朝着人物；
  * 带字版只画一份（up 向）。文字矩形完全落在实心身体内部（离圆角、高光、
    尾巴都有 ≥4px 余量），运行时把文字行拷贝到任意方向底板上，像素与
    「该方向单独出一张带字版」逐字节相同，所以侧放不会多花 4 倍磁盘。
用法：python -I build_bubbles.py <项目根目录>
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = sys.argv[1]
ASSETS = os.path.join(ROOT, "assets")
BUBBLES = os.path.join(ASSETS, "bubbles")
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"

FONT = ImageFont.truetype(FONT_BOLD, 25)
LH = 35
PAD_X, PAD_Y, TAIL, MARGIN, RAD = 26, 17, 13, 22, 17
TAIL_HALF = 13
TAIL_REL = 0.60          # 侧放时尾巴尖在身体高度上的相对位置（对着头肩）
MAX_W = 300
SIDES = ("up", "down", "left", "right")
BODY_FILL = (28, 15, 24, 240)
LINE_COL = (222, 138, 168, 215)
SHADOW = (0, 0, 0, 130)


def premult(im):
    a = np.array(im, dtype=np.uint16)
    out = np.empty_like(a)
    out[..., 0] = (a[..., 2] * a[..., 3] + 127) // 255
    out[..., 1] = (a[..., 1] * a[..., 3] + 127) // 255
    out[..., 2] = (a[..., 0] * a[..., 3] + 127) // 255
    out[..., 3] = a[..., 3]
    return out.astype(np.uint8).tobytes()


def wrap_text(text, font, max_w):
    lines, cur = [], ""
    for ch in text:
        if cur and font.getlength(cur + ch) > max_w:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def tail_poly(side, bw, bh):
    """尾巴三角形（画布坐标）。bh 是身体高度，不含四周留白。"""
    x0, y0 = MARGIN, MARGIN
    x1, y1 = x0 + bw, y0 + bh
    cx = x0 + bw // 2
    if side == "up":       # 气泡在人物上方 → 尾巴在下边中点，朝下
        return [(cx - TAIL_HALF, y1 - 1), (cx + TAIL_HALF, y1 - 1), (cx + 3, y1 + TAIL - 1)]
    if side == "down":     # 气泡在人物下方 → 尾巴在上边中点，朝上
        return [(cx - TAIL_HALF, y0 + 1), (cx + TAIL_HALF, y0 + 1), (cx + 3, y0 - TAIL + 1)]
    cy = y0 + int(round(bh * TAIL_REL))
    if side == "left":     # 气泡在人物左侧 → 尾巴在右边偏下，朝右
        return [(x1 - 1, cy - TAIL_HALF), (x1 - 1, cy + TAIL_HALF), (x1 + TAIL - 1, cy - 3)]
    # "right"：气泡在人物右侧 → 尾巴在左边偏下，朝左
    return [(x0 + 1, cy - TAIL_HALF), (x0 + 1, cy + TAIL_HALF), (x0 - TAIL + 1, cy - 3)]


def draw_panel(side, w, h, bw, bh):
    m = MARGIN
    x0, y0, x1, y1 = m, m, m + bw, m + bh
    tri = tail_poly(side, bw, bh)
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle([x0 + 2, y0 + 4, x1 - 2, y1 + 4], radius=RAD, fill=SHADOW)
    sd.polygon([(px + 2, py + 4) for px, py in tri], fill=SHADOW)
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(4)))

    body = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    bd.rounded_rectangle([x0, y0, x1, y1], radius=RAD, fill=BODY_FILL)
    bd.polygon(tri, fill=BODY_FILL)
    bd.rounded_rectangle([x0, y0, x1, y1], radius=RAD, outline=LINE_COL, width=2)
    bd.polygon(tri, outline=LINE_COL, width=2)
    bd.line([(x0 + 18, y0 + 3), (x1 - 18, y0 + 3)], fill=(255, 210, 225, 60), width=2)
    canvas.alpha_composite(body)
    return canvas


def draw_text(full, lines):
    d = ImageDraw.Draw(full)
    tx, ty = MARGIN + PAD_X, MARGIN + PAD_Y
    for i, line in enumerate(lines):
        d.text((tx, ty + i * LH), line, font=FONT, fill=(255, 234, 242, 255),
               stroke_width=1, stroke_fill=(52, 20, 34, 255))


def make_bubble(text, idx, cat):
    lines = wrap_text(text, FONT, MAX_W)
    tw = max(FONT.getlength(l) for l in lines)
    bw = int(tw + PAD_X * 2)
    bh = LH * len(lines) + PAD_Y * 2
    w, h = bw + MARGIN * 2, bh + MARGIN * 2
    panels = {}
    for side in SIDES:
        panel = draw_panel(side, w, h, bw, bh)
        name = "bubbles/b%02dp_%s.bin" % (idx, side)
        with open(os.path.join(BUBBLES, os.path.basename(name)), "wb") as f:
            f.write(premult(panel))
        panels[side] = name
        if side == "up":
            full = panel.copy()
            draw_text(full, lines)
            with open(os.path.join(BUBBLES, "b%02d.bin" % idx), "wb") as f:
                f.write(premult(full))
    charx = [[int(round(FONT.getlength(line[:k]))) for k in range(len(line) + 1)] for line in lines]
    return {"text": text, "cat": cat, "file": "bubbles/b%02d.bin" % idx, "panels": panels,
            "w": w, "h": h, "lineH": LH, "textX": MARGIN + PAD_X, "textY": MARGIN + PAD_Y,
            "lines": lines, "charX": charx}


def main():
    meta_path = os.path.join(ASSETS, "meta.json")
    with open(meta_path, encoding="utf-8") as f:
        meta = json.load(f)
    # 台词与分类以现有 meta 为准，保证重建素材后文案一字不差
    old = meta.get("bubbles") or []
    os.makedirs(BUBBLES, exist_ok=True)
    for f in os.listdir(BUBBLES):
        if f.endswith(".bin"):
            os.remove(os.path.join(BUBBLES, f))
    out = [make_bubble(o["text"], i, o["cat"]) for i, o in enumerate(old)]
    meta["bubbles"] = out
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    print("bubbles:", len(out), "files:", len(os.listdir(BUBBLES)))


if __name__ == "__main__":
    main()
