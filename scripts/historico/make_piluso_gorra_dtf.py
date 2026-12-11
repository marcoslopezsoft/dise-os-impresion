#!/usr/bin/env python3
"""
Extracts & prepares the two new Bicho de Liborsi images for DTF printing (300 DPI, RGBA):
1. WhatsApp Image 2026-11-15 at 22.30.08.jpeg -> Piluso (~7.5 cm wide)
   Removes pure black exterior background cleanly via flood-fill.
2. WhatsApp Image 2026-11-15 at 22.30.48.jpeg -> Gorra (9.0 x 6.0 cm, fits 10x6 max)
   Removes exterior checkerboard background cleanly via flood-fill.
"""
import os
from collections import deque
import numpy as np
from PIL import Image, ImageFilter

BASE_DIR = "/home/j4ckp0t/Proyectos/diseños-impresion"
OUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUT_DIR, exist_ok=True)


def floodfill_remove(pil_img: Image.Image, bg_mask_fn, erode_px: int = 1, blur_r: float = 0.8) -> Image.Image:
    rgba = pil_img.convert("RGBA")
    arr = np.array(rgba)
    h, w, _ = arr.shape
    is_bg = bg_mask_fn(arr)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_bg[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))

    while q:
        y, x = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    ext_img = Image.fromarray(np.where(visited, 255, 0).astype(np.uint8), mode="L")
    if erode_px > 0:
        ext_img = ext_img.filter(ImageFilter.MaxFilter(erode_px * 2 + 1))
    alpha_raw = np.where(np.array(ext_img) > 127, 0, 255).astype(np.uint8)
    alpha_smooth = Image.fromarray(alpha_raw, mode="L").filter(ImageFilter.GaussianBlur(radius=blur_r))
    arr[:, :, 3] = np.array(alpha_smooth)
    return Image.fromarray(arr, mode="RGBA")


def process_piluso():
    src = os.path.join(BASE_DIR, "WhatsApp Image 2026-11-15 at 22.30.08.jpeg")
    im = Image.open(src).convert("RGB")
    # Upscale 2x for clean edge removal
    im_ss = im.resize((im.width * 2, im.height * 2), Image.Resampling.LANCZOS)

    def black_bg(arr):
        r, g, b = arr[:, :, 0].astype(np.int16), arr[:, :, 1].astype(np.int16), arr[:, :, 2].astype(np.int16)
        # Pure black / very dark near-black background outside the blue glow/outline
        return (r < 22) & (g < 22) & (b < 28)

    clean = floodfill_remove(im_ss, black_bg, erode_px=1, blur_r=1.0)
    bbox = clean.getbbox()
    if bbox:
        clean = clean.crop(bbox)

    # Target width = 7.5 cm (886 px @ 300 DPI)
    tw = round(7.5 / 2.54 * 300)
    th = round(tw * clean.height / clean.width)
    final_im = clean.resize((tw, th), Image.Resampling.LANCZOS)
    out_path = os.path.join(OUT_DIR, "bicho-piluso-7.5cm-300dpi.png")
    final_im.save(out_path, dpi=(300, 300))
    print(f"bicho-piluso-7.5cm-300dpi.png: {tw}x{th} px | {tw/300*2.54:.1f} x {th/300*2.54:.1f} cm")


def process_gorra():
    src = os.path.join(BASE_DIR, "WhatsApp Image 2026-11-15 at 22.30.48.jpeg")
    im = Image.open(src).convert("RGB")
    im_ss = im.resize((im.width * 2, im.height * 2), Image.Resampling.LANCZOS)

    def checker_bg(arr):
        r, g, b = arr[:, :, 0].astype(np.int16), arr[:, :, 1].astype(np.int16), arr[:, :, 2].astype(np.int16)
        max_c = np.maximum(np.maximum(r, g), b)
        min_c = np.minimum(np.minimum(r, g), b)
        sat = max_c - min_c
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        # Checkerboard is neutral grey/light-grey/white (sat < 22, lum > 130)
        return (sat < 24) & (lum > 125)

    clean = floodfill_remove(im_ss, checker_bg, erode_px=1, blur_r=1.0)
    bbox = clean.getbbox()
    if bbox:
        clean = clean.crop(bbox)

    # Fit inside 9.0 x 6.0 cm (within 10x6 gorra area)
    tw_max = round(9.0 / 2.54 * 300)
    th_max = round(6.0 / 2.54 * 300)
    scale = min(tw_max / clean.width, th_max / clean.height)
    tw, th = round(clean.width * scale), round(clean.height * scale)
    final_im = clean.resize((tw, th), Image.Resampling.LANCZOS)
    out_path = os.path.join(OUT_DIR, "bicho-gorra-9x6cm-300dpi.png")
    final_im.save(out_path, dpi=(300, 300))
    print(f"bicho-gorra-9x6cm-300dpi.png: {tw}x{th} px | {tw/300*2.54:.1f} x {th/300*2.54:.1f} cm")


if __name__ == "__main__":
    process_piluso()
    process_gorra()
