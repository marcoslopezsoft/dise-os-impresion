#!/usr/bin/env python3
"""
Prepara en 300 DPI (medidas reales para remera adulto) los dos diseños nuevos:
  1. Jagger / Boca Juniors (Rolling Stones tongue + Mick Jagger CABJ) -> diseño_individuales/jagger-boca/
     - Versión DTF fondo transparente (flood-fill exterior negro, conserva trazos negros internos y azul marino).
     - Versión DTF prenda negra (también limpia el negro puro interior para tacto ultra suave en remera negra,
       conservando intactos el azul marino #0C1E42, amarillo y blanco vintage).
  2. Gonzalo Montiel en La Bombonera + Escudo River Plate -> diseño_individuales/montiel-river/
     - Versión Sublimación 300 DPI (fondo blanco puro, lista para sublimar en remera blanca/clara).
     - Versión DTF sin fondo 300 DPI (flood-fill exterior blanco -> transparente, conserva blanco de la camiseta y escudo CARP).
"""

import shutil
import subprocess
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
DISENO_DIR = ROOT / "diseño_individuales"
BRAIN_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/cf82ff46-094b-43c7-9b1e-1e4705a0f28e")
SCRATCH_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/02c966b2-ba2e-4831-90d8-a2f5885985a6/scratch")

DPI = 300
PX_PER_CM = DPI / 2.54


def cm_to_px(cm: float) -> int:
    return int(round(cm * PX_PER_CM))


def flood_fill_mask(is_bg: np.ndarray) -> np.ndarray:
    h, w = is_bg.shape
    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        if is_bg[0, x] and not visited[0, x]:
            visited[0, x] = True
            q.append((0, x))
        if is_bg[h - 1, x] and not visited[h - 1, x]:
            visited[h - 1, x] = True
            q.append((h - 1, x))
    for y in range(h):
        if is_bg[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
        if is_bg[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))
    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_bg[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))
    return visited


def upscale_sharp(src: Path, tmp_dst: Path, target_w: int, target_h: int):
    subprocess.run(
        [
            "magick",
            str(src),
            "-filter", "Lanczos",
            "-resize", f"{target_w}x{target_h}!",
            "-unsharp", "0x1.0+0.8+0.02",
            str(tmp_dst),
        ],
        check=True,
    )


def process_jagger():
    src = BRAIN_DIR / "jagger_boca_hd_1795790958287.jpg"
    out_base = DISENO_DIR / "jagger-boca"
    ref_dir = out_base / "referencias"
    png_dir = out_base / "png-300dpi"
    ref_dir.mkdir(parents=True, exist_ok=True)
    png_dir.mkdir(parents=True, exist_ok=True)
    ref_copy = ref_dir / "jagger-boca-hd.jpg"
    shutil.copy2(src, ref_copy)

    im0 = Image.open(ref_copy).convert("RGBA")
    arr0 = np.array(im0)
    # Recortar márgenes negros vacíos alrededor del diseño
    non_black = (arr0[:, :, 0] > 25) | (arr0[:, :, 1] > 25) | (arr0[:, :, 2] > 25)
    ys, xs = np.where(non_black)
    pad = 12
    y1, y2 = max(0, ys.min() - pad), min(arr0.shape[0], ys.max() + pad)
    x1, x2 = max(0, xs.min() - pad), min(arr0.shape[1], xs.max() + pad)
    cropped = im0.crop((x1, y1, x2, y2))

    # Escalar a 26 cm de ancho (alto proporcional ~33-34 cm, ideal frente/espalda remera adulto)
    target_w = cm_to_px(26.0)
    target_h = int(round(target_w * cropped.height / cropped.width))

    tmp_in = SCRATCH_DIR / "tmp_jagger_crop.png"
    tmp_hd = SCRATCH_DIR / "tmp_jagger_hd.png"
    cropped.save(tmp_in)
    upscale_sharp(tmp_in, tmp_hd, target_w, target_h)

    hd = Image.open(tmp_hd).convert("RGBA")
    arr = np.array(hd)
    r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)
    max_rgb = np.maximum(np.maximum(r, g), b)

    # Versión DTF prenda negra: knockout limpio de TODO negro neutro (sat < 18, max_rgb <= 55; rampa suave 55..95)
    # conservando intactos el azul marino Boca (b - r >= 28), amarillo y blanco vintage.
    sat = max_rgb - np.minimum(np.minimum(r, g), b)
    neutral = sat < 18
    arr_negra = arr.copy()
    arr_negra[neutral & (max_rgb <= 55), 3] = 0
    ramp = neutral & (max_rgb > 55) & (max_rgb < 95)
    arr_negra[ramp, 3] = ((max_rgb[ramp] - 55) * 255 // 40).clip(0, 255).astype(np.uint8)
    out_negra = png_dir / f"jagger-boca-remera-negra-26x{round(target_h / PX_PER_CM)}cm-300dpi.png"
    Image.fromarray(arr_negra, "RGBA").save(out_negra, dpi=(DPI, DPI))

    # Preview sobre gris pizarra oscuro para comprobar cero manchas negras residuales
    im_p = Image.open(out_negra).convert("RGBA")
    im_p.thumbnail((850, 1100))
    bg = Image.new("RGBA", (im_p.width + 60, im_p.height + 60), (46, 50, 58, 255))
    bg.alpha_composite(im_p, (30, 30))
    bg.convert("RGB").save(SCRATCH_DIR / "preview_jagger_clean_slate.jpg", quality=94)

    print(f"OK Jagger Remera Negra: {out_negra.name} ({target_w}x{target_h} px, 26.00x{target_h/PX_PER_CM:.2f} cm)")


def render_date_overlay(target_w: int, target_h: int) -> Image.Image:
    """Renderiza '09/12/18' en vector limpio (Anton) con contorno negro DTF-safe y barras rojas River."""
    svg_tmp = SCRATCH_DIR / "tmp_montiel_date_091218.svg"
    png_tmp = SCRATCH_DIR / "tmp_montiel_date_091218.png"

    # Posición centrada en la zona inferior sobre los brochazos rojo/negro, debajo de "Betano"
    cx = target_w * 0.50
    cy = target_h * 0.905
    font_size = target_w * 0.145
    stroke_w = font_size * 0.145
    shadow_dx = font_size * 0.045
    shadow_dy = font_size * 0.045

    svg_code = f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{target_w}" height="{target_h}" viewBox="0 0 {target_w} {target_h}">
  <g transform="translate({cx:.2f}, {cy:.2f}) skewX(-9)">
    <!-- Sombra sólida desplazada (100% opaca, apta DTF sin halos) -->
    <text x="{shadow_dx:.2f}" y="{shadow_dy:.2f}"
          text-anchor="middle" dominant-baseline="central"
          font-family="Anton" font-size="{font_size:.2f}" letter-spacing="{font_size*0.04:.2f}"
          fill="#0B0B0B" stroke="#0B0B0B" stroke-width="{stroke_w:.2f}"
          stroke-linejoin="round" paint-order="stroke fill">09/12/18</text>
    <!-- Texto principal: números blancos + barras rojo River + contorno negro sólido -->
    <text x="0" y="0"
          text-anchor="middle" dominant-baseline="central"
          font-family="Anton" font-size="{font_size:.2f}" letter-spacing="{font_size*0.04:.2f}"
          stroke="#0B0B0B" stroke-width="{stroke_w:.2f}"
          stroke-linejoin="round" paint-order="stroke fill"><tspan fill="#FFFFFF">09</tspan><tspan fill="#E21A22">/</tspan><tspan fill="#FFFFFF">12</tspan><tspan fill="#E21A22">/</tspan><tspan fill="#FFFFFF">18</tspan></text>
  </g>
</svg>
'''
    svg_tmp.write_text(svg_code, encoding="utf-8")
    subprocess.run(
        [
            "inkscape",
            str(svg_tmp),
            "--export-type=png",
            f"--export-filename={png_tmp}",
            f"--export-width={target_w}",
            f"--export-height={target_h}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return Image.open(png_tmp).convert("RGBA")


def process_montiel():
    src = BRAIN_DIR / "montiel_river_bombonera_no_floating_crest_1795793253364.jpg"
    out_base = DISENO_DIR / "montiel-river"
    ref_dir = out_base / "referencias"
    png_dir = out_base / "png-300dpi"
    svg_dir = out_base / "svg"
    ref_dir.mkdir(parents=True, exist_ok=True)
    png_dir.mkdir(parents=True, exist_ok=True)
    svg_dir.mkdir(parents=True, exist_ok=True)
    ref_copy = ref_dir / "montiel-river-bombonera-sin-escudo-hd.jpg"
    shutil.copy2(src, ref_copy)

    im0 = Image.open(ref_copy).convert("RGBA")
    arr0 = np.array(im0)
    # Recortar márgenes blancos excesivos dejando pequeño aire
    non_white = (arr0[:, :, 0] < 245) | (arr0[:, :, 1] < 245) | (arr0[:, :, 2] < 245)
    ys, xs = np.where(non_white)
    pad = 16
    y1, y2 = max(0, ys.min() - pad), min(arr0.shape[0], ys.max() + pad)
    x1, x2 = max(0, xs.min() - pad), min(arr0.shape[1], xs.max() + pad)
    cropped = im0.crop((x1, y1, x2, y2))

    # Escalar a 26 cm de ancho (alto proporcional ~32-34 cm)
    target_w = cm_to_px(26.0)
    target_h = int(round(target_w * cropped.height / cropped.width))

    tmp_in = SCRATCH_DIR / "tmp_montiel_crop.png"
    tmp_hd = SCRATCH_DIR / "tmp_montiel_hd.png"
    cropped.save(tmp_in)
    upscale_sharp(tmp_in, tmp_hd, target_w, target_h)

    hd = Image.open(tmp_hd).convert("RGBA")

    # Eliminar archivos viejos con otra medida si existieran
    for old_f in png_dir.glob("montiel-river-*-300dpi.png"):
        old_f.unlink()

    h_cm_round = round(target_h / PX_PER_CM)

    # Renderizar capa tipográfica "09/12/18" (Anton, blanco + barras rojo River + contorno negro sólido)
    date_overlay = render_date_overlay(target_w, target_h)

    # 1) Versión Sublimación (fondo blanco puro #FFFFFF, 300 DPI — lista para sublimar directo en remera blanca)
    hd_sub = hd.copy()
    hd_sub.alpha_composite(date_overlay)
    out_sub = png_dir / f"montiel-river-sublimacion-26x{h_cm_round}cm-300dpi.png"
    hd_sub.convert("RGB").save(out_sub, dpi=(DPI, DPI))

    # 2) Versión DTF sin fondo (flood-fill exterior blanco -> transparente; conserva intactos el blanco de la camiseta y el escudo CARP del pecho)
    arr = np.array(hd)
    r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)
    min_rgb = np.minimum(np.minimum(r, g), b)
    is_white = min_rgb > 240
    ext_bg = flood_fill_mask(is_white)

    arr_dtf = arr.copy()
    arr_dtf[ext_bg, 3] = 0
    # Suavizado 1px en el borde exterior para evitar halo blanco
    border = np.zeros_like(ext_bg)
    border[1:, :] |= ext_bg[:-1, :]
    border[:-1, :] |= ext_bg[1:, :]
    border[:, 1:] |= ext_bg[:, :-1]
    border[:, :-1] |= ext_bg[:, 1:]
    edge_light = border & (~ext_bg) & (min_rgb > 210)
    arr_dtf[edge_light, 3] = ((255 - min_rgb[edge_light]) * 255 // 45).clip(0, 255).astype(np.uint8)

    im_dtf = Image.fromarray(arr_dtf, "RGBA")
    im_dtf.alpha_composite(date_overlay)
    out_dtf = png_dir / f"montiel-river-dtf-sin-fondo-26x{h_cm_round}cm-300dpi.png"
    im_dtf.save(out_dtf, dpi=(DPI, DPI))

    # Previews sobre fondo gris oscuro (DTF) y sobre blanco (Sublimación)
    im_p = im_dtf.copy()
    im_p.thumbnail((780, 980))
    bg = Image.new("RGBA", (im_p.width + 60, im_p.height + 60), (46, 50, 58, 255))
    bg.alpha_composite(im_p, (30, 30))
    bg.convert("RGB").save(SCRATCH_DIR / "preview_montiel_dtf_dark.jpg", quality=93)

    im_ps = hd_sub.convert("RGB")
    im_ps.thumbnail((780, 980))
    im_ps.save(SCRATCH_DIR / "preview_montiel_sub_white.jpg", quality=93)

    # 3) Escudo oficial River Plate (SVG vectorial puro -> PNG 300 DPI pecho 10 cm de alto)
    import xml.etree.ElementTree as ET

    svg_path = svg_dir / "escudo-river-plate-oficial.svg"
    tree = ET.parse(svg_path)
    root_el = tree.getroot()
    vb = root_el.attrib.get("viewBox", "0 0 564.80719 700").split()
    vb_w, vb_h = float(vb[2]), float(vb[3])
    crest_h_mm = 100.0
    crest_w_mm = crest_h_mm * vb_w / vb_h
    root_el.attrib["width"] = f"{crest_w_mm:.2f}mm"
    root_el.attrib["height"] = f"{crest_h_mm:.2f}mm"
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    tree.write(svg_path, encoding="utf-8", xml_declaration=True)

    out_crest = png_dir / "escudo-river-pecho-10cm-300dpi.png"
    subprocess.run(
        [
            "inkscape",
            str(svg_path),
            "--export-type=png",
            f"--export-filename={out_crest}",
            f"--export-dpi={DPI}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    im_c = Image.open(out_crest).convert("RGBA")
    im_c.save(out_crest, dpi=(DPI, DPI))

    # Preview escudo sobre gris oscuro
    im_cp = im_c.copy()
    im_cp.thumbnail((600, 700))
    bg_c = Image.new("RGBA", (im_cp.width + 80, im_cp.height + 80), (46, 50, 58, 255))
    bg_c.alpha_composite(im_cp, (40, 40))
    bg_c.convert("RGB").save(SCRATCH_DIR / "preview_escudo_river_oficial_dark.jpg", quality=94)

    print(f"OK Montiel Sublimación: {out_sub.name} ({target_w}x{target_h} px, 26.00x{target_h/PX_PER_CM:.2f} cm)")
    print(f"OK Montiel DTF sin fondo: {out_dtf.name}")
    print(f"OK Escudo River Oficial SVG->PNG: {out_crest.name} ({im_c.width}x{im_c.height} px, {crest_w_mm/10:.2f}x{crest_h_mm/10:.2f} cm)")


if __name__ == "__main__":
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    process_montiel()
