#!/usr/bin/env python3
"""
Genera las 5 copas nuevas "Promo 2026" estilo Nahiara Fernández (4.5 x 8.5 cm)
en carpeta aislada `diseño_individuales/pedido-2026-12-04/dtf-uv/` reutilizando
la plantilla oficial de `build_egresados_2026_copas_frascos.py`, y arma la
plancha DTF UV final (`50.00 x 57.00 cm` mínimos obligatorios @ 300 DPI RGBA)
con las 23 piezas UV confirmadas:
  - 2x Frasco Egresado Agustín 2026 (7.20 x 6.80 cm)
  - 5x Copas Promo 2026 nuevas + 1x Tiziano Alvarez (4.50 x 8.50 cm)
  - 1x Taza Abuelita Ramona editada (18.60 x 9.30 cm)
  - 9x Tazas envolventes Superhéroes (19.20 x 8.65 cm)
  - 5x Stickers chibi Marvel transparentes (alto 8.60 cm)
"""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
sys.path.insert(0, str(ROOT / "scripts"))
import build_egresados_2026_copas_frascos as egr  # noqa: E402

UV_BASE = ROOT / "diseño_individuales" / "pedido-2026-12-04" / "dtf-uv"
UV_SVG_DIR = UV_BASE / "svg"
UV_PNG_DIR = UV_BASE / "png-300dpi"
EGR_PNG_DIR = ROOT / "diseño_individuales" / "egresados-2026-copas-frascos" / "png-300dpi"
SCRATCH_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/cb3e0708-0637-4ba7-b996-761b0457f9c6/scratch")

DPI = 300
PX_PER_CM = DPI / 2.54
SHEET_W_PX = int(round(50.0 * PX_PER_CM))  # 5906 px (50.00 cm fijo)
SHEET_H_PX = int(round(57.0 * PX_PER_CM))  # 6732 px (57.00 cm mínimo obligatorio UV)
GAP_PX = int(round(0.55 * PX_PER_CM))      # 65 px (5.5 mm margen limpio corte UV)

NEW_UV_NAMES = [
    ("jhian-salvani", "Jhian", "Salvani"),
    ("pilar-cuiser", "Pilar", "Cuiser"),
    ("boveda-francisco", "Bóveda", "Francisco"),
    ("dylan-recalde", "Dylan", "Recalde"),
    ("tania-fernandez", "Tania", "Fernández"),
]

WRAPS_FILES = [
    ("Taza Abuelita Ramona", "taza-abuelita-ramona-18.6x9.3cm-300dpi.png"),
    ("Taza Mujer Maravilla", "taza-uv-01-mujer-maravilla-frase-19.2x8.65cm-300dpi.png"),
    ("Taza Super Hombre", "taza-uv-02-super-hombre-frase-19.2x8.65cm-300dpi.png"),
    ("Taza Chapulín", "taza-uv-03-chapulin-colorado-19.2x8.65cm-300dpi.png"),
    ("Taza Batman", "taza-uv-04-batman-19.2x8.65cm-300dpi.png"),
    ("Taza Spider-Man", "taza-uv-05-spiderman-19.2x8.65cm-300dpi.png"),
    ("Taza Deadpool", "taza-uv-06-deadpool-19.2x8.65cm-300dpi.png"),
    ("Taza Cap. América", "taza-uv-07-capitan-america-19.2x8.65cm-300dpi.png"),
    ("Taza Hulk", "taza-uv-08-hulk-19.2x8.65cm-300dpi.png"),
    ("Taza Superman", "taza-uv-09-superman-19.2x8.65cm-300dpi.png"),
]

STICKER_FILES = [
    ("Sticker Iron Man", "sticker-uv-01-ironman-chibi-300dpi.png"),
    ("Sticker Spider-Man", "sticker-uv-02-spiderman-chibi-300dpi.png"),
    ("Sticker Groot", "sticker-uv-03-groot-chibi-300dpi.png"),
    ("Sticker Deadpool", "sticker-uv-04-deadpool-chibi-300dpi.png"),
    ("Sticker Thor", "sticker-uv-05-thor-chibi-300dpi.png"),
]


def place_piece(
    canvas: Image.Image,
    occ: np.ndarray,
    boxes: list[tuple[str, int, int, int, int]],
    lbl: str,
    im: Image.Image,
    x: int,
    y: int,
) -> None:
    w, h = im.size
    assert x >= GAP_PX and y >= GAP_PX, f"Margen insuficiente en {lbl}: ({x}, {y})"
    assert x + w <= SHEET_W_PX - GAP_PX and y + h <= SHEET_H_PX - GAP_PX, f"Excede área útil 50x57cm en {lbl}"

    # Verificar solapamiento de bounding boxes con margen >= 0
    for other_lbl, ox, oy, ow, oh in boxes:
        if not (x + w <= ox or ox + ow <= x or y + h <= oy or oy + oh <= y):
            raise AssertionError(f"Solapamiento bbox entre {lbl} y {other_lbl}")

    a_np = (np.asarray(im.getchannel("A")) > 0).astype(np.uint8)
    assert not np.any((occ[y : y + h, x : x + w] > 0) & (a_np > 0)), f"Colisión alfa en {lbl}"

    occ[y : y + h, x : x + w] |= a_np
    canvas.alpha_composite(im, (x, y))
    boxes.append((lbl, x, y, w, h))


def main() -> None:
    UV_SVG_DIR.mkdir(parents=True, exist_ok=True)
    UV_PNG_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    # Redirigir rutas de salida del generador oficial a esta carpeta aislada
    egr.SVG_DIR = UV_SVG_DIR
    egr.PNG_DIR = UV_PNG_DIR

    new_copas: list[tuple[str, Path]] = []
    for slug, first, last in NEW_UV_NAMES:
        p = egr.build_copa_promo_2026(slug, first, last)
        new_copas.append((f"{first} {last}", p))

    # Preview de las 5 copas nuevas sobre gris medio
    prev_cards = Image.new("RGBA", (3000, 1120), (220, 224, 230, 255))
    x_c = 45
    for _, p in new_copas:
        im = Image.open(p).convert("RGBA")
        prev_cards.alpha_composite(im, (x_c, 60))
        x_c += im.width + 55
    prev_cards.convert("RGB").save(SCRATCH_DIR / "prev_uv_copas_nuevas.png")

    frasco_p = EGR_PNG_DIR / "frasco-egresado-agustin-2026-7.2x6.8cm-300dpi.png"
    tiziano_p = EGR_PNG_DIR / "copa-promo-2026-09-tiziano-alvarez-4.5x8.5cm-300dpi.png"

    top_items: list[tuple[str, Image.Image]] = [
        ("Frasco Agustín #1", Image.open(frasco_p).convert("RGBA")),
        ("Frasco Agustín #2", Image.open(frasco_p).convert("RGBA")),
    ]
    for lbl, p in new_copas:
        top_items.append((f"Copa {lbl}", Image.open(p).convert("RGBA")))
    top_items.append(("Copa Tiziano Alvarez", Image.open(tiziano_p).convert("RGBA")))

    wraps: list[tuple[str, Image.Image]] = []
    for lbl, fname in WRAPS_FILES:
        p = UV_PNG_DIR / fname
        assert p.exists(), f"Falta archivo UV: {p}"
        wraps.append((lbl, Image.open(p).convert("RGBA")))

    stickers: list[tuple[str, Image.Image]] = []
    for lbl, fname in STICKER_FILES:
        p = UV_PNG_DIR / fname
        assert p.exists(), f"Falta sticker UV: {p}"
        stickers.append((lbl, Image.open(p).convert("RGBA")))

    canvas = Image.new("RGBA", (SHEET_W_PX, SHEET_H_PX), (0, 0, 0, 0))
    occ = np.zeros((SHEET_H_PX, SHEET_W_PX), dtype=np.uint8)
    placements: list[tuple[str, int, int, int, int]] = []

    # Fila 1: 8 piezas existentes (2x Frasco + 6x Copas)
    cx, cy, row1_h = GAP_PX, GAP_PX, 0
    for lbl, im in top_items:
        place_piece(canvas, occ, placements, lbl, im, cx, cy)
        cx += im.width + GAP_PX
        row1_h = max(row1_h, im.height)

    # Bloque izquierdo (Filas 2-6): 10 tazas envolventes en 2 columnas
    y_block = cy + row1_h + GAP_PX
    col1_x = GAP_PX
    wrap_std_w = max(im.width for _, im in wraps[1:])  # 2268 px (19.20 cm)
    col2_x = col1_x + wrap_std_w + GAP_PX
    right_strip_x0 = col2_x + wrap_std_w + GAP_PX
    right_strip_x1 = SHEET_W_PX - GAP_PX

    wy = y_block
    for r_idx in range(5):
        lbl1, im1 = wraps[r_idx * 2]
        lbl2, im2 = wraps[r_idx * 2 + 1]
        place_piece(canvas, occ, placements, lbl1, im1, col1_x, wy)
        place_piece(canvas, occ, placements, lbl2, im2, col2_x, wy)
        wy += max(im1.height, im2.height) + GAP_PX

    # Franja derecha: 5 stickers chibi apilados y centrados horizontalmente
    sy = y_block
    strip_w = right_strip_x1 - right_strip_x0
    for lbl, im in stickers:
        sx = right_strip_x0 + (strip_w - im.width) // 2
        place_piece(canvas, occ, placements, lbl, im, sx, sy)
        sy += im.height + GAP_PX

    out_sheet = UV_PNG_DIR / "plancha-dtf-uv-50x57cm-300dpi.png"
    canvas.save(out_sheet, dpi=(DPI, DPI))

    # Eliminar versión preliminar obsoleta si existe
    old_prelim = UV_PNG_DIR / "plancha-dtf-uv-preliminar-50x57cm-300dpi.png"
    if old_prelim.exists():
        old_prelim.unlink()

    # Reabrir y validar archivo final guardado
    chk = Image.open(out_sheet)
    assert chk.size == (SHEET_W_PX, SHEET_H_PX) and chk.mode == "RGBA"
    dpi_chk = chk.info.get("dpi", (0, 0))
    assert round(dpi_chk[0]) == 300 and round(dpi_chk[1]) == 300, f"DPI inválido: {dpi_chk}"

    # Validar los 5 SVGs nuevos
    ns = {"svg": "http://www.w3.org/2000/svg"}
    for s in sorted(UV_SVG_DIR.glob("*.svg")):
        r = ET.parse(s).getroot()
        assert r.attrib["width"].endswith("mm") and r.attrib["height"].endswith("mm")
        assert len(r.findall(".//svg:text", ns) + r.findall(".//text")) == 0
        assert len(r.findall(".//svg:image", ns) + r.findall(".//image")) == 0

    # Preview sobre fondo gris medio
    scale_prev = 0.24
    pw, ph = int(round(SHEET_W_PX * scale_prev)), int(round(SHEET_H_PX * scale_prev))
    prev = Image.new("RGBA", (pw, ph), (205, 210, 216, 255))
    prev.alpha_composite(canvas.resize((pw, ph), Image.Resampling.LANCZOS))
    dr = ImageDraw.Draw(prev)
    for num, (lbl, px, py, w, h) in enumerate(placements, start=1):
        rx0, ry0 = int(px * scale_prev), int(py * scale_prev)
        rx1, ry1 = int((px + w) * scale_prev), int((py + h) * scale_prev)
        dr.rectangle([rx0, ry0, rx1, ry1], outline=(0, 120, 215, 220), width=2)
        dr.rectangle([rx0 + 2, ry0 + 2, min(rx1 - 2, rx0 + 185), ry0 + 16], fill=(255, 255, 255, 215))
        dr.text((rx0 + 4, ry0 + 3), f"{num}. {lbl}", fill=(15, 35, 85, 255))
    prev.convert("RGB").save(SCRATCH_DIR / "preview_plancha_uv_50x57.png")

    used_h_cm = max(py + h for _, _, py, _, h in placements) / PX_PER_CM
    print(f"\nOK Plancha UV final: {out_sheet.name} -> {SHEET_W_PX}x{SHEET_H_PX} px (50.00 x 57.00 cm @ 300 DPI, {len(placements)} piezas)")
    print(f"  Alto máximo ocupado: {used_h_cm:.2f} cm de 57.00 cm (0 colisiones)")


if __name__ == "__main__":
    main()
