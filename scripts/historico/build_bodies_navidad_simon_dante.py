#!/usr/bin/env python3
"""
Genera los 2 diseños DTF Textil para Bodies Navideños (12.0 x 12.0 cm máx., 300 DPI RGBA):
  1) Body Rojo: "Mi primera Navidad Simón" (reno HD + tipografía/adornos blancos puros #FFFFFF)
     - SVG vectorial puro completo en svg/body-rojo-mi-primera-navidad-simon.svg
     - PNG DTF 300 DPI en png-300dpi/body-rojo-mi-primera-navidad-simon-12cm-300dpi.png
  2) Body Blanco: "Mi 1 NAVIDAD Dante" (ilustración plaid HD sin fondo ni huecos atrapados + nombre Dante)
     - SVG vectorial puro del nombre en svg/body-blanco-dante-nombre.svg
     - PNG DTF 300 DPI en png-300dpi/body-blanco-mi-1ra-navidad-dante-12cm-300dpi.png
"""

import math
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
BASE = ROOT / "diseño_individuales" / "bodies-navidad-simon-dante"
MASTERS_DIR = BASE / "masters-hd"
SVG_DIR = BASE / "svg"
PNG_DIR = BASE / "png-300dpi"
SCRATCH_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/8f5b97c8-a74b-4a9b-aae4-6239ead88c2f/scratch")

DPI = 300
MAX_SIDE_MM = 120.0
MAX_SIDE_PX = round(MAX_SIDE_MM * DPI / 25.4)  # 1417 px = 12.00 cm


def mm_to_px(mm: float) -> int:
    return round(mm * DPI / 25.4)


def star_points(cx: float, cy: float, r_outer: float, r_inner: float, n: int = 5, rot_deg: float = -90.0) -> str:
    pts = []
    for i in range(2 * n):
        ang = math.radians(rot_deg + i * (180.0 / n))
        r = r_outer if i % 2 == 0 else r_inner
        pts.append(f"{cx + r * math.cos(ang):.3f},{cy + r * math.sin(ang):.3f}")
    return " ".join(pts)


def heart_path(cx: float, cy: float, size: float) -> str:
    """Corazón vectorial centrado en (cx, cy) con ancho/alto aproximado `size`."""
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


def flood_fill_exterior(is_bg: np.ndarray) -> np.ndarray:
    h, w = is_bg.shape
    ext = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_bg[y, x] and not ext[y, x]:
                ext[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg[y, x] and not ext[y, x]:
                ext[y, x] = True
                q.append((y, x))
    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < h and 0 <= nx < w and not ext[ny, nx] and is_bg[ny, nx]:
                ext[ny, nx] = True
                q.append((ny, nx))
    return ext


def remove_white_bg_clean(
    im: Image.Image,
    lum_thresh: float = 242.0,
    sat_thresh: float = 18.0,
    clear_internal_below_rel_y: float | None = None,
) -> Image.Image:
    """
    Extrae fondo blanco puro por flood-fill desde bordes + anti-halo de 1 px.
    Si `clear_internal_below_rel_y` se indica, también limpia huecos de fondo atrapados
    cuyo centro vertical esté por debajo de esa fracción (ej. huecos de letras A/D y entre astas).
    """
    rgb = np.asarray(im.convert("RGB"), dtype=np.float32)
    h, w = rgb.shape[:2]
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    sat = rgb.max(axis=2) - rgb.min(axis=2)
    is_paper = (lum >= lum_thresh) & (sat <= sat_thresh)

    bg_mask = flood_fill_exterior(is_paper)

    if clear_internal_below_rel_y is not None:
        internal = is_paper & (~bg_mask)
        vis = np.zeros((h, w), dtype=bool)
        min_y = int(clear_internal_below_rel_y * h)
        for y in range(min_y, h):
            for x in range(w):
                if internal[y, x] and not vis[y, x]:
                    cq = deque([(y, x)])
                    vis[y, x] = True
                    pts = []
                    while cq:
                        cy, cx = cq.popleft()
                        pts.append((cy, cx))
                        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                            ny, nx = cy + dy, cx + dx
                            if 0 <= ny < h and 0 <= nx < w and internal[ny, nx] and not vis[ny, nx]:
                                vis[ny, nx] = True
                                cq.append((ny, nx))
                    ys = [p[0] for p in pts]
                    if min(ys) >= min_y and len(pts) >= 20:
                        for cy, cx in pts:
                            bg_mask[cy, cx] = True

    # Dilatar ligeramente (3x3) sobre píxeles semi-blancos del borde para eliminar halo blanco residual
    bg_dilated = np.asarray(
        Image.fromarray((bg_mask * 255).astype(np.uint8), mode="L").filter(ImageFilter.MaxFilter(3))
    ) > 127
    halo_trim = bg_dilated & (lum >= 185.0) & (sat <= 26.0)
    final_bg = bg_mask | halo_trim

    fg = (~final_bg).astype(np.uint8) * 255
    alpha_blur = Image.fromarray(fg, mode="L").filter(ImageFilter.GaussianBlur(radius=0.55))
    alpha_arr = np.asarray(alpha_blur, dtype=np.float32)
    alpha_arr = np.clip((alpha_arr - 45.0) * (255.0 / 170.0), 0.0, 255.0).astype(np.uint8)
    # Garantizar 0 en píxeles de fondo puros
    alpha_arr[bg_mask] = 0

    rgba = np.dstack([rgb.astype(np.uint8), alpha_arr])
    return Image.fromarray(rgba, mode="RGBA")


def crop_to_content(im: Image.Image, alpha_min: int = 16) -> Image.Image:
    a = np.asarray(im.getchannel("A"))
    ys, xs = np.where(a >= alpha_min)
    if len(xs) == 0 or len(ys) == 0:
        raise ValueError("Imagen vacía tras recorte.")
    return im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))


def fit_to_12cm_square(im: Image.Image) -> Image.Image:
    """Escala proporcionalmente para que el lado mayor sea exactamente 12.00 cm (1417 px @ 300 DPI)."""
    cropped = crop_to_content(im, alpha_min=10)
    scale = MAX_SIDE_PX / max(cropped.width, cropped.height)
    new_w = round(cropped.width * scale)
    new_h = round(cropped.height * scale)
    return cropped.resize((new_w, new_h), Image.Resampling.LANCZOS)


def svg_to_pure_svg(raw_svg: str, out_svg: Path) -> None:
    """Convierte <text> a <path> con Inkscape y valida SVG puro sin <text> ni <image>."""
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


def render_svg_to_png(svg_path: Path, out_png: Path, dpi: int = 300) -> Image.Image:
    subprocess.run(
        [
            "inkscape",
            str(svg_path),
            "--export-type=png",
            f"--export-dpi={dpi}",
            f"--export-filename={out_png}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return Image.open(out_png).convert("RGBA")


def build_simon_body_rojo() -> tuple[Path, Path]:
    """
    Body Rojo: 'Mi primera Navidad Simón' todo en letras blancas + reno tierno arriba.
    Devuelve (svg_path, png_path).
    """
    reno_master = Image.open(MASTERS_DIR / "reno-body-rojo-hd.png")
    reno_clean = crop_to_content(remove_white_bg_clean(reno_master, lum_thresh=244.0, sat_thresh=16.0))

    # Vectorizar reno con vtracer para SVG puro
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        reno_png_tmp = td_p / "reno.png"
        reno_svg_tmp = td_p / "reno.svg"
        reno_clean.save(reno_png_tmp)
        subprocess.run(
            [
                "vtracer",
                "--input",
                str(reno_png_tmp),
                "--output",
                str(reno_svg_tmp),
                "--clustering",
                "color-cluster",
                "--hierarchical",
                "stacked",
                "--mode",
                "spline",
                "--filter-speckle",
                "4",
                "--color-precision",
                "5",
                "--optimize",
                "2",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        reno_tree = ET.parse(reno_svg_tmp)
        reno_root = reno_tree.getroot()
        # Extraer dimensiones del SVG generado por vtracer
        vb = reno_root.attrib.get("viewBox")
        if vb:
            _, _, rw_v, rh_v = [float(x) for x in vb.split()]
        else:
            rw_v = float(reno_root.attrib.get("width", reno_clean.width).replace("px", ""))
            rh_v = float(reno_root.attrib.get("height", reno_clean.height).replace("px", ""))
        reno_inner_elements = "".join(ET.tostring(child, encoding="unicode") for child in reno_root)

    # Lienzo de composición en mm (110 x 120 mm, luego se ajusta lado mayor a 120.00 mm)
    w_mm = 110.0
    h_mm = 120.0
    cx = w_mm / 2.0

    # Reno centrado arriba: ~44 mm de ancho
    reno_target_w = 46.0
    reno_scale = reno_target_w / rw_v
    reno_target_h = rh_v * reno_scale
    reno_x = cx - reno_target_w / 2.0
    reno_y = 2.0

    # Tipografía blanca pura #FFFFFF debajo del reno (fiel a ref-01-body-rojo-mateo.jpg)
    y_mi_primera = reno_y + reno_target_h + 12.0   # ~61 mm
    y_navidad = y_mi_primera + 19.5                # ~80.5 mm
    y_simon = y_navidad + 23.0                     # ~103.5 mm (Simón chico nomás)

    # Florituras curvas bajo "Navidad" con corazón central
    swash_left = (
        f"M {cx - 3.5:.2f},{y_navidad + 6.2:.2f} "
        f"C {cx - 14.0:.2f},{y_navidad + 5.8:.2f} {cx - 25.0:.2f},{y_navidad + 8.5:.2f} {cx - 34.5:.2f},{y_navidad + 4.8:.2f}"
    )
    swash_right = (
        f"M {cx + 3.5:.2f},{y_navidad + 6.2:.2f} "
        f"C {cx + 14.0:.2f},{y_navidad + 5.8:.2f} {cx + 25.0:.2f},{y_navidad + 8.5:.2f} {cx + 34.5:.2f},{y_navidad + 4.8:.2f}"
    )

    decorations = "\n".join(
        [
            # Estrellita izquierda de "Mi primera"
            f'    <polygon points="{star_points(cx - 39.5, y_mi_primera - 3.5, 2.5, 1.05)}" fill="#FFFFFF"/>',
            # Corazoncito derecha de "Mi primera"
            f'    <path d="{heart_path(cx + 39.0, y_mi_primera - 3.2, 3.0)}" fill="#FFFFFF"/>',
            # Corazoncito libre arriba de la 'i' de "Mi" (sin tocar la 'M')
            f'    <path d="{heart_path(cx - 19.8, y_mi_primera - 12.4, 2.5)}" fill="#FFFFFF"/>',
            # Estrellitas y corazón arriba de "Navidad" en los valles entre letras bajas (sin tocar N ni d)
            f'    <polygon points="{star_points(cx - 13.8, y_navidad - 11.8, 1.7, 0.72)}" fill="#FFFFFF"/>',
            f'    <path d="{heart_path(cx - 3.8, y_navidad - 13.8, 2.3)}" fill="#FFFFFF"/>',
            f'    <polygon points="{star_points(cx + 19.5, y_navidad - 12.2, 1.7, 0.72)}" fill="#FFFFFF"/>',
            # Florituras debajo de "Navidad" + corazón central
            f'    <path d="{swash_left}" fill="none" stroke="#FFFFFF" stroke-width="1.35" stroke-linecap="round"/>',
            f'    <path d="{swash_right}" fill="none" stroke="#FFFFFF" stroke-width="1.35" stroke-linecap="round"/>',
            f'    <path d="{heart_path(cx, y_navidad + 6.3, 3.4)}" fill="#FFFFFF"/>',
        ]
    )

    typo_svg = f"""<g id="tipografia-blanca" fill="#FFFFFF" text-anchor="middle">
    <text x="{cx:.2f}" y="{y_mi_primera:.2f}" font-family="Pacifico" font-size="11.60">Mi primera</text>
    <text x="{cx:.2f}" y="{y_navidad:.2f}" font-family="Pacifico" font-size="18.20">Navidad</text>
    <text x="{cx:.2f}" y="{y_simon:.2f}" font-family="Pacifico" font-size="10.40">Simón</text>
  </g>
  <g id="adornos-blancos">
{decorations}
  </g>"""

    # 1. Guardar SVG vectorial puro completo (reno vectorizado + texto convertido a curvas)
    raw_full_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm:.2f}mm" height="{h_mm:.2f}mm" viewBox="0 0 {w_mm:.2f} {h_mm:.2f}">
  <g id="ilustracion-reno" transform="translate({reno_x:.3f},{reno_y:.3f}) scale({reno_scale:.6f})">
    {reno_inner_elements}
  </g>
  {typo_svg}
</svg>
"""
    svg_out = SVG_DIR / "body-rojo-mi-primera-navidad-simon.svg"
    svg_to_pure_svg(raw_full_svg, svg_out)

    # 2. Para el PNG DTF 300 DPI: rasterizar la tipografía blanca pura en alta resolución (600 DPI)
    #    y combinar con el reno HD recortado sin artefactos de vectorización en los degradados suaves.
    raw_typo_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm:.2f}mm" height="{h_mm:.2f}mm" viewBox="0 0 {w_mm:.2f} {h_mm:.2f}">
  {typo_svg}
</svg>
"""
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        typo_svg_p = td_p / "typo.svg"
        typo_png_p = td_p / "typo.png"
        svg_to_pure_svg(raw_typo_svg, typo_svg_p)
        typo_hi = render_svg_to_png(typo_svg_p, typo_png_p, dpi=600)

        scale_hi = typo_hi.width / w_mm  # px por mm
        canvas = Image.new("RGBA", typo_hi.size, (0, 0, 0, 0))
        reno_w_px = round(reno_target_w * scale_hi)
        reno_h_px = round(reno_target_h * scale_hi)
        reno_resized = reno_clean.resize((reno_w_px, reno_h_px), Image.Resampling.LANCZOS)
        canvas.paste(reno_resized, (round(reno_x * scale_hi), round(reno_y * scale_hi)), reno_resized)
        canvas.paste(typo_hi, (0, 0), typo_hi)

    final_im = fit_to_12cm_square(canvas)
    png_out = PNG_DIR / "body-rojo-mi-primera-navidad-simon-12cm-300dpi.png"
    final_im.save(png_out, dpi=(DPI, DPI))
    w_cm = final_im.width * 25.4 / DPI / 10.0
    h_cm = final_im.height * 25.4 / DPI / 10.0
    print(f"OK Diseño 1 (Simón Body Rojo): {png_out.name} -> {final_im.size} px ({w_cm:.2f} x {h_cm:.2f} cm @ 300 DPI)")
    return svg_out, png_out


def build_dante_body_blanco() -> tuple[Path, Path]:
    """
    Body Blanco: 'Mi 1 NAVIDAD' plaid HD sin fondo ni huecos atrapados + 'Dante' en vector puro debajo.
    Devuelve (svg_path, png_path).
    """
    master = Image.open(MASTERS_DIR / "mi-1ra-navidad-plaid-hd.png")
    # Limpia exterior y huecos internos atrapados bajo rel_y=0.39 (protege felpa y pompones blancos)
    art_clean = crop_to_content(
        remove_white_bg_clean(master, lum_thresh=240.0, sat_thresh=18.0, clear_internal_below_rel_y=0.39)
    )

    # Generar SVG vectorial puro del nombre "Dante" en Kaushan Script (#1A1A1A a juego con "Mi")
    name_w_mm = 70.0
    name_h_mm = 22.0
    raw_name_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{name_w_mm:.2f}mm" height="{name_h_mm:.2f}mm" viewBox="0 0 {name_w_mm:.2f} {name_h_mm:.2f}">
  <g id="nombre-dante" fill="#0A0A0A" text-anchor="middle">
    <text x="{name_w_mm / 2.0:.2f}" y="16.50" font-family="Kaushan Script" font-size="15.00">Dante</text>
  </g>
</svg>
"""
    svg_out = SVG_DIR / "body-blanco-dante-nombre.svg"
    svg_to_pure_svg(raw_name_svg, svg_out)

    with tempfile.TemporaryDirectory() as td:
        name_png_p = Path(td) / "dante.png"
        dante_hi = crop_to_content(render_svg_to_png(svg_out, name_png_p, dpi=600))

    # Componer "Dante" centrado debajo de "NAVIDAD" en proporción armónica de body
    # Ancho de "Dante" ~36% del ancho de la gráfica completa ("NAVIDAD"), aire vertical ~4.5%
    target_dante_w = round(art_clean.width * 0.36)
    dante_scale = target_dante_w / dante_hi.width
    target_dante_h = round(dante_hi.height * dante_scale)
    dante_resized = dante_hi.resize((target_dante_w, target_dante_h), Image.Resampling.LANCZOS)

    gap_y = round(art_clean.height * 0.042)
    comp_w = art_clean.width
    comp_h = art_clean.height + gap_y + target_dante_h
    canvas = Image.new("RGBA", (comp_w, comp_h), (0, 0, 0, 0))
    canvas.paste(art_clean, (0, 0), art_clean)
    dx = (comp_w - target_dante_w) // 2
    dy = art_clean.height + gap_y
    canvas.paste(dante_resized, (dx, dy), dante_resized)

    final_im = fit_to_12cm_square(canvas)
    png_out = PNG_DIR / "body-blanco-mi-1ra-navidad-dante-12cm-300dpi.png"
    final_im.save(png_out, dpi=(DPI, DPI))
    w_cm = final_im.width * 25.4 / DPI / 10.0
    h_cm = final_im.height * 25.4 / DPI / 10.0
    print(f"OK Diseño 2 (Dante Body Blanco): {png_out.name} -> {final_im.size} px ({w_cm:.2f} x {h_cm:.2f} cm @ 300 DPI)")
    return svg_out, png_out


def build_body_name(slug: str, label: str, width_mm: float) -> tuple[Path, Path]:
    """
    Nombre suelto para body en ambas variantes de tinta (`negro` #0A0A0A y `blanco` #FFFFFF),
    escalado proporcionalmente al ancho `width_mm` (ej. Bruno 50 mm, Bianca 60 mm).
    """
    width_cm_lbl = f"{width_mm / 10.0:g}cm"
    for old_f in PNG_DIR.glob(f"body-nombre-{slug}-*.png"):
        old_f.unlink()

    outs = []
    for variant, hex_color in [("negro", "#0A0A0A"), ("blanco", "#FFFFFF")]:
        w_mm, h_mm = 65.0, 26.0
        raw_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm:.2f}mm" height="{h_mm:.2f}mm" viewBox="0 0 {w_mm:.2f} {h_mm:.2f}">
  <g id="nombre-{slug}-{variant}" fill="{hex_color}" text-anchor="middle">
    <text x="{w_mm / 2.0:.2f}" y="18.00" font-family="Pacifico" font-size="13.00">{label}</text>
  </g>
</svg>
"""
        svg_out = SVG_DIR / f"body-nombre-{slug}-{variant}.svg"
        svg_to_pure_svg(raw_svg, svg_out)
        with tempfile.TemporaryDirectory() as td:
            tmp_png = Path(td) / f"{slug}_{variant}.png"
            hi = crop_to_content(render_svg_to_png(svg_out, tmp_png, dpi=600), alpha_min=10)
        target_w_px = mm_to_px(width_mm)
        target_h_px = round(hi.height * (target_w_px / hi.width))
        final_im = hi.resize((target_w_px, target_h_px), Image.Resampling.LANCZOS)
        png_out = PNG_DIR / f"body-nombre-{slug}-{variant}-{width_cm_lbl}-300dpi.png"
        final_im.save(png_out, dpi=(DPI, DPI))
        w_cm = final_im.width * 25.4 / DPI / 10.0
        h_cm = final_im.height * 25.4 / DPI / 10.0
        print(f"OK Nombre {label} ({variant}): {png_out.name} -> {final_im.size} px ({w_cm:.2f} x {h_cm:.2f} cm @ 300 DPI)")
        outs.append(png_out)
    return outs[0], outs[1]


def build_textil_sheet_bodies(
    simon_png: Path,
    dante_png: Path,
    bruno_negro_png: Path,
    bruno_blanco_png: Path,
    bianca_negro_png: Path,
    bianca_blanco_png: Path,
) -> Path:
    """
    Plancha DTF Textil separada para bodies (57.0 cm de ancho, margen 1.0 cm, todas derechas sin rotar):
      - 1x Simón (body rojo)
      - 1x Dante (body blanco)
      - 1x Bruno negro (5 cm) + 1x Bruno blanco (5 cm) apilados
      - 1x Bianca negro (6 cm) + 1x Bianca blanco (6 cm) apilados
    """
    for old_sheet in PNG_DIR.glob("plancha-textil-bodies-*.png"):
        old_sheet.unlink()

    sheet_w_px = mm_to_px(570.0)
    gap_px = mm_to_px(4.0)

    s_im = Image.open(simon_png).convert("RGBA")
    d_im = Image.open(dante_png).convert("RGBA")
    bn_im = Image.open(bruno_negro_png).convert("RGBA")
    bw_im = Image.open(bruno_blanco_png).convert("RGBA")
    bin_im = Image.open(bianca_negro_png).convert("RGBA")
    biw_im = Image.open(bianca_blanco_png).convert("RGBA")

    col_bruno_w = max(bn_im.width, bw_im.width)
    col_bruno_h = bn_im.height + gap_px + bw_im.height
    col_bianca_w = max(bin_im.width, biw_im.width)
    col_bianca_h = bin_im.height + gap_px + biw_im.height

    row_h = max(s_im.height, d_im.height, col_bruno_h, col_bianca_h)
    sheet_h_px = row_h + 2 * gap_px
    sheet_h_cm = sheet_h_px * 25.4 / DPI / 10.0

    canvas = Image.new("RGBA", (sheet_w_px, sheet_h_px), (0, 0, 0, 0))
    boxes = []

    x_s = gap_px
    y_s = gap_px + (row_h - s_im.height) // 2
    canvas.paste(s_im, (x_s, y_s), s_im)
    boxes.append((x_s, y_s, x_s + s_im.width, y_s + s_im.height))

    x_d = x_s + s_im.width + gap_px
    y_d = gap_px + (row_h - d_im.height) // 2
    canvas.paste(d_im, (x_d, y_d), d_im)
    boxes.append((x_d, y_d, x_d + d_im.width, y_d + d_im.height))

    x_bruno = x_d + d_im.width + gap_px
    y_bn = gap_px + (row_h - col_bruno_h) // 2
    canvas.paste(bn_im, (x_bruno, y_bn), bn_im)
    boxes.append((x_bruno, y_bn, x_bruno + bn_im.width, y_bn + bn_im.height))
    y_bw = y_bn + bn_im.height + gap_px
    canvas.paste(bw_im, (x_bruno, y_bw), bw_im)
    boxes.append((x_bruno, y_bw, x_bruno + bw_im.width, y_bw + bw_im.height))

    x_bianca = x_bruno + col_bruno_w + gap_px
    assert x_bianca + col_bianca_w + gap_px <= sheet_w_px, "Excede 57 cm"
    y_bin = gap_px + (row_h - col_bianca_h) // 2
    canvas.paste(bin_im, (x_bianca, y_bin), bin_im)
    boxes.append((x_bianca, y_bin, x_bianca + bin_im.width, y_bin + bin_im.height))
    y_biw = y_bin + bin_im.height + gap_px
    canvas.paste(biw_im, (x_bianca, y_biw), biw_im)
    boxes.append((x_bianca, y_biw, x_bianca + biw_im.width, y_biw + biw_im.height))

    # Verificar 6 piezas y 0 solapamientos
    assert len(boxes) == 6
    for i in range(len(boxes)):
        x1, y1, x2, y2 = boxes[i]
        for j in range(i + 1, len(boxes)):
            ox1, oy1, ox2, oy2 = boxes[j]
            assert x2 <= ox1 or ox2 <= x1 or y2 <= oy1 or oy2 <= y1

    out_sheet = PNG_DIR / f"plancha-textil-bodies-simon-dante-bruno-bianca-57x{sheet_h_cm:.1f}cm-300dpi.png"
    canvas.save(out_sheet, dpi=(DPI, DPI))
    print(f"OK Plancha Textil Bodies: {out_sheet.name} -> {sheet_w_px}x{sheet_h_px} px (57.0 x {sheet_h_cm:.2f} cm @ 300 DPI, 6 piezas)")
    return out_sheet


def verify_and_make_previews(
    simon_png: Path,
    dante_png: Path,
    bruno_negro_png: Path,
    bruno_blanco_png: Path,
    bianca_negro_png: Path,
    bianca_blanco_png: Path,
    sheet_png: Path,
) -> None:
    ns = {"svg": "http://www.w3.org/2000/svg"}
    svgs = sorted(SVG_DIR.glob("*.svg"))
    assert len(svgs) == 6, f"Expected 6 SVGs, got {len(svgs)}"
    for s in svgs:
        tree = ET.parse(s)
        root = tree.getroot()
        assert root.attrib["width"].endswith("mm") and root.attrib["height"].endswith("mm"), s.name
        texts = root.findall(".//svg:text", ns) + root.findall(".//text")
        images = root.findall(".//svg:image", ns) + root.findall(".//image")
        assert len(texts) == 0, f"{s.name} contiene <text>"
        assert len(images) == 0, f"{s.name} contiene <image>"

    for p in (simon_png, dante_png):
        im = Image.open(p)
        assert im.mode == "RGBA", p.name
        dpi = im.info.get("dpi", (0, 0))
        assert abs(dpi[0] - 300) < 0.5 and abs(dpi[1] - 300) < 0.5, f"{p.name} dpi={dpi}"
        assert max(im.size) == MAX_SIDE_PX, f"{p.name} max_side={max(im.size)} != {MAX_SIDE_PX}"
        assert min(im.size) <= MAX_SIDE_PX, f"{p.name} size={im.size}"

    for p in (bruno_negro_png, bruno_blanco_png, bianca_negro_png, bianca_blanco_png, sheet_png):
        im = Image.open(p)
        assert im.mode == "RGBA", p.name
        dpi = im.info.get("dpi", (0, 0))
        assert abs(dpi[0] - 300) < 0.5 and abs(dpi[1] - 300) < 0.5, f"{p.name} dpi={dpi}"

    # Preview de plancha textil completa sobre fondo gris medio (#666C75) para ver blanco y negro claros
    sh_im = Image.open(sheet_png).convert("RGBA")
    sh_bg = Image.new("RGB", sh_im.size, (102, 108, 117))
    sh_bg.paste(sh_im, (0, 0), sh_im)
    sh_bg.thumbnail((1600, 1600))
    sh_bg.save(SCRATCH_DIR / "preview_plancha_textil_bodies.png")
    print("VERIFICACION OK: SVGs puros + PNGs RGBA 300 DPI + Plancha Textil Bodies + preview.")


if __name__ == "__main__":
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    _, simon_png = build_simon_body_rojo()
    _, dante_png = build_dante_body_blanco()
    bruno_negro_png, bruno_blanco_png = build_body_name("bruno", "Bruno", 50.0)
    bianca_negro_png, bianca_blanco_png = build_body_name("bianca", "Bianca", 60.0)
    sheet_png = build_textil_sheet_bodies(
        simon_png, dante_png, bruno_negro_png, bruno_blanco_png, bianca_negro_png, bianca_blanco_png
    )
    verify_and_make_previews(
        simon_png, dante_png, bruno_negro_png, bruno_blanco_png, bianca_negro_png, bianca_blanco_png, sheet_png
    )
