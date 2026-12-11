#!/usr/bin/env python3
"""Actualiza las 4 piezas regeneradas en HD y re-genera las planchas."""

import os
from collections import deque
import numpy as np
from PIL import Image, ImageFilter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_UV = os.path.join(BASE, "output", "uv")
OUT_TX = os.path.join(BASE, "output", "textil")
ART = "/home/j4ckp0t/.gemini/antigravity-cli/brain/756290c3-f2ff-4d57-b0ba-714a611197b3"
DPI = 300


def cm_to_px(cm: float) -> int:
    return round(cm * 10 * DPI / 25.4)


def remove_exterior_bg(im: Image.Image, target_rgb, tol: int = 35, feather: float = 0.8) -> Image.Image:
    rgba = im.convert("RGBA")
    arr = np.array(rgba)
    h, w, _ = arr.shape
    rgb = arr[:, :, :3].astype(np.int16)
    tr, tg, tb = target_rgb
    dist = np.sqrt((rgb[:, :, 0] - tr) ** 2 + (rgb[:, :, 1] - tg) ** 2 + (rgb[:, :, 2] - tb) ** 2)
    is_bg = dist <= tol

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_bg[0, x]: visited[0, x] = True; q.append((0, x))
        if is_bg[h - 1, x] and not visited[h - 1, x]: visited[h - 1, x] = True; q.append((h - 1, x))
    for y in range(h):
        if is_bg[y, 0]: visited[y, 0] = True; q.append((y, 0))
        if is_bg[y, w - 1] and not visited[y, w - 1]: visited[y, w - 1] = True; q.append((y, w - 1))
    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    alpha = np.where(visited, 0, 255).astype(np.uint8)
    if feather > 0:
        a_img = Image.fromarray(alpha, mode="L").filter(ImageFilter.GaussianBlur(radius=feather))
        a_np = np.array(a_img)
        a_np = np.where(visited, np.minimum(a_np, 30), np.maximum(a_np, 225))
        a_np[visited] = 0
        alpha = a_np.astype(np.uint8)
    arr[:, :, 3] = alpha
    out = Image.fromarray(arr, mode="RGBA")
    bbox = out.getbbox()
    return out.crop(bbox) if bbox else out


def save_w(im: Image.Image, path: str, width_cm: float, height_cm: float = None):
    w_px = cm_to_px(width_cm)
    h_px = cm_to_px(height_cm) if height_cm else round(im.height * (w_px / im.width))
    out = im.resize((w_px, h_px), Image.Resampling.LANCZOS)
    out.save(path, dpi=(DPI, DPI))
    print(f"OK {os.path.basename(path)}: {w_px}x{h_px} px")


if __name__ == "__main__":
    # 1. Snoopy persona favorita
    p1 = os.path.join(ART, "mug_wrap_eres_mi_persona_favorita_1795476915214.jpg")
    im1 = Image.open(p1).convert("RGBA")
    w, h = im1.size
    im1 = im1.crop((int(w * 0.015), int(h * 0.02), int(w * 0.985), int(h * 0.98)))
    save_w(im1, os.path.join(OUT_UV, "taza-snoopy-persona-favorita-20cm-300dpi.png"), 20.0)

    # 2. Snoopy gracias vida
    p2 = os.path.join(ART, "mug_wrap_gracias_beagle_1795476914017.jpg")
    im2 = Image.open(p2).convert("RGBA")
    save_w(im2, os.path.join(OUT_UV, "taza-snoopy-gracias-vida-20cm-300dpi.png"), 20.0)

    # 3. PR Redondos espalda
    p3 = os.path.join(ART, "tshirt_back_graphic_el_amor_1795476917369.jpg")
    im3 = remove_exterior_bg(Image.open(p3), (0, 0, 0), tol=25)
    save_w(im3, os.path.join(OUT_TX, "pr-redondos-espalda-30cm-300dpi.png"), 30.0)

    # 4. Logo Ministerio Apostólico
    p4 = os.path.join(ART, "church_ministry_seal_logo_v2_1795476950105.jpg")
    im4 = remove_exterior_bg(Image.open(p4), (255, 255, 255), tol=35)
    save_w(im4, os.path.join(OUT_TX, "escuelita-logo-ministerio-5x5cm-300dpi.png"), 5.0, 5.0)
    save_w(im4, os.path.join(OUT_TX, "escuelita-logo-ministerio-7x7cm-300dpi.png"), 7.0, 7.0)
