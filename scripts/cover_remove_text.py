# -*- coding: utf-8 -*-
"""封面去字 → 无字底图 (给用户自己排版叠字用)

用法:
    python cover_remove_text.py <src.jpg> <out.jpg> [--zones "y0,y1,x0,x1;y0,y1,x0,x1"]

原理 (无需 cv2/scipy, 只用 numpy+PIL):
 1. 颜色掩膜: 暗+低饱和 = 黑字; 高饱和 = 赭红/彩色插画 (自动排除).
 2. 连通域按**填充率**分流: 文字笔画实心 (fill 0.25-0.7);
    牵绳/装饰曲线这类插画是细长低填充 (fill<0.22 且 宽或高>150px) -> 保护不动.
 3. 只在文字带 zone 内移除 (不传 zones 则全图按填充率规则处理).
 4. 补齐: 低频背景 (降采样+高斯+双三次放大) + 邻域颗粒残差重采样 -> 保住纸纹质感,
    比直接模糊/纯色填充自然. 最后 SMOOTH 一次抹接缝.

验收（必做）: 输出后用 vision_analyze 问"还有没有残留文字/插画是否完整";
残字多见于极小号英文/浅灰小字 (掩膜漏检), 需要时把该矩形区加入 --zones 再跑一次.
"""
import sys, numpy as np
from PIL import Image, ImageFilter
from collections import deque


def build_mask(a, v_dark=145, s_low=105, v_black=80):
    mx, mn = a.max(2), a.min(2)
    V = mx
    S = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1) * 255, 0)
    base = ((V < v_dark) & (S < s_low)) | (V < v_black)
    m = base.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            m |= np.roll(np.roll(base, dy, 0), dx, 1)
    return m


def protect_artwork(m):
    """低填充率细长连通域 = 插画线条, 标记为保护"""
    h, w = m.shape
    ys, xs = np.nonzero(m)
    pts = set(zip(ys.tolist(), xs.tolist()))
    visited, protect = set(), np.zeros((h, w), bool)
    for p0 in pts:
        if p0 in visited:
            continue
        q = deque([p0]); visited.add(p0); pix = [p0]
        miny = maxy = p0[0]; minx = maxx = p0[1]
        while q:
            y, x = q.popleft()
            miny = min(miny, y); maxy = max(maxy, y)
            minx = min(minx, x); maxx = max(maxx, x)
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    nb = (y + dy, x + dx)
                    if nb in pts and nb not in visited:
                        visited.add(nb); q.append(nb); pix.append(nb)
        bw, bh = maxx - minx + 1, maxy - miny + 1
        fill = len(pix) / (bw * bh)
        if fill < 0.22 and (bw > 150 or bh > 150):
            for y, x in pix:
                protect[y, x] = True
    return protect


def zone_mask(shape, zones):
    h, w = shape
    z = np.zeros((h, w), bool)
    if not zones:
        z[:] = True
        return z
    for (y0, y1, x0, x1) in zones:
        z[max(0, y0):min(h, y1), max(0, x0):min(w, x1)] = True
    return z


def fill_texture(a, remove, seed=0):
    h, w = a.shape[:2]
    small = np.asarray(Image.fromarray(a.astype(np.uint8)).resize((w // 12, h // 12), Image.BILINEAR)).astype(np.float32)
    sm = np.asarray(Image.fromarray(small.astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))).astype(np.float32)
    smooth = np.asarray(Image.fromarray(sm.astype(np.uint8)).resize((w, h), Image.BICUBIC)).astype(np.float32)
    resid = a - smooth
    resid[remove] = 0.0
    rng = np.random.default_rng(seed)
    ry, rx = np.nonzero(remove)
    fills = np.zeros((len(ry), 3), np.float32)
    offsets = [(dy, dx) for dy in range(-40, 41, 5) for dx in range(-40, 41, 5) if (dy or dx)]
    for i, (y, x) in enumerate(zip(ry, rx)):
        for _ in range(40):
            dy, dx = offsets[rng.integers(len(offsets))]
            sy, sx = y + dy, x + dx
            if 0 <= sy < h and 0 <= sx < w and not remove[sy, sx]:
                fills[i] = smooth[y, x] + resid[sy, sx]
                break
        else:
            fills[i] = smooth[y, x]
    out = a.copy()
    out[ry, rx] = fills
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    if len(sys.argv) < 3:
        print(__doc__); return
    src, dst = sys.argv[1], sys.argv[2]
    zones = []
    if "--zones" in sys.argv:
        raw = sys.argv[sys.argv.index("--zones") + 1]
        for part in raw.split(";"):
            y0, y1, x0, x1 = [int(v) for v in part.split(",")]
            zones.append((y0, y1, x0, x1))
    im = Image.open(src).convert("RGB")
    a = np.asarray(im).astype(np.float32)
    m = build_mask(a)
    protect = protect_artwork(m)
    remove = m & zone_mask(m.shape, zones) & (~protect)
    print("图 %dx%d | 移除px %d (%.2f%%) | 保护插画px %d" % (
        im.size[0], im.size[1], remove.sum(), remove.mean() * 100, protect.sum()))
    out = fill_texture(a, remove)
    Image.fromarray(out).filter(ImageFilter.SMOOTH).save(dst, quality=95)
    print("已输出:", dst)


if __name__ == "__main__":
    main()
