#!/usr/bin/env python3
"""
Genera todas las piezas individuales del pedido DTF Textil Miriam Alvarez (2026-12-04)
en carpeta aislada `diseño_individuales/pedido-2026-12-04/`:
  - SVG vectoriales puros en `mm` (0 <text>, 0 <image>) para todos los diseños vectoriales
  - PNG RGBA transparentes a 300 DPI exactos en medidas reales
"""

import math
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
sys.path.insert(0, str(ROOT / "scripts"))
import hd_matte  # noqa: E402

PEDIDO_DIR = ROOT / "diseño_individuales" / "pedido-2026-12-04"
MASTERS_DIR = PEDIDO_DIR / "masters-hd"
SVG_DIR = PEDIDO_DIR / "svg"
PNG_DIR = PEDIDO_DIR / "png-300dpi"
SCRATCH_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/cb3e0708-0637-4ba7-b996-761b0457f9c6/scratch")

TANDA2_IVECO = ROOT / "tanda-2" / "output" / "textil" / "af-camion-iveco-desobstruccion-30cm-300dpi.png"
INKSCAPE = shutil.which("inkscape") or "/usr/bin/inkscape"
DPI = 300
PX_PER_CM = DPI / 2.54  # 118.11023622047244


def cm_to_px(cm: float) -> int:
    return int(round(cm * PX_PER_CM))


def mm_to_px(mm: float) -> int:
    return int(round(mm * DPI / 25.4))


# ---------------------------------------------------------------------------
# Utilidades SVG -> SVG puro (text-to-path + ajuste exacto a drawing) y PNG
# ---------------------------------------------------------------------------

def finalize_pure_svg_and_png(
    raw_svg: str,
    svg_out: Path,
    png_out: Path,
    max_w_mm: float | None = None,
    max_h_mm: float | None = None,
    exact_w_mm: float | None = None,
    exact_h_mm: float | None = None,
) -> tuple[float, float]:
    """
    Convierte un SVG con <text>/<textPath> a SVG vectorial puro (0 <text>, 0 <image>),
    calcula su bounding box real con `inkscape --query-all` para ajustar `viewBox` sin
    ningún recorte en ascendentes/descendentes, escala en `mm` a las medidas físicas
    exactas y exporta PNG RGBA a 300 DPI.
    """
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        raw_path = td_path / "raw.svg"
        plain_path = td_path / "plain.svg"
        query_path = td_path / "query.svg"
        raw_path.write_text(raw_svg, encoding="utf-8")

        subprocess.run(
            [
                INKSCAPE,
                str(raw_path),
                "--export-plain-svg",
                "--export-text-to-path",
                f"--export-filename={plain_path}",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        tree = ET.parse(plain_path)
        root = tree.getroot()
        vb = root.attrib.get("viewBox")
        if vb:
            vb_parts = [float(x) for x in vb.replace(",", " ").split()]
            vb_w, vb_h = vb_parts[2], vb_parts[3]
        else:
            vb_w, vb_h = 200.0, 200.0

        # Forzar temporalmente width/height en px iguales al viewBox para que
        # inkscape --query-all devuelva las coordenadas directamente en unidades viewBox
        q_tree = ET.parse(plain_path)
        q_root = q_tree.getroot()
        q_root.attrib["width"] = f"{vb_w}px"
        q_root.attrib["height"] = f"{vb_h}px"
        q_root.attrib["viewBox"] = f"0 0 {vb_w} {vb_h}"
        ET.register_namespace("", "http://www.w3.org/2000/svg")
        q_tree.write(query_path, encoding="utf-8", xml_declaration=True)

        q_out = subprocess.check_output(
            [INKSCAPE, "--query-all", str(query_path)],
            stderr=subprocess.DEVNULL,
        ).decode()
        first_line = q_out.strip().splitlines()[0].split(",")
        bx, by, bw, bh = float(first_line[1]), float(first_line[2]), float(first_line[3]), float(first_line[4])

        pad = max(0.25, min(bw, bh) * 0.004)
        nx, ny, nw, nh = bx - pad, by - pad, bw + 2 * pad, bh + 2 * pad
        aspect = nw / max(nh, 1e-6)

        if exact_w_mm is not None and exact_h_mm is not None:
            target_w_mm = exact_w_mm
            target_h_mm = exact_h_mm
        elif exact_w_mm is not None:
            target_w_mm = exact_w_mm
            target_h_mm = exact_w_mm / aspect
        elif exact_h_mm is not None:
            target_h_mm = exact_h_mm
            target_w_mm = exact_h_mm * aspect
        elif max_w_mm is not None and max_h_mm is not None:
            scale = min(max_w_mm / nw, max_h_mm / nh)
            target_w_mm = nw * scale
            target_h_mm = nh * scale
        else:
            target_w_mm = nw
            target_h_mm = nh

        root.attrib["width"] = f"{target_w_mm:.2f}mm"
        root.attrib["height"] = f"{target_h_mm:.2f}mm"
        root.attrib["viewBox"] = f"{nx:.4f} {ny:.4f} {nw:.4f} {nh:.4f}"
        ET.register_namespace("", "http://www.w3.org/2000/svg")
        tree.write(svg_out, encoding="utf-8", xml_declaration=True)

    target_w_px = mm_to_px(target_w_mm)
    target_h_px = mm_to_px(target_h_mm)
    subprocess.run(
        [
            INKSCAPE,
            str(svg_out),
            "--export-type=png",
            f"--export-width={target_w_px}",
            f"--export-height={target_h_px}",
            f"--export-filename={png_out}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    im = Image.open(png_out).convert("RGBA")
    arr = np.asarray(im, dtype=np.uint8).copy()
    arr[arr[:, :, 3] == 0, :3] = 0
    Image.fromarray(arr, mode="RGBA").save(png_out, dpi=(DPI, DPI))
    return target_w_mm / 10.0, target_h_mm / 10.0


# ---------------------------------------------------------------------------
# 1. Camión IVECO Desobstrucción con patente pixelada (34 cm y 9 cm)
# ---------------------------------------------------------------------------

def build_iveco_pixelada() -> None:
    print("[1/8] Generando Camión IVECO patente pixelada (34 cm y 9 cm)...")
    src = Image.open(TANDA2_IVECO).convert("RGBA")
    w, h = src.size  # 3543 x 1808

    # Polígono exacto del interior de la patente GE 281JGS cubriendo hasta el borde derecho
    plate_poly = [(446, 1183), (626, 1203), (623, 1285), (444, 1264)]
    xs = [p[0] for p in plate_poly]
    ys = [p[1] for p in plate_poly]
    x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)

    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).polygon(plate_poly, fill=255)
    mask_crop = mask.crop((x0, y0, x1, y1))

    plate_crop = src.crop((x0, y0, x1, y1)).convert("RGB")
    block_size = 14  # ~12 x 6 bloques gruesos, caracteres 100% ilegibles
    small_w = max(4, round((x1 - x0) / block_size))
    small_h = max(3, round((y1 - y0) / block_size))
    pixelated_crop = plate_crop.resize((small_w, small_h), Image.Resampling.BOX).resize(
        (x1 - x0, y1 - y0), Image.Resampling.NEAREST
    )

    out_master = src.copy()
    rgb_master = out_master.convert("RGB")
    rgb_master.paste(pixelated_crop, (x0, y0), mask_crop)
    out_master = Image.merge("RGBA", (*rgb_master.split(), src.getchannel("A")))

    # Guardar recorte de verificación de patente
    check_crop = out_master.crop((354, 1120, 744, 1337))
    bg_check = Image.new("RGBA", check_crop.size, (32, 36, 42, 255))
    bg_check.alpha_composite(check_crop)
    bg_check.convert("RGB").save(SCRATCH_DIR / "check_iveco_patente_pixelada.png")

    for target_w_cm, fname in (
        (34.0, "af-camion-iveco-34cm-patente-pixelada-300dpi.png"),
        (9.0, "af-camion-iveco-gonzalo-9cm-patente-pixelada-300dpi.png"),
    ):
        tw_px = cm_to_px(target_w_cm)
        th_px = int(round(out_master.height * (tw_px / out_master.width)))
        resized = hd_matte.finalize_dtf_rgba(
            out_master,
            target_size=(tw_px, th_px),
            alpha_floor=20,
            alpha_ceil=235,
            tight_crop=False,
        )
        out_p = PNG_DIR / fname
        resized.save(out_p, dpi=(DPI, DPI))
        print(f"  -> {fname}: {resized.width}x{resized.height} px ({resized.width/PX_PER_CM:.2f} x {resized.height/PX_PER_CM:.2f} cm)")


# ---------------------------------------------------------------------------
# 2. PREVENCIÓN (30 x 10 cm max, remera negra) + EL SITIO manga (7 cm respaldo)
# ---------------------------------------------------------------------------

def build_prevencion_and_el_sitio() -> None:
    print("[2/8] Generando PREVENCIÓN (30x10 cm) y respaldo EL SITIO manga (7 cm)...")

    # Colocar cada carácter de PREVENCIÓN sobre un arco suave convexo hacia arriba
    # con inclinación itálica deportiva (-10 deg) idéntica a ref-prevencion-el-sitio.jpg
    word = "PREVENCIÓN"
    # Posiciones horizontales aproximadas con kerning equilibrado en unidad viewBox 300x100
    advances = {
        "P": 24.0, "R": 24.5, "E": 22.5, "V": 24.0, "É": 22.5,
        "N": 25.5, "C": 23.5, "I": 14.5, "Ó": 24.5, "O": 24.5,
    }
    total_adv = sum(advances.get(c, 22.0) for c in word)
    x_cursor = 150.0 - total_adv / 2.0
    letters_svg = []
    for ch in word:
        adv = advances.get(ch, 22.0)
        cx = x_cursor + adv / 2.0
        # Arco suave: sube ~7 unidades en el centro (x=150) respecto a los extremos (x=30..270)
        norm = (cx - 150.0) / 120.0
        cy = 56.0 + 7.5 * (norm * norm)
        slope_deg = math.degrees(math.atan2(15.0 * norm / 120.0, 1.0))
        # Combinar rotación tangente al arco + inclinación deportiva skewX(-11)
        letters_svg.append(
            f'<text x="0" y="0" text-anchor="middle" '
            f'font-family="Anton" font-size="46" letter-spacing="0.4" fill="#FFFFFF" '
            f'transform="translate({cx:.2f},{cy:.2f}) rotate({slope_deg:.2f}) skewX(-11)">{ch}</text>'
        )
        x_cursor += adv

    # Swoosh rojo debajo: arco ascendente hacia el centro, grueso en izquierda y punta afilada derecha
    prev_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="300mm" height="100mm" viewBox="0 0 300 100">
  <g id="prevencion-texto">
    {"".join(letters_svg)}
  </g>
  <g id="swoosh-rojo">
    <path d="M 32.0,78.5
             C 88.0,61.0 184.0,55.5 268.0,65.5
             C 192.0,61.0 95.0,67.5 34.5,82.0 Z"
          fill="#E21A22"/>
  </g>
</svg>"""
    w_cm, h_cm = finalize_pure_svg_and_png(
        prev_svg,
        SVG_DIR / "prevencion-30x10.svg",
        PNG_DIR / "prevencion-30x10cm-300dpi.png",
        max_w_mm=300.0,
        max_h_mm=100.0,
    )
    print(f"  -> prevencion-30x10cm-300dpi.png: {w_cm:.2f} x {h_cm:.2f} cm")

    # Respaldo suelto: EL SITIO para manga (7.0 cm ancho)
    sitio_svg = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="70mm" height="55mm" viewBox="0 0 140 110">
  <g id="el-sitio-texto" fill="#FFFFFF" text-anchor="middle">
    <text x="72" y="38" font-family="Bangers" font-size="30" letter-spacing="1.5"
          transform="rotate(-5 72 38) skewX(-8)">EL</text>
    <text x="70" y="75" font-family="Bangers" font-size="44" letter-spacing="1.8"
          transform="rotate(-6 70 75) skewX(-10)">SITIO</text>
  </g>
  <g id="el-sitio-swoosh">
    <path d="M 16,92 C 45,76 92,70 128,74 C 94,75 50,82 18,95 Z" fill="#E21A22"/>
  </g>
</svg>"""
    sw_cm, sh_cm = finalize_pure_svg_and_png(
        sitio_svg,
        SVG_DIR / "prevencion-el-sitio-manga.svg",
        PNG_DIR / "prevencion-el-sitio-manga-7cm-300dpi.png",
        exact_w_mm=70.0,
    )
    print(f"  -> prevencion-el-sitio-manga-7cm-300dpi.png (respaldo): {sw_cm:.2f} x {sh_cm:.2f} cm")


# ---------------------------------------------------------------------------
# 3. MATEO Construcciones (8.0 x 3.0 cm, SVG vectorial puro sin fondo celeste)
# ---------------------------------------------------------------------------

def build_mateo_construcciones() -> None:
    print("[3/8] Generando MATEO Construcciones (8.0 x 3.0 cm, SVG puro sin celeste)...")

    # Coordenadas del viewBox: 240 x 90 (relación 8:3 exacta)
    # Contorno blanco sólido (#FFFFFF) formando hexágono a la izquierda + rectángulo cartel a la derecha
    # Cubo M isométrico 3D + barra azul #1B3688 + tipografía corporativa MATEO / Construcciones
    mateo_svg = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="80mm" height="30mm" viewBox="0 0 240 90">
  <g id="contorno-blanco">
    <polygon points="48,3 89,26 89,22 235,22 235,77 82,77 48,88 7,65 7,26"
             fill="#FFFFFF" stroke="#FFFFFF" stroke-width="2.5" stroke-linejoin="round"/>
  </g>
  <g id="cubo-m-isometrico">
    <!-- Sombra/fondo del hueco interno en V de la M -->
    <polygon points="27,26 48,14 69,26 48,38" fill="#1E1E1E"/>
    <!-- Bisel gris superior izquierdo (pilar izquierdo de la M) -->
    <polygon points="15,31 27,24 46,35 34,42" fill="#A8A8A8"/>
    <!-- Bisel gris superior derecho (pilar central/derecho de la M) -->
    <polygon points="48,12 60,19 79,30 67,37" fill="#A8A8A8"/>
    <!-- Cara lateral izquierda negra/gris muy oscuro del cubo -->
    <polygon points="15,31 34,42 34,70 15,59" fill="#1E1E1E"/>
    <!-- Cara interna oscura de la segunda columna -->
    <polygon points="48,36 62,44 62,67 48,59" fill="#1E1E1E"/>
    <!-- Letra M frontal azul + barra azul inferior continua -->
    <path d="M 34,42 L 42,46.5 L 48,36 L 62,44 L 62,27 L 79,30 L 79,67.5
             L 86,63.5 L 228,63.5 L 228,70.5 L 84,70.5 L 48,81.5
             L 15,62.5 L 15,59 L 48,78 L 69,66 L 69,43
             L 56,51 L 48,46.5 L 41,54 L 34,50 Z"
          fill="#1B3688" fill-rule="evenodd"/>
    <!-- Refuerzo limpio de cara frontal de M azul -->
    <polygon points="34,42 41,46 48,55 56,41 62,44 62,69 69,65 69,36 79,30 79,67 48,81 15,62 15,58 48,77 72,64 72,41 58,49 48,62 39,52 34,49"
             fill="#1B3688"/>
  </g>
</svg>"""
    # Rehagamos el cubo M con geometría isométrica ultra precisa mirando /tmp/mateo_crop.png:
    # Mirando /tmp/mateo_crop.png de cerca:
    # - El logo tiene un hexágono blanco a la izquierda unido a un rectángulo blanco a la derecha (top y=18, bottom y=77).
    # - Dentro del hexágono:
    #   * Hay DOS bloques negros gruesos paralelos inclinados hacia atrás-izquierda (como dos paredes paralelas vistas desde la esquina frontal derecha):
    #     1) Bloque izquierdo frontal: cara vertical izquierda negra (#191B1E) con tope inclinado gris claro (#A8ADB3) que sube hacia atrás-izquierda.
    #     2) Bloque trasero derecho: detrás del primero, separado por una ranura vertical, con cara lateral izquierda negra y tope inclinado gris claro (#A8ADB3).
    #   * En el frente derecho (mirando hacia el texto), una gran letra "M" azul marino (#1B3688) conecta ambos bloques en diagonal/zig-zag:
    #     - Pata izquierda azul bajando a lo largo del frente del primer bloque, bordeando abajo por la base del cubo (diagonal azul bajo los dos bloques negros),
    #     - Sube al medio conectando ambos bloques, baja y sube al tope del bloque trasero derecho, formando la M frontal azul!
    #   * Desde la esquina inferior de esa M (el vértice abajo-centro-derecha del cubo), la línea azul (#1B3688) continúa formando un codo hacia arriba-derecha hasta quedar horizontal debajo de "Construcciones" hasta el borde derecho!
    mateo_svg = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="80mm" height="30mm" viewBox="0 0 240 90">
  <g id="silueta-blanca">
    <polygon points="46,4 84,21 234,21 234,76 84,76 46,87 6,66 6,25"
             fill="#FFFFFF" stroke="#FFFFFF" stroke-width="2" stroke-linejoin="round"/>
  </g>

  <g id="isotipo-m-cubo">
    <!-- Ranura oscura profunda entre los dos bloques paralelos -->
    <polygon points="33,22 46,29 59,36 59,58 33,44" fill="#191B1E"/>

    <!-- Bloque trasero derecho: tope gris claro + cara lateral izquierda negra -->
    <polygon points="34,20 44,14 76,31 66,37" fill="#A8ADB3"/>
    <polygon points="34,20 44,25 44,52 34,46" fill="#191B1E"/>

    <!-- Bloque delantero izquierdo: cara lateral izquierda negra + tope gris claro -->
    <polygon points="15,31 44,46 44,72 15,57" fill="#191B1E"/>
    <polygon points="15,31 25,25 53,40 44,46" fill="#A8ADB3"/>

    <!-- Letra M azul corporativa en frente derecho + zócalo base + barra horizontal -->
    <path d="M 15,58.5
             L 44,73.5
             L 44,46
             L 53,40
             L 59,54
             L 66,37
             L 76,31
             L 76,63
             L 86,59.5
             L 227,59.5
             L 227,66.5
             L 88,66.5
             L 47,81.5
             L 15,64 Z"
          fill="#1B3688"/>
    <!-- Contraste sutil blanco entre patas de la M en la base para nitidez -->
    <polygon points="52,55 59,66 66,51 66,68 52,72" fill="#FFFFFF"/>
  </g>

  <g id="mateo-texto">
    <text x="88" y="42" font-family="Archivo Black" font-size="25" fill="#1B3688"
          transform="translate(88,0) scale(1.24,1.0) translate(-88,0)">MATEO</text>
    <text x="89" y="55" font-family="Poppins" font-weight="500" font-size="11.2" fill="#2A3A6A"
          letter-spacing="0.4"
          transform="translate(89,0) scale(1.17,1.0) translate(-89,0)">Construcciones</text>
  </g>
</svg>"""
    w_cm, h_cm = finalize_pure_svg_and_png(
        mateo_svg,
        SVG_DIR / "mateo-construcciones.svg",
        PNG_DIR / "mateo-construcciones-8x3cm-300dpi.png",
        exact_w_mm=80.0,
    )
    print(f"  -> mateo-construcciones-8x3cm-300dpi.png: {w_cm:.2f} x {h_cm:.2f} cm")


# ---------------------------------------------------------------------------
# 4. Body Navideño HO HO HO (18 cm y 15 cm)
# ---------------------------------------------------------------------------

def build_body_ho_ho_ho() -> None:
    print("[4/8] Procesando Body HO HO HO HD (18 cm y 15 cm)...")
    src = Image.open(MASTERS_DIR / "body-ho-ho-ho-hd.png").convert("RGB")
    up_w, up_h = src.width * 3, src.height * 3
    up = hd_matte.upscale_hd_clean(src, up_w, up_h, SCRATCH_DIR, "hohoho")

    arr = np.asarray(up, dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    sat = arr.max(axis=2) - arr.min(axis=2)
    is_paper = (lum >= 242.0) & (sat <= 20.0)

    # Exterior desde bordes
    bg_mask = hd_matte.flood_fill_seeds(is_paper, hd_matte.border_seeds(up_h, up_w, step=1))

    # Inspeccionar componentes blancos internos para limpiar SOLO huecos de papel genuinos
    # (centro grande de la O superior, 3 bolsillos entre ramas/esferas y los 6 lazos en la base)
    # y proteger rayas, lunares, chevrones y brillos blancos propios.
    comps = hd_matte.find_internal_components(is_paper, bg_mask, min_area=120)
    to_clear = []
    for c in comps:
        cx_n, cy_n = c["cx_norm"], c["cy_norm"]
        area = c["area"]
        # 1. Centro grande hueco de la "O" roja superior (area=27757; lunares son < 4000)
        if 0.45 <= cx_n <= 0.53 and 0.25 <= cy_n <= 0.32 and area > 12000:
            to_clear.append(c)
            print(f"  + Limpiando centro O superior: area={area}, pos=({cx_n:.3f},{cy_n:.3f})")
        # 2. Tres bolsillos entre ramas del árbol y esferas exteriores
        elif (
            (0.72 <= cx_n <= 0.79 and 0.39 <= cy_n <= 0.45 and area > 5000)
            or (0.25 <= cx_n <= 0.31 and 0.51 <= cy_n <= 0.57 and area > 1000)
            or (0.84 <= cx_n <= 0.90 and 0.61 <= cy_n <= 0.67 and area > 2000)
        ):
            to_clear.append(c)
            print(f"  + Limpiando bolsillo entre rama/esfera: area={area}, pos=({cx_n:.3f},{cy_n:.3f})")
        # 3. Lazos de regalos en la base (y >= 0.72, extremos izquierda/derecha)
        elif cy_n >= 0.72 and area < 6000 and (cx_n < 0.38 or cx_n > 0.87):
            to_clear.append(c)
            print(f"  + Limpiando lazo regalo: area={area}, pos=({cx_n:.3f},{cy_n:.3f})")

    if to_clear:
        bg_mask = hd_matte.mark_components(bg_mask, to_clear)
    soft_paper = (lum >= 224.0) & (sat <= 28.0)
    bg_mask = hd_matte.expand_bg_into(bg_mask, soft_paper)

    matted = hd_matte.matte_from_white_bg(up, bg_mask, edge_radius_px=4)
    # Tight crop antes de escalar a 18 cm y 15 cm
    tight = hd_matte.finalize_dtf_rgba(matted, target_size=None, alpha_floor=24, alpha_ceil=234, tight_crop=True)

    for target_cm in (18.0, 15.0):
        max_px = cm_to_px(target_cm)
        scale = max_px / max(tight.width, tight.height)
        tw = int(round(tight.width * scale))
        th = int(round(tight.height * scale))
        out_im = hd_matte.finalize_dtf_rgba(tight, target_size=(tw, th), alpha_floor=22, alpha_ceil=236, tight_crop=False)
        fname = f"body-ho-ho-ho-{int(target_cm)}cm-300dpi.png"
        out_im.save(PNG_DIR / fname, dpi=(DPI, DPI))
        print(f"  -> {fname}: {out_im.width}x{out_im.height} px ({out_im.width/PX_PER_CM:.2f} x {out_im.height/PX_PER_CM:.2f} cm)")


# ---------------------------------------------------------------------------
# 5. Nombres para body: Santino (3 cm) y Alanna (4 cm) — Negro y Blanco
# ---------------------------------------------------------------------------

def build_body_names() -> None:
    print("[5/8] Generando nombres body Santino (3 cm) y Alanna (4 cm) negro/blanco...")
    specs = [
        ("Santino", "santino", 30.0),
        ("Alanna", "alanna", 40.0),
    ]
    for display_name, slug, width_mm in specs:
        for color_name, color_hex in (("negro", "#0A0A0A"), ("blanco", "#FFFFFF")):
            raw_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="180mm" height="90mm" viewBox="0 0 180 90">
  <text x="90" y="56" text-anchor="middle" font-family="Pacifico" font-size="26" fill="{color_hex}">{display_name}</text>
</svg>"""
            cm_lbl = int(round(width_mm / 10.0))
            svg_p = SVG_DIR / f"body-nombre-{slug}-{color_name}.svg"
            png_p = PNG_DIR / f"body-nombre-{slug}-{color_name}-{cm_lbl}cm-300dpi.png"
            w_cm, h_cm = finalize_pure_svg_and_png(raw_svg, svg_p, png_p, exact_w_mm=width_mm)
            print(f"  -> {png_p.name}: {w_cm:.2f} x {h_cm:.2f} cm")


# ---------------------------------------------------------------------------
# 6. Graduación Cami (25 x 25 cm max, remera negra, "Detrás de una graduada")
# ---------------------------------------------------------------------------

def star_pts(cx: float, cy: float, r_out: float, r_in: float, n: int = 5, rot: float = -90.0) -> str:
    pts = []
    for i in range(n * 2):
        r = r_out if i % 2 == 0 else r_in
        a = math.radians(rot + i * 180.0 / n)
        pts.append(f"{cx + r * math.cos(a):.2f},{cy + r * math.sin(a):.2f}")
    return " ".join(pts)


def build_graduacion_cami() -> None:
    print("[6/8] Generando Graduación CAMI (25x25 cm max, remera negra)...")
    # ViewBox 250 x 250 mm
    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="250mm" height="250mm" viewBox="0 0 250 250">
  <defs>
    <linearGradient id="goldMeta" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#8C6112"/>
      <stop offset="22%" stop-color="#E7C25D"/>
      <stop offset="48%" stop-color="#FFF2AE"/>
      <stop offset="75%" stop-color="#C89428"/>
      <stop offset="100%" stop-color="#8C6112"/>
    </linearGradient>
    <linearGradient id="goldHoriz" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#9A6B14"/>
      <stop offset="25%" stop-color="#E7C25D"/>
      <stop offset="50%" stop-color="#FFF2AE"/>
      <stop offset="75%" stop-color="#C89428"/>
      <stop offset="100%" stop-color="#8C6112"/>
    </linearGradient>
    <linearGradient id="goldDark" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#B07A16"/>
      <stop offset="100%" stop-color="#6E4708"/>
    </linearGradient>
  </defs>

  <!-- Línea 1: Detrás de una -->
  <text x="125" y="34" text-anchor="middle" font-family="Merriweather" font-weight="900"
        font-size="25.5" fill="#FFFFFF">Detrás de una</text>

  <!-- Birrete dorado inclinado sobre la "g" de graduada -->
  <g transform="translate(49,49) scale(0.92) rotate(-9)">
    <path d="M -17,5 L -14,16 Q 0,21 14,16 L 17,5 Z" fill="url(#goldDark)" stroke="#F6E299" stroke-width="0.7" stroke-linejoin="round"/>
    <polygon points="0,-10 31,0 0,10 -31,0" fill="url(#goldMeta)" stroke="#FFF2AE" stroke-width="0.8" stroke-linejoin="round"/>
    <circle cx="0" cy="-0.5" r="1.8" fill="#FFF2AE"/>
    <path d="M 0,-0.5 L 22,5 L 24,14" fill="none" stroke="url(#goldHoriz)" stroke-width="1.5" stroke-linecap="round"/>
    <path d="M 22.5,14 L 20,23 L 28,23 L 25.5,14 Z" fill="url(#goldMeta)"/>
  </g>

  <!-- Línea 2: graduada -->
  <text x="131" y="83" text-anchor="middle" font-family="Kaushan Script"
        font-size="45" fill="url(#goldHoriz)">graduada</text>

  <!-- Línea 3: ★ CAMI ★ -->
  <polygon points="{star_pts(64, 108, 6.2, 2.5)}" fill="#FFFFFF"/>
  <text x="125" y="117" text-anchor="middle" font-family="Fredoka One"
        font-size="26" letter-spacing="3.5" fill="#FFFFFF">CAMI</text>
  <polygon points="{star_pts(186, 108, 6.2, 2.5)}" fill="#FFFFFF"/>

  <!-- Línea 4: hay una MAMÁ -->
  <text x="125" y="148" text-anchor="middle" font-family="Merriweather" font-weight="900"
        font-size="25.5" fill="#FFFFFF">hay una <tspan font-size="29">MAMÁ</tspan></text>

  <!-- Línea 5: orgullosa que siempre -->
  <text x="125" y="172" text-anchor="middle" font-family="Merriweather" font-weight="700"
        font-size="16.8" fill="url(#goldHoriz)">orgullosa que siempre</text>

  <!-- Línea 6: creyó en ti -->
  <text x="125" y="198" text-anchor="middle" font-family="Kaushan Script"
        font-size="28.5" fill="#FFFFFF">creyó en ti</text>

  <!-- Cinta / Banner PROMO 2026 -->
  <g transform="translate(125,226)">
    <!-- Colas traseras con corte en V -->
    <polygon points="-84,-9 -105,-6 -98,4 -105,14 -80,12" fill="url(#goldDark)" stroke="#4A2E02" stroke-width="0.7" stroke-linejoin="round"/>
    <polygon points="84,-9 105,-6 98,4 105,14 80,12" fill="url(#goldDark)" stroke="#4A2E02" stroke-width="0.7" stroke-linejoin="round"/>
    <!-- Dobleces -->
    <polygon points="-84,10 -78,13 -78,7" fill="#4A2E02"/>
    <polygon points="84,10 78,13 78,7" fill="#4A2E02"/>
    <!-- Cuerpo principal -->
    <rect x="-84" y="-14" width="168" height="25" rx="6" fill="url(#goldHoriz)" stroke="#FFF2AE" stroke-width="0.9"/>
    <rect x="-81" y="-11.5" width="162" height="20" rx="4.5" fill="none" stroke="#8C6112" stroke-width="0.6" opacity="0.65"/>
    <text x="0" y="6.5" text-anchor="middle" font-family="Anton" font-size="21" letter-spacing="1.4" fill="#141414">PROMO 2026</text>
  </g>
</svg>"""
    w_cm, h_cm = finalize_pure_svg_and_png(
        svg,
        SVG_DIR / "graduacion-cami-remera-negra.svg",
        PNG_DIR / "graduacion-cami-remera-negra-25cm-300dpi.png",
        max_w_mm=250.0,
        max_h_mm=250.0,
    )
    print(f"  -> graduacion-cami-remera-negra-25cm-300dpi.png: {w_cm:.2f} x {h_cm:.2f} cm")


def build_graduacion_sin_nombre() -> None:
    print("[6b/9] Generando Graduación 'Detrás de una graduada' SIN nombre (25x25 cm max, remera negra)...")
    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="250mm" height="250mm" viewBox="0 0 250 250">
  <defs>
    <linearGradient id="goldMeta" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#8C6112"/>
      <stop offset="22%" stop-color="#E7C25D"/>
      <stop offset="48%" stop-color="#FFF2AE"/>
      <stop offset="75%" stop-color="#C89428"/>
      <stop offset="100%" stop-color="#8C6112"/>
    </linearGradient>
    <linearGradient id="goldHoriz" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#9A6B14"/>
      <stop offset="25%" stop-color="#E7C25D"/>
      <stop offset="50%" stop-color="#FFF2AE"/>
      <stop offset="75%" stop-color="#C89428"/>
      <stop offset="100%" stop-color="#8C6112"/>
    </linearGradient>
    <linearGradient id="goldDark" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#B07A16"/>
      <stop offset="100%" stop-color="#6E4708"/>
    </linearGradient>
  </defs>

  <!-- Línea 1: Detrás de una -->
  <text x="125" y="34" text-anchor="middle" font-family="Merriweather" font-weight="900"
        font-size="26.5" fill="#FFFFFF">Detrás de una</text>

  <!-- Birrete dorado inclinado sobre la "g" de graduada -->
  <g transform="translate(46,51) scale(0.95) rotate(-9)">
    <path d="M -17,5 L -14,16 Q 0,21 14,16 L 17,5 Z" fill="url(#goldDark)" stroke="#F6E299" stroke-width="0.7" stroke-linejoin="round"/>
    <polygon points="0,-10 31,0 0,10 -31,0" fill="url(#goldMeta)" stroke="#FFF2AE" stroke-width="0.8" stroke-linejoin="round"/>
    <circle cx="0" cy="-0.5" r="1.8" fill="#FFF2AE"/>
    <path d="M 0,-0.5 L 22,5 L 24,14" fill="none" stroke="url(#goldHoriz)" stroke-width="1.5" stroke-linecap="round"/>
    <path d="M 22.5,14 L 20,23 L 28,23 L 25.5,14 Z" fill="url(#goldMeta)"/>
  </g>

  <!-- Línea 2: graduada -->
  <text x="132" y="88" text-anchor="middle" font-family="Kaushan Script"
        font-size="47" fill="url(#goldHoriz)">graduada</text>

  <!-- Línea 3: hay una MAMÁ (acercada limpiamente sin renglón de nombre) -->
  <text x="125" y="130" text-anchor="middle" font-family="Merriweather" font-weight="900"
        font-size="26.5" fill="#FFFFFF">hay una <tspan font-size="30.5">MAMÁ</tspan></text>

  <!-- Línea 4: orgullosa que siempre -->
  <text x="125" y="157" text-anchor="middle" font-family="Merriweather" font-weight="700"
        font-size="17.5" fill="url(#goldHoriz)">orgullosa que siempre</text>

  <!-- Línea 5: creyó en ti -->
  <text x="125" y="187" text-anchor="middle" font-family="Kaushan Script"
        font-size="30" fill="#FFFFFF">creyó en ti</text>

  <!-- Cinta / Banner PROMO 2026 -->
  <g transform="translate(125,219)">
    <polygon points="-84,-9 -105,-6 -98,4 -105,14 -80,12" fill="url(#goldDark)" stroke="#4A2E02" stroke-width="0.7" stroke-linejoin="round"/>
    <polygon points="84,-9 105,-6 98,4 105,14 80,12" fill="url(#goldDark)" stroke="#4A2E02" stroke-width="0.7" stroke-linejoin="round"/>
    <polygon points="-84,10 -78,13 -78,7" fill="#4A2E02"/>
    <polygon points="84,10 78,13 78,7" fill="#4A2E02"/>
    <rect x="-84" y="-14" width="168" height="25" rx="6" fill="url(#goldHoriz)" stroke="#FFF2AE" stroke-width="0.9"/>
    <rect x="-81" y="-11.5" width="162" height="20" rx="4.5" fill="none" stroke="#8C6112" stroke-width="0.6" opacity="0.65"/>
    <text x="0" y="6.5" text-anchor="middle" font-family="Anton" font-size="21" letter-spacing="1.4" fill="#141414">PROMO 2026</text>
  </g>
</svg>"""
    w_cm, h_cm = finalize_pure_svg_and_png(
        svg,
        SVG_DIR / "graduacion-sin-nombre-remera-negra.svg",
        PNG_DIR / "graduacion-sin-nombre-remera-negra-25cm-300dpi.png",
        max_w_mm=250.0,
        max_h_mm=250.0,
    )
    print(f"  -> graduacion-sin-nombre-remera-negra-25cm-300dpi.png: {w_cm:.2f} x {h_cm:.2f} cm")


# ---------------------------------------------------------------------------
# 7. Graduación Promoción 2026 sin nombre (25 x 25 cm max, remera negra)
# ---------------------------------------------------------------------------

def build_laurel_branch(side: int) -> str:
    """
    Rama de laurel vectorial dorada metálica alrededor de la base.
    side = -1 (izquierda) o +1 (derecha).
    """
    # Puntos a lo largo del arco desde abajo hacia arriba
    leaves = []
    # Curva paramétrica en lado izquierdo (reflejada si side==1)
    pts = [
        (78, 213, -55, 0.96),
        (67, 207, -42, 0.92),
        (57, 199, -28, 0.88),
        (49, 190, -15, 0.84),
        (43, 179, -2, 0.80),
        (40, 168, 10, 0.74),
    ]
    stem_pts = " ".join(f"{125 + side * (125 - x):.1f},{y:.1f}" for x, y, _, _ in pts)
    out = [f'<polyline points="{stem_pts}" fill="none" stroke="url(#goldMeta)" stroke-width="1.4" stroke-linecap="round"/>']
    for x, y, ang, sc in pts:
        px = 125 + side * (125 - x)
        # Hoja exterior y hoja interior en cada nodo
        for d_ang, off in ((-28, 0.0), (26, 0.0)):
            a_deg = (ang + d_ang) if side == -1 else (180 - (ang + d_ang))
            # Hoja en forma de almendra apuntando en a_deg
            rad = math.radians(a_deg)
            len_l = 12.5 * sc
            wid_l = 4.2 * sc
            ex = px + len_l * math.cos(rad)
            ey = y + len_l * math.sin(rad)
            nx = -math.sin(rad) * wid_l
            ny = math.cos(rad) * wid_l
            mx = px + 0.52 * len_l * math.cos(rad)
            my = y + 0.52 * len_l * math.sin(rad)
            out.append(
                f'<path d="M {px:.2f},{y:.2f} Q {mx+nx:.2f},{my+ny:.2f} {ex:.2f},{ey:.2f} '
                f'Q {mx-nx:.2f},{my-ny:.2f} {px:.2f},{y:.2f} Z" fill="url(#goldMeta)"/>'
            )
    return "\n    ".join(out)


def build_graduacion_promocion_sin_nombre() -> None:
    print("[7/8] Generando Graduación Promoción 2026 sin nombre (25x25 cm max, remera negra)...")

    # Corazón hueco vectorial grueso
    heart_outline = (
        '<path d="M 0,4.2 C -1.5,-2.5 -10.5,-3.2 -10.5,3.0 '
        'C -10.5,8.6 -2.0,13.5 0,16.5 C 2.0,13.5 10.5,8.6 10.5,3.0 '
        'C 10.5,-3.2 1.5,-2.5 0,4.2 Z" '
        'fill="none" stroke="#141414" stroke-width="2.4" stroke-linejoin="round"/>'
    )

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="250mm" height="250mm" viewBox="0 0 250 250">
  <defs>
    <linearGradient id="goldMeta" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#8C6112"/>
      <stop offset="22%" stop-color="#E7C25D"/>
      <stop offset="48%" stop-color="#FFF2AE"/>
      <stop offset="75%" stop-color="#C89428"/>
      <stop offset="100%" stop-color="#8C6112"/>
    </linearGradient>
    <linearGradient id="goldHoriz" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#9A6B14"/>
      <stop offset="25%" stop-color="#E7C25D"/>
      <stop offset="50%" stop-color="#FFF2AE"/>
      <stop offset="75%" stop-color="#C89428"/>
      <stop offset="100%" stop-color="#8C6112"/>
    </linearGradient>
  </defs>

  <!-- Línea 1-2: ★ Así como hoy / celebramos ★ -->
  <polygon points="{star_pts(44, 38, 7.2, 2.9)}" fill="url(#goldMeta)"/>
  <text x="125" y="34" text-anchor="middle" font-family="Lobster Two" font-weight="bold" font-style="italic"
        font-size="22.5" fill="#FFFFFF" transform="rotate(-4 125 34)">Así como hoy</text>
  <text x="125" y="54" text-anchor="middle" font-family="Lobster Two" font-weight="bold" font-style="italic"
        font-size="20.5" fill="#FFFFFF" transform="rotate(-4 125 54)">celebramos</text>
  <polygon points="{star_pts(204, 32, 7.2, 2.9)}" fill="url(#goldMeta)"/>

  <!-- Línea 3: su Graduación, -->
  <text x="36" y="83" text-anchor="middle" font-family="Lobster Two" font-weight="bold" font-style="italic"
        font-size="14.5" fill="#FFFFFF" transform="rotate(-4 36 83)">su</text>
  <text x="137" y="89" text-anchor="middle" font-family="Kaushan Script"
        font-size="34.5" fill="url(#goldHoriz)" transform="rotate(-4 137 89)">Graduación,</text>

  <!-- Línea 4: también celebramos su -->
  <text x="125" y="114" text-anchor="middle" font-family="Lobster Two" font-weight="bold" font-style="italic"
        font-size="17.8" fill="#FFFFFF" transform="rotate(-3.5 125 114)">también celebramos su</text>

  <!-- Línea 5: ★ esfuerzo, disciplina ★ -->
  <polygon points="{star_pts(44, 129, 3.6, 1.5)}" fill="url(#goldMeta)"/>
  <text x="125" y="135" text-anchor="middle" font-family="Lobster Two" font-weight="bold" font-style="italic"
        font-size="17.8" fill="#FFFFFF" transform="rotate(-3.5 125 135)">esfuerzo, disciplina</text>
  <polygon points="{star_pts(206, 125, 3.6, 1.5)}" fill="url(#goldMeta)"/>

  <!-- Línea 6: ★ y perseverancia. ★ -->
  <polygon points="{star_pts(35, 148, 7.5, 3.0)}" fill="url(#goldMeta)"/>
  <text x="125" y="155" text-anchor="middle" font-family="Lobster Two" font-weight="bold" font-style="italic"
        font-size="18.2" fill="#FFFFFF" transform="rotate(-3.5 125 155)">y perseverancia.</text>
  <polygon points="{star_pts(214, 143, 7.5, 3.0)}" fill="url(#goldMeta)"/>

  <!-- Línea 7: ¡Estamos muy orgullosos -->
  <text x="125" y="174" text-anchor="middle" font-family="Lobster Two" font-weight="bold" font-style="italic"
        font-size="14.6" fill="#FFFFFF" transform="rotate(-3 125 174)">¡Estamos muy orgullosos</text>

  <!-- Laureles laterales dorados -->
  <g id="laureles">
    {build_laurel_branch(-1)}
    {build_laurel_branch(1)}
  </g>

  <!-- Cinta ondulada dorada con ★ de ti! ♡ -->
  <g transform="translate(125,199) rotate(-2)">
    <path d="M -64,-12 C -24,-16 24,-10 64,-15 L 57,-2 L 65,12
             C 24,15 -24,9 -65,14 L -57,1 Z"
          fill="url(#goldHoriz)" stroke="#FFF2AE" stroke-width="0.7" stroke-linejoin="round"/>
    <!-- Estrellita izquierda + "de ti!" + corazón hueco -->
    <polygon points="{star_pts(-47, 1, 2.8, 1.1)}" fill="#141414"/>
    <text x="-8" y="8" text-anchor="middle" font-family="Kaushan Script" font-size="22.5" fill="#141414">de ti!</text>
    <g transform="translate(36,-6)">{heart_outline}</g>
  </g>

  <!-- Arcos finos dorados + Promoción 2026 -->
  <path d="M 52,223 Q 125,214 198,223" fill="none" stroke="url(#goldHoriz)" stroke-width="1.3" stroke-linecap="round"/>
  <text x="104" y="241" text-anchor="middle" font-family="Lobster Two" font-weight="bold" font-style="italic"
        font-size="19.5" fill="#FFFFFF" transform="rotate(-3 104 241)">Promoción</text>
  <text x="172" y="239" text-anchor="middle" font-family="Anton"
        font-size="19.5" letter-spacing="0.8" fill="#FFFFFF" transform="rotate(-2 172 239)">2026</text>
  <path d="M 56,248 Q 125,241 194,248" fill="none" stroke="url(#goldHoriz)" stroke-width="1.3" stroke-linecap="round"/>
</svg>"""
    w_cm, h_cm = finalize_pure_svg_and_png(
        svg,
        SVG_DIR / "graduacion-promocion-2026-sin-nombre-remera-negra.svg",
        PNG_DIR / "graduacion-promocion-2026-sin-nombre-25cm-300dpi.png",
        max_w_mm=250.0,
        max_h_mm=250.0,
    )
    print(f"  -> graduacion-promocion-2026-sin-nombre-25cm-300dpi.png: {w_cm:.2f} x {h_cm:.2f} cm")


# ---------------------------------------------------------------------------
# 8. Remera Fútbol "Mamá de Noah" (4 piezas para remera blanca)
# ---------------------------------------------------------------------------

def build_mama_de_noah() -> None:
    print("[8/8] Generando Remera Fútbol 'Mamá de Noah' (4 piezas)...")
    NAVY = "#0C2D83"

    # Corazón dibujado a mano en trazo #0C2D83 (fiel al estilo brush de la remera)
    hand_heart = (
        f'<path d="M 0,4 C -4,-6 -16,-5 -14,5 C -12,13 -2,20 0,24 '
        f'C 3,19 13,13 15,4 C 17,-5 4,-7 0,4 Z" '
        f'fill="none" stroke="{NAVY}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
    )

    # 8A. Pecho: "Mamá / de Noah" + subrayado brush + corazón (7.0 x 5.0 cm máx.)
    pecho_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="70mm" height="50mm" viewBox="0 0 140 100">
  <g fill="{NAVY}" text-anchor="middle">
    <text x="70" y="34" font-family="Kaushan Script" font-size="27" transform="rotate(-6 70 34)">Mamá</text>
    <text x="70" y="59" font-family="Kaushan Script" font-size="26" transform="rotate(-6 70 59)">de Noah</text>
  </g>
  <!-- Subrayado afilado curvo -->
  <path d="M 18,74 Q 72,62 122,61 Q 72,66 20,76 Z" fill="{NAVY}"/>
  <!-- Corazón brush abajo -->
  <g transform="translate(88,71) scale(0.78) rotate(-5)">{hand_heart}</g>
</svg>"""
    pw_cm, ph_cm = finalize_pure_svg_and_png(
        pecho_svg,
        SVG_DIR / "futbol-mama-de-noah-pecho.svg",
        PNG_DIR / "futbol-mama-de-noah-pecho-7x5cm-300dpi.png",
        max_w_mm=70.0,
        max_h_mm=50.0,
    )
    print(f"  -> futbol-mama-de-noah-pecho-7x5cm-300dpi.png: {pw_cm:.2f} x {ph_cm:.2f} cm")

    # 8B. Frase espalda: "SIEMPRE QUE / VOLTEES A VER, / ESTARÉ AHÍ / ALENTÁNDOTE" (22.0 x 22.0 cm máx.)
    espalda_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="220mm" height="220mm" viewBox="0 0 220 220">
  <g fill="{NAVY}" text-anchor="middle" font-family="Bangers" letter-spacing="1.2">
    <text x="110" y="38" font-size="33" transform="rotate(-5 110 38) skewX(-6)">SIEMPRE QUE</text>
    <text x="110" y="74" font-size="33" transform="rotate(-5 110 74) skewX(-6)">VOLTEES A VER,</text>
    <text x="110" y="110" font-size="33" transform="rotate(-5 110 110) skewX(-6)">ESTARÉ AHÍ</text>
    <text x="110" y="146" font-size="33" transform="rotate(-5 110 146) skewX(-6)">ALENTÁNDOTE</text>
  </g>
  <!-- Subrayado curvo afilado debajo -->
  <path d="M 32,167 Q 112,150 190,148 Q 114,155 34,171 Z" fill="{NAVY}"/>
  <!-- Corazón brush debajo -->
  <g transform="translate(106,175) scale(1.15) rotate(-5)">{hand_heart}</g>
</svg>"""
    ew_cm, eh_cm = finalize_pure_svg_and_png(
        espalda_svg,
        SVG_DIR / "futbol-mama-de-noah-espalda-frase.svg",
        PNG_DIR / "futbol-mama-de-noah-espalda-22cm-300dpi.png",
        max_w_mm=220.0,
        max_h_mm=220.0,
    )
    print(f"  -> futbol-mama-de-noah-espalda-22cm-300dpi.png: {ew_cm:.2f} x {eh_cm:.2f} cm")

    # 8C & 8D. Pelota + estelas Frente y Espalda espejada (15.0 cm de alto proporcional)
    src = Image.open(MASTERS_DIR / "futbol-pelota-estelas-hd.png").convert("RGB")
    up_w, up_h = src.width * 3, src.height * 3
    up = hd_matte.upscale_hd_clean(src, up_w, up_h, SCRATCH_DIR, "pelota")

    arr = np.asarray(up, dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    sat = arr.max(axis=2) - arr.min(axis=2)
    is_paper = (lum >= 242.0) & (sat <= 20.0)

    # Flood-fill desde los 4 bordes exteriores: deja 100% opacos todos los paneles blancos
    # interiores de la pelota y limpia el fondo exterior (las estelas ya están abiertas).
    bg_mask = hd_matte.flood_fill_seeds(is_paper, hd_matte.border_seeds(up_h, up_w, step=1))

    soft_paper = (lum >= 226.0) & (sat <= 26.0)
    bg_mask = hd_matte.expand_bg_into(bg_mask, soft_paper)

    matted = hd_matte.matte_from_white_bg(up, bg_mask, edge_radius_px=4)
    tight = hd_matte.finalize_dtf_rgba(matted, target_size=None, alpha_floor=24, alpha_ceil=234, tight_crop=True)

    target_h_px = cm_to_px(15.0)
    target_w_px = int(round(tight.width * (target_h_px / tight.height)))
    frente = hd_matte.finalize_dtf_rgba(
        tight,
        target_size=(target_w_px, target_h_px),
        alpha_floor=22,
        alpha_ceil=236,
        tight_crop=False,
    )
    espalda = frente.transpose(Image.Transpose.FLIP_LEFT_RIGHT)

    frente_p = PNG_DIR / "futbol-pelota-estelas-frente-15cm-300dpi.png"
    espalda_p = PNG_DIR / "futbol-pelota-estelas-espalda-15cm-300dpi.png"
    frente.save(frente_p, dpi=(DPI, DPI))
    espalda.save(espalda_p, dpi=(DPI, DPI))
    print(f"  -> {frente_p.name}: {frente.width}x{frente.height} px ({frente.width/PX_PER_CM:.2f} x {frente.height/PX_PER_CM:.2f} cm)")
    print(f"  -> {espalda_p.name}: {espalda.width}x{espalda.height} px ({espalda.width/PX_PER_CM:.2f} x {espalda.height/PX_PER_CM:.2f} cm)")


def build_foto_profe_mama_papa() -> Path:
    print("[9/9] Procesando Foto ¡Felicitaciones Profe! Mamá y Papá (fondo blanco original intacto, alto 25.0 cm)...")
    src = Image.open(PEDIDO_DIR / "referencias" / "ref-profe-foto-mama-papa.jpg").convert("RGB")
    target_h_px = cm_to_px(25.0)
    target_w_px = int(round(src.width * (target_h_px / src.height)))
    up = hd_matte.upscale_hd_clean(src, target_w_px, target_h_px, SCRATCH_DIR, "profe_foto")
    out_im = up.convert("RGBA")

    out_p = PNG_DIR / "profe-foto-felicitaciones-mama-papa-23.5x25cm-300dpi.png"
    out_im.save(out_p, dpi=(DPI, DPI))
    print(f"  -> {out_p.name}: {out_im.width}x{out_im.height} px ({out_im.width/PX_PER_CM:.2f} x {out_im.height/PX_PER_CM:.2f} cm)")

    # Previews sobre oscuro (#181A1D) y blanco (#FFFFFF)
    for bg_rgb, name in (((24, 26, 29), "prev_profe_foto_dark.png"), ((255, 255, 255), "prev_profe_foto_white.png")):
        prev = out_im.copy()
        prev.thumbnail((1100, 1100), Image.Resampling.LANCZOS)
        pad = 24
        bg = Image.new("RGBA", (prev.width + 2 * pad, prev.height + 2 * pad), (*bg_rgb, 255))
        bg.alpha_composite(prev, (pad, pad))
        bg.convert("RGB").save(SCRATCH_DIR / name)
    return out_p


# ---------------------------------------------------------------------------
# 10. Novedades 18h: Cami suelto, Mamá de Lautaro pecho, Maradona, Callejeros
# ---------------------------------------------------------------------------

def knockout_black_for_dark_shirt(rgb_im: Image.Image, black_thr: int = 22, ramp_top: int = 62, bottom_fade_frac: float = 0.0) -> Image.Image:
    """
    Convierte fondo negro puro #000000 en transparente con transición suave para DTF
    en remera negra, protegiendo el interior del sujeto mediante flood-fill exterior
    y eliminando también negro puro/casi puro en zonas periféricas de brillo.
    """
    arr = np.asarray(rgb_im.convert("RGB"), dtype=np.float32)
    h, w = arr.shape[:2]
    max_rgb = arr.max(axis=2)
    sat = max_rgb - arr.min(axis=2)

    is_black = max_rgb <= float(black_thr)
    ext_black = hd_matte.flood_fill_seeds(is_black, hd_matte.border_seeds(h, w, step=1))
    # Expandir hacia transición oscura neutra conectada al exterior
    soft_dark = (max_rgb <= float(ramp_top)) & (sat <= 24.0)
    ext_zone = hd_matte.expand_bg_into(ext_black, soft_dark)

    alpha = np.full((h, w), 255.0, dtype=np.float32)
    alpha[ext_black] = 0.0

    # Rampa suave en la zona de aura/transición conectada al exterior
    trans = ext_zone & (~ext_black)
    denom = max(float(ramp_top - black_thr), 1.0)
    alpha[trans] = np.clip((max_rgb[trans] - black_thr) / denom, 0.0, 1.0) * 255.0

    # También limpiar píxeles totalmente negros aislados en sombras externas muy oscuras
    deep_neutral = (max_rgb <= 14.0) & (sat <= 10.0)
    alpha[deep_neutral] = 0.0

    if bottom_fade_frac > 0.0:
        fade_h = max(1, int(round(h * bottom_fade_frac)))
        y_start = h - fade_h
        ramp_y = np.linspace(1.0, 0.0, fade_h, dtype=np.float32)[:, None]
        alpha[y_start:, :] *= ramp_y

    a_u8 = np.clip(np.rint(alpha), 0.0, 255.0).astype(np.uint8)
    out_rgb = np.clip(arr, 0.0, 255.0).astype(np.uint8)
    out_rgb[a_u8 == 0] = 0
    return Image.fromarray(np.dstack([out_rgb, a_u8]), mode="RGBA")


def save_dark_light_preview(im: Image.Image, bg_rgb: tuple[int, int, int], out_name: str) -> None:
    prev = im.copy()
    prev.thumbnail((1100, 1100), Image.Resampling.LANCZOS)
    pad = 24
    bg = Image.new("RGBA", (prev.width + 2 * pad, prev.height + 2 * pad), (*bg_rgb, 255))
    bg.alpha_composite(prev, (pad, pad))
    bg.convert("RGB").save(SCRATCH_DIR / out_name)


def build_nombre_cami_suelto() -> Path:
    print("[10/13] Generando nombre suelto 'Cami' blanco (12.0 cm ancho)...")
    raw_svg = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="180mm" height="90mm" viewBox="0 0 180 90">
  <text x="90" y="58" text-anchor="middle" font-family="Kaushan Script" font-size="34" fill="#FFFFFF">Cami</text>
</svg>"""
    svg_p = SVG_DIR / "nombre-cami-suelto-blanco.svg"
    png_p = PNG_DIR / "nombre-cami-suelto-blanco-12cm-300dpi.png"
    w_cm, h_cm = finalize_pure_svg_and_png(raw_svg, svg_p, png_p, exact_w_mm=120.0)
    print(f"  -> {png_p.name}: {w_cm:.2f} x {h_cm:.2f} cm")
    save_dark_light_preview(Image.open(png_p), (17, 17, 17), "prev_cami_suelto.png")
    return png_p


def build_mama_de_lautaro_pecho() -> Path:
    print("[11/13] Generando pecho 'Mamá de Lautaro' (7x5 cm max)...")
    NAVY = "#0C2D83"
    hand_heart = (
        f'<path d="M 0,4 C -4,-6 -16,-5 -14,5 C -12,13 -2,20 0,24 '
        f'C 3,19 13,13 15,4 C 17,-5 4,-7 0,4 Z" '
        f'fill="none" stroke="{NAVY}" stroke-width="3.2" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    pecho_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="180mm" height="120mm" viewBox="0 0 180 120">
  <g fill="{NAVY}" text-anchor="middle">
    <text x="90" y="42" font-family="Kaushan Script" font-size="27" transform="rotate(-6 90 42)">Mamá</text>
    <text x="90" y="68" font-family="Kaushan Script" font-size="25" transform="rotate(-6 90 68)">de Lautaro</text>
  </g>
  <path d="M 22,84 Q 92,70 156,69 Q 92,74 24,86 Z" fill="{NAVY}"/>
  <g transform="translate(108,80) scale(0.78) rotate(-5)">{hand_heart}</g>
</svg>"""
    svg_p = SVG_DIR / "futbol-mama-de-lautaro-pecho.svg"
    png_p = PNG_DIR / "futbol-mama-de-lautaro-pecho-7x5cm-300dpi.png"
    w_cm, h_cm = finalize_pure_svg_and_png(pecho_svg, svg_p, png_p, max_w_mm=70.0, max_h_mm=50.0)
    print(f"  -> {png_p.name}: {w_cm:.2f} x {h_cm:.2f} cm")
    save_dark_light_preview(Image.open(png_p), (255, 255, 255), "prev_lautaro_pecho.png")
    return png_p


def build_maradona_mi_d10s() -> Path:
    print("[12/13] Procesando Maradona 'MI D10S' (30x30 cm max, remera negra)...")
    src = Image.open(MASTERS_DIR / "maradona-mi-d10s-hd.png").convert("RGB")
    arr0 = np.asarray(src)
    non_black = arr0.max(axis=2) > 18
    ys, xs = np.where(non_black)
    pad = 16
    cropped = src.crop((max(0, int(xs.min()) - pad), max(0, int(ys.min()) - pad), min(src.width, int(xs.max()) + pad), min(src.height, int(ys.max()) + pad)))

    max_px = cm_to_px(30.0)
    scale = max_px / max(cropped.width, cropped.height)
    tw = int(round(cropped.width * scale))
    th = int(round(cropped.height * scale))
    up = hd_matte.upscale_hd_clean(cropped, tw, th, SCRATCH_DIR, "maradona")
    rgba = knockout_black_for_dark_shirt(up, black_thr=20, ramp_top=58, bottom_fade_frac=0.0)
    out_im = hd_matte.finalize_dtf_rgba(rgba, target_size=None, alpha_floor=16, alpha_ceil=240, tight_crop=True)
    # Reajustar a max 30.00 cm exacto tras tight_crop
    scale2 = max_px / max(out_im.width, out_im.height)
    if abs(scale2 - 1.0) > 0.003:
        out_im = hd_matte.finalize_dtf_rgba(
            out_im,
            target_size=(int(round(out_im.width * scale2)), int(round(out_im.height * scale2))),
            alpha_floor=16,
            alpha_ceil=240,
            tight_crop=False,
        )
    out_p = PNG_DIR / "maradona-mi-d10s-remera-negra-30cm-300dpi.png"
    out_im.save(out_p, dpi=(DPI, DPI))
    print(f"  -> {out_p.name}: {out_im.width}x{out_im.height} px ({out_im.width/PX_PER_CM:.2f} x {out_im.height/PX_PER_CM:.2f} cm)")
    save_dark_light_preview(out_im, (13, 13, 13), "prev_maradona_dark.png")
    return out_p


def build_callejeros_ella_cantaba() -> Path:
    print("[13/13] Generando 'Ella CANTABA PARA ENGAÑAR A SU Propio DOLOR...' (30x30 cm max, remera negra)...")
    # 1. Bloque tipográfico superior en SVG vectorial puro blanco #FFFFFF
    texto_svg = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="260mm" height="140mm" viewBox="0 0 260 140">
  <g fill="#FFFFFF">
    <!-- Fila 1: Ella CANTABA PARA -->
    <text x="16" y="42" font-family="Kaushan Script" font-size="28">Ella</text>
    <text x="76" y="42" font-family="Oswald" font-weight="300" font-size="31" letter-spacing="0.4">CANTABA</text>
    <text x="186" y="42" font-family="Oswald" font-weight="400" font-size="31" letter-spacing="0.3"
          transform="translate(186,0) scale(0.95,1.02) translate(-186,0)">PARA</text>

    <!-- Fila 2: ENGAÑAR + A / SU (aire cómodo debajo de CANTABA para la virgulilla de Ñ) -->
    <text x="19" y="77" font-family="Merriweather" font-weight="900" font-size="30"
          transform="translate(19,0) scale(1.13,1.0) translate(-19,0)">ENGAÑAR</text>
    <text x="220" y="66" text-anchor="middle" font-family="Merriweather" font-weight="900" font-size="14">A</text>
    <text x="220" y="82" text-anchor="middle" font-family="Merriweather" font-weight="900" font-size="14">SU</text>

    <!-- Fila 3: Propio DOLOR... -->
    <text x="20" y="102" font-family="Poppins" font-weight="300" font-size="19.5">Propio</text>
    <text x="90" y="120" font-family="Walter Turncoat" font-size="38" stroke="#FFFFFF" stroke-width="0.9"
          stroke-linejoin="round" letter-spacing="0.8">DOLOR...</text>
  </g>
</svg>"""
    txt_svg_p = SVG_DIR / "callejeros-ella-cantaba-texto.svg"
    txt_png_tmp = SCRATCH_DIR / "_tmp_callejeros_texto.png"
    finalize_pure_svg_and_png(texto_svg, txt_svg_p, txt_png_tmp, exact_w_mm=240.0)
    txt_im = Image.open(txt_png_tmp).convert("RGBA")
    txt_bb = txt_im.getbbox()
    if txt_bb:
        txt_im = txt_im.crop(txt_bb)

    # 2. Cantante con guitarra HD con knockout de negro puro
    singer_src = Image.open(MASTERS_DIR / "callejeros-cantante-hd.png").convert("RGB")
    s_arr = np.asarray(singer_src)
    s_non_black = s_arr.max(axis=2) > 18
    ys, xs = np.where(s_non_black)
    pad = 12
    singer_crop = singer_src.crop((max(0, int(xs.min()) - pad), max(0, int(ys.min()) - pad), min(singer_src.width, int(xs.max()) + pad), min(singer_src.height, int(ys.max()) + pad)))

    singer_w = int(round(txt_im.width * 0.88))
    singer_h = int(round(singer_crop.height * (singer_w / singer_crop.width)))
    singer_up = hd_matte.upscale_hd_clean(singer_crop, singer_w, singer_h, SCRATCH_DIR, "callejeros_singer")
    singer_rgba = knockout_black_for_dark_shirt(singer_up, black_thr=20, ramp_top=60, bottom_fade_frac=0.06)
    singer_clean = hd_matte.finalize_dtf_rgba(singer_rgba, target_size=None, alpha_floor=16, alpha_ceil=240, tight_crop=True)

    # 3. Componer texto arriba + cantante abajo
    gap_px = int(round(txt_im.height * 0.08))
    comp_w = max(txt_im.width, singer_clean.width)
    comp_h = txt_im.height + gap_px + singer_clean.height
    comp = Image.new("RGBA", (comp_w, comp_h), (0, 0, 0, 0))
    comp.alpha_composite(txt_im, ((comp_w - txt_im.width) // 2, 0))
    comp.alpha_composite(singer_clean, ((comp_w - singer_clean.width) // 2, txt_im.height + gap_px))

    max_px = cm_to_px(30.0)
    scale = max_px / max(comp.width, comp.height)
    tw = int(round(comp.width * scale))
    th = int(round(comp.height * scale))
    out_im = hd_matte.finalize_dtf_rgba(comp, target_size=(tw, th), alpha_floor=16, alpha_ceil=240, tight_crop=True)
    out_p = PNG_DIR / "callejeros-ella-cantaba-remera-negra-30cm-300dpi.png"
    out_im.save(out_p, dpi=(DPI, DPI))
    txt_png_tmp.unlink(missing_ok=True)
    print(f"  -> {out_p.name}: {out_im.width}x{out_im.height} px ({out_im.width/PX_PER_CM:.2f} x {out_im.height/PX_PER_CM:.2f} cm)")
    save_dark_light_preview(out_im, (13, 13, 13), "prev_callejeros_dark.png")
    return out_p


def main() -> None:
    if "--only-profe-foto" in sys.argv:
        build_foto_profe_mama_papa()
        return
    if "--only-grad-sin-nombre" in sys.argv:
        build_graduacion_sin_nombre()
        return
    if "--only-callejeros" in sys.argv:
        build_callejeros_ella_cantaba()
        return
    if "--only-nuevos-18h" in sys.argv:
        build_nombre_cami_suelto()
        build_mama_de_lautaro_pecho()
        build_maradona_mi_d10s()
        build_callejeros_ella_cantaba()
        return
    build_iveco_pixelada()
    build_prevencion_and_el_sitio()
    build_mateo_construcciones()
    build_body_ho_ho_ho()
    build_body_names()
    build_graduacion_cami()
    build_graduacion_sin_nombre()
    build_graduacion_promocion_sin_nombre()
    build_mama_de_noah()
    build_foto_profe_mama_papa()
    build_nombre_cami_suelto()
    build_mama_de_lautaro_pecho()
    build_maradona_mi_d10s()
    build_callejeros_ella_cantaba()
    print("\nOK: Todas las piezas individuales generadas en", PNG_DIR)


if __name__ == "__main__":
    main()
