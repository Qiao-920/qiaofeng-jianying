#!/usr/bin/env python3
"""把用户截图里手画的红框，换算成剪映画布上的坐标与尺寸。

用法：
    python measure_boxes.py <截图路径> --canvas 1920x1080
    python measure_boxes.py shot.png --canvas 1080x1920 --min-area 150

输出：每个红框在画布上的像素矩形、中心点、宽高、占画布比例（可直接填进剪映任务话术）。
依赖 Pillow（缺失时先 pip install pillow）。
"""

import argparse
import json
import sys

try:
    from PIL import Image
except ImportError:
    sys.exit("需要 Pillow：pip install pillow")


def load(im, max_side):
    """过大截图先缩放再检测，坐标最后按比例还原。"""
    w, h = im.size
    scale = 1.0
    if max(w, h) > max_side:
        scale = max_side / max(w, h)
        im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))))
    return im, scale


def is_red(r, g, b, r_min, g_max, b_max):
    return r >= r_min and g <= g_max and b <= b_max


def find_red_clusters(px, W, H, r_min, g_max, b_max, min_area):
    pts = set()
    for y in range(H):
        for x in range(W):
            if is_red(px[x, y][0], px[x, y][1], px[x, y][2], r_min, g_max, b_max):
                pts.add((x, y))

    boxes = []
    while pts:
        seed = pts.pop()
        stack = [seed]
        comp = [seed]
        while stack:
            cx, cy = stack.pop()
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                n = (cx + dx, cy + dy)
                if n in pts:
                    pts.discard(n)
                    stack.append(n)
                    comp.append(n)
        if len(comp) < min_area:
            continue
        xs = [p[0] for p in comp]
        ys = [p[1] for p in comp]
        boxes.append((min(xs), min(ys), max(xs), max(ys)))

    # 去掉被大框包裹的碎块（同一红框的断裂边）
    boxes.sort(key=lambda b: (b[2] - b[0]) * (b[3] - b[1]), reverse=True)
    kept = []
    for b in boxes:
        if all(not (k[0] <= b[0] and k[1] <= b[1] and k[2] >= b[2] and k[3] >= b[3]) for k in kept):
            kept.append(b)
    return kept


def content_rows(px, W, H, dark_threshold=40, min_ratio=0.02):
    """找出画面内容区（跳过上下黑边）。返回 (top, bottom)。"""
    need = max(1, int(W * min_ratio))
    rows = []
    for y in range(H):
        bright = 0
        for x in range(0, W, 2):
            p = px[x, y]
            if p[0] > dark_threshold or p[1] > dark_threshold or p[2] > dark_threshold:
                bright += 1
                if bright >= need:
                    break
        if bright >= need:
            rows.append(y)
    if not rows:
        return 0, H - 1
    return rows[0], rows[-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image")
    ap.add_argument("--canvas", default="1920x1080", help="目标画布，形如 1920x1080")
    ap.add_argument("--r-min", type=int, default=170, help="红色通道下限")
    ap.add_argument("--g-max", type=int, default=95)
    ap.add_argument("--b-max", type=int, default=95)
    ap.add_argument("--min-area", type=int, default=200, help="红框最小像素数，过滤噪点")
    ap.add_argument("--max-side", type=int, default=1200, help="检测前缩放上限")
    args = ap.parse_args()

    cw, chh = (int(v) for v in args.canvas.lower().split("x"))
    im = Image.open(args.image).convert("RGB")
    im, scale = load(im, args.max_side)
    W, H = im.size
    px = im.load()

    top, bot = content_rows(px, W, H)
    content_h = max(1, bot - top + 1)
    content_w = W

    boxes = find_red_clusters(px, W, H, args.r_min, args.g_max, args.b_max, args.min_area)

    def to_canvas(x, y):
        # 先还原缩放，再映射到画布（按内容区，跳过上下黑边）
        xr, yr = x / scale, y / scale
        n_w = W / scale
        n_top = top / scale
        n_h = content_h / scale
        return xr / n_w * cw, (yr - n_top) / n_h * chh

    out = {
        "image_size": [im.size[0], im.size[1]],
        "detect_scale": round(scale, 4),
        "content_rows": [top, bot],
        "canvas": [cw, chh],
        "boxes": [],
    }
    for i, (x0, y0, x1, y1) in enumerate(boxes, 1):
        cx0, cy0 = to_canvas(x0, y0)
        cx1, cy1 = to_canvas(x1, y1)
        out["boxes"].append({
            "slot": chr(64 + i),
            "canvas_rect": [round(cx0, 1), round(cy0, 1), round(cx1, 1), round(cy1, 1)],
            "center": [round((cx0 + cx1) / 2, 1), round((cy0 + cy1) / 2, 1)],
            "size": [round(cx1 - cx0, 1), round(cy1 - cy0, 1)],
            "center_pct": [round((cx0 + cx1) / 2 / cw * 100, 2), round((cy0 + cy1) / 2 / chh * 100, 2)],
            "size_pct": [round((cx1 - cx0) / cw * 100, 2), round((cy1 - cy0) / chh * 100, 2)],
        })

    print(json.dumps(out, ensure_ascii=False, indent=2))
    if not out["boxes"]:
        print("\n没检测到红框：调 --r-min 下调 / --g-max --b-max 上调试试")


if __name__ == "__main__":
    main()
