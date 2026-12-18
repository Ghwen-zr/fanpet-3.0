"""梵桌宠 3.0 资产构建：吧台场景 + 全部动作帧 + 对话气泡 + 图标。

用法（保持脚本在解压目录之外，路径由参数传入）：
    python -I build_v2.py <图片目录> <hooray_cut.png> <发布根目录> <旧assets目录>
"""
import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# --------------------------------------------------------------------- paths
IMG = sys.argv[1]
HOORAY = sys.argv[2]
ROOT = sys.argv[3]
OLD = sys.argv[4]
ASSETS = os.path.join(ROOT, "assets")
VIEWS = os.path.join(ASSETS, "views")
BUBBLES = os.path.join(ASSETS, "bubbles")
PREVIEW = os.path.join(ROOT, "预览")

S = 2
W, H = 700, 560
COUNTER_TOP = 418
COUNTER_FRONT = 444
CHAR_H = 436
CHAR_BOTTOM = 448

CHEERS = "T_FAM_CHEERS_A_TYPEA_T_FAM_CHEERS_A_TYPEA_"
WIN_B = "T_FAM_WIN_A_TYPEA_BACK_T_FAM_WIN_A_TYPEA_BACK_"
WIN_F = "T_FAM_WIN_A_TYPEA_FRONT_T_FAM_WIN_A_TYPEA_FRONT_"
RESA_F = "T_FAM_RESULT_A_TYPEA_01_FRONT_T_FAM_RESULT_A_TYPEA_01_FRONT_"
RESA_B = "T_FAM_RESULT_A_TYPEA_01_BACK_T_FAM_RESULT_A_TYPEA_01_BACK_"
RESC_F = "T_FAM_RESULT_A_TYPEC_01_FRONT_T_FAM_RESULT_A_TYPEC_01_FRONT_"
RESC_B = "T_FAM_RESULT_A_TYPEC_01_BACK_T_FAM_RESULT_A_TYPEC_01_BACK_"
STAND1 = "T_FAM_STAND_T_FAM_STAND1_I_TYPEA"

FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"
FONT_UI = r"C:\Windows\Fonts\msyh.ttc"


# ------------------------------------------------------------------ helpers
def load(name):
    im = Image.open(os.path.join(IMG, name + ".png")).convert("RGBA")
    a = np.array(im)
    alpha = a[..., 3].copy()
    alpha[alpha <= 10] = 0
    a[..., 3] = alpha
    return Image.fromarray(a, "RGBA")


def premult(im):
    a = np.asarray(im, dtype=np.uint16)
    out = np.empty_like(a)
    out[..., 0] = (a[..., 2] * a[..., 3] + 127) // 255
    out[..., 1] = (a[..., 1] * a[..., 3] + 127) // 255
    out[..., 2] = (a[..., 0] * a[..., 3] + 127) // 255
    out[..., 3] = a[..., 3]
    return out.astype(np.uint8).tobytes()


def glow(size, center, radius, color, strength=255):
    w, h = size
    layer = Image.new("RGBA", (max(1, w // 4), max(1, h // 4)), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy, r = center[0] / 4, center[1] / 4, max(2, radius / 4)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (strength,))
    layer = layer.filter(ImageFilter.GaussianBlur(r * 0.5))
    return layer.resize(size, Image.LANCZOS)


def make_backdrop():
    w, h = W * S, H * S
    bg = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    d = ImageDraw.Draw(bg)
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=(int(34 - 16 * t), int(23 - 11 * t), int(29 - 13 * t), 255))

    rnd = random.Random(5)
    for x in range(0, w, int(52 * S)):
        d.line([(x, 0), (x, COUNTER_TOP * S)], fill=(19, 13, 17, 110), width=S)
        d.line([(x + 2, 0), (x + 2, COUNTER_TOP * S)], fill=(46, 32, 36, 70), width=1)
    grain = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grain)
    for _ in range(160):
        x = rnd.randrange(0, w)
        gd.line([(x, 0), (x + rnd.randrange(-8, 8), COUNTER_TOP * S)],
                fill=(104, 72, 66, rnd.randrange(4, 12)), width=1)
    bg.alpha_composite(grain)

    bg.alpha_composite(glow((w, h), (w * 0.5, h * 0.40), w * 0.44, (156, 56, 96), 135))
    bg.alpha_composite(glow((w, h), (w * 0.5, h * 0.02), w * 0.28, (255, 190, 126), 60))

    for side in (-1, 1):
        rack_w = int(w * 0.225)
        x0 = 0 if side < 0 else w - rack_w
        panel = Image.new("RGBA", (rack_w, h), (0, 0, 0, 0))
        pd = ImageDraw.Draw(panel)
        pd.rectangle([0, 0, rack_w, COUNTER_TOP * S], fill=(12, 8, 13, 224))
        panel.alpha_composite(glow((rack_w, h), (rack_w * 0.5, h * 0.34), rack_w * 0.72, (204, 46, 128), 140))
        for row in range(4):
            sy = int(h * (0.075 + row * 0.105))
            pd.rectangle([0, sy, rack_w, sy + int(4 * S)], fill=(28, 17, 23, 255))
            for k in range(5):
                bw = int(rack_w * (0.10 + 0.02 * ((k + row) % 3)))
                bh = int(h * (0.075 + 0.025 * ((k * 2 + row) % 4)))
                bx = int(rack_w * 0.05) + k * int(rack_w * 0.185) + rnd.randrange(-2, 3)
                by = sy - bh
                pd.rounded_rectangle([bx, by + int(bh * 0.16), bx + bw, sy], radius=int(bw * 0.28),
                                     fill=(11, 7, 13, 242))
                pd.rounded_rectangle([bx, by, bx + int(bw * 0.42), by + int(bh * 0.30)],
                                     radius=int(bw * 0.2), fill=(11, 7, 13, 242))
                pd.rounded_rectangle([bx + 1, by + int(bh * 0.08), bx + bw - 1, by + int(bh * 0.55)],
                                     radius=int(bw * 0.25), fill=(104, 24, 62, 215))
                pd.line([(bx + int(bw * 0.32), by + int(bh * 0.1)),
                         (bx + int(bw * 0.32), by + int(bh * 0.55))],
                        fill=(240, 140, 180, 70), width=1)
                pd.rectangle([bx + bw // 2 - 1, by - int(bh * 0.14), bx + bw // 2 + 1, by + 2],
                             fill=(36, 19, 28, 235))
        fade = Image.new("RGBA", (rack_w, h), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fade)
        for i in range(int(rack_w * 0.5)):
            a = int(240 * (1 - i / (rack_w * 0.5)))
            x = i if side > 0 else rack_w - i
            fd.line([(x, 0), (x, h)], fill=(10, 7, 11, a))
        panel.alpha_composite(fade)
        panel = panel.filter(ImageFilter.GaussianBlur(0.5 * S))
        bg.alpha_composite(panel, (x0, 0))
    return bg


def make_counter():
    w, h = W * S, H * S
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    top = COUNTER_TOP * S
    front = COUNTER_FRONT * S

    d.polygon([(0, front), (w, front), (w + 50 * S, top), (-50 * S, top)], fill=(74, 52, 54, 255))
    d.line([(-50 * S, top), (w + 50 * S, top)], fill=(186, 138, 124, 245), width=int(2.4 * S))
    d.line([(0, front), (w, front)], fill=(24, 16, 20, 255), width=int(2 * S))

    d.rectangle([0, front, w, h], fill=(48, 33, 38, 255))
    for i in range(9):
        x = int(w * i / 9)
        d.line([(x, front), (x, h)], fill=(26, 17, 21, 190), width=int(2 * S))
        d.line([(x + int(3 * S), front), (x + int(3 * S), h)], fill=(72, 50, 52, 80), width=1)
    rnd2 = random.Random(9)
    for _ in range(90):
        y = rnd2.randrange(front + 12 * S, h)
        d.line([(0, y), (w, y)], fill=(30, 20, 24, rnd2.randrange(20, 50)), width=1)
    d.rectangle([0, h - int(26 * S), w, h - int(22 * S)], fill=(96, 70, 46, 210))
    d.rectangle([0, front + int(2 * S), w, front + int(9 * S)], fill=(96, 70, 48, 255))
    d.line([(0, front + int(3 * S)), (w, front + int(3 * S))], fill=(186, 146, 96, 230), width=S)
    d.rectangle([0, front + int(52 * S), w, front + int(54 * S)], fill=(16, 11, 15, 220))
    for i in range(int(70 * S)):
        y = h - i
        d.line([(0, y), (w, y)], fill=(4, 3, 5, int(190 * (1 - i / (70.0 * S)))))
    return layer


def make_props():
    w, h = W * S, H * S
    layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    base_y = (COUNTER_TOP + 8) * S

    cx = int(w * 0.07)
    cw, ch = int(5 * S), int(24 * S)
    d.rounded_rectangle([cx - cw, base_y - ch, cx + cw, base_y], radius=int(3 * S), fill=(236, 224, 206, 250))
    d.rectangle([cx - cw, base_y - ch, cx + cw, base_y - ch + int(3 * S)], fill=(255, 250, 236, 255))
    d.ellipse([cx - int(2.8 * S), base_y - ch - int(10 * S), cx + int(2.8 * S), base_y - ch + int(2 * S)],
              fill=(255, 196, 120, 255))
    d.ellipse([cx - int(1.3 * S), base_y - ch - int(6 * S), cx + int(1.3 * S), base_y - ch - int(1 * S)],
              fill=(255, 246, 214, 255))
    layer.alpha_composite(glow((w, h), (cx, base_y - ch - int(4 * S)), int(80 * S), (255, 170, 94), 80))

    bx = int(w * 0.93)
    bw, bh = int(8 * S), int(44 * S)
    d.rounded_rectangle([bx - bw, base_y - bh, bx + bw, base_y], radius=int(6 * S), fill=(28, 15, 24, 248))
    d.rounded_rectangle([bx - int(bw * 0.42), base_y - bh - int(15 * S), bx + int(bw * 0.42), base_y - bh + int(5 * S)],
                        radius=int(2 * S), fill=(24, 13, 20, 248))
    d.rounded_rectangle([bx - bw + 2, base_y - int(bh * 0.60), bx + bw - 2, base_y - int(bh * 0.16)],
                        radius=int(3 * S), fill=(158, 26, 78, 215))
    d.line([(bx - int(bw * 0.45), base_y - int(bh * 0.95)), (bx - int(bw * 0.45), base_y - int(bh * 0.15))],
           fill=(255, 178, 196, 95), width=S)
    layer.alpha_composite(glow((w, h), (bx, base_y - int(bh * 0.45)), int(44 * S), (224, 40, 112), 50))

    gx = int(w * 0.22)
    gw, gh = int(9 * S), int(15 * S)
    d.polygon([(gx - gw, base_y - gh), (gx + gw, base_y - gh), (gx + int(gw * 0.62), base_y),
               (gx - int(gw * 0.62), base_y)], fill=(232, 214, 222, 70))
    d.polygon([(gx - int(gw * 0.8), base_y - int(gh * 0.62)), (gx + int(gw * 0.8), base_y - int(gh * 0.62)),
               (gx + int(gw * 0.6), base_y - int(gh * 0.05)), (gx - int(gw * 0.6), base_y - int(gh * 0.05))],
              fill=(226, 62, 120, 165))
    d.line([(gx - gw, base_y - gh), (gx + gw, base_y - gh)], fill=(255, 236, 240, 150), width=S)
    layer.alpha_composite(glow((w, h), (gx, base_y - int(gh * 0.4)), int(36 * S), (240, 70, 130), 40))
    return layer


def vignette():
    """不加暗角。

    旧实现逐圈画不透明黑边（内缩越大越黑、到 76 设计像素处硬停），
    在画面四周留下一圈明显的「黑框」。桌面背景本身已经足够暗，
    这里返回全透明层，保留函数是为了 build_clips.py 的调用签名不变。
    """
    return Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))


def character(im, crop, height):
    c = im.crop(crop)
    s = height / c.height
    return c.resize((max(1, round(c.width * s)), height), Image.LANCZOS)


def compose(back, counter, props, vig, char_img, char_bottom, dim=0):
    w, h = W * S, H * S
    canvas = back.copy()
    x = (w - char_img.width) // 2 if char_img is not None else 0
    if char_img is not None:
        canvas.alpha_composite(char_img, (x, char_bottom * S - char_img.height))
    canvas.alpha_composite(counter)
    if char_img is not None:
        ref = char_img.transpose(Image.FLIP_TOP_BOTTOM)
        ref = ref.crop((0, 0, ref.width, min(ref.height, int(46 * S))))
        ref = ref.filter(ImageFilter.GaussianBlur(3.0 * S))
        mask = Image.new("L", ref.size, 0)
        md = ImageDraw.Draw(mask)
        for i in range(ref.height):
            md.line([(0, i), (ref.width, i)], fill=int(30 * (1 - i / max(1, ref.height))))
        ref.putalpha(Image.composite(ref.split()[3], Image.new("L", ref.size, 0), mask))
        canvas.alpha_composite(ref, (x, COUNTER_TOP * S + int(2 * S)))
    canvas.alpha_composite(props)
    canvas.alpha_composite(vig)
    if dim:
        canvas = Image.alpha_composite(canvas, Image.new("RGBA", canvas.size, (6, 4, 8, dim)))
    canvas = canvas.resize((W, H), Image.LANCZOS)
    radius = 18
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, W - 1, H - 1], radius=radius, fill=255)
    canvas.putalpha(Image.composite(canvas.split()[3], Image.new("L", (W, H), 0), mask))
    # 不再描边：旧实现那圈 (150,104,112,90) 的 2px 圆角描边在暗背景上就是一道黑边
    return canvas


def seq_frames(back_prefix, front_prefix, nums):
    out = []
    for n in nums:
        try:
            back = load(back_prefix + n)
        except FileNotFoundError:
            back = None
        try:
            front = load(front_prefix + n)
        except FileNotFoundError:
            front = None
        if back is not None and front is not None:
            out.append(Image.alpha_composite(back, front))
        else:
            out.append(back or front)
    return [im for im in out if im is not None]


def common_box(ims):
    box = None
    for im in ims:
        bb = im.getbbox()
        if bb is None:
            continue
        box = bb if box is None else (min(box[0], bb[0]), min(box[1], bb[1]),
                                      max(box[2], bb[2]), max(box[3], bb[3]))
    return box


def sway(char, deg, dx=0):
    w = char.width + abs(dx) * 2
    cv = Image.new("RGBA", (w, char.height), (0, 0, 0, 0))
    cv.paste(char, (abs(dx) + dx, 0), char)
    if deg:
        cv = cv.rotate(deg, resample=Image.BICUBIC, expand=True)
    return cv


def catmull(keys, n):
    """把等间距关键帧（数量 2 以上）用 Catmull-Rom 插值成 n 帧。

    手绘动作原来只有 4–6 帧、5–9fps，放起来一顿一顿；这里保持原节奏
    （首尾关键帧的位置不变），把中间补成 24fps 的连续运动。
    """
    m = len(keys)
    out = []
    for i in range(n):
        u = i * (m - 1) / float(n - 1)
        j = min(int(u), m - 2)
        t = u - j
        p0 = keys[max(0, j - 1)]
        p1 = keys[j]
        p2 = keys[j + 1]
        p3 = keys[min(m - 1, j + 2)]
        out.append(0.5 * (2.0 * p1 + (-p0 + p2) * t
                          + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t * t
                          + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t * t * t))
    return out


# ------------------------------------------------------------------ bubbles
# 气泡**不在这里生成**。2.0 运行时要求每个气泡带 {lines, charX, panels, lineH,
# textX, textY}（四向尾巴 + 逐字宽度表），由 源码/build_bubbles.py 负责。
# 历史上这里有一份简版气泡生成器（只有文本/尺寸），重跑会把 meta 写成简版，
# 导致下次启动在 Pet.__init__ 的 b["lines"] 处 KeyError，故整段移除。


def build_icon():
    im = Image.open(os.path.join(IMG, STAND1 + ".png")).convert("RGBA")
    w, h = im.size
    box = (int(w * 0.33), int(h * 0.015), int(w * 0.67), int(h * 0.30))
    head = im.crop(box)
    side = max(head.size)
    sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sq.alpha_composite(head, ((side - head.width) // 2, (side - head.height) // 2))
    icon = sq.resize((256, 256), Image.LANCZOS)
    icon.save(os.path.join(ROOT, "icon.ico"), sizes=[(16, 16), (24, 24), (32, 32),
                                                     (48, 48), (64, 64), (128, 128), (256, 256)])
    icon.save(os.path.join(PREVIEW, "icon.png"))


def save_view(name, ims, fps, loop):
    d = os.path.join(VIEWS, name)
    os.makedirs(d, exist_ok=True)
    for f in os.listdir(d):          # 帧数可能变化，先清掉旧帧
        if f.endswith(".bin"):
            os.remove(os.path.join(d, f))
    files = []
    for i, im in enumerate(ims):
        fn = "f%03d.bin" % i
        with open(os.path.join(d, fn), "wb") as fh:
            fh.write(premult(im))
        files.append("views/%s/%s" % (name, fn))
    return {"frames": files, "w": W, "h": H, "fps": fps, "loop": loop}


def main():
    for d in (ASSETS, VIEWS, PREVIEW):
        os.makedirs(d, exist_ok=True)
    back = make_backdrop()
    counter = make_counter()
    props = make_props()
    vig = vignette()

    cheer_ims = [load(CHEERS + n) for n in ("0001", "0004", "0007", "0010", "0012", "0014", "0017")]
    cbox = common_box(cheer_ims)

    win = seq_frames(WIN_B, WIN_F, ("0001", "0004", "0007", "0010", "0013", "0016", "0017", "0018", "0020"))
    wbox = common_box(win)

    shy = seq_frames(RESC_B, RESC_F, ("0001", "0002", "0003", "0004"))
    rbox = common_box(shy)

    base = character(cheer_ims[0], cbox, CHAR_H * S)

    def c_char(im, box, h=None, bottom=CHAR_BOTTOM):
        return compose(back, counter, props, vig, character(im, box, int((h or CHAR_H) * S)), bottom)

    frames = {}

    # 立绘待机：一个 0.79s 的呼吸循环，正弦起伏 + 24fps 逐帧微缩放（原来是 4 帧 5fps）
    idle = []
    IDLE_N = 19
    for i in range(IDLE_N):
        s = (1.0 - math.cos(2.0 * math.pi * i / IDLE_N)) * 0.5
        sx = 1.0 - 0.004 * s
        sy = 1.0 + 0.005 * s
        f = base.resize((max(1, round(base.width * sx)), max(1, round(base.height * sy))), Image.LANCZOS)
        idle.append(compose(back, counter, props, vig, f, CHAR_BOTTOM))
    frames["idle"] = (idle, 24.0, True)

    # 小晃：原 4 帧关键帧（0.667s）→ 16 帧 24fps
    fidget = []
    for deg, dx in zip(catmull([0.0, -1.2, 0.8, 0.0], 16), catmull([0.0, -4.0, 3.0, 0.0], 16)):
        fidget.append(compose(back, counter, props, vig,
                              sway(base, deg, int(round(dx)) * S), CHAR_BOTTOM))
    frames["fidget"] = (fidget, 24.0, False)

    # 凑近吧台：原 6 帧关键帧（0.857s）→ 20 帧 24fps（0.833s）
    lean = []
    for k in catmull([1.0, 1.025, 1.05, 1.06, 1.05, 1.03], 20):
        k = min(1.065, max(1.0, k))
        f = base.resize((max(1, round(base.width * k)), max(1, round(base.height * k))), Image.LANCZOS)
        lean.append(compose(back, counter, props, vig, f, CHAR_BOTTOM))
    frames["lean"] = (lean, 24.0, False)

    # 点头：原 6 帧关键帧（0.667s）→ 16 帧 24fps
    nod = []
    for dy in catmull([0.0, 7.0, 12.0, 8.0, 3.0, 0.0], 16):
        nod.append(compose(back, counter, props, vig, base,
                           CHAR_BOTTOM + int(round(max(0.0, dy))) * S))
    frames["nod"] = (nod, 24.0, False)

    sip = []
    for idx in (0, 2, 4, 2, 0):
        sip.append(c_char(cheer_ims[idx], cbox))
    frames["sip"] = (sip, 7.0, False)

    frames["cheer"] = ([c_char(im, cbox) for im in cheer_ims], 9.0, False)

    frames["shy"] = ([c_char(im, rbox, CHAR_H * 1.0, CHAR_BOTTOM + 6) for im in shy], 4.2, False)

    if os.path.exists(HOORAY):
        hi = Image.open(HOORAY).convert("RGBA")
        base_ho = character(hi, hi.getbbox(), int(CHAR_H * 1.04 * S))
        ho = []
        for dy, k in ((8, 1.0), (-4, 1.015), (-14, 1.03), (-4, 1.015), (2, 1.0)):
            f = base_ho.resize((max(1, round(base_ho.width * k)), max(1, round(base_ho.height * k))),
                               Image.LANCZOS)
            ho.append(compose(back, counter, props, vig, f, CHAR_BOTTOM + 24 + dy * S))
        frames["hooray"] = (ho, 10.0, False)

    # ---- 2.0 追加：完整胜利动作
    frames["victory"] = ([c_char(im, wbox, CHAR_H * 1.02) for im in win], 8.0, False)

    views = {k: save_view(k, v[0], v[1], v[2]) for k, v in frames.items()}

    # 旧 meta：语音表 + 本脚本不管的视图（四段喝酒、build_clips 出的 hooray）
    voices = {}
    old_views = {}
    old_meta = {}
    old_meta_path = os.path.join(OLD, "meta.json")
    if os.path.exists(old_meta_path):
        with open(old_meta_path, encoding="utf-8") as f:
            old_meta = json.load(f)
        voices = old_meta.get("voices", {})
        old_views = old_meta.get("views", {})

    # 气泡元数据原样沿用（由 build_bubbles.py 生成，含 lines/charX/panels）。
    # 现有 meta 优先，其次旧 assets；两处都没有就直接停下，绝不写简版气泡。
    meta_path = os.path.join(ASSETS, "meta.json")
    meta_bubbles = []
    if os.path.exists(meta_path):
        with open(meta_path, encoding="utf-8") as f:
            meta_bubbles = json.load(f).get("bubbles") or []
    if not meta_bubbles:
        meta_bubbles = old_meta.get("bubbles") or []
    if not meta_bubbles:
        raise SystemExit("没有可沿用的气泡元数据，请先运行 build_bubbles.py")
    if "lines" not in meta_bubbles[0]:
        raise SystemExit("现有气泡元数据是简版（缺 lines），请先运行 build_bubbles.py")

    merged = dict(old_views)
    merged.update(views)

    meta = {
        "scene": {"bar": True, "w": W, "h": H, "counterTop": COUNTER_TOP, "charH": CHAR_H},
        "views": merged,
        "bubbles": meta_bubbles,
        "voices": voices,
        "version": "3.0",
    }
    with open(os.path.join(ASSETS, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)

    build_icon()

    for k, v in frames.items():
        v[0][0].save(os.path.join(PREVIEW, k + ".png"))
        print("%-9s %2d frames %s fps loop=%s" % (k, len(v[0]), v[1], v[2]))
    frames["idle"][0][1].save(os.path.join(PREVIEW, "桌宠效果.png"))
    frames["victory"][0][3].save(os.path.join(PREVIEW, "胜利效果.png"))
    print("done")


if __name__ == "__main__":
    main()
