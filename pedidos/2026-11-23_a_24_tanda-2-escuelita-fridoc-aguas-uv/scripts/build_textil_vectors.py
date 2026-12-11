#!/usr/bin/env python3
"""Genera los diseños vectoriales SVG -> PNG 300 DPI para la carpeta tanda-2/output/textil/."""

import os
import subprocess
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_TX = os.path.join(BASE, "src", "textil")
OUT_TX = os.path.join(BASE, "output", "textil")

os.makedirs(SRC_TX, exist_ok=True)
os.makedirs(OUT_TX, exist_ok=True)

DPI = 300


def export_svg(svg_name: str, svg_content: str, png_name: str, width_mm: float, height_mm: float):
    svg_path = os.path.join(SRC_TX, svg_name)
    png_path = os.path.join(OUT_TX, png_name)
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg_content)
    px_w = round(width_mm * DPI / 25.4)
    px_h = round(height_mm * DPI / 25.4)
    subprocess.run(
        [
            "inkscape",
            svg_path,
            "--export-type=png",
            f"--export-filename={png_path}",
            f"--export-width={px_w}",
            f"--export-height={px_h}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    im = Image.open(png_path)
    im.save(png_path, dpi=(DPI, DPI))
    print(f"OK {png_name}: {im.size[0]}x{im.size[1]} px ({width_mm/10:.1f}x{height_mm/10:.1f} cm @ 300 DPI)")


# 1. Logo AF Aguas de Formosa (30 x 30 cm, 6 unidades)
AF_LOGO_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="300mm" height="300mm" viewBox="0 0 300 300">
  <defs>
    <linearGradient id="afBlue" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#005BAA"/>
      <stop offset="55%" stop-color="#0082CA"/>
      <stop offset="100%" stop-color="#00A6E2"/>
    </linearGradient>
    <linearGradient id="afGreen" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#009E49"/>
      <stop offset="100%" stop-color="#007A33"/>
    </linearGradient>
  </defs>
  <!-- Letra A verde -->
  <polygon points="96,42 132,42 182,216 146,216 135,172 93,172 82,216 46,216" fill="url(#afGreen)"/>
  <polygon points="114,82 99,144 129,144" fill="#FFFFFF"/>
  <!-- Letra F verde -->
  <polygon points="154,42 258,42 258,76 190,76 190,115 244,115 244,148 190,148 190,216 154,216" fill="url(#afGreen)"/>
  <!-- Ola azul con borde blanco -->
  <path d="M 30 148 Q 78 178, 134 136 Q 190 94, 270 132 L 260 166 Q 190 132, 140 170 Q 82 212, 20 180 Z"
        fill="url(#afBlue)" stroke="#FFFFFF" stroke-width="6" stroke-linejoin="round"/>
  <!-- Texto Aguas de Formosa -->
  <text x="150" y="266" font-family="'Nunito', 'Poppins', sans-serif" font-size="27" font-weight="700" fill="#2A6E8C" text-anchor="middle" letter-spacing="0.5">Aguas de Formosa</text>
</svg>
"""

# 2. FRIDOC AIR. Pecho (10 x 4.5 cm) y Espalda (30 x 35 cm) — 4 unidades
FRIDOC_PECHO_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="45mm" viewBox="0 0 100 45">
  <defs>
    <linearGradient id="airBlue" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38C6FF"/>
      <stop offset="100%" stop-color="#0084FF"/>
    </linearGradient>
  </defs>
  <!-- Ondas superiores -->
  <path d="M 46 16 Q 70 6, 94 11 Q 72 11, 50 20 Z" fill="#0084FF"/>
  <path d="M 48 20 Q 70 12, 92 15 Q 72 15, 52 23 Z" fill="#FFFFFF"/>
  <!-- Copo de nieve -->
  <g transform="translate(36, 13)" stroke="#0084FF" stroke-width="1.6" stroke-linecap="round">
    <line x1="0" y1="-8" x2="0" y2="8"/>
    <line x1="-6.9" y1="-4" x2="6.9" y2="4"/>
    <line x1="-6.9" y1="4" x2="6.9" y2="-4"/>
    <path d="M -2,-6 L 0,-4 L 2,-6 M -2,6 L 0,4 L 2,6" fill="none"/>
    <circle cx="0" cy="0" r="2.2" fill="#FFFFFF" stroke="#0084FF" stroke-width="1.2"/>
  </g>
  <!-- FRIDOC AIR. con contorno azul -->
  <text x="50" y="34" font-family="'Oswald', 'Anton', sans-serif" font-size="17" font-weight="700" font-style="italic" text-anchor="middle"
        stroke="#0066CC" stroke-width="2.5" stroke-linejoin="round" fill="none">FRIDOC AIR.</text>
  <text x="50" y="34" font-family="'Oswald', 'Anton', sans-serif" font-size="17" font-weight="700" font-style="italic" text-anchor="middle">
    <tspan fill="#FFFFFF">FRIDOC</tspan><tspan fill="url(#airBlue)"> AIR.</tspan>
  </text>
</svg>
"""

FRIDOC_ESPALDA_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="300mm" height="350mm" viewBox="0 0 300 350">
  <defs>
    <linearGradient id="airBlue2" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38C6FF"/>
      <stop offset="100%" stop-color="#0084FF"/>
    </linearGradient>
  </defs>
  <!-- Ondas superiores -->
  <path d="M 135 55 Q 208 20, 286 38 Q 215 38, 145 70 Z" fill="#0084FF"/>
  <path d="M 142 68 Q 208 38, 280 50 Q 215 50, 152 80 Z" fill="#FFFFFF"/>
  <!-- Copo de nieve -->
  <g transform="translate(104, 46)" stroke="#0084FF" stroke-width="4.5" stroke-linecap="round">
    <line x1="0" y1="-24" x2="0" y2="24"/>
    <line x1="-20.8" y1="-12" x2="20.8" y2="12"/>
    <line x1="-20.8" y1="12" x2="20.8" y2="-12"/>
    <path d="M -6,-18 L 0,-12 L 6,-18 M -6,18 L 0,12 L 6,18" fill="none"/>
    <circle cx="0" cy="0" r="6" fill="#FFFFFF" stroke="#0084FF" stroke-width="3.5"/>
  </g>
  <!-- FRIDOC AIR. -->
  <text x="150" y="116" font-family="'Oswald', 'Anton', sans-serif" font-size="52" font-weight="700" font-style="italic" text-anchor="middle"
        stroke="#0066CC" stroke-width="7" stroke-linejoin="round" fill="none">FRIDOC AIR.</text>
  <text x="150" y="116" font-family="'Oswald', 'Anton', sans-serif" font-size="52" font-weight="700" font-style="italic" text-anchor="middle">
    <tspan fill="#FFFFFF">FRIDOC</tspan><tspan fill="url(#airBlue2)"> AIR.</tspan>
  </text>

  <!-- Subtitulo -->
  <text x="150" y="156" font-family="'Freebooter Script', 'Lobster', cursive" font-size="25" fill="#FFFFFF" text-anchor="middle">Tu equipo en las mejores manos</text>
  <path d="M 35 166 Q 150 154, 265 164 Q 150 162, 35 170 Z" fill="#00A6E2"/>

  <!-- WhatsApp 1 -->
  <g transform="translate(52, 206)">
    <circle cx="0" cy="0" r="17" fill="#25D366" stroke="#FFFFFF" stroke-width="2.5"/>
    <path d="M -6 -7 C -8 -5, -7 1, -2 6 C 3 11, 9 10, 10 7 L 7 4 C 6 3, 5 4, 4 5 C 2 4, -1 1, -2 -1 C -1 -2, 0 -3, -1 -4 Z" fill="#FFFFFF"/>
  </g>
  <text x="172" y="216" font-family="'Oswald', sans-serif" font-size="31" font-weight="700" font-style="italic" fill="#FFFFFF" text-anchor="middle">3704614299</text>

  <!-- WhatsApp 2 -->
  <g transform="translate(52, 256)">
    <circle cx="0" cy="0" r="17" fill="#25D366" stroke="#FFFFFF" stroke-width="2.5"/>
    <path d="M -6 -7 C -8 -5, -7 1, -2 6 C 3 11, 9 10, 10 7 L 7 4 C 6 3, 5 4, 4 5 C 2 4, -1 1, -2 -1 C -1 -2, 0 -3, -1 -4 Z" fill="#FFFFFF"/>
  </g>
  <text x="172" y="266" font-family="'Oswald', sans-serif" font-size="31" font-weight="700" font-style="italic" fill="#FFFFFF" text-anchor="middle">3704853243</text>

  <!-- Onda inferior -->
  <path d="M 36 308 Q 145 278, 258 286 Q 145 288, 36 314 Z" fill="#00A6E2"/>
</svg>
"""

# 3. Familia de la Profe (Flork graduado con copa) — 25 x 28 cm (y Body 15 x 15 cm)
def make_profe_svg(titulo: str, width_mm: float = 250, height_mm: float = 280) -> str:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{width_mm}mm" height="{height_mm}mm" viewBox="0 0 250 280">
  <!-- Lineas decorativas arriba -->
  <line x1="22" y1="22" x2="36" y2="28" stroke="#111111" stroke-width="3.2" stroke-linecap="round"/>
  <line x1="18" y1="34" x2="34" y2="36" stroke="#111111" stroke-width="3.2" stroke-linecap="round"/>
  <line x1="228" y1="22" x2="214" y2="28" stroke="#111111" stroke-width="3.2" stroke-linecap="round"/>
  <line x1="232" y1="34" x2="216" y2="36" stroke="#111111" stroke-width="3.2" stroke-linecap="round"/>

  <text x="125" y="34" font-family="'Fredoka One', 'Nunito Black', sans-serif" font-size="25" fill="#111111" text-anchor="middle">{titulo}</text>
  <text x="125" y="64" font-family="'Fredoka One', 'Nunito Black', sans-serif" font-size="26" fill="#111111" text-anchor="middle">de la profe.</text>

  <!-- Corazones rojos -->
  <path d="M 32 104 C 24 94, 40 88, 40 99 C 40 88, 56 94, 48 104 L 40 114 Z" fill="#D41B22"/>
  <path d="M 42 132 C 36 124, 48 120, 48 128 C 48 120, 60 124, 54 132 L 48 140 Z" fill="#D41B22"/>
  <path d="M 196 106 C 188 96, 204 90, 204 101 C 204 90, 220 96, 212 106 L 204 116 Z" fill="#D41B22"/>
  <path d="M 210 176 C 205 169, 215 166, 215 172 C 215 166, 225 169, 220 176 L 215 182 Z" fill="#D41B22"/>

  <!-- Flork cuerpo -->
  <path d="M 60 272 L 62 150 C 64 98, 154 98, 162 150 L 178 272 Z" fill="#FFFFFF" stroke="#111111" stroke-width="4.5" stroke-linejoin="round"/>
  <path d="M 62 150 C 63 130, 74 118, 84 116 L 82 270 L 62 270 Z" fill="#E3E5E8"/>

  <!-- Birrete -->
  <polygon points="115,72 52,96 115,116 178,96" fill="#1B1B1B" stroke="#111111" stroke-width="2.5" stroke-linejoin="round"/>
  <path d="M 80 106 L 80 124 Q 115 134, 150 124 L 150 106 Z" fill="#2A2A2A" stroke="#111111" stroke-width="2.2"/>
  <!-- Borla dorada -->
  <path d="M 115 95 Q 152 94, 168 118" fill="none" stroke="#E0A82E" stroke-width="3" stroke-linecap="round"/>
  <polygon points="168,118 161,134 175,134" fill="#E0A82E" stroke="#996B0F" stroke-width="1.2"/>

  <!-- Lentes negros -->
  <path d="M 88 128 L 160 120 L 158 134 Q 146 144, 134 138 L 128 130 L 122 138 Q 108 144, 92 136 Z" fill="#111111"/>
  <path d="M 96 129 L 116 127 M 136 126 L 154 124" stroke="#555555" stroke-width="1.5" stroke-linecap="round"/>

  <!-- Boca sonrisa -->
  <path d="M 96 150 Q 124 146, 152 150" fill="none" stroke="#111111" stroke-width="3.2" stroke-linecap="round"/>

  <!-- Mano izq ajustando lentes -->
  <path d="M 68 205 Q 72 170, 88 152" fill="none" stroke="#111111" stroke-width="4" stroke-linecap="round"/>
  <circle cx="88" cy="146" r="8" fill="#1B1B1B"/>

  <!-- Mano der sosteniendo copa -->
  <path d="M 164 205 Q 186 196, 192 178" fill="none" stroke="#111111" stroke-width="4" stroke-linecap="round"/>
  <circle cx="192" cy="176" r="7.5" fill="#1B1B1B"/>

  <!-- Copa de vino rojo -->
  <path d="M 176 132 L 210 132 Q 212 164, 193 172 Q 174 164, 176 132 Z" fill="#FFFFFF" stroke="#888888" stroke-width="1.8"/>
  <path d="M 178 148 Q 193 151, 208 148 Q 208 164, 193 169 Q 178 164, 178 148 Z" fill="#B80F1A"/>
  <line x1="193" y1="172" x2="193" y2="202" stroke="#888888" stroke-width="2.5"/>
  <ellipse cx="193" cy="204" rx="14" ry="3.5" fill="#E6E8EB" stroke="#888888" stroke-width="1.5"/>
</svg>
"""

# 4. "Mi 1ra Navidad" Mickey (Body: 16 x 18 cm, 3 unidades)
MICKEY_NAVIDAD_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="160mm" height="180mm" viewBox="0 0 160 180">
  <!-- Estrellas doradas alrededor -->
  <g fill="#F6C827">
    <polygon points="80,10 82.5,16 89,16.5 84,20.5 85.5,27 80,23.5 74.5,27 76,20.5 71,16.5 77.5,16"/>
    <polygon points="34,42 36,47 41.5,47.5 37.3,51 38.5,56.5 34,53.5 29.5,56.5 30.7,51 26.5,47.5 32,47"/>
    <polygon points="24,86 26,91 31.5,91.5 27.3,95 28.5,100.5 24,97.5 19.5,100.5 20.7,95 16.5,91.5 22,91"/>
    <polygon points="34,126 36,131 41.5,131.5 37.3,135 38.5,140.5 34,137.5 29.5,140.5 30.7,135 26.5,131.5 32,131"/>
    <polygon points="126,56 128,61 133.5,61.5 129.3,65 130.5,70.5 126,67.5 121.5,70.5 122.7,65 118.5,61.5 124,61"/>
    <polygon points="136,96 138,101 143.5,101.5 139.3,105 140.5,110.5 136,107.5 131.5,110.5 132.7,105 128.5,101.5 134,101"/>
    <polygon points="126,134 128,139 133.5,139.5 129.3,143 130.5,148.5 126,145.5 121.5,148.5 122.7,143 118.5,139.5 124,139"/>
    <polygon points="80,156 82,161 87.5,161.5 83.3,165 84.5,170.5 80,167.5 75.5,170.5 76.7,165 72.5,161.5 78,161"/>
  </g>

  <!-- Orejas de Mickey -->
  <circle cx="52" cy="40" r="17" fill="#111111"/>
  <circle cx="108" cy="40" r="17" fill="#111111"/>

  <!-- Numero 1 rojo con borde negro -->
  <path d="M 62 46 L 94 46 L 94 114 L 106 114 L 106 130 L 54 130 L 54 114 L 68 114 L 68 62 L 54 62 L 54 48 Z"
        fill="#D61F26" stroke="#111111" stroke-width="2.2" stroke-linejoin="round"/>
  <!-- Botones negros -->
  <circle cx="81" cy="68" r="2.8" fill="#111111"/>
  <circle cx="81" cy="76" r="2.8" fill="#111111"/>
  <circle cx="81" cy="84" r="2.8" fill="#111111"/>
  <!-- Cinturon -->
  <rect x="67" y="92" width="28" height="7" fill="#111111"/>
  <rect x="74" y="90" width="14" height="11" rx="1.5" fill="#F6C827" stroke="#111111" stroke-width="1.5"/>
  <rect x="77.5" y="93" width="7" height="5" fill="#D61F26" stroke="#111111" stroke-width="1"/>

  <!-- Gorro de Papa Noel arriba del 1 -->
  <path d="M 55 46 Q 80 20, 114 38 Q 124 44, 128 54 L 116 54 Q 108 42, 82 42 Z" fill="#D61F26" stroke="#111111" stroke-width="2"/>
  <path d="M 52 48 Q 80 35, 112 48 Q 112 56, 104 56 Q 80 46, 56 56 Q 48 56, 52 48 Z" fill="#FFFFFF" stroke="#111111" stroke-width="2"/>
  <circle cx="128" cy="54" r="6" fill="#FFFFFF" stroke="#111111" stroke-width="1.8"/>

  <!-- Textos "Mi", "ra", "Navidad" -->
  <text x="54" y="92" font-family="'Fredoka One', 'Nunito Black', sans-serif" font-size="17" fill="#111111" text-anchor="middle">Mi</text>
  <text x="108" y="98" font-family="'Fredoka One', 'Nunito Black', sans-serif" font-size="16" fill="#111111" text-anchor="middle">ra</text>
  <text x="80" y="150" font-family="'Fredoka One', 'Nunito Black', sans-serif" font-size="22" fill="#111111" text-anchor="middle">Navidad</text>
</svg>
"""

# 5. 18 Nombres Escuelita Biblica en Fredoka One (chico: ~8-10 cm ancho x 3 cm alto, azul marino con borde blanco)
NOMBRES_ESCUELITA = [
    "Alison", "VICKY", "YAHIR", "AMBAR", "ROMENEYA", "BASTIAN",
    "MARIBEL", "ENZO", "IAN", "ORIANA", "EIMI", "YOSELIN",
    "SELENA", "ABIGAIL", "TERESA", "ROCIO", "CRISTINA", "WALTER"
]


def make_nombre_svg(nombre: str) -> str:
    w_mm = max(70.0, len(nombre) * 13.5 + 16)
    h_mm = 30.0
    cx = w_mm / 2.0
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm}mm" height="{h_mm}mm" viewBox="0 0 {w_mm} {h_mm}">
  <text x="{cx}" y="20" font-family="'Fredoka One', 'Baloo Thambi', sans-serif" font-size="17" text-anchor="middle"
        stroke="#FFFFFF" stroke-width="2.4" stroke-linejoin="round" fill="none">{nombre}</text>
  <text x="{cx}" y="20" font-family="'Fredoka One', 'Baloo Thambi', sans-serif" font-size="17" text-anchor="middle"
        fill="#0D2B6B">{nombre}</text>
  <path d="M {cx - w_mm*0.32:.1f} 24 Q {cx:.1f} 22, {cx + w_mm*0.32:.1f} 24" fill="none" stroke="#F6B81D" stroke-width="2.2" stroke-linecap="round"/>
</svg>
""", w_mm, h_mm


if __name__ == "__main__":
    export_svg("af-logo-30x30.svg", AF_LOGO_SVG, "af-logo-30x30cm-300dpi.png", 300, 300)
    export_svg("fridoc-air-pecho.svg", FRIDOC_PECHO_SVG, "fridoc-air-pecho-10x4.5cm-300dpi.png", 100, 45)
    export_svg("fridoc-air-espalda.svg", FRIDOC_ESPALDA_SVG, "fridoc-air-espalda-30x35cm-300dpi.png", 300, 350)

    for slug, titulo in [
        ("papa", "Papá"),
        ("mama", "Mamá"),
        ("hermana", "Hermana"),
        ("hermano", "Hermano"),
        ("sobrina", "Sobrina"),
        ("sobrino", "Sobrino"),
    ]:
        export_svg(f"profe-{slug}.svg", make_profe_svg(titulo, 250, 280), f"profe-{slug}-25x28cm-300dpi.png", 250, 280)

    export_svg("profe-sobrino-body.svg", make_profe_svg("Sobrino", 150, 150), "profe-sobrino-body-15x15cm-300dpi.png", 150, 150)
    export_svg("mi-1ra-navidad-mickey.svg", MICKEY_NAVIDAD_SVG, "mi-1ra-navidad-mickey-body-16x18cm-300dpi.png", 160, 180)

    for n in NOMBRES_ESCUELITA:
        svg_str, wm, hm = make_nombre_svg(n)
        safe = n.lower()
        export_svg(f"nombre-{safe}.svg", svg_str, f"escuelita-nombre-{safe}-300dpi.png", wm, hm)
