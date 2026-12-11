#!/usr/bin/env python3
"""
Procesa los 4 maestros HD en estilo Sketch Artístico (lápiz de color y tinta fina)
desde diseño_individuales/fotos_copa/masters-sketch-hd/ hacia PNG RGBA transparentes a 300 DPI
(7.2 x 9.0 cm = 850 x 1063 px) con recorte limpio sin halos ni manchas grises:
  - Flood-fill exterior desde los bordes sobre papel blanco/cálido (protege 100% blancos internos)
  - Limpieza de motas sueltas exteriores y suavizado antialiasado de 1 px en el contorno de tinta
  - Cero desenfoque rectangular inferior y cero descontaminación grisácea

Salidas en diseño_individuales/fotos_copa/png-300dpi/:
  - foto-01-nene-mama-7.2x9cm-300dpi.png        (850 x 1063 px, 7.2 x 9.0 cm @ 300 DPI)
  - foto-02-chico-argentina-7.2x9cm-300dpi.png  (850 x 1063 px, 7.2 x 9.0 cm @ 300 DPI)
  - foto-03-nena-remera-rosa-7.2x9cm-300dpi.png (850 x 1063 px, 7.2 x 9.0 cm @ 300 DPI)
  - foto-04-familia-sol-7.2x9cm-300dpi.png      (850 x 1063 px, 7.2 x 9.0 cm @ 300 DPI)
"""

from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
FOTOS_DIR = ROOT / "diseño_individuales" / "fotos_copa"
MASTERS_DIR = FOTOS_DIR / "masters-sketch-hd"
OUT_DIR = FOTOS_DIR / "png-300dpi"

DPI = 300
TARGET_W_CM = 7.2
TARGET_H_CM = 9.0
TARGET_W_PX = round(TARGET_W_CM * 10.0 * DPI / 25.4)  # 850 px
TARGET_H_PX = round(TARGET_H_CM * 10.0 * DPI / 25.4)  # 1063 px
MARGIN_PX = 20  # ~1.7 mm de aire limpio alrededor del retrato

JOBS = [
    ("sketch-01-nene-mama.png", "foto-01-nene-mama-7.2x9cm-300dpi.png", 248.0, 10.0, False, "seal_right_neck"),
    ("sketch-02-chico-argentina.png", "foto-02-chico-argentina-7.2x9cm-300dpi.png", 238.0, 14.0, True, None),
    ("sketch-03-nena-remera-rosa.png", "foto-03-nena-remera-rosa-7.2x9cm-300dpi.png", 232.0, 18.0, True, None),
    ("sketch-04-familia-sol.png", "foto-04-familia-sol-7.2x9cm-300dpi.png", 248.0, 10.0, False, "seal_bottom_familia"),
]


def flood_fill_exterior(
    is_paper: np.ndarray,
    seed_bottom: bool = True,
    skip_right_range: tuple[int, int] | None = None,
) -> np.ndarray:
    """Marca como True todos los píxeles de papel conectados a los bordes exteriores."""
    h, w = is_paper.shape
    exterior = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()

    for x in range(w):
        if is_paper[0, x] and not exterior[0, x]:
            exterior[0, x] = True
            q.append((0, x))
        if seed_bottom and is_paper[h - 1, x] and not exterior[h - 1, x]:
            exterior[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if is_paper[y, 0] and not exterior[y, 0]:
            exterior[y, 0] = True
            q.append((y, 0))
        if skip_right_range is not None and skip_right_range[0] <= y <= skip_right_range[1]:
            continue
        if is_paper[y, w - 1] and not exterior[y, w - 1]:
            exterior[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not exterior[ny, nx] and is_paper[ny, nx]:
                exterior[ny, nx] = True
                q.append((ny, nx))

    return exterior


def keep_largest_components(fg_mask: np.ndarray, min_area: int = 120) -> np.ndarray:
    """Elimina motas o puntos sueltos desconectados del retrato principal."""
    h, w = fg_mask.shape
    visited = np.zeros((h, w), dtype=bool)
    keep = np.zeros((h, w), dtype=bool)

    for y in range(h):
        for x in range(w):
            if fg_mask[y, x] and not visited[y, x]:
                comp = []
                q = deque([(y, x)])
                visited[y, x] = True
                while q:
                    cy, cx = q.popleft()
                    comp.append((cy, cx))
                    for dy in (-1, 0, 1):
                        for dx in (-1, 0, 1):
                            if dy == 0 and dx == 0:
                                continue
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and fg_mask[ny, nx] and not visited[ny, nx]:
                                visited[ny, nx] = True
                                q.append((ny, nx))
                if len(comp) >= min_area:
                    for cy, cx in comp:
                        keep[cy, cx] = True
    return keep


def extract_sketch_clean(
    im: Image.Image,
    lum_thresh: float,
    sat_thresh: float,
    seed_bottom: bool = True,
    seal_mode: str | None = None,
) -> Image.Image:
    """
    Extrae el fondo exterior blanco/papel dejando el retrato 100% sólido y nítido:
      1) Flood-fill desde los bordes exteriores sobre píxeles de papel (lum >= lum_thresh y sat <= sat_thresh).
      2) Elimina motas exteriores aisladas.
      3) Suavizado antialiasado fino (1 px) en el contorno para eliminar dientes de sierra sin halos grises.
    """
    rgb = np.asarray(im.convert("RGB"), dtype=np.float32)
    h, w = rgb.shape[:2]
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    sat = rgb.max(axis=2) - rgb.min(axis=2)

    is_paper = (lum >= lum_thresh) & (sat <= sat_thresh)
    if not seed_bottom:
        # Sellar micro-huecos en el contorno de tinta antes de flood-fill para no filtrar hacia piel/cuello
        filter_sz = 9 if seal_mode == "seal_bottom_familia" else 5
        fg_barrier_img = Image.fromarray(((~is_paper) * 255).astype(np.uint8), mode="L").filter(
            ImageFilter.MaxFilter(filter_sz)
        )
        barrier_arr = np.asarray(fg_barrier_img, dtype=np.uint8).copy()
        skip_right_range = None

        if seal_mode == "seal_right_neck":
            y0, y1 = int(0.58 * h), int(0.80 * h)
            barrier_arr[y0 : y1 + 1, max(0, w - 4) : w] = 255
            skip_right_range = (y0, y1)
        elif seal_mode == "seal_bottom_familia":
            ink_mask = ~is_paper
            # Buscar píxel de tinta más bajo en la zona izquierda y derecha del torso/brazos
            lx0, lx1 = int(0.05 * w), int(0.30 * w)
            rx0, rx1 = int(0.75 * w), int(0.98 * w)
            ly_coords, lx_coords = np.where(ink_mask[int(0.65 * h) :, lx0:lx1])
            ry_coords, rx_coords = np.where(ink_mask[int(0.65 * h) :, rx0:rx1])
            if len(ly_coords) > 0 and len(ry_coords) > 0:
                l_idx = int(np.argmax(ly_coords))
                l_bot_y = int(0.65 * h) + int(ly_coords[l_idx])
                l_bot_x = lx0 + int(lx_coords[l_idx])

                r_idx = int(np.argmax(ry_coords))
                r_bot_y = int(0.65 * h) + int(ry_coords[r_idx])
                r_bot_x = rx0 + int(rx_coords[r_idx])

                barrier_arr[l_bot_y:h, max(0, l_bot_x - 2) : min(w, l_bot_x + 3)] = 255
                barrier_arr[r_bot_y:h, max(0, r_bot_x - 2) : min(w, r_bot_x + 3)] = 255
                barrier_arr[max(0, h - 3) : h, min(l_bot_x, r_bot_x) : max(l_bot_x, r_bot_x) + 1] = 255

        is_paper_sealed = barrier_arr < 128
        exterior = flood_fill_exterior(is_paper_sealed, seed_bottom=False, skip_right_range=skip_right_range)
        # Recuperar el borde exacto de tinta que fue dilatado por la barrera
        ext_img = Image.fromarray((exterior * 255).astype(np.uint8), mode="L").filter(
            ImageFilter.MaxFilter(filter_sz)
        )
        exterior = (np.asarray(ext_img) > 127) & is_paper
    else:
        exterior = flood_fill_exterior(is_paper, seed_bottom=True)
    fg = keep_largest_components(~exterior, min_area=120)

    # Cierre muy fino (3x3) para evitar micro-muescas de 1 px en el contorno exterior
    fg_img = Image.fromarray((fg * 255).astype(np.uint8), mode="L")
    fg_closed = fg_img.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3))

    # Antialiasing sutil de 0.7 px centrado en el borde (sin halos grises ni manchas)
    alpha_blur = fg_closed.filter(ImageFilter.GaussianBlur(radius=0.7))
    alpha_arr = np.asarray(alpha_blur, dtype=np.float32)
    # Comprimir rampa de alfa para que el interior quede 255 sólido y el exterior 0 limpio
    alpha_arr = np.clip((alpha_arr - 40.0) * (255.0 / 175.0), 0.0, 255.0).astype(np.uint8)

    rgba = np.dstack([rgb.astype(np.uint8), alpha_arr])
    return Image.fromarray(rgba, mode="RGBA")


def trim_and_fit_canvas(im: Image.Image) -> Image.Image:
    """Recorta márgenes transparentes sobrantes, escala proporcionalmente y centra en 850x1063."""
    alpha_arr = np.asarray(im.getchannel("A"))
    ys, xs = np.where(alpha_arr >= 20)
    if len(xs) == 0 or len(ys) == 0:
        raise ValueError("La imagen quedó completamente transparente.")
    cropped = im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))

    max_w = TARGET_W_PX - 2 * MARGIN_PX
    max_h = TARGET_H_PX - 2 * MARGIN_PX
    scale = min(max_w / cropped.width, max_h / cropped.height)
    new_w = round(cropped.width * scale)
    new_h = round(cropped.height * scale)

    resized = cropped.resize((new_w, new_h), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (TARGET_W_PX, TARGET_H_PX), (0, 0, 0, 0))
    ox = (TARGET_W_PX - new_w) // 2
    oy = (TARGET_H_PX - new_h) // 2
    canvas.paste(resized, (ox, oy), resized)
    return canvas


def verify_all():
    pngs = sorted(OUT_DIR.glob("*.png"))
    assert len(pngs) == 4, f"Expected 4 PNGs in {OUT_DIR}, got {len(pngs)}: {[p.name for p in pngs]}"
    for p in pngs:
        im = Image.open(p)
        assert im.mode == "RGBA", f"{p.name}: {im.mode}"
        assert im.size == (TARGET_W_PX, TARGET_H_PX), f"{p.name}: {im.size}"
        dpi = im.info.get("dpi", (0, 0))
        assert abs(dpi[0] - 300) < 0.5 and abs(dpi[1] - 300) < 0.5, f"{p.name}: dpi={dpi}"
        a = np.asarray(im.getchannel("A"))
        assert a[0, :].max() == 0 and a[-1, :].max() == 0 and a[:, 0].max() == 0 and a[:, -1].max() == 0
    print("VERIFICACION OK: 4 retratos sketch RGBA 850x1063 (7.2x9.0 cm @ 300 DPI) recorte limpio.")


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_DIR.glob("*.png"):
        old.unlink()

    for master_name, out_name, lum_t, sat_t, seed_bot, seal_m in JOBS:
        master_p = MASTERS_DIR / master_name
        assert master_p.exists(), f"Missing master: {master_p}"
        im_master = Image.open(master_p)
        im_rgba = extract_sketch_clean(
            im_master, lum_thresh=lum_t, sat_thresh=sat_t, seed_bottom=seed_bot, seal_mode=seal_m
        )
        im_final = trim_and_fit_canvas(im_rgba)
        out_p = OUT_DIR / out_name
        im_final.save(out_p, dpi=(DPI, DPI))
        print(f"OK {out_p.name}: {im_final.size} {im_final.mode}")

    verify_all()
