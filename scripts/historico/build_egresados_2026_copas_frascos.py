#!/usr/bin/env python3
"""
Genera los diseños DTF UV vectoriales puros (SVG en mm, cero <text>/<image>) y PNG RGBA 300 DPI
para el pedido de Egresados / Promo 2026 (Copas y Frascos):
  - Copa "Egresado 2026 Agustín" (4.5 x 8.5 cm) — 12 unidades
  - Frasco "Egresado Agustín 2026" (7.2 x 6.8 cm) — 10 unidades
  - Copas "Promo 2026" estilo Nahiara Fernández (4.5 x 8.5 cm) — 8 nombres, 1 unidad c/u
  - Plancha DTF UV lista para imprenta (50.0 cm de ancho, 30 piezas derechas sin rotar)
"""

import math
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageFont

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
BASE = ROOT / "diseño_individuales" / "egresados-2026-copas-frascos"
SVG_DIR = BASE / "svg"
PNG_DIR = BASE / "png-300dpi"

FONTS_DIR = Path.home() / ".local" / "share" / "fonts"
PACIFICO_TTF = FONTS_DIR / "Pacifico-Regular.ttf"
LOBSTER_TTF = FONTS_DIR / "Lobster-Regular.ttf"
SIGNIKA_BOLD_TTF = Path("/usr/share/fonts/Signika/Signika-Bold.ttf")
SCRATCH_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/8f5b97c8-a74b-4a9b-aae4-6239ead88c2f/scratch")

DPI = 300
INK_BLACK = "#0A0A0A"

# Lista configurable de nombres para las copas "Promo 2026" (1 unidad c/u)
PROMO_NAMES = [
    ("01-nahiara-fernandez", "Nahiara", "Fernandez"),
    ("02-debora-quintana", "Debora", "Quintana"),
    ("03-kiara-espinoza", "Kiara", "Espinoza"),
    ("04-sosa-nataly", "Sosa", "Nataly"),
    ("05-brian-rodas", "Brian", "Rodas"),
    ("06-tiara-garay", "Tiara", "Garay"),
    ("07-oriana-sanchez", "Oriana", "Sanchez"),
    ("08-alma-e-resquin", "Alma E.", "Resquin"),
    ("09-tiziano-alvarez", "Tiziano", "Alvarez"),
    ("10-bautista-vargas", "Bautista", "Vargas"),
    ("11-adrian-alma", "Adrián", "Alma"),
    ("12-galarza-federico", "Galarza", "Federico"),
]


def cm_to_px(cm: float) -> int:
    return round(cm * 10.0 * DPI / 25.4)


def mm_to_px(mm: float) -> int:
    return round(mm * DPI / 25.4)


def measure_text_width_mm(text: str, ttf_path: Path, font_size_mm: float) -> float:
    """Estima el ancho real en mm de una cadena usando métricas TTF exactas."""
    # En SVG con viewBox en mm, 1 unidad SVG == 1 mm, y font-size corresponde al em-square
    font = ImageFont.truetype(str(ttf_path), 1000)
    bbox = font.getbbox(text)
    if bbox is None:
        return len(text) * font_size_mm * 0.5
    px_w = bbox[2] - bbox[0]
    return (px_w / 1000.0) * font_size_mm


def fit_font_size(text: str, ttf_path: Path, base_size_mm: float, max_width_mm: float) -> float:
    w = measure_text_width_mm(text, ttf_path, base_size_mm)
    if w <= max_width_mm:
        return base_size_mm
    return round(base_size_mm * (max_width_mm / w), 2)


def star_points(cx: float, cy: float, r_outer: float, r_inner: float, n: int = 5, rot_deg: float = -90.0) -> str:
    pts = []
    for i in range(2 * n):
        ang = math.radians(rot_deg + i * (180.0 / n))
        r = r_outer if i % 2 == 0 else r_inner
        pts.append(f"{cx + r * math.cos(ang):.3f},{cy + r * math.sin(ang):.3f}")
    return " ".join(pts)


def snowflake_group(cx: float, cy: float, radius: float, stroke_w: float, fill_ref: str = "url(#goldGrad)") -> str:
    """Copo de nieve vectorial de 6 puntas con ramificaciones V y grosor >= 0.34 mm para DTF UV."""
    sw = max(stroke_w, 0.34)
    lines = [
        f'<g stroke="{fill_ref}" stroke-width="{sw:.3f}" stroke-linecap="round" stroke-linejoin="round" fill="none">'
    ]
    for k in range(6):
        ang = math.radians(k * 60.0 - 90.0)
        ux, uy = math.cos(ang), math.sin(ang)
        px, py = -uy, ux  # perpendicular
        x2, y2 = cx + radius * ux, cy + radius * uy
        lines.append(f'  <line x1="{cx:.3f}" y1="{cy:.3f}" x2="{x2:.3f}" y2="{y2:.3f}"/>')

        # Rama exterior (al 68% del radio)
        b1x, b1y = cx + radius * 0.65 * ux, cy + radius * 0.65 * uy
        tip1_l_x = cx + radius * 0.88 * ux + radius * 0.24 * px
        tip1_l_y = cy + radius * 0.88 * uy + radius * 0.24 * py
        tip1_r_x = cx + radius * 0.88 * ux - radius * 0.24 * px
        tip1_r_y = cy + radius * 0.88 * uy - radius * 0.24 * py
        lines.append(
            f'  <polyline points="{tip1_l_x:.3f},{tip1_l_y:.3f} {b1x:.3f},{b1y:.3f} {tip1_r_x:.3f},{tip1_r_y:.3f}"/>'
        )

        # Rama interior (al 38% del radio)
        b2x, b2y = cx + radius * 0.36 * ux, cy + radius * 0.36 * uy
        tip2_l_x = cx + radius * 0.56 * ux + radius * 0.20 * px
        tip2_l_y = cy + radius * 0.56 * uy + radius * 0.20 * py
        tip2_r_x = cx + radius * 0.56 * ux - radius * 0.20 * px
        tip2_r_y = cy + radius * 0.56 * uy - radius * 0.20 * py
        lines.append(
            f'  <polyline points="{tip2_l_x:.3f},{tip2_l_y:.3f} {b2x:.3f},{b2y:.3f} {tip2_r_x:.3f},{tip2_r_y:.3f}"/>'
        )
    lines.append(f'  <circle cx="{cx:.3f}" cy="{cy:.3f}" r="{sw * 0.65:.3f}" fill="{fill_ref}" stroke="none"/>')
    lines.append("</g>")
    return "\n".join(lines)


def gold_defs() -> str:
    return """  <defs>
    <linearGradient id="goldGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#A87408"/>
      <stop offset="28%" stop-color="#E8C24E"/>
      <stop offset="52%" stop-color="#FFF0A8"/>
      <stop offset="76%" stop-color="#D49A18"/>
      <stop offset="100%" stop-color="#9E6A06"/>
    </linearGradient>
    <linearGradient id="goldHoriz" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#A97409"/>
      <stop offset="22%" stop-color="#E5BC46"/>
      <stop offset="50%" stop-color="#FBEB9E"/>
      <stop offset="78%" stop-color="#DC9F1B"/>
      <stop offset="100%" stop-color="#A46F08"/>
    </linearGradient>
    <linearGradient id="goldDark" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#7D5405"/>
      <stop offset="100%" stop-color="#B07A0E"/>
    </linearGradient>
  </defs>"""


def convert_to_pure_svg_and_export_png(
    raw_svg: str, svg_out: Path, png_out: Path, width_mm: float, height_mm: float
) -> None:
    """Convierte todo texto a curvas (<path>) con Inkscape, normaliza unidades en mm y exporta PNG 300 DPI."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_svg = Path(tmp) / "raw.svg"
        tmp_svg.write_text(raw_svg, encoding="utf-8")

        subprocess.run(
            [
                "inkscape",
                str(tmp_svg),
                "--export-text-to-path",
                "--export-plain-svg",
                f"--export-filename={svg_out}",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    # Normalizar atributos width/height/viewBox en mm en el SVG final sin <text> ni <image>
    ET.register_namespace("", "http://www.w3.org/2000/svg")
    tree = ET.parse(svg_out)
    root = tree.getroot()
    root.attrib["width"] = f"{width_mm:.2f}mm"
    root.attrib["height"] = f"{height_mm:.2f}mm"
    root.attrib["viewBox"] = f"0 0 {width_mm:.2f} {height_mm:.2f}"
    tree.write(svg_out, encoding="utf-8", xml_declaration=True)

    px_w = mm_to_px(width_mm)
    px_h = mm_to_px(height_mm)
    subprocess.run(
        [
            "inkscape",
            str(svg_out),
            "--export-type=png",
            f"--export-filename={png_out}",
            f"--export-width={px_w}",
            f"--export-height={px_h}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    im = Image.open(png_out).convert("RGBA")
    im.save(png_out, dpi=(DPI, DPI))


def build_copa_egresado_agustin() -> Path:
    """A. Copa 'Egresado 2026 Agustín' — 45.0 x 85.0 mm (4.5 x 8.5 cm)."""
    w_mm, h_mm = 45.0, 85.0
    raw_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm:.2f}mm" height="{h_mm:.2f}mm" viewBox="0 0 {w_mm:.2f} {h_mm:.2f}">
{gold_defs()}
  <g id="birrete">
    <!-- Rombo superior del birrete -->
    <polygon points="22.50,2.20 39.20,9.50 22.50,16.80 5.80,9.50" fill="{INK_BLACK}"/>
    <!-- Casquete inferior curvo -->
    <path d="M 12.80,13.60 L 22.50,17.90 L 32.20,13.60 L 32.60,21.00 Q 22.50,24.80 12.40,21.00 Z" fill="{INK_BLACK}"/>
    <!-- Cordón y borla dorada cayendo a la derecha -->
    <circle cx="22.50" cy="9.20" r="0.85" fill="url(#goldGrad)"/>
    <path d="M 22.50,9.20 L 33.40,12.20 L 33.40,21.20" fill="none" stroke="url(#goldGrad)" stroke-width="1.05" stroke-linecap="round" stroke-linejoin="round"/>
    <ellipse cx="33.40" cy="21.40" rx="1.25" ry="0.95" fill="url(#goldGrad)"/>
    <path d="M 32.40,21.80 L 34.40,21.80 L 35.30,26.80 Q 33.40,27.80 31.50,26.80 Z" fill="url(#goldGrad)"/>
    <!-- Destellos dorados laterales (2 izquierda, 2 derecha) -->
    <path d="M 5.60,15.00 L 9.80,17.40" stroke="url(#goldGrad)" stroke-width="1.10" stroke-linecap="round"/>
    <path d="M 4.40,19.80 L 9.20,20.30" stroke="url(#goldGrad)" stroke-width="1.10" stroke-linecap="round"/>
    <path d="M 39.40,15.00 L 36.00,17.40" stroke="url(#goldGrad)" stroke-width="1.10" stroke-linecap="round"/>
    <path d="M 40.60,19.80 L 36.20,20.30" stroke="url(#goldGrad)" stroke-width="1.10" stroke-linecap="round"/>
  </g>

  <g id="texto-egresado-agustin" fill="{INK_BLACK}" text-anchor="middle">
    <text x="22.50" y="37.50" font-family="Pacifico" font-size="10.20">Egresado</text>
    <text x="22.50" y="51.20" font-family="Lobster" font-size="12.20">2026</text>
    <text x="22.50" y="72.80" font-family="Pacifico" font-size="10.60">Agustín</text>
  </g>

  <g id="trazos-dorados">
    <!-- Trazo ondulado dorado debajo de 2026 -->
    <path d="M 8.20,56.10 C 14.50,54.40 19.50,55.50 24.50,55.90 C 29.80,56.30 34.00,55.10 37.30,54.30 C 37.80,54.18 38.05,54.95 37.45,55.20 C 34.00,56.55 29.50,57.55 24.30,57.15 C 19.30,56.75 14.20,55.85 8.55,57.15 C 7.85,57.30 7.65,56.25 8.20,56.10 Z" fill="url(#goldHoriz)"/>
    <!-- Trazo curvo dorado debajo de Agustín -->
    <path d="M 15.60,81.40 C 21.80,78.10 29.20,76.60 36.20,76.85 C 36.80,76.88 36.85,77.75 36.20,77.85 C 29.60,78.00 22.80,79.60 16.35,82.55 C 15.65,82.85 15.05,81.70 15.60,81.40 Z" fill="url(#goldHoriz)"/>
  </g>
</svg>
"""
    svg_out = SVG_DIR / "copa-egresado-2026-agustin.svg"
    png_out = PNG_DIR / "copa-egresado-2026-agustin-4.5x8.5cm-300dpi.png"
    convert_to_pure_svg_and_export_png(raw_svg, svg_out, png_out, w_mm, h_mm)
    print(f"OK Copa Agustín: {png_out.name} ({w_mm/10:.1f} x {h_mm/10:.1f} cm @ 300 DPI)")
    return png_out


def build_copa_egresado_doble_linea(slug: str, first_name: str, last_name: str) -> Path:
    """A2. Copa 'Egresado 2026 <Nombre> <Apellido>' — 45.0 x 85.0 mm (4.5 x 8.5 cm)."""
    w_mm, h_mm = 45.0, 85.0
    fs_first = fit_font_size(first_name, PACIFICO_TTF, base_size_mm=9.4, max_width_mm=39.5)
    fs_last = fit_font_size(last_name, PACIFICO_TTF, base_size_mm=9.2, max_width_mm=39.5)
    raw_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm:.2f}mm" height="{h_mm:.2f}mm" viewBox="0 0 {w_mm:.2f} {h_mm:.2f}">
{gold_defs()}
  <g id="birrete">
    <polygon points="22.50,2.20 39.20,9.50 22.50,16.80 5.80,9.50" fill="{INK_BLACK}"/>
    <path d="M 12.80,13.60 L 22.50,17.90 L 32.20,13.60 L 32.60,21.00 Q 22.50,24.80 12.40,21.00 Z" fill="{INK_BLACK}"/>
    <circle cx="22.50" cy="9.20" r="0.85" fill="url(#goldGrad)"/>
    <path d="M 22.50,9.20 L 33.40,12.20 L 33.40,21.20" fill="none" stroke="url(#goldGrad)" stroke-width="1.05" stroke-linecap="round" stroke-linejoin="round"/>
    <ellipse cx="33.40" cy="21.40" rx="1.25" ry="0.95" fill="url(#goldGrad)"/>
    <path d="M 32.40,21.80 L 34.40,21.80 L 35.30,26.80 Q 33.40,27.80 31.50,26.80 Z" fill="url(#goldGrad)"/>
    <path d="M 5.60,15.00 L 9.80,17.40" stroke="url(#goldGrad)" stroke-width="1.10" stroke-linecap="round"/>
    <path d="M 4.40,19.80 L 9.20,20.30" stroke="url(#goldGrad)" stroke-width="1.10" stroke-linecap="round"/>
    <path d="M 39.40,15.00 L 36.00,17.40" stroke="url(#goldGrad)" stroke-width="1.10" stroke-linecap="round"/>
    <path d="M 40.60,19.80 L 36.20,20.30" stroke="url(#goldGrad)" stroke-width="1.10" stroke-linecap="round"/>
  </g>

  <g id="texto-egresado-{slug}" fill="{INK_BLACK}" text-anchor="middle">
    <text x="22.50" y="36.00" font-family="Pacifico" font-size="10.00">Egresado</text>
    <text x="22.50" y="48.80" font-family="Lobster" font-size="11.80">2026</text>
    <text x="22.50" y="64.50" font-family="Pacifico" font-size="{fs_first:.2f}">{first_name}</text>
    <text x="22.50" y="74.20" font-family="Pacifico" font-size="{fs_last:.2f}">{last_name}</text>
  </g>

  <g id="trazos-dorados">
    <path d="M 8.20,53.20 C 14.50,51.50 19.50,52.60 24.50,53.00 C 29.80,53.40 34.00,52.20 37.30,51.40 C 37.80,51.28 38.05,52.05 37.45,52.30 C 34.00,53.65 29.50,54.65 24.30,54.25 C 19.30,53.85 14.20,52.95 8.55,54.25 C 7.85,54.40 7.65,53.35 8.20,53.20 Z" fill="url(#goldHoriz)"/>
    <path d="M 15.60,83.20 C 21.80,80.60 29.20,79.40 36.20,79.65 C 36.80,79.68 36.85,80.50 36.20,80.60 C 29.60,80.75 22.80,82.00 16.35,84.30 C 15.65,84.60 15.05,83.50 15.60,83.20 Z" fill="url(#goldHoriz)"/>
  </g>
</svg>
"""
    svg_out = SVG_DIR / f"copa-egresado-2026-{slug}.svg"
    png_out = PNG_DIR / f"copa-egresado-2026-{slug}-4.5x8.5cm-300dpi.png"
    convert_to_pure_svg_and_export_png(raw_svg, svg_out, png_out, w_mm, h_mm)
    print(f"OK Copa {first_name} {last_name}: {png_out.name} ({w_mm/10:.1f} x {h_mm/10:.1f} cm @ 300 DPI)")
    return png_out


def heart_path_mm(cx: float, cy: float, size: float) -> str:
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


def build_copas_frase_dividida() -> tuple[Path, Path]:
    """D. Par de copas con frase dividida: 'Mi lugar favorito' / 'siempre será a tu lado.' — 52.0 x 60.0 mm c/u."""
    w_mm, h_mm = 52.0, 60.0
    cx = w_mm / 2.0
    specs = [
        ("copa-frase-mi-lugar-favorito", "Mi lugar", 9.6, "favorito", 11.4),
        ("copa-frase-siempre-sera-a-tu-lado", "siempre será", 8.6, "a tu lado.", 10.6),
    ]
    outs = []
    for slug, line1, b1, line2, b2 in specs:
        fs1 = fit_font_size(line1, PACIFICO_TTF, base_size_mm=b1, max_width_mm=46.0)
        fs2 = fit_font_size(line2, PACIFICO_TTF, base_size_mm=b2, max_width_mm=46.0)
        raw_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm:.2f}mm" height="{h_mm:.2f}mm" viewBox="0 0 {w_mm:.2f} {h_mm:.2f}">
{gold_defs()}
  <g id="adornos-superiores">
    <polygon points="{star_points(cx - 17.5, 9.5, 1.45, 0.54, n=6)}" fill="url(#goldGrad)"/>
    <circle cx="{cx + 17.0:.2f}" cy="10.2" r="0.65" fill="url(#goldGrad)"/>
  </g>
  <g id="texto-frase" fill="{INK_BLACK}" text-anchor="middle">
    <text x="{cx:.2f}" y="23.50" font-family="Pacifico" font-size="{fs1:.2f}">{line1}</text>
    <text x="{cx:.2f}" y="38.50" font-family="Pacifico" font-size="{fs2:.2f}">{line2}</text>
  </g>
  <g id="trazos-inferiores">
    <path d="M 8.50,48.50 C 14.50,47.60 19.00,48.20 22.50,48.50" fill="none" stroke="url(#goldHoriz)" stroke-width="0.95" stroke-linecap="round"/>
    <path d="M 43.50,48.50 C 37.50,47.60 33.00,48.20 29.50,48.50" fill="none" stroke="url(#goldHoriz)" stroke-width="0.95" stroke-linecap="round"/>
    <path d="{heart_path_mm(cx, 48.50, 3.3)}" fill="url(#goldGrad)"/>
  </g>
</svg>
"""
        svg_out = SVG_DIR / f"{slug}.svg"
        png_out = PNG_DIR / f"{slug}-5.2x6.0cm-300dpi.png"
        convert_to_pure_svg_and_export_png(raw_svg, svg_out, png_out, w_mm, h_mm)
        print(f"OK Copa Frase: {png_out.name} ({w_mm/10:.1f} x {h_mm/10:.1f} cm @ 300 DPI)")
        outs.append(png_out)
    return outs[0], outs[1]


def build_copas_frases_nuevas_brindis() -> list[Path]:
    """D2. 3 pares nuevos de copas con frases divididas de brindis (6 diseños, 55.0 x 62.0 mm c/u)."""
    w_mm, h_mm = 55.0, 62.0
    cx = w_mm / 2.0
    # (slug, [(texto, fuente, ttf_path, base_size_mm, y_mm), ...])
    specs = [
        (
            "copa-frase-01-mesa-afecto",
            [
                ("Que la mesa", "Signika", SIGNIKA_BOLD_TTF, 7.2, 19.0),
                ("esté llena de", "Signika", SIGNIKA_BOLD_TTF, 7.2, 28.5),
                ("afecto", "Pacifico", PACIFICO_TTF, 11.8, 43.0),
            ],
            53.0,
        ),
        (
            "copa-frase-02-copa-esperanza",
            [
                ("y la copa", "Signika", SIGNIKA_BOLD_TTF, 7.2, 19.0),
                ("llena de", "Signika", SIGNIKA_BOLD_TTF, 7.2, 28.5),
                ("esperanza.", "Pacifico", PACIFICO_TTF, 11.8, 43.0),
            ],
            53.0,
        ),
        (
            "copa-frase-03-brindemos-vivimos",
            [
                ("Brindemos por", "Signika", SIGNIKA_BOLD_TTF, 7.2, 19.0),
                ("lo que ya", "Signika", SIGNIKA_BOLD_TTF, 7.2, 28.5),
                ("vivimos", "Pacifico", PACIFICO_TTF, 11.8, 43.0),
            ],
            53.0,
        ),
        (
            "copa-frase-04-todo-lo-lindo",
            [
                ("y por todo lo", "Signika", SIGNIKA_BOLD_TTF, 7.2, 19.0),
                ("lindo que", "Signika", SIGNIKA_BOLD_TTF, 7.2, 28.5),
                ("viene.", "Pacifico", PACIFICO_TTF, 11.8, 43.0),
            ],
            53.0,
        ),
        (
            "copa-frase-05-instantes-simples",
            [
                ("A los instantes", "Signika", SIGNIKA_BOLD_TTF, 7.4, 24.5),
                ("simples", "Pacifico", PACIFICO_TTF, 11.8, 40.5),
            ],
            52.5,
        ),
        (
            "copa-frase-06-vuelven-inolvidables",
            [
                ("que se vuelven", "Signika", SIGNIKA_BOLD_TTF, 7.4, 24.5),
                ("inolvidables.", "Pacifico", PACIFICO_TTF, 11.8, 40.5),
            ],
            52.5,
        ),
    ]

    outs: list[Path] = []
    for slug, lines, y_bot in specs:
        text_nodes = []
        for txt, family, ttf_path, base_sz, y_pos in lines:
            fs = fit_font_size(txt, ttf_path, base_size_mm=base_sz, max_width_mm=48.5)
            weight_attr = ' font-weight="bold"' if family == "Signika" else ""
            text_nodes.append(
                f'    <text x="{cx:.2f}" y="{y_pos:.2f}" font-family="{family}"{weight_attr} font-size="{fs:.2f}">{txt}</text>'
            )
        text_block = "\n".join(text_nodes)
        top_y = 8.5 if len(lines) == 3 else 9.5
        raw_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm:.2f}mm" height="{h_mm:.2f}mm" viewBox="0 0 {w_mm:.2f} {h_mm:.2f}">
{gold_defs()}
  <g id="adornos-superiores">
    <polygon points="{star_points(cx - 17.5, top_y, 1.40, 0.52, n=6)}" fill="url(#goldGrad)"/>
    <circle cx="{cx + 17.5:.2f}" cy="{top_y + 0.7:.2f}" r="0.62" fill="url(#goldGrad)"/>
  </g>
  <g id="texto-frase" fill="{INK_BLACK}" text-anchor="middle">
{text_block}
  </g>
  <g id="trazos-inferiores">
    <path d="M 9.00,{y_bot:.2f} C 15.00,{y_bot - 0.9:.2f} 19.50,{y_bot - 0.3:.2f} 23.00,{y_bot:.2f}" fill="none" stroke="url(#goldHoriz)" stroke-width="0.95" stroke-linecap="round"/>
    <path d="M 46.00,{y_bot:.2f} C 40.00,{y_bot - 0.9:.2f} 35.50,{y_bot - 0.3:.2f} 32.00,{y_bot:.2f}" fill="none" stroke="url(#goldHoriz)" stroke-width="0.95" stroke-linecap="round"/>
    <path d="{heart_path_mm(cx, y_bot, 3.3)}" fill="url(#goldGrad)"/>
  </g>
</svg>
"""
        svg_out = SVG_DIR / f"{slug}.svg"
        png_out = PNG_DIR / f"{slug}-5.5x6.2cm-300dpi.png"
        convert_to_pure_svg_and_export_png(raw_svg, svg_out, png_out, w_mm, h_mm)
        print(f"OK Copa Frase Brindis: {png_out.name} ({w_mm/10:.1f} x {h_mm/10:.1f} cm @ 300 DPI)")
        outs.append(png_out)
    return outs


def build_frases_chicas() -> tuple[Path, Path]:
    """E. Frases sueltas chiquitas para acompañar las fotos en copas ('Los amo' y 'Te amo') — 30.0 x 11.0 mm."""
    w_mm, h_mm = 30.0, 11.0
    outs = []
    for slug, txt in [("frase-chica-los-amo", "Los amo"), ("frase-chica-te-amo", "Te amo")]:
        fs = fit_font_size(txt, PACIFICO_TTF, base_size_mm=7.0, max_width_mm=27.0)
        raw_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm:.2f}mm" height="{h_mm:.2f}mm" viewBox="0 0 {w_mm:.2f} {h_mm:.2f}">
  <g id="frase-suelta" fill="{INK_BLACK}" text-anchor="middle">
    <text x="{w_mm / 2.0:.2f}" y="8.20" font-family="Pacifico" font-size="{fs:.2f}">{txt}</text>
  </g>
</svg>
"""
        svg_out = SVG_DIR / f"{slug}.svg"
        png_out = PNG_DIR / f"{slug}-3.0x1.1cm-300dpi.png"
        convert_to_pure_svg_and_export_png(raw_svg, svg_out, png_out, w_mm, h_mm)
        print(f"OK Frase Chica: {png_out.name} ({w_mm/10:.1f} x {h_mm/10:.1f} cm @ 300 DPI)")
        outs.append(png_out)
    return outs[0], outs[1]


def build_copas_65mm_juegos() -> tuple[Path, Path, Path, Path]:
    """F. 4 diseños 6.5 x 6.5 cm (65.0 x 65.0 mm) para 2 juegos dobles de copas (8 piezas totales)."""
    base_mm = 80.0
    target_mm = 65.0
    scale_factor = target_mm / base_mm  # 0.8125
    cx = base_mm / 2.0

    # Juego 1: "LA magia DE conectar" + "Y LA suerte DE coincidir"
    pair1 = [
        ("copa-6.5cm-magia-conectar", "LA", "magia", "DE", "conectar"),
        ("copa-6.5cm-suerte-coincidir", "Y LA", "suerte", "DE", "coincidir"),
    ]
    outs: list[Path] = []
    for slug, t1, s1, t2, s2 in pair1:
        fs_s1 = fit_font_size(s1, PACIFICO_TTF, base_size_mm=18.0, max_width_mm=72.0)
        fs_s2 = fit_font_size(s2, PACIFICO_TTF, base_size_mm=16.0, max_width_mm=73.0)
        raw_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{target_mm:.2f}mm" height="{target_mm:.2f}mm" viewBox="0 0 {target_mm:.2f} {target_mm:.2f}">
  <g transform="scale({scale_factor:.4f})">
    <g id="texto-{slug}" fill="{INK_BLACK}" text-anchor="middle">
      <text x="{cx:.2f}" y="15.00" font-family="Signika" font-weight="bold" font-size="10.50" letter-spacing="0.4">{t1}</text>
      <text x="{cx:.2f}" y="32.50" font-family="Pacifico" font-size="{fs_s1:.2f}">{s1}</text>
      <text x="{cx:.2f}" y="51.50" font-family="Signika" font-weight="bold" font-size="9.50" letter-spacing="0.4">{t2}</text>
      <text x="{cx:.2f}" y="68.50" font-family="Pacifico" font-size="{fs_s2:.2f}">{s2}</text>
    </g>
  </g>
</svg>
"""
        svg_out = SVG_DIR / f"{slug}.svg"
        png_out = PNG_DIR / f"{slug}-6.5x6.5cm-300dpi.png"
        convert_to_pure_svg_and_export_png(raw_svg, svg_out, png_out, target_mm, target_mm)
        print(f"OK Copa 6.5cm: {png_out.name} ({target_mm/10:.1f} x {target_mm/10:.1f} cm @ 300 DPI)")
        outs.append(png_out)

    # Juego 2A: "por las aventuras que nos esperan" + corazón delineado + trazo curvo + avión sólido
    fs_av = fit_font_size("aventuras", PACIFICO_TTF, base_size_mm=14.5, max_width_mm=73.0)
    fs_esp = fit_font_size("esperan", PACIFICO_TTF, base_size_mm=14.5, max_width_mm=73.0)
    icon_aventuras = f"""  <g id="icono-corazon-avion">
    <!-- Corazón delineado izquierdo -->
    <path d="M 27.60,72.20 C 26.80,71.40 22.00,67.80 22.00,64.80 C 22.00,62.90 23.60,61.60 25.30,61.60 C 26.50,61.60 27.30,62.30 27.60,63.00 C 27.90,62.30 28.70,61.60 29.90,61.60 C 31.60,61.60 33.20,62.90 33.20,64.80 C 33.20,67.80 28.40,71.40 27.60,72.20 Z"
          fill="none" stroke="{INK_BLACK}" stroke-width="1.25" stroke-linejoin="round" stroke-linecap="round"/>
    <!-- Trazo curvo enlazando corazón con avión -->
    <path d="M 28.20,72.40 C 34.50,76.00 42.50,75.00 49.00,68.80"
          fill="none" stroke="{INK_BLACK}" stroke-width="1.20" stroke-linecap="round"/>
    <!-- Avioncito sólido volando en diagonal arriba-derecha -->
    <g transform="translate(53.20, 65.20) rotate(-32)">
      <path d="M -5.20,-0.80 L 4.80,-0.80 C 5.80,-0.80 6.40,-0.35 6.40,0.00 C 6.40,0.35 5.80,0.80 4.80,0.80 L -5.20,0.80 L -6.40,2.80 L -7.40,2.80 L -6.40,0.60 L -6.40,-0.60 L -7.40,-2.80 L -6.40,-2.80 Z" fill="{INK_BLACK}"/>
      <path d="M -1.20,-0.60 L 1.60,-5.80 L 0.20,-5.80 L -2.90,-0.60 Z" fill="{INK_BLACK}"/>
      <path d="M -1.20,0.60 L 1.60,5.80 L 0.20,5.80 L -2.90,0.60 Z" fill="{INK_BLACK}"/>
    </g>
  </g>"""

    raw_av_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{target_mm:.2f}mm" height="{target_mm:.2f}mm" viewBox="0 0 {target_mm:.2f} {target_mm:.2f}">
  <g transform="scale({scale_factor:.4f})">
    <g id="texto-aventuras" fill="{INK_BLACK}" text-anchor="middle">
      <text x="{cx:.2f}" y="13.00" font-family="Signika" font-weight="bold" font-size="8.80">por las</text>
      <text x="{cx:.2f}" y="27.20" font-family="Pacifico" font-size="{fs_av:.2f}">aventuras</text>
      <text x="{cx:.2f}" y="39.80" font-family="Signika" font-weight="bold" font-size="8.20">que nos</text>
      <text x="{cx:.2f}" y="53.00" font-family="Pacifico" font-size="{fs_esp:.2f}">esperan</text>
    </g>
{icon_aventuras}
  </g>
</svg>
"""
    svg_av = SVG_DIR / "copa-6.5cm-aventuras-esperan.svg"
    png_av = PNG_DIR / "copa-6.5cm-aventuras-esperan-6.5x6.5cm-300dpi.png"
    convert_to_pure_svg_and_export_png(raw_av_svg, svg_av, png_av, target_mm, target_mm)
    print(f"OK Copa 6.5cm: {png_av.name} ({target_mm/10:.1f} x {target_mm/10:.1f} cm @ 300 DPI)")
    outs.append(png_av)

    # Juego 2B: "y los brindis que nos quedan" + dos copas inclinadas chocando + rayitas de brindis
    fs_br = fit_font_size("brindis", PACIFICO_TTF, base_size_mm=15.0, max_width_mm=73.0)
    fs_qu = fit_font_size("quedan", PACIFICO_TTF, base_size_mm=14.5, max_width_mm=73.0)
    icon_brindis = f"""  <g id="icono-copas-brindando">
    <!-- Copa izquierda inclinada -->
    <g transform="translate(34.80, 67.60) rotate(22)">
      <path d="M -3.40,-5.40 L 3.40,-5.40 C 3.40,-0.40 2.10,1.40 0.00,1.40 C -2.10,1.40 -3.40,-0.40 -3.40,-5.40 Z"
            fill="none" stroke="{INK_BLACK}" stroke-width="1.05" stroke-linejoin="round"/>
      <path d="M -2.70,-2.30 Q 0.00,-1.40 2.70,-2.30 C 2.40,0.00 1.30,1.10 0.00,1.10 C -1.30,1.10 -2.40,0.00 -2.70,-2.30 Z"
            fill="{INK_BLACK}"/>
      <line x1="0.00" y1="1.40" x2="0.00" y2="8.20" stroke="{INK_BLACK}" stroke-width="1.05" stroke-linecap="round"/>
      <line x1="-2.90" y1="8.20" x2="2.90" y2="8.20" stroke="{INK_BLACK}" stroke-width="1.15" stroke-linecap="round"/>
    </g>
    <!-- Copa derecha inclinada -->
    <g transform="translate(45.20, 67.60) rotate(-22)">
      <path d="M -3.40,-5.40 L 3.40,-5.40 C 3.40,-0.40 2.10,1.40 0.00,1.40 C -2.10,1.40 -3.40,-0.40 -3.40,-5.40 Z"
            fill="none" stroke="{INK_BLACK}" stroke-width="1.05" stroke-linejoin="round"/>
      <path d="M -2.70,-2.30 Q 0.00,-1.40 2.70,-2.30 C 2.40,0.00 1.30,1.10 0.00,1.10 C -1.30,1.10 -2.40,0.00 -2.70,-2.30 Z"
            fill="{INK_BLACK}"/>
      <line x1="0.00" y1="1.40" x2="0.00" y2="8.20" stroke="{INK_BLACK}" stroke-width="1.05" stroke-linecap="round"/>
      <line x1="-2.90" y1="8.20" x2="2.90" y2="8.20" stroke="{INK_BLACK}" stroke-width="1.15" stroke-linecap="round"/>
    </g>
    <!-- Rayitas de brindis sobre el choque -->
    <line x1="40.00" y1="58.60" x2="40.00" y2="61.00" stroke="{INK_BLACK}" stroke-width="0.95" stroke-linecap="round"/>
    <line x1="36.50" y1="59.40" x2="37.80" y2="61.50" stroke="{INK_BLACK}" stroke-width="0.95" stroke-linecap="round"/>
    <line x1="43.50" y1="59.40" x2="42.20" y2="61.50" stroke="{INK_BLACK}" stroke-width="0.95" stroke-linecap="round"/>
    <line x1="33.80" y1="61.30" x2="35.60" y2="62.50" stroke="{INK_BLACK}" stroke-width="0.90" stroke-linecap="round"/>
    <line x1="46.20" y1="61.30" x2="44.40" y2="62.50" stroke="{INK_BLACK}" stroke-width="0.90" stroke-linecap="round"/>
  </g>"""

    raw_br_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{target_mm:.2f}mm" height="{target_mm:.2f}mm" viewBox="0 0 {target_mm:.2f} {target_mm:.2f}">
  <g transform="scale({scale_factor:.4f})">
    <g id="texto-brindis" fill="{INK_BLACK}" text-anchor="middle">
      <text x="{cx:.2f}" y="13.00" font-family="Signika" font-weight="bold" font-size="8.80">y los</text>
      <text x="{cx:.2f}" y="27.20" font-family="Pacifico" font-size="{fs_br:.2f}">brindis</text>
      <text x="{cx:.2f}" y="39.80" font-family="Signika" font-weight="bold" font-size="8.20">que nos</text>
      <text x="{cx:.2f}" y="53.00" font-family="Pacifico" font-size="{fs_qu:.2f}">quedan</text>
    </g>
{icon_brindis}
  </g>
</svg>
"""
    svg_br = SVG_DIR / "copa-6.5cm-brindis-quedan.svg"
    png_br = PNG_DIR / "copa-6.5cm-brindis-quedan-6.5x6.5cm-300dpi.png"
    convert_to_pure_svg_and_export_png(raw_br_svg, svg_br, png_br, target_mm, target_mm)
    print(f"OK Copa 6.5cm: {png_br.name} ({target_mm/10:.1f} x {target_mm/10:.1f} cm @ 300 DPI)")
    outs.append(png_br)

    return outs[0], outs[1], outs[2], outs[3]


def build_frasco_egresado_agustin() -> Path:
    """B. Frasco / Caramelera 'Egresado Agustín 2026' — 72.0 x 68.0 mm (7.2 x 6.8 cm, sin tapa/birrete físico)."""
    w_mm, h_mm = 72.0, 68.0
    # Estrellas superiores (flanqueando 'Egresado')
    stars_top = [
        # Izquierda: 1 negra mediana + 2 doradas chicas
        f'<polygon points="{star_points(11.0, 12.0, 3.0, 1.25)}" fill="{INK_BLACK}"/>',
        f'<polygon points="{star_points(15.2, 6.2, 1.75, 0.72)}" fill="url(#goldGrad)"/>',
        f'<polygon points="{star_points(8.6, 19.2, 2.05, 0.85)}" fill="url(#goldGrad)"/>',
        # Derecha: 1 negra mediana + 2 doradas chicas
        f'<polygon points="{star_points(61.0, 12.0, 3.0, 1.25)}" fill="{INK_BLACK}"/>',
        f'<polygon points="{star_points(56.8, 6.2, 1.75, 0.72)}" fill="url(#goldGrad)"/>',
        f'<polygon points="{star_points(63.4, 19.2, 2.05, 0.85)}" fill="url(#goldGrad)"/>',
    ]
    # Estrellas inferiores (flanqueando '2026' + arco inferior de 3 estrellas)
    stars_bot = [
        f'<polygon points="{star_points(14.5, 55.2, 3.1, 1.28)}" fill="{INK_BLACK}"/>',
        f'<polygon points="{star_points(57.5, 55.2, 3.1, 1.28)}" fill="url(#goldGrad)"/>',
        f'<polygon points="{star_points(24.5, 62.8, 2.10, 0.86)}" fill="url(#goldGrad)"/>',
        f'<polygon points="{star_points(36.0, 64.2, 2.90, 1.20)}" fill="{INK_BLACK}"/>',
        f'<polygon points="{star_points(47.5, 62.8, 2.10, 0.86)}" fill="url(#goldGrad)"/>',
    ]

    raw_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm:.2f}mm" height="{h_mm:.2f}mm" viewBox="0 0 {w_mm:.2f} {h_mm:.2f}">
{gold_defs()}
  <defs>
    <!-- Ruta curva para texto 'Agustín' bien contenido dentro del estandarte -->
    <path id="bannerTextArc" d="M 11.50,38.40 Q 36.00,32.40 60.50,38.40"/>
  </defs>

  <g id="texto-superior" fill="{INK_BLACK}" text-anchor="middle">
    <text x="36.00" y="16.20" font-family="Pacifico" font-size="10.80">Egresado</text>
  </g>

  <g id="estrellas-superiores">
    {chr(10).join("    " + s for s in stars_top)}
  </g>

  <g id="estandarte-dorado">
    <!-- Cola izquierda trasera y punta cola de golondrina -->
    <path d="M 10.80,34.40 L 2.00,32.20 L 5.60,37.90 L 2.00,43.80 L 14.00,45.60 Z"
          fill="url(#goldHoriz)" stroke="{INK_BLACK}" stroke-width="0.60" stroke-linejoin="round"/>
    <polygon points="10.60,42.70 14.00,45.60 13.60,41.80" fill="url(#goldDark)" stroke="{INK_BLACK}" stroke-width="0.55" stroke-linejoin="round"/>

    <!-- Cola derecha trasera y punta cola de golondrina -->
    <path d="M 61.20,34.40 L 70.00,32.20 L 66.40,37.90 L 70.00,43.80 L 58.00,45.60 Z"
          fill="url(#goldHoriz)" stroke="{INK_BLACK}" stroke-width="0.60" stroke-linejoin="round"/>
    <polygon points="61.40,42.70 58.00,45.60 58.40,41.80" fill="url(#goldDark)" stroke="{INK_BLACK}" stroke-width="0.55" stroke-linejoin="round"/>

    <!-- Cuerpo frontal arqueado del estandarte (más alto para alojar ascendentes y descendente de 'g') -->
    <path d="M 9.80,27.50 Q 36.00,21.20 62.20,27.50 L 62.20,42.90 Q 36.00,36.60 9.80,42.90 Z"
          fill="url(#goldHoriz)" stroke="{INK_BLACK}" stroke-width="0.68" stroke-linejoin="round"/>
  </g>

  <g id="texto-estandarte" fill="{INK_BLACK}">
    <text font-family="Pacifico" font-size="9.90" text-anchor="middle">
      <textPath href="#bannerTextArc" startOffset="50%">Agustín</textPath>
    </text>
  </g>

  <g id="texto-2026" fill="{INK_BLACK}" text-anchor="middle">
    <text x="36.00" y="57.40" font-family="Signika" font-weight="bold" font-size="14.20" letter-spacing="0.4">2026</text>
  </g>

  <g id="estrellas-inferiores">
    {chr(10).join("    " + s for s in stars_bot)}
  </g>
</svg>
"""
    svg_out = SVG_DIR / "frasco-egresado-agustin-2026.svg"
    png_out = PNG_DIR / "frasco-egresado-agustin-2026-7.2x6.8cm-300dpi.png"
    convert_to_pure_svg_and_export_png(raw_svg, svg_out, png_out, w_mm, h_mm)
    print(f"OK Frasco Agustín: {png_out.name} ({w_mm/10:.1f} x {h_mm/10:.1f} cm @ 300 DPI)")
    return png_out


def build_copa_promo_2026(slug: str, first_name: str, last_name: str) -> Path:
    """C. Copas 'Promo 2026' (estilo Nahiara Fernández) — 45.0 x 85.0 mm (4.5 x 8.5 cm)."""
    w_mm, h_mm = 45.0, 85.0
    # Ajustar tamaño de fuente dinámicamente para evitar recorte o choque con copos laterales
    fs_first = fit_font_size(first_name, PACIFICO_TTF, base_size_mm=9.4, max_width_mm=37.0)
    fs_last = fit_font_size(last_name, PACIFICO_TTF, base_size_mm=9.4, max_width_mm=40.5)
    # Uniformar ligeramente si hay mucha diferencia, manteniendo legibilidad
    fs_promo = 9.0

    # Copos de nieve dorados (posicionados en zonas periféricas libres)
    snowflakes = "\n".join([
        # Copo grande arriba-izquierda (encima/izq del primer nombre)
        snowflake_group(6.2, 7.6, radius=4.1, stroke_w=0.38),
        # Copo grande centro-derecha (aire vertical entre apellido y Promo)
        snowflake_group(37.6, 45.2, radius=4.3, stroke_w=0.38),
        # Copo mediano abajo-izquierda (junto a 2026, con amplio aire)
        snowflake_group(6.4, 67.2, radius=2.3, stroke_w=0.35),
        # Copo mediano abajo-derecha (debajo-der de 2026)
        snowflake_group(37.8, 78.2, radius=2.5, stroke_w=0.35),
    ])

    # Estrellitas de 4/6 puntas y puntitos dorados en zona periférica segura
    sparkles = "\n".join([
        f'<polygon points="{star_points(12.2, 5.2, 1.15, 0.42, n=6)}" fill="url(#goldGrad)"/>',
        f'<circle cx="15.0" cy="7.2" r="0.58" fill="url(#goldGrad)"/>',
        f'<polygon points="{star_points(38.8, 12.2, 1.35, 0.50, n=6)}" fill="url(#goldGrad)"/>',
        f'<circle cx="40.6" cy="15.5" r="0.55" fill="url(#goldGrad)"/>',
        f'<polygon points="{star_points(5.8, 42.6, 1.10, 0.40, n=6)}" fill="url(#goldGrad)"/>',
        f'<circle cx="9.8" cy="45.0" r="0.60" fill="url(#goldGrad)"/>',
        f'<polygon points="{star_points(10.8, 52.0, 1.15, 0.42, n=6)}" fill="url(#goldGrad)"/>',
        f'<circle cx="38.2" cy="55.2" r="0.65" fill="url(#goldGrad)"/>',
        f'<polygon points="{star_points(36.8, 60.8, 1.05, 0.38, n=6)}" fill="url(#goldGrad)"/>',
        f'<circle cx="5.2" cy="59.0" r="0.58" fill="url(#goldGrad)"/>',
        f'<polygon points="{star_points(12.2, 80.2, 1.05, 0.38, n=6)}" fill="url(#goldGrad)"/>',
        f'<circle cx="31.8" cy="79.8" r="0.60" fill="url(#goldGrad)"/>',
    ])

    raw_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm:.2f}mm" height="{h_mm:.2f}mm" viewBox="0 0 {w_mm:.2f} {h_mm:.2f}">
{gold_defs()}
  <g id="adornos-dorados">
{snowflakes}
{sparkles}
  </g>

  <g id="texto-promo-2026" fill="{INK_BLACK}" text-anchor="middle">
    <text x="22.80" y="21.50" font-family="Pacifico" font-size="{fs_first:.2f}">{first_name}</text>
    <text x="22.50" y="34.80" font-family="Pacifico" font-size="{fs_last:.2f}">{last_name}</text>
    <text x="22.50" y="59.00" font-family="Pacifico" font-size="{fs_promo:.2f}">Promo</text>
    <text x="22.50" y="72.80" font-family="Signika" font-weight="600" font-size="9.90" letter-spacing="0.4">2026</text>
  </g>
</svg>
"""
    svg_out = SVG_DIR / f"copa-promo-2026-{slug}.svg"
    png_out = PNG_DIR / f"copa-promo-2026-{slug}-4.5x8.5cm-300dpi.png"
    convert_to_pure_svg_and_export_png(raw_svg, svg_out, png_out, w_mm, h_mm)
    print(f"OK Copa Promo ({first_name} {last_name}): {png_out.name} (fs={fs_first}/{fs_last} mm)")
    return png_out


FOTOS_COPA_PNG_DIR = ROOT / "diseño_individuales" / "fotos_copa" / "png-original-300dpi"
FOTOS_COPA_FILES = [
    "foto-orig-01-nene-mama-5.5x6.8cm-300dpi.png",
    "foto-orig-02-chico-argentina-5.5x6.8cm-300dpi.png",
    "foto-orig-03-nena-remera-rosa-5.5x6.8cm-300dpi.png",
    "foto-orig-04-familia-sol-5.5x6.8cm-300dpi.png",
]


def build_uv_sheet_58_units(
    copa_agustin_png: Path,
    frasco_agustin_png: Path,
    promo_pngs: list[Path],
    foto_pngs: list[Path],
    frase_div_1_png: Path,
    frase_div_2_png: Path,
    frases_brindis_pngs: list[Path],
    los_amo_png: Path,
    te_amo_png: Path,
    magia_png: Path,
    suerte_png: Path,
    aventuras_png: Path,
    brindis_png: Path,
) -> Path:
    """G. Plancha DTF UV Parte 1 (50 cm ancho) con las 58 piezas derechas sin rotar."""
    sheet_w_mm = 500.0
    gap_y_mm = 5.0

    copa_ag_im = Image.open(copa_agustin_png).convert("RGBA")
    frasco_im = Image.open(frasco_agustin_png).convert("RGBA")
    promo_ims = [Image.open(p).convert("RGBA") for p in promo_pngs]
    foto_ims = [Image.open(p).convert("RGBA") for p in foto_pngs]
    fdiv1_im = Image.open(frase_div_1_png).convert("RGBA")
    fdiv2_im = Image.open(frase_div_2_png).convert("RGBA")
    brindis_frases_ims = [Image.open(p).convert("RGBA") for p in frases_brindis_pngs]
    los_amo_im = Image.open(los_amo_png).convert("RGBA")
    te_amo_im = Image.open(te_amo_png).convert("RGBA")
    magia_im = Image.open(magia_png).convert("RGBA")
    suerte_im = Image.open(suerte_png).convert("RGBA")
    avent_im = Image.open(aventuras_png).convert("RGBA")
    brind_im = Image.open(brindis_png).convert("RGBA")

    # Bloque apilado verticalmente con las 4 frases chiquitas (4 * 11 + 3 * 4 = 56 mm <= 68 mm de Fila 5)
    stack_gap_px = mm_to_px(4.0)
    stack_items = [los_amo_im, los_amo_im, te_amo_im, te_amo_im]
    stack_w = max(im.width for im in stack_items)
    stack_h = sum(im.height for im in stack_items) + (len(stack_items) - 1) * stack_gap_px
    stack_im = Image.new("RGBA", (stack_w, stack_h), (0, 0, 0, 0))
    sy = 0
    stack_offsets = []
    for im in stack_items:
        sx = (stack_w - im.width) // 2
        stack_im.paste(im, (sx, sy), im)
        stack_offsets.append((sx, sy, im.width, im.height))
        sy += im.height + stack_gap_px

    # Composición en 7 filas centradas horizontalmente, todas derechas sin rotar (58 piezas en <= 56 cm)
    rows_spec = [
        # Fila 1 (85 mm): 10x Copa Agustín (493.2 mm <= 500 mm)
        (4.8, [("single", copa_ag_im)] * 10),
        # Fila 2 (85 mm): 2x Agustín + 8x Copas Promo (01..08) (493.2 mm <= 500 mm)
        (4.8, [("single", copa_ag_im)] * 2 + [("single", p) for p in promo_ims[:8]]),
        # Fila 3 (85 mm): 4x Promo (09..12) + 4x Fotos Originales (5.5x6.8) + 1x Magia (6.5x6.5) (497.0 mm <= 500 mm)
        (4.0, [("single", p) for p in promo_ims[8:]] + [("single", f) for f in foto_ims] + [("single", magia_im)]),
        # Fila 4 (68 mm): 7x Copas 6.5x6.5 (Magia, Suerte x2, Aventuras x2, Brindis x2) (494.0 mm <= 500 mm)
        (6.5, [("single", magia_im), ("single", suerte_im), ("single", suerte_im), ("single", avent_im), ("single", avent_im), ("single", brind_im), ("single", brind_im)]),
        # Fila 5 (68 mm): 6x Frasco Agustín + columna 4 frases chiquitas (495.0 mm <= 500 mm)
        (5.5, [("single", frasco_im)] * 6 + [("stack", stack_im)]),
        # Fila 6 (68 mm): 4x Frasco Agustín + 2x Copas frase dividida + 1x Frase nueva 01 (486.0 mm <= 500 mm)
        (6.5, [("single", frasco_im)] * 4 + [("single", fdiv1_im), ("single", fdiv2_im), ("single", brindis_frases_ims[0])]),
        # Fila 7 (62 mm): 5x Frases nuevas restantes (02..06) (315.0 mm <= 500 mm)
        (10.0, [("single", bf) for bf in brindis_frases_ims[1:]]),
    ]

    sheet_w_px = mm_to_px(sheet_w_mm)
    gap_y_px = mm_to_px(gap_y_mm)

    total_h_px = gap_y_px
    row_heights = []
    for _, row in rows_spec:
        rh = max(im.height for _, im in row)
        row_heights.append(rh)
        total_h_px += rh + gap_y_px

    sheet_h_cm = total_h_px * 25.4 / DPI / 10.0
    canvas = Image.new("RGBA", (sheet_w_px, total_h_px), (0, 0, 0, 0))

    placed_boxes = []
    cur_y = gap_y_px
    for (row_gap_x_mm, row), rh in zip(rows_spec, row_heights):
        gap_x_px = mm_to_px(row_gap_x_mm)
        row_w_px = sum(im.width for _, im in row) + (len(row) - 1) * gap_x_px
        assert row_w_px <= sheet_w_px, f"Row width {row_w_px} exceeds {sheet_w_px}"
        cur_x = (sheet_w_px - row_w_px) // 2
        for kind, im in row:
            y_offset = cur_y + (rh - im.height) // 2
            assert 0 <= cur_x and cur_x + im.width <= sheet_w_px
            assert 0 <= y_offset and y_offset + im.height <= total_h_px
            canvas.paste(im, (cur_x, y_offset), im)
            if kind == "single":
                placed_boxes.append((cur_x, y_offset, cur_x + im.width, y_offset + im.height))
            else:
                for sx, sy_off, sw, sh in stack_offsets:
                    placed_boxes.append((cur_x + sx, y_offset + sy_off, cur_x + sx + sw, y_offset + sy_off + sh))
            cur_x += im.width + gap_x_px
        cur_y += rh + gap_y_px

    # Verificar estrictamente cero solapamientos entre las 58 piezas
    assert len(placed_boxes) == 58, f"Expected 58 pieces, got {len(placed_boxes)}"
    for i in range(len(placed_boxes)):
        x1, y1, x2, y2 = placed_boxes[i]
        for j in range(i + 1, len(placed_boxes)):
            ox1, oy1, ox2, oy2 = placed_boxes[j]
            assert x2 <= ox1 or ox2 <= x1 or y2 <= oy1 or oy2 <= y1, f"Overlap between {i} and {j}"

    out_sheet = PNG_DIR / f"plancha-uv-parte1-egresados-fotos-frases-58uds-50x{sheet_h_cm:.1f}cm-300dpi.png"
    canvas.save(out_sheet, dpi=(DPI, DPI))
    print(
        f"OK Plancha UV Parte 1 (58 uds): {out_sheet.name} -> {sheet_w_px}x{total_h_px} px "
        f"(50.0 x {sheet_h_cm:.2f} cm @ 300 DPI, {len(placed_boxes)} piezas, 0 solapamientos)"
    )
    return out_sheet


def verify_outputs(frases_brindis_pngs: list[Path], out_sheet: Path):
    """Chequeo técnico obligatorio de XML, cero <text>/<image>, unidades en mm, RGBA, 300 DPI y previews."""
    ns = {"svg": "http://www.w3.org/2000/svg"}
    svgs = sorted(SVG_DIR.glob("*.svg"))
    assert len(svgs) == 28, f"Expected 28 SVGs, got {len(svgs)}"
    for s in svgs:
        tree = ET.parse(s)
        root = tree.getroot()
        assert root.attrib["width"].endswith("mm") and root.attrib["height"].endswith("mm"), s.name
        texts = root.findall(".//svg:text", ns) + root.findall(".//text")
        images = root.findall(".//svg:image", ns) + root.findall(".//image")
        assert len(texts) == 0, f"{s.name} still has <text> nodes!"
        assert len(images) == 0, f"{s.name} still has <image> nodes!"

    pngs = sorted(PNG_DIR.glob("*.png"))
    assert len(pngs) == 29, f"Expected 29 PNGs, got {len(pngs)}"
    for p in pngs:
        im = Image.open(p)
        assert im.mode == "RGBA", f"{p.name} mode is {im.mode}"
        dpi = im.info.get("dpi", (0, 0))
        assert abs(dpi[0] - 300) < 0.5 and abs(dpi[1] - 300) < 0.5, f"{p.name} dpi={dpi}"

    # Previews visuales sobre gris medio #666C75
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    sh_im = Image.open(out_sheet).convert("RGBA")
    sh_bg = Image.new("RGB", sh_im.size, (102, 108, 117))
    sh_bg.paste(sh_im, (0, 0), sh_im)
    sh_bg.thumbnail((1600, 1800))
    sh_bg.save(SCRATCH_DIR / "preview_plancha_uv_parte1_58uds.png")

    # Zoom 3x2 de las 6 frases nuevas
    cards = [Image.open(p).convert("RGBA") for p in frases_brindis_pngs]
    cw, ch = cards[0].size
    pad = 40
    grid = Image.new("RGB", (3 * cw + 4 * pad, 2 * ch + 3 * pad), (102, 108, 117))
    for idx, card in enumerate(cards):
        r, c = divmod(idx, 3)
        grid.paste(card, (pad + c * (cw + pad), pad + r * (ch + pad)), card)
    grid.save(SCRATCH_DIR / "preview_frases_nuevas_brindis_6uds.png")

    print(f"VERIFICACION OK: {len(svgs)} SVGs puros (mm, 0 <text>, 0 <image>) y {len(pngs)} PNGs RGBA 300 DPI.")


if __name__ == "__main__":
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    for old_f in list(SVG_DIR.glob("*.svg")) + list(PNG_DIR.glob("*.png")):
        old_f.unlink()

    foto_paths = [FOTOS_COPA_PNG_DIR / name for name in FOTOS_COPA_FILES]
    for fp in foto_paths:
        assert fp.exists(), f"Missing original cropped photo: {fp}"

    copa_ag = build_copa_egresado_agustin()
    frasco_ag = build_frasco_egresado_agustin()
    promo_list = [build_copa_promo_2026(slug, fn, ln) for slug, fn, ln in PROMO_NAMES]
    fdiv1, fdiv2 = build_copas_frase_dividida()
    frases_brindis = build_copas_frases_nuevas_brindis()
    los_amo, te_amo = build_frases_chicas()
    magia, suerte, avent, brind = build_copas_65mm_juegos()
    out_sheet = build_uv_sheet_58_units(
        copa_ag, frasco_ag, promo_list, foto_paths, fdiv1, fdiv2, frases_brindis, los_amo, te_amo, magia, suerte, avent, brind
    )
    verify_outputs(frases_brindis, out_sheet)
