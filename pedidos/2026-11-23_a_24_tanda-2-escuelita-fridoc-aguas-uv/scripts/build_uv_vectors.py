#!/usr/bin/env python3
"""Genera los diseños vectoriales SVG -> PNG 300 DPI para la carpeta tanda-2/output/uv/."""

import os
import shutil
import subprocess
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_UV = os.path.join(BASE, "src", "uv")
OUT_UV = os.path.join(BASE, "output", "uv")
ROOT_OUT_VAJILLA = os.path.join(os.path.dirname(BASE), "output", "platos-copas-vasos")

os.makedirs(SRC_UV, exist_ok=True)
os.makedirs(OUT_UV, exist_ok=True)

DPI = 300


def export_svg(svg_name: str, svg_content: str, png_name: str, width_mm: float, height_mm: float):
    svg_path = os.path.join(SRC_UV, svg_name)
    png_path = os.path.join(OUT_UV, png_name)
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


# 1. Flork "Por favor espere / instalando mi paciencia" (Taza: 85 x 110 mm)
FLORK_PACIENCIA_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="85mm" height="110mm" viewBox="0 0 85 110">
  <style>
    .t { font-family: 'Fredoka One', 'Nunito Black', sans-serif; font-weight: 900; fill: #111111; text-anchor: middle; }
  </style>
  <text x="42.5" y="13" font-size="9.5" class="t">Por favor</text>
  <text x="42.5" y="23" font-size="9.5" class="t">espere</text>

  <!-- Barra de carga -->
  <rect x="10" y="26.5" width="65" height="7" rx="1.2" fill="#FFFFFF" stroke="#111111" stroke-width="1.1"/>
  <rect x="12" y="28" width="3.8" height="4" rx="0.5" fill="#1B8A2F"/>
  <rect x="17" y="28" width="3.8" height="4" rx="0.5" fill="#1B8A2F"/>
  <rect x="22" y="28" width="3.8" height="4" rx="0.5" fill="#1B8A2F"/>
  <rect x="27" y="28" width="3.8" height="4" rx="0.5" fill="#1B8A2F"/>
  <rect x="32" y="28" width="3.8" height="4" rx="0.5" fill="#1B8A2F"/>
  <rect x="37" y="28" width="3.8" height="4" rx="0.5" fill="#1B8A2F"/>
  <rect x="42" y="28" width="3.8" height="4" rx="0.5" fill="#1B8A2F"/>

  <text x="42.5" y="43.5" font-size="9" class="t">instalando</text>
  <text x="42.5" y="53" font-size="9" class="t">mi paciencia</text>

  <!-- Flork rezando -->
  <path d="M 19 109 C 19 82, 23 58, 43 57 C 58 56, 67 64, 65 73 C 64 76, 61 77, 58 77 L 61 109 Z"
        fill="#FFFFFF" stroke="#111111" stroke-width="1.9" stroke-linejoin="round"/>
  <!-- Ojos cerrados -->
  <line x1="43" y1="68" x2="47.5" y2="68" stroke="#111111" stroke-width="1.5" stroke-linecap="round"/>
  <line x1="56" y1="68" x2="60.5" y2="68" stroke="#111111" stroke-width="1.5" stroke-linecap="round"/>
  <!-- Boca -->
  <path d="M 41 74 L 62 74" stroke="#111111" stroke-width="1.5" stroke-linecap="round"/>
  <!-- Manos rezando -->
  <path d="M 29 91 L 41 99 L 44 86 L 47 99 L 58 91" fill="none" stroke="#111111" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""

# 2. Flork "ERROR DE APLICACION / NO FUE POSIBLE / INTENTE DE NUEVO" (Taza: 85 x 105 mm)
FLORK_ERROR_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="85mm" height="105mm" viewBox="0 0 85 105">
  <!-- Ventana de error -->
  <rect x="8" y="6" width="69" height="29" rx="1.5" fill="#D9DADC" stroke="#B0B2B5" stroke-width="0.6"/>
  <path d="M 8 7.5 Q 8 6 9.5 6 L 75.5 6 Q 77 6 77 7.5 L 77 13 L 8 13 Z" fill="#C92127"/>
  <text x="12" y="10.8" font-family="'Oswald', sans-serif" font-size="3.9" font-weight="600" fill="#FFFFFF">ERROR DE APLICACIÓN</text>
  <!-- Botones ventana -->
  <line x1="60" y1="9.5" x2="63" y2="9.5" stroke="#FFFFFF" stroke-width="0.7"/>
  <rect x="65.5" y="7.8" width="3.2" height="3.2" fill="none" stroke="#FFFFFF" stroke-width="0.6"/>
  <line x1="71" y1="7.8" x2="74" y2="10.8" stroke="#FFFFFF" stroke-width="0.7"/>
  <line x1="74" y1="7.8" x2="71" y2="10.8" stroke="#FFFFFF" stroke-width="0.7"/>

  <!-- Circulo rojo con X -->
  <circle cx="17" cy="22" r="5.2" fill="#C92127"/>
  <line x1="14.7" y1="19.7" x2="19.3" y2="24.3" stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round"/>
  <line x1="19.3" y1="19.7" x2="14.7" y2="24.3" stroke="#FFFFFF" stroke-width="1.6" stroke-linecap="round"/>

  <text x="48" y="24.5" font-family="'Oswald', sans-serif" font-size="7.2" font-weight="600" fill="#222222" text-anchor="middle">NO FUE POSIBLE</text>
  <rect x="47" y="27.5" width="26" height="5" rx="0.8" fill="#C92127"/>
  <text x="60" y="31.2" font-family="'Oswald', sans-serif" font-size="3.3" font-weight="600" fill="#FFFFFF" text-anchor="middle">INTENTE DE NUEVO</text>

  <!-- Flork gritando -->
  <path d="M 22 104 L 25 60 C 26 42, 57 42, 59 60 L 63 104 Z"
        fill="#FFFFFF" stroke="#111111" stroke-width="2" stroke-linejoin="round"/>
  <!-- Ojos -->
  <circle cx="34" cy="48" r="1.7" fill="#111111"/>
  <circle cx="49" cy="48" r="1.7" fill="#111111"/>
  <!-- Boca gritando -->
  <path d="M 30 74 C 30 50, 52 50, 53 74 Z" fill="#FFFFFF" stroke="#111111" stroke-width="1.9" stroke-linejoin="round"/>
  <path d="M 34 73.5 C 36 68, 41 68, 42 71 C 43 68, 48 68, 50 73.5" fill="none" stroke="#111111" stroke-width="1.6" stroke-linecap="round"/>
  <!-- Brazos jalando pelo -->
  <path d="M 24 79 L 13 77 L 19 59" fill="none" stroke="#111111" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M 60 79 L 71 77 L 64 59" fill="none" stroke="#111111" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
  <!-- Mechones de pelo -->
  <path d="M 30 49 L 12 72 M 31 50 L 10 69 M 29 51 L 14 75" stroke="#111111" stroke-width="1.4" stroke-linecap="round"/>
  <path d="M 54 49 L 72 72 M 53 50 L 74 69 M 55 51 L 70 75" stroke="#111111" stroke-width="1.4" stroke-linecap="round"/>
</svg>
"""

# 3. "YO SIN MI CARA DE CULO perderia EL ENCANTO" (Taza: 85 x 95 mm)
CARA_DE_CULO_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="85mm" height="95mm" viewBox="0 0 85 95">
  <!-- Linea superior + sello YO -->
  <line x1="18" y1="11" x2="34" y2="11" stroke="#111111" stroke-width="0.9"/>
  <line x1="51" y1="11" x2="67" y2="11" stroke="#111111" stroke-width="0.9"/>
  <circle cx="42.5" cy="11" r="6" fill="#111111"/>
  <circle cx="42.5" cy="11" r="4.8" fill="none" stroke="#FFFFFF" stroke-width="0.4"/>
  <text x="42.5" y="13" font-family="'Lora', serif" font-size="5.5" font-weight="700" fill="#FFFFFF" text-anchor="middle">YO</text>

  <text x="42.5" y="29" font-family="'Lora', serif" font-size="11.5" font-weight="700" fill="#111111" text-anchor="middle">SIN MI</text>

  <!-- Ovalo / Capsula negra -->
  <rect x="6" y="33" width="73" height="27" rx="13.5" fill="none" stroke="#111111" stroke-width="1.1"/>
  <rect x="8.2" y="35.2" width="68.6" height="22.6" rx="11.3" fill="#111111"/>
  <text x="42.5" y="45.2" font-family="'Poppins', sans-serif" font-size="8.8" font-weight="800" fill="#FFFFFF" text-anchor="middle">CARA</text>
  <text x="42.5" y="54.8" font-family="'Poppins', sans-serif" font-size="8.8" font-weight="800" fill="#FFFFFF" text-anchor="middle">DE CULO</text>

  <text x="42.5" y="71" font-family="'Fredoka One', 'Nunito Black', sans-serif" font-size="10.5" fill="#B81D24" text-anchor="middle">perdería</text>
  <text x="42.5" y="81.5" font-family="'Lora', serif" font-size="8.8" font-weight="700" fill="#111111" text-anchor="middle">EL ENCANTO</text>

  <!-- Linea inferior + estrella -->
  <line x1="18" y1="88" x2="35" y2="88" stroke="#111111" stroke-width="0.9"/>
  <line x1="50" y1="88" x2="67" y2="88" stroke="#111111" stroke-width="0.9"/>
  <polygon points="42.5,84 43.8,86.8 46.8,87.1 44.5,89.1 45.2,92 42.5,90.4 39.8,92 40.5,89.1 38.2,87.1 41.2,86.8" fill="#111111"/>
</svg>
"""

# 4. Flork "A veces VIBORAS! / Pero siempre VENENOSAS!!" (Taza envolvente: 195 x 90 mm)
VIBORAS_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="195mm" height="90mm" viewBox="0 0 195 90">
  <style>
    .t { font-family: 'Fredoka One', 'Nunito Black', sans-serif; font-weight: 900; fill: #111111; text-anchor: middle; }
  </style>
  <!-- LADO IZQUIERDO -->
  <text x="46" y="13" font-size="8" class="t">A veces VIBORAS!</text>
  <!-- Flork 1 -->
  <path d="M 18 45 L 18 28 C 18 19, 36 19, 36 28 L 36 45" fill="#FFFFFF" stroke="#111111" stroke-width="1.3"/>
  <circle cx="23" cy="24" r="1" fill="#111111"/><circle cx="31" cy="24" r="1" fill="#111111"/>
  <path d="M 24 27 Q 27 29 30 27" fill="none" stroke="#111111" stroke-width="1"/>
  <circle cx="20" cy="21" r="2.2" fill="#F7B7D2" stroke="#111111" stroke-width="0.6"/>
  <path d="M 20 43 L 26 36 L 28 43 M 34 43 L 28 36" fill="none" stroke="#111111" stroke-width="1.1"/>
  <!-- Flork 2 -->
  <path d="M 52 45 L 52 28 C 52 19, 70 19, 70 28 L 70 45" fill="#FFFFFF" stroke="#111111" stroke-width="1.3"/>
  <path d="M 52 33 Q 61 36 70 33 L 70 40 Q 61 42 52 40 Z" fill="#F7B7D2"/>
  <circle cx="57" cy="24" r="1" fill="#111111"/><circle cx="65" cy="24" r="1" fill="#111111"/>
  <path d="M 58 27 Q 61 29 64 27" fill="none" stroke="#111111" stroke-width="1"/>
  <circle cx="68" cy="21" r="2.2" fill="#F7B7D2" stroke="#111111" stroke-width="0.6"/>
  <path d="M 52 37 L 44 27 M 70 37 L 78 27" fill="none" stroke="#111111" stroke-width="1.1" stroke-linecap="round"/>

  <!-- Viboras verdes -->
  <path d="M 14 59 C 14 51, 22 51, 22 59 C 22 66, 30 66, 30 59 C 30 51, 38 51, 38 59" fill="none" stroke="#2D8B37" stroke-width="3.2" stroke-linecap="round"/>
  <path d="M 24 70 C 24 63, 31 63, 31 70 C 31 76, 39 76, 39 70 C 39 63, 46 63, 46 70" fill="none" stroke="#2D8B37" stroke-width="2.8" stroke-linecap="round"/>
  <!-- Alacranes rojos estilizados -->
  <g stroke="#D92027" fill="#D92027" stroke-width="1.3" stroke-linecap="round">
    <ellipse cx="58" cy="59" rx="2.5" ry="4.5"/>
    <path d="M 58 54 C 54 49, 58 46, 61 48" fill="none" stroke-width="1.6"/>
    <path d="M 55 57 L 51 54 M 61 57 L 65 54 M 55 60 L 52 62 M 61 60 L 64 62" fill="none"/>
    <ellipse cx="72" cy="68" rx="2" ry="3.8"/>
    <path d="M 72 64 C 69 60, 72 58, 75 59" fill="none" stroke-width="1.4"/>
    <path d="M 69 67 L 66 65 M 75 67 L 78 65" fill="none"/>
  </g>
  <text x="46" y="84" font-size="7.2" class="t">A veces ALACRANES...</text>

  <!-- LADO DERECHO -->
  <text x="148" y="12" font-size="8.2" class="t">Pero siempre</text>
  <text x="148" y="21" font-size="8.2" class="t">VENENOSAS!!</text>

  <!-- Flork diablita izq -->
  <path d="M 118 66 L 118 40 C 118 29, 138 29, 138 40 L 138 66 Z" fill="#FFFFFF" stroke="#111111" stroke-width="1.3"/>
  <path d="M 122 32 C 120 27, 123 24, 125 26 L 125 31 Z" fill="#E3242B"/>
  <path d="M 134 32 C 136 27, 133 24, 131 26 L 131 31 Z" fill="#E3242B"/>
  <path d="M 118 52 Q 108 48 104 40" fill="none" stroke="#E3242B" stroke-width="1.3"/>
  <polygon points="104,40 107,42 103,44" fill="#E3242B"/>
  <circle cx="129" cy="37" r="1" fill="#111111"/><circle cx="135" cy="37" r="1" fill="#111111"/>
  <path d="M 128 41 Q 132 43 135 41" fill="none" stroke="#111111" stroke-width="1"/>
  <path d="M 124 66 L 124 72 M 133 66 L 133 72" stroke="#111111" stroke-width="1.3"/>

  <!-- Flork diablita der -->
  <path d="M 156 66 L 156 40 C 156 29, 176 29, 176 40 L 176 66 Z" fill="#FFFFFF" stroke="#111111" stroke-width="1.3"/>
  <path d="M 160 32 C 158 27, 161 24, 163 26 L 163 31 Z" fill="#E3242B"/>
  <path d="M 172 32 C 174 27, 171 24, 169 26 L 169 31 Z" fill="#E3242B"/>
  <path d="M 176 52 Q 186 48 190 40" fill="none" stroke="#E3242B" stroke-width="1.3"/>
  <polygon points="190,40 187,42 191,44" fill="#E3242B"/>
  <circle cx="159" cy="37" r="1" fill="#111111"/><circle cx="165" cy="37" r="1" fill="#111111"/>
  <path d="M 159 41 Q 163 43 166 41" fill="none" stroke="#111111" stroke-width="1"/>
  <path d="M 161 66 L 161 72 M 170 66 L 170 72" stroke="#111111" stroke-width="1.3"/>

  <text x="148" y="84" font-size="9.5" class="t">SIEMPRE...</text>
</svg>
"""

# 5. Copas: "La vida se mide en momentos como éste" (65 x 65 mm)
COPA_VIDA_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="65mm" height="65mm" viewBox="0 0 65 65">
  <text x="32.5" y="16" font-family="'Freebooter Script', 'BrockScript', cursive" font-size="13" fill="#111111" text-anchor="middle">La vida</text>
  <text x="32.5" y="27" font-family="'Freebooter Script', 'BrockScript', cursive" font-size="9" fill="#111111" text-anchor="middle">se mide</text>
  <text x="32.5" y="40" font-family="'Freebooter Script', 'BrockScript', cursive" font-size="12.5" fill="#111111" text-anchor="middle">en momentos</text>
  <text x="32.5" y="52" font-family="'Nunito', sans-serif" font-size="7.5" font-weight="700" fill="#111111" text-anchor="middle">como éste</text>
  <!-- Flechitas decorativas -->
  <path d="M 5 50 L 14 50 M 11.5 48.5 L 14 50 L 11.5 51.5" stroke="#111111" stroke-width="0.9" fill="none" stroke-linecap="round"/>
  <path d="M 60 50 L 51 50 M 53.5 48.5 L 51 50 L 53.5 51.5" stroke="#111111" stroke-width="0.9" fill="none" stroke-linecap="round"/>
</svg>
"""

# 6. Copas Par 1: "LA magia DE conectar" / "Y LA suerte DE coincidir" (65 x 65 mm c/u)
COPA_MAGIA_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="65mm" height="65mm" viewBox="0 0 65 65">
  <text x="32.5" y="15" font-family="'Bebas Neue', 'Oswald', sans-serif" font-size="10" fill="#111111" text-anchor="middle">LA</text>
  <text x="32.5" y="29" font-family="'Freebooter Script', cursive" font-size="14" fill="#111111" text-anchor="middle">magia</text>
  <text x="32.5" y="40" font-family="'Bebas Neue', 'Oswald', sans-serif" font-size="9.5" fill="#111111" text-anchor="middle">DE</text>
  <text x="32.5" y="54" font-family="'Freebooter Script', cursive" font-size="13.5" fill="#111111" text-anchor="middle">conectar</text>
</svg>
"""

COPA_SUERTE_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="65mm" height="65mm" viewBox="0 0 65 65">
  <text x="32.5" y="15" font-family="'Bebas Neue', 'Oswald', sans-serif" font-size="10" fill="#111111" text-anchor="middle">Y LA</text>
  <text x="32.5" y="29" font-family="'Freebooter Script', cursive" font-size="14" fill="#111111" text-anchor="middle">suerte</text>
  <text x="32.5" y="40" font-family="'Bebas Neue', 'Oswald', sans-serif" font-size="9.5" fill="#111111" text-anchor="middle">DE</text>
  <text x="32.5" y="54" font-family="'Freebooter Script', cursive" font-size="13.5" fill="#111111" text-anchor="middle">coincidir</text>
</svg>
"""

# 7. Copas Par 2: "por las aventuras que nos esperan" / "y los brindis que nos quedan" (65 x 65 mm c/u)
COPA_AVENTURAS_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="65mm" height="65mm" viewBox="0 0 65 65">
  <text x="32.5" y="13" font-family="'Nunito', sans-serif" font-size="7" font-weight="700" fill="#111111" text-anchor="middle">por las</text>
  <text x="32.5" y="25" font-family="'Freebooter Script', cursive" font-size="12" fill="#111111" text-anchor="middle">aventuras</text>
  <text x="32.5" y="34" font-family="'Nunito', sans-serif" font-size="7" font-weight="700" fill="#111111" text-anchor="middle">que nos</text>
  <text x="32.5" y="45" font-family="'Freebooter Script', cursive" font-size="12" fill="#111111" text-anchor="middle">esperan</text>
  <!-- Corazon y avion -->
  <path d="M 18 55 C 14 50, 21 48, 21 53 C 21 48, 28 50, 24 55 L 21 58 Z" fill="none" stroke="#111111" stroke-width="1"/>
  <path d="M 24 56 Q 34 59 42 53" fill="none" stroke="#111111" stroke-width="1"/>
  <polygon points="42,53 48,50 45,54 49,56 44,55 43,58" fill="#111111"/>
</svg>
"""

COPA_BRINDIS_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="65mm" height="65mm" viewBox="0 0 65 65">
  <text x="32.5" y="13" font-family="'Nunito', sans-serif" font-size="7" font-weight="700" fill="#111111" text-anchor="middle">y los</text>
  <text x="32.5" y="25" font-family="'Freebooter Script', cursive" font-size="12" fill="#111111" text-anchor="middle">brindis</text>
  <text x="32.5" y="34" font-family="'Nunito', sans-serif" font-size="7" font-weight="700" fill="#111111" text-anchor="middle">que nos</text>
  <text x="32.5" y="45" font-family="'Freebooter Script', cursive" font-size="12" fill="#111111" text-anchor="middle">quedan</text>
  <!-- Dos copas brindando -->
  <path d="M 24 52 L 29 50 L 31 55 Q 28 57 25 56 Z" fill="#111111"/>
  <line x1="27.5" y1="56" x2="26.5" y2="61" stroke="#111111" stroke-width="1"/>
  <line x1="24.5" y1="61" x2="28.5" y2="61" stroke="#111111" stroke-width="1"/>
  <path d="M 41 52 L 36 50 L 34 55 Q 37 57 40 56 Z" fill="#111111"/>
  <line x1="37.5" y1="56" x2="38.5" y2="61" stroke="#111111" stroke-width="1"/>
  <line x1="36.5" y1="61" x2="40.5" y2="61" stroke="#111111" stroke-width="1"/>
  <line x1="32.5" y1="47" x2="32.5" y2="49" stroke="#111111" stroke-width="0.8"/>
  <line x1="30" y1="48" x2="31" y2="49.5" stroke="#111111" stroke-width="0.8"/>
  <line x1="35" y1="48" x2="34" y2="49.5" stroke="#111111" stroke-width="0.8"/>
</svg>
"""

# 8. Copa "Familia Alvarez" (70 x 75 mm)
FAMILIA_ALVAREZ_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="70mm" height="75mm" viewBox="0 0 70 75">
  <!-- Arbolito arriba -->
  <polygon points="35,7 28,17 42,17" fill="#1B7A34"/>
  <polygon points="35,12 26,22 44,22" fill="#146328"/>
  <rect x="33.5" y="22" width="3" height="2.5" fill="#6E3B1A"/>
  <polygon points="35,2.5 36,5 38.5,5 36.5,6.5 37.3,9 35,7.5 32.7,9 33.5,6.5 31.5,5 34,5" fill="#F4C430"/>

  <!-- Texto Familia Alvarez -->
  <text x="35" y="38" font-family="'Freebooter Script', 'Lobster', cursive" font-size="14" fill="#111111" text-anchor="middle">Familia</text>
  <text x="35" y="53" font-family="'Freebooter Script', 'Lobster', cursive" font-size="15.5" fill="#D41B22" text-anchor="middle">Alvarez</text>

  <!-- Corazones -->
  <path d="M 11 39 C 9 36, 13 35, 13 38 C 13 35, 17 36, 15 39 L 13 42 Z" fill="#D41B22"/>
  <path d="M 55 44 C 53 41, 57 40, 57 43 C 57 40, 61 41, 59 44 L 57 47 Z" fill="#D41B22"/>

  <!-- Ramas inferiores -->
  <path d="M 27 63 Q 15 60 11 49" fill="none" stroke="#1B7A34" stroke-width="1.3" stroke-linecap="round"/>
  <path d="M 43 63 Q 55 60 59 49" fill="none" stroke="#1B7A34" stroke-width="1.3" stroke-linecap="round"/>
  <ellipse cx="14" cy="54" rx="2.2" ry="1.1" transform="rotate(-30 14 54)" fill="#1B7A34"/>
  <ellipse cx="19" cy="58" rx="2.2" ry="1.1" transform="rotate(-15 19 58)" fill="#1B7A34"/>
  <ellipse cx="56" cy="54" rx="2.2" ry="1.1" transform="rotate(30 56 54)" fill="#1B7A34"/>
  <ellipse cx="51" cy="58" rx="2.2" ry="1.1" transform="rotate(15 51 58)" fill="#1B7A34"/>

  <!-- Moño rojo -->
  <path d="M 35 63 L 23 57 Q 20 63 23 68 Z" fill="#D41B22" stroke="#7A0B10" stroke-width="0.6"/>
  <path d="M 35 63 L 47 57 Q 50 63 47 68 Z" fill="#D41B22" stroke="#7A0B10" stroke-width="0.6"/>
  <polygon points="33,64 26,73 31,72 34,65" fill="#B51218"/>
  <polygon points="37,64 44,73 39,72 36,65" fill="#B51218"/>
  <rect x="32.5" y="60.5" width="5" height="5" rx="1.5" fill="#E3242B" stroke="#7A0B10" stroke-width="0.6"/>
</svg>
"""

# 9. Taza "Mi primer Año / Luciana" (90 x 85 mm)
LUCIANA_SVG = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="90mm" height="85mm" viewBox="0 0 90 85">
  <text x="45" y="28" font-family="'Freebooter Script', cursive" font-size="14" fill="#D84A7E" text-anchor="middle">Mi primer Año</text>
  <text x="45" y="54" font-family="'Fredoka One', 'Nunito Black', sans-serif" font-size="16" fill="#2B2B2B" text-anchor="middle">Luciana</text>
  <polygon points="45,62 46.5,65.5 50.2,65.8 47.4,68.2 48.2,71.8 45,69.8 41.8,71.8 42.6,68.2 39.8,65.8 43.5,65.5" fill="#F4C430"/>
  <polygon points="25,65 26,67 28,67.2 26.5,68.5 27,70.5 25,69.5 23,70.5 23.5,68.5 22,67.2 24,67" fill="#F4C430"/>
  <polygon points="65,65 66,67 68,67.2 66.5,68.5 67,70.5 65,69.5 63,70.5 63.5,68.5 62,67.2 64,67" fill="#F4C430"/>
</svg>
"""

if __name__ == "__main__":
    export_svg("taza-flork-paciencia.svg", FLORK_PACIENCIA_SVG, "taza-flork-paciencia-8.5x11cm-300dpi.png", 85, 110)
    export_svg("taza-flork-error.svg", FLORK_ERROR_SVG, "taza-flork-error-8.5x10.5cm-300dpi.png", 85, 105)
    export_svg("taza-cara-de-culo.svg", CARA_DE_CULO_SVG, "taza-cara-de-culo-8.5x9.5cm-300dpi.png", 85, 95)
    export_svg("taza-flork-viboras.svg", VIBORAS_SVG, "taza-flork-viboras-19.5x9cm-300dpi.png", 195, 90)
    export_svg("copa-vida-momentos.svg", COPA_VIDA_SVG, "copa-vida-momentos-6.5x6.5cm-300dpi.png", 65, 65)
    export_svg("copa-magia-conectar.svg", COPA_MAGIA_SVG, "copa-magia-conectar-6.5x6.5cm-300dpi.png", 65, 65)
    export_svg("copa-suerte-coincidir.svg", COPA_SUERTE_SVG, "copa-suerte-coincidir-6.5x6.5cm-300dpi.png", 65, 65)
    export_svg("copa-aventuras-esperan.svg", COPA_AVENTURAS_SVG, "copa-aventuras-esperan-6.5x6.5cm-300dpi.png", 65, 65)
    export_svg("copa-brindis-quedan.svg", COPA_BRINDIS_SVG, "copa-brindis-quedan-6.5x6.5cm-300dpi.png", 65, 65)
    export_svg("copa-familia-alvarez.svg", FAMILIA_ALVAREZ_SVG, "copa-familia-alvarez-7x7.5cm-300dpi.png", 70, 75)
    export_svg("taza-mi-primer-ano-luciana.svg", LUCIANA_SVG, "taza-mi-primer-ano-luciana-9x8.5cm-300dpi.png", 90, 85)

    # Copiar los 4 platos navideños ya generados de Tanda 1
    for p in ["plato-muneco-navidad-19cm-300dpi.png", "plato-papa-noel-navidad-19cm-300dpi.png",
              "plato-arbol-navidad-19cm-300dpi.png", "plato-corona-navidad-19cm-300dpi.png"]:
        src = os.path.join(ROOT_OUT_VAJILLA, p)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(OUT_UV, p))
            print(f"COPIED {p} -> output/uv/")
