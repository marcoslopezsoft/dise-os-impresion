import math
import random
import re
import subprocess
from pathlib import Path
from PIL import Image

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
SRC_DIR = ROOT / "src"
OUT_DIR = ROOT / "output"
SRC_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

RED = "#E30613"
BLUE = "#0038A8"
DARK_BLUE = "#001E62"
WHITE = "#FFFFFF"
BLACK = "#0A0A0A"


def load_liborsi_path_data() -> tuple[list[str], float, float]:
    svg_text = (ROOT / "scripts" / "liborsi_shape.svg").read_text()
    m_vb = re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg_text)
    vb_w, vb_h = float(m_vb.group(1)), float(m_vb.group(2))
    paths = [d.replace("\n", " ") for d in re.findall(r'<path d="([^"]+)"', svg_text, re.DOTALL)]
    return paths, vb_w, vb_h


def star_points(cx: float, cy: float, r_outer: float, r_inner: float, points: int = 5) -> str:
    coords = []
    for i in range(points * 2):
        angle = -math.pi / 2 + i * math.pi / points
        r = r_outer if i % 2 == 0 else r_inner
        coords.append(f"{cx + r * math.cos(angle):.2f},{cy + r * math.sin(angle):.2f}")
    return " ".join(coords)


def arc_path_cw(cx: float, cy: float, r: float, start_deg: float, end_deg: float) -> str:
    """Clockwise arc from start_deg to end_deg (0 deg = 3 o'clock, -90 = 12 o'clock)."""
    s = math.radians(start_deg)
    e = math.radians(end_deg)
    x1, y1 = cx + r * math.cos(s), cy + r * math.sin(s)
    x2, y2 = cx + r * math.cos(e), cy + r * math.sin(e)
    large = 1 if abs(end_deg - start_deg) > 180 else 0
    return f"M {x1:.2f},{y1:.2f} A {r:.2f},{r:.2f} 0 {large},1 {x2:.2f},{y2:.2f}"


def arc_path_ccw(cx: float, cy: float, r: float, start_deg: float, end_deg: float) -> str:
    """Counter-clockwise arc (used for bottom text reading left-to-right)."""
    s = math.radians(start_deg)
    e = math.radians(end_deg)
    x1, y1 = cx + r * math.cos(s), cy + r * math.sin(s)
    x2, y2 = cx + r * math.cos(e), cy + r * math.sin(e)
    large = 1 if abs(end_deg - start_deg) > 180 else 0
    return f"M {x1:.2f},{y1:.2f} A {r:.2f},{r:.2f} 0 {large},0 {x2:.2f},{y2:.2f}"


def liborsi_group(cx: float, cy: float, target_width: float) -> str:
    paths, vb_w, vb_h = load_liborsi_path_data()
    scale = target_width / vb_w
    tx = cx - (vb_w * scale) / 2.0
    ty = cy - (vb_h * scale) / 2.0
    path_tags = "\n    ".join(f'<path d="{d}"/>' for d in paths)
    return (
        f'<g transform="translate({tx:.2f},{ty:.2f}) scale({scale:.5f})">\n'
        f'  <g transform="translate(0,{vb_h:.2f}) scale(0.1,-0.1)" fill="{RED}" stroke="none">\n'
        f'    {path_tags}\n'
        f'  </g>\n'
        f'</g>'
    )


def build_front_svg() -> str:
    cx, cy = 500.0, 500.0
    # Paths for curved text
    p_outer_top = arc_path_cw(cx, cy, 384, -172, -8)
    p_inner_top = arc_path_cw(cx, cy, 276, -168, -12)
    p_inner_bot = arc_path_ccw(cx, cy, 314, 165, 15)

    star_l = star_points(94, 520, 34, 13.5)
    star_r = star_points(906, 520, 34, 13.5)

    liborsi_svg = liborsi_group(500, 505, 255)

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="120mm" height="120mm" viewBox="0 0 1000 1000">
  <defs>
    <path id="outerTopArc" d="{p_outer_top}"/>
    <path id="innerTopArc" d="{p_inner_top}"/>
    <path id="innerBotArc" d="{p_inner_bot}"/>
  </defs>

  <!-- Base crest circle: solid white inside, transparent outside -->
  <circle cx="500" cy="500" r="482" fill="{WHITE}" stroke="{BLUE}" stroke-width="18"/>
  <circle cx="500" cy="500" r="456" fill="none" stroke="{BLUE}" stroke-width="10"/>

  <!-- Thin outer separator ring around blue band -->
  <circle cx="500" cy="500" r="354" fill="none" stroke="{BLUE}" stroke-width="8"/>

  <!-- Main blue ring -->
  <circle cx="500" cy="500" r="292" fill="{WHITE}" stroke="{BLUE}" stroke-width="102"/>

  <!-- Outer white ring text & stars -->
  <text fill="{RED}" font-family="Poppins, Montserrat, DejaVu Sans, sans-serif" font-weight="900" font-size="88" letter-spacing="2">
    <textPath href="#outerTopArc" startOffset="50%" text-anchor="middle">EL BICHO LIBORSI</textPath>
  </text>
  <polygon points="{star_l}" fill="{RED}"/>
  <polygon points="{star_r}" fill="{RED}"/>

  <!-- Inner blue ring text & dots -->
  <text fill="{WHITE}" font-family="Poppins, Montserrat, DejaVu Sans, sans-serif" font-weight="800" font-size="50" letter-spacing="1.5">
    <textPath href="#innerTopArc" startOffset="50%" text-anchor="middle">ASOCIACION ATLETICA</textPath>
  </text>
  <circle cx="208" cy="512" r="11" fill="{WHITE}"/>
  <circle cx="792" cy="512" r="11" fill="{WHITE}"/>
  <text fill="{WHITE}" font-family="Poppins, Montserrat, DejaVu Sans, sans-serif" font-weight="800" font-size="48" letter-spacing="1.5">
    <textPath href="#innerBotArc" startOffset="50%" text-anchor="middle">ARGENTINOS JUNIORS</textPath>
  </text>

  <!-- Center white circle content -->
  <text x="500" y="388" text-anchor="middle" fill="{BLACK}" font-family="Poppins, Montserrat, DejaVu Sans, sans-serif" font-weight="900" font-size="48">B° LIBORSI</text>
  {liborsi_svg}
  <text x="500" y="655" text-anchor="middle" fill="{BLACK}" font-family="Poppins, Montserrat, DejaVu Sans, sans-serif" font-weight="900" font-size="48">FORMOSA</text>
</svg>
'''


def make_brush_band(
    rng: random.Random,
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    ctrl_x: float,
    ctrl_y: float,
    thickness: float,
    color: str,
    strands: int = 26,
) -> str:
    """Generate a dry-brush vector stroke along a quadratic Bezier curve."""
    paths = []
    # Main solid core (slightly thinner and jittered)
    for i in range(strands):
        frac = (i / (strands - 1)) - 0.5  # -0.5 to 0.5
        offset = frac * thickness
        # Taper ends and add organic bristle jitter
        j_start = rng.uniform(-18, 18)
        j_end = rng.uniform(-18, 18)
        t0 = rng.uniform(0.0, 0.08)
        t1 = rng.uniform(0.92, 1.0)
        w = rng.uniform(thickness * 0.05, thickness * 0.14)
        if abs(frac) > 0.36:
            w *= 0.55

        # Sample points along quadratic Bezier and offset perpendicular
        pts_top = []
        pts_bot = []
        steps = 12
        for s in range(steps + 1):
            t = t0 + (t1 - t0) * (s / steps)
            bx = (1 - t) ** 2 * (x0 + j_start) + 2 * (1 - t) * t * ctrl_x + t ** 2 * (x1 + j_end)
            by = (1 - t) ** 2 * y0 + 2 * (1 - t) * t * ctrl_y + t ** 2 * y1
            # Tangent
            tx = 2 * (1 - t) * (ctrl_x - x0) + 2 * t * (x1 - ctrl_x)
            ty = 2 * (1 - t) * (ctrl_y - y0) + 2 * t * (y1 - ctrl_y)
            norm = math.hypot(tx, ty) or 1.0
            nx, ny = -ty / norm, tx / norm

            # Taper at ends
            end_taper = math.sin(math.pi * (s / steps)) ** 0.45
            cur_off = offset + rng.uniform(-2.5, 2.5)
            half_w = w * 0.5 * end_taper
            pts_top.append((bx + nx * (cur_off + half_w), by + ny * (cur_off + half_w)))
            pts_bot.append((bx + nx * (cur_off - half_w), by + ny * (cur_off - half_w)))

        d_parts = [f"M {pts_top[0][0]:.1f},{pts_top[0][1]:.1f}"]
        for px, py in pts_top[1:]:
            d_parts.append(f"L {px:.1f},{py:.1f}")
        for px, py in reversed(pts_bot):
            d_parts.append(f"L {px:.1f},{py:.1f}")
        d_parts.append("Z")
        paths.append(f'<path d="{" ".join(d_parts)}" fill="{color}"/>')

    return "\n  ".join(paths)


def triple_text_on_path(
    path_id: str,
    text: str,
    font_family: str,
    font_size: float,
    font_weight: str = "900",
    letter_spacing: str = "2",
    outer_w: float = 28,
    mid_w: float = 14,
    extra_attrs: str = "",
) -> str:
    common = (
        f'font-family="{font_family}" font-weight="{font_weight}" '
        f'font-size="{font_size}" letter-spacing="{letter_spacing}" {extra_attrs}'
    )
    return (
        f'<text {common} fill="none" stroke="{DARK_BLUE}" stroke-width="{outer_w}" stroke-linejoin="round" stroke-linecap="round">'
        f'<textPath href="#{path_id}" startOffset="50%" text-anchor="middle">{text}</textPath></text>\n'
        f'  <text {common} fill="none" stroke="{WHITE}" stroke-width="{mid_w}" stroke-linejoin="round" stroke-linecap="round">'
        f'<textPath href="#{path_id}" startOffset="50%" text-anchor="middle">{text}</textPath></text>\n'
        f'  <text {common} fill="{RED}">'
        f'<textPath href="#{path_id}" startOffset="50%" text-anchor="middle">{text}</textPath></text>'
    )


def build_back_svg() -> str:
    rng = random.Random(42)

    # Brush strokes
    brushes = []
    # Top-left & top-right diagonal accents behind EL BICHO DE / LIBORSI
    brushes.append(make_brush_band(rng, 25, 115, 220, 30, 120, 65, 42, RED, 20))
    brushes.append(make_brush_band(rng, 20, 170, 210, 88, 115, 125, 38, BLUE, 18))
    brushes.append(make_brush_band(rng, 780, 30, 975, 115, 880, 65, 42, RED, 20))
    brushes.append(make_brush_band(rng, 790, 88, 980, 170, 885, 125, 38, BLUE, 18))

    # Middle sweeping bands behind stars & crest (Red, Blue, Red)
    brushes.append(make_brush_band(rng, 18, 390, 982, 390, 500, 290, 88, RED, 34))
    brushes.append(make_brush_band(rng, 18, 485, 982, 485, 500, 385, 92, BLUE, 36))
    brushes.append(make_brush_band(rng, 18, 580, 982, 580, 500, 480, 88, RED, 34))

    # Bottom banner behind date (thin red above, thick blue below)
    brushes.append(make_brush_band(rng, 45, 916, 955, 916, 500, 850, 26, RED, 18))
    brushes.append(make_brush_band(rng, 25, 962, 975, 962, 500, 896, 70, BLUE, 34))

    # Curved text paths
    # EL BICHO DE (arch)
    p_top1 = "M 145,152 Q 500,70 855,152"
    # LIBORSI (stronger arch)
    p_top2 = "M 75,312 Q 500,185 925,312"
    # CAMPEON (gentle arch)
    p_campeon = "M 65,868 Q 500,775 935,868"
    # Date path
    p_date = "M 160,962 Q 500,906 840,962"

    # Center crest at (500, 458)
    ccx, ccy = 500.0, 458.0
    p_crest_top = arc_path_cw(ccx, ccy, 131, -168, -12)
    p_crest_bot = arc_path_ccw(ccx, ccy, 154, 166, 14)
    liborsi_svg = liborsi_group(ccx, ccy + 3, 132)

    # 6 flanking stars (3 left, 3 right)
    star_coords = [
        (175, 362), (175, 458), (175, 554),
        (825, 362), (825, 458), (825, 554),
    ]
    flanking_stars = []
    for sx, sy in star_coords:
        pts = star_points(sx, sy, 39, 15.4)
        flanking_stars.append(
            f'<polygon points="{pts}" fill="none" stroke="{DARK_BLUE}" stroke-width="14" stroke-linejoin="round"/>\n'
            f'  <polygon points="{pts}" fill="none" stroke="{WHITE}" stroke-width="7" stroke-linejoin="round"/>\n'
            f'  <polygon points="{pts}" fill="{BLUE}"/>'
        )

    # Bottom white stars
    date_star_l = star_points(195, 947, 21, 8.4)
    date_star_r = star_points(805, 947, 21, 8.4)

    t_bicho = triple_text_on_path(
        "top1Arc", "EL BICHO DE",
        "Serifa BT, Source Serif 4, Noto Serif, DejaVu Serif, serif",
        92, "900", "2", outer_w=26, mid_w=14
    )
    t_liborsi = triple_text_on_path(
        "top2Arc", "LIBORSI",
        "Serifa BT, Source Serif 4, Noto Serif, DejaVu Serif, serif",
        172, "900", "3", outer_w=34, mid_w=18
    )
    t_campeon = triple_text_on_path(
        "campeonArc", "CAMPEON",
        "Bangers, Permanent Marker, Racing Sans One, sans-serif",
        182, "900", "6", outer_w=36, mid_w=19
    )

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="300mm" height="300mm" viewBox="0 0 1000 1000">
  <defs>
    <path id="top1Arc" d="{p_top1}"/>
    <path id="top2Arc" d="{p_top2}"/>
    <path id="campeonArc" d="{p_campeon}"/>
    <path id="dateArc" d="{p_date}"/>
    <path id="crestTopArc" d="{p_crest_top}"/>
    <path id="crestBotArc" d="{p_crest_bot}"/>
  </defs>

  <!-- 1. Dry-brush background strokes -->
  <g id="brush-strokes">
  {chr(10).join("  " + b for b in brushes)}
  </g>

  <!-- 2. Center Crest -->
  <g id="center-crest">
    <!-- Outer white halo + dark blue border -->
    <circle cx="{ccx}" cy="{ccy}" r="186" fill="{WHITE}" stroke="{DARK_BLUE}" stroke-width="7"/>
    <circle cx="{ccx}" cy="{ccy}" r="174" fill="none" stroke="{DARK_BLUE}" stroke-width="8.5"/>
    <!-- Main blue ring & solid white inner circle -->
    <circle cx="{ccx}" cy="{ccy}" r="142" fill="{WHITE}" stroke="{BLUE}" stroke-width="54"/>
    <circle cx="{ccx}" cy="{ccy}" r="115" fill="{WHITE}" stroke="{DARK_BLUE}" stroke-width="3"/>

    <text fill="{WHITE}" font-family="Poppins, Montserrat, DejaVu Sans, sans-serif" font-weight="800" font-size="25" letter-spacing="1.2">
      <textPath href="#crestTopArc" startOffset="50%" text-anchor="middle">ASOCIACION ATLETICA</textPath>
    </text>
    <circle cx="{ccx - 142}" cy="{ccy + 5}" r="6.5" fill="{WHITE}"/>
    <circle cx="{ccx + 142}" cy="{ccy + 5}" r="6.5" fill="{WHITE}"/>
    <text fill="{WHITE}" font-family="Poppins, Montserrat, DejaVu Sans, sans-serif" font-weight="800" font-size="23.5" letter-spacing="1">
      <textPath href="#crestBotArc" startOffset="50%" text-anchor="middle">ARGENTINOS JUNIORS</textPath>
    </text>

    <text x="{ccx}" y="{ccy - 58}" text-anchor="middle" fill="{BLACK}" font-family="Poppins, Montserrat, DejaVu Sans, sans-serif" font-weight="900" font-size="25">B° LIBORSI</text>
    {liborsi_svg}
    <text x="{ccx}" y="{ccy + 78}" text-anchor="middle" fill="{BLACK}" font-family="Poppins, Montserrat, DejaVu Sans, sans-serif" font-weight="900" font-size="25">FORMOSA</text>
  </g>

  <!-- 3. Flanking Blue Stars -->
  <g id="flanking-stars">
  {chr(10).join("  " + s for s in flanking_stars)}
  </g>

  <!-- 4. Top Titles -->
  {t_bicho}
  {t_liborsi}

  <!-- 5. Bottom Title CAMPEON -->
  {t_campeon}

  <!-- 6. Date Banner -->
  <polygon points="{date_star_l}" fill="{WHITE}"/>
  <polygon points="{date_star_r}" fill="{WHITE}"/>
  <text fill="{WHITE}" font-family="Poppins, Montserrat, DejaVu Sans, sans-serif" font-weight="900" font-style="italic" font-size="56" letter-spacing="3">
    <textPath href="#dateArc" startOffset="50%" text-anchor="middle">14 / 11 / 2026</textPath>
  </text>
</svg>
'''


def export_png(svg_path: Path, png_path: Path, dpi: int = 300) -> None:
    subprocess.run(
        [
            "inkscape",
            str(svg_path),
            "--export-type=png",
            f"--export-dpi={dpi}",
            "--export-background-opacity=0",
            "-o",
            str(png_path),
        ],
        check=True,
    )


def verify_png(png_path: Path) -> None:
    img = Image.open(png_path)
    w, h = img.size
    dpi = img.info.get("dpi")
    corner_alpha = img.getpixel((0, 0))[3]
    print(f"{png_path.name}: size={w}x{h}px, mode={img.mode}, dpi={dpi}, corner_alpha={corner_alpha}")


def main() -> None:
    front_svg = SRC_DIR / "frente-escudo.svg"
    front_svg.write_text(build_front_svg(), encoding="utf-8")

    # Also write a 200mm x 200mm version of the front crest
    front_20_svg = SRC_DIR / "frente-mediano-20x20cm.svg"
    front_20_svg.write_text(
        front_svg.read_text(encoding="utf-8").replace('width="120mm" height="120mm"', 'width="200mm" height="200mm"'),
        encoding="utf-8",
    )

    back_svg = SRC_DIR / "espalda-campeon.svg"
    back_svg.write_text(build_back_svg(), encoding="utf-8")

    exports = [
        (front_svg, OUT_DIR / "frente-escudo-12x12cm-300dpi.png"),
        (front_20_svg, OUT_DIR / "frente-mediano-20x20cm-300dpi.png"),
        (back_svg, OUT_DIR / "espalda-campeon-30x30cm-300dpi.png"),
    ]
    for s, p in exports:
        export_png(s, p, dpi=300)
        verify_png(p)


if __name__ == "__main__":
    main()
