#!/usr/bin/env python3
"""
Arma las planchas DTF Textil (ancho 57 cm, tope 100 cm por hoja, 300 DPI, RGBA transparente)
con los 7 diseños de la colección "Selena, la Odontóloga" (1 Mamá, 1 Cuñada, 1 Novio,
1 Papá, 1 Hermana y 2 Hermano), respetando el tamaño completo de espalda/frente grande
30 x 35 cm (escala proporcional exacta dentro de la caja 30.0 x 35.0 cm, sin deformar).

Al respetar 30 x 35 cm, entran 3 piezas rotadas 90° por plancha de 57 x 100 cm
(margen de corte 1.0 cm), generando 3 archivos:
  - Parte 1 (57 x 100 cm): Mamá, Cuñada, Novio (3 piezas)
  - Parte 2 (57 x 100 cm): Papá, Hermana, Hermano #1 (3 piezas)
  - Parte 3 (57 x 32 cm):  Hermano #2 (1 pieza restante, sin desperdicio de film)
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
OLD_PLANCHA = OUT_DIR / "plancha-selena-odontologa-7piezas-57x100cm-300dpi.png"
SCRATCH_DIR = Path(
    "/home/j4ckp0t/.gemini/antigravity-cli/brain/7eca7377-73b6-46a4-b5d5-205b2588d5ef/scratch"
)

INKSCAPE = shutil.which("inkscape") or "/usr/bin/inkscape"
DPI = 300
PX_PER_CM = DPI / 2.54  # 118.110236...

SHEET_W_CM = 57.0
MAX_SHEET_H_CM = 100.0
GAP_CM = 1.0
MARGIN_LEFT_CM = 1.0

BOX_W_CM = 30.0
BOX_H_CM = 35.0

SHEETS = [
    (
        "parte1",
        100.0,
        [
            ("mama-de-selena-la-odontologa", "Mamá de"),
            ("cunada-de-selena-la-odontologa", "Cuñada de"),
            ("novio-de-selena-la-odontologa", "Novio de"),
        ],
    ),
    (
        "parte2",
        100.0,
        [
            ("papa-de-selena-la-odontologa", "Papá de"),
            ("hermana-de-selena-la-odontologa", "Hermana de"),
            ("hermano-de-selena-la-odontologa", "Hermano de #1"),
        ],
    ),
    (
        "parte3",
        32.0,
        [
            ("hermano-de-selena-la-odontologa", "Hermano de #2"),
        ],
    ),
]


def cm_to_px(cm: float) -> int:
    return int(round(cm * PX_PER_CM))


def get_svg_size_cm(svg_path: Path) -> tuple[float, float]:
    root = ET.parse(svg_path).getroot()
    w_mm = float(root.attrib["width"].replace("mm", ""))
    h_mm = float(root.attrib["height"].replace("mm", ""))
    return w_mm / 10.0, h_mm / 10.0


def main():
    sheet_w_px = cm_to_px(SHEET_W_CM)
    gap_px = cm_to_px(GAP_CM)
    margin_left_px = cm_to_px(MARGIN_LEFT_CM)

    rendered_cache: dict[str, Image.Image] = {}

    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)
        print(f"1. Renderizando SVGs vectoriales a 300 DPI (caja máxima {BOX_W_CM:.0f} x {BOX_H_CM:.0f} cm)...")

        unique_slugs = []
        for _, _, pieces in SHEETS:
            for slug, _ in pieces:
                if slug not in unique_slugs:
                    unique_slugs.append(slug)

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
            # Rotar 90° antihorario para que el lado de 35 cm corra a lo ancho de 57 cm
            # y entren 3 diseños por cada plancha de 100 cm de largo
            im_rot = im.rotate(90, expand=True)
            rendered_cache[slug] = im_rot
            print(
                f"   -> {slug}: derecho {im.width/PX_PER_CM:.2f} x {im.height/PX_PER_CM:.2f} cm "
                f"| rotado 90° {im_rot.width/PX_PER_CM:.2f} x {im_rot.height/PX_PER_CM:.2f} cm"
            )

        SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
        print("\n2. Armado de planchas DTF...")

        for part_name, sheet_h_cm, pieces in SHEETS:
            sheet_h_px = cm_to_px(sheet_h_cm)
            imgs = [rendered_cache[s] for s, _ in pieces]

            max_w = max(im.width for im in imgs)
            total_h = sum(im.height for im in imgs) + gap_px * (len(imgs) - 1)

            if margin_left_px + max_w > sheet_w_px:
                raise RuntimeError(f"{part_name} excede el ancho de {SHEET_W_CM} cm")
            if total_h > sheet_h_px:
                raise RuntimeError(
                    f"{part_name} excede el alto de {sheet_h_cm} cm: {total_h/PX_PER_CM:.2f} cm"
                )

            canvas = Image.new("RGBA", (sheet_w_px, sheet_h_px), (0, 0, 0, 0))
            y = (sheet_h_px - total_h) // 2

            out_name = f"plancha-selena-odontologa-30x35-{part_name}-57x{int(sheet_h_cm)}cm-300dpi.png"
            out_path = OUT_DIR / out_name

            print(f"\n   [{part_name.upper()}] {out_name} ({SHEET_W_CM:.0f} x {sheet_h_cm:.0f} cm):")
            for (slug, label), im in zip(pieces, imgs):
                x = margin_left_px
                canvas.alpha_composite(im, (x, y))
                print(
                    f"      - {label:14s}: pos=({x/PX_PER_CM:.1f}, {y/PX_PER_CM:.1f}) cm "
                    f"| rotado={im.width/PX_PER_CM:.2f}x{im.height/PX_PER_CM:.2f} cm "
                    f"(derecho {im.height/PX_PER_CM:.2f}x{im.width/PX_PER_CM:.2f} cm)"
                )
                y += im.height + gap_px

            canvas.save(out_path, dpi=(DPI, DPI))
            free_right_cm = SHEET_W_CM - MARGIN_LEFT_CM - (max_w / PX_PER_CM)
            print(
                f"      -> Guardado: {out_path.name} | {canvas.size} px | {out_path.stat().st_size/1024/1024:.2f} MB "
                f"| alto usado: {total_h/PX_PER_CM:.2f}/{sheet_h_cm:.0f} cm | franja libre derecha: {free_right_cm:.1f} x {sheet_h_cm:.0f} cm"
            )

            # Preview visual sobre fondo gris claro
            prev_w = 720
            prev_h = int(round(prev_w * sheet_h_px / sheet_w_px))
            prev = canvas.resize((prev_w, prev_h), Image.Resampling.LANCZOS)
            bg = Image.new("RGBA", prev.size, (232, 232, 236, 255))
            bg.alpha_composite(prev)
            bg.convert("RGB").save(SCRATCH_DIR / f"preview_{part_name}.png")

    if OLD_PLANCHA.exists():
        OLD_PLANCHA.unlink()
        print(f"\n3. Eliminada plancha anterior reducida: {OLD_PLANCHA.name}")


if __name__ == "__main__":
    main()
