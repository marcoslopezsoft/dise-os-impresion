#!/usr/bin/env python3
"""
Extracts and vectorizes the exact 2-color spider + red spiderweb design
from WhatsApp Image 2026-11-16 at 12.23.36.jpeg using color-separated
potrace vectorization (Layer 1: red web, Layer 2: white spider).
Exports pure SVG in src/ and 300 DPI transparent PNGs in output/ for:
- Gorra (~6 x 6 cm)
- Frente remera tipo logo (12 x 12 cm)
"""
import os
import subprocess
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image

BASE_DIR = "/home/j4ckp0t/Proyectos/diseños-impresion"
SRC_IMG = os.path.join(BASE_DIR, "WhatsApp Image 2026-11-16 at 12.23.36.jpeg")
TMP_DIR = os.path.join(BASE_DIR, "scripts", "tmp_spider")
SRC_DIR = os.path.join(BASE_DIR, "src")
OUT_DIR = os.path.join(BASE_DIR, "output")

os.makedirs(TMP_DIR, exist_ok=True)
os.makedirs(SRC_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)


def trace_mask(mask: np.ndarray, name: str, turdsize: int = 8) -> str:
    bw = np.where(mask, 0, 255).astype(np.uint8)
    pbm_path = os.path.join(TMP_DIR, f"{name}.pbm")
    svg_path = os.path.join(TMP_DIR, f"{name}.svg")
    Image.fromarray(bw, mode="L").save(pbm_path)
    subprocess.run([
        "potrace", pbm_path,
        "-s", "-o", svg_path,
        "--turdsize", str(turdsize),
        "--alphamax", "1.0",
        "--opttolerance", "0.2"
    ], check=True)
    return svg_path


def extract_paths(svg_path: str, fill: str):
    tree = ET.parse(svg_path)
    root = tree.getroot()
    vb = root.attrib["viewBox"].split()
    vb_w, vb_h = float(vb[2]), float(vb[3])
    ns = {"svg": "http://www.w3.org/2000/svg"}
    g = root.find("svg:g", ns)
    tf = g.attrib.get("transform", "")
    paths = "\n    ".join(
        f'<path d="{p.attrib["d"]}" fill="{fill}" stroke="none"/>'
        for p in g.findall("svg:path", ns)
    )
    return vb_w, vb_h, tf, paths


def main():
    img = Image.open(SRC_IMG).convert("RGB")
    w, h = img.size
    # Crop chest design area (with generous margin around all web tips)
    box = (int(w * 0.27), int(h * 0.30), int(w * 0.85), int(h * 0.70))
    crop = img.crop(box)
    cw, ch = crop.size

    # Upscale 5x with Lanczos so thin red web strands trace smoothly
    up = crop.resize((cw * 5, ch * 5), Image.Resampling.LANCZOS)
    arr = np.array(up, dtype=np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]

    # Layer 1: Red spiderweb
    red_mask = (r > 95) & (r > g * 1.75) & (r > b * 1.75)
    # Layer 2: White spider
    white_mask = (r > 165) & (g > 165) & (b > 165)

    red_svg = trace_mask(red_mask, "red_web", turdsize=12)
    white_svg = trace_mask(white_mask, "white_spider", turdsize=15)

    rw, rh, r_tf, r_paths = extract_paths(red_svg, "#E01919")
    ww, wh, w_tf, w_paths = extract_paths(white_svg, "#FFFFFF")

    # Compose unified vector SVG at 120 x 120 mm (12 x 12 cm)
    scale = min(114.0 / rw, 114.0 / rh)
    ox = (120.0 - rw * scale) / 2.0
    oy = (120.0 - rh * scale) / 2.0

    master_svg = os.path.join(SRC_DIR, "arana-telarana.svg")
    with open(master_svg, "w") as f:
        f.write(f'''<svg xmlns="http://www.w3.org/2000/svg" width="120mm" height="120mm" viewBox="0 0 120 120">
  <g transform="translate({ox:.2f},{oy:.2f}) scale({scale:.5f})">
    <g id="telarana-roja" transform="{r_tf}">
      {r_paths}
    </g>
    <g id="arana-blanca" transform="{w_tf}">
      {w_paths}
    </g>
  </g>
</svg>\n''')

    # Export 12x12 cm (1417x1417 @ 300 DPI) and 6x6 cm (709x709 @ 300 DPI)
    for out_name, dpi in [
        ("arana-frente-logo-12x12cm-300dpi.png", 300),
        ("arana-gorra-6x6cm-300dpi.png", 150),  # 120mm @ 150dpi = 709px -> then stamp 300 DPI metadata!
    ]:
        out_path = os.path.join(OUT_DIR, out_name)
        subprocess.run([
            "inkscape",
            "--export-type=png",
            f"--export-dpi={dpi}",
            "--export-background-opacity=0",
            "-o", out_path,
            master_svg
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        # Ensure exact tight crop + 300 DPI metadata
        im = Image.open(out_path).convert("RGBA")
        im.save(out_path, dpi=(300, 300))
        ver = Image.open(out_path)
        print(f"{out_name}: {ver.width}x{ver.height} px | {ver.width/300*2.54:.1f} x {ver.height/300*2.54:.1f} cm | dpi={ver.info.get('dpi')}")


if __name__ == "__main__":
    main()
