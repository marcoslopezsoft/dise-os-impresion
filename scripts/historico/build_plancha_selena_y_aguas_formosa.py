#!/usr/bin/env python3
"""
Arma la plancha DTF Textil combinada (300 DPI, RGBA transparente, 57 cm de ancho útil,
1.0 cm de margen de corte entre piezas) sumando a la media plancha de Selena (Hermano #2)
el pedido completo de Aguas de Formosa + Fútbol (20 piezas):

  - 1x Hermano de Selena, la Odontóloga #2 (24.93 x 28.94 cm — desde SVG vectorial puro)
  - 1x AF Aguas de Formosa MECÁNICA — Espalda completa (alto 28.00 cm, ancho proporcional ~25.63 cm)
  - 1x AF Aguas de Formosa MECÁNICA — Pecho (10.00 x 10.90 cm, sin bandera de manga)
  - 4x Camión IVECO Desobstrucción (30.00 x 15.31 cm — proporcional dentro de 30x25)
  - 4x Camión VW Desobstrucción (30.00 x 15.38 cm — proporcional dentro de 30x25)
  - 6x Logo Engranaje Sector Desobstrucción (10.00 x 11.00 cm)
  - 1x Jagger / Boca Juniors DTF prenda negra (alto 30.00 cm, ancho proporcional ~20.56 cm)
  - 1x Gonzalo Montiel 09/12/18 DTF sin fondo (alto 30.00 cm, ancho proporcional ~24.19 cm)
  - 1x Escudo oficial River Plate pecho (8.07 x 10.00 cm)
"""

import shutil
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
DISENO_DIR = ROOT / "diseño_individuales"
AF_MEC_DIR = DISENO_DIR / "aguas-formosa-mecanica"
AF_MEC_SVG = AF_MEC_DIR / "svg"
AF_MEC_PNG = AF_MEC_DIR / "png-300dpi"
TANDA2_TX = ROOT / "tanda-2" / "output" / "textil"
SCRATCH_DIR = Path(
    "/home/j4ckp0t/.gemini/antigravity-cli/brain/02c966b2-ba2e-4831-90d8-a2f5885985a6/scratch"
)

INKSCAPE = shutil.which("inkscape") or "/usr/bin/inkscape"
DPI = 300
PX_PER_CM = DPI / 2.54  # 118.110236...

SHEET_W_CM = 57.0
GAP_CM = 1.0  # Pequeño espacio limpio para recortar con tijera


def cm_to_px(cm: float) -> int:
    return int(round(cm * PX_PER_CM))


def build_pecho_af_mecanica() -> Path:
    """Construye el SVG vectorial puro de pecho AF Aguas de Formosa + MECÁNICA (10.0 x 10.9 cm)
    y lo exporta a PNG RGBA 300 DPI."""
    ns = {"svg": "http://www.w3.org/2000/svg"}
    ET.register_namespace("", "http://www.w3.org/2000/svg")

    pecho_tree = ET.parse(AF_MEC_SVG / "pecho-af-aguas-de-formosa.svg")
    pecho_root = pecho_tree.getroot()
    header_tree = ET.parse(AF_MEC_SVG / "espalda-header-af-mecanica.svg")
    header_root = header_tree.getroot()

    iso_af = pecho_root.find(".//svg:g[@id='isotipo-af']", ns)
    txt_af = pecho_root.find(".//svg:g[@id='texto-aguas-de-formosa']", ns)
    mec_g = header_root.find(".//svg:g[@id='header-mecanica']", ns)

    if iso_af is None or txt_af is None or mec_g is None:
        raise RuntimeError("No se encontraron las capas vectoriales base de AF Mecánica.")

    # Componer en viewBox 0 0 200 218 -> 100.00 x 109.00 mm (10.0 x 10.9 cm, igual a Desobstrucción 10x11)
    # #header-mecanica ocupa x=35..241 (centro=138, ancho=206), y=59..103 (alto=44).
    # Escalado a 0.87 -> ancho=179.2 (centrado en x=100 => tx = 100 - 138*0.87 = -20.06), y=164..202
    svg_out = AF_MEC_SVG / "pecho-af-mecanica.svg"
    new_root = ET.Element(
        "{http://www.w3.org/2000/svg}svg",
        {
            "width": "100.00mm",
            "height": "109.00mm",
            "viewBox": "0 0 200 218",
            "version": "1.1",
        },
    )
    top_wrap = ET.SubElement(new_root, "g", {"id": "bloque-af-aguas-de-formosa", "transform": "translate(0, -4)"})
    top_wrap.append(iso_af)
    top_wrap.append(txt_af)

    mec_wrap = ET.SubElement(
        new_root,
        "g",
        {"id": "bloque-mecanica", "transform": "translate(-20.06, 110.0) scale(0.87)"},
    )
    # Quitar el translate(0, 6) original de header-mecanica al incrustar
    mec_g.attrib["transform"] = "translate(0, 0)"
    mec_wrap.append(mec_g)

    ET.ElementTree(new_root).write(svg_out, encoding="utf-8", xml_declaration=True)

    # Exportar a 300 DPI exacto (10.00 x 10.90 cm -> 1181 x 1287 px)
    png_out = AF_MEC_PNG / "pecho-af-mecanica-10x11cm-300dpi.png"
    target_w = cm_to_px(10.0)
    target_h = cm_to_px(10.9)
    subprocess.run(
        [
            INKSCAPE,
            str(svg_out),
            "--export-type=png",
            f"--export-width={target_w}",
            f"--export-height={target_h}",
            f"--export-filename={png_out}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    # Asegurar metadato pHYs 300 DPI exacto
    im = Image.open(png_out).convert("RGBA")
    im.save(png_out, dpi=(DPI, DPI))
    print(f"OK pecho AF Mecánica: {png_out.name} ({im.width}x{im.height} px, {im.width/PX_PER_CM:.2f}x{im.height/PX_PER_CM:.2f} cm)")
    return png_out


def render_hermano_selena_25x30(tmpdir: Path) -> Path:
    """Renderiza Hermano de Selena #2 desde su SVG puro a la misma escala exacta de la tanda (25x30 proporcional)."""
    svg_path = DISENO_DIR / "svg" / "hermano-de-selena-la-odontologa.svg"
    root = ET.parse(svg_path).getroot()
    w_cm = float(root.attrib["width"].replace("mm", "")) / 10.0
    h_cm = float(root.attrib["height"].replace("mm", "")) / 10.0
    scale = min(25.0 / w_cm, 30.0 / h_cm)
    target_w = cm_to_px(w_cm * scale)
    target_h = cm_to_px(h_cm * scale)
    out_png = tmpdir / "hermano-selena-2.png"
    subprocess.run(
        [
            INKSCAPE,
            str(svg_path),
            "--export-type=png",
            f"--export-width={target_w}",
            f"--export-height={target_h}",
            f"--export-filename={out_png}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    im = Image.open(out_png).convert("RGBA")
    im.save(out_png, dpi=(DPI, DPI))
    print(f"OK Hermano Selena #2: {im.width}x{im.height} px ({im.width/PX_PER_CM:.2f}x{im.height/PX_PER_CM:.2f} cm)")
    return out_png


def maxrects_pack(items, sheet_w_px: int, gap_px: int, sort_key, heuristic: str):
    """Empaquetado 2D MaxRects en una sola plancha de ancho sheet_w_px, devolviendo (used_h_px, placements)."""
    ordered = sorted(items, key=sort_key)
    max_h = cm_to_px(250.0)
    free = [(gap_px, gap_px, sheet_w_px - 2 * gap_px, max_h - 2 * gap_px)]
    placed = []

    for name, w, h, can_rot, path in ordered:
        best = None
        cur_max_y = max((p[2] + p[4] for p in placed), default=gap_px)
        for fx, fy, fw, fh in free:
            opts = [(w, h, False)]
            if can_rot and w != h:
                opts.append((h, w, True))
            for pw, ph, rot in opts:
                if pw <= fw and ph <= fh:
                    new_max_y = max(cur_max_y, fy + ph)
                    short_side = min(fw - pw, fh - ph)
                    long_side = max(fw - pw, fh - ph)
                    area_fit = fw * fh - pw * ph
                    if heuristic == "min_h_bl":
                        score = (new_max_y, fy, fx, short_side)
                    elif heuristic == "min_h_bssf":
                        score = (new_max_y, short_side, long_side, fy, fx)
                    elif heuristic == "bl":
                        score = (fy, fx, short_side)
                    else:  # baf
                        score = (new_max_y, area_fit, fy, fx)
                    if best is None or score < best[0]:
                        best = (score, fx, fy, pw, ph, rot)
        if best is None:
            return None, None
        _, px, py, pw, ph, rot = best
        placed.append((name, px, py, pw, ph, rot, path))

        # Restar rectángulo ocupado + margen gap_px (en derecha y abajo, y también izquierda/arriba)
        # Como cada rectángulo libre se recorta con margen gap_px alrededor del bloque (px, py, pw, ph):
        bx1, by1, bx2, by2 = px - gap_px, py - gap_px, px + pw + gap_px, py + ph + gap_px
        new_free = []
        for fx, fy, fw, fh in free:
            fx2, fy2 = fx + fw, fy + fh
            if not (bx1 >= fx2 or bx2 <= fx or by1 >= fy2 or by2 <= fy):
                if bx1 > fx:
                    new_free.append((fx, fy, bx1 - fx, fh))
                if bx2 < fx2:
                    new_free.append((bx2, fy, fx2 - bx2, fh))
                if by1 > fy:
                    new_free.append((fx, fy, fw, by1 - fy))
                if by2 < fy2:
                    new_free.append((fx, by2, fw, fy2 - by2))
            else:
                new_free.append((fx, fy, fw, fh))
        # Eliminar rectángulos contenidos en otros
        pruned = []
        for i, r1 in enumerate(new_free):
            if r1[2] <= 0 or r1[3] <= 0:
                continue
            contained = False
            for j, r2 in enumerate(new_free):
                if i != j and r1[0] >= r2[0] and r1[1] >= r2[1] and r1[0] + r1[2] <= r2[0] + r2[2] and r1[1] + r1[3] <= r2[1] + r2[3]:
                    contained = True
                    break
            if not contained:
                pruned.append(r1)
        free = pruned

    used_h = max(p[2] + p[4] for p in placed) + gap_px
    return used_h, placed


def verify_no_overlaps(placed, sheet_w_px: int, sheet_h_px: int, gap_px: int):
    """Verifica estrictamente cero solapamientos y respeto de margen mínimo."""
    for i, (n1, x1, y1, w1, h1, _, _) in enumerate(placed):
        if x1 < 0 or y1 < 0 or x1 + w1 > sheet_w_px or y1 + h1 > sheet_h_px:
            raise RuntimeError(f"Fuera de límites: {n1}")
        for j in range(i + 1, len(placed)):
            n2, x2, y2, w2, h2, _, _ = placed[j]
            # Distancia mínima entre cajas
            dx = max(0, max(x1 - (x2 + w2), x2 - (x1 + w1)))
            dy = max(0, max(y1 - (y2 + h2), y2 - (y1 + h1)))
            if dx == 0 and dy == 0:
                raise RuntimeError(f"SOLAPAMIENTO entre {n1} y {n2}")
            if max(dx, dy) < gap_px - 2:
                raise RuntimeError(f"Margen insuficiente ({max(dx, dy)} px < {gap_px}) entre {n1} y {n2}")


def resize_to_height_cm(src_path: Path, target_h_cm: float, out_path: Path) -> Path:
    """Escala proporcionalmente un PNG RGBA a una altura exacta en cm (300 DPI) con filtro Lanczos."""
    im = Image.open(src_path).convert("RGBA")
    target_h_px = cm_to_px(target_h_cm)
    target_w_px = int(round(im.width * (target_h_px / im.height)))
    resized = im.resize((target_w_px, target_h_px), Image.Resampling.LANCZOS)
    resized.save(out_path, dpi=(DPI, DPI))
    print(
        f"OK escalado {src_path.name} -> {target_w_px}x{target_h_px} px "
        f"({target_w_px/PX_PER_CM:.2f}x{target_h_px/PX_PER_CM:.2f} cm)"
    )
    return out_path


def main():
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    pecho_mec_png = build_pecho_af_mecanica()

    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)
        hermano_png = render_hermano_selena_25x30(tmpdir)
        af_espalda_28 = resize_to_height_cm(
            AF_MEC_PNG / "espalda-completa-mecanica-30cm-300dpi.png",
            28.0,
            tmpdir / "af-mecanica-espalda-h28cm.png",
        )
        jagger_30 = resize_to_height_cm(
            DISENO_DIR / "jagger-boca" / "png-300dpi" / "jagger-boca-remera-negra-26x38cm-300dpi.png",
            30.0,
            tmpdir / "jagger-boca-h30cm.png",
        )
        montiel_30 = resize_to_height_cm(
            DISENO_DIR / "montiel-river" / "png-300dpi" / "montiel-river-dtf-sin-fondo-26x32cm-300dpi.png",
            30.0,
            tmpdir / "montiel-river-091218-h30cm.png",
        )
        escudo_river = DISENO_DIR / "montiel-river" / "png-300dpi" / "escudo-river-pecho-10cm-300dpi.png"

        specs = [
            ("Hermano-Selena-2", hermano_png, 1, False),
            ("AF-Mecanica-Espalda-h28", af_espalda_28, 1, True),
            ("AF-Mecanica-Pecho", pecho_mec_png, 1, True),
            ("AF-Camion-VW", TANDA2_TX / "af-camion-vw-desobstruccion-30cm-300dpi.png", 4, True),
            ("AF-Camion-IVECO", TANDA2_TX / "af-camion-iveco-desobstruccion-30cm-300dpi.png", 4, True),
            ("AF-Logo-Desobstruccion", TANDA2_TX / "af-engranaje-desobstruccion-10x11cm-300dpi.png", 6, True),
            ("Jagger-Boca-h30", jagger_30, 1, True),
            ("Montiel-River-091218-h30", montiel_30, 1, True),
            ("Escudo-River-Pecho", escudo_river, 1, True),
        ]

        items = []
        for name, path, qty, can_rot in specs:
            if not path.exists():
                raise FileNotFoundError(f"Falta archivo: {path}")
            im = Image.open(path)
            for idx in range(1, qty + 1):
                label = f"{name}#{idx}" if qty > 1 else name
                items.append((label, im.width, im.height, can_rot, path))

        sheet_w_px = cm_to_px(SHEET_W_CM)
        gap_px = cm_to_px(GAP_CM)

        sort_keys = [
            ("area_desc", lambda r: (-r[1] * r[2], -max(r[1], r[2]), r[0])),
            ("maxside_desc", lambda r: (-max(r[1], r[2]), -r[1] * r[2], r[0])),
            ("height_desc", lambda r: (-r[2], -r[1], r[0])),
            ("width_desc", lambda r: (-r[1], -r[2], r[0])),
            ("perim_desc", lambda r: (-(r[1] + r[2]), -r[1] * r[2], r[0])),
        ]
        heuristics = ["min_h_bl", "min_h_bssf", "bl", "baf"]

        best_res = None
        for sk_name, sk in sort_keys:
            for heur in heuristics:
                h_px, pl = maxrects_pack(items, sheet_w_px, gap_px, sk, heur)
                if h_px is not None:
                    if best_res is None or h_px < best_res[0]:
                        best_res = (h_px, pl, sk_name, heur)

        used_h_px, placed, best_sk, best_heur = best_res
        used_h_cm = used_h_px / PX_PER_CM
        verify_no_overlaps(placed, sheet_w_px, used_h_px, gap_px)
        print(f"\nMejor empaquetado ({best_sk} / {best_heur}): 57.00 x {used_h_cm:.2f} cm ({len(placed)} piezas)")

        canvas = Image.new("RGBA", (sheet_w_px, used_h_px), (0, 0, 0, 0))
        img_cache = {}
        for name, x, y, w, h, rot, path in placed:
            key = (path, rot)
            if key not in img_cache:
                im = Image.open(path).convert("RGBA")
                if rot:
                    im = im.rotate(90, expand=True)
                img_cache[key] = im
            canvas.alpha_composite(img_cache[key], (x, y))
            rot_txt = " [rot 90°]" if rot else ""
            print(
                f"  - {name:26s}: pos=({x/PX_PER_CM:5.1f}, {y/PX_PER_CM:5.1f}) cm "
                f"| {w/PX_PER_CM:5.2f}x{h/PX_PER_CM:5.2f} cm{rot_txt}"
            )

        # Eliminar planchas Parte 2 anteriores para evitar imprimir duplicados
        for old_p2 in DISENO_DIR.glob("plancha-selena-parte2-*.png"):
            old_p2.unlink()
            print(f"\nEliminada plancha Parte 2 anterior: {old_p2.name}")

        out_name = f"plancha-selena-parte2-aguas-formosa-futbol-57x{round(used_h_cm)}cm-300dpi.png"
        out_path = DISENO_DIR / out_name
        canvas.save(out_path, dpi=(DPI, DPI))
        print(
            f"\nGUARDADO: {out_path}\n"
            f"  Dimensiones: {canvas.width}x{canvas.height} px | 57.00 x {used_h_cm:.2f} cm | 300 DPI | RGBA"
            f" | {out_path.stat().st_size / 1024 / 1024:.2f} MB"
        )

        # Preview sobre fondo oscuro (para ver tanto los diseños blancos como los colores) + guías de corte sutiles
        prev_w = 900
        prev_h = int(round(prev_w * canvas.height / canvas.width))
        scale_p = prev_w / canvas.width
        prev_fg = canvas.resize((prev_w, prev_h), Image.Resampling.LANCZOS)
        prev_bg = Image.new("RGBA", (prev_w, prev_h), (34, 36, 42, 255))
        draw = ImageDraw.Draw(prev_bg)
        for name, x, y, w, h, rot, _ in placed:
            rx1, ry1 = int(x * scale_p), int(y * scale_p)
            rx2, ry2 = int((x + w) * scale_p), int((y + h) * scale_p)
            draw.rectangle([rx1, ry1, rx2, ry2], outline=(90, 100, 120, 180), width=1)
        prev_bg.alpha_composite(prev_fg)
        prev_bg.convert("RGB").save(SCRATCH_DIR / "preview_plancha_combinada.jpg", quality=92)

        # Preview en zoom del nuevo pecho AF Mecánica sobre fondo oscuro
        pm = Image.open(pecho_mec_png).convert("RGBA")
        pm_bg = Image.new("RGBA", (pm.width + 80, pm.height + 80), (22, 22, 25, 255))
        pm_bg.alpha_composite(pm, (40, 40))
        pm_bg.thumbnail((700, 700))
        pm_bg.convert("RGB").save(SCRATCH_DIR / "preview_pecho_af_mecanica.jpg", quality=95)


if __name__ == "__main__":
    main()
