#!/usr/bin/env python3
"""
Genera el diseño vectorial (SVG en mm) y las exportaciones DTF (PNG RGBA 300 DPI)
para el logo de pecho "SANATORIO FORMOSA".
"""
import os
import subprocess
from PIL import Image

BASE_DIR = "/home/j4ckp0t/Proyectos/diseños-impresion"
SRC_DIR = os.path.join(BASE_DIR, "src")
OUT_DIR = os.path.join(BASE_DIR, "output")
TMP_DIR = os.path.join(BASE_DIR, "scripts", "tmp_sanatorio")

os.makedirs(SRC_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

# Proporción oficial del logo: 340 x 79 (con margen derecho limpio para la A)
BASE_W = 340.0
BASE_H = 79.0

PALETTES = {
    # Para remera oscura / azul francia / marino (fiel a la foto del bolsillo)
    "remera-oscura": {
        "cyan": "#74CEE2",
        "blue": "#3B82D6",
        "text": "#FFFFFF",
    },
    # Colores oficiales (para remera blanca o clara)
    "original": {
        "cyan": "#6EB2C2",
        "blue": "#355B9C",
        "text": "#666666",
    },
}


def make_svg(width_mm: float, palette_name: str) -> str:
    pal = PALETTES[palette_name]
    height_mm = width_mm * (BASE_H / BASE_W)

    # Rectángulos redondeados del isotipo (coordenadas exactas en espacio 334x79)
    blue_rects = [
        (25.0, 4.0, 14.0, 56.0, 1.8),    # Tallo vertical principal
        (25.0, 4.0, 28.5, 14.0, 2.2),    # Brazo superior derecho (forma de F)
        (37.0, 30.5, 25.0, 13.5, 2.2),   # Brazo medio derecho (cruz)
        (55.2, 11.2, 6.2, 6.2, 1.2),     # Cuadrado pequeño superior derecho
        (41.2, 65.2, 4.8, 4.8, 0.9),     # Cuadrado pequeño inferior derecho (arriba)
        (36.0, 72.0, 6.8, 6.8, 1.2),     # Cuadrado pequeño inferior derecho (abajo)
    ]

    cyan_rects = [
        (23.0, 1.0, 16.5, 14.0, 2.4),    # Cuadrado superior sobre el tallo
        (0.0, 30.0, 40.0, 14.0, 2.4),    # Brazo medio izquierdo largo
        (23.0, 59.0, 16.5, 15.0, 2.4),   # Cuadrado inferior sobre el tallo
        (10.0, 11.2, 11.2, 11.5, 1.8),   # Cuadrado mediano superior izquierdo
        (4.0, 21.0, 5.2, 5.2, 1.0),      # Cuadrado chico superior izquierdo
        (15.0, 59.0, 6.0, 6.0, 1.1),     # Cuadrado chico inferior izquierdo
    ]

    svg_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_mm:.3f}mm" height="{height_mm:.3f}mm" viewBox="0 0 {BASE_W} {BASE_H}">',
        '  <g id="isotipo">',
    ]
    for x, y, w, h, r in blue_rects:
        svg_lines.append(
            f'    <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" ry="{r}" fill="{pal["blue"]}"/>'
        )
    for x, y, w, h, r in cyan_rects:
        svg_lines.append(
            f'    <rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" ry="{r}" fill="{pal["cyan"]}"/>'
        )
    svg_lines.append('  </g>')

    # Tipografía: Century Gothic Regular para SANATORIO, Century Gothic Bold para FORMOSA
    svg_lines.append('  <g id="tipografia">')
    svg_lines.append(
        f'    <text x="81.5" y="26.5" font-family="Century Gothic" font-weight="normal" '
        f'font-size="27.5" letter-spacing="4.2" fill="{pal["text"]}">SANATORIO</text>'
    )
    svg_lines.append(
        f'    <text x="79.5" y="73.5" font-family="Century Gothic" font-weight="bold" '
        f'font-size="53.5" letter-spacing="-0.4" fill="{pal["text"]}">FORMOSA</text>'
    )
    svg_lines.append('  </g>')
    svg_lines.append('</svg>')
    return "\n".join(svg_lines)


def export_png(svg_path: str, png_path: str, dpi: int = 300):
    subprocess.run(
        [
            "inkscape",
            svg_path,
            "--export-type=png",
            f"--export-filename={png_path}",
            f"--export-dpi={dpi}",
            "--export-background-opacity=0",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    im = Image.open(png_path)
    im.save(png_path, dpi=(dpi, dpi))
    return im.size, im.mode


if __name__ == "__main__":
    # 1. Prueba 1:1 contra el logo oficial
    test_svg = os.path.join(TMP_DIR, "test_original.svg")
    with open(test_svg, "w", encoding="utf-8") as f:
        f.write(make_svg(334.0 * 25.4 / 96.0, "original"))
    test_png = os.path.join(TMP_DIR, "test_original.png")
    sz, md = export_png(test_svg, test_png, dpi=96)
    print(f"Test 1:1 -> {sz} ({md})")

    # 2. SVGs fuente en 100 mm (10 cm) de ancho para pecho
    svg_dark = os.path.join(SRC_DIR, "sanatorio-formosa-pecho-remera-oscura.svg")
    with open(svg_dark, "w", encoding="utf-8") as f:
        f.write(make_svg(100.0, "remera-oscura"))

    svg_orig = os.path.join(SRC_DIR, "sanatorio-formosa-pecho-original.svg")
    with open(svg_orig, "w", encoding="utf-8") as f:
        f.write(make_svg(100.0, "original"))

    # 3. Exportaciones DTF a 300 DPI
    # 10 cm de ancho (10.0 x 2.4 cm) - estándar bolsillo / pecho izquierdo
    out_dark_10 = os.path.join(OUT_DIR, "sanatorio-formosa-pecho-10cm-remera-oscura-300dpi.png")
    sz1, md1 = export_png(svg_dark, out_dark_10, dpi=300)
    print(f"Dark 10cm -> {sz1} ({md1}) | {10.0} x {10.0*(BASE_H/BASE_W):.2f} cm")

    out_orig_10 = os.path.join(OUT_DIR, "sanatorio-formosa-pecho-10cm-original-300dpi.png")
    sz2, md2 = export_png(svg_orig, out_orig_10, dpi=300)
    print(f"Orig 10cm -> {sz2} ({md2}) | {10.0} x {10.0*(BASE_H/BASE_W):.2f} cm")

    # 12 cm de ancho (12.0 x 2.8 cm) - variante pecho grande / XL
    svg_dark_12 = os.path.join(TMP_DIR, "sanatorio-formosa-pecho-12cm-remera-oscura.svg")
    with open(svg_dark_12, "w", encoding="utf-8") as f:
        f.write(make_svg(120.0, "remera-oscura"))
    out_dark_12 = os.path.join(OUT_DIR, "sanatorio-formosa-pecho-12cm-remera-oscura-300dpi.png")
    sz3, md3 = export_png(svg_dark_12, out_dark_12, dpi=300)
    print(f"Dark 12cm -> {sz3} ({md3}) | {12.0} x {12.0*(BASE_H/BASE_W):.2f} cm")
