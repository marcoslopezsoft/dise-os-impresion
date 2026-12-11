#!/usr/bin/env python3
"""
Extrae y prepara en alta definición para DTF (PNG RGBA 300 DPI, fondo transparente)
los dos diseños de graduación ("Hijo / Orgullosa / Con Amor, Mamá" y
"Hija / Orgulloso / Con Amor, Papá") de WhatsApp Image 2026-11-17 at 08.35.18.jpeg,
eliminando por completo las ramas de laurel de los costados.
"""
import os
import subprocess
from collections import deque
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = "/home/j4ckp0t/Proyectos/diseños-impresion"
SRC_IMG = os.path.join(BASE_DIR, "WhatsApp Image 2026-11-17 at 08.35.18.jpeg")
OUT_DIR = os.path.join(BASE_DIR, "output")
TMP_DIR = os.path.join(BASE_DIR, "scripts", "tmp_graduacion")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

DPI = 300
TARGET_HEIGHT_CM = 32.0
TARGET_H_PX = round(TARGET_HEIGHT_CM / 2.54 * DPI)  # 3780 px


def erase_laurels(im: Image.Image, left_poly_norm, right_poly_norm, fill_rgb) -> Image.Image:
    out = im.copy()
    w, h = out.size
    draw = ImageDraw.Draw(out)
    for poly in (left_poly_norm, right_poly_norm):
        pts = [(x * w, y * h) for x, y in poly]
        draw.polygon(pts, fill=fill_rgb)
    return out


def upscale_sharp(in_path: str, out_path: str, target_h: int):
    subprocess.run(
        [
            "magick",
            in_path,
            "-filter",
            "Lanczos",
            "-resize",
            f"x{target_h}",
            "-unsharp",
            "0x1.2+1.2+0.02",
            out_path,
        ],
        check=True,
    )


def flood_bg_mask(is_bg_candidate: np.ndarray, extra_seeds=None) -> np.ndarray:
    h, w = is_bg_candidate.shape
    bg = np.zeros((h, w), dtype=bool)
    q = deque()

    def push(y, x):
        if 0 <= y < h and 0 <= x < w and is_bg_candidate[y, x] and not bg[y, x]:
            bg[y, x] = True
            q.append((y, x))

    for x in range(w):
        push(0, x)
        push(h - 1, x)
    for y in range(h):
        push(y, 0)
        push(y, w - 1)
    if extra_seeds:
        for sx, sy in extra_seeds:
            push(int(sy * h), int(sx * w))

    while q:
        cy, cx = q.popleft()
        if cy > 0 and is_bg_candidate[cy - 1, cx] and not bg[cy - 1, cx]:
            bg[cy - 1, cx] = True
            q.append((cy - 1, cx))
        if cy + 1 < h and is_bg_candidate[cy + 1, cx] and not bg[cy + 1, cx]:
            bg[cy + 1, cx] = True
            q.append((cy + 1, cx))
        if cx > 0 and is_bg_candidate[cy, cx - 1] and not bg[cy, cx - 1]:
            bg[cy, cx - 1] = True
            q.append((cy, cx - 1))
        if cx + 1 < w and is_bg_candidate[cy, cx + 1] and not bg[cy, cx + 1]:
            bg[cy, cx + 1] = True
            q.append((cy, cx + 1))

    return bg


def remove_dark_bg(img_path: str, out_path: str):
    im = Image.open(img_path).convert("RGBA")
    arr = np.array(im)
    r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)
    maxc = np.maximum(np.maximum(r, g), b)

    cand = maxc < 52
    seeds = [
        (0.89, 0.17),
        (0.80, 0.50),
        (0.20, 0.50),
        (0.50, 0.77),
    ]
    bg = flood_bg_mask(cand, extra_seeds=seeds)

    alpha = np.where(bg, 0, 255).astype(np.uint8)
    alpha_img = Image.fromarray(alpha, mode="L").filter(ImageFilter.GaussianBlur(radius=0.8))
    alpha_arr = np.array(alpha_img)
    alpha_arr[bg] = 0
    arr[:, :, 3] = alpha_arr

    out = Image.fromarray(arr, mode="RGBA")
    out.save(out_path, dpi=(DPI, DPI))
    return out.size


def remove_light_bg(img_path: str, out_path: str):
    im = Image.open(img_path).convert("RGBA")
    arr = np.array(im)
    h, w = arr.shape[:2]
    r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)
    minc = np.minimum(np.minimum(r, g), b)
    maxc = np.maximum(np.maximum(r, g), b)
    sat = maxc - minc

    # Fondo blanco/gris claro exterior
    cand = (minc > 175) & (sat < 32)
    bg = flood_bg_mask(cand)

    # También volver transparentes los huecos blancos cerrados entre letras/cintas,
    # EXCEPTO en la banda del diploma enrollado (y entre 0.74 y 0.84)
    y_idx = np.arange(h)[:, None] / float(h)
    not_diploma = (y_idx < 0.745) | (y_idx > 0.840)
    enclosed_white = (minc > 195) & (sat < 26) & not_diploma
    bg = bg | enclosed_white

    alpha = np.where(bg, 0, 255).astype(np.uint8)
    alpha_img = Image.fromarray(alpha, mode="L").filter(ImageFilter.GaussianBlur(radius=0.8))
    alpha_arr = np.array(alpha_img)
    alpha_arr[bg] = 0
    arr[:, :, 3] = alpha_arr

    out = Image.fromarray(arr, mode="RGBA")
    out.save(out_path, dpi=(DPI, DPI))
    return out.size


if __name__ == "__main__":
    full = Image.open(SRC_IMG).convert("RGB")
    w, h = full.size

    # --- 1. DISEÑO IZQUIERDO: HIJO / ORGULLOSA / CON AMOR, MAMÁ ---
    left_crop = full.crop((int(w * 0.125), int(h * 0.165), int(w * 0.425), int(h * 0.922)))
    left_branch_L = [
        (0.00, 0.45), (0.19, 0.48), (0.20, 0.53), (0.16, 0.62),
        (0.16, 0.70), (0.23, 0.70), (0.24, 0.77), (0.00, 0.77),
    ]
    right_branch_L = [
        (0.84, 0.47), (1.00, 0.47), (1.00, 0.77), (0.76, 0.77),
        (0.77, 0.70), (0.85, 0.68), (0.85, 0.56), (0.81, 0.52),
    ]
    left_clean = erase_laurels(left_crop, left_branch_L, right_branch_L, (0, 0, 0))
    left_clean_path = os.path.join(TMP_DIR, "left_no_laurel.png")
    left_clean.save(left_clean_path)

    left_hd_path = os.path.join(TMP_DIR, "left_hd.png")
    upscale_sharp(left_clean_path, left_hd_path, TARGET_H_PX)
    out_left = os.path.join(OUT_DIR, "graduacion-hijo-mama-remera-oscura-300dpi.png")
    sz_l = remove_dark_bg(left_hd_path, out_left)
    print(f"Hijo (oscura): {sz_l} -> {sz_l[0]/DPI*2.54:.1f} x {sz_l[1]/DPI*2.54:.1f} cm")

    # --- 2. DISEÑO DERECHO: HIJA / ORGULLOSO / CON AMOR, PAPÁ ---
    right_crop = full.crop((int(w * 0.566), int(h * 0.165), int(w * 0.865), int(h * 0.922)))
    left_branch_R = [
        (0.00, 0.45), (0.19, 0.48), (0.20, 0.53), (0.15, 0.62),
        (0.16, 0.70), (0.23, 0.70), (0.24, 0.77), (0.00, 0.77),
    ]
    right_branch_R = [
        (0.84, 0.47), (1.00, 0.47), (1.00, 0.77), (0.76, 0.77),
        (0.77, 0.70), (0.85, 0.68), (0.85, 0.56), (0.81, 0.52),
    ]
    right_clean = erase_laurels(right_crop, left_branch_R, right_branch_R, (255, 255, 255))
    right_clean_path = os.path.join(TMP_DIR, "right_no_laurel.png")
    right_clean.save(right_clean_path)

    right_hd_path = os.path.join(TMP_DIR, "right_hd.png")
    upscale_sharp(right_clean_path, right_hd_path, TARGET_H_PX)
    out_right = os.path.join(OUT_DIR, "graduacion-hija-papa-remera-blanca-300dpi.png")
    sz_r = remove_light_bg(right_hd_path, out_right)
    print(f"Hija (blanca): {sz_r} -> {sz_r[0]/DPI*2.54:.1f} x {sz_r[1]/DPI*2.54:.1f} cm")
