#!/usr/bin/env python3
"""Corrige los 3 diseños UV señalados:
1. taza-suenos-grandes: elimina todos los blancos internos (letras huecas limpias) vía potrace SVG.
2. taza-flork-viboras: separa en dos PNG/SVG independientes (viboras-alacranes y siempre-venenosas).
3. taza-homero-fin-de-mes: limpia sin parche cuadrado y vectoriza con vtracer -> SVG -> PNG 300 DPI.
"""

import os
import subprocess
from collections import deque
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(BASE, "referencias")
SRC_UV = os.path.join(BASE, "src", "uv")
OUT_UV = os.path.join(BASE, "output", "uv")
DPI = 300


def cm_to_px(cm: float) -> int:
    return round(cm * 10 * DPI / 25.4)


def fix_suenos_grandes():
    p = os.path.join(REF, "IMG-20261123-WA0002.jpg")
    im = Image.open(p).convert("L")
    w, h = im.size
    crop = im.crop((int(w * 0.16), int(h * 0.05), int(w * 0.84), int(h * 0.95)))
    # Escalar y binarizar limpio para potrace -> SVG vectorial puro
    pbm_p = "/tmp/suenos.pbm"
    svg_p = os.path.join(SRC_UV, "taza-suenos-grandes.svg")
    png_p = os.path.join(OUT_UV, "taza-suenos-grandes-9cm-300dpi.png")

    crop_big = crop.resize((crop.width * 3, crop.height * 3), Image.Resampling.LANCZOS)
    bw = crop_big.point(lambda x: 0 if x < 165 else 255, mode="1")
    bw.save(pbm_p)
    subprocess.run(["potrace", pbm_p, "-s", "-o", svg_p, "--turdsize", "12", "--opttolerance", "0.2"], check=True)

    # Renderizar a 9 cm ancho con fondo 100% transparente
    w_px = cm_to_px(9.0)
    subprocess.run(
        ["inkscape", svg_p, "--export-type=png", f"--export-filename={png_p}", f"--export-width={w_px}"],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    out = Image.open(png_p).convert("RGBA")
    bbox = out.getbbox()
    if bbox:
        out = out.crop(bbox)
    out.save(png_p, dpi=(DPI, DPI))
    print(f"OK taza-suenos-grandes-9cm-300dpi.png: {out.size[0]}x{out.size[1]} px (vectorial sin blancos internos)")


def split_flork_viboras():
    # Eliminar el combinado anterior si existe
    old = os.path.join(OUT_UV, "taza-flork-viboras-19.5x9cm-300dpi.png")
    if os.path.exists(old):
        os.remove(old)

    svg_izq = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="90mm" height="90mm" viewBox="0 0 90 90">
  <style>
    .t { font-family: 'Fredoka One', 'Nunito Black', sans-serif; font-weight: 900; fill: #111111; text-anchor: middle; }
  </style>
  <text x="45" y="13" font-size="8.2" class="t">A veces VIBORAS!</text>
  <!-- Flork 1 -->
  <path d="M 17 45 L 17 28 C 17 19, 35 19, 35 28 L 35 45" fill="#FFFFFF" stroke="#111111" stroke-width="1.4"/>
  <circle cx="22" cy="24" r="1.1" fill="#111111"/><circle cx="30" cy="24" r="1.1" fill="#111111"/>
  <path d="M 23 27 Q 26 29 29 27" fill="none" stroke="#111111" stroke-width="1.1"/>
  <circle cx="19" cy="21" r="2.2" fill="#F7B7D2" stroke="#111111" stroke-width="0.6"/>
  <path d="M 19 43 L 25 36 L 27 43 M 33 43 L 27 36" fill="none" stroke="#111111" stroke-width="1.2"/>
  <!-- Flork 2 -->
  <path d="M 51 45 L 51 28 C 51 19, 69 19, 69 28 L 69 45" fill="#FFFFFF" stroke="#111111" stroke-width="1.4"/>
  <path d="M 51 33 Q 60 36 69 33 L 69 40 Q 60 42 51 40 Z" fill="#F7B7D2"/>
  <circle cx="56" cy="24" r="1.1" fill="#111111"/><circle cx="64" cy="24" r="1.1" fill="#111111"/>
  <path d="M 57 27 Q 60 29 63 27" fill="none" stroke="#111111" stroke-width="1.1"/>
  <circle cx="67" cy="21" r="2.2" fill="#F7B7D2" stroke="#111111" stroke-width="0.6"/>
  <path d="M 51 37 L 43 27 M 69 37 L 77 27" fill="none" stroke="#111111" stroke-width="1.2" stroke-linecap="round"/>

  <!-- Viboras verdes -->
  <path d="M 13 59 C 13 51, 21 51, 21 59 C 21 66, 29 66, 29 59 C 29 51, 37 51, 37 59" fill="none" stroke="#2D8B37" stroke-width="3.2" stroke-linecap="round"/>
  <path d="M 23 70 C 23 63, 30 63, 30 70 C 30 76, 38 76, 38 70 C 38 63, 45 63, 45 70" fill="none" stroke="#2D8B37" stroke-width="2.8" stroke-linecap="round"/>
  <!-- Alacranes rojos -->
  <g stroke="#D92027" fill="#D92027" stroke-width="1.3" stroke-linecap="round">
    <ellipse cx="57" cy="59" rx="2.5" ry="4.5"/>
    <path d="M 57 54 C 53 49, 57 46, 60 48" fill="none" stroke-width="1.6"/>
    <path d="M 54 57 L 50 54 M 60 57 L 64 54 M 54 60 L 51 62 M 60 60 L 63 62" fill="none"/>
    <ellipse cx="71" cy="68" rx="2" ry="3.8"/>
    <path d="M 71 64 C 68 60, 71 58, 74 59" fill="none" stroke-width="1.4"/>
    <path d="M 68 67 L 65 65 M 74 67 L 77 65" fill="none"/>
  </g>
  <text x="45" y="84" font-size="7.4" class="t">A veces ALACRANES...</text>
</svg>
"""

    svg_der = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="90mm" height="90mm" viewBox="0 0 90 90">
  <style>
    .t { font-family: 'Fredoka One', 'Nunito Black', sans-serif; font-weight: 900; fill: #111111; text-anchor: middle; }
  </style>
  <text x="45" y="12" font-size="8.4" class="t">Pero siempre</text>
  <text x="45" y="21" font-size="8.4" class="t">VENENOSAS!!</text>

  <!-- Flork diablita izq -->
  <path d="M 16 66 L 16 40 C 16 29, 36 29, 36 40 L 36 66 Z" fill="#FFFFFF" stroke="#111111" stroke-width="1.4"/>
  <path d="M 20 32 C 18 27, 21 24, 23 26 L 23 31 Z" fill="#E3242B"/>
  <path d="M 32 32 C 34 27, 31 24, 29 26 L 29 31 Z" fill="#E3242B"/>
  <path d="M 16 52 Q 6 48 2 40" fill="none" stroke="#E3242B" stroke-width="1.4"/>
  <polygon points="2,40 5,42 1,44" fill="#E3242B"/>
  <circle cx="27" cy="37" r="1.1" fill="#111111"/><circle cx="33" cy="37" r="1.1" fill="#111111"/>
  <path d="M 26 41 Q 30 43 33 41" fill="none" stroke="#111111" stroke-width="1.1"/>
  <path d="M 22 66 L 22 72 M 31 66 L 31 72" stroke="#111111" stroke-width="1.4"/>

  <!-- Flork diablita der -->
  <path d="M 54 66 L 54 40 C 54 29, 74 29, 74 40 L 74 66 Z" fill="#FFFFFF" stroke="#111111" stroke-width="1.4"/>
  <path d="M 58 32 C 56 27, 59 24, 61 26 L 61 31 Z" fill="#E3242B"/>
  <path d="M 70 32 C 72 27, 69 24, 67 26 L 67 31 Z" fill="#E3242B"/>
  <path d="M 74 52 Q 84 48 88 40" fill="none" stroke="#E3242B" stroke-width="1.4"/>
  <polygon points="88,40 85,42 89,44" fill="#E3242B"/>
  <circle cx="57" cy="37" r="1.1" fill="#111111"/><circle cx="63" cy="37" r="1.1" fill="#111111"/>
  <path d="M 57 41 Q 61 43 64 41" fill="none" stroke="#111111" stroke-width="1.1"/>
  <path d="M 59 66 L 59 72 M 68 66 L 68 72" stroke="#111111" stroke-width="1.4"/>

  <text x="45" y="84" font-size="9.5" class="t">SIEMPRE...</text>
</svg>
"""

    for name, content in [
        ("taza-flork-viboras-alacranes", svg_izq),
        ("taza-flork-siempre-venenosas", svg_der),
    ]:
        svg_p = os.path.join(SRC_UV, f"{name}.svg")
        png_p = os.path.join(OUT_UV, f"{name}-9x9cm-300dpi.png")
        with open(svg_p, "w", encoding="utf-8") as f:
            f.write(content)
        px = cm_to_px(9.0)
        subprocess.run(
            ["inkscape", svg_p, "--export-type=png", f"--export-filename={png_p}",
             f"--export-width={px}", f"--export-height={px}"],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        Image.open(png_p).save(png_p, dpi=(DPI, DPI))
        print(f"OK {os.path.basename(png_p)}: {px}x{px} px")


def fix_homero_vector():
    """Extrae Homero sin parche rectangular y lo vectoriza con vtracer a SVG puro."""
    p = os.path.join(REF, "IMG-20261118-WA0008.jpg")
    im = Image.open(p).convert("RGBA")
    w, h = im.size
    crop = im.crop((int(w * 0.17), int(h * 0.08), int(w * 0.80), int(h * 0.93)))
    arr = np.array(crop)
    hh, ww, _ = arr.shape
    r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)

    # Fondo exterior: azul cielo o blanco/gris de la taza, PERO protegiendo solo el ojo izquierdo (un círculo exacto)
    yy, xx = np.ogrid[:hh, :ww]
    # El ojo izquierdo está aprox en x=0.52*ww, y=0.25*hh, radio=0.07*ww
    left_eye_protect = ((xx - ww * 0.51) ** 2 + (yy - hh * 0.26) ** 2) < (ww * 0.065) ** 2
    is_bg = (((b > r + 22) & (b > g + 5)) | ((r > 190) & (g > 190) & (b > 190))) & (~left_eye_protect)
    # Limpiar esquina inferior izq (mesa) y borde izq (taza)
    is_bg = is_bg | ((yy > hh * 0.93) & (xx < ww * 0.30)) | ((xx < ww * 0.04) & (yy > hh * 0.55) & (yy < hh * 0.72))

    visited = np.zeros((hh, ww), dtype=bool)
    q = deque()
    for x in range(ww):
        if is_bg[0, x]: visited[0, x] = True; q.append((0, x))
        if is_bg[hh - 1, x] and not visited[hh - 1, x]: visited[hh - 1, x] = True; q.append((hh - 1, x))
    for y in range(hh):
        if is_bg[y, 0]: visited[y, 0] = True; q.append((y, 0))
        if is_bg[y, ww - 1] and not visited[y, ww - 1]: visited[y, ww - 1] = True; q.append((y, ww - 1))
    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < hh and 0 <= nx < ww and not visited[ny, nx] and is_bg[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    arr[visited, 3] = 0
    clean = Image.fromarray(arr, mode="RGBA")
    bbox = clean.getbbox()
    if bbox:
        clean = clean.crop(bbox)
    tmp_clean = "/tmp/homero_clean_for_vtracer.png"
    clean.save(tmp_clean)

    svg_p = os.path.join(SRC_UV, "taza-homero-fin-de-mes.svg")
    subprocess.run(
        [
            os.path.expanduser("~/.local/bin/vtracer"),
            "--input", tmp_clean,
            "--output", svg_p,
        ],
        check=True,
    )
    png_p = os.path.join(OUT_UV, "taza-homero-fin-de-mes-8.5cm-300dpi.png")
    w_px = cm_to_px(8.5)
    subprocess.run(
        ["inkscape", svg_p, "--export-type=png", f"--export-filename={png_p}", f"--export-width={w_px}"],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    out = Image.open(png_p)
    out.save(png_p, dpi=(DPI, DPI))
    print(f"OK taza-homero-fin-de-mes-8.5cm-300dpi.png: {out.size[0]}x{out.size[1]} px (vectorizado vtracer)")


if __name__ == "__main__":
    fix_suenos_grandes()
    split_flork_viboras()
    fix_homero_vector()
