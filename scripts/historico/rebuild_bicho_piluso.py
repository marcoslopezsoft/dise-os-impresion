#!/usr/bin/env python3
"""Rebuild bicho-piluso-7.5cm-300dpi.png from pure vector SVG (zero jagged edges)."""

import subprocess
from pathlib import Path
from PIL import Image

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
SRC_SVG = ROOT / "src" / "bicho-piluso.svg"
OUT_PNG = ROOT / "output" / "bicho-piluso-7.5cm-300dpi.png"
PREVIEW_PNG = ROOT / "output" / "_preview_bicho_piluso_dark.png"

# Physical target: 7.5 cm wide = 75 mm -> 886 px @ 300 DPI
# ViewBox: 75 x 36 mm
SVG_CONTENT = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     width="75mm" height="36mm"
     viewBox="0 0 75 36">
  <defs>
    <!-- Red gradient for LIBORSI -->
    <linearGradient id="redGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#FF2020"/>
      <stop offset="52%" stop-color="#E40A0A"/>
      <stop offset="100%" stop-color="#B80000"/>
    </linearGradient>

    <!-- Subtle highlight inner gradient for LIBORSI -->
    <linearGradient id="navyStroke" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#0B2E7A"/>
      <stop offset="100%" stop-color="#051742"/>
    </linearGradient>

    <!-- Gentle upward arch paths -->
    <path id="archTop" d="M 10,9.8 Q 37.5,4.2 65,9.8" fill="none"/>
    <path id="archMain" d="M 5.5,20.0 Q 37.5,13.6 69.5,20.0" fill="none"/>
    <path id="archSub" d="M 7.5,29.2 Q 37.5,23.8 67.5,29.2" fill="none"/>
    <path id="archDate" d="M 12,34.4 Q 37.5,31.4 63,34.4" fill="none"/>
  </defs>

  <!-- 1. EL BICHO DE -->
  <g font-family="Fira Sans" font-weight="900" font-style="italic" font-size="5.6" letter-spacing="0.25">
    <text text-anchor="middle" fill="none" stroke="#3B82F6" stroke-width="2.45" stroke-linejoin="round" stroke-linecap="round">
      <textPath href="#archTop" startOffset="50%">EL BICHO DE</textPath>
    </text>
    <text text-anchor="middle" fill="none" stroke="#061B4D" stroke-width="2.1" stroke-linejoin="round" stroke-linecap="round">
      <textPath href="#archTop" startOffset="50%">EL BICHO DE</textPath>
    </text>
    <text text-anchor="middle" fill="none" stroke="#1348B5" stroke-width="1.15" stroke-linejoin="round" stroke-linecap="round">
      <textPath href="#archTop" startOffset="50%">EL BICHO DE</textPath>
    </text>
    <text text-anchor="middle" fill="#FFFFFF">
      <textPath href="#archTop" startOffset="50%">EL BICHO DE</textPath>
    </text>
  </g>

  <!-- 2. LIBORSI -->
  <g font-family="Alegreya Black" font-weight="900" font-style="italic" font-size="13.2" letter-spacing="0.35">
    <!-- Subtle outer electric-blue rim so dark navy pops on black/dark hats -->
    <text text-anchor="middle" fill="none" stroke="#3B82F6" stroke-width="3.6" stroke-linejoin="round" stroke-linecap="round">
      <textPath href="#archMain" startOffset="50%">LIBORSI</textPath>
    </text>
    <!-- Outer dark navy contour -->
    <text text-anchor="middle" fill="none" stroke="url(#navyStroke)" stroke-width="3.2" stroke-linejoin="round" stroke-linecap="round">
      <textPath href="#archMain" startOffset="50%">LIBORSI</textPath>
    </text>
    <!-- Crisp cobalt accent -->
    <text text-anchor="middle" fill="none" stroke="#1247B2" stroke-width="2.0" stroke-linejoin="round" stroke-linecap="round">
      <textPath href="#archMain" startOffset="50%">LIBORSI</textPath>
    </text>
    <!-- White inner border -->
    <text text-anchor="middle" fill="none" stroke="#FFFFFF" stroke-width="1.15" stroke-linejoin="round" stroke-linecap="round">
      <textPath href="#archMain" startOffset="50%">LIBORSI</textPath>
    </text>
    <!-- Red fill -->
    <text text-anchor="middle" fill="url(#redGrad)">
      <textPath href="#archMain" startOffset="50%">LIBORSI</textPath>
    </text>
  </g>

  <!-- 3. CAMPEON -->
  <g font-family="Fira Sans" font-weight="900" font-style="italic" font-size="8.6" letter-spacing="0.35">
    <text text-anchor="middle" fill="none" stroke="#3B82F6" stroke-width="3.05" stroke-linejoin="round" stroke-linecap="round">
      <textPath href="#archSub" startOffset="50%">CAMPEON</textPath>
    </text>
    <text text-anchor="middle" fill="none" stroke="#061B4D" stroke-width="2.7" stroke-linejoin="round" stroke-linecap="round">
      <textPath href="#archSub" startOffset="50%">CAMPEON</textPath>
    </text>
    <text text-anchor="middle" fill="none" stroke="#1348B5" stroke-width="1.5" stroke-linejoin="round" stroke-linecap="round">
      <textPath href="#archSub" startOffset="50%">CAMPEON</textPath>
    </text>
    <text text-anchor="middle" fill="#FFFFFF">
      <textPath href="#archSub" startOffset="50%">CAMPEON</textPath>
    </text>
  </g>

  <!-- 4. 14 / 11 / 2026 -->
  <g font-family="Fira Sans" font-weight="900" font-style="italic" font-size="3.9" letter-spacing="0.25">
    <text text-anchor="middle" fill="none" stroke="#3B82F6" stroke-width="1.9" stroke-linejoin="round" stroke-linecap="round">
      <textPath href="#archDate" startOffset="50%">14 / 11 / 2026</textPath>
    </text>
    <text text-anchor="middle" fill="none" stroke="#061B4D" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round">
      <textPath href="#archDate" startOffset="50%">14 / 11 / 2026</textPath>
    </text>
    <text text-anchor="middle" fill="none" stroke="#1348B5" stroke-width="0.85" stroke-linejoin="round" stroke-linecap="round">
      <textPath href="#archDate" startOffset="50%">14 / 11 / 2026</textPath>
    </text>
    <text text-anchor="middle" fill="#FFFFFF">
      <textPath href="#archDate" startOffset="50%">14 / 11 / 2026</textPath>
    </text>
  </g>
</svg>
"""


def main():
    SRC_SVG.write_text(SVG_CONTENT, encoding="utf-8")

    # Export at 300 DPI via Inkscape
    subprocess.run(
        [
            "inkscape",
            str(SRC_SVG),
            f"--export-filename={OUT_PNG}",
            "--export-dpi=300",
        ],
        check=True,
    )

    # Trim transparent margins while keeping exact 7.5 cm (886 px) width if needed,
    # or ensure DPI metadata = (300, 300)
    im = Image.open(OUT_PNG).convert("RGBA")
    bbox = im.getbbox()
    if bbox:
        pad = 6
        x0 = max(0, bbox[0] - pad)
        y0 = max(0, bbox[1] - pad)
        x1 = min(im.width, bbox[2] + pad)
        y1 = min(im.height, bbox[3] + pad)
        im = im.crop((x0, y0, x1, y1))

    target_w = round(7.5 / 2.54 * 300)  # 886 px
    target_h = round(im.height * (target_w / im.width))
    im = im.resize((target_w, target_h), Image.Resampling.LANCZOS)
    im.save(OUT_PNG, format="PNG", dpi=(300, 300))

    # Dark preview to inspect edge cleanliness
    bg = Image.new("RGBA", (im.width + 60, im.height + 60), (20, 24, 32, 255))
    bg.paste(im, (30, 30), im)
    bg.save(PREVIEW_PNG, format="PNG")

    print(f"Saved {OUT_PNG}: {im.size[0]}x{im.size[1]} px ({im.size[0]/300*2.54:.2f}x{im.size[1]/300*2.54:.2f} cm) @ 300 DPI")


if __name__ == "__main__":
    main()
