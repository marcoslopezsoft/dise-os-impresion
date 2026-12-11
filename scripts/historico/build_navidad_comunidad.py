#!/usr/bin/env python3
"""
Procesa las ilustraciones navideñas de alta resolución proporcionadas por el usuario
en PNG RGBA transparente a 300 DPI dentro de `output/platos-copas-vasos/`
en tamaños reales para platos (~19 cm), vasos (8 cm) y copas (6 cm).
"""
import os
import subprocess
from collections import deque
import numpy as np
from PIL import Image, ImageFilter

BASE_DIR = "/home/j4ckp0t/Proyectos/diseños-impresion"
OUT_DIR = os.path.join(BASE_DIR, "output", "platos-copas-vasos")
TMP_DIR = os.path.join(BASE_DIR, "scripts", "tmp_navidad")

os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

DPI = 300


def cm_to_px(cm: float) -> int:
    return round(cm / 2.54 * DPI)


def flood_bg(cand: np.ndarray, extra_seeds=None) -> np.ndarray:
    h, w = cand.shape
    bg = np.zeros((h, w), dtype=bool)
    q = deque()

    def push(y, x):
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
        for sx, sy in extra_seeds:
            push(int(sy * h), int(sx * w))

    while q:
        cy, cx = q.popleft()
        if cy > 0 and cand[cy - 1, cx] and not bg[cy - 1, cx]:
            bg[cy - 1, cx] = True
            q.append((cy - 1, cx))
        if cy + 1 < h and cand[cy + 1, cx] and not bg[cy + 1, cx]:
            bg[cy + 1, cx] = True
            q.append((cy + 1, cx))
        if cx > 0 and cand[cy, cx - 1] and not bg[cy, cx - 1]:
            bg[cy, cx - 1] = True
            q.append((cy, cx - 1))
        if cx + 1 < w and cand[cy, cx + 1] and not bg[cy, cx + 1]:
            bg[cy, cx + 1] = True
            q.append((cy, cx + 1))
    return bg


def smooth_cut(arr: np.ndarray, bg: np.ndarray) -> Image.Image:
    alpha = np.where(bg, 0, 255).astype(np.uint8)
    alpha_img = Image.fromarray(alpha, mode="L").filter(ImageFilter.GaussianBlur(radius=0.7))
    alpha_arr = np.array(alpha_img)
    alpha_arr[bg] = 0
    arr[:, :, 3] = alpha_arr
    return Image.fromarray(arr, mode="RGBA")


def save_sizes(im: Image.Image, slug: str, specs):
    """Guarda el PNG en cada medida (tipo, ancho_cm, alto_cm) centrando proporcionalmente."""
    # Recortar al bounding box del contenido
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)

    for tipo, max_w_cm, max_h_cm in specs:
        max_w_px = cm_to_px(max_w_cm)
        max_h_px = cm_to_px(max_h_cm)
        scale = min(max_w_px / im.width, max_h_px / im.height)
        nw = max(1, round(im.width * scale))
        nh = max(1, round(im.height * scale))

        tmp_in = os.path.join(TMP_DIR, f"{slug}_clean.png")
        im.save(tmp_in)
        out_p = os.path.join(OUT_DIR, f"{tipo}-{slug}-{int(max_w_cm)}cm-300dpi.png")
        subprocess.run(
            [
                "magick",
                tmp_in,
                "-filter",
                "Lanczos",
                "-resize",
                f"{nw}x{nh}!",
                "-unsharp",
                "0x0.9+0.9+0.02",
                out_p,
            ],
            check=True,
        )
        final = Image.open(out_p)
        final.save(out_p, dpi=(DPI, DPI))
        print(f"  {os.path.basename(out_p)}: {final.size} ({final.width/DPI*2.54:.1f}x{final.height/DPI*2.54:.1f} cm)")


def process_reno_muneco():
    """WhatsApp Image 2026-11-17 at 15.34.36.jpeg — Reno + Muñeco de nieve (fondo blanco)."""
    p = os.path.join(BASE_DIR, "WhatsApp Image 2026-11-17 at 15.34.36.jpeg")
    im = Image.open(p).convert("RGBA")
    # Recortar borde gris derecho (x < 1200)
    im = im.crop((0, 40, 1195, 1290))
    arr = np.array(im)
    r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)
    minc = np.minimum(np.minimum(r, g), b)
    maxc = np.maximum(np.maximum(r, g), b)
    cand = (minc > 215) & ((maxc - minc) < 22)
    bg = flood_bg(cand, extra_seeds=[(0.50, 0.25), (0.30, 0.80), (0.70, 0.80)])
    clean = smooth_cut(arr, bg)
    print("1) Reno + Muñeco de nieve:")
    save_sizes(clean, "reno-muneco-feliz-navidad", [("plato", 19.0, 19.0), ("vaso", 8.0, 8.0), ("copa", 6.0, 6.0)])


def process_santa_crochet():
    """WhatsApp Image 2026-11-17 at 15.34.37.jpeg — Papá Noel + Reno tejido (fondo ajedrez)."""
    p = os.path.join(BASE_DIR, "WhatsApp Image 2026-11-17 at 15.34.37.jpeg")
    im = Image.open(p).convert("RGBA")
    im = im.crop((14, 14, im.width - 14, im.height - 14))
    arr = np.array(im)
    h, w = arr.shape[:2]
    # Borrar ícono Google Lens abajo izquierda
    arr[int(h * 0.84):, :int(w * 0.135), :3] = 255

    r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)
    minc = np.minimum(np.minimum(r, g), b)
    maxc = np.maximum(np.maximum(r, g), b)
    # Cuadrados grises/blancos neutros del tablero exterior
    cand = (minc > 218) & ((maxc - minc) < 12)
    bg = flood_bg(cand, extra_seeds=[(0.50, 0.22), (0.50, 0.96)])
    clean = smooth_cut(arr, bg)
    print("2) Papá Noel + Reno tejido:")
    save_sizes(clean, "santa-reno-tejido-navidad", [("plato", 19.0, 19.0), ("vaso", 8.0, 8.0), ("copa", 6.0, 6.0)])


def process_santa_arbol():
    """WhatsApp Image 2026-11-17 at 15.34.35df.jpeg — Papá Noel + Reno + Árbol + Regalos."""
    p = os.path.join(BASE_DIR, "WhatsApp Image 2026-11-17 at 15.34.35df.jpeg")
    im = Image.open(p).convert("RGBA")
    arr = np.array(im)
    h, w = arr.shape[:2]
    # Quitar el texto "2do grado C" de abajo (y > 0.805) dejando solo la ilustración + Feliz Navidad
    # Nota: los copos/estrellas sueltos de abajo los limpiamos también para que quede compacto
    arr[int(h * 0.80):, :, :3] = 255
    r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)
    minc = np.minimum(np.minimum(r, g), b)
    maxc = np.maximum(np.maximum(r, g), b)
    cand = (minc > 218) & ((maxc - minc) < 22)
    bg = flood_bg(cand)
    clean = smooth_cut(arr, bg)
    print("3) Papá Noel + Árbol + Reno:")
    save_sizes(clean, "santa-arbol-reno-navidad", [("plato", 19.0, 19.0), ("vaso", 8.0, 8.0), ("copa", 6.0, 6.0)])


def process_santa_trineo():
    """WhatsApp Image 2026-11-17 at 15.34.35.jpeg — Papá Noel en trineo + Feliz Navidad (horizontal)."""
    p = os.path.join(BASE_DIR, "WhatsApp Image 2026-11-17 at 15.34.35.jpeg")
    im = Image.open(p).convert("RGBA")
    im = im.crop((14, 14, im.width - 18, im.height - 14))
    arr = np.array(im)
    h, w = arr.shape[:2]
    # Quitar el círculo gris neutro del ícono Google Lens abajo izquierda sin tocar las patas marrones
    roi = arr[int(h * 0.76):, :int(w * 0.14), :3].astype(int)
    roi_sat = roi.max(axis=2) - roi.min(axis=2)
    lens_mask = roi_sat < 18
    roi[lens_mask] = 255
    arr[int(h * 0.76):, :int(w * 0.14), :3] = roi.astype(np.uint8)

    r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)
    minc = np.minimum(np.minimum(r, g), b)
    maxc = np.maximum(np.maximum(r, g), b)
    # Fondo gris claro + estrellas/copos grises neutros del fondo (baja saturación)
    cand = (minc > 155) & ((maxc - minc) < 18)
    bg = flood_bg(cand, extra_seeds=[(0.55, 0.50), (0.95, 0.50), (0.05, 0.10)])
    clean = smooth_cut(arr, bg)
    print("4) Papá Noel en trineo:")
    save_sizes(clean, "santa-trineo-feliz-navidad", [("plato", 19.0, 19.0), ("vaso", 8.0, 8.0), ("copa", 6.0, 6.0)])


if __name__ == "__main__":
    process_reno_muneco()
    process_santa_crochet()
    process_santa_arbol()
    process_santa_trineo()
