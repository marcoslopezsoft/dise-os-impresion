#!/usr/bin/env python3
"""
Genera diseños navideños premium en SVG vectorial puro (con sombreado 3D,
gradientes metálicos dorados, esferas brillantes, pinos detallados y campanas)
exportados a 300 DPI en `output/platos-copas-vasos/`.
"""
import math
import os
import subprocess
from PIL import Image

BASE_DIR = "/home/j4ckp0t/Proyectos/diseños-impresion"
SRC_DIR = os.path.join(BASE_DIR, "src", "platos-copas-vasos")
OUT_DIR = os.path.join(BASE_DIR, "output", "platos-copas-vasos")

os.makedirs(SRC_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)

DPI = 300

COMMON_DEFS = """
  <defs>
    <linearGradient id="gold" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#FFF5B8"/>
      <stop offset="30%" stop-color="#F6CE55"/>
      <stop offset="70%" stop-color="#C88E14"/>
      <stop offset="100%" stop-color="#8A5605"/>
    </linearGradient>
    <radialGradient id="baubleRed" cx="35%" cy="30%" r="65%">
      <stop offset="0%" stop-color="#FF7582"/>
      <stop offset="35%" stop-color="#D91E2E"/>
      <stop offset="85%" stop-color="#8A0B15"/>
      <stop offset="100%" stop-color="#59050B"/>
    </radialGradient>
    <radialGradient id="baubleGold" cx="35%" cy="30%" r="65%">
      <stop offset="0%" stop-color="#FFF8CC"/>
      <stop offset="35%" stop-color="#F5C542"/>
      <stop offset="85%" stop-color="#B87A0B"/>
      <stop offset="100%" stop-color="#784B04"/>
    </radialGradient>
    <radialGradient id="berryRed" cx="32%" cy="28%" r="65%">
      <stop offset="0%" stop-color="#FF8A95"/>
      <stop offset="45%" stop-color="#C81E2B"/>
      <stop offset="100%" stop-color="#6E0912"/>
    </radialGradient>
    <linearGradient id="pineDark" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#2B7A4B"/>
      <stop offset="100%" stop-color="#113D23"/>
    </linearGradient>
    <linearGradient id="pineLight" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#3DA366"/>
      <stop offset="100%" stop-color="#1A5934"/>
    </linearGradient>
    <linearGradient id="redVelvet" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#E83342"/>
      <stop offset="55%" stop-color="#B81624"/>
      <stop offset="100%" stop-color="#6E0912"/>
    </linearGradient>
    <linearGradient id="wineGold" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFF3B0" stop-opacity="0.95"/>
      <stop offset="50%" stop-color="#F5C542" stop-opacity="0.90"/>
      <stop offset="100%" stop-color="#C88E14" stop-opacity="0.92"/>
    </linearGradient>
  </defs>
"""


def star_pts(cx, cy, r_out, r_in, n=5, rot=-90):
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i * 180.0 / n)
        pts.append(f"{cx + r * math.cos(a):.2f},{cy + r * math.sin(a):.2f}")
    return " ".join(pts)


def bauble_3d(cx, cy, r, kind="Red", string_len=0):
    g = [f'<g>']
    if string_len > 0:
        g.append(f'  <line x1="{cx}" y1="{cy-r-string_len}" x2="{cx}" y2="{cy-r}" stroke="url(#gold)" stroke-width="0.9"/>')
    # Casquillo dorado
    g.append(f'  <rect x="{cx-r*0.24:.2f}" y="{cy-r-r*0.24:.2f}" width="{r*0.48:.2f}" height="{r*0.28:.2f}" rx="0.8" fill="url(#gold)" stroke="#6E4504" stroke-width="0.4"/>')
    # Esfera 3D
    g.append(f'  <circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#bauble{kind})" stroke="#4A0A0E" stroke-width="0.5"/>')
    # Reflejo especular
    g.append(f'  <ellipse cx="{cx-r*0.32:.2f}" cy="{cy-r*0.32:.2f}" rx="{r*0.22:.2f}" ry="{r*0.13:.2f}" fill="#FFFFFF" opacity="0.72" transform="rotate(-35 {cx-r*0.32:.2f} {cy-r*0.32:.2f})"/>')
    g.append('</g>')
    return "\n".join(g)


def holly_rich(cx, cy, angle_deg, scale=1.0):
    g = [f'<g transform="translate({cx:.2f},{cy:.2f}) rotate({angle_deg:.1f}) scale({scale:.3f})">']
    for rot, fill in [(-32, "url(#pineDark)"), (32, "url(#pineLight)")]:
        g.append(
            f'  <path d="M 0,0 C 4,-6 11,-6 16,-11 C 14,-3 18,0 13,5 C 7,6 4,4 0,0 Z" '
            f'fill="{fill}" stroke="#0B2917" stroke-width="0.6" transform="rotate({rot})"/>'
        )
        g.append(f'  <line x1="1" y1="0" x2="12" y2="-4" stroke="#62BA84" stroke-width="0.5" opacity="0.65" transform="rotate({rot})"/>')
    for bx, by in [(0, 0), (-3.2, 2.5), (3.0, 2.7)]:
        g.append(f'  <circle cx="{bx}" cy="{by}" r="2.7" fill="url(#berryRed)" stroke="#59050B" stroke-width="0.4"/>')
    g.append("</g>")
    return "\n".join(g)


def poinsettia_rich(cx, cy, r, rot=0):
    g = [f'<g transform="translate({cx:.2f},{cy:.2f}) rotate({rot:.1f})">']
    for k in range(6):
        a = k * 60 + 30
        g.append(
            f'  <path d="M 0,0 Q {r*0.5:.1f},{-r*0.36:.1f} {r*1.12:.1f},0 Q {r*0.5:.1f},{r*0.36:.1f} 0,0 Z" '
            f'fill="url(#pineDark)" stroke="#0D301C" stroke-width="0.4" transform="rotate({a})"/>'
        )
    for k in range(6):
        a = k * 60
        g.append(
            f'  <path d="M 0,0 Q {r*0.48:.1f},{-r*0.35:.1f} {r:.1f},0 Q {r*0.48:.1f},{r*0.35:.1f} 0,0 Z" '
            f'fill="url(#redVelvet)" stroke="#690810" stroke-width="0.45" transform="rotate({a})"/>'
        )
        g.append(f'  <line x1="2" y1="0" x2="{r*0.75:.1f}" y2="0" stroke="#FF8A95" stroke-width="0.5" opacity="0.5" transform="rotate({a})"/>')
    for k in range(6):
        a = k * 60 + 30
        g.append(
            f'  <path d="M 0,0 Q {r*0.32:.1f},{-r*0.23:.1f} {r*0.68:.1f},0 Q {r*0.32:.1f},{r*0.23:.1f} 0,0 Z" '
            f'fill="#E83342" stroke="#8A0E18" stroke-width="0.35" transform="rotate({a})"/>'
        )
    for bx, by in [(0, 0), (-2.2, -1.6), (2.2, -1.6), (-1.6, 2.1), (1.8, 2.0)]:
        g.append(f'  <circle cx="{bx}" cy="{by}" r="1.5" fill="url(#gold)" stroke="#6E4504" stroke-width="0.35"/>')
    g.append("</g>")
    return "\n".join(g)


def bell_pair_svg(cx, cy, scale=1.0):
    g = [f'<g transform="translate({cx},{cy}) scale({scale})">']
    for side, ang in [(-1, -18), (1, 18)]:
        g.append(f'  <g transform="translate({side*6},0) rotate({ang})">')
        g.append('    <path d="M -7,8 C -7,-2 -4,-9 0,-9 C 4,-9 7,-2 7,8 L 10,13 L -10,13 Z" fill="url(#gold)" stroke="#6E4504" stroke-width="0.8"/>')
        g.append('    <ellipse cx="0" cy="13" rx="10" ry="2.2" fill="#8A5605"/>')
        g.append('    <circle cx="0" cy="14" r="2.2" fill="url(#gold)" stroke="#593703" stroke-width="0.5"/>')
        g.append('    <path d="M -3,-4 C -3,2 -4,6 -5,9" fill="none" stroke="#FFF9D6" stroke-width="1.1" stroke-linecap="round" opacity="0.7"/>')
        g.append('  </g>')
    # Moño rojo arriba
    g.append('  <path d="M 0,-7 C -10,-15 -16,-8 -11,-2 C -7,2 -2,-2 0,-5 Z" fill="url(#redVelvet)" stroke="#59050B" stroke-width="0.6"/>')
    g.append('  <path d="M 0,-7 C 10,-15 16,-8 11,-2 C 7,2 2,-2 0,-5 Z" fill="url(#redVelvet)" stroke="#59050B" stroke-width="0.6"/>')
    g.append('  <circle cx="0" cy="-6" r="2.8" fill="#E83342" stroke="#59050B" stroke-width="0.6"/>')
    g.append('</g>')
    return "\n".join(g)


def snowflake_rich(cx, cy, r, col="#D4A024", sw=1.4):
    lines = [f'<g stroke="{col}" stroke-width="{sw}" stroke-linecap="round" fill="none">']
    for k in range(6):
        ang = math.radians(k * 60)
        x2, y2 = cx + r * math.cos(ang), cy + r * math.sin(ang)
        lines.append(f'  <line x1="{cx:.2f}" y1="{cy:.2f}" x2="{x2:.2f}" y2="{y2:.2f}"/>')
        for frac, blen in [(0.45, r * 0.30), (0.74, r * 0.22)]:
            bx, by = cx + r * frac * math.cos(ang), cy + r * frac * math.sin(ang)
            for side in (-40, 40):
                ba = ang + math.radians(side)
                lines.append(f'  <line x1="{bx:.2f}" y1="{by:.2f}" x2="{bx+blen*math.cos(ba):.2f}" y2="{by+blen*math.sin(ba):.2f}"/>')
    lines.append(f'  <circle cx="{cx}" cy="{cy}" r="{r*0.14:.2f}" fill="{col}" stroke="none"/>')
    lines.append('</g>')
    return "\n".join(lines)


def flutes_rich(cx, cy, scale=1.0):
    g = [f'<g transform="translate({cx},{cy}) scale({scale})">']
    for side, ang in [(-1, -13), (1, 13)]:
        g.append(f'  <g transform="translate({side*11},0) rotate({ang})">')
        g.append('    <path d="M -6.8,-10 L 6.8,-10 L 5.4,4 C 4.6,11.5 -4.6,11.5 -5.4,4 Z" fill="url(#wineGold)"/>')
        g.append('    <path d="M -7.8,-22 L 7.8,-22 L 6.2,5 C 5.3,13.5 -5.3,13.5 -6.2,5 Z" fill="none" stroke="url(#gold)" stroke-width="1.9" stroke-linejoin="round"/>')
        g.append('    <line x1="0" y1="12.5" x2="0" y2="30" stroke="url(#gold)" stroke-width="2.1"/>')
        g.append('    <ellipse cx="0" cy="30" rx="8.8" ry="2.3" fill="url(#gold)" stroke="#6E4504" stroke-width="0.8"/>')
        g.append('    <line x1="-4.5" y1="-19" x2="-3.6" y2="2" stroke="#FFFFFF" stroke-width="1.3" stroke-linecap="round" opacity="0.85"/>')
        g.append('  </g>')
    for bx, by, br in [(0, -29, 1.7), (-4, -35, 1.2), (4.2, -36, 1.4), (0, -41, 1.1)]:
        g.append(f'  <circle cx="{bx}" cy="{by}" r="{br}" fill="#F6CE55"/>')
    g.append(f'  <polygon points="{star_pts(0, -24, 5.0, 1.8, 4, 0)}" fill="url(#gold)"/>')
    g.append('</g>')
    return "\n".join(g)


def build_plato_corona(width_mm=190.0):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_mm}mm" height="{width_mm}mm" viewBox="0 0 200 200">',
        COMMON_DEFS,
        '  <circle cx="100" cy="100" r="90" fill="none" stroke="url(#gold)" stroke-width="1.8"/>',
        '  <circle cx="100" cy="100" r="61" fill="none" stroke="url(#gold)" stroke-width="1.2"/>',
    ]
    # Agujas de pino radiales densas (3 capas para textura exuberante)
    for i in range(72):
        ang = i * 5.0
        rad = math.radians(ang)
        r_mid = 76.0 + (i % 3 - 1) * 3.0
        x = 100 + r_mid * math.cos(rad)
        y = 100 + r_mid * math.sin(rad)
        col = "#144A2B" if i % 3 == 0 else ("#1F6B3F" if i % 3 == 1 else "#2E8552")
        rot = ang + (42 if i % 2 == 0 else -42) + 90
        lines.append(
            f'  <ellipse cx="{x:.2f}" cy="{y:.2f}" rx="1.6" ry="8.5" fill="{col}" '
            f'transform="rotate({rot:.1f} {x:.2f} {y:.2f})"/>'
        )
    # Hojas de acebo + bayas
    for i in range(8):
        ang = i * 45.0 + 22.5
        rad = math.radians(ang)
        lines.append("  " + holly_rich(100 + 76 * math.cos(rad), 100 + 76 * math.sin(rad), ang + 90, 1.05))
    # Esferas 3D alternadas en la corona
    for i in range(8):
        ang = i * 45.0
        if ang in (90, 270):
            continue
        rad = math.radians(ang)
        kind = "Red" if (i % 2 == 0) else "Gold"
        lines.append("  " + bauble_3d(100 + 76 * math.cos(rad), 100 + 76 * math.sin(rad), 6.2, kind))

    # Campanas doradas arriba + moño rojo abajo
    lines.append("  " + bell_pair_svg(100, 22, 1.05))
    lines.append('  <g transform="translate(100,175)">')
    lines.append('    <path d="M 0,0 C -15,-11 -24,-2 -17,8 C -11,13 -3,6 0,2 Z" fill="url(#redVelvet)" stroke="#59050B" stroke-width="0.8"/>')
    lines.append('    <path d="M 0,0 C 15,-11 24,-2 17,8 C 11,13 3,6 0,2 Z" fill="url(#redVelvet)" stroke="#59050B" stroke-width="0.8"/>')
    lines.append('    <path d="M -2,3 L -13,19 L -5,17 L -1,21 L 0,4 Z" fill="#8A0B15"/>')
    lines.append('    <path d="M 2,3 L 13,19 L 5,17 L 1,21 L 0,4 Z" fill="#8A0B15"/>')
    lines.append('    <circle cx="0" cy="1" r="4.2" fill="#E83342" stroke="#59050B" stroke-width="0.7"/>')
    lines.append('  </g>')

    # Tipografía elegante centrada
    lines.append('  <text x="100" y="92" text-anchor="middle" font-family="Freebooter Script" font-size="25" fill="#B81624">¡Felices</text>')
    lines.append('  <text x="100" y="117" text-anchor="middle" font-family="Freebooter Script" font-size="26" fill="#185734">Fiestas!</text>')
    lines.append('  <text x="100" y="135" text-anchor="middle" font-family="Cormorant Garamond" font-weight="bold" font-size="6.4" letter-spacing="1.6" fill="#9C6B0D">NAVIDAD EN FAMILIA</text>')
    lines.append("</svg>")
    return "\n".join(lines)


def build_plato_estrella_federal(width_mm=190.0):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_mm}mm" height="{width_mm}mm" viewBox="0 0 200 200">',
        COMMON_DEFS,
        '  <circle cx="100" cy="100" r="90" fill="none" stroke="url(#gold)" stroke-width="2.6"/>',
        '  <circle cx="100" cy="100" r="84" fill="none" stroke="#185734" stroke-width="1.0"/>',
    ]
    for ang in range(0, 360, 30):
        if ang in (90, 270):
            continue
        rad = math.radians(ang)
        lines.append(f'  <polygon points="{star_pts(100 + 84*math.cos(rad), 100 + 84*math.sin(rad), 4.2, 1.8, 5)}" fill="url(#gold)"/>')

    # Poinsettias ricas arriba y abajo + esferas colgantes a los costados
    lines.append("  " + poinsettia_rich(100, 36, 22, 12))
    lines.append("  " + poinsettia_rich(100, 164, 22, -12))
    lines.append("  " + bauble_3d(34, 62, 7.5, "Red", 14))
    lines.append("  " + bauble_3d(166, 62, 7.5, "Red", 14))
    lines.append("  " + bauble_3d(34, 138, 7.5, "Gold", 0))
    lines.append("  " + bauble_3d(166, 138, 7.5, "Gold", 0))
    lines.append("  " + snowflake_rich(28, 100, 10.5, "#C88E14", 1.3))
    lines.append("  " + snowflake_rich(172, 100, 10.5, "#C88E14", 1.3))

    lines.append('  <text x="100" y="94" text-anchor="middle" font-family="Cormorant Garamond" font-weight="bold" font-size="22" letter-spacing="2.8" fill="#B81624">FELIZ</text>')
    lines.append('  <text x="100" y="120" text-anchor="middle" font-family="Cormorant Garamond" font-weight="bold" font-size="22" letter-spacing="2.5" fill="#185734">NAVIDAD</text>')
    lines.append('  <line x1="56" y1="100" x2="144" y2="100" stroke="url(#gold)" stroke-width="1.2"/>')
    lines.append('  <text x="100" y="133" text-anchor="middle" font-family="Freebooter Script" font-size="10.5" fill="#9C6B0D">Paz, Amor y Alegría</text>')
    lines.append("</svg>")
    return "\n".join(lines)


def build_plato_brindis(width_mm=190.0):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_mm}mm" height="{width_mm}mm" viewBox="0 0 200 200">',
        COMMON_DEFS,
        '  <circle cx="100" cy="100" r="90" fill="none" stroke="url(#gold)" stroke-width="2.5"/>',
        '  <circle cx="100" cy="100" r="83" fill="none" stroke="url(#gold)" stroke-width="1.0" stroke-dasharray="2.5,3"/>',
    ]
    for ang, r_s in [(35, 72), (145, 72), (215, 72), (325, 72), (58, 76), (122, 76), (238, 76), (302, 76)]:
        rad = math.radians(ang)
        lines.append(f'  <polygon points="{star_pts(100+r_s*math.cos(rad), 100+r_s*math.sin(rad), 4.8, 1.6, 4, 0)}" fill="url(#gold)"/>')

    lines.append("  " + flutes_rich(100, 68, 1.38))
    lines.append("  " + holly_rich(35, 148, -35, 0.85))
    lines.append("  " + holly_rich(165, 148, 35, 0.85))
    lines.append('  <text x="100" y="133" text-anchor="middle" font-family="Freebooter Script" font-size="22" fill="#B81624">¡Salud y Felices</text>')
    lines.append('  <text x="100" y="157" text-anchor="middle" font-family="Cormorant Garamond" font-weight="bold" font-size="16" letter-spacing="3.2" fill="#185734">FIESTAS!</text>')
    lines.append("</svg>")
    return "\n".join(lines)


def build_copa_brindis(size_mm=60.0):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size_mm}mm" height="{size_mm}mm" viewBox="0 0 100 100">',
        COMMON_DEFS,
        "  " + flutes_rich(50, 40, 0.92),
        f'  <polygon points="{star_pts(18, 25, 4.2, 1.5, 4, 0)}" fill="url(#gold)"/>',
        f'  <polygon points="{star_pts(82, 25, 4.2, 1.5, 4, 0)}" fill="url(#gold)"/>',
        "  " + holly_rich(20, 64, -25, 0.65),
        "  " + holly_rich(80, 64, 25, 0.65),
        '  <text x="50" y="83" text-anchor="middle" font-family="Freebooter Script" font-size="14" fill="#B81624">¡Chin Chin!</text>',
        '  <text x="50" y="95" text-anchor="middle" font-family="Cormorant Garamond" font-weight="bold" font-size="6.4" letter-spacing="1.6" fill="#185734">FELICES FIESTAS</text>',
        "</svg>",
    ]
    return "\n".join(lines)


def build_copa_arbol(size_mm=60.0):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size_mm}mm" height="{size_mm}mm" viewBox="0 0 100 100">',
        COMMON_DEFS,
        f'  <polygon points="{star_pts(50, 11, 6.8, 2.8, 5)}" fill="url(#gold)" stroke="#784B04" stroke-width="0.6"/>',
        '  <polygon points="50,17 32,38 68,38" fill="url(#pineLight)" stroke="#113D23" stroke-width="0.7" stroke-linejoin="round"/>',
        '  <polygon points="50,28 26,54 74,54" fill="url(#pineDark)" stroke="#113D23" stroke-width="0.7" stroke-linejoin="round"/>',
        '  <polygon points="50,41 19,71 81,71" fill="url(#pineDark)" stroke="#0B2917" stroke-width="0.7" stroke-linejoin="round"/>',
        # Guirnaldas doradas
        '  <path d="M 38,34 Q 50,39 62,34" fill="none" stroke="url(#gold)" stroke-width="1.4" stroke-linecap="round"/>',
        '  <path d="M 32,49 Q 50,56 68,49" fill="none" stroke="url(#gold)" stroke-width="1.5" stroke-linecap="round"/>',
        '  <path d="M 25,64 Q 50,72 75,64" fill="none" stroke="url(#gold)" stroke-width="1.6" stroke-linecap="round"/>',
        '  <rect x="45.5" y="71" width="9" height="8.5" rx="1" fill="#7A4B28" stroke="#4A2B13" stroke-width="0.6"/>',
        # Esferas 3D
        "  " + bauble_3d(46, 30, 2.5, "Red"),
        "  " + bauble_3d(56, 34, 2.3, "Gold"),
        "  " + bauble_3d(40, 47, 2.8, "Gold"),
        "  " + bauble_3d(54, 45, 2.8, "Red"),
        "  " + bauble_3d(63, 50, 2.4, "Gold"),
        "  " + bauble_3d(34, 62, 3.0, "Red"),
        "  " + bauble_3d(49, 60, 2.9, "Gold"),
        "  " + bauble_3d(65, 63, 3.0, "Red"),
        # Regalos en la base
        '  <rect x="27" y="71.5" width="11" height="8" rx="1" fill="url(#redVelvet)" stroke="#59050B" stroke-width="0.5"/>',
        '  <line x1="32.5" y1="71.5" x2="32.5" y2="79.5" stroke="url(#gold)" stroke-width="1.5"/>',
        '  <rect x="62" y="72.5" width="10" height="7" rx="1" fill="url(#gold)" stroke="#6E4504" stroke-width="0.5"/>',
        '  <line x1="67" y1="72.5" x2="67" y2="79.5" stroke="#B81624" stroke-width="1.5"/>',
        '  <text x="50" y="93" text-anchor="middle" font-family="Cormorant Garamond" font-weight="bold" font-size="10.2" letter-spacing="1.2" fill="#B81624">FELIZ NAVIDAD</text>',
        "</svg>",
    ]
    return "\n".join(lines)


def build_copa_esferas(size_mm=60.0):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size_mm}mm" height="{size_mm}mm" viewBox="0 0 100 100">',
        COMMON_DEFS,
        "  " + bell_pair_svg(50, 22, 0.95),
        "  " + bauble_3d(28, 52, 11.5, "Red", 12),
        "  " + bauble_3d(72, 52, 11.5, "Gold", 12),
        "  " + holly_rich(50, 56, 0, 1.05),
        "  " + snowflake_rich(18, 22, 6.5, "#D4A024", 1.1),
        "  " + snowflake_rich(82, 22, 6.5, "#D4A024", 1.1),
        '  <text x="50" y="88" text-anchor="middle" font-family="Freebooter Script" font-size="14.5" fill="#185734">Felices Fiestas</text>',
        "</svg>",
    ]
    return "\n".join(lines)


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
    platos = [
        ("plato-corona-navidena-19cm", build_plato_corona(190.0)),
        ("plato-estrella-federal-19cm", build_plato_estrella_federal(190.0)),
        ("plato-brindis-fiestas-19cm", build_plato_brindis(190.0)),
    ]
    for name, svg_txt in platos:
        svg_p = os.path.join(SRC_DIR, f"{name}.svg")
        png_p = os.path.join(OUT_DIR, f"{name}-300dpi.png")
        with open(svg_p, "w", encoding="utf-8") as f:
            f.write(svg_txt)
        sz = export_png(svg_p, png_p, DPI)
        print(f"Plato {name}: {sz}")

    copas_vasos = [
        ("brindis", build_copa_brindis),
        ("arbol-navidad", build_copa_arbol),
        ("esferas-campanas", build_copa_esferas),
    ]
    for slug, builder in copas_vasos:
        for tipo, mm in [("copa", 60.0), ("vaso", 80.0)]:
            cm = int(mm // 10)
            name = f"{tipo}-{slug}-{cm}x{cm}cm"
            svg_p = os.path.join(SRC_DIR, f"{name}.svg")
            png_p = os.path.join(OUT_DIR, f"{name}-300dpi.png")
            with open(svg_p, "w", encoding="utf-8") as f:
                f.write(builder(mm))
            sz = export_png(svg_p, png_p, DPI)
            print(f"{tipo.capitalize()} {name}: {sz}")
