#!/usr/bin/env python3
"""
Recrea desde cero en SVG vectorial puro (100% alta definición, 300 DPI)
ambos diseños de egresados ("Hijo / Orgullosa / Con Amor, Mamá" para remera oscura
y "Hija / Orgulloso / Con Amor, Papá" para remera blanca), SIN ramas laterales.
"""
import math
import os
import subprocess
from PIL import Image

BASE_DIR = "/home/j4ckp0t/Proyectos/diseños-impresion"
SRC_DIR = os.path.join(BASE_DIR, "src")
OUT_DIR = os.path.join(BASE_DIR, "output")
TMP_DIR = os.path.join(BASE_DIR, "scripts", "tmp_graduacion")

os.makedirs(SRC_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)

DPI = 300
WIDTH_MM = 240.0   # 24.0 cm
HEIGHT_MM = 320.0  # 32.0 cm (viewBox 240 x 320)


def star_pts(cx, cy, r_out, r_in, n=5, rot=-90):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i * 180.0 / n)
        pts.append(f"{cx + r * math.cos(a):.2f},{cy + r * math.sin(a):.2f}")
    return " ".join(pts)


def ribbon_3d(cx, cy, w, h, curve=5.0):
    """Cinta dorada 3D con colas dobladas a ambos lados."""
    hw = w / 2.0
    hh = h / 2.0
    tw = 16.0  # ancho de cada cola
    ty = 5.0   # desplazamiento vertical de la cola
    return f"""
  <g>
    <!-- Colas traseras oscuras -->
    <polygon points="{cx-hw:.1f},{cy-hh+ty:.1f} {cx-hw-tw:.1f},{cy-hh+ty-2:.1f} {cx-hw-tw+5:.1f},{cy+ty:.1f} {cx-hw-tw:.1f},{cy+hh+ty+2:.1f} {cx-hw+2:.1f},{cy+hh+ty:.1f}"
             fill="url(#goldDark)" stroke="#2A1800" stroke-width="1.0" stroke-linejoin="round"/>
    <polygon points="{cx+hw:.1f},{cy-hh+ty:.1f} {cx+hw+tw:.1f},{cy-hh+ty-2:.1f} {cx+hw+tw-5:.1f},{cy+ty:.1f} {cx+hw+tw:.1f},{cy+hh+ty+2:.1f} {cx+hw-2:.1f},{cy+hh+ty:.1f}"
             fill="url(#goldDark)" stroke="#2A1800" stroke-width="1.0" stroke-linejoin="round"/>
    <!-- Doblez sombra -->
    <polygon points="{cx-hw:.1f},{cy+hh:.1f} {cx-hw+6:.1f},{cy+hh+ty:.1f} {cx-hw+6:.1f},{cy+hh-1:.1f}" fill="#5C3802"/>
    <polygon points="{cx+hw:.1f},{cy+hh:.1f} {cx+hw-6:.1f},{cy+hh+ty:.1f} {cx+hw-6:.1f},{cy+hh-1:.1f}" fill="#5C3802"/>
    <!-- Cuerpo principal de la cinta -->
    <path d="M {cx-hw:.1f},{cy-hh:.1f} Q {cx:.1f},{cy-hh-curve:.1f} {cx+hw:.1f},{cy-hh:.1f}
             L {cx+hw:.1f},{cy+hh:.1f} Q {cx:.1f},{cy+hh-curve:.1f} {cx-hw:.1f},{cy+hh:.1f} Z"
          fill="url(#goldRibbon)" stroke="#2A1800" stroke-width="1.1" stroke-linejoin="round"/>
    <!-- Brillo superior -->
    <path d="M {cx-hw+4:.1f},{cy-hh+2.2:.1f} Q {cx:.1f},{cy-hh-curve+2.2:.1f} {cx+hw-4:.1f},{cy-hh+2.2:.1f}"
          fill="none" stroke="#FFF7C2" stroke-width="0.9" opacity="0.75"/>
  </g>"""


def brush_stroke_gold(cx, cy, w, h):
    """Trazo de pincel dorado suave y orgánico."""
    hw = w / 2.0
    hh = h / 2.0
    return f"""
  <g>
    <path d="M {cx-hw+10:.1f},{cy-hh+4:.1f}
             Q {cx:.1f},{cy-hh-8:.1f} {cx+hw-8:.1f},{cy-hh+4:.1f}
             C {cx+hw+4:.1f},{cy-hh+6:.1f} {cx+hw+8:.1f},{cy-4:.1f} {cx+hw-2:.1f},{cy+hh-4:.1f}
             Q {cx:.1f},{cy+hh-7:.1f} {cx-hw+8:.1f},{cy+hh-2:.1f}
             C {cx-hw-6:.1f},{cy+hh-4:.1f} {cx-hw-8:.1f},{cy+2:.1f} {cx-hw+10:.1f},{cy-hh+4:.1f} Z"
          fill="url(#goldBrush)" stroke="#704404" stroke-width="0.9"/>
    <path d="M {cx-hw+18:.1f},{cy-hh+6:.1f} Q {cx:.1f},{cy-hh-4:.1f} {cx+hw-18:.1f},{cy-hh+6:.1f}"
          fill="none" stroke="#FFF9D6" stroke-width="1.6" opacity="0.65" stroke-linecap="round"/>
  </g>"""


def grad_cap_svg(x, y):
    """Birrete de graduación 3D con borla dorada."""
    return f"""
  <g transform="translate({x},{y}) rotate(-10)">
    <!-- Copa inferior -->
    <path d="M -26,10 L -22,28 Q 0,37 22,28 L 26,10 Z" fill="url(#capDark)" stroke="#D4A024" stroke-width="1.3" stroke-linejoin="round"/>
    <path d="M -22,26 Q 0,34 22,26" fill="none" stroke="url(#goldMain)" stroke-width="2.0"/>
    <!-- Tablero superior -->
    <polygon points="0,-16 46,0 0,16 -46,0" fill="url(#capTop)" stroke="#F3E5AB" stroke-width="1.2" stroke-linejoin="round"/>
    <polygon points="0,-13 40,0 0,13 -40,0" fill="none" stroke="#D4A024" stroke-width="0.6" opacity="0.6"/>
    <!-- Botón central y cordón -->
    <circle cx="0" cy="-1" r="2.8" fill="url(#goldMain)" stroke="#5C3802" stroke-width="0.6"/>
    <path d="M 0,-1 L -31,11 L -33,24" fill="none" stroke="url(#goldMain)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
    <!-- Nudo y borla -->
    <circle cx="-33" cy="25" r="3.2" fill="url(#goldMain)" stroke="#5C3802" stroke-width="0.7"/>
    <path d="M -35.5,27 L -42,49 L -24,49 L -30.5,27 Z" fill="url(#goldMain)" stroke="#6B4204" stroke-width="0.8" stroke-linejoin="round"/>
    <line x1="-35" y1="29" x2="-39" y2="48" stroke="#8A5605" stroke-width="0.7"/>
    <line x1="-33" y1="29" x2="-33" y2="48" stroke="#8A5605" stroke-width="0.7"/>
    <line x1="-31" y1="29" x2="-27" y2="48" stroke="#8A5605" stroke-width="0.7"/>
  </g>"""


def diploma_svg(cx, cy):
    """Diploma enrollado con moño dorado."""
    return f"""
  <g transform="translate({cx},{cy})">
    <!-- Cuerpo del pergamino -->
    <path d="M -42,-5 L 40,-7 C 46,-7 47,6 41,7 L -41,9 C -47,9 -48,-5 -42,-5 Z"
          fill="url(#paperGrad)" stroke="#3B2810" stroke-width="1.1"/>
    <!-- Extremos enrollados -->
    <ellipse cx="-41.5" cy="2" rx="4.2" ry="7.2" fill="#E6D8B8" stroke="#3B2810" stroke-width="1.0"/>
    <path d="M -42,-1 C -39,-1 -39,4 -42,4" fill="none" stroke="#6E5229" stroke-width="0.9"/>
    <ellipse cx="40.5" cy="0" rx="3.8" ry="6.8" fill="#D8C7A0" stroke="#3B2810" stroke-width="1.0"/>
    <!-- Cinta central y moño -->
    <rect x="-4" y="-7.2" width="8" height="16.5" rx="1" fill="url(#goldMain)" stroke="#4A2E02" stroke-width="0.8"/>
    <path d="M 0,0 C -11,-10 -18,-3 -13,3 C -8,7 -2,3 0,1 Z" fill="url(#goldMain)" stroke="#4A2E02" stroke-width="0.8"/>
    <path d="M 0,0 C 11,-10 18,-3 13,3 C 8,7 2,3 0,1 Z" fill="url(#goldMain)" stroke="#4A2E02" stroke-width="0.8"/>
    <polygon points="-2,2 -11,15 -5,13 -1,17 0,3" fill="url(#goldDark)" stroke="#4A2E02" stroke-width="0.7"/>
    <polygon points="2,2 11,15 5,13 1,17 0,3" fill="url(#goldDark)" stroke="#4A2E02" stroke-width="0.7"/>
    <circle cx="0" cy="0.5" r="3.2" fill="#FFF3B0" stroke="#4A2E02" stroke-width="0.8"/>
  </g>"""


def heart_svg(cx, cy, scale=1.0, stroke_col="url(#goldMain)", fill_col="none", sw=2.6):
    return f"""
  <path d="M 0,4 C -2,-4 -12,-5 -12,3 C -12,10 -2,15 0,19 C 2,15 12,10 12,3 C 12,-5 2,-4 0,4 Z"
        transform="translate({cx},{cy}) scale({scale})"
        fill="{fill_col}" stroke="{stroke_col}" stroke-width="{sw}" stroke-linejoin="round" stroke-linecap="round"/>"""


def build_svg(variant: str) -> str:
    is_dark = variant == "hijo-oscura"
    title_word = "Hijo" if is_dark else "Hija"
    adj_word = "Orgullosa" if is_dark else "Orgulloso"
    sign_word = "Con Amor, Mamá" if is_dark else "Con Amor, Papá"

    # Colores según remera oscura o blanca
    main_txt = "#FFFFFF" if is_dark else "#141414"
    main_stroke = "#141414" if is_dark else "#D4A024"
    adj_fill = "url(#goldMain)" if is_dark else "#141414"
    adj_stroke = "#141414" if is_dark else "#E5B53A"
    sub_txt = "#FFFFFF" if is_dark else "#141414"
    bottom_bg = "#141414" if is_dark else "#FFFFFF"
    bottom_txt = "#FFFFFF" if is_dark else "#141414"

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH_MM}mm" height="{HEIGHT_MM}mm" viewBox="0 0 {WIDTH_MM} {HEIGHT_MM}">
  <defs>
    <linearGradient id="goldMain" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#FFF5B8"/>
      <stop offset="30%" stop-color="#F6CE55"/>
      <stop offset="65%" stop-color="#D49A1A"/>
      <stop offset="100%" stop-color="#966006"/>
    </linearGradient>
    <linearGradient id="goldBrush" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFF0A8"/>
      <stop offset="45%" stop-color="#F2C038"/>
      <stop offset="100%" stop-color="#B87A0B"/>
    </linearGradient>
    <linearGradient id="goldRibbon" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#B87A0B"/>
      <stop offset="25%" stop-color="#F6CE55"/>
      <stop offset="50%" stop-color="#FFF4B8"/>
      <stop offset="75%" stop-color="#F2C038"/>
      <stop offset="100%" stop-color="#A86D07"/>
    </linearGradient>
    <linearGradient id="goldDark" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#A86D07"/>
      <stop offset="100%" stop-color="#5C3802"/>
    </linearGradient>
    <linearGradient id="capTop" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#454545"/>
      <stop offset="50%" stop-color="#1A1A1A"/>
      <stop offset="100%" stop-color="#050505"/>
    </linearGradient>
    <linearGradient id="capDark" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#0A0A0A"/>
      <stop offset="50%" stop-color="#2E2E2E"/>
      <stop offset="100%" stop-color="#080808"/>
    </linearGradient>
    <linearGradient id="paperGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFFDF5"/>
      <stop offset="60%" stop-color="#F3EAD3"/>
      <stop offset="100%" stop-color="#D9C8A2"/>
    </linearGradient>
  </defs>

  <!-- 1. Birrete + Hijo/Hija + Corazón dorado -->
  {grad_cap_svg(54, 36)}
  <text x="136" y="61" text-anchor="middle" font-family="Freebooter Script" font-size="44"
        fill="{main_txt}" stroke="{main_stroke}" stroke-width="1.5" paint-order="stroke">{title_word}</text>
  <!-- Destellos arriba derecha -->
  <g stroke="url(#goldMain)" stroke-width="2.6" stroke-linecap="round">
    <line x1="194" y1="24" x2="200" y2="12"/>
    <line x1="201" y1="29" x2="213" y2="21"/>
    <line x1="204" y1="36" x2="216" y2="35"/>
  </g>
  {heart_svg(206, 43, 1.3, "url(#goldMain)", "none", 3.0)}

  <!-- 2. Brush dorado + ¡Lo lograste! -->
  {brush_stroke_gold(120, 96, 198, 36)}
  <text x="120" y="104" text-anchor="middle" font-family="Freebooter Script" font-size="33"
        fill="#121212" stroke="#FFF4B8" stroke-width="1.2" paint-order="stroke">¡Lo lograste!</text>

  <!-- 3. Esto es solo + rayitas -->
  <g stroke="{sub_txt}" stroke-width="2.0" stroke-linecap="round">
    <line x1="56" y1="126" x2="46" y2="120"/>
    <line x1="53" y1="131" x2="42" y2="129"/>
    <line x1="54" y1="136" x2="45" y2="139"/>
    <line x1="184" y1="126" x2="194" y2="120"/>
    <line x1="187" y1="131" x2="198" y2="129"/>
    <line x1="186" y1="136" x2="195" y2="139"/>
  </g>
  <text x="120" y="137" text-anchor="middle" font-family="Lora" font-weight="bold" font-style="italic" font-size="18.5"
        fill="{sub_txt}">Esto es solo</text>

  <!-- 4. Estrellas superiores + Cinta "el comienzo" -->
  <polygon points="{star_pts(30, 152, 11, 4.6)}" fill="url(#goldMain)" stroke="#5C3802" stroke-width="0.9"/>
  <polygon points="{star_pts(210, 152, 11, 4.6)}" fill="url(#goldMain)" stroke="#5C3802" stroke-width="0.9"/>
  {ribbon_3d(120, 158, 132, 25, 4.5)}
  <text x="120" y="162" text-anchor="middle" font-family="Lora" font-weight="bold" font-style="italic" font-size="18"
        fill="#141414">el comienzo</text>

  <!-- 5. — y estoy — -->
  <line x1="64" y1="184" x2="84" y2="184" stroke="{sub_txt}" stroke-width="1.6" stroke-linecap="round"/>
  <line x1="156" y1="184" x2="176" y2="184" stroke="{sub_txt}" stroke-width="1.6" stroke-linecap="round"/>
  <text x="120" y="188" text-anchor="middle" font-family="Lora" font-weight="bold" font-style="italic" font-size="16"
        fill="{sub_txt}">y estoy</text>

  <!-- 6. Orgullosa / Orgulloso (SIN ramas laterales) -->
  <text x="120" y="221" text-anchor="middle" font-family="Freebooter Script" font-size="40"
        fill="{adj_fill}" stroke="{adj_stroke}" stroke-width="1.8" paint-order="stroke">{adj_word}</text>

  <!-- 7. Cinta "de ti ♡" -->
  {ribbon_3d(120, 250, 118, 24, 3.5)}
  <text x="110" y="254" text-anchor="middle" font-family="Lora" font-weight="bold" font-style="italic" font-size="18.5"
        fill="#141414">de ti</text>
  {heart_svg(146, 241, 0.72, "#141414", "none", 2.2)}

  <!-- 8. Estrellas inferiores + Diploma -->
  <polygon points="{star_pts(36, 273, 9.5, 4.0)}" fill="url(#goldMain)" stroke="#5C3802" stroke-width="0.8"/>
  <polygon points="{star_pts(204, 273, 9.5, 4.0)}" fill="url(#goldMain)" stroke="#5C3802" stroke-width="0.8"/>
  {diploma_svg(120, 274)}

  <!-- 9. Banner inferior "Con Amor, Mamá / Papá ♡" -->
  <g>
    <path d="M 34,291 Q 120,284 206,291 L 212,304 L 205,314 Q 120,319 35,314 L 28,303 Z"
          fill="{bottom_bg}" stroke="url(#goldMain)" stroke-width="3.2" stroke-linejoin="round"/>
    <text x="108" y="307" text-anchor="middle" font-family="Lora" font-weight="bold" font-style="italic" font-size="17"
          fill="{bottom_txt}">{sign_word}</text>
    {heart_svg(191, 294, 0.70, "url(#goldMain)" if is_dark else "#141414", "none", 2.2)}
  </g>
</svg>"""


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
    return im.size


if __name__ == "__main__":
    variants = [
        ("hijo-oscura", "graduacion-hijo-mama-remera-oscura", (18, 18, 18, 255)),
        ("hija-blanca", "graduacion-hija-papa-remera-blanca", (248, 248, 248, 255)),
    ]
    for var, slug, prev_bg in variants:
        svg_p = os.path.join(SRC_DIR, f"{slug}.svg")
        png_p = os.path.join(OUT_DIR, f"{slug}-300dpi.png")
        with open(svg_p, "w", encoding="utf-8") as f:
            f.write(build_svg(var))
        sz = export_png(svg_p, png_p, DPI)
        print(f"{slug}: {sz} ({sz[0]/DPI*2.54:.1f} x {sz[1]/DPI*2.54:.1f} cm)")

        # Preview reducido sobre fondo de remera
        fg = Image.open(png_p).convert("RGBA")
        fg_s = fg.resize((fg.width // 4, fg.height // 4), Image.LANCZOS)
        bg = Image.new("RGBA", fg_s.size, prev_bg)
        bg.paste(fg_s, (0, 0), fg_s)
        bg.save(os.path.join(TMP_DIR, f"vector_preview_{var}.png"))
