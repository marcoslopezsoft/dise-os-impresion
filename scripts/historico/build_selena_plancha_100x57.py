#!/usr/bin/env python3
"""
Arma la plancha DTF Textil de 57 x 100 cm (300 DPI, RGBA transparente) con los 7 diseños
de la colección "Selena, la Odontóloga" (1 Cuñada, 1 Papá, 1 Hermana, 1 Novio, 1 Mamá y 2 Hermano),
rasterizados directamente desde los SVG vectoriales puros de `diseño_individuales/svg/`.

Todos los diseños se escalan a exactamente 23.0 cm de ancho (26.6 a 27.7 cm de alto proporcional),
rotados 90° en 4 filas (2 + 2 + 2 + 1) con 1.2 cm de margen de corte para aprovechar al máximo
una sola plancha de 57 x 100 cm.
"""

import shutil
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
SVG_DIR = ROOT / "diseño_individuales" / "svg"
OUT_PNG = ROOT / "diseño_individuales" / "plancha-selena-odontologa-7piezas-57x100cm-300dpi.png"
PREVIEW_PNG = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/53e29af0-67ab-4220-a9fc-acb4b92f57c7/scratch/plancha_selena_57x100_preview.png")

INKSCAPE = shutil.which("inkscape") or "/usr/bin/inkscape"
DPI = 300
PX_PER_CM = DPI / 2.54  # 118.110236...

SHEET_W_CM = 57.0
SHEET_H_CM = 100.0
GAP_CM = 1.2

# Ancho uniforme para las 7 remeras (el más alto, Mamá de, mide 27.43 cm de alto -> 2*27.43 + 1.2 = 56.06 <= 57.0 cm)
DESIGN_W_CM = 22.8

PIECES = [
    ("mama-de-selena-la-odontologa", "Mamá de"),
    ("cunada-de-selena-la-odontologa", "Cuñada de"),
    ("novio-de-selena-la-odontologa", "Novio de"),
    ("papa-de-selena-la-odontologa", "Papá de"),
    ("hermana-de-selena-la-odontologa", "Hermana de"),
    ("hermano-de-selena-la-odontologa", "Hermano de #1"),
    ("hermano-de-selena-la-odontologa", "Hermano de #2"),
]


def cm_to_px(cm: float) -> int:
    return int(round(cm * PX_PER_CM))


def main():
    sheet_w = cm_to_px(SHEET_W_CM)  # 6732 px
    sheet_h = cm_to_px(SHEET_H_CM)  # 11811 px
    gap_px = cm_to_px(GAP_CM)
    target_w_px = cm_to_px(DESIGN_W_CM)

    rendered_cache: dict[str, Image.Image] = {}

    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)
        print(f"1. Renderizando SVGs vectoriales a 300 DPI (ancho uniforme = {DESIGN_W_CM:.1f} cm)...")
        for slug, _ in PIECES:
            if slug in rendered_cache:
                continue
            svg_path = SVG_DIR / f"{slug}.svg"
            tmp_png = tmpdir / f"{slug}.png"
            subprocess.run(
                [
                    INKSCAPE,
                    str(svg_path),
                    "--export-type=png",
                    f"--export-width={target_w_px}",
                    f"--export-filename={tmp_png}",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            im = Image.open(tmp_png).convert("RGBA")
            # Rotar 90° antihorario para que el alto (~27.4 cm) corra a lo ancho de 57 cm (entran 2 por fila)
            im_rot = im.rotate(90, expand=True)
            rendered_cache[slug] = im_rot
            print(f"   -> {slug}: original {im.width/PX_PER_CM:.2f} x {im.height/PX_PER_CM:.2f} cm | rotado {im_rot.width/PX_PER_CM:.2f} x {im_rot.height/PX_PER_CM:.2f} cm")

        # Armar 4 filas (2 + 2 + 2 + 1) centradas en la plancha de 57 x 100 cm
        rows = [
            [PIECES[0], PIECES[1]],
            [PIECES[2], PIECES[3]],
            [PIECES[4], PIECES[5]],
            [PIECES[6]],
        ]

        row_heights = [max(rendered_cache[s].height for s, _ in row) for row in rows]
        total_h_used = sum(row_heights) + gap_px * (len(rows) - 1)
        if total_h_used > sheet_h:
            raise RuntimeError(f"Excede el alto de 100 cm: {total_h_used/PX_PER_CM:.2f} cm")

        canvas = Image.new("RGBA", (sheet_w, sheet_h), (0, 0, 0, 0))
        y = (sheet_h - total_h_used) // 2

        print(f"\n2. Empaquetando 7 piezas en plancha {SHEET_W_CM:.0f} x {SHEET_H_CM:.0f} cm...")
        for r_idx, row in enumerate(rows):
            imgs = [rendered_cache[s] for s, _ in row]
            row_w = sum(im.width for im in imgs) + gap_px * (len(imgs) - 1)
            if row_w > sheet_w:
                raise RuntimeError(f"Fila {r_idx+1} excede 57 cm: {row_w/PX_PER_CM:.2f} cm")
            # Centrar horizontalmente si son 2; si es 1 (última fila), alinear a la izquierda con el mismo margen
            if len(imgs) == 2:
                x = (sheet_w - row_w) // 2
            else:
                # Alinear con la columna izquierda para dejar un bloque libre limpio a la derecha (~28 x 23 cm)
                ref_w = rendered_cache[rows[0][0][0]].width + gap_px + rendered_cache[rows[0][1][0]].width
                x = (sheet_w - ref_w) // 2
            for (slug, label), im in zip(row, imgs):
                canvas.alpha_composite(im, (x, y))
                print(f"   Fila {r_idx+1} | {label:14s}: pos=({x/PX_PER_CM:.1f}, {y/PX_PER_CM:.1f}) cm | size={im.width/PX_PER_CM:.2f}x{im.height/PX_PER_CM:.2f} cm")
                x += im.width + gap_px
            y += row_heights[r_idx] + gap_px

        OUT_PNG.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(OUT_PNG, dpi=(DPI, DPI))
        print(f"\n-> Guardado: {OUT_PNG.name} ({canvas.size}, {SHEET_W_CM:.2f} x {SHEET_H_CM:.2f} cm @ {DPI} DPI, {OUT_PNG.stat().st_size/1024/1024:.2f} MB)")
        print(f"-> Alto ocupado real: {total_h_used/PX_PER_CM:.2f} cm de {SHEET_H_CM:.0f} cm (margen libre abajo-derecha: ~28 x 23 cm)")

        # Guardar preview visual sobre fondo gris claro
        PREVIEW_PNG.parent.mkdir(parents=True, exist_ok=True)
        prev = canvas.resize((900, int(900 * sheet_h / sheet_w)), Image.Resampling.LANCZOS)
        bg = Image.new("RGBA", prev.size, (232, 232, 236, 255))
        bg.alpha_composite(prev)
        bg.convert("RGB").save(PREVIEW_PNG)


if __name__ == "__main__":
    main()
