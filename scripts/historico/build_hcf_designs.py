#!/usr/bin/env python3
"""
Builds all print-ready SVG sources (in mm) and 300 DPI transparent PNGs
for the H.C.F. (Hospital de Comandante Fontana) Christmas polo shirt
and the requested medium-sized names (Rossy, Irene, Graciela).
"""
import os
import re
import subprocess
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image

BASE_DIR = "/home/j4ckp0t/Proyectos/diseños-impresion"
SRC_IMG = os.path.join(BASE_DIR, "WhatsApp Image 2026-11-15 at 22.23.57.jpeg")
TMP_DIR = os.path.join(BASE_DIR, "scripts", "tmp_hcf")
SRC_DIR = os.path.join(BASE_DIR, "src")
OUT_DIR = os.path.join(BASE_DIR, "output")

os.makedirs(TMP_DIR, exist_ok=True)
os.makedirs(SRC_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)


def trace_region(img: Image.Image, name: str, box_norm: tuple, lum_thresh: int = 148, sat_thresh: float = 0.36):
    """Crop normalized region, upscale 4x, threshold white ink, trace with potrace."""
    w, h = img.size
    x1, y1, x2, y2 = int(w * box_norm[0]), int(h * box_norm[1]), int(w * box_norm[2]), int(h * box_norm[3])
    crop = img.crop((x1, y1, x2, y2))
    cw, ch = crop.size
    up = crop.resize((cw * 4, ch * 4), Image.Resampling.LANCZOS)
    arr = np.array(up, dtype=np.float32)

    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    sat = np.divide(max_c - min_c, max_c, out=np.zeros_like(max_c), where=max_c > 0)

    mask = (lum > lum_thresh) & (sat < sat_thresh)
    bw = np.where(mask, 0, 255).astype(np.uint8)
    pbm_path = os.path.join(TMP_DIR, f"{name}.pbm")
    svg_path = os.path.join(TMP_DIR, f"{name}.svg")
    Image.fromarray(bw, mode="L").save(pbm_path)

    subprocess.run([
        "potrace", pbm_path,
        "-s", "-o", svg_path,
        "--turdsize", "30",
        "--alphamax", "1.0",
        "--opttolerance", "0.2"
    ], check=True)
    return svg_path


def extract_potrace_group(svg_path: str, fill: str = "#FFFFFF"):
    """Return (width_pt, height_pt, transform_str, paths_str) from a potrace SVG."""
    tree = ET.parse(svg_path)
    root = tree.getroot()
    vb = root.attrib["viewBox"].split()
    vb_w, vb_h = float(vb[2]), float(vb[3])
    ns = {"svg": "http://www.w3.org/2000/svg"}
    g = root.find("svg:g", ns)
    transform = g.attrib.get("transform", "")
    paths = []
    for p in g.findall("svg:path", ns):
        d = p.attrib["d"]
        paths.append(f'<path d="{d}" fill="{fill}" stroke="none"/>')
    return vb_w, vb_h, transform, "\n    ".join(paths)


def hcf_logo_svg_group(cx: float, cy: float, radius: float, mask_id: str = "hcfMask"):
    """
    Generates crisp vector H.C.F. circular logo with knockout text (transparent)
    so the shirt color shows through, matching the polo mockup.
    """
    inner_r = radius * 0.84
    outer_r = radius
    ring_w = radius * 0.045
    font_size = radius * 0.45
    defs = f"""
    <mask id="{mask_id}">
      <rect x="{cx - radius * 1.2:.2f}" y="{cy - radius * 1.2:.2f}" width="{radius * 2.4:.2f}" height="{radius * 2.4:.2f}" fill="black"/>
      <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{inner_r:.2f}" fill="white"/>
      <text x="{cx:.2f}" y="{cy + font_size * 0.35:.2f}"
            text-anchor="middle"
            font-family="Poppins, Nunito, Arial, sans-serif"
            font-weight="800"
            font-size="{font_size:.2f}"
            letter-spacing="-0.5"
            fill="black">H.C.F.</text>
    </mask>"""
    group = f"""
    <g id="hcf-logo">
      <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{outer_r:.2f}" fill="none" stroke="#FFFFFF" stroke-width="{ring_w:.2f}"/>
      <circle cx="{cx:.2f}" cy="{cy:.2f}" r="{inner_r:.2f}" fill="#FFFFFF" mask="url(#{mask_id})"/>
    </g>"""
    return defs, group


def export_svg_to_png(svg_path: str, png_path: str, dpi: int = 300):
    subprocess.run([
        "inkscape",
        "--export-type=png",
        f"--export-dpi={dpi}",
        "--export-background-opacity=0",
        "-o", png_path,
        svg_path
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main():
    img = Image.open(SRC_IMG).convert("RGB")

    # 1. Trace clean elements
    tree_svg = trace_region(img, "tree_gifts_clean", (0.111, 0.585, 0.325, 0.875))
    nativity_svg = trace_region(img, "nativity_clean", (0.61, 0.45, 0.86, 0.602))
    felices_svg = trace_region(img, "felices_clean", (0.60, 0.602, 0.87, 0.692))

    # 2. Build H.C.F. Chest Logo (90 x 90 mm = 9 x 9 cm)
    defs_chest, grp_chest = hcf_logo_svg_group(45, 45, 42, "hcfChestMask")
    chest_svg_path = os.path.join(SRC_DIR, "hcf-pecho-escudo.svg")
    with open(chest_svg_path, "w") as f:
        f.write(f'''<svg xmlns="http://www.w3.org/2000/svg" width="90mm" height="90mm" viewBox="0 0 90 90">
  <defs>{defs_chest}</defs>
  {grp_chest}
</svg>\n''')
    chest_png = os.path.join(OUT_DIR, "hcf-pecho-escudo-9x9cm-300dpi.png")
    export_svg_to_png(chest_svg_path, chest_png)

    # 3. Build Argentine Flag for Right Sleeve (70 x 44 mm = 7 x 4.4 cm)
    # Official proportions: 3 horizontal bands, Sol de Mayo in center
    sun_rays = []
    cx, cy = 35.0, 22.0
    for i in range(16):
        ang = np.deg2rad(i * 22.5)
        r_in = 3.2
        r_out = 5.4 if i % 2 == 0 else 4.7
        x1 = cx + r_in * np.cos(ang - 0.10)
        y1 = cy + r_in * np.sin(ang - 0.10)
        x2 = cx + r_out * np.cos(ang)
        y2 = cy + r_out * np.sin(ang)
        x3 = cx + r_in * np.cos(ang + 0.10)
        y3 = cy + r_in * np.sin(ang + 0.10)
        sun_rays.append(f'<polygon points="{x1:.2f},{y1:.2f} {x2:.2f},{y2:.2f} {x3:.2f},{y3:.2f}" fill="#F6B40E" stroke="#855600" stroke-width="0.18"/>')
    flag_svg_path = os.path.join(SRC_DIR, "hcf-bandera-manga.svg")
    with open(flag_svg_path, "w") as f:
        f.write(f'''<svg xmlns="http://www.w3.org/2000/svg" width="70mm" height="44mm" viewBox="0 0 70 44">
  <rect x="0" y="0" width="70" height="14.67" fill="#74ACDF"/>
  <rect x="0" y="14.67" width="70" height="14.66" fill="#FFFFFF"/>
  <rect x="0" y="29.33" width="70" height="14.67" fill="#74ACDF"/>
  <g id="sol-de-mayo">
    {"".join(sun_rays)}
    <circle cx="{cx}" cy="{cy}" r="3.1" fill="#F6B40E" stroke="#855600" stroke-width="0.22"/>
  </g>
</svg>\n''')
    flag_png = os.path.join(OUT_DIR, "hcf-bandera-manga-7x4.4cm-300dpi.png")
    export_svg_to_png(flag_svg_path, flag_png)

    # 4. Build Front Christmas Tree + Gifts (160 x 180 mm = 16 x 18 cm)
    tw, th, t_tf, t_paths = extract_potrace_group(tree_svg, "#FFFFFF")
    scale_t = min(154.0 / tw, 174.0 / th)
    ox_t = (160.0 - tw * scale_t) / 2.0
    oy_t = (180.0 - th * scale_t) / 2.0
    tree_svg_path = os.path.join(SRC_DIR, "hcf-frente-arbol-navidad.svg")
    with open(tree_svg_path, "w") as f:
        f.write(f'''<svg xmlns="http://www.w3.org/2000/svg" width="160mm" height="180mm" viewBox="0 0 160 180">
  <g transform="translate({ox_t:.2f},{oy_t:.2f}) scale({scale_t:.5f})">
    <g transform="{t_tf}">
      {t_paths}
    </g>
  </g>
</svg>\n''')
    tree_png = os.path.join(OUT_DIR, "hcf-frente-arbol-navidad-16x18cm-300dpi.png")
    export_svg_to_png(tree_svg_path, tree_png)

    # 5. Build Full Back Design (280 x 340 mm = 28 x 34 cm)
    # Layout (top to bottom):
    # - H.C.F. logo: center (140, 42), radius 36
    # - "Hospital" / "de Comandante" / "Fontana" + swash: y = 96..158
    # - Nativity scene: y = 166..266
    # - "¡Felices Fiestas!" + swash: y = 274..332
    defs_back, grp_back = hcf_logo_svg_group(140, 42, 36, "hcfBackMask")
    nw, nh, n_tf, n_paths = extract_potrace_group(nativity_svg, "#FFFFFF")
    scale_n = min(220.0 / nw, 102.0 / nh)
    ox_n = (280.0 - nw * scale_n) / 2.0
    oy_n = 164.0

    fw, fh, f_tf, f_paths = extract_potrace_group(felices_svg, "#FFFFFF")
    scale_f = min(230.0 / fw, 64.0 / fh)
    ox_f = (280.0 - fw * scale_f) / 2.0
    oy_f = 272.0

    back_svg_path = os.path.join(SRC_DIR, "hcf-espalda-completa.svg")
    with open(back_svg_path, "w") as f:
        f.write(f'''<svg xmlns="http://www.w3.org/2000/svg" width="280mm" height="340mm" viewBox="0 0 280 340">
  <defs>{defs_back}</defs>
  {grp_back}
  <g id="hospital-text" fill="#FFFFFF" text-anchor="middle" font-family="Poppins, Nunito, Arial, sans-serif" font-weight="700">
    <text x="140" y="102" font-size="22" letter-spacing="0.2">Hospital</text>
    <text x="140" y="122" font-size="16.5" letter-spacing="0.1">de Comandante</text>
    <text x="140" y="144" font-size="23" letter-spacing="0.2">Fontana</text>
  </g>
  <path d="M 52 156 Q 112 146 168 151 T 228 145 Q 190 156 140 153 T 52 156 Z" fill="#FFFFFF"/>
  <g id="pesebre" transform="translate({ox_n:.2f},{oy_n:.2f}) scale({scale_n:.5f})">
    <g transform="{n_tf}">
      {n_paths}
    </g>
  </g>
  <g id="felices-fiestas" transform="translate({ox_f:.2f},{oy_f:.2f}) scale({scale_f:.5f})">
    <g transform="{f_tf}">
      {f_paths}
    </g>
  </g>
</svg>\n''')
    back_png = os.path.join(OUT_DIR, "hcf-espalda-completa-28x34cm-300dpi.png")
    export_svg_to_png(back_svg_path, back_png)

    # 6. Build the 3 Names (Rossy, Irene, Graciela) in matching Poppins Bold,
    #    uniform 40 mm (4 cm) cap height = medium size (~11-17 cm wide)
    names = ["Rossy", "Irene", "Graciela"]
    for name in names:
        slug = name.lower()
        name_svg = os.path.join(SRC_DIR, f"nombre-{slug}.svg")
        # Canvas wide enough, then we trim & compute exact physical cm
        with open(name_svg, "w") as f:
            f.write(f'''<svg xmlns="http://www.w3.org/2000/svg" width="240mm" height="80mm" viewBox="0 0 240 80">
  <text x="120" y="54"
        text-anchor="middle"
        font-family="Poppins, Nunito, Arial, sans-serif"
        font-weight="700"
        font-size="40"
        letter-spacing="0.5"
        fill="#FFFFFF">{name}</text>
</svg>\n''')
        raw_png = os.path.join(TMP_DIR, f"nombre-{slug}-raw.png")
        export_svg_to_png(name_svg, raw_png)

        # Trim transparent margins cleanly with 2mm (24px) padding
        im = Image.open(raw_png).convert("RGBA")
        bbox = im.getbbox()
        cropped = im.crop(bbox)
        pad = 24  # ~2 mm at 300 DPI
        final_im = Image.new("RGBA", (cropped.width + pad * 2, cropped.height + pad * 2), (0, 0, 0, 0))
        final_im.paste(cropped, (pad, pad))
        out_png = os.path.join(OUT_DIR, f"nombre-{slug}-mediano-300dpi.png")
        final_im.save(out_png, dpi=(300, 300))

    # Report all generated PNGs with exact pixel & cm dimensions
    print("\n=== GENERATED OUTPUTS (300 DPI) ===")
    for fn in sorted(os.listdir(OUT_DIR)):
        if fn.startswith(("hcf-", "nombre-")) and fn.endswith(".png"):
            p = os.path.join(OUT_DIR, fn)
            im = Image.open(p)
            w_cm = im.width / 300.0 * 2.54
            h_cm = im.height / 300.0 * 2.54
            print(f"{fn}: {im.width}x{im.height} px | {w_cm:.1f} x {h_cm:.1f} cm | mode={im.mode} | dpi={im.info.get('dpi')}")


if __name__ == "__main__":
    main()
