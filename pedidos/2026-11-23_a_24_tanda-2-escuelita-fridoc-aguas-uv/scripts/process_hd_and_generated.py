#!/usr/bin/env python3
"""Procesa imágenes generadas y referencias HD a PNG RGBA 300 DPI en tanda-2/output/uv y textil."""

import os
import subprocess
from collections import deque
import numpy as np
from PIL import Image, ImageFilter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(BASE, "referencias")
OUT_UV = os.path.join(BASE, "output", "uv")
OUT_TX = os.path.join(BASE, "output", "textil")
ARTIFACT_DIR = "/home/j4ckp0t/.gemini/antigravity-cli/brain/756290c3-f2ff-4d57-b0ba-714a611197b3"

DPI = 300


def cm_to_px(cm: float) -> int:
    return round(cm * 10 * DPI / 25.4)


def remove_exterior_bg(im: Image.Image, target_rgb=(255, 255, 255), tol=36, feather=1.0) -> Image.Image:
    """Elimina solo el fondo exterior conectado a los bordes mediante flood-fill."""
    rgba = im.convert("RGBA")
    arr = np.array(rgba)
    h, w, _ = arr.shape
    rgb = arr[:, :, :3].astype(np.float32)
    tr, tg, tb = target_rgb
    dist = np.sqrt((rgb[:, :, 0] - tr) ** 2 + (rgb[:, :, 1] - tg) ** 2 + (rgb[:, :, 2] - tb) ** 2)
    is_bg_cand = dist <= tol

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_bg_cand[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if is_bg_cand[h - 1, x] and not visited[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if is_bg_cand[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if is_bg_cand[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))

    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg_cand[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    alpha = np.where(visited, 0, 255).astype(np.uint8)
    alpha_img = Image.fromarray(alpha, mode="L")
    if feather > 0:
        alpha_img = alpha_img.filter(ImageFilter.GaussianBlur(radius=feather))
        # Mantener interior sólido
        a_np = np.array(alpha_img)
        a_np = np.where(visited, np.minimum(a_np, 40), np.maximum(a_np, 220))
        a_np[visited] = 0
        alpha_img = Image.fromarray(a_np.astype(np.uint8), mode="L")

    arr[:, :, 3] = np.array(alpha_img)
    out = Image.fromarray(arr, mode="RGBA")
    bbox = out.getbbox()
    if bbox:
        out = out.crop(bbox)
    return out


def remove_enclosed_pockets(im: Image.Image, target_rgb, seeds_norm, tol: float = 28.0, search_radius: int = 10) -> Image.Image:
    """Elimina bolsillos cerrados de un color objetivo en coordenadas normalizadas (x_frac, y_frac)."""
    rgba = im.convert("RGBA")
    arr = np.array(rgba)
    h, w, _ = arr.shape
    rgb = arr[:, :, :3].astype(np.float32)
    tr, tg, tb = target_rgb
    dist = np.sqrt((rgb[:, :, 0] - tr) ** 2 + (rgb[:, :, 1] - tg) ** 2 + (rgb[:, :, 2] - tb) ** 2)
    is_target = (dist <= tol) & (arr[:, :, 3] > 0)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for sx_f, sy_f in seeds_norm:
        sy, sx = int(sy_f * h), int(sx_f * w)
        found = None
        for dy in range(-search_radius, search_radius + 1):
            for dx in range(-search_radius, search_radius + 1):
                ny, nx = sy + dy, sx + dx
                if 0 <= ny < h and 0 <= nx < w and is_target[ny, nx]:
                    found = (ny, nx)
                    break
            if found:
                break
        if found and not visited[found]:
            visited[found] = True
            q.append(found)
    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_target[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    arr[visited, 3] = 0
    return Image.fromarray(arr, mode="RGBA")


def save_resized_300dpi(im: Image.Image, out_path: str, width_cm: float, height_cm: float = None):
    w_px = cm_to_px(width_cm)
    if height_cm is None:
        h_px = round(im.height * (w_px / im.width))
    else:
        h_px = cm_to_px(height_cm)
    resized = im.resize((w_px, h_px), Image.Resampling.LANCZOS)
    resized.save(out_path, dpi=(DPI, DPI))
    print(f"OK {os.path.basename(out_path)}: {w_px}x{h_px} px ({w_px*25.4/DPI/10:.1f}x{h_px*25.4/DPI/10:.1f} cm @ 300 DPI)")


def upscale_with_magick(src_path: str, tmp_path: str, scale_pct: int = 200):
    subprocess.run(
        ["magick", src_path, "-resize", f"{scale_pct}%", "-unsharp", "0x1.2+1.0+0.02", tmp_path],
        check=True,
    )


if __name__ == "__main__":
    # 1. Generados por IA sobre blanco puro -> quitar fondo y exportar a 300 DPI
    snoopy_src = os.path.join(ARTIFACT_DIR, "gen_snoopy_egresado_1795474901237.jpg")
    if os.path.exists(snoopy_src):
        im = remove_exterior_bg(Image.open(snoopy_src), (255, 255, 255), tol=35)
        save_resized_300dpi(im, os.path.join(OUT_UV, "taza-snoopy-egresado-19x8.5cm-300dpi.png"), 19.0)

    nav_trio_src = os.path.join(ARTIFACT_DIR, "gen_mi_primera_navidad_trio_clean_1795474931912.jpg")
    if os.path.exists(nav_trio_src):
        im = remove_exterior_bg(Image.open(nav_trio_src), (255, 255, 255), tol=35)
        save_resized_300dpi(im, os.path.join(OUT_TX, "mi-primera-navidad-trio-body-16cm-300dpi.png"), 16.0)

    escuelita_src = os.path.join(ARTIFACT_DIR, "gen_escuelita_biblica_fixed_1795474938938.jpg")
    if os.path.exists(escuelita_src):
        im = remove_exterior_bg(Image.open(escuelita_src), (255, 255, 255), tol=35)
        im = remove_enclosed_pockets(im, (255, 255, 255), [(0.858, 0.240), (0.705, 0.790)], tol=45.0)
        # Variantes por talle según tabla manuscrita (WA0000)
        save_resized_300dpi(im, os.path.join(OUT_TX, "escuelita-biblica-15x15cm-talle6-8-300dpi.png"), 15.0)
        save_resized_300dpi(im, os.path.join(OUT_TX, "escuelita-biblica-20x25cm-talle10a16-300dpi.png"), 20.0, 25.0)
        save_resized_300dpi(im, os.path.join(OUT_TX, "escuelita-biblica-30x30cm-talle1a4-300dpi.png"), 30.0)

    # 2. Logo Ministerio Apostólico (WA0014) -> 5x5 cm y 7x7 cm
    min_src = os.path.join(REF, "IMG-20261121-WA0014.jpg")
    if os.path.exists(min_src):
        tmp = "/tmp/min_hd.png"
        upscale_with_magick(min_src, tmp, 250)
        im = remove_exterior_bg(Image.open(tmp), (255, 255, 255), tol=45)
        save_resized_300dpi(im, os.path.join(OUT_TX, "escuelita-logo-ministerio-5x5cm-300dpi.png"), 5.0, 5.0)
        save_resized_300dpi(im, os.path.join(OUT_TX, "escuelita-logo-ministerio-7x7cm-300dpi.png"), 7.0, 7.0)

    # 3. Aguas de Formosa Sector Mecánica (18/11 WA0030) -> fondo negro removido
    af_mec = os.path.join(REF, "IMG-20261118-WA0030.jpg")
    if os.path.exists(af_mec):
        tmp = "/tmp/af_mec_hd.png"
        upscale_with_magick(af_mec, tmp, 220)
        im = remove_exterior_bg(Image.open(tmp), (0, 0, 0), tol=28)
        save_resized_300dpi(im, os.path.join(OUT_TX, "af-sector-mecanica-30cm-300dpi.png"), 30.0)

    # 4. Aguas de Formosa Desobstrucción (23/11 WA0003, WA0004, WA0005)
    for fname, out_name in [
        ("IMG-20261123-WA0003.jpg", "af-camion-vw-desobstruccion-30cm-300dpi.png"),
        ("IMG-20261123-WA0004.jpg", "af-camion-iveco-desobstruccion-30cm-300dpi.png"),
        ("IMG-20261123-WA0005.jpg", "af-engranaje-desobstruccion-30cm-300dpi.png"),
    ]:
        p = os.path.join(REF, fname)
        if os.path.exists(p):
            tmp = f"/tmp/{out_name}.png"
            upscale_with_magick(p, tmp, 220)
            im = remove_exterior_bg(Image.open(tmp), (0, 0, 0), tol=28)
            if fname == "IMG-20261123-WA0004.jpg":
                im = remove_enclosed_pockets(im, (0, 0, 0), [(0.78, 0.50)], tol=22.0, search_radius=2)
            save_resized_300dpi(im, os.path.join(OUT_TX, out_name), 30.0)

    # 5. ¡Felicitaciones Profe! Mamá y Papá (22/11 WA0009) -> 30 cm y pecho 10 cm
    profe_foto = os.path.join(REF, "IMG-20261122-WA0009.jpg")
    if os.path.exists(profe_foto):
        tmp = "/tmp/profe_foto_hd.png"
        upscale_with_magick(profe_foto, tmp, 250)
        im = remove_exterior_bg(Image.open(tmp), (255, 255, 255), tol=30)
        save_resized_300dpi(im, os.path.join(OUT_TX, "felicitaciones-profe-mama-papa-30cm-300dpi.png"), 30.0)
        save_resized_300dpi(im, os.path.join(OUT_TX, "felicitaciones-profe-mama-papa-pecho-10cm-300dpi.png"), 10.0)

    # 6. Foto nena abejita (22/11 WA0002) -> full HD 24 cm @ 300 DPI
    abejita = os.path.join(REF, "IMG-20261122-WA0002.jpg")
    if os.path.exists(abejita):
        im = Image.open(abejita).convert("RGBA")
        save_resized_300dpi(im, os.path.join(OUT_TX, "foto-nena-abejita-24cm-300dpi.png"), 24.0)

    # 7. Taza "QUE TUS Sueños SEAN MÁS GRANDES QUE TUS MIEDOS" (23/11 WA0002)
    suenos = os.path.join(REF, "IMG-20261123-WA0002.jpg")
    if os.path.exists(suenos):
        tmp = "/tmp/suenos_hd.png"
        upscale_with_magick(suenos, tmp, 200)
        im = Image.open(tmp).convert("RGBA")
        # Recortar bordes grises del screenshot
        w, h = im.size
        im = im.crop((int(w * 0.14), int(h * 0.04), int(w * 0.86), int(h * 0.96)))
        im = remove_exterior_bg(im, (255, 255, 255), tol=45)
        save_resized_300dpi(im, os.path.join(OUT_UV, "taza-suenos-grandes-9cm-300dpi.png"), 9.0)

    # 8. Tazas Snoopy y Lilo & Stitch (18/11 WA0033, WA0034, WA0035) -> 20 x 8.5 cm
    for fname, out_name in [
        ("IMG-20261118-WA0033.jpg", "taza-snoopy-persona-favorita-20cm-300dpi.png"),
        ("IMG-20261118-WA0034.jpg", "taza-snoopy-gracias-vida-20cm-300dpi.png"),
        ("IMG-20261118-WA0035.jpg", "taza-lilo-stitch-angel-20cm-300dpi.png"),
    ]:
        p = os.path.join(REF, fname)
        if os.path.exists(p):
            tmp = f"/tmp/{out_name}.png"
            upscale_with_magick(p, tmp, 240)
            im = Image.open(tmp).convert("RGBA")
            save_resized_300dpi(im, os.path.join(OUT_UV, out_name), 20.0)
