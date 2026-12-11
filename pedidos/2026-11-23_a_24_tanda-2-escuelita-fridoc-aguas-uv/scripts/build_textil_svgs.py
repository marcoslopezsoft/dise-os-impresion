#!/usr/bin/env python3
"""Genera los SVG editables faltantes en tanda-2/src/textil/ para todos los diseños DTF Textil.

- Ilustraciones planas/vectorizables -> SVG vectorial puro vía vtracer en medidas físicas (mm).
- Fotos / renders 3D metálicos -> SVG autocontenido (PNG HD embebido en escala real mm).
"""

import base64
import os
import re
import subprocess
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_TX = os.path.join(BASE, "src", "textil")
OUT_TX = os.path.join(BASE, "output", "textil")
VTRACER_SCRIPT = "/home/j4ckp0t/.gemini/antigravity-cli/skills/print-design-expert/scripts/vectorizar.py"

os.makedirs(SRC_TX, exist_ok=True)

DPI = 300


def px_to_mm(px: int) -> float:
    return px * 25.4 / DPI


def normalize_svg_mm(svg_path: str, width_mm: float, height_mm: float):
    """Ajusta width/height del SVG a milímetros reales conservando el viewBox original."""
    with open(svg_path, "r", encoding="utf-8") as f:
        text = f.read()

    # Asegurar viewBox basado en el width/height en píxeles de vtracer si no existe
    if "viewBox=" not in text:
        mw = re.search(r'width="([0-9.]+)"', text)
        mh = re.search(r'height="([0-9.]+)"', text)
        if mw and mh:
            vw, vh = mw.group(1), mh.group(1)
            text = text.replace("<svg ", f'<svg viewBox="0 0 {vw} {vh}" ', 1)

    text = re.sub(r'width="[^"]*"', f'width="{width_mm:.2f}mm"', text, count=1)
    text = re.sub(r'height="[^"]*"', f'height="{height_mm:.2f}mm"', text, count=1)

    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(text)


def vectorize_to_svg(png_name: str, svg_name: str):
    """Vectoriza un PNG RGBA limpio con vtracer y ajusta su tamaño físico en mm."""
    png_path = os.path.join(OUT_TX, png_name)
    svg_path = os.path.join(SRC_TX, svg_name)
    im = Image.open(png_path)
    w_mm = px_to_mm(im.width)
    h_mm = px_to_mm(im.height)

    subprocess.run(["python3", VTRACER_SCRIPT, png_path, svg_path, "color"], check=True)
    normalize_svg_mm(svg_path, w_mm, h_mm)
    print(f"OK vector SVG {svg_name}: {w_mm:.2f}x{h_mm:.2f} mm ({os.path.getsize(svg_path)//1024} KB)")


def wrap_png_svg(png_name: str, svg_name: str):
    """Envuelve un PNG HD transparente en un SVG autocontenido con medidas físicas en mm."""
    png_path = os.path.join(OUT_TX, png_name)
    svg_path = os.path.join(SRC_TX, svg_name)
    im = Image.open(png_path)
    w_mm = px_to_mm(im.width)
    h_mm = px_to_mm(im.height)

    with open(png_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")

    svg = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{w_mm:.2f}mm" height="{h_mm:.2f}mm" viewBox="0 0 {w_mm:.2f} {h_mm:.2f}">\n'
        f'  <image x="0" y="0" width="{w_mm:.2f}" height="{h_mm:.2f}" '
        f'preserveAspectRatio="none" href="data:image/png;base64,{b64}" xlink:href="data:image/png;base64,{b64}"/>\n'
        '</svg>\n'
    )
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"OK wrapper SVG {svg_name}: {w_mm:.2f}x{h_mm:.2f} mm ({os.path.getsize(svg_path)//1024} KB)")


if __name__ == "__main__":
    # 1. Ilustraciones planas -> vectorización pura con vtracer
    for png_n, svg_n in [
        ("escuelita-biblica-30x30cm-talle1a4-300dpi.png", "escuelita-biblica.svg"),
        ("escuelita-logo-ministerio-7x7cm-300dpi.png", "escuelita-logo-ministerio.svg"),
        ("mi-primera-navidad-trio-body-16cm-300dpi.png", "mi-primera-navidad-trio.svg"),
        ("pr-redondos-espalda-30cm-300dpi.png", "pr-redondos-espalda.svg"),
    ]:
        vectorize_to_svg(png_n, svg_n)

    # 2. Fotos / renders 3D metálicos -> SVG editable autocontenido en escala real (mm)
    for png_n, svg_n in [
        ("af-camion-vw-desobstruccion-30cm-300dpi.png", "af-camion-vw-desobstruccion-30cm.svg"),
        ("af-camion-iveco-desobstruccion-30cm-300dpi.png", "af-camion-iveco-desobstruccion-30cm.svg"),
        ("af-engranaje-desobstruccion-10x11cm-300dpi.png", "af-engranaje-desobstruccion-10x11cm.svg"),
        ("af-engranaje-desobstruccion-30cm-300dpi.png", "af-engranaje-desobstruccion-30cm.svg"),
        ("af-sector-mecanica-25cm-300dpi.png", "af-sector-mecanica-25cm.svg"),
        ("af-sector-mecanica-30cm-300dpi.png", "af-sector-mecanica-30cm.svg"),
        ("foto-nena-abejita-20cm-300dpi.png", "foto-nena-abejita-20cm.svg"),
    ]:
        wrap_png_svg(png_n, svg_n)
