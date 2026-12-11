#!/usr/bin/env python3
"""
Genera el kit completo DTF Textil para remera negra "Vialidad Nacional — NEW HOLLAND B95B"
a partir de la referencia `diseño_individuales/WhatsApp Image 2026-11-26 at 18.54.50.jpeg`.

Incluye:
- SVGs vectoriales puros (todo a curvas, sin <text> ni <image>, medidas en mm) + PNG 300 DPI RGBA:
  1) Pecho: Vialidad Nacional (10.0 x 9.6 cm)
  2) Manga: Bandera Argentina (7.0 x 4.4 cm)
  3) Header y Footer vectoriales de espalda (Vialidad Nacional + NEW HOLLAND B95B + huellas vectoriales)
- Espalda completa (30.0 x 35.0 cm @ 300 DPI RGBA):
  Combina Header vectorial + Retroexcavadora New Holland B95B HD con halftone 45° para prenda negra + Footer vectorial.
"""

import math
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
OUT_DIR = ROOT / "diseño_individuales" / "vialidad-nacional-b95b"
ASSETS_DIR = OUT_DIR / "assets"
SVG_DIR = OUT_DIR / "svg"
PNG_DIR = OUT_DIR / "png-300dpi"
PREVIEW_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/53e29af0-67ab-4220-a9fc-acb4b92f57c7/scratch/vialidad_b95b_previews")

INKSCAPE = shutil.which("inkscape") or "/usr/bin/inkscape"
DPI = 300
PX_PER_CM = DPI / 2.54


def cm_to_px(cm: float) -> int:
    return int(round(cm * PX_PER_CM))


def save_plain_vector_svg(raw_svg: str, out_svg: Path, tmpdir: Path) -> None:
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


def build_vialidad_logo_svg(width_mm: float = 100.0) -> str:
    """Logo vectorial 'Vialidad Nacional' (2 barras celestes inclinadas + texto blanco italic + arco celeste)."""
    height_mm = round(width_mm * (172.0 / 180.0), 2)
    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{width_mm:.2f}mm" height="{height_mm:.2f}mm" viewBox="0 0 180 172">
  <g id="isotipo-barras">
    <!-- Dos franjas paralelas celestes inclinadas (ruta) -->
    <polygon points="68,14 91,14 78,66 55,66" fill="#29B6F6"/>
    <polygon points="101,14 124,14 111,66 88,66" fill="#29B6F6"/>
  </g>
  <g id="texto-vialidad-nacional" text-anchor="middle" fill="#FFFFFF" font-family="Poppins" font-weight="800" font-style="italic">
    <text x="90" y="106" font-size="35" letter-spacing="-0.6">Vialidad</text>
    <text x="89" y="139" font-size="33" letter-spacing="-0.5">Nacional</text>
  </g>
  <g id="swoosh-celeste">
    <path d="M 18,162 C 58,148 112,146 164,151 C 115,153 62,158 18,166 Z" fill="#29B6F6"/>
  </g>
</svg>
'''


def build_newholland_footer_svg() -> str:
    """
    Footer vectorial de espalda:
    - Cartel amarillo redondeado inclinado con emblema + NEW HOLLAND en negro
    - B95B blanco italic flanqueado por destellos celestes
    - Arco celeste + barrido curvo de huellas de neumático gris metalizado
    """
    # Generar bloques curvos de huella de neumático (3 filas paralelas siguiendo una curva ascendente hacia la derecha)
    tread_paths = []
    n_cols = 13
    for row_idx, (r_off, h_block) in enumerate([(0.0, 5.2), (7.4, 5.0), (14.4, 4.6)]):
        for col in range(n_cols):
            t0 = col / n_cols
            t1 = (col + 0.72) / n_cols
            # Curva cuadrática de (52, 118) a (244, 62) con punto de control (175, 118)
            def bez(t):
                x = (1 - t) ** 2 * 48.0 + 2 * (1 - t) * t * 176.0 + t ** 2 * 246.0
                y = (1 - t) ** 2 * 118.0 + 2 * (1 - t) * t * 116.0 + t ** 2 * 56.0
                return x, y

            def tangent(t):
                dx = 2 * (1 - t) * (176.0 - 48.0) + 2 * t * (246.0 - 176.0)
                dy = 2 * (1 - t) * (116.0 - 118.0) + 2 * t * (56.0 - 116.0)
                ln = math.hypot(dx, dy) or 1.0
                return dx / ln, dy / ln

            x0, y0 = bez(t0)
            x1, y1 = bez(t1)
            tx0, ty0 = tangent(t0)
            tx1, ty1 = tangent(t1)
            # Normal hacia abajo-derecha
            nx0, ny0 = -ty0, tx0
            nx1, ny1 = -ty1, tx1

            # Desplazar según la fila + ligero escalonamiento
            stagger = 0.018 * row_idx
            x0, y0 = bez(min(0.99, t0 + stagger))
            x1, y1 = bez(min(1.0, t1 + stagger))

            p1 = (x0 + nx0 * r_off, y0 + ny0 * r_off)
            p2 = (x1 + nx1 * r_off, y1 + ny1 * r_off)
            p3 = (x1 + nx1 * (r_off + h_block), y1 + ny1 * (r_off + h_block))
            p4 = (x0 + nx0 * (r_off + h_block), y0 + ny0 * (r_off + h_block))

            # Brillo aumenta hacia la derecha (simula metalizado/fade sobre remera negra sin usar semitransparencia)
            shade = int(72 + 130 * (t0 ** 0.75))
            if t0 < 0.08:
                continue
            hex_c = f"#{shade:02X}{shade + 4:02X}{min(255, shade + 10):02X}"
            pts = f"{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} {p3[0]:.1f},{p3[1]:.1f} {p4[0]:.1f},{p4[1]:.1f}"
            tread_paths.append(f'    <polygon points="{pts}" fill="{hex_c}"/>')

    treads_svg = "\n".join(tread_paths)

    return f'''<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="260.00mm" height="145.00mm" viewBox="0 0 260 145">
  <g id="banner-new-holland">
    <!-- Placa amarilla redondeada e inclinada -->
    <g transform="translate(130, 26) skewX(-11)">
      <rect x="-102" y="-20" width="204" height="40" rx="9" ry="9" fill="#FFC400"/>
    </g>
    <!-- Emblema hoja/espiga New Holland en negro -->
    <g transform="translate(53, 26)">
      <path d="M 0,-13.5 C -8.5,-13.5 -13,-6.5 -11.5,2.5 C -10.5,8.5 -5,12.5 0,13.5 C 5,12.5 10.5,8.5 11.5,2.5 C 13,-6.5 8.5,-13.5 0,-13.5 Z" fill="#111111"/>
      <path d="M 0,-13.5 L 0,13.5 M 0,-4.5 L -8.5,-9.5 M 0,1.5 L -9.5,-3.5 M 0,7.5 L -8.2,2.5 M 0,-4.5 L 8.5,-9.5 M 0,1.5 L 9.5,-3.5 M 0,7.5 L 8.2,2.5" stroke="#FFC400" stroke-width="2.1" stroke-linecap="round" fill="none"/>
    </g>
    <!-- Texto NEW HOLLAND negro bold italic -->
    <text x="143" y="34" text-anchor="middle" fill="#111111" font-family="Poppins" font-weight="900" font-style="italic" font-size="21.5" letter-spacing="0.3">NEW HOLLAND</text>
  </g>

  <g id="modelo-b95b">
    <!-- Destello celeste izquierdo -->
    <path d="M 28,74 C 48,66 64,63 77,62 L 75,69 C 60,69 44,72 28,74 Z" fill="#29B6F6"/>
    <!-- Texto B95B blanco bold italic -->
    <text x="129" y="75" text-anchor="middle" fill="#FFFFFF" font-family="Poppins" font-weight="900" font-style="italic" font-size="28" letter-spacing="1.8">B95B</text>
    <!-- Destello celeste derecho -->
    <path d="M 183,62 C 198,62 214,61 230,57 C 216,64 198,68 181,69 Z" fill="#29B6F6"/>
  </g>

  <g id="arco-y-huellas">
    <!-- Arco celeste curvo de velocidad -->
    <path d="M 42,115 C 122,102 198,84 248,43 C 206,92 128,110 42,117 Z" fill="#29B6F6"/>
    <!-- Bloques de huella de neumático curvos -->
{treads_svg}
  </g>
</svg>
'''


def black_to_dtf_halftone(img_rgb: Image.Image, low_l: float = 16.0, high_l: float = 68.0, cell_px: float = 7.5) -> Image.Image:
    """Convierte fondo negro puro a transparente con trama halftone a 45° (alfa binario 0/255, cero halos DTF)."""
    arr = np.array(img_rgb.convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]

    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    eff = np.maximum(lum, sat * 0.95)

    t = np.clip((eff - low_l) / (high_l - low_l), 0.0, 1.0)
    edge_y = np.minimum(np.arange(h), np.arange(h)[::-1]).astype(np.float32)
    edge_x = np.minimum(np.arange(w), np.arange(w)[::-1]).astype(np.float32)
    fade_margin = max(12.0, min(w, h) * 0.035)
    t = t * np.clip(edge_y / fade_margin, 0.0, 1.0)[:, None] * np.clip(edge_x / fade_margin, 0.0, 1.0)[None, :]

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    c = math.cos(math.radians(45.0))
    s = math.sin(math.radians(45.0))
    u = (xx * c + yy * s) / cell_px
    v = (-xx * s + yy * c) / cell_px
    du = (u - np.floor(u)) - 0.5
    dv = (v - np.floor(v)) - 0.5
    dist = np.sqrt(du * du + dv * dv) / 0.70710678
    dot_thresh = np.clip(dist * dist, 0.0, 1.0)

    alpha = np.where((t >= 0.98) | ((t > 0.04) & (t >= dot_thresh)), 255, 0).astype(np.uint8)
    rgba = np.dstack([np.clip(arr, 0, 255).astype(np.uint8), alpha])
    return Image.fromarray(rgba, mode="RGBA")


def crop_to_alpha(im: Image.Image, pad: int = 12) -> Image.Image:
    bbox = im.getbbox()
    if not bbox:
        return im
    x0, y0, x1, y1 = bbox
    return im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))


def save_preview_on_black(im: Image.Image, out_path: Path, max_w: int = 1000) -> None:
    scale = min(1.0, max_w / im.width)
    w, h = int(im.width * scale), int(im.height * scale)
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

        # 1) Pecho: Vialidad Nacional (10 x 9.6 cm)
        print("1. Generando SVGs vectoriales puros...")
        pecho_svg = SVG_DIR / "pecho-vialidad-nacional.svg"
        save_plain_vector_svg(build_vialidad_logo_svg(width_mm=100.0), pecho_svg, tmpdir)
        pecho_png = PNG_DIR / "pecho-vialidad-nacional-10cm-300dpi.png"
        im_pecho = render_svg_to_png(pecho_svg, pecho_png, width_px=cm_to_px(10.0))
        save_preview_on_black(im_pecho, PREVIEW_DIR / "01_pecho_preview.png")
        print(f"   -> {pecho_png.name}: {im_pecho.size} ({im_pecho.width/PX_PER_CM:.2f} x {im_pecho.height/PX_PER_CM:.2f} cm)")

        # 2) Manga: Bandera Argentina (7 x 4.4 cm)
        bandera_svg = SVG_DIR / "manga-bandera-argentina.svg"
        shutil.copy2(ROOT / "src" / "hcf-bandera-manga.svg", bandera_svg)
        bandera_png = PNG_DIR / "manga-bandera-argentina-7cm-300dpi.png"
        im_bandera = render_svg_to_png(bandera_svg, bandera_png, width_px=cm_to_px(7.0))
        save_preview_on_black(im_bandera, PREVIEW_DIR / "02_bandera_preview.png")
        print(f"   -> {bandera_png.name}: {im_bandera.size} ({im_bandera.width/PX_PER_CM:.2f} x {im_bandera.height/PX_PER_CM:.2f} cm)")

        # 3) Header y Footer vectoriales para espalda
        header_svg = SVG_DIR / "espalda-header-vialidad-nacional.svg"
        save_plain_vector_svg(build_vialidad_logo_svg(width_mm=140.0), header_svg, tmpdir)
        footer_svg = SVG_DIR / "espalda-footer-newholland-b95b.svg"
        save_plain_vector_svg(build_newholland_footer_svg(), footer_svg, tmpdir)

        # 4) Espalda completa (30 cm ancho x <= 35 cm alto)
        b95b_src = ASSETS_DIR / "b95b_hd.png"
        if b95b_src.exists():
            print("2. Componiendo Espalda Completa Vialidad Nacional + New Holland B95B...")
            esp_w = cm_to_px(30.0)  # 3543 px

            im_hdr = render_svg_to_png(header_svg, tmpdir / "hdr.png", width_px=cm_to_px(12.0))
            im_ftr = render_svg_to_png(footer_svg, tmpdir / "ftr.png", width_px=cm_to_px(24.5))

            im_raw = Image.open(b95b_src).convert("RGB")
            # Primero medir proporción del contenido útil
            test_mid = crop_to_alpha(black_to_dtf_halftone(im_raw.resize((1200, int(1200 * im_raw.height / im_raw.width)), Image.Resampling.LANCZOS)), pad=8)
            aspect = test_mid.height / test_mid.width

            # Ajustar ancho/alto del bloque central para que el total quede en <= 35 cm
            overlap_top = cm_to_px(0.6)
            overlap_bot = cm_to_px(0.4)
            max_h = cm_to_px(35.0)
            avail_h = max_h - im_hdr.height - im_ftr.height + overlap_top + overlap_bot

            target_w = esp_w
            target_h_est = int(round(target_w * aspect))
            if target_h_est > avail_h:
                scale_f = avail_h / target_h_est
                target_w = int(round(target_w * scale_f))

            raw_up_w = int(round(target_w * (im_raw.width / (test_mid.width * (im_raw.width / 1200.0)))))
            raw_up_w = min(int(esp_w * 1.15), max(target_w, raw_up_w))
            raw_up_h = int(round(raw_up_w * (im_raw.height / im_raw.width)))
            im_mid = crop_to_alpha(black_to_dtf_halftone(im_raw.resize((raw_up_w, raw_up_h), Image.Resampling.LANCZOS), low_l=16.0, high_l=68.0, cell_px=7.5), pad=10)

            # Asegurar que no supere esp_w
            if im_mid.width > esp_w:
                s_fit = esp_w / im_mid.width
                im_mid = crop_to_alpha(black_to_dtf_halftone(im_raw.resize((int(raw_up_w * s_fit), int(raw_up_h * s_fit)), Image.Resampling.LANCZOS), low_l=16.0, high_l=68.0, cell_px=7.5), pad=8)

            total_h = im_hdr.height - overlap_top + im_mid.height - overlap_bot + im_ftr.height
            canvas = Image.new("RGBA", (esp_w, total_h), (0, 0, 0, 0))

            # Pegar primero la retroexcavadora en el medio, luego header arriba y footer abajo para superposición limpia
            y_mid = im_hdr.height - overlap_top
            canvas.alpha_composite(im_mid, ((esp_w - im_mid.width) // 2, y_mid))
            canvas.alpha_composite(im_hdr, ((esp_w - im_hdr.width) // 2, 0))
            y_ftr = y_mid + im_mid.height - overlap_bot
            canvas.alpha_composite(im_ftr, ((esp_w - im_ftr.width) // 2, y_ftr))

            espalda_png = PNG_DIR / "espalda-vialidad-b95b-30cm-300dpi.png"
            canvas.save(espalda_png, dpi=(DPI, DPI))
            save_preview_on_black(canvas, PREVIEW_DIR / "03_espalda_preview.png")
            print(f"   -> {espalda_png.name}: {canvas.size} ({canvas.width/PX_PER_CM:.2f} x {canvas.height/PX_PER_CM:.2f} cm)")

    print("Listo.")


if __name__ == "__main__":
    main()
