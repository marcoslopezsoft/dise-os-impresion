#!/usr/bin/env python3
"""
Arma 1 plancha y media DTF Textil (300 DPI, RGBA transparente, 1.0 cm de margen de corte)
para la colección "Selena, la Odontóloga" (7 piezas: 1 Mamá, 1 Cuñada, 1 Novio, 1 Papá,
1 Hermana y 2 Hermano), escaladas proporcionalmente dentro de 25 x 30 cm (cero deformación):

  - Parte 1 (57 x 100 cm): 6 piezas derechas en 3 filas de 2 (Mamá, Cuñada, Novio, Papá, Hermana, Hermano #1)
  - Parte 2 (57 x 50 cm):  1 pieza restante derecha (Hermano #2), alineada arriba-izquierda (1 cm de margen)
                           para dejar libre el resto de la media plancha.
"""

import shutil
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
SVG_DIR = ROOT / "diseño_individuales" / "svg"
OUT_DIR = ROOT / "diseño_individuales"
SCRATCH_DIR = Path(
    "/home/j4ckp0t/.gemini/antigravity-cli/brain/7eca7377-73b6-46a4-b5d5-205b2588d5ef/scratch"
)

INKSCAPE = shutil.which("inkscape") or "/usr/bin/inkscape"
DPI = 300
PX_PER_CM = DPI / 2.54  # 118.110236...

SHEET_W_CM = 57.0
GAP_CM = 1.0
MARGIN_CM = 1.0

BOX_W_CM = 25.0
BOX_H_CM = 30.0

SHEET1_ROWS = [
    [
        ("mama-de-selena-la-odontologa", "Mamá de"),
        ("cunada-de-selena-la-odontologa", "Cuñada de"),
    ],
    [
        ("novio-de-selena-la-odontologa", "Novio de"),
        ("papa-de-selena-la-odontologa", "Papá de"),
    ],
    [
        ("hermana-de-selena-la-odontologa", "Hermana de"),
        ("hermano-de-selena-la-odontologa", "Hermano de #1"),
    ],
]

SHEET2_PIECE = ("hermano-de-selena-la-odontologa", "Hermano de #2")


def cm_to_px(cm: float) -> int:
    return int(round(cm * PX_PER_CM))


def get_svg_size_cm(svg_path: Path) -> tuple[float, float]:
    root = ET.parse(svg_path).getroot()
    w_mm = float(root.attrib["width"].replace("mm", ""))
    h_mm = float(root.attrib["height"].replace("mm", ""))
    return w_mm / 10.0, h_mm / 10.0


def save_preview(canvas: Image.Image, out_preview: Path, width: int = 760):
    h = int(round(width * canvas.height / canvas.width))
    prev = canvas.resize((width, h), Image.Resampling.LANCZOS)
    bg = Image.new("RGBA", prev.size, (232, 232, 236, 255))
    bg.alpha_composite(prev)
    bg.convert("RGB").save(out_preview)


def main():
    sheet_w_px = cm_to_px(SHEET_W_CM)
    gap_px = cm_to_px(GAP_CM)
    margin_px = cm_to_px(MARGIN_CM)

    rendered_cache: dict[str, Image.Image] = {}

    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)
        print(f"1. Renderizando SVGs vectoriales a 300 DPI (caja proporcional {BOX_W_CM:.0f} x {BOX_H_CM:.0f} cm)...")

        unique_slugs = []
        for row in SHEET1_ROWS:
            for slug, _ in row:
                if slug not in unique_slugs:
                    unique_slugs.append(slug)
        if SHEET2_PIECE[0] not in unique_slugs:
            unique_slugs.append(SHEET2_PIECE[0])

        for slug in unique_slugs:
            svg_path = SVG_DIR / f"{slug}.svg"
            w_cm, h_cm = get_svg_size_cm(svg_path)
            scale = min(BOX_W_CM / w_cm, BOX_H_CM / h_cm)
            target_w_px = cm_to_px(w_cm * scale)
            target_h_px = cm_to_px(h_cm * scale)

            tmp_png = tmpdir / f"{slug}.png"
            subprocess.run(
                [
                    INKSCAPE,
                    str(svg_path),
                    "--export-type=png",
                    f"--export-width={target_w_px}",
                    f"--export-height={target_h_px}",
                    f"--export-filename={tmp_png}",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            im = Image.open(tmp_png).convert("RGBA")
            rendered_cache[slug] = im
            print(f"   -> {slug}: {im.width/PX_PER_CM:.2f} x {im.height/PX_PER_CM:.2f} cm ({im.width}x{im.height} px)")

        SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

        # --- PARTE 1: 57 x 100 cm (6 piezas, 3 filas x 2) ---
        sheet1_h_px = cm_to_px(100.0)
        row_heights = [max(rendered_cache[s].height for s, _ in row) for row in SHEET1_ROWS]
        total_h = sum(row_heights) + gap_px * (len(SHEET1_ROWS) - 1)
        if total_h > sheet1_h_px:
            raise RuntimeError(f"Parte 1 excede 100 cm: {total_h/PX_PER_CM:.2f} cm")

        canvas1 = Image.new("RGBA", (sheet_w_px, sheet1_h_px), (0, 0, 0, 0))
        y = (sheet1_h_px - total_h) // 2

        print("\n2. Armando Parte 1 (57 x 100 cm — 6 piezas):")
        for r_idx, row in enumerate(SHEET1_ROWS):
            imgs = [rendered_cache[s] for s, _ in row]
            row_w = sum(im.width for im in imgs) + gap_px * (len(imgs) - 1)
            if row_w > sheet_w_px:
                raise RuntimeError(f"Fila {r_idx+1} excede 57 cm: {row_w/PX_PER_CM:.2f} cm")
            x = (sheet_w_px - row_w) // 2
            for (slug, label), im in zip(row, imgs):
                canvas1.alpha_composite(im, (x, y))
                print(
                    f"   Fila {r_idx+1} | {label:14s}: pos=({x/PX_PER_CM:.1f}, {y/PX_PER_CM:.1f}) cm "
                    f"| {im.width/PX_PER_CM:.2f}x{im.height/PX_PER_CM:.2f} cm"
                )
                x += im.width + gap_px
            y += row_heights[r_idx] + gap_px

        out1 = OUT_DIR / "plancha-selena-odontologa-25x30-parte1-57x100cm-300dpi.png"
        canvas1.save(out1, dpi=(DPI, DPI))
        save_preview(canvas1, SCRATCH_DIR / "preview_25x30_parte1.png")
        print(
            f"   -> Guardado: {out1.name} | {canvas1.size} px | {out1.stat().st_size/1024/1024:.2f} MB "
            f"| alto usado: {total_h/PX_PER_CM:.2f}/100 cm"
        )

        # --- PARTE 2: 57 x 50 cm (1 pieza, arriba-izquierda con 1 cm margen) ---
        sheet2_h_px = cm_to_px(50.0)
        canvas2 = Image.new("RGBA", (sheet_w_px, sheet2_h_px), (0, 0, 0, 0))
        slug2, label2 = SHEET2_PIECE
        im2 = rendered_cache[slug2]
        canvas2.alpha_composite(im2, (margin_px, margin_px))

        out2 = OUT_DIR / "plancha-selena-odontologa-25x30-parte2-57x50cm-300dpi.png"
        canvas2.save(out2, dpi=(DPI, DPI))
        save_preview(canvas2, SCRATCH_DIR / "preview_25x30_parte2.png")
        print("\n3. Armando Parte 2 (57 x 50 cm — 1 pieza):")
        print(
            f"   - {label2:14s}: pos=({margin_px/PX_PER_CM:.1f}, {margin_px/PX_PER_CM:.1f}) cm "
            f"| {im2.width/PX_PER_CM:.2f}x{im2.height/PX_PER_CM:.2f} cm"
        )
        print(
            f"   -> Guardado: {out2.name} | {canvas2.size} px | {out2.stat().st_size/1024/1024:.2f} MB "
            f"| libre derecha: {57.0 - 1.0 - im2.width/PX_PER_CM:.1f} x 50 cm | libre abajo: 57 x {50.0 - 1.0 - im2.height/PX_PER_CM:.1f} cm"
        )

    # Limpiar planchas anteriores de 30x35 para evitar confusión al enviar a imprenta
    for old in sorted(OUT_DIR.glob("plancha-selena-odontologa-30x35-*.png")):
        old.unlink()
        print(f"4. Eliminada plancha anterior: {old.name}")


if __name__ == "__main__":
    main()
