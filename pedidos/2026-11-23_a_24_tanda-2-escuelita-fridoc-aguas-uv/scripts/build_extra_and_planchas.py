#!/usr/bin/env python3
"""Extrae Homero, Milagros, PR/Redondos y calcula/arma las planchas UV (50x57) y Textil (57x100)."""

import os
import math
import subprocess
import numpy as np
from PIL import Image, ImageEnhance

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(BASE, "referencias")
SRC_TX = os.path.join(BASE, "src", "textil")
OUT_UV = os.path.join(BASE, "output", "uv")
OUT_TX = os.path.join(BASE, "output", "textil")

DPI = 300


def cm_to_px(cm: float) -> int:
    return round(cm * 10 * DPI / 25.4)


def extract_homero():
    p = os.path.join(REF, "IMG-20261118-WA0008.jpg")
    if not os.path.exists(p):
        return
    im = Image.open(p).convert("RGBA")
    w, h = im.size
    # Recortar la zona central de la taza donde está Homero con el libro
    crop = im.crop((int(w * 0.17), int(h * 0.08), int(w * 0.80), int(h * 0.93)))
    tmp = "/tmp/homero_hd.png"
    crop.save(tmp)
    subprocess.run(["magick", tmp, "-resize", "220%", "-unsharp", "0x1.2+1.0+0.02", tmp], check=True)
    hd = Image.open(tmp).convert("RGBA")
    arr = np.array(hd)
    r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)
    # Fondo de la taza es blanco/gris claro/azul cielo; Homero es amarillo, marrón, verde libro, negro contorno, camisa blanca
    # Quitamos azul cielo y gris/blanco exterior con flood-fill desde bordes
    from collections import deque
    hh, ww, _ = arr.shape
    is_sky_or_white = ((b > r + 25) & (b > g + 5)) | ((r > 195) & (g > 195) & (b > 195)) | ((r < 40) & (g < 40) & (b < 40) & (np.arange(hh)[:, None] > hh * 0.88))
    visited = np.zeros((hh, ww), dtype=bool)
    q = deque()
    for x in range(ww):
        if is_sky_or_white[0, x]:
            visited[0, x] = True; q.append((0, x))
        if is_sky_or_white[hh - 1, x]:
            visited[hh - 1, x] = True; q.append((hh - 1, x))
    for y in range(hh):
        if is_sky_or_white[y, 0]:
            visited[y, 0] = True; q.append((y, 0))
        if is_sky_or_white[y, ww - 1]:
            visited[y, ww - 1] = True; q.append((y, ww - 1))
    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < hh and 0 <= nx < ww and not visited[ny, nx] and is_sky_or_white[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))
    arr[visited, 3] = 0
    out = Image.fromarray(arr, mode="RGBA")
    bbox = out.getbbox()
    if bbox:
        out = out.crop(bbox)
    w_px = cm_to_px(8.5)
    h_px = round(out.height * (w_px / out.width))
    out = out.resize((w_px, h_px), Image.Resampling.LANCZOS)
    out_path = os.path.join(OUT_UV, "taza-homero-fin-de-mes-8.5cm-300dpi.png")
    out.save(out_path, dpi=(DPI, DPI))
    print(f"OK taza-homero-fin-de-mes-8.5cm-300dpi.png: {w_px}x{h_px} px")


def extract_milagros():
    p = os.path.join(REF, "IMG-20261123-WA0001.jpg")
    if not os.path.exists(p):
        return
    im = Image.open(p).convert("L")
    w, h = im.size
    crop = im.crop((int(w * 0.03), int(h * 0.17), int(w * 0.82), int(h * 0.81)))
    tmp = "/tmp/milagros_hd.png"
    crop.save(tmp)
    subprocess.run(["magick", tmp, "-resize", "250%", "-contrast-stretch", "2%x2%", tmp], check=True)
    gray = np.array(Image.open(tmp).convert("L"))
    # Solo tinta negra sobre transparente
    alpha = np.clip((175 - gray.astype(np.float32)) * 3.0, 0, 255).astype(np.uint8)
    hh, ww = alpha.shape
    rgba = np.zeros((hh, ww, 4), dtype=np.uint8)
    rgba[:, :, :3] = 15
    rgba[:, :, 3] = alpha
    out = Image.fromarray(rgba, mode="RGBA")
    bbox = out.getbbox()
    if bbox:
        out = out.crop(bbox)
    w_px = cm_to_px(9.0)
    h_px = round(out.height * (w_px / out.width))
    out = out.resize((w_px, h_px), Image.Resampling.LANCZOS)
    out_path = os.path.join(OUT_UV, "taza-milagros-buenas-personas-9cm-300dpi.png")
    out.save(out_path, dpi=(DPI, DPI))
    print(f"OK taza-milagros-buenas-personas-9cm-300dpi.png: {w_px}x{h_px} px")


def build_pr_redondos():
    # Pecho SVG: "Si no hay amor / que no haya nada" + PR con corona
    pecho_svg = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="80mm" viewBox="0 0 100 80">
  <text x="50" y="22" font-family="'Freebooter Script', cursive" font-size="13" fill="#FFFFFF" text-anchor="middle">Si no hay amor</text>
  <text x="50" y="36" font-family="'Freebooter Script', cursive" font-size="13" fill="#FFFFFF" text-anchor="middle">que no haya nada</text>
  <!-- Corona blanca -->
  <polygon points="39,46 42,39 47,43 50,37 53,43 58,39 61,46" fill="#FFFFFF"/>
  <!-- PR rojo -->
  <text x="50" y="68" font-family="'Anton', 'Bebas Neue', sans-serif" font-size="25" font-weight="900" fill="#E31E24" text-anchor="middle" letter-spacing="1">PR</text>
</svg>
"""
    svg_p = os.path.join(SRC_TX, "pr-redondos-pecho.svg")
    png_p = os.path.join(OUT_TX, "pr-redondos-pecho-10x8cm-300dpi.png")
    with open(svg_p, "w", encoding="utf-8") as f:
        f.write(pecho_svg)
    subprocess.run(["inkscape", svg_p, "--export-type=png", f"--export-filename={png_p}",
                    f"--export-width={cm_to_px(10)}", f"--export-height={cm_to_px(8)}"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    Image.open(png_p).save(png_p, dpi=(DPI, DPI))
    print(f"OK pr-redondos-pecho-10x8cm-300dpi.png")

    # Espalda: extraer el Indio Solari + texto limpio desde WA0003
    p = os.path.join(REF, "IMG-20261122-WA0003.jpg")
    if os.path.exists(p):
        im = Image.open(p).convert("RGBA")
        w, h = im.size
        crop = im.crop((int(w * 0.59), int(h * 0.30), int(w * 0.92), int(h * 0.72)))
        tmp = "/tmp/pr_espalda.png"
        crop.save(tmp)
        subprocess.run(["magick", tmp, "-resize", "320%", "-unsharp", "0x1.2+1.0+0.02", tmp], check=True)
        hd = Image.open(tmp).convert("RGBA")
        arr = np.array(hd)
        # Fondo azul marino oscuro de la remera -> transparente
        r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)
        is_navy = (b > r + 10) & (r < 55) & (g < 65) & (b < 95)
        arr[is_navy, 3] = 0
        out = Image.fromarray(arr, mode="RGBA")
        bbox = out.getbbox()
        if bbox:
            out = out.crop(bbox)
        w_px = cm_to_px(30.0)
        h_px = round(out.height * (w_px / out.width))
        out = out.resize((w_px, h_px), Image.Resampling.LANCZOS)
        out_p = os.path.join(OUT_TX, "pr-redondos-espalda-30cm-300dpi.png")
        out.save(out_p, dpi=(DPI, DPI))
        print(f"OK pr-redondos-espalda-30cm-300dpi.png: {w_px}x{h_px} px")


def pack_sheet(items, sheet_w_cm: float, gap_cm: float = 0.8):
    """Empaqueta (nombre, path, qty) en una plancha de ancho fijo usando shelf packing."""
    sheet_w_px = cm_to_px(sheet_w_cm)
    gap_px = cm_to_px(gap_cm)
    expanded = []
    for name, path, qty in items:
        if not os.path.exists(path):
            print(f"WARN falta {path}")
            continue
        im = Image.open(path)
        for _ in range(qty):
            expanded.append((name, im.size[0], im.size[1], path))
    # Ordenar por alto descendente para mejor aprovechamiento
    expanded.sort(key=lambda x: -x[2])

    x, y, row_h = gap_px, gap_px, 0
    placements = []
    for name, w, h, path in expanded:
        if x + w + gap_px > sheet_w_px:
            x = gap_px
            y += row_h + gap_px
            row_h = 0
        placements.append((name, x, y, w, h, path))
        x += w + gap_px
        row_h = max(row_h, h)

    total_h_px = y + row_h + gap_px
    total_h_cm = total_h_px * 25.4 / DPI / 10.0
    return placements, sheet_w_px, total_h_px, total_h_cm


def render_sheet(placements, w_px, h_px, out_path):
    canvas = Image.new("RGBA", (w_px, h_px), (0, 0, 0, 0))
    cache = {}
    for _, x, y, w, h, path in placements:
        if path not in cache:
            cache[path] = Image.open(path).convert("RGBA")
        canvas.paste(cache[path], (x, y), cache[path])
    canvas.save(out_path, dpi=(DPI, DPI))
    print(f"PLANCHA {os.path.basename(out_path)}: {w_px}x{h_px} px ({w_px*25.4/DPI/10:.1f}x{h_px*25.4/DPI/10:.1f} cm @ 300 DPI) - {len(placements)} piezas")


if __name__ == "__main__":
    extract_homero()
    extract_milagros()
    build_pr_redondos()

    # Exportar variante 10x11 cm del engranaje AF Sector Desobstrucción (6 unidades)
    eng_30 = os.path.join(OUT_TX, "af-engranaje-desobstruccion-30cm-300dpi.png")
    if os.path.exists(eng_30):
        eng_im = Image.open(eng_30).convert("RGBA")
        eng_10 = eng_im.resize((cm_to_px(10.0), cm_to_px(11.0)), Image.Resampling.LANCZOS)
        eng_10_p = os.path.join(OUT_TX, "af-engranaje-desobstruccion-10x11cm-300dpi.png")
        eng_10.save(eng_10_p, dpi=(DPI, DPI))
        print(f"OK af-engranaje-desobstruccion-10x11cm-300dpi.png: {eng_10.size[0]}x{eng_10.size[1]} px")

    # Calcular plancha UV (50 cm ancho, objetivo 50x57 cm)
    uv_items = [
        ("taza-flork-paciencia", os.path.join(OUT_UV, "taza-flork-paciencia-8.5x11cm-300dpi.png"), 1),
        ("taza-flork-error", os.path.join(OUT_UV, "taza-flork-error-8.5x10.5cm-300dpi.png"), 1),
        ("taza-cara-de-culo", os.path.join(OUT_UV, "taza-cara-de-culo-8.5x9.5cm-300dpi.png"), 1),
        ("taza-flork-viboras", os.path.join(OUT_UV, "taza-flork-viboras-19.5x9cm-300dpi.png"), 1),
        ("taza-homero", os.path.join(OUT_UV, "taza-homero-fin-de-mes-8.5cm-300dpi.png"), 1),
        ("taza-snoopy-egresado", os.path.join(OUT_UV, "taza-snoopy-egresado-19x8.5cm-300dpi.png"), 1),
        ("taza-milagros", os.path.join(OUT_UV, "taza-milagros-buenas-personas-9cm-300dpi.png"), 1),
        ("taza-suenos", os.path.join(OUT_UV, "taza-suenos-grandes-9cm-300dpi.png"), 1),
        ("taza-luciana", os.path.join(OUT_UV, "taza-mi-primer-ano-luciana-9x8.5cm-300dpi.png"), 1),
        ("copa-vida", os.path.join(OUT_UV, "copa-vida-momentos-6.5x6.5cm-300dpi.png"), 1),
        ("copa-magia", os.path.join(OUT_UV, "copa-magia-conectar-6.5x6.5cm-300dpi.png"), 1),
        ("copa-suerte", os.path.join(OUT_UV, "copa-suerte-coincidir-6.5x6.5cm-300dpi.png"), 1),
        ("copa-aventuras", os.path.join(OUT_UV, "copa-aventuras-esperan-6.5x6.5cm-300dpi.png"), 1),
        ("copa-brindis", os.path.join(OUT_UV, "copa-brindis-quedan-6.5x6.5cm-300dpi.png"), 1),
        ("copa-alvarez", os.path.join(OUT_UV, "copa-familia-alvarez-7x7.5cm-300dpi.png"), 1),
        ("plato-muneco", os.path.join(OUT_UV, "plato-muneco-navidad-19cm-300dpi.png"), 1),
        ("plato-noel", os.path.join(OUT_UV, "plato-papa-noel-navidad-19cm-300dpi.png"), 1),
        ("plato-arbol", os.path.join(OUT_UV, "plato-arbol-navidad-19cm-300dpi.png"), 1),
        ("plato-corona", os.path.join(OUT_UV, "plato-corona-navidad-19cm-300dpi.png"), 1),
    ]
    uv_place, uv_w, uv_h, uv_cm = pack_sheet(uv_items, 50.0, 0.8)
    render_sheet(uv_place, uv_w, uv_h, os.path.join(OUT_UV, f"plancha-uv-50x{uv_cm:.0f}cm-300dpi.png"))

    # Calcular plancha Textil (57 cm ancho, estimando cuántas de 57x100 cm ocupa)
    nombres = ["alison", "vicky", "yahir", "ambar", "romeneya", "bastian", "maribel", "enzo", "ian",
               "oriana", "eimi", "yoselin", "selena", "abigail", "teresa", "rocio", "cristina", "walter"]
    tx_items = [
        ("fridoc-pecho", os.path.join(OUT_TX, "fridoc-air-pecho-10x4.5cm-300dpi.png"), 4),
        ("fridoc-espalda", os.path.join(OUT_TX, "fridoc-air-espalda-30x35cm-300dpi.png"), 4),
        ("escuelita-t6-8", os.path.join(OUT_TX, "escuelita-biblica-15x15cm-talle6-8-300dpi.png"), 5),
        ("escuelita-t10-16", os.path.join(OUT_TX, "escuelita-biblica-20x25cm-talle10a16-300dpi.png"), 10),
        ("escuelita-t1-4", os.path.join(OUT_TX, "escuelita-biblica-30x30cm-talle1a4-300dpi.png"), 3),
        ("escuelita-logo-5", os.path.join(OUT_TX, "escuelita-logo-ministerio-5x5cm-300dpi.png"), 6),
        ("escuelita-logo-7", os.path.join(OUT_TX, "escuelita-logo-ministerio-7x7cm-300dpi.png"), 12),
        ("profe-papa", os.path.join(OUT_TX, "profe-papa-25x28cm-300dpi.png"), 1),
        ("profe-mama", os.path.join(OUT_TX, "profe-mama-25x28cm-300dpi.png"), 1),
        ("profe-hermana", os.path.join(OUT_TX, "profe-hermana-25x28cm-300dpi.png"), 2),
        ("profe-hermano", os.path.join(OUT_TX, "profe-hermano-25x28cm-300dpi.png"), 3),
        ("profe-sobrina", os.path.join(OUT_TX, "profe-sobrina-25x28cm-300dpi.png"), 1),
        ("profe-sobrino", os.path.join(OUT_TX, "profe-sobrino-25x28cm-300dpi.png"), 3),
        ("profe-body", os.path.join(OUT_TX, "profe-sobrino-body-15x15cm-300dpi.png"), 1),
        ("profe-mama-papa", os.path.join(OUT_TX, "felicitaciones-profe-mama-papa-30cm-300dpi.png"), 1),
        ("profe-mama-papa-pecho", os.path.join(OUT_TX, "felicitaciones-profe-mama-papa-pecho-10cm-300dpi.png"), 1),
        ("af-logo", os.path.join(OUT_TX, "af-logo-30x30cm-300dpi.png"), 6),
        ("af-camion-vw", os.path.join(OUT_TX, "af-camion-vw-desobstruccion-30cm-300dpi.png"), 6),
        ("af-engranaje-10x11", os.path.join(OUT_TX, "af-engranaje-desobstruccion-10x11cm-300dpi.png"), 6),
        ("af-mecanica", os.path.join(OUT_TX, "af-sector-mecanica-30cm-300dpi.png"), 1),
        ("body-trio", os.path.join(OUT_TX, "mi-primera-navidad-trio-body-16cm-300dpi.png"), 2),
        ("body-mickey", os.path.join(OUT_TX, "mi-1ra-navidad-mickey-body-16x18cm-300dpi.png"), 3),
        ("pr-pecho", os.path.join(OUT_TX, "pr-redondos-pecho-10x8cm-300dpi.png"), 1),
        ("pr-espalda", os.path.join(OUT_TX, "pr-redondos-espalda-30cm-300dpi.png"), 1),
    ] + [(f"nom-{n}", os.path.join(OUT_TX, f"escuelita-nombre-{n}-300dpi.png"), 1) for n in nombres]

    tx_place, tx_w, tx_h, tx_cm = pack_sheet(tx_items, 57.0, 0.8)
    print(f"CALCULO TEXTIL TOTAL: 57.0 x {tx_cm:.1f} cm ({tx_cm/100:.2f} planchas de 57x100 cm) - {len(tx_place)} piezas")
