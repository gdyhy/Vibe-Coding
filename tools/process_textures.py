"""
《清明上河图》工笔界画风 PBR 贴图自动烘焙管线:
1. 读取 assets/textures/raw_qm/ 中的 Google Flow 2K 工笔原画（缺失时生成暖茶古绢兜底纹理）
2. 5 套建筑/地面纹理执行无缝融合 -> 输出 1024x1024 qm_*_diffuse.jpg + Sobel 法线 + 粗糙度
3. qm_willow_gongbi.png 执行纯白背景抠图 + RGB 边缘扩张 (Alpha Dilation)
4. qm_silk_sky.png 执行水平无缝接边 -> 输出 2048x1024 qm_silk_sky.jpg
"""

import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
RAW_DIR = os.path.join(PROJECT_ROOT, "assets", "textures", "raw_qm")
OUT_DIR = os.path.join(PROJECT_ROOT, "assets", "textures")
os.makedirs(RAW_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)


def make_seamless(arr: np.ndarray, margin_ratio: float = 0.22) -> np.ndarray:
    h, w, _ = arr.shape
    rolled = np.roll(np.roll(arr, h // 2, axis=0), w // 2, axis=1)
    y = np.linspace(-1.0, 1.0, h)[:, None]
    x = np.linspace(-1.0, 1.0, w)[None, :]
    wx = np.clip((1.0 - np.abs(x)) / margin_ratio, 0.0, 1.0)
    wy = np.clip((1.0 - np.abs(y)) / margin_ratio, 0.0, 1.0)
    weight = 0.5 * (1.0 - np.cos(np.pi * np.minimum(wx, wy)))[..., None]
    return arr * weight + rolled * (1.0 - weight)


def compute_normal_and_roughness(rgb: np.ndarray, normal_strength: float, rough_base: float, rough_var: float):
    lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]) / 255.0
    pad = np.pad(lum, ((1, 1), (1, 1)), mode="wrap")
    gx = (pad[0:-2, 2:] + 2.0 * pad[1:-1, 2:] + pad[2:, 2:]) - (pad[0:-2, 0:-2] + 2.0 * pad[1:-1, 0:-2] + pad[2:, 0:-2])
    gy = (pad[2:, 0:-2] + 2.0 * pad[2:, 1:-1] + pad[2:, 2:]) - (pad[0:-2, 0:-2] + 2.0 * pad[0:-2, 1:-1] + pad[0:-2, 2:])
    nx = -gx * normal_strength
    ny = -gy * normal_strength
    nz = np.ones_like(nx)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-6
    normal_rgb = np.stack([
        np.clip((nx / norm * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip((ny / norm * 0.5 + 0.5) * 255.0, 0, 255),
        np.clip((nz / norm * 0.5 + 0.5) * 255.0, 0, 255),
    ], axis=-1).astype(np.uint8)
    rough = np.clip(rough_base + (0.5 - lum) * rough_var, 0.42, 0.98)
    return normal_rgb, (rough * 255.0).astype(np.uint8)


def fallback_qm_texture(name: str, size: int = 1024) -> Image.Image:
    rng = np.random.default_rng(abs(hash(name)) % (2**32))
    img = Image.new("RGB", (size, size), (194, 174, 138))
    draw = ImageDraw.Draw(img)
    if name == "qm_roof_tiles":
        img = Image.new("RGB", (size, size), (118, 120, 114))
        draw = ImageDraw.Draw(img)
        cw = size // 20
        for c in range(20):
            x0 = c * cw
            v = int(rng.integers(-8, 8))
            draw.rectangle([x0 + 2, 0, x0 + cw - 2, size], fill=(122 + v, 123 + v, 115 + v))
            draw.line([x0, 0, x0, size], fill=(64, 62, 56), width=3)
            for r in range(0, size, 52):
                draw.line([x0, r, x0 + cw, r], fill=(72, 68, 60), width=2)
    elif name == "qm_plaster_timber":
        base = np.full((size, size, 3), [216, 198, 165], dtype=np.float32)
        noise = rng.normal(0, 7, (size, size, 1))
        img = Image.fromarray(np.clip(base + noise, 0, 255).astype(np.uint8))
    elif name == "qm_thatch_bamboo":
        img = Image.new("RGB", (size, size), (176, 146, 98))
        draw = ImageDraw.Draw(img)
        for i in range(420):
            x = int(rng.integers(0, size))
            draw.line([x, 0, x + int(rng.integers(-16, 16)), size], fill=(142 + int(rng.integers(-15, 25)), 114, 72), width=3)
    elif name == "qm_brick_citywall":
        img = Image.new("RGB", (size, size), (168, 146, 112))
        draw = ImageDraw.Draw(img)
        rh, cw = 64, 128
        for r in range(size // rh):
            off = (r % 2) * (cw // 2)
            for c in range(-1, size // cw + 1):
                x0, y0 = c * cw + off + 4, r * rh + 4
                v = int(rng.integers(-12, 12))
                draw.rectangle([x0, y0, x0 + cw - 8, y0 + rh - 8], fill=(154 + v, 138 + v, 114 + v), outline=(88, 76, 62), width=2)
    elif name == "qm_road_ground":
        base = np.full((size, size, 3), [182, 166, 134], dtype=np.float32)
        noise = rng.normal(0, 8, (size, size, 1))
        img = Image.fromarray(np.clip(base + noise, 0, 255).astype(np.uint8))
    elif name == "qm_grass_meadow":
        base = np.full((size, size, 3), [148, 146, 102], dtype=np.float32)
        noise = rng.normal(0, 12, (size, size, 1))
        img = Image.fromarray(np.clip(base + noise, 0, 255).astype(np.uint8))
        d = ImageDraw.Draw(img)
        for _ in range(900):
            x, y = int(rng.integers(0, size)), int(rng.integers(0, size))
            d.line([x, y, x + int(rng.integers(-6, 6)), y - int(rng.integers(8, 22))], fill=(96, 114, 68), width=2)
    elif name == "qm_dirt_earth":
        base = np.full((size, size, 3), [194, 166, 122], dtype=np.float32)
        noise = rng.normal(0, 9, (size, size, 1))
        img = Image.fromarray(np.clip(base + noise, 0, 255).astype(np.uint8))
    elif name == "qm_tree_bark":
        img = Image.new("RGB", (size, size), (82, 62, 42))
        d = ImageDraw.Draw(img)
        for _ in range(700):
            x = int(rng.integers(0, size))
            y = int(rng.integers(0, size))
            h = int(rng.integers(40, 180))
            v = int(rng.integers(-18, 20))
            d.line([x, y, x + int(rng.integers(-8, 8)), y + h], fill=(78 + v, 58 + v, 38 + v), width=int(rng.integers(2, 6)))
    return img


def process_tileable():
    specs = [
        ("qm_roof_tiles", 2.8, 0.78, 0.22),
        ("qm_plaster_timber", 1.1, 0.90, 0.12),
        ("qm_thatch_bamboo", 2.4, 0.92, 0.16),
        ("qm_brick_citywall", 2.6, 0.88, 0.20),
        ("qm_road_ground", 2.0, 0.86, 0.18),
        ("qm_grass_meadow", 2.2, 0.92, 0.14),
        ("qm_dirt_earth", 2.4, 0.90, 0.16),
        ("qm_tree_bark", 3.4, 0.92, 0.18),
    ]
    for name, n_str, r_base, r_var in specs:
        raw_path = os.path.join(RAW_DIR, f"{name}.png")
        if os.path.exists(raw_path):
            img = Image.open(raw_path).convert("RGB").resize((1024, 1024), Image.Resampling.LANCZOS)
            src = "RAW_QM"
        else:
            img = fallback_qm_texture(name, 1024)
            src = "FALLBACK_QM"

        arr = np.asarray(img, dtype=np.float32)
        seamless = np.clip(make_seamless(arr), 0, 255).astype(np.uint8)
        normal_u8, rough_u8 = compute_normal_and_roughness(seamless.astype(np.float32), n_str, r_base, r_var)
        Image.fromarray(seamless).save(os.path.join(OUT_DIR, f"{name}_diffuse.jpg"), quality=92)
        Image.fromarray(normal_u8).save(os.path.join(OUT_DIR, f"{name}_normal.png"))
        Image.fromarray(rough_u8, mode="L").save(os.path.join(OUT_DIR, f"{name}_roughness.png"))
        print(f"[QM PBR] {name} ({src}) -> diffuse/normal/roughness")


def _key_white_and_dilate(raw_path: str, out_path: str, fallback_mode: str):
    size = 1024
    if os.path.exists(raw_path):
        img = Image.open(raw_path).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
        arr = np.asarray(img, dtype=np.float32)
        rgb = arr[..., :3]
        max_c = np.max(rgb, axis=-1)
        min_c = np.min(rgb, axis=-1)
        chroma = max_c - min_c
        # 更严格的白底抠除：亮度偏高且彩度低者均视为背景，彻底根治叶梢白晕
        whiteness = (min_c - 182.0) / 45.0 - chroma / 30.0
        alpha = np.clip(1.0 - whiteness, 0.0, 1.0)
        alpha_img = Image.fromarray((alpha * 255.0).astype(np.uint8), mode="L").filter(ImageFilter.GaussianBlur(radius=0.45))
        alpha = np.clip((np.asarray(alpha_img, dtype=np.float32) / 255.0 - 0.16) / 0.68, 0.0, 1.0)

        # 10px RGB 边缘色彩扩张 (Alpha Dilation) 防双线性滤波白边
        dilated = rgb.copy()
        valid = alpha > 0.52
        for _ in range(10):
            if np.all(valid):
                break
            nxt_rgb = dilated.copy()
            nxt_valid = valid.copy()
            for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                sv = np.roll(np.roll(valid, dy, axis=0), dx, axis=1)
                sc = np.roll(np.roll(dilated, dy, axis=0), dx, axis=1)
                mask = (~nxt_valid) & sv
                nxt_rgb[mask] = sc[mask]
                nxt_valid |= mask
            dilated, valid = nxt_rgb, nxt_valid

        rgba = np.dstack([np.clip(dilated, 0, 255), np.clip(alpha * 255.0, 0, 255)]).astype(np.uint8)
        Image.fromarray(rgba, mode="RGBA").save(out_path)
        print(f"[QM ALPHA] {os.path.basename(out_path)} (RAW keyed + 10px dilated)")
        return

    # 浓密高覆盖率兜底工笔叶片图
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    rng = np.random.default_rng(1105 if fallback_mode == "willow" else 2209)
    if fallback_mode == "willow":
        for b in range(28):
            bx = 60 + b * 34 + int(rng.integers(-12, 12))
            pts = [(bx + (y * 0.03) * math.sin(b + y * 0.006), y) for y in range(20, 1000, 30)]
            draw.line(pts, fill=(68, 82, 46, 250), width=4)
            for py in range(36, 980, 18):
                cx = bx + (py * 0.03) * math.sin(b + py * 0.006)
                for side in (-1, 1):
                    lx = cx + side * int(rng.integers(12, 28))
                    ly = py + int(rng.integers(16, 36))
                    c = (86 + int(rng.integers(0, 34)), 122 + int(rng.integers(0, 36)), 66 + int(rng.integers(0, 24)), 245)
                    draw.polygon([(cx, py), (lx, ly - 8), (lx + side * 4, ly + 12), (cx + side * 2, py + 10)], fill=c)
    else:
        for _ in range(950):
            cx = int(rng.integers(40, size - 40))
            cy = int(rng.integers(40, size - 40))
            rx, ry = int(rng.integers(18, 36)), int(rng.integers(12, 24))
            c = (72 + int(rng.integers(0, 42)), 108 + int(rng.integers(0, 40)), 58 + int(rng.integers(0, 26)), 245)
            draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=c)
    img.save(out_path)
    print(f"[QM ALPHA] {os.path.basename(out_path)} (FALLBACK dense)")


def process_gongbi_foliage():
    _key_white_and_dilate(os.path.join(RAW_DIR, "qm_willow_gongbi.png"), os.path.join(OUT_DIR, "qm_willow_gongbi.png"), "willow")
    _key_white_and_dilate(os.path.join(RAW_DIR, "qm_willow_dense.png"), os.path.join(OUT_DIR, "qm_willow_dense.png"), "willow")
    _key_white_and_dilate(os.path.join(RAW_DIR, "qm_broadleaf_dense.png"), os.path.join(OUT_DIR, "qm_broadleaf_dense.png"), "broadleaf")


def process_silk_sky():
    raw_path = os.path.join(RAW_DIR, "qm_silk_sky.png")
    w, h = 2048, 1024
    if os.path.exists(raw_path):
        img = Image.open(raw_path).convert("RGB").resize((w, h), Image.Resampling.LANCZOS)
        arr = np.asarray(img, dtype=np.float32)
        rolled = np.roll(arr, w // 2, axis=1)
        x = np.linspace(-1.0, 1.0, w)[None, :, None]
        wx = np.clip((1.0 - np.abs(x)) / 0.18, 0.0, 1.0)
        weight = 0.5 * (1.0 - np.cos(np.pi * wx))
        blended = np.clip(arr * weight + rolled * (1.0 - weight), 0, 255).astype(np.uint8)
        Image.fromarray(blended).save(os.path.join(OUT_DIR, "qm_silk_sky.jpg"), quality=92)
        print("[QM SKY] qm_silk_sky.jpg (RAW seamless 2048x1024)")
        return

    img = Image.new("RGB", (w, h), (222, 206, 174))
    draw = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        r = int(218 + 12 * math.sin(t * 2))
        g = int(202 + 10 * math.sin(t * 2))
        b = int(166 + 10 * math.sin(t * 2))
        draw.line([(0, y), (w, y)], fill=(r, g, b))
    for layer, (base_y, amp, col) in enumerate([(560, 70, (158, 162, 138)), (610, 48, (134, 142, 118))]):
        pts = [(x, base_y - amp * (0.5 + 0.5 * math.sin(x / w * math.pi * (4 + layer * 2)))) for x in range(0, w + 16, 16)]
        pts.extend([(w, h), (0, h)])
        draw.polygon(pts, fill=col)
    img.save(os.path.join(OUT_DIR, "qm_silk_sky.jpg"), quality=92)
    print("[QM SKY] qm_silk_sky.jpg (FALLBACK)")


if __name__ == "__main__":
    process_tileable()
    process_gongbi_foliage()
    process_silk_sky()
    print("All Qingming gongbi PBR textures processed.")
