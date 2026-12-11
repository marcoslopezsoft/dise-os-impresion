#!/usr/bin/env python3
"""
Vectoriza en SVG puro (mm) y exporta a PNG 300 DPI RGBA el diseño regenerado en HD
("Sigue tus sueños" + birrete) en la medida proporcional ideal para globos de 23 cm de diámetro:
  - Pieza individual: 13.50 x 11.35 cm (135.00 x 113.46 mm, 1594 x 1340 px @ 300 DPI)
  - Armado de planchas para 30 unidades:
      * 1 sola plancha de 57 x 100 cm (30 unidades derechas: 4 col x 8 filas, margen de corte cómodo)
      * 2 paños DTF UV de 50 x 57 cm (16 + 14 = 30 unidades)
"""

import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
OUT_BASE = ROOT / "diseño_individuales" / "globos-sigue-tus-suenos"
REF_DIR = OUT_BASE / "referencias"
SVG_DIR = OUT_BASE / "svg"
PNG_DIR = OUT_BASE / "png-300dpi"

UPLOADED_REF = Path(
    "/home/j4ckp0t/.gemini/antigravity-cli/brain/3451e923-37ba-4ab1-a649-5cf60d8429de/.user_uploaded/uploaded_media_1796046606624.jpg"
)
HD_MASTER = Path(
    "/home/j4ckp0t/.gemini/antigravity-cli/brain/3451e923-37ba-4ab1-a649-5cf60d8429de/hd_regenerated_calligraphy_1796048951927.jpg"
)

DPI = 300
TARGET_WIDTH_MM = 135.0  # 13.50 cm (proporción exacta ~59% sobre globo inflado de 23 cm de diámetro)
INK_COLOR = "#000000"


def cm_to_px(cm: float) -> int:
    return round(cm * 10.0 * DPI / 25.4)


def transform_svg_path(d_str: str, sx: float, sy: float, tx: float, ty: float) -> str:
    tokens = re.findall(r"[MLCQZmlcqz]|[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", d_str)
    out = []
    i = 0
    cx, cy = 0.0, 0.0
    start_x, start_y = 0.0, 0.0
    cmd = ""

    def map_pt(px: float, py: float) -> str:
        return f"{px * sx + tx:.3f},{py * sy + ty:.3f}"

    while i < len(tokens):
        tok = tokens[i]
        if tok.isalpha():
            cmd = tok
            i += 1
            if cmd in ("Z", "z"):
                out.append("Z")
                cx, cy = start_x, start_y
            continue

        if cmd == "M":
            x, y = float(tokens[i]), float(tokens[i + 1])
            i += 2
            cx, cy = x, y
            start_x, start_y = cx, cy
            out.append(f"M {map_pt(cx, cy)}")
            cmd = "L"
        elif cmd == "m":
            dx, dy = float(tokens[i]), float(tokens[i + 1])
            i += 2
            cx += dx
            cy += dy
            start_x, start_y = cx, cy
            out.append(f"M {map_pt(cx, cy)}")
            cmd = "l"
        elif cmd == "L":
            x, y = float(tokens[i]), float(tokens[i + 1])
            i += 2
            cx, cy = x, y
            out.append(f"L {map_pt(cx, cy)}")
        elif cmd == "l":
            dx, dy = float(tokens[i]), float(tokens[i + 1])
            i += 2
            cx += dx
            cy += dy
            out.append(f"L {map_pt(cx, cy)}")
        elif cmd == "Q":
            x1, y1 = float(tokens[i]), float(tokens[i + 1])
            x, y = float(tokens[i + 2]), float(tokens[i + 3])
            i += 4
            cx, cy = x, y
            out.append(f"Q {map_pt(x1, y1)} {map_pt(cx, cy)}")
        elif cmd == "q":
            dx1, dy1 = float(tokens[i]), float(tokens[i + 1])
            dx, dy = float(tokens[i + 2]), float(tokens[i + 3])
            i += 4
            x1, y1 = cx + dx1, cy + dy1
            cx += dx
            cy += dy
            out.append(f"Q {map_pt(x1, y1)} {map_pt(cx, cy)}")
        elif cmd == "C":
            x1, y1 = float(tokens[i]), float(tokens[i + 1])
            x2, y2 = float(tokens[i + 2]), float(tokens[i + 3])
            x, y = float(tokens[i + 4]), float(tokens[i + 5])
            i += 6
            cx, cy = x, y
            out.append(f"C {map_pt(x1, y1)} {map_pt(x2, y2)} {map_pt(cx, cy)}")
        elif cmd == "c":
            dx1, dy1 = float(tokens[i]), float(tokens[i + 1])
            dx2, dy2 = float(tokens[i + 2]), float(tokens[i + 3])
            dx, dy = float(tokens[i + 4]), float(tokens[i + 5])
            i += 6
            x1, y1 = cx + dx1, cy + dy1
            x2, y2 = cx + dx2, cy + dy2
            cx += dx
            cy += dy
            out.append(f"C {map_pt(x1, y1)} {map_pt(x2, y2)} {map_pt(cx, cy)}")
        else:
            raise ValueError(f"Unsupported SVG path command: {cmd}")

    return " ".join(out)


def path_bbox(d_str: str) -> tuple[float, float, float, float]:
    nums = [float(v) for v in re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", d_str)]
    xs = nums[0::2]
    ys = nums[1::2]
    return min(xs), min(ys), max(xs), max(ys)


def build_13_5cm_vector_and_png() -> tuple[Path, Path, float, float]:
    REF_DIR.mkdir(parents=True, exist_ok=True)
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    PNG_DIR.mkdir(parents=True, exist_ok=True)

    # Limpiar archivos previos para dejar únicamente la versión definitiva
    for old_f in list(SVG_DIR.glob("*.svg")) + list(PNG_DIR.glob("*.png")):
        old_f.unlink()

    ref_copy = REF_DIR / "referencia-globo-original.jpg"
    if not ref_copy.exists() and UPLOADED_REF.exists():
        shutil.copy2(UPLOADED_REF, ref_copy)

    hd_copy = REF_DIR / "maestro-hd-regenerado.jpg"
    if HD_MASTER.exists():
        shutil.copy2(HD_MASTER, hd_copy)

    im = Image.open(hd_copy).convert("L")
    SCALE = 3
    up = im.resize((im.width * SCALE, im.height * SCALE), Image.Resampling.LANCZOS).filter(
        ImageFilter.GaussianBlur(radius=1.4)
    )
    H_up = up.height
    bw = np.where(np.array(up) < 135, 0, 255).astype(np.uint8)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_p = Path(tmp)
        pgm_p = tmp_p / "hd.pgm"
        raw_svg_p = tmp_p / "hd.svg"
        Image.fromarray(bw).save(pgm_p)
        subprocess.run(
            [
                "potrace",
                str(pgm_p),
                "-s",
                "-o",
                str(raw_svg_p),
                "--alphamax",
                "1.15",
                "--opttolerance",
                "0.25",
                "--turdsize",
                "50",
            ],
            check=True,
        )
        tree = ET.parse(raw_svg_p)
        root = tree.getroot()
        ns = {"svg": "http://www.w3.org/2000/svg"}
        g = root.find("svg:g", ns)
        raw_paths = []
        for p in g.findall("svg:path", ns):
            d_pos = transform_svg_path(p.attrib["d"], sx=0.1, sy=-0.1, tx=0.0, ty=float(H_up))
            raw_paths.append(d_pos)

    bboxes = [path_bbox(d) for d in raw_paths]
    min_x = min(b[0] for b in bboxes)
    min_y = min(b[1] for b in bboxes)
    max_x = max(b[2] for b in bboxes)
    max_y = max(b[3] for b in bboxes)

    raw_w = max_x - min_x
    raw_h = max_y - min_y
    scale_mm = TARGET_WIDTH_MM / raw_w
    width_mm = TARGET_WIDTH_MM
    height_mm = raw_h * scale_mm
    tx = -min_x * scale_mm
    ty = -min_y * scale_mm

    cap_lines = []
    text_lines = []
    # Virgulilla (~) caligráfica artesanal de una sola onda suave (reemplaza la tilde doble rara del raster HD)
    CLEAN_TILDE_PATH = (
        "M 80.350,86.750 "
        "C 80.100,85.950 81.150,84.700 82.850,84.450 "
        "C 84.450,84.220 85.850,84.950 87.250,85.550 "
        "C 88.500,86.080 89.650,86.280 90.850,85.750 "
        "C 91.480,85.470 91.920,84.950 92.380,84.820 "
        "C 92.950,84.660 93.350,85.250 93.020,86.050 "
        "C 92.580,87.120 91.150,88.150 89.350,88.250 "
        "C 87.750,88.340 86.350,87.620 84.950,87.020 "
        "C 83.750,86.500 82.750,86.420 81.850,86.950 "
        "C 81.200,87.330 80.560,87.420 80.350,86.750 Z"
    )
    for d_pos, bb in zip(raw_paths, bboxes):
        d_mm = transform_svg_path(d_pos, sx=scale_mm, sy=scale_mm, tx=tx, ty=ty)
        cy_mm = ((bb[1] + bb[3]) * 0.5) * scale_mm + ty
        cx_mm = ((bb[0] + bb[2]) * 0.5) * scale_mm + tx
        if cy_mm < 34.0 and cx_mm < 56.0:
            cap_lines.append(f'    <path id="birrete-{len(cap_lines)+1}" fill-rule="evenodd" d="{d_mm}"/>')
        elif 78.0 <= cx_mm <= 95.0 and 82.5 <= cy_mm <= 89.0:
            text_lines.append(f'    <path id="caligrafia-{len(text_lines)+1}" fill-rule="evenodd" d="{CLEAN_TILDE_PATH}"/>')
        else:
            text_lines.append(f'    <path id="caligrafia-{len(text_lines)+1}" fill-rule="evenodd" d="{d_mm}"/>')

    svg_content = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width_mm:.2f}mm" height="{height_mm:.2f}mm" '
        f'viewBox="0 0 {width_mm:.2f} {height_mm:.2f}">\n'
        f'  <g id="birrete" fill="{INK_COLOR}">\n'
        + "\n".join(cap_lines)
        + "\n  </g>\n"
        f'  <g id="caligrafia-sigue-tus-suenos" fill="{INK_COLOR}">\n'
        + "\n".join(text_lines)
        + "\n  </g>\n"
        "</svg>\n"
    )

    svg_path = SVG_DIR / "globo-sigue-tus-suenos-13.5cm.svg"
    svg_path.write_text(svg_content, encoding="utf-8")

    px_w = round(width_mm * DPI / 25.4)
    px_h = round(height_mm * DPI / 25.4)
    png_path = PNG_DIR / f"globo-sigue-tus-suenos-13.5x{height_mm/10:.1f}cm-300dpi.png"

    subprocess.run(
        [
            "inkscape",
            str(svg_path),
            "--export-type=png",
            f"--export-filename={png_path}",
            f"--export-width={px_w}",
            f"--export-height={px_h}",
        ],
        check=True,
    )

    im_png = Image.open(png_path).convert("RGBA")
    im_png.save(png_path, dpi=(DPI, DPI))
    print(
        f"OK Pieza 13.5 cm: {png_path.name} -> {im_png.size[0]}x{im_png.size[1]} px "
        f"({width_mm/10:.2f} x {height_mm/10:.2f} cm @ {DPI} DPI, modo={im_png.mode})"
    )
    return svg_path, png_path, width_mm, height_mm


def build_sheets_30_units(piece_png: Path, qty: int = 30):
    piece = Image.open(piece_png).convert("RGBA")
    pw, ph = piece.size

    # 1) Plancha estándar de 57 x 100 cm (1 sola plancha para las 30 unidades, todas derechas sin rotar!)
    sw_57 = cm_to_px(57.0)
    sh_100 = cm_to_px(100.0)
    gap_px = cm_to_px(0.6)  # 6 mm de margen cómodo de corte

    cols_57 = 4
    grid_w = cols_57 * pw + (cols_57 - 1) * gap_px
    mx_57 = (sw_57 - grid_w) // 2
    my_57 = gap_px

    canvas_57 = Image.new("RGBA", (sw_57, sh_100), (0, 0, 0, 0))
    boxes_57 = []
    max_y = 0
    for idx in range(qty):
        r = idx // cols_57
        c = idx % cols_57
        x = mx_57 + c * (pw + gap_px)
        y = my_57 + r * (ph + gap_px)
        assert 0 <= x and x + pw <= sw_57
        assert 0 <= y and y + ph <= sh_100
        canvas_57.paste(piece, (x, y), piece)
        boxes_57.append((x, y, x + pw, y + ph))
        max_y = max(max_y, y + ph + gap_px)

    for i in range(len(boxes_57)):
        x1, y1, x2, y2 = boxes_57[i]
        for j in range(i + 1, len(boxes_57)):
            ox1, oy1, ox2, oy2 = boxes_57[j]
            assert x2 <= ox1 or ox2 <= x1 or y2 <= oy1 or oy2 <= y1

    out_57 = PNG_DIR / "plancha-globos-30uds-57x100cm-300dpi.png"
    canvas_57.save(out_57, dpi=(DPI, DPI))
    used_cm = max_y * 25.4 / DPI / 10.0
    print(
        f"OK 1 Sola Plancha (57x100 cm): {out_57.name} -> {sw_57}x{sh_100} px "
        f"(uso vertical real: {used_cm:.2f} cm, {qty} unidades derechas)"
    )

    # 2) Variante en 2 paños DTF UV de 50 x 57 cm (16 + 14 = 30 unidades)
    piece_rot = piece.rotate(90, expand=True)
    rw, rh = piece_rot.size
    uv_w = cm_to_px(50.0)
    uv_h = cm_to_px(57.0)
    cols_uv, rows_uv = 4, 4
    per_uv = cols_uv * rows_uv
    gap_uv_x = (uv_w - cols_uv * rw) // (cols_uv + 1)
    gap_uv_y = (uv_h - rows_uv * rh) // (rows_uv + 1)

    rem = qty
    part = 1
    while rem > 0:
        take = min(per_uv, rem)
        canvas_uv = Image.new("RGBA", (uv_w, uv_h), (0, 0, 0, 0))
        for idx in range(take):
            r = idx // cols_uv
            c = idx % cols_uv
            x = gap_uv_x + c * (rw + gap_uv_x)
            y = gap_uv_y + r * (rh + gap_uv_y)
            assert 0 <= x and x + rw <= uv_w
            assert 0 <= y and y + rh <= uv_h
            canvas_uv.paste(piece_rot, (x, y), piece_rot)
        out_uv = PNG_DIR / f"plancha-uv-globos-parte{part}-50x57cm-300dpi.png"
        canvas_uv.save(out_uv, dpi=(DPI, DPI))
        print(f"OK Paño UV 50x57 Parte {part}: {out_uv.name} -> {uv_w}x{uv_h} px ({take} unidades)")
        rem -= take
        part += 1


if __name__ == "__main__":
    svg_p, png_p, w_mm, h_mm = build_13_5cm_vector_and_png()
    build_sheets_30_units(png_p, qty=30)
