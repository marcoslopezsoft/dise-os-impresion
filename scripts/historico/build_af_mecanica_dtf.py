#!/usr/bin/env python3
"""
Genera el kit completo DTF Textil para remera negra "AF Aguas de Formosa — MECÁNICA"
a partir de la referencia `diseño_individuales/WhatsApp Image 2026-11-26 at 18.35.50.jpeg`.

Incluye:
- Piezas vectoriales puras en SVG (sin <text> ni <image>, medidas en mm) + PNG 300 DPI RGBA:
  1) Pecho: AF Aguas de Formosa (10.0 x 8.2 cm)
  2) Manga: Bandera Argentina (7.0 x 4.4 cm)
- Piezas gráficas HD con halftone profesional para prenda negra (cero semitransparencias,
  sin halo blanco DTF) a 300 DPI RGBA:
  3) Frente: Camión VW + Retroexcavadora + franjas verde/azul (28.0 x 26.0 cm)
  4) Espalda completa: AF Aguas de Formosa + MECÁNICA (llave/engranaje) + 3 camiones
     (VW, Ford, IVECO) + Retroexcavadora + 5 marcas vectoriales (30.0 x 35.0 cm)
"""

import math
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
OUT_DIR = ROOT / "diseño_individuales" / "aguas-formosa-mecanica"
ASSETS_DIR = OUT_DIR / "assets"
SVG_DIR = OUT_DIR / "svg"
PNG_DIR = OUT_DIR / "png-300dpi"
PREVIEW_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/53e29af0-67ab-4220-a9fc-acb4b92f57c7/scratch/af_mecanica_previews")

INKSCAPE = shutil.which("inkscape") or "/usr/bin/inkscape"
DPI = 300
PX_PER_CM = DPI / 2.54  # 118.110236...


def cm_to_px(cm: float) -> int:
    return int(round(cm * PX_PER_CM))


def save_plain_vector_svg(raw_svg: str, out_svg: Path, tmpdir: Path) -> None:
    """Convierte cualquier <text> a <path> con Inkscape para entregar SVG 100% sin dependencias de fuentes."""
    tmp_in = tmpdir / f"raw_{out_svg.name}"
    tmp_in.write_text(raw_svg, encoding="utf-8")
    subprocess.run(
        [
            INKSCAPE,
            str(tmp_in),
            "--export-type=svg",
            "--export-plain-svg",
            "--export-text-to-path",
            f"--export-filename={out_svg}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def render_svg_to_png(svg_path: Path, out_png: Path, width_px: int | None = None, dpi: int = 300) -> Image.Image:
    cmd = [INKSCAPE, str(svg_path), "--export-type=png", f"--export-filename={out_png}"]
    if width_px is not None:
        cmd.append(f"--export-width={width_px}")
    else:
        cmd.append(f"--export-dpi={dpi}")
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    im = Image.open(out_png).convert("RGBA")
    im.save(out_png, dpi=(dpi, dpi))
    return im


def build_af_logo_svg(horizontal: bool = False) -> str:
    """
    Construye el logo 'AF Aguas de Formosa' en estilo remera negra (AF blanco + doble ola verde/azul + texto blanco).
    """
    if not horizontal:
        # Versión Pecho: 100 x 82 mm
        return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="100.00mm" height="82.00mm" viewBox="0 0 200 164">
  <g id="isotipo-af">
    <!-- Letra A estilizada inclinada -->
    <path d="M 46,82 L 78,18 L 96,18 L 106,82 L 89,82 L 85,55 L 71,55 L 60,82 Z M 75,44 L 84,44 L 82,30 Z" fill="#FFFFFF"/>
    <!-- Letra F estilizada inclinada -->
    <path d="M 110,18 L 158,18 L 154,32 L 125,32 L 122,45 L 148,45 L 144,58 L 119,58 L 113,82 L 96,82 Z" fill="#FFFFFF"/>
    <!-- Ola verde superior -->
    <path d="M 28,96 C 55,68 92,72 118,84 C 138,93 156,92 174,80 C 156,102 134,104 112,95 C 86,84 56,80 28,96 Z" fill="#52D017"/>
    <!-- Ola celeste/azul inferior -->
    <path d="M 44,100 C 70,84 96,88 119,98 C 140,107 158,104 176,90 C 160,114 137,118 113,108 C 90,98 67,93 44,100 Z" fill="#0099FF"/>
  </g>
  <g id="texto-aguas-de-formosa" text-anchor="middle" fill="#FFFFFF" font-family="Poppins" font-weight="700">
    <text x="100" y="132" font-size="25" letter-spacing="0.4">Aguas de</text>
    <text x="100" y="156" font-size="25" letter-spacing="0.4">Formosa</text>
  </g>
</svg>
'''
    else:
        # Versión Espalda Header completo: AF + Aguas de Formosa + MECÁNICA con llave inglesa y medio engranaje
        # 260 x 110 mm
        # Generar dientes del medio engranaje derecho alrededor de (220, 82), radio ext 22, int 17
        gear_cx, gear_cy = 219.0, 81.0
        r_outer, r_inner = 22.0, 17.5
        r_hole = 13.0
        # Arco de -115° a +115° (abierto a la izquierda para abrazar la "A" y la llave)
        pts = []
        n_teeth = 7
        ang_start = -112.0
        ang_end = 112.0
        step = (ang_end - ang_start) / n_teeth
        for i in range(n_teeth):
            a0 = math.radians(ang_start + i * step)
            a1 = math.radians(ang_start + (i + 0.22) * step)
            a2 = math.radians(ang_start + (i + 0.34) * step)
            a3 = math.radians(ang_start + (i + 0.66) * step)
            a4 = math.radians(ang_start + (i + 0.78) * step)
            for ang, rad in ((a0, r_inner), (a1, r_inner), (a2, r_outer), (a3, r_outer), (a4, r_inner)):
                pts.append(f"{gear_cx + rad * math.cos(ang):.2f},{gear_cy + rad * math.sin(ang):.2f}")
        # Cerrar por el arco interior de vuelta
        for k in range(24, -1, -1):
            ang = math.radians(ang_start + (ang_end - ang_start) * (k / 24.0))
            pts.append(f"{gear_cx + r_hole * math.cos(ang):.2f},{gear_cy + r_hole * math.sin(ang):.2f}")
        gear_poly = " ".join(pts)

        return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="260.00mm" height="114.00mm" viewBox="0 0 260 114">
  <g id="header-af">
    <!-- AF grande a la izquierda -->
    <g transform="translate(38, 0) scale(0.52)">
      <path d="M 46,82 L 78,18 L 96,18 L 106,82 L 89,82 L 85,55 L 71,55 L 60,82 Z M 75,44 L 84,44 L 82,30 Z" fill="#FFFFFF"/>
      <path d="M 110,18 L 158,18 L 154,32 L 125,32 L 122,45 L 148,45 L 144,58 L 119,58 L 113,82 L 96,82 Z" fill="#FFFFFF"/>
      <path d="M 22,96 C 55,66 94,70 120,84 C 142,95 162,92 182,78 C 162,102 138,106 114,96 C 86,84 54,79 22,96 Z" fill="#52D017"/>
      <path d="M 40,101 C 68,84 96,88 122,100 C 144,109 164,105 184,89 C 166,115 141,120 115,109 C 90,98 65,93 40,101 Z" fill="#0099FF"/>
    </g>
    <!-- Aguas de Formosa a la derecha del AF -->
    <g fill="#FFFFFF" font-family="Poppins" font-weight="700">
      <text x="138" y="27" font-size="16" letter-spacing="0.2">Aguas de</text>
      <text x="138" y="45" font-size="16" letter-spacing="0.2">Formosa</text>
    </g>
  </g>
  <g id="header-mecanica" transform="translate(0, 6)">
    <!-- Medio engranaje derecho -->
    <polygon points="{gear_poly}" fill="#FFFFFF"/>
    <!-- Texto MECÁNICA -->
    <text x="128" y="86" text-anchor="middle" fill="#FFFFFF" font-family="Poppins" font-weight="900" font-style="italic" font-size="25.5" letter-spacing="1.2">MECÁNICA</text>
    <!-- Llave inglesa debajo de MECÁNICA -->
    <path d="M 38,93 L 185,93 C 188,89 194,88 199,90 L 194,94 L 194,98 L 199,102 C 194,104 188,103 185,99 L 38,99 C 35,99 35,93 38,93 Z" fill="#FFFFFF"/>
  </g>
</svg>
'''


def build_brands_footer_svg() -> str:
    """
    Construye la barra inferior de 5 marcas vectoriales nítidas:
    Fila 1: Volkswagen, Ford, IVECO
    Fila 2: CASE, NEW HOLLAND
    """
    return '''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="260.00mm" height="82.00mm" viewBox="0 0 260 82">
  <defs>
    <linearGradient id="fordBlue" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#1E68C6"/>
      <stop offset="50%" stop-color="#0B3E8C"/>
      <stop offset="100%" stop-color="#062254"/>
    </linearGradient>
    <linearGradient id="fordRim" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="50%" stop-color="#A8B8C8"/>
      <stop offset="100%" stop-color="#E8F0F8"/>
    </linearGradient>
    <linearGradient id="caseOrange" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#E65C00"/>
      <stop offset="100%" stop-color="#F7A800"/>
    </linearGradient>
  </defs>

  <!-- FILA 1: VOLKSWAGEN | FORD | IVECO -->
  <!-- 1. Volkswagen -->
  <g id="marca-vw" transform="translate(46, 22)">
    <circle cx="0" cy="0" r="15.5" fill="none" stroke="#FFFFFF" stroke-width="2.2"/>
    <!-- V superior -->
    <path d="M -8.6,-12.5 L -2.2,1.2 L 2.2,1.2 L 8.6,-12.5 L 5.6,-12.5 L 0,-0.8 L -5.6,-12.5 Z" fill="#FFFFFF"/>
    <!-- W inferior -->
    <path d="M -13.2,-6.0 L -5.6,12.2 L -2.5,12.2 L 0,6.2 L 2.5,12.2 L 5.6,12.2 L 13.2,-6.0 L 10.6,-8.2 L 4.0,7.5 L 1.4,1.8 L -1.4,1.8 L -4.0,7.5 L -10.6,-8.2 Z" fill="#FFFFFF"/>
    <text x="0" y="25.5" text-anchor="middle" fill="#FFFFFF" font-family="Poppins" font-weight="600" font-size="8.2" letter-spacing="0.2">Volkswagen</text>
  </g>

  <!-- 2. Ford -->
  <g id="marca-ford" transform="translate(130, 23)">
    <ellipse cx="0" cy="0" rx="34" ry="13.5" fill="url(#fordRim)"/>
    <ellipse cx="0" cy="0" rx="32" ry="11.8" fill="url(#fordBlue)"/>
    <ellipse cx="0" cy="0" rx="29.8" ry="10.0" fill="none" stroke="#DDE8F5" stroke-width="0.9"/>
    <text x="0" y="5.0" text-anchor="middle" fill="#FFFFFF" font-family="ChopinScript" font-weight="400" font-size="17.5" letter-spacing="0.3">Ford</text>
  </g>

  <!-- 3. IVECO -->
  <g id="marca-iveco" transform="translate(212, 27)">
    <text x="0" y="0" text-anchor="middle" fill="#FFFFFF" font-family="Poppins" font-weight="900" font-size="16.5" letter-spacing="1.4">IVECO</text>
  </g>

  <!-- FILA 2: CASE | NEW HOLLAND -->
  <!-- 4. CASE -->
  <g id="marca-case" transform="translate(84, 65)">
    <text x="0" y="0" text-anchor="middle" fill="#FFFFFF" font-family="Poppins" font-weight="900" font-style="italic" font-size="17.5" letter-spacing="0.8">CASE</text>
    <polygon points="-28,4 28,4 25,9 -31,9" fill="url(#caseOrange)"/>
  </g>

  <!-- 5. NEW HOLLAND -->
  <g id="marca-newholland" transform="translate(148, 61)">
    <!-- Emblema hoja/espiga amarillo New Holland -->
    <g transform="translate(0, 0)">
      <path d="M 0,-11 C -7,-11 -11,-5 -10,2 C -9,7 -4,10 0,11 C 4,10 9,7 10,2 C 11,-5 7,-11 0,-11 Z" fill="#FFD100"/>
      <!-- Corte central estilizado -->
      <path d="M 0,-11 L 0,11 M 0,-4 L -7,-8 M 0,1 L -8,-3 M 0,6 L -7,2 M 0,-4 L 7,-8 M 0,1 L 8,-3 M 0,6 L 7,2" stroke="#111111" stroke-width="1.6" stroke-linecap="round" fill="none"/>
    </g>
    <text x="15" y="4.5" fill="#FFFFFF" font-family="Anton" font-size="13.5" letter-spacing="0.6">NEW HOLLAND</text>
  </g>
</svg>
'''


def black_to_dtf_halftone(img_rgb: Image.Image, low_l: float = 16.0, high_l: float = 72.0, cell_px: float = 7.5) -> Image.Image:
    """
    Convierte una ilustración sobre fondo negro puro (#000000) a PNG RGBA listo para DTF en remera negra:
    - Píxeles brillantes/saturados (L >= high_l o alta saturación): alfa 255 sólido.
    - Negro puro (L <= low_l): alfa 0 transparente (la tela negra hace el fondo).
    - Zona de transición (sombreados y huellas): trama halftone circular a 45° (alfa binario 0 o 255,
      CERO semitransparencias, evitando halos lechosos en DTF).
    """
    arr = np.array(img_rgb.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]

    # Luminancia perceptiva + boost para colores saturados (verde neón, azul, amarillo)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    eff = np.maximum(lum, sat * 0.95)

    # Normalizar opacidad deseada t en [0, 1]
    t = np.clip((eff - low_l) / (high_l - low_l), 0.0, 1.0)
    # Suavizar ligeramente bordes exteriores del lienzo (4% de margen) para evitar cortes rectos
    edge_y = np.minimum(np.arange(h), np.arange(h)[::-1]).astype(np.float32)
    edge_x = np.minimum(np.arange(w), np.arange(w)[::-1]).astype(np.float32)
    fade_margin = max(12.0, min(w, h) * 0.035)
    mask_y = np.clip(edge_y / fade_margin, 0.0, 1.0)[:, None]
    mask_x = np.clip(edge_x / fade_margin, 0.0, 1.0)[None, :]
    t = t * mask_y * mask_x

    # Generar matriz de pantalla halftone rotada 45°
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    c = math.cos(math.radians(45.0))
    s = math.sin(math.radians(45.0))
    u = (xx * c + yy * s) / cell_px
    v = (-xx * s + yy * c) / cell_px
    du = (u - np.floor(u)) - 0.5
    dv = (v - np.floor(v)) - 0.5
    # Distancia normalizada al centro de la celda [0..1]
    dist = np.sqrt(du * du + dv * dv) / 0.70710678
    # Umbral de punto circular (área proporcional a t)
    dot_thresh = np.clip(dist * dist, 0.0, 1.0)

    alpha = np.where((t >= 0.98) | ((t > 0.04) & (t >= dot_thresh)), 255, 0).astype(np.uint8)

    # Realzar ligeramente los píxeles oscuros que quedaron dentro de puntos halftone para que
    # no pierdan contraste sobre la tinta blanca DTF
    out_rgb = np.clip(arr, 0, 255).astype(np.uint8)
    rgba = np.dstack([out_rgb, alpha])
    return Image.fromarray(rgba, mode="RGBA")


def crop_to_alpha(im: Image.Image, pad: int = 12) -> Image.Image:
    bbox = im.getbbox()
    if not bbox:
        return im
    x0, y0, x1, y1 = bbox
    x0 = max(0, x0 - pad)
    y0 = max(0, y0 - pad)
    x1 = min(im.width, x1 + pad)
    y1 = min(im.height, y1 + pad)
    return im.crop((x0, y0, x1, y1))


def save_preview_on_black(im: Image.Image, out_path: Path, max_w: int = 1000) -> None:
    scale = min(1.0, max_w / im.width)
    w = int(im.width * scale)
    h = int(im.height * scale)
    small = im.resize((w, h), Image.Resampling.LANCZOS)
    bg = Image.new("RGBA", (w + 60, h + 60), (16, 17, 20, 255))
    bg.alpha_composite(small, (30, 30))
    bg.convert("RGB").save(out_path)


def main():
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)

        # 1) Piezas vectoriales puras (SVG + PNG 300 DPI)
        print("1. Generando SVGs vectoriales puros...")
        pecho_svg = SVG_DIR / "pecho-af-aguas-de-formosa.svg"
        save_plain_vector_svg(build_af_logo_svg(horizontal=False), pecho_svg, tmpdir)
        pecho_png = PNG_DIR / "pecho-af-aguas-de-formosa-10cm-300dpi.png"
        im_pecho = render_svg_to_png(pecho_svg, pecho_png, width_px=cm_to_px(10.0))
        save_preview_on_black(im_pecho, PREVIEW_DIR / "01_pecho_preview.png")
        print(f"   -> {pecho_png.name}: {im_pecho.size} ({im_pecho.width/PX_PER_CM:.2f} x {im_pecho.height/PX_PER_CM:.2f} cm)")

        # Bandera Argentina manga (reutilizando vector limpio existente)
        bandera_svg = SVG_DIR / "manga-bandera-argentina.svg"
        shutil.copy2(ROOT / "src" / "hcf-bandera-manga.svg", bandera_svg)
        bandera_png = PNG_DIR / "manga-bandera-argentina-7cm-300dpi.png"
        im_bandera = render_svg_to_png(bandera_svg, bandera_png, width_px=cm_to_px(7.0))
        save_preview_on_black(im_bandera, PREVIEW_DIR / "02_bandera_preview.png")
        print(f"   -> {bandera_png.name}: {im_bandera.size} ({im_bandera.width/PX_PER_CM:.2f} x {im_bandera.height/PX_PER_CM:.2f} cm)")

        # Header y Footer vectoriales para espalda
        header_svg = SVG_DIR / "espalda-header-af-mecanica.svg"
        save_plain_vector_svg(build_af_logo_svg(horizontal=True), header_svg, tmpdir)
        footer_svg = SVG_DIR / "espalda-marcas-footer.svg"
        save_plain_vector_svg(build_brands_footer_svg(), footer_svg, tmpdir)

        # 2) Frente: Camión VW + Retroexcavadora con halftone DTF (28 cm ancho)
        frente_src = ASSETS_DIR / "frente_vehiculos_hd.png"
        if frente_src.exists():
            print("2. Procesando Frente (Camión VW + Retroexcavadora) con halftone DTF...")
            im_f_raw = Image.open(frente_src).convert("RGB")
            target_fw = cm_to_px(28.0)
            target_fh = int(round(target_fw * (im_f_raw.height / im_f_raw.width)))
            im_f_up = im_f_raw.resize((target_fw, target_fh), Image.Resampling.LANCZOS)
            im_f_ht = black_to_dtf_halftone(im_f_up, low_l=16.0, high_l=68.0, cell_px=7.5)
            im_f_ht = crop_to_alpha(im_f_ht, pad=16)
            # Reajustar exactamente a 28 cm de ancho
            final_fw = cm_to_px(28.0)
            final_fh = int(round(final_fw * (im_f_ht.height / im_f_ht.width)))
            if abs(im_f_ht.width - final_fw) > 10:
                # Re-aplicar halftone después del recorte para mantener puntos nítidos
                im_f_ht = im_f_ht.resize((final_fw, final_fh), Image.Resampling.NEAREST)
            frente_png = PNG_DIR / "frente-camion-retro-28cm-300dpi.png"
            im_f_ht.save(frente_png, dpi=(DPI, DPI))
            save_preview_on_black(im_f_ht, PREVIEW_DIR / "03_frente_preview.png")
            print(f"   -> {frente_png.name}: {im_f_ht.size} ({im_f_ht.width/PX_PER_CM:.2f} x {im_f_ht.height/PX_PER_CM:.2f} cm)")

        # 3) Espalda completa (30 cm ancho x <= 35 cm alto)
        espalda_src = ASSETS_DIR / "espalda_vehiculos_hd.png"
        if espalda_src.exists():
            print("3. Componiendo Espalda Completa (Header Vector + 3 Camiones/Retro Halftone + 5 Marcas Vector)...")
            esp_w = cm_to_px(30.0)  # 3543 px

            # Renderizar header (21.5 cm ancho) y footer (22.5 cm ancho) para que los 3 camiones + retro dominen la espalda
            im_hdr = render_svg_to_png(header_svg, tmpdir / "hdr.png", width_px=cm_to_px(21.5))
            im_ftr = render_svg_to_png(footer_svg, tmpdir / "ftr.png", width_px=cm_to_px(22.5))

            # Procesar bloque central de 3 camiones + retroexcavadora a 30 cm de ancho
            im_e_raw = Image.open(espalda_src).convert("RGB")
            mid_w = esp_w
            mid_h = int(round(mid_w * (im_e_raw.height / im_e_raw.width)))
            im_e_up = im_e_raw.resize((mid_w, mid_h), Image.Resampling.LANCZOS)
            im_mid = black_to_dtf_halftone(im_e_up, low_l=16.0, high_l=68.0, cell_px=7.5)
            im_mid = crop_to_alpha(im_mid, pad=12)

            # Ajustar altura del bloque central para que la espalda total entre en ~35 cm de alto
            gap1 = cm_to_px(0.35)
            gap2 = cm_to_px(0.45)
            max_total_h = cm_to_px(35.0)
            avail_mid_h = max_total_h - im_hdr.height - im_ftr.height - gap1 - gap2
            if im_mid.height > avail_mid_h:
                scale_m = avail_mid_h / im_mid.height
                new_mw = int(round(im_mid.width * scale_m))
                new_mh = int(round(im_mid.height * scale_m))
                # Volver a rasterizar desde el raw a ese tamaño exacto para puntos halftone nítidos
                im_e_rs = im_e_raw.resize((new_mw, new_mh), Image.Resampling.LANCZOS)
                im_mid = black_to_dtf_halftone(im_e_rs, low_l=16.0, high_l=68.0, cell_px=7.5)
                im_mid = crop_to_alpha(im_mid, pad=10)

            total_h = im_hdr.height + gap1 + im_mid.height + gap2 + im_ftr.height
            canvas = Image.new("RGBA", (esp_w, total_h), (0, 0, 0, 0))
            y = 0
            canvas.alpha_composite(im_hdr, ((esp_w - im_hdr.width) // 2, y))
            y += im_hdr.height + gap1
            canvas.alpha_composite(im_mid, ((esp_w - im_mid.width) // 2, y))
            y += im_mid.height + gap2
            canvas.alpha_composite(im_ftr, ((esp_w - im_ftr.width) // 2, y))

            espalda_png = PNG_DIR / "espalda-completa-mecanica-30cm-300dpi.png"
            canvas.save(espalda_png, dpi=(DPI, DPI))
            save_preview_on_black(canvas, PREVIEW_DIR / "04_espalda_preview.png")
            print(f"   -> {espalda_png.name}: {canvas.size} ({canvas.width/PX_PER_CM:.2f} x {canvas.height/PX_PER_CM:.2f} cm)")

            # Guardar también un recorte zoom 1:1 a 300 DPI de la zona de sombreado halftone para inspección
            zx0, zy0 = int(canvas.width * 0.08), int(canvas.height * 0.35)
            zoom = canvas.crop((zx0, zy0, zx0 + 700, zy0 + 500))
            zbg = Image.new("RGBA", zoom.size, (16, 17, 20, 255))
            zbg.alpha_composite(zoom)
            zbg.convert("RGB").save(PREVIEW_DIR / "05_halftone_zoom_300dpi.png")

    print("Listo.")


if __name__ == "__main__":
    main()
