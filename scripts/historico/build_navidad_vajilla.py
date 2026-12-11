#!/usr/bin/env python3
"""
Genera diseños navideños vectoriales (SVG en mm) y exportaciones PNG RGBA a 300 DPI
en una carpeta separada (`output/platos-copas-vasos/`) para DTF UV / sublimación
de platos (~19-20 cm), copas (6x6 cm) y vasos (8x8 cm).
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


def star_points(cx, cy, r_outer, r_inner, n=5, rot_deg=-90):
    pts = []
    for i in range(n * 2):
        r = r_outer if i % 2 == 0 else r_inner
        ang = math.radians(rot_deg + i * (180.0 / n))
        pts.append(f"{cx + r * math.cos(ang):.2f},{cy + r * math.sin(ang):.2f}")
    return " ".join(pts)


def snowflake_svg(cx, cy, r, color="#5BC0DE", stroke_w=1.8):
    lines = [f'<g stroke="{color}" stroke-width="{stroke_w}" stroke-linecap="round" fill="none">']
    for k in range(6):
        ang = math.radians(k * 60)
        x2 = cx + r * math.cos(ang)
        y2 = cy + r * math.sin(ang)
        lines.append(f'  <line x1="{cx:.2f}" y1="{cy:.2f}" x2="{x2:.2f}" y2="{y2:.2f}"/>')
        # Ramitas en V
        for frac, blen in [(0.48, r * 0.28), (0.75, r * 0.22)]:
            bx = cx + r * frac * math.cos(ang)
            by = cy + r * frac * math.sin(ang)
            for side in (-38, 38):
                ba = ang + math.radians(side)
                lines.append(
                    f'  <line x1="{bx:.2f}" y1="{by:.2f}" x2="{bx + blen * math.cos(ba):.2f}" y2="{by + blen * math.sin(ba):.2f}"/>'
                )
    lines.append("</g>")
    return "\n".join(lines)


def holly_cluster(cx, cy, angle_deg, scale=1.0):
    g = [f'<g transform="translate({cx:.2f},{cy:.2f}) rotate({angle_deg:.1f}) scale({scale:.3f})">']
    # Dos hojas de acebo
    for rot, col in [(-28, "#1B5E3A"), (28, "#267347")]:
        g.append(
            f'  <path d="M 0,0 C 5,-6 12,-5 16,-11 C 14,-3 18,0 13,5 C 8,6 4,4 0,0 Z" '
            f'fill="{col}" stroke="#124027" stroke-width="0.6" transform="rotate({rot})"/>'
        )
    # 3 bayas rojas con brillo
    for bx, by in [(0, 0), (-3.2, 2.5), (3.0, 2.8)]:
        g.append(f'  <circle cx="{bx}" cy="{by}" r="2.6" fill="#C81E2B" stroke="#7D0E16" stroke-width="0.5"/>')
        g.append(f'  <circle cx="{bx-0.8:.1f}" cy="{by-0.8:.1f}" r="0.8" fill="#FF8A93"/>')
    g.append("</g>")
    return "\n".join(g)


def poinsettia_svg(cx, cy, r, rot_deg=0):
    g = [f'<g transform="translate({cx:.2f},{cy:.2f}) rotate({rot_deg:.1f})">']
    # Hojas verdes detrás
    for k in range(5):
        a = k * 72 + 36
        g.append(
            f'  <path d="M 0,0 Q {r*0.45:.1f},{-r*0.35:.1f} {r*1.05:.1f},0 Q {r*0.45:.1f},{r*0.35:.1f} 0,0 Z" '
            f'fill="#1F663E" transform="rotate({a})"/>'
        )
    # Pétalos rojos exteriores
    for k in range(6):
        a = k * 60
        g.append(
            f'  <path d="M 0,0 Q {r*0.45:.1f},{-r*0.34:.1f} {r:.1f},0 Q {r*0.45:.1f},{r*0.34:.1f} 0,0 Z" '
            f'fill="#C81E2B" stroke="#8C111B" stroke-width="0.5" transform="rotate({a})"/>'
        )
    # Pétalos rojos interiores
    for k in range(6):
        a = k * 60 + 30
        g.append(
            f'  <path d="M 0,0 Q {r*0.30:.1f},{-r*0.22:.1f} {r*0.66:.1f},0 Q {r*0.30:.1f},{r*0.22:.1f} 0,0 Z" '
            f'fill="#E32B39" transform="rotate({a})"/>'
        )
    # Centro dorado
    for bx, by in [(0, 0), (-2.2, -1.5), (2.2, -1.5), (-1.5, 2.0), (1.8, 2.0)]:
        g.append(f'  <circle cx="{bx}" cy="{by}" r="1.4" fill="#F2C14E" stroke="#9C7112" stroke-width="0.4"/>')
    g.append("</g>")
    return "\n".join(g)


def flutes_svg(cx, cy, scale=1.0):
    """Dos copas de brindis inclinadas con líquido dorado y burbujas."""
    g = [f'<g transform="translate({cx:.2f},{cy:.2f}) scale({scale:.3f})">']
    for side, ang in [(-1, -14), (1, 14)]:
        tx = side * 11
        g.append(f'  <g transform="translate({tx},0) rotate({ang})">')
        # Líquido dorado
        g.append('    <path d="M -6.5,-10 L 6.5,-10 L 5.2,4 C 4.5,11 -4.5,11 -5.2,4 Z" fill="#F4C752" opacity="0.88"/>')
        # Contorno de la copa
        g.append('    <path d="M -7.5,-22 L 7.5,-22 L 6.0,5 C 5.2,13 -5.2,13 -6.0,5 Z" fill="none" stroke="#B8861B" stroke-width="1.8" stroke-linejoin="round"/>')
        # Tallo y base
        g.append('    <line x1="0" y1="12" x2="0" y2="30" stroke="#B8861B" stroke-width="2.0"/>')
        g.append('    <ellipse cx="0" cy="30" rx="8.5" ry="2.2" fill="#D4A024" stroke="#8C620E" stroke-width="1.0"/>')
        # Brillo cristal
        g.append('    <line x1="-4.5" y1="-19" x2="-3.8" y2="2" stroke="#FFFFFF" stroke-width="1.2" stroke-linecap="round" opacity="0.85"/>')
        g.append("  </g>")
    # Burbujas y destellos arriba
    for bx, by, br in [(0, -29, 1.5), (-3.5, -34, 1.1), (4, -35, 1.3), (0, -39, 1.0)]:
        g.append(f'  <circle cx="{bx}" cy="{by}" r="{br}" fill="#F4C752"/>')
    g.append(f'  <polygon points="{star_points(0, -25, 4.5, 1.6, 4, 0)}" fill="#F4C752"/>')
    g.append("</g>")
    return "\n".join(g)


def build_plato_corona(width_mm=190.0):
    # ViewBox 200x200
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_mm}mm" height="{width_mm}mm" viewBox="0 0 200 200">',
        '  <defs>',
        '    <linearGradient id="goldGrad" x1="0" y1="0" x2="1" y2="1">',
        '      <stop offset="0%" stop-color="#F6D365"/>',
        '      <stop offset="50%" stop-color="#D4A024"/>',
        '      <stop offset="100%" stop-color="#A67410"/>',
        '    </linearGradient>',
        '  </defs>',
        '  <circle cx="100" cy="100" r="88" fill="none" stroke="url(#goldGrad)" stroke-width="1.4" stroke-dasharray="3,2.5"/>',
        '  <circle cx="100" cy="100" r="65" fill="none" stroke="url(#goldGrad)" stroke-width="1.0"/>',
    ]
    # Corona circular de hojas de pino y acebo en r=76
    for i in range(24):
        ang = i * 15.0
        rad = math.radians(ang)
        x = 100 + 76 * math.cos(rad)
        y = 100 + 76 * math.sin(rad)
        col = "#1B5E3A" if i % 2 == 0 else "#287A4B"
        lines.append(
            f'  <ellipse cx="{x:.2f}" cy="{y:.2f}" rx="10.5" ry="4.6" fill="{col}" '
            f'stroke="#124027" stroke-width="0.5" transform="rotate({ang + 68:.1f} {x:.2f} {y:.2f})"/>'
        )
    # Racimos de acebo cada 45 grados
    for i in range(8):
        ang = i * 45.0 + 22.5
        rad = math.radians(ang)
        x = 100 + 77 * math.cos(rad)
        y = 100 + 77 * math.sin(rad)
        lines.append("  " + holly_cluster(x, y, ang + 90, 0.95))

    # Estrella dorada arriba
    lines.append(f'  <polygon points="{star_points(100, 20, 9.5, 4.0, 5)}" fill="url(#goldGrad)" stroke="#8C620E" stroke-width="0.7"/>')
    # Moño rojo abajo
    lines.append('  <g transform="translate(100,176)">')
    lines.append('    <path d="M 0,0 C -14,-10 -22,-2 -16,7 C -10,12 -3,6 0,2 Z" fill="#C81E2B" stroke="#7D0E16" stroke-width="0.8"/>')
    lines.append('    <path d="M 0,0 C 14,-10 22,-2 16,7 C 10,12 3,6 0,2 Z" fill="#C81E2B" stroke="#7D0E16" stroke-width="0.8"/>')
    lines.append('    <path d="M -2,3 L -12,18 L -5,16 L -1,20 L 0,4 Z" fill="#A81622"/>')
    lines.append('    <path d="M 2,3 L 12,18 L 5,16 L 1,20 L 0,4 Z" fill="#A81622"/>')
    lines.append('    <circle cx="0" cy="1" r="4" fill="#E32B39" stroke="#7D0E16" stroke-width="0.7"/>')
    lines.append('  </g>')

    # Texto central
    lines.append('  <text x="100" y="92" text-anchor="middle" font-family="ChopinScript" font-size="23" fill="#B81D24">¡Felices</text>')
    lines.append('  <text x="100" y="117" text-anchor="middle" font-family="ChopinScript" font-size="25" fill="#1B5E3A">Fiestas!</text>')
    lines.append('  <text x="100" y="135" text-anchor="middle" font-family="Cormorant Garamond" font-weight="600" font-size="6.8" letter-spacing="1.6" fill="#9C7112">NAVIDAD EN FAMILIA</text>')
    lines.append("</svg>")
    return "\n".join(lines)


def build_plato_estrella_federal(width_mm=190.0):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_mm}mm" height="{width_mm}mm" viewBox="0 0 200 200">',
        '  <defs>',
        '    <linearGradient id="goldGrad2" x1="0" y1="0" x2="1" y2="1">',
        '      <stop offset="0%" stop-color="#F6D365"/>',
        '      <stop offset="50%" stop-color="#D4A024"/>',
        '      <stop offset="100%" stop-color="#A67410"/>',
        '    </linearGradient>',
        '  </defs>',
        '  <circle cx="100" cy="100" r="89" fill="none" stroke="url(#goldGrad2)" stroke-width="2.4"/>',
        '  <circle cx="100" cy="100" r="83" fill="none" stroke="#1B5E3A" stroke-width="0.9"/>',
    ]
    # Estrellas doradas en el borde
    for ang in range(0, 360, 30):
        if ang in (90, 270):
            continue
        rad = math.radians(ang)
        x = 100 + 83 * math.cos(rad)
        y = 100 + 83 * math.sin(rad)
        lines.append(f'  <polygon points="{star_points(x, y, 4.2, 1.8, 5)}" fill="url(#goldGrad2)"/>')

    # Poinsettias arriba y abajo
    lines.append("  " + poinsettia_svg(100, 34, 20, 15))
    lines.append("  " + poinsettia_svg(100, 166, 20, -15))
    # Copos de nieve laterales
    lines.append("  " + snowflake_svg(32, 100, 11, "#D4A024", 1.3))
    lines.append("  " + snowflake_svg(168, 100, 11, "#D4A024", 1.3))

    # Tipografía central
    lines.append('  <text x="100" y="96" text-anchor="middle" font-family="Cormorant Garamond" font-weight="bold" font-size="22" letter-spacing="2.5" fill="#B81D24">FELIZ</text>')
    lines.append('  <text x="100" y="121" text-anchor="middle" font-family="Cormorant Garamond" font-weight="bold" font-size="22" letter-spacing="2.5" fill="#1B5E3A">NAVIDAD</text>')
    lines.append('  <line x1="56" y1="102" x2="144" y2="102" stroke="url(#goldGrad2)" stroke-width="1.0"/>')
    lines.append("</svg>")
    return "\n".join(lines)


def build_plato_brindis(width_mm=190.0):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_mm}mm" height="{width_mm}mm" viewBox="0 0 200 200">',
        '  <defs>',
        '    <linearGradient id="goldGrad3" x1="0" y1="0" x2="1" y2="1">',
        '      <stop offset="0%" stop-color="#F7DC79"/>',
        '      <stop offset="50%" stop-color="#D4A024"/>',
        '      <stop offset="100%" stop-color="#9E6E0E"/>',
        '    </linearGradient>',
        '  </defs>',
        '  <circle cx="100" cy="100" r="88" fill="none" stroke="url(#goldGrad3)" stroke-width="2.2"/>',
        '  <circle cx="100" cy="100" r="81" fill="none" stroke="url(#goldGrad3)" stroke-width="0.9" stroke-dasharray="2,3"/>',
    ]
    # Destellos estrellados alrededor
    for ang, r_s in [(35, 72), (145, 72), (215, 72), (325, 72), (60, 76), (120, 76), (240, 76), (300, 76)]:
        rad = math.radians(ang)
        x = 100 + r_s * math.cos(rad)
        y = 100 + r_s * math.sin(rad)
        lines.append(f'  <polygon points="{star_points(x, y, 4.5, 1.5, 4, 0)}" fill="url(#goldGrad3)"/>')

    lines.append("  " + flutes_svg(100, 68, 1.35))
    lines.append('  <text x="100" y="132" text-anchor="middle" font-family="ChopinScript" font-size="22" fill="#B81D24">¡Salud y Felices</text>')
    lines.append('  <text x="100" y="156" text-anchor="middle" font-family="Cormorant Garamond" font-weight="bold" font-size="16" letter-spacing="3.0" fill="#1B5E3A">FIESTAS!</text>')
    lines.append("</svg>")
    return "\n".join(lines)


def build_copa_brindis(size_mm=60.0):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size_mm}mm" height="{size_mm}mm" viewBox="0 0 100 100">',
        "  " + flutes_svg(50, 42, 0.92),
        f'  <polygon points="{star_points(20, 26, 4.0, 1.4, 4, 0)}" fill="#D4A024"/>',
        f'  <polygon points="{star_points(80, 26, 4.0, 1.4, 4, 0)}" fill="#D4A024"/>',
        '  <text x="50" y="84" text-anchor="middle" font-family="ChopinScript" font-size="13.5" fill="#B81D24">¡Chin Chin!</text>',
        '  <text x="50" y="95" text-anchor="middle" font-family="Cormorant Garamond" font-weight="bold" font-size="6.2" letter-spacing="1.6" fill="#1B5E3A">FELICES FIESTAS</text>',
        "</svg>",
    ]
    return "\n".join(lines)


def build_copa_arbol(size_mm=60.0):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size_mm}mm" height="{size_mm}mm" viewBox="0 0 100 100">',
        # Estrella superior
        f'  <polygon points="{star_points(50, 12, 6.5, 2.7, 5)}" fill="#F2C14E" stroke="#9C7112" stroke-width="0.6"/>',
        # Capas del árbol
        '  <polygon points="50,18 33,38 67,38" fill="#1E6B42" stroke="#13472B" stroke-width="0.7" stroke-linejoin="round"/>',
        '  <polygon points="50,29 27,54 73,54" fill="#195937" stroke="#13472B" stroke-width="0.7" stroke-linejoin="round"/>',
        '  <polygon points="50,42 21,71 79,71" fill="#144A2D" stroke="#0E3620" stroke-width="0.7" stroke-linejoin="round"/>',
        # Tronco
        '  <rect x="45.5" y="71" width="9" height="8.5" rx="1" fill="#7A4B28"/>',
        # Esferas rojas y doradas
        '  <circle cx="45" cy="33" r="2.3" fill="#D92332"/>',
        '  <circle cx="55" cy="35" r="2.1" fill="#F2C14E"/>',
        '  <circle cx="40" cy="48" r="2.6" fill="#F2C14E"/>',
        '  <circle cx="53" cy="46" r="2.5" fill="#D92332"/>',
        '  <circle cx="62" cy="50" r="2.2" fill="#F2C14E"/>',
        '  <circle cx="34" cy="64" r="2.8" fill="#D92332"/>',
        '  <circle cx="48" cy="61" r="2.6" fill="#F2C14E"/>',
        '  <circle cx="64" cy="65" r="2.8" fill="#D92332"/>',
        # Texto
        '  <text x="50" y="93" text-anchor="middle" font-family="Cormorant Garamond" font-weight="bold" font-size="10.2" letter-spacing="1.2" fill="#B81D24">FELIZ NAVIDAD</text>',
        "</svg>",
    ]
    return "\n".join(lines)


def build_copa_copos(size_mm=60.0):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size_mm}mm" height="{size_mm}mm" viewBox="0 0 100 100">',
        "  " + snowflake_svg(50, 38, 25, "#3B97B8", 2.2),
        "  " + holly_cluster(50, 62, 0, 0.95),
        f'  <polygon points="{star_points(20, 22, 3.8, 1.4, 4, 0)}" fill="#D4A024"/>',
        f'  <polygon points="{star_points(80, 22, 3.8, 1.4, 4, 0)}" fill="#D4A024"/>',
        '  <text x="50" y="88" text-anchor="middle" font-family="ChopinScript" font-size="13.5" fill="#1B5E3A">Felices Fiestas</text>',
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
    # 1. Platos (19 x 19 cm)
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
        print(f"Plato {name}: {sz} ({sz[0]/DPI*2.54:.1f}x{sz[1]/DPI*2.54:.1f} cm)")

    # 2. Copas (6 x 6 cm) y Vasos (8 x 8 cm)
    copas_vasos = [
        ("brindis", build_copa_brindis),
        ("arbol-navidad", build_copa_arbol),
        ("copos-muerdago", build_copa_copos),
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
            print(f"{tipo.capitalize()} {name}: {sz} ({sz[0]/DPI*2.54:.1f}x{sz[1]/DPI*2.54:.1f} cm)")
