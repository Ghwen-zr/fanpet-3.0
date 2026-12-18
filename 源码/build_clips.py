"""把绿幕动作视频帧抠像、对齐后合成为桌宠视图。

用法：
    python -I build_clips.py <帧目录> <发布根目录> [--preview 预览输出.png] [--only 名称]

帧目录下每个子目录是一次动作（hooray / drink_b1 / ...），按文件名排序即帧序。
所有帧共用同一套对齐参数：按头部宽度与原始立绘比例标定（见 CAL_*）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ARGS = sys.argv[1:]
sys.argv = [sys.argv[0], "", "", "", ""]  # build_v2 在 import 时读 argv
import build_v2 as B  # noqa: E402

import json  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFilter  # noqa: E402

# ---------------------------------------------------------------- 标定参数
# 视频（2560x1440，三次元渲染，固定机位）→ 设计坐标（700x560）：
#   按「脸/头顶高度 + 肩线 + 腰线」三者折中标定，头部略大于立绘 ~6%，观感最接近待机立绘
SCALE = 0.365
CX = 1275.0          # 视频中角色身体中线 x
TOP_V = 116.0        # 视频中演技照起始帧的最高点 y
TOP_D = 10.0         # 对应设计坐标 y
VID_W, VID_H = 2560, 1440

BG = np.array([20.0, 255.0, 9.0], dtype=np.float32)
KEY_D = 235.0

# 名称 → (fps, loop, 最短整周期播放秒数, 是否做乒乓循环[, dy[, tail_hold]])
#
# 待机：新素材里的「待机循环_新_01…15」是同一站姿下的 15 套眼/嘴微表情（2.03s，
# 循环无缝）；「眨眼」是带一次眨眼的一轮。这些都作为待机变体轮换，
# 不做整周期补时（待机本来就一直循环）。
# 「梵_待机_B套」是捂嘴偷笑 + 摇摆的晃一晃（idle_b）：已经移出待机轮换，
# 只在动作页 / 命令里主动播放（fanpet 的 action_duration 让它整周期连播到 5s）。
# 闭眼只有 3 帧（0.1s），不能当循环，只能作为眨眼插入帧。
# 结算 A / B / C 首尾帧差很大（不是无缝循环），所以把中间帧倒放补成乒乓循环；
# 源片段约 1s，和欢呼一样连播到 5s。
# 待机 C 套 01/03 是「贴近吧台」的近景待机（只有 4 帧，7.5fps 放慢成一圈 0.53s，
# 免得 15fps 下变成抽搐）；C03 头发顶到画布上沿，额外下移 8px。
# 待机 C 套 04/05/06/07 是游戏中插入镜头式的小演出（剪影 / 单独手臂 /
# 手+粉色物体下落 / 头被压扁摊成一片），都是首尾相接的循环片段，
# 做乒乓循环后作为待机彩蛋变体轮换。
# 洗牌（梵_洗牌_B套.mp4，角色洗牌手势，末段停手 0.7s）作为动作。
# 鞠躬（梵_鞠躬_A.mp4，34 帧，鞠完起身微笑，末帧定格 0.8s）是软件启动起始动作+动作按钮。
# 呕吐 03–06（筛选目录 梵_呕吐_03…06）按原生 24fps 抽帧，非循环。
# 胜利 B、提议 A/B/C、应答 A/B/C 源片段只有 0.36–0.62s，不适合循环播放，
# 也不做乒乓，改用 tail_hold：末帧定格若干秒再回待机（fanpet 的 action_duration
# 按 帧时长 + tail_hold + 0.45s 计算，不吃磁盘也不多缓存帧）。
CLIPS = {
    "hooray": (24.0, True, 5.0, False),
    # 喝酒 A 套 01/02（梵_喝酒_A套_01/02.mp4，24fps 原生，79 帧 / 86 帧）
    "drink_a1": (24.0, False, 0.0, False),
    "drink_a2": (24.0, False, 0.0, False),
    "drink_b1": (24.0, False, 0.0, False),
    "drink_b2": (24.0, False, 0.0, False),
    "drink_c1": (24.0, False, 0.0, False),
    "drink_c2": (24.0, False, 0.0, False),
    "idle_b": (24.0, True, 0.0, False),
    "idle_wink": (24.0, True, 0.0, False),
    "idle_c01": (7.5, True, 0.0, False),
    "idle_c03": (7.5, True, 0.0, False, 8.0),
    "blink": (24.0, False, 0.0, False),
    "resultB": (24.0, True, 5.0, True),
    "resultB2": (24.0, True, 5.0, True),
    "resultC": (24.0, True, 5.0, True),
    # 呕吐（完整片段，长片段自然演完；短片段靠 1.6s 下限兜底）
    "vomit_03": (24.0, False, 0.0, False),
    "vomit_04": (24.0, False, 0.0, False),
    "vomit_05": (24.0, False, 0.0, False),
    "vomit_06": (24.0, False, 0.0, False),
    # 胜利 B：12 帧 0.5s + 定格 2.45s → 共 3.4s（和手绘胜利一致）
    "victory_b": (24.0, False, 0.0, False, 0.0, 2.45),
    # 提议：14 帧 0.583s + 定格 1.0s → 共约 2.03s
    "propose_a": (24.0, False, 0.0, False, 0.0, 1.0),
    "propose_b": (24.0, False, 0.0, False, 0.0, 1.0),
    "propose_c": (24.0, False, 0.0, False, 0.0, 1.0),
    # 应答：8 帧 0.333s + 定格 1.2s → 共约 1.98s
    "respond_a": (24.0, False, 0.0, False, 0.0, 1.2),
    "respond_b": (24.0, False, 0.0, False, 0.0, 1.2),
    "respond_c": (24.0, False, 0.0, False, 0.0, 1.2),
    # 待机 C 套 04–07：循环片段做乒乓循环
    "idle_c04": (24.0, True, 0.0, True),
    "idle_c05": (24.0, True, 0.0, True),
    "idle_c06": (24.0, True, 0.0, True),
    "idle_c07": (24.0, True, 0.0, True),
    # 洗牌（23 帧 0.96s + 定格 0.7s）
    "shuffle_b": (24.0, False, 0.0, False, 0.0, 0.7),
    # 鞠躬：34 帧 1.42s + 末帧定格 0.8s → 共约 2.67s
    "bow": (24.0, False, 0.0, False, 0.0, 0.8),
}
CLIPS.update(("idle_n%02d" % i, (24.0, True, 0.0, False)) for i in range(1, 16))


def key_image(path):
    """绿幕抠像 + 去绿边，返回 RGBA。"""
    a = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32)
    mx = np.maximum(a[..., 0], a[..., 2])
    alpha = np.clip(1.0 - (a[..., 1] - mx) / KEY_D, 0.0, 1.0)
    alpha[alpha < 0.05] = 0.0
    aa = np.clip(alpha, 0.30, 1.0)[..., None]
    rgb = (a - (1.0 - aa) * BG) / aa
    np.clip(rgb, 0, 255, out=rgb)
    rgb[..., 1] = np.minimum(rgb[..., 1], np.maximum(rgb[..., 0], rgb[..., 2]))
    rgb[alpha <= 0] = 0
    out = np.dstack([rgb, alpha[..., None] * 255.0]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def place(im, dy=0.0):
    """把整帧视频缩放到设计坐标，返回 (图, x, y)。"""
    k = SCALE * B.S
    w = max(1, int(round(VID_W * k)))
    h = max(1, int(round(VID_H * k)))
    x = int(round((B.W / 2 - CX * SCALE) * B.S))
    y = int(round((TOP_D + dy - TOP_V * SCALE) * B.S))
    return im.resize((w, h), Image.LANCZOS), x, y


def compose_at(back, counter, props, vig, char_img, x, y):
    """同 build_v2.compose，但角色图按左上角 (x, y) 摆放。"""
    canvas = back.copy()
    canvas.alpha_composite(char_img, (x, y))
    canvas.alpha_composite(counter)
    top = B.COUNTER_TOP * B.S + int(2 * B.S)
    band = int(46 * B.S)
    sy = max(0, top - y)
    if sy < char_img.height:
        ref = char_img.crop((0, sy, char_img.width, min(char_img.height, sy + band)))
        ref = ref.transpose(Image.FLIP_TOP_BOTTOM)
        ref = ref.filter(ImageFilter.GaussianBlur(3.0 * B.S))
        mask = Image.new("L", ref.size, 0)
        md = ImageDraw.Draw(mask)
        for i in range(ref.height):
            md.line([(0, i), (ref.width, i)], fill=int(30 * (1 - i / max(1, ref.height))))
        ref.putalpha(Image.composite(ref.split()[3], Image.new("L", ref.size, 0), mask))
        canvas.alpha_composite(ref, (x, top))
    canvas.alpha_composite(props)
    canvas.alpha_composite(vig)
    canvas = canvas.resize((B.W, B.H), Image.LANCZOS)
    radius = 18
    mask = Image.new("L", (B.W, B.H), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, B.W - 1, B.H - 1], radius=radius, fill=255)
    canvas.putalpha(Image.composite(canvas.split()[3], Image.new("L", (B.W, B.H), 0), mask))
    return canvas


def build(name, frames_dir, root, scene, only_first=False):
    files = sorted(f for f in os.listdir(frames_dir) if f.lower().endswith(".jpg"))
    cfg = CLIPS[name]
    fps, loop, min_seconds, pingpong = cfg[:4]
    dy = cfg[4] if len(cfg) > 4 else 0.0
    tail_hold = cfg[5] if len(cfg) > 5 else 0.0
    out_dir = os.path.join(root, "assets", "views", name)
    os.makedirs(out_dir, exist_ok=True)
    # 清掉旧帧（视图帧数可能变化）
    for f in os.listdir(out_dir):
        if f.endswith(".bin"):
            os.remove(os.path.join(out_dir, f))
    back, counter, props, vig = scene
    rel = []
    limit = 1 if only_first else len(files)
    n = 0
    for i, fn in enumerate(files[:limit]):
        im = key_image(os.path.join(frames_dir, fn))
        im, x, y = place(im, dy)
        out = compose_at(back, counter, props, vig, im, x, y)
        with open(os.path.join(out_dir, "f%03d.bin" % n), "wb") as fh:
            fh.write(B.premult(out))
        rel.append("views/%s/f%03d.bin" % (name, n))
        n += 1
        if i % 25 == 0:
            print("  %s %d/%d" % (name, i, len(files)), flush=True)
    if pingpong and not only_first and n > 2:
        # 首尾不接的片段：把中间帧倒着再放一遍，循环点就落在原片首尾之间。
        # bin 本身已经算好了，直接复制字节，不重新合成。
        for i in range(n - 2, 0, -1):
            with open(os.path.join(out_dir, "f%03d.bin" % i), "rb") as fh:
                data = fh.read()
            with open(os.path.join(out_dir, "f%03d.bin" % n), "wb") as fh:
                fh.write(data)
            rel.append("views/%s/f%03d.bin" % (name, n))
            n += 1
    info = {"frames": rel, "w": B.W, "h": B.H, "fps": fps, "loop": loop,
            "min_seconds": min_seconds}
    if tail_hold > 0.0:
        info["tail_hold"] = tail_hold
    return info


def main():
    fdir = ARGS[0]
    root = ARGS[1]
    preview = None
    only = None
    if "--preview" in ARGS:
        preview = ARGS[ARGS.index("--preview") + 1]
    if "--only" in ARGS:
        only = ARGS[ARGS.index("--only") + 1]

    scene = (B.make_backdrop(), B.make_counter(), B.make_props(), B.vignette())

    if preview:
        name = only or "hooray"
        src = os.path.join(fdir, name, sorted(os.listdir(os.path.join(fdir, name)))[0])
        im = key_image(src)
        im, x, y = place(im)
        compose_at(*scene, im, x, y).save(preview)
        print("preview ->", preview)
        return

    meta_path = os.path.join(root, "assets", "meta.json")
    with open(meta_path, encoding="utf-8") as fh:
        meta = json.load(fh)

    names = [only] if only else list(CLIPS)
    for name in names:
        d = os.path.join(fdir, name)
        if not os.path.isdir(d):
            print("skip", name)
            continue
        print("build", name, flush=True)
        meta["views"][name] = build(name, d, root, scene)
        # 预览图
        pv = os.path.join(root, "预览", name + ".png")
        os.makedirs(os.path.dirname(pv), exist_ok=True)
        first = os.path.join(root, "assets", "views", name, "f000.bin")
        raw = np.fromfile(first, dtype=np.uint8).reshape(B.H, B.W, 4).astype(np.float32)
        al = raw[..., 3:4]
        rgb = np.where(al > 0, raw[..., :3] * 255.0 / np.maximum(al, 1.0), 0)
        rgb = rgb[..., ::-1]  # bin 是 BGRA
        Image.fromarray(np.dstack([rgb, al]).clip(0, 255).astype(np.uint8), "RGBA").save(pv)
        with open(meta_path, "w", encoding="utf-8") as fh:
            json.dump(meta, fh, ensure_ascii=False, indent=1)
    print("done")


if __name__ == "__main__":
    main()
