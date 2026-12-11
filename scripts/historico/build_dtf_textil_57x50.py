#!/usr/bin/env python3
"""
Genera la plancha definitiva de DTF Textil (57.0 x 50.0 cm exactos @ 300 DPI RGBA transparente):
  - Escudo E.P.E.S N° 57 en SVG vectorial puro (7.5 x 7.5 cm, 0 <text>, 0 <image>)
  - Los 4 diseños nuevos de bodies navideños/Año Nuevo (8 piezas totales: 2 c/u en 12/14/16 cm)
  - Las 6 piezas previas (Simón 12 cm, Dante 12 cm, Bruno 5 cm negro/blanco, Bianca 6 cm negro/blanco)
  - Rellena TODO el espacio restante de 57.0 x 50.0 cm con escudos E.P.E.S N° 57 (margen 4.0 mm, 0 solapamientos).
"""

import math
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image

from hd_matte import (
    border_seeds,
    expand_bg_into,
    find_internal_components,
    flood_fill_seeds,
    mark_components,
    matte_from_white_bg,
    upscale_hd_clean,
    finalize_dtf_rgba,
)

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
BASE = ROOT / "diseño_individuales" / "bodies-navidad-simon-dante"
MASTERS_DIR = BASE / "masters-hd"
SVG_DIR = BASE / "svg"
PNG_DIR = BASE / "png-300dpi"
OUT_TEXTIL_DIR = ROOT / "diseño_individuales" / "planchas-listas-2026-12-01" / "DTF-TEXTIL"
SCRATCH_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/8f5b97c8-a74b-4a9b-aae4-6239ead88c2f/scratch")

DPI = 300
PX_PER_MM = DPI / 25.4

SHEET_W_MM = 570.0
SHEET_H_MM = 500.0
SHEET_W_PX = round(SHEET_W_MM * PX_PER_MM)  # 6732 px
SHEET_H_PX = round(SHEET_H_MM * PX_PER_MM)  # 5906 px
GAP_MM = 4.0
GAP_PX = round(GAP_MM * PX_PER_MM)  # 47 px


def mm_to_px(mm: float) -> int:
    return round(mm * PX_PER_MM)


def remove_body_bg_hd(src_path: Path, body_kind: str, scale_up: int = 3) -> Image.Image:
    """
    Reescala con Catrom sin pre-sharpen, remueve el fondo blanco exterior + todos los huecos
    internos de papel (interiores de letras, corazones huecos y hueco bajo el osito) y aplica
    descontaminación de color sobre blanco para eliminar bordes de sierra blancos.
    Devuelve la imagen recortada con acolchado sangrado listo para `resize_matted_max_side`.
    """
    raw = Image.open(src_path).convert("RGB")
    up = upscale_hd_clean(raw, raw.width * scale_up, raw.height * scale_up, SCRATCH_DIR, src_path.stem)

    rgb = np.asarray(up, dtype=np.float32)
    h, w = rgb.shape[:2]
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    sat = rgb.max(axis=2) - rgb.min(axis=2)
    min_c = rgb.min(axis=2)
    is_paper = (lum >= 238.0) & (sat <= 20.0)

    bg_mask = flood_fill_seeds(is_paper, border_seeds(h, w, step=1))
    yy_norm = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx_norm = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]

    if body_kind == "reno":
        # Contraformas y vértices agudos dentro de "mi primer año nuevo" (y_norm >= 0.50)
        mask_txt = (min_c >= 165.0) & (lum >= 205.0)
        comps = find_internal_components(mask_txt, bg_mask, min_area=8)
        mark_components(bg_mask, [c for c in comps if c["cy_norm"] >= 0.50])
        bg_mask = expand_bg_into(bg_mask, (yy_norm >= 0.50) & (min_c >= 175.0) & (lum >= 212.0))

    elif body_kind == "osito_blanco":
        # 1) Huecos neutros entre patas/lomo y letras (protegiendo peluche crema y franjas del gorro < 0.36)
        r = rgb[:, :, 0]
        b = rgb[:, :, 2]
        is_neutral_bg = (lum >= 205.0) & (sat <= 26.0) & ((r - b) <= 18.0)
        comps = find_internal_components(is_neutral_bg, bg_mask, min_area=10)
        to_clear = [
            c
            for c in comps
            if c["cy_norm"] >= 0.615 or (c["cx_norm"] <= 0.46 and 0.36 <= c["cy_norm"] <= 0.56)
        ]
        mark_components(bg_mask, to_clear)

        # 2) Zona pura de texto y corazón dorado ("Año Nuevo", ♡, "Mi primer"): eliminar vértices y lóbulos crema/blancos
        pure_text_heart_zone = (yy_norm >= 0.655) | ((xx_norm <= 0.415) & (yy_norm >= 0.36))
        bg_mask |= pure_text_heart_zone & (min_c >= 165.0) & (lum >= 205.0)
        bg_mask = expand_bg_into(bg_mask, pure_text_heart_zone & (min_c >= 150.0) & (lum >= 198.0))

        # 3) Micro-vértice atrapado entre el contorno marrón de la pata izquierda y la punta de la 'N'
        nook_zone = (yy_norm >= 0.628) & (yy_norm <= 0.665) & (xx_norm >= 0.490) & (xx_norm <= 0.585)
        bg_mask = expand_bg_into(bg_mask, nook_zone & (min_c >= 155.0) & (lum >= 200.0))
        nook_comps = find_internal_components((min_c >= 185.0) & (lum >= 218.0), bg_mask, min_area=6)
        mark_components(
            bg_mask,
            [
                c
                for c in nook_comps
                if 0.628 <= c["cy_norm"] <= 0.665 and 0.490 <= c["cx_norm"] <= 0.585 and c["area"] <= 4000
            ],
        )
        bg_mask = expand_bg_into(bg_mask, nook_zone & (min_c >= 155.0) & (lum >= 200.0))

    elif body_kind == "osito_regalo":
        # Contrafomas y vértices de "SOY EL MEJOR / REGALO / DE ESTA NAVIDAD" (y >= 0.62) y los 3 corazones huecos
        comps_txt = find_internal_components((min_c >= 165.0) & (lum >= 205.0), bg_mask, min_area=8)
        mark_components(bg_mask, [c for c in comps_txt if c["cy_norm"] >= 0.62])
        bg_mask = expand_bg_into(bg_mask, (yy_norm >= 0.62) & (min_c >= 175.0) & (lum >= 212.0))

        heart_targets = ((0.271, 0.459), (0.770, 0.327), (0.812, 0.407))
        comps_hearts = find_internal_components((min_c >= 165.0) & (lum >= 208.0), bg_mask, min_area=8)
        to_clear_hearts = [
            c
            for c in comps_hearts
            if any(math.hypot(c["cx_norm"] - tx, c["cy_norm"] - ty) <= 0.045 for tx, ty in heart_targets)
        ]
        mark_components(bg_mask, to_clear_hearts)

    return matte_from_white_bg(up, bg_mask, edge_radius_px=7)


def resize_matted_max_side(matted_im: Image.Image, max_side_mm: float) -> Image.Image:
    """Redimensiona RGB y Alfa por separado con Lanczos preservando el sangrado anti-halo y finaliza el PNG."""
    a = np.asarray(matted_im.getchannel("A"))
    ys, xs = np.where(a >= 24)
    assert len(ys) > 0, "Imagen vacía tras matte"
    vx0, vy0, vx1, vy1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1

    pad = 12
    px0 = max(0, vx0 - pad)
    py0 = max(0, vy0 - pad)
    px1 = min(matted_im.width, vx1 + pad)
    py1 = min(matted_im.height, vy1 + pad)
    sub = matted_im.crop((px0, py0, px1, py1))

    target_px = mm_to_px(max_side_mm)
    scale = target_px / max(vx1 - vx0, vy1 - vy0)
    tw = max(1, round(sub.width * scale))
    th = max(1, round(sub.height * scale))
    return finalize_dtf_rgba(sub, target_size=(tw, th), alpha_floor=28, alpha_ceil=232, tight_crop=True)


def resize_max_side(im: Image.Image, max_side_mm: float) -> Image.Image:
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    target_px = mm_to_px(max_side_mm)
    scale = target_px / max(im.width, im.height)
    return im.resize((round(im.width * scale), round(im.height * scale)), Image.Resampling.LANCZOS)


def svg_to_pure_svg(raw_svg: str, out_svg: Path, width_mm: float, height_mm: float) -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp_in = Path(td) / "in.svg"
        tmp_in.write_text(raw_svg, encoding="utf-8")
        subprocess.run(
            [
                "inkscape",
                str(tmp_in),
                "--export-type=svg",
                "--export-plain-svg",
                "--export-text-to-path",
                f"--export-filename={out_svg}",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    tree = ET.parse(out_svg)
    root = tree.getroot()
    root.attrib["width"] = f"{width_mm:.2f}mm"
    root.attrib["height"] = f"{height_mm:.2f}mm"
    root.attrib["viewBox"] = f"0 0 {width_mm:.2f} {height_mm:.2f}"
    tree.write(out_svg, encoding="utf-8", xml_declaration=True)


def render_svg_to_png(svg_path: Path, out_png: Path, px_w: int, px_h: int) -> Image.Image:
    subprocess.run(
        [
            "inkscape",
            str(svg_path),
            "--export-type=png",
            f"--export-width={px_w}",
            f"--export-height={px_h}",
            f"--export-filename={out_png}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    im = Image.open(out_png).convert("RGBA")
    im.save(out_png, dpi=(DPI, DPI))
    return im


def build_epes_57_shield() -> tuple[Path, Path]:
    """
    Escudo circular E.P.E.S N° 57 en SVG vectorial puro (75.0 x 75.0 mm = 7.5 x 7.5 cm @ 300 DPI).
    Fiel a ref-epes-57.jpg: círculo celeste #7FA2D4, arco superior E.P.E.S Nº en #182230,
    número 57 blanco sólido, triángulo invertido bicolor y banda de flechitas verdes + sol dorado.
    """
    size_mm = 75.0
    cx = cy = size_mm / 2.0
    r_outer = 37.0

    # Triángulo invertido estilo bandera de Formosa (centrado debajo-derecha de 57)
    tx_c = 47.0
    ty_top = 51.6
    ty_bot = 66.2
    tw_half = 8.4
    ty_mid = 57.5
    # En la intersección del borde izquierdo/derecho a y = ty_mid:
    frac = (ty_mid - ty_top) / (ty_bot - ty_top)
    tx_mid_half = tw_half * (1.0 - frac)

    # Flechitas/laurel verdes horizontales a lo largo de y = 54.6 mm
    cy_band = 54.6
    green_chevrons = []
    # 6 flechitas a la izquierda del sol (apuntando hacia la derecha)
    for gx in (8.2, 13.0, 17.8, 22.6, 27.4, 32.2, 37.0):
        pts = f"{gx:.2f},{cy_band - 0.85:.2f} {gx + 2.5:.2f},{cy_band - 0.85:.2f} {gx + 3.7:.2f},{cy_band:.2f} {gx + 2.5:.2f},{cy_band + 0.85:.2f} {gx:.2f},{cy_band + 0.85:.2f} {gx + 1.1:.2f},{cy_band:.2f}"
        green_chevrons.append(f'<polygon points="{pts}" fill="#378B45"/>')
    # 2 flechitas a la derecha del sol (apuntando hacia la izquierda/derecha)
    for gx in (53.2, 58.2, 63.0):
        pts = f"{gx:.2f},{cy_band - 0.85:.2f} {gx + 2.5:.2f},{cy_band - 0.85:.2f} {gx + 3.7:.2f},{cy_band:.2f} {gx + 2.5:.2f},{cy_band + 0.85:.2f} {gx:.2f},{cy_band + 0.85:.2f} {gx + 1.1:.2f},{cy_band:.2f}"
        green_chevrons.append(f'<polygon points="{pts}" fill="#378B45"/>')

    # Sol/engranaje dorado dentado centrado en (tx_c, cy_band)
    sun_pts = []
    for k in range(36):
        ang = math.radians(k * 10.0)
        rx = 4.4 if k % 2 == 0 else 3.55
        ry = 3.15 if k % 2 == 0 else 2.55
        sun_pts.append(f"{tx_c + rx * math.cos(ang):.3f},{cy_band + ry * math.sin(ang):.3f}")
    sun_poly = " ".join(sun_pts)

    # Arco circular para "E.P.E.S Nº" (radio 25.0 mm centrado en 37.5, 37.5)
    r_arc = 24.5
    raw_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{size_mm:.2f}mm" height="{size_mm:.2f}mm" viewBox="0 0 {size_mm:.2f} {size_mm:.2f}">
  <defs>
    <path id="epesArc" d="M {cx - r_arc:.2f},{cy:.2f} A {r_arc:.2f},{r_arc:.2f} 0 0,1 {cx + r_arc:.2f},{cy:.2f}"/>
  </defs>

  <g id="fondo-circulo">
    <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r_outer:.2f}" fill="#7FA2D4"/>
  </g>

  <g id="texto-superior" fill="#182230">
    <text font-family="DejaVu Sans" font-weight="bold" font-size="7.40" letter-spacing="0.35" text-anchor="middle">
      <textPath href="#epesArc" startOffset="50%">E.P.E.S N<tspan baseline-shift="super" font-size="4.80" text-decoration="underline">o</tspan></textPath>
    </text>
  </g>

  <g id="numero-57" fill="#FFFFFF" text-anchor="middle">
    <text x="{cx:.2f}" y="47.20" font-family="DejaVu Sans" font-weight="bold" font-size="27.00" letter-spacing="-0.6">57</text>
  </g>

  <g id="emblema-formosa">
    <!-- Mitad superior blanca del triángulo invertido -->
    <polygon points="{tx_c - tw_half:.2f},{ty_top:.2f} {tx_c + tw_half:.2f},{ty_top:.2f} {tx_c + tx_mid_half:.2f},{ty_mid:.2f} {tx_c - tx_mid_half:.2f},{ty_mid:.2f}"
             fill="#FFFFFF"/>
    <!-- Mitad inferior celeste con borde fino -->
    <polygon points="{tx_c - tx_mid_half:.2f},{ty_mid:.2f} {tx_c + tx_mid_half:.2f},{ty_mid:.2f} {tx_c:.2f},{ty_bot:.2f}"
             fill="#7FA2D4"/>
    <polygon points="{tx_c - tw_half:.2f},{ty_top:.2f} {tx_c + tw_half:.2f},{ty_top:.2f} {tx_c:.2f},{ty_bot:.2f}"
             fill="none" stroke="#DCE6F5" stroke-width="0.45" stroke-linejoin="round"/>
    <!-- Flechitas verdes -->
    {" ".join(green_chevrons)}
    <!-- Sol/laurel dorado con centro blanco y barra dorada -->
    <polygon points="{sun_poly}" fill="#C48B22"/>
    <ellipse cx="{tx_c:.2f}" cy="{cy_band:.2f}" rx="2.75" ry="1.85" fill="#FFFFFF"/>
    <rect x="{tx_c - 1.30:.2f}" y="{cy_band - 0.35:.2f}" width="2.60" height="0.70" rx="0.25" fill="#C48B22"/>
  </g>
</svg>
"""
    svg_out = SVG_DIR / "escudo-epes-57.svg"
    png_out = PNG_DIR / "escudo-epes-57-7.5cm-300dpi.png"
    svg_to_pure_svg(raw_svg, svg_out, size_mm, size_mm)
    px = mm_to_px(size_mm)
    im = render_svg_to_png(svg_out, png_out, px, px)
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
        im.save(png_out, dpi=(DPI, DPI))
    print(f"OK Escudo EPES 57: {png_out.name} -> {im.size} px ({im.width / PX_PER_MM / 10:.2f} x {im.height / PX_PER_MM / 10:.2f} cm)")
    return svg_out, png_out


def star_points(cx: float, cy: float, r_outer: float, r_inner: float, n: int = 5, rot_deg: float = -90.0) -> str:
    pts = []
    for i in range(2 * n):
        ang = math.radians(rot_deg + i * (180.0 / n))
        r = r_outer if i % 2 == 0 else r_inner
        pts.append(f"{cx + r * math.cos(ang):.3f},{cy + r * math.sin(ang):.3f}")
    return " ".join(pts)


def heart_path(cx: float, cy: float, size: float) -> str:
    s = size / 2.0
    return (
        f"M {cx:.3f},{cy + 0.85 * s:.3f} "
        f"C {cx - 0.15 * s:.3f},{cy + 0.72 * s:.3f} {cx - 1.05 * s:.3f},{cy + 0.15 * s:.3f} {cx - 1.05 * s:.3f},{cy - 0.35 * s:.3f} "
        f"C {cx - 1.05 * s:.3f},{cy - 0.80 * s:.3f} {cx - 0.60 * s:.3f},{cy - 1.00 * s:.3f} {cx - 0.25 * s:.3f},{cy - 0.82 * s:.3f} "
        f"C {cx - 0.10 * s:.3f},{cy - 0.74 * s:.3f} {cx:.3f},{cy - 0.56 * s:.3f} {cx:.3f},{cy - 0.50 * s:.3f} "
        f"C {cx:.3f},{cy - 0.56 * s:.3f} {cx + 0.10 * s:.3f},{cy - 0.74 * s:.3f} {cx + 0.25 * s:.3f},{cy - 0.82 * s:.3f} "
        f"C {cx + 0.60 * s:.3f},{cy - 1.00 * s:.3f} {cx + 1.05 * s:.3f},{cy - 0.80 * s:.3f} {cx + 1.05 * s:.3f},{cy - 0.35 * s:.3f} "
        f"C {cx + 1.05 * s:.3f},{cy + 0.15 * s:.3f} {cx + 0.15 * s:.3f},{cy + 0.72 * s:.3f} {cx:.3f},{cy + 0.85 * s:.3f} Z"
    )


def snowflake_group(cx: float, cy: float, radius: float, stroke_w: float = 0.45, color: str = "#FFFFFF") -> str:
    lines = [f'<g stroke="{color}" stroke-width="{stroke_w:.2f}" stroke-linecap="round" fill="none">']
    for k in range(6):
        ang = math.radians(k * 60.0 - 90.0)
        ux, uy = math.cos(ang), math.sin(ang)
        px, py = -uy, ux
        lines.append(f'<line x1="{cx:.2f}" y1="{cy:.2f}" x2="{cx + radius * ux:.2f}" y2="{cy + radius * uy:.2f}"/>')
        bx, by = cx + radius * 0.62 * ux, cy + radius * 0.62 * uy
        lines.append(
            f'<polyline points="{cx + radius*0.86*ux + radius*0.24*px:.2f},{cy + radius*0.86*uy + radius*0.24*py:.2f} '
            f'{bx:.2f},{by:.2f} {cx + radius*0.86*ux - radius*0.24*px:.2f},{cy + radius*0.86*uy - radius*0.24*py:.2f}"/>'
        )
    lines.append("</g>")
    return "\n".join(lines)


def build_body_02_osito_navidad_rojo(target_max_mm: float = 160.0) -> Image.Image:
    """
    Combina la ilustración del osito + regalo + arbolito (con descontaminación HD sobre fondo blanco)
    con la tipografía vectorial nítida 'Mi primera' (blanco #FFFFFF) y 'Navidad' (dorado metálico)
    + copos/estrellitas/corazones blancos #FFFFFF fiel al body rojo de referencia.
    """
    art_matted = remove_body_bg_hd(MASTERS_DIR / "body-nuevo-02-osito-navidad-rojo-arte-hd.png", "osito_rojo", scale_up=3)

    w_mm, h_mm = 140.0, 140.0
    raw_typo = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm:.2f}mm" height="{h_mm:.2f}mm" viewBox="0 0 {w_mm:.2f} {h_mm:.2f}">
  <defs>
    <linearGradient id="goldNav" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#D69E24"/>
      <stop offset="35%" stop-color="#FFF0A8"/>
      <stop offset="65%" stop-color="#E5B63E"/>
      <stop offset="100%" stop-color="#B87E0F"/>
    </linearGradient>
  </defs>
  <g id="adornos-blancos">
    {snowflake_group(22.0, 26.0, 4.2, 0.70, "#FFFFFF")}
    {snowflake_group(34.0, 12.0, 3.2, 0.55, "#FFFFFF")}
    {snowflake_group(112.0, 24.0, 3.8, 0.65, "#FFFFFF")}
    {snowflake_group(22.0, 114.0, 4.5, 0.70, "#FFFFFF")}
    <polygon points="{star_points(11.0, 36.0, 3.2, 1.25, n=4)}" fill="#FFFFFF"/>
    <polygon points="{star_points(116.0, 44.0, 2.6, 1.05, n=5)}" fill="#F6D56E"/>
    <polygon points="{star_points(41.0, 96.0, 2.2, 0.90, n=5)}" fill="#F6D56E"/>
    <path d="{heart_path(39.0, 29.0, 3.4)}" fill="#F6D56E"/>
    <path d="{heart_path(12.5, 102.0, 3.6)}" fill="#FFFFFF"/>
    <path d="{heart_path(112.0, 56.0, 3.0)}" fill="#F6D56E"/>
  </g>
  <g id="texto-body-rojo" text-anchor="middle">
    <text x="33.0" y="45.0" font-family="Signika" font-weight="bold" font-size="11.2" fill="#FFFFFF">Mi</text>
    <text x="29.0" y="57.5" font-family="Signika" font-weight="bold" font-size="10.2" fill="#FFFFFF">primera</text>
    <text x="37.0" y="75.5" font-family="Pacifico" font-size="14.2" fill="url(#goldNav)" stroke="#9C6908" stroke-width="0.45" paint-order="stroke">Navidad</text>
  </g>
</svg>
"""
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        svg_p = td_p / "typo.svg"
        png_p = td_p / "typo.png"
        svg_to_pure_svg(raw_typo, svg_p, w_mm, h_mm)
        px = mm_to_px(target_max_mm)
        typo_im = render_svg_to_png(svg_p, png_p, px, px)

    canvas = Image.new("RGBA", typo_im.size, (0, 0, 0, 0))
    # Colocar ilustración del osito + árbol ocupando la mitad derecha/central-baja (de y=22% a 96%)
    art_res = resize_matted_max_side(art_matted, target_max_mm * 0.74)
    ax = canvas.width - art_res.width - round(canvas.width * 0.02)
    ay = canvas.height - art_res.height - round(canvas.height * 0.04)
    canvas.paste(art_res, (ax, ay), art_res)
    canvas.paste(typo_im, (0, 0), typo_im)
    bb = canvas.getbbox()
    return canvas.crop(bb) if bb else canvas


def maxrects_pack(
    items: list[tuple[str, Image.Image]],
    sheet_w: int,
    sheet_h: int,
    gap_px: int,
) -> tuple[list[tuple[str, int, int, Image.Image]], list[tuple[int, int, int, int]]]:
    free = [(gap_px, gap_px, sheet_w - 2 * gap_px, sheet_h - 2 * gap_px)]
    placed: list[tuple[str, int, int, Image.Image]] = []
    for name, im in items:
        iw, ih = im.width, im.height
        best = None
        for fx, fy, fw, fh in free:
            for pw, ph, rot in ((iw, ih, False), (ih, iw, True)):
                if pw <= fw and ph <= fh:
                    sc = (fy + ph, min(fw - pw, fh - ph), fx)
                    if best is None or sc < best[0]:
                        best = (sc, fx, fy, pw, ph, rot)
        assert best is not None, f"No cupo {name} ({iw}x{ih}) en 57x50 cm"
        _, px, py, pw, ph, rot = best
        use_im = im.rotate(90, expand=True) if rot else im
        placed.append((name, px, py, use_im))

        bx1, by1, bx2, by2 = px - gap_px, py - gap_px, px + pw + gap_px, py + ph + gap_px
        nf = []
        for fx, fy, fw, fh in free:
            fx2, fy2 = fx + fw, fy + fh
            if not (bx1 >= fx2 or bx2 <= fx or by1 >= fy2 or by2 <= fy):
                if bx1 > fx:
                    nf.append((fx, fy, bx1 - fx, fh))
                if bx2 < fx2:
                    nf.append((bx2, fy, fx2 - bx2, fh))
                if by1 > fy:
                    nf.append((fx, fy, fw, by1 - fy))
                if by2 < fy2:
                    nf.append((fx, by2, fw, fy2 - by2))
            else:
                nf.append((fx, fy, fw, fh))
        pruned = []
        for i, a in enumerate(nf):
            ax, ay, aw, ah = a
            if aw <= 0 or ah <= 0:
                continue
            if not any(
                i != j and b[0] <= ax and b[1] <= ay and b[0] + b[2] >= ax + aw and b[1] + b[3] >= ay + ah
                for j, b in enumerate(nf)
            ):
                pruned.append(a)
        free = pruned
    return placed, free


def main():
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    OUT_TEXTIL_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Escudo E.P.E.S Nº 57 en SVG puro + PNG 300 DPI
    epes_svg, epes_png = build_epes_57_shield()
    epes_im = Image.open(epes_png).convert("RGBA")

    # 2. Procesar los 4 diseños nuevos de bodies (2 c/u en medidas variadas 12 / 14 / 16 cm)
    b1_matted = remove_body_bg_hd(MASTERS_DIR / "body-nuevo-01-reno-ano-nuevo-hd.png", "reno", scale_up=3)
    b2_base_160 = build_body_02_osito_navidad_rojo(160.0)
    b3_matted = remove_body_bg_hd(MASTERS_DIR / "body-nuevo-03-osito-ano-nuevo-blanco-hd.png", "osito_blanco", scale_up=3)
    b4_matted = remove_body_bg_hd(MASTERS_DIR / "body-nuevo-04-osito-mejor-regalo-hd.png", "osito_regalo", scale_up=3)

    # Medidas pedidas por Miriam ("8 en total, 2 de cada diseño; algunos 12x12, 14x14, 16x16 al azar")
    new_bodies_specs = [
        ("body-nuevo-01-reno-ano-nuevo", b1_matted, True, [140.0, 160.0]),
        ("body-nuevo-02-osito-navidad-rojo", b2_base_160, False, [140.0, 160.0]),
        ("body-nuevo-03-osito-ano-nuevo-blanco", b3_matted, True, [120.0, 140.0]),
        ("body-nuevo-04-osito-mejor-regalo", b4_matted, True, [120.0, 140.0]),
    ]

    new_body_items: list[tuple[str, Image.Image]] = []
    preview_4_bases = [
        resize_matted_max_side(b1_matted, 140.0),
        resize_max_side(b2_base_160, 140.0),
        resize_matted_max_side(b3_matted, 140.0),
        resize_matted_max_side(b4_matted, 140.0),
    ]
    for slug, base_im, is_matted, sizes_mm in new_bodies_specs:
        for sz_mm in sizes_mm:
            scaled = resize_matted_max_side(base_im, sz_mm) if is_matted else resize_max_side(base_im, sz_mm)
            out_p = PNG_DIR / f"{slug}-{round(sz_mm / 10)}cm-300dpi.png"
            scaled.save(out_p, dpi=(DPI, DPI))
            new_body_items.append((f"{slug}-{round(sz_mm / 10)}cm", scaled))
            print(
                f"OK {out_p.name}: {scaled.size} px "
                f"({scaled.width / PX_PER_MM / 10:.2f} x {scaled.height / PX_PER_MM / 10:.2f} cm)"
            )

    # 3. Cargar las 6 piezas previas (Simón, Dante, Bruno 5cm negro/blanco, Bianca 6cm negro/blanco)
    prev_items = [
        ("simon-body-rojo-12cm", Image.open(PNG_DIR / "body-rojo-mi-primera-navidad-simon-12cm-300dpi.png").convert("RGBA")),
        ("dante-body-blanco-12cm", Image.open(PNG_DIR / "body-blanco-mi-1ra-navidad-dante-12cm-300dpi.png").convert("RGBA")),
        ("bruno-negro-5cm", Image.open(PNG_DIR / "body-nombre-bruno-negro-5cm-300dpi.png").convert("RGBA")),
        ("bruno-blanco-5cm", Image.open(PNG_DIR / "body-nombre-bruno-blanco-5cm-300dpi.png").convert("RGBA")),
        ("bianca-negro-6cm", Image.open(PNG_DIR / "body-nombre-bianca-negro-6cm-300dpi.png").convert("RGBA")),
        ("bianca-blanco-6cm", Image.open(PNG_DIR / "body-nombre-bianca-blanco-6cm-300dpi.png").convert("RGBA")),
    ]

    # 4. Empaquetar las 14 piezas obligatorias dentro de 57.0 x 50.0 cm y luego rellenar TODO lo libre con EPES 57
    mandatory = sorted(new_body_items + prev_items, key=lambda x: (max(x[1].size), x[1].width * x[1].height), reverse=True)
    placed_mandatory, free_rects = maxrects_pack(mandatory, SHEET_W_PX, SHEET_H_PX, GAP_PX)

    # Rellenar secuencialmente con escudos EPES 57 hasta que ya no entre ninguno más
    epes_count = 0
    placed_epes: list[tuple[str, int, int, Image.Image]] = []
    cur_free = free_rects
    while True:
        iw, ih = epes_im.width, epes_im.height
        best = None
        for fx, fy, fw, fh in cur_free:
            if iw <= fw and ih <= fh:
                sc = (fy + ih, min(fw - iw, fh - ih), fx)
                if best is None or sc < best[0]:
                    best = (sc, fx, fy)
        if best is None:
            break
        _, px, py = best
        epes_count += 1
        placed_epes.append((f"epes-57-{epes_count}", px, py, epes_im))
        bx1, by1, bx2, by2 = px - GAP_PX, py - GAP_PX, px + iw + GAP_PX, py + ih + GAP_PX
        nf = []
        for fx, fy, fw, fh in cur_free:
            fx2, fy2 = fx + fw, fy + fh
            if not (bx1 >= fx2 or bx2 <= fx or by1 >= fy2 or by2 <= fy):
                if bx1 > fx:
                    nf.append((fx, fy, bx1 - fx, fh))
                if bx2 < fx2:
                    nf.append((bx2, fy, fx2 - bx2, fh))
                if by1 > fy:
                    nf.append((fx, fy, fw, by1 - fy))
                if by2 < fy2:
                    nf.append((fx, by2, fw, fy2 - by2))
            else:
                nf.append((fx, fy, fw, fh))
        cur_free = [
            a
            for i, a in enumerate(nf)
            if a[2] > 0
            and a[3] > 0
            and not any(
                i != j and b[0] <= a[0] and b[1] <= a[1] and b[0] + b[2] >= a[0] + a[2] and b[1] + b[3] >= a[1] + a[3]
                for j, b in enumerate(nf)
            )
        ]

    all_placed = placed_mandatory + placed_epes
    # Verificar cero solapamientos entre todas las cajas
    boxes = [(x, y, x + im.width, y + im.height) for _, x, y, im in all_placed]
    for i in range(len(boxes)):
        x1, y1, x2, y2 = boxes[i]
        assert 0 <= x1 and x2 <= SHEET_W_PX and 0 <= y1 and y2 <= SHEET_H_PX
        for j in range(i + 1, len(boxes)):
            ox1, oy1, ox2, oy2 = boxes[j]
            assert x2 <= ox1 or ox2 <= x1 or y2 <= oy1 or oy2 <= y1, f"Overlap {i} vs {j}"

    canvas = Image.new("RGBA", (SHEET_W_PX, SHEET_H_PX), (0, 0, 0, 0))
    for _, x, y, im in all_placed:
        canvas.paste(im, (x, y), im)

    for old in OUT_TEXTIL_DIR.glob("*.png"):
        old.unlink()
    out_local = PNG_DIR / "plancha-textil-completa-57x50cm-300dpi.png"
    out_final = OUT_TEXTIL_DIR / "01-DTF-TEXTIL-bodies-y-epes57-57x50cm-300dpi.png"
    canvas.save(out_local, dpi=(DPI, DPI))
    canvas.save(out_final, dpi=(DPI, DPI))
    print(
        f"OK Plancha DTF Textil 57x50 cm: {out_final.name} -> {canvas.size} px "
        f"(57.00 x 50.00 cm @ 300 DPI, 14 piezas bodies/nombres + {epes_count} escudos EPES 57 = {len(all_placed)} piezas, 0 solapamientos)"
    )

    # Validar SVG puro de EPES 57
    ns = {"svg": "http://www.w3.org/2000/svg"}
    tree = ET.parse(epes_svg)
    root = tree.getroot()
    assert len(root.findall(".//svg:text", ns) + root.findall(".//text")) == 0
    assert len(root.findall(".//svg:image", ns) + root.findall(".//image")) == 0

    # Previews visuales sobre gris oscuro #181A1D
    bg_dark = (24, 26, 29)
    ep_bg = Image.new("RGB", (epes_im.width + 80, epes_im.height + 80), bg_dark)
    ep_bg.paste(epes_im, (40, 40), epes_im)
    ep_bg.save(SCRATCH_DIR / "preview_escudo_epes57.png")

    max_bw = max(im.width for im in preview_4_bases)
    max_bh = max(im.height for im in preview_4_bases)
    g4 = Image.new("RGB", (2 * max_bw + 180, 2 * max_bh + 180), bg_dark)
    for idx, im in enumerate(preview_4_bases):
        r, c = divmod(idx, 2)
        g4.paste(im, (60 + c * (max_bw + 60) + (max_bw - im.width) // 2, 60 + r * (max_bh + 60) + (max_bh - im.height) // 2), im)
    g4.thumbnail((1500, 1500))
    g4.save(SCRATCH_DIR / "preview_4_bodies_nuevos.png")

    sh_bg = Image.new("RGB", canvas.size, bg_dark)
    sh_bg.paste(canvas, (0, 0), canvas)
    sh_bg.thumbnail((1600, 1600))
    sh_bg.save(SCRATCH_DIR / "preview_dtf_textil_57x50.png")

    # Zoom 1:1 en fondo oscuro #181A1D para verificar contrahormas limpias y cero sierra blanca
    z1 = resize_matted_max_side(b1_matted, 160.0)
    z3 = resize_matted_max_side(b3_matted, 140.0)
    z4 = resize_matted_max_side(b4_matted, 140.0)
    crops = [
        z1.crop((round(z1.width * 0.08), round(z1.height * 0.45), round(z1.width * 0.92), z1.height)),
        z3.crop((0, round(z3.height * 0.35), z3.width, z3.height)),
        z4.crop((round(z4.width * 0.12), round(z4.height * 0.28), round(z4.width * 0.92), z4.height)),
    ]
    cw = max(c.width for c in crops)
    ch = sum(c.height for c in crops) + 120
    zc = Image.new("RGB", (cw + 80, ch), bg_dark)
    cy = 30
    for c in crops:
        zc.paste(c, (40 + (cw - c.width) // 2, cy), c)
        cy += c.height + 30
    zc.save(SCRATCH_DIR / "preview_bodies_zoom_dark.png")

    # Zoom extremo 2x (recorte exacto de "ño Nue" + corazón dorado inferior de body-03 en 14 cm)
    ez = z3.crop((round(z3.width * 0.24), round(z3.height * 0.65), round(z3.width * 0.72), z3.height))
    ez_bg = Image.new("RGB", (ez.width + 40, ez.height + 40), bg_dark)
    ez_bg.paste(ez, (20, 20), ez)
    ez_bg = ez_bg.resize((ez_bg.width * 2, ez_bg.height * 2), Image.Resampling.NEAREST)
    ez_bg.save(SCRATCH_DIR / "preview_body03_extreme_zoom.png")
    print("PREVIEWS OK.")


if __name__ == "__main__":
    main()
