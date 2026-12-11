#!/usr/bin/env python3
"""Cut out solid-white background from Nano Banana Pro HD Christmas images
with zero white-halo decontamination and export 300 DPI PNGs for platos/vasos/copas.
"""

from collections import deque
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
BRAIN = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/5af53f07-2ae0-4461-b2b8-43f8e09265ff")
OUT_DIR = ROOT / "output" / "platos-copas-vasos"
PREVIEW = ROOT / "output" / "_preview_navidad_hd.png"

SIZES = [
    ("plato", 19.0),
    ("vaso", 8.0),
    ("copa", 6.0),
]

ITEMS = [
    {
        "slug": "reno-muneco-feliz-navidad",
        "src": BRAIN / "feliz_navidad_reindeer_snowman_1794942739010.jpg",
        "white_thresh": 240,
        "chroma_thresh": 15,
        "remove_text_band_holes": (0.24, 0.80),
        # Also remove the small enclosed white gap between snowman body, stick arm, and lights wire
        "extra_seeds_norm": [(0.62, 0.71)],
        "decontam_all": True,
    },
    {
        "slug": "santa-reno-tejido-navidad",
        "src": BRAIN / "feliz_navidad_knitted_santa_reindeer_1794942741696.jpg",
        # Strict pure-white threshold so knitted snow mound & Santa hat trim stay 100% solid
        "white_thresh": 248,
        "chroma_thresh": 8,
        "remove_text_band_holes": (0.26, 0.77),
        "decontam_text_only": (0.26, 0.77),
    },
    {
        "slug": "santa-trineo-feliz-navidad",
        "src": BRAIN / "santa_sleigh_feliz_navidad_1794942752328.jpg",
        "white_thresh": 240,
        "chroma_thresh": 15,
        "remove_right_half_holes": 0.54,
        "decontam_all": True,
    },
]


def cm_to_px(cm: float) -> int:
    return round(cm / 2.54 * 300)


def flood_bg(cand: np.ndarray, extra_seeds=None) -> np.ndarray:
    h, w = cand.shape
    bg = np.zeros((h, w), dtype=bool)
    q = deque()

    def push(y: int, x: int):
        if 0 <= y < h and 0 <= x < w and cand[y, x] and not bg[y, x]:
            bg[y, x] = True
            q.append((y, x))

    for x in range(w):
        push(0, x)
        push(h - 1, x)
    for y in range(h):
        push(y, 0)
        push(y, w - 1)

    if extra_seeds:
        for y, x in extra_seeds:
            push(y, x)

    while q:
        y, x = q.popleft()
        if y > 0 and cand[y - 1, x] and not bg[y - 1, x]:
            bg[y - 1, x] = True
            q.append((y - 1, x))
        if y + 1 < h and cand[y + 1, x] and not bg[y + 1, x]:
            bg[y + 1, x] = True
            q.append((y + 1, x))
        if x > 0 and cand[y, x - 1] and not bg[y, x - 1]:
            bg[y, x - 1] = True
            q.append((y, x - 1))
        if x + 1 < w and cand[y, x + 1] and not bg[y, x + 1]:
            bg[y, x + 1] = True
            q.append((y, x + 1))

    return bg


def dilate4(mask: np.ndarray) -> np.ndarray:
    out = mask.copy()
    out[1:, :] |= mask[:-1, :]
    out[:-1, :] |= mask[1:, :]
    out[:, 1:] |= mask[:, :-1]
    out[:, :-1] |= mask[:, 1:]
    return out


def clean_cutout(item: dict) -> Image.Image:
    im = Image.open(item["src"]).convert("RGB")
    arr = np.array(im, dtype=np.uint8)
    h, w, _ = arr.shape

    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)
    minc = np.minimum(np.minimum(r, g), b)
    maxc = np.maximum(np.maximum(r, g), b)
    chroma = maxc - minc

    cand = (minc >= item["white_thresh"]) & (chroma <= item["chroma_thresh"])

    extra_seeds = []
    for yn, xn in item.get("extra_seeds_norm", []):
        sy, sx = int(yn * h), int(xn * w)
        # Find nearest white pixel within 15px if exact point hits an edge
        found = False
        for dy in range(-15, 16):
            for dx in range(-15, 16):
                yy, xx = sy + dy, sx + dx
                if 0 <= yy < h and 0 <= xx < w and cand[yy, xx]:
                    extra_seeds.append((yy, xx))
                    found = True
                    break
            if found:
                break

    bg = flood_bg(cand, extra_seeds=extra_seeds)

    if "remove_text_band_holes" in item:
        top_frac, bot_frac = item["remove_text_band_holes"]
        y_top = int(h * top_frac)
        y_bot = int(h * bot_frac)
        bg[:y_top, :] |= cand[:y_top, :]
        bg[y_bot:, :] |= cand[y_bot:, :]

    if "remove_right_half_holes" in item:
        x_split = int(w * item["remove_right_half_holes"])
        bg[:, x_split:] |= cand[:, x_split:]

    alpha = np.where(bg, 0.0, 255.0)
    rgb = arr.astype(np.float32)

    # Decontaminate 1px and 2px boundary fringe from white background
    # Works for both neutral and colored anti-aliased edges (e.g. pink edge of red text on white)
    ring1 = dilate4(bg) & (~bg)
    ring2 = dilate4(ring1) & (~bg) & (~ring1)

    decontam_mask = np.ones((h, w), dtype=bool)
    if "decontam_text_only" in item:
        top_frac, bot_frac = item["decontam_text_only"]
        decontam_mask[int(h * top_frac):int(h * bot_frac), :] = False

    for ring, min_floor, strength in [(ring1, 70.0, 1.0), (ring2, 145.0, 0.55)]:
        ys, xs = np.where(ring & decontam_mask)
        if len(ys) == 0:
            continue
        pix_min = minc[ys, xs].astype(np.float32)
        # Any pixel touching white bg with high minc is blended with white (255,255,255)
        whiteness = np.clip((pix_min - min_floor) / (255.0 - min_floor), 0.0, 1.0)
        new_a = np.clip(1.0 - whiteness * strength, 0.04, 1.0)

        for c in range(3):
            fg = (rgb[ys, xs, c] - (1.0 - new_a) * 255.0) / np.maximum(new_a, 0.12)
            rgb[ys, xs, c] = np.clip(fg, 0.0, 255.0)

        alpha[ys, xs] = np.clip(new_a * 255.0, 0.0, 255.0)

    rgba = np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), np.clip(alpha, 0, 255).astype(np.uint8)])
    out_im = Image.fromarray(rgba, mode="RGBA")
    bbox = out_im.getbbox()
    if bbox:
        pad = 10
        out_im = out_im.crop((
            max(0, bbox[0] - pad),
            max(0, bbox[1] - pad),
            min(out_im.width, bbox[2] + pad),
            min(out_im.height, bbox[3] + pad),
        ))
    return out_im


def save_sizes(im: Image.Image, slug: str):
    tmp_master = OUT_DIR / f"_tmp_{slug}.png"
    im.save(tmp_master, format="PNG", dpi=(300, 300))

    for kind, max_cm in SIZES:
        target_px = cm_to_px(max_cm)
        out_path = OUT_DIR / f"{kind}-{slug}-{int(max_cm)}cm-300dpi.png"
        subprocess.run(
            [
                "magick",
                str(tmp_master),
                "-filter", "Lanczos",
                "-resize", f"{target_px}x{target_px}",
                "-units", "PixelsPerInch",
                "-density", "300",
                str(out_path),
            ],
            check=True,
        )
        check = Image.open(out_path)
        print(
            f"  -> {out_path.name}: {check.size[0]}x{check.size[1]} px "
            f"({check.size[0]/300*2.54:.2f}x{check.size[1]/300*2.54:.2f} cm) mode={check.mode}"
        )

    tmp_master.unlink(missing_ok=True)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    cutouts = []
    for item in ITEMS:
        print(f"Processing {item['slug']}...")
        im = clean_cutout(item)
        save_sizes(im, item["slug"])
        cutouts.append((item["slug"], im))

    cell_w, cell_h = 620, 620
    canvas = Image.new("RGBA", (cell_w * 3, cell_h), (28, 34, 46, 255))
    for i, (slug, im) in enumerate(cutouts):
        thumb = im.copy()
        thumb.thumbnail((cell_w - 40, cell_h - 40), Image.Resampling.LANCZOS)
        x = i * cell_w + (cell_w - thumb.width) // 2
        y = (cell_h - thumb.height) // 2
        canvas.paste(thumb, (x, y), thumb)
    canvas.save(PREVIEW, format="PNG")
    print(f"Saved preview: {PREVIEW}")


if __name__ == "__main__":
    main()
