#!/usr/bin/env python3
"""
Arma el pedido completo definitivo de 24 piezas en EXACTAMENTE 2 planchas DTF Textil
de 1 metro (57.00 x 100.00 cm c/u, 6732 x 11811 px @ 300 DPI, RGBA transparente)
con margen de corte de 3.5 mm entre imágenes y cero solapamientos:

  - 7x Selena, la Odontóloga (Mamá, Cuñada, Novio, Papá, Hermana, Hermano #1 y #2 — 25x30 proporcional desde SVG puro)
  - 1x AF Aguas de Formosa MECÁNICA — Espalda completa (alto 28.00 cm proporcional)
  - 1x AF Aguas de Formosa MECÁNICA — Pecho (10.00 x 10.90 cm, sin bandera)
  - 3x Camión VW Desobstrucción (ancho 27.50 cm proporcional)
  - 3x Camión IVECO Desobstrucción (ancho 27.50 cm proporcional)
  - 6x Logo Engranaje Sector Desobstrucción (10.00 x 11.00 cm)
  - 1x Jagger / Boca Juniors DTF prenda negra (alto 30.00 cm proporcional)
  - 1x Gonzalo Montiel 09/12/18 DTF sin fondo (alto 30.00 cm proporcional)
  - 1x Escudo oficial River Plate pecho (8.07 x 10.00 cm)
"""

import random
import shutil
import subprocess
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET

from PIL import Image, ImageDraw

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
DISENO_DIR = ROOT / "diseño_individuales"
AF_MEC_PNG = DISENO_DIR / "aguas-formosa-mecanica" / "png-300dpi"
TANDA2_TX = ROOT / "tanda-2" / "output" / "textil"
SCRATCH_DIR = Path(
    "/home/j4ckp0t/.gemini/antigravity-cli/brain/02c966b2-ba2e-4831-90d8-a2f5885985a6/scratch"
)

INKSCAPE = shutil.which("inkscape") or "/usr/bin/inkscape"
DPI = 300
PX_PER_CM = DPI / 2.54  # 118.110236...

SHEET_W_CM = 57.0
SHEET_H_CM = 100.0
GAP_CM = 0.35  # 3.5 mm de margen limpio para cortar con tijera


def cm_to_px(cm: float) -> int:
    return int(round(cm * PX_PER_CM))


def render_svg_25x30(svg_path: Path, out_png: Path) -> Path:
    root = ET.parse(svg_path).getroot()
    w_cm = float(root.attrib["width"].replace("mm", "")) / 10.0
    h_cm = float(root.attrib["height"].replace("mm", "")) / 10.0
    scale = min(25.0 / w_cm, 30.0 / h_cm)
    target_w = cm_to_px(w_cm * scale)
    target_h = cm_to_px(h_cm * scale)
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
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    im.save(out_png, dpi=(DPI, DPI))
    return out_png


def prep_png(src_path: Path, out_png: Path, target_h_cm: float = None, target_w_cm: float = None) -> Path:
    im = Image.open(src_path).convert("RGBA")
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    if target_h_cm is not None:
        th = cm_to_px(target_h_cm)
        tw = int(round(im.width * (th / im.height)))
        im = im.resize((tw, th), Image.Resampling.LANCZOS)
    elif target_w_cm is not None:
        tw = cm_to_px(target_w_cm)
        th = int(round(im.height * (tw / im.width)))
        im = im.resize((tw, th), Image.Resampling.LANCZOS)
    im.save(out_png, dpi=(DPI, DPI))
    return out_png


def pack_2bins_px(ordered, sheet_w_px: int, sheet_h_px: int, gap_px: int):
    bins = [
        {"free": [(gap_px, gap_px, sheet_w_px - 2 * gap_px, sheet_h_px - 2 * gap_px)], "placed": []},
        {"free": [(gap_px, gap_px, sheet_w_px - 2 * gap_px, sheet_h_px - 2 * gap_px)], "placed": []},
    ]
    for name, iw, ih, path in ordered:
        best = None
        for bi, b in enumerate(bins):
            for fx, fy, fw, fh in b["free"]:
                for pw, ph, rot in ((iw, ih, False), (ih, iw, True)):
                    if pw <= fw and ph <= fh:
                        ss = min(fw - pw, fh - ph)
                        ls = max(fw - pw, fh - ph)
                        sc = (ss, ls, fy, fx, bi)
                        if best is None or sc < best[0]:
                            best = (sc, bi, fx, fy, pw, ph, rot)
        if best is None:
            return None
        _, bi, px, py, pw, ph, rot = best
        b = bins[bi]
        b["placed"].append((name, px, py, pw, ph, rot, path))

        bx1, by1, bx2, by2 = px - gap_px, py - gap_px, px + pw + gap_px, py + ph + gap_px
        nf = []
        for fx, fy, fw, fh in b["free"]:
            fx2, fy2 = fx + fw, fy + fh
            if not (bx1 >= fx2 or bx2 <= fx or by1 >= fy2 or by2 <= fy):
                if bx1 > fx:
                    nf.append((fx, fy, bx1 - fx, fh))
                if bx2 < fx2:
                    nf.append((bx2, fy, fx2 - bx2, fh))
                if by1 > fy:
                    nf.append((fx, fy, fw, by1 - fy))
                if by2 < fy2:
                    nf.append((fx, by2, fw, fy2 - by2))
            else:
                nf.append((fx, fy, fw, fh))
        pruned = []
        for i, r1 in enumerate(nf):
            if r1[2] <= 2 or r1[3] <= 2:
                continue
            if not any(
                i != j
                and r1[0] >= r2[0]
                and r1[1] >= r2[1]
                and r1[0] + r1[2] <= r2[0] + r2[2]
                and r1[1] + r1[3] <= r2[1] + r2[3]
                for j, r2 in enumerate(nf)
            ):
                pruned.append(r1)
        b["free"] = pruned

    h0 = max((p[2] + p[4] for p in bins[0]["placed"]), default=0) + gap_px
    h1 = max((p[2] + p[4] for p in bins[1]["placed"]), default=0) + gap_px
    return h0, h1, bins


def verify_sheet(placed, sheet_w_px: int, sheet_h_px: int, gap_px: int, label: str):
    for i, (n1, x1, y1, w1, h1, _, _) in enumerate(placed):
        if x1 < 0 or y1 < 0 or x1 + w1 > sheet_w_px or y1 + h1 > sheet_h_px:
            raise RuntimeError(f"[{label}] Fuera de límites: {n1}")
        for j in range(i + 1, len(placed)):
            n2, x2, y2, w2, h2, _, _ = placed[j]
            dx = max(0, max(x1 - (x2 + w2), x2 - (x1 + w1)))
            dy = max(0, max(y1 - (y2 + h2), y2 - (y1 + h1)))
            if dx == 0 and dy == 0:
                raise RuntimeError(f"[{label}] SOLAPAMIENTO entre {n1} y {n2}")
            if max(dx, dy) < gap_px - 2:
                raise RuntimeError(f"[{label}] Margen insuficiente ({max(dx, dy)} px) entre {n1} y {n2}")


def main():
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    sheet_w_px = cm_to_px(SHEET_W_CM)
    sheet_h_px = cm_to_px(SHEET_H_CM)
    gap_px = cm_to_px(GAP_CM)

    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)

        # 1) Renderizar las 7 piezas de Selena, la Odontóloga
        selena_specs = [
            ("Selena-Mama", DISENO_DIR / "svg" / "mama-de-selena-la-odontologa.svg", 1),
            ("Selena-Cunada", DISENO_DIR / "svg" / "cunada-de-selena-la-odontologa.svg", 1),
            ("Selena-Novio", DISENO_DIR / "svg" / "novio-de-selena-la-odontologa.svg", 1),
            ("Selena-Papa", DISENO_DIR / "svg" / "papa-de-selena-la-odontologa.svg", 1),
            ("Selena-Hermana", DISENO_DIR / "svg" / "hermana-de-selena-la-odontologa.svg", 1),
            ("Selena-Hermano", DISENO_DIR / "svg" / "hermano-de-selena-la-odontologa.svg", 2),
        ]
        items = []
        for name, svg_p, qty in selena_specs:
            png_p = render_svg_25x30(svg_p, tmpdir / f"{name}.png")
            im = Image.open(png_p)
            for idx in range(1, qty + 1):
                lbl = f"{name}#{idx}" if qty > 1 else name
                items.append((lbl, im.width, im.height, png_p))

        # 2) Preparar el resto de piezas con trim limpio y medidas exactas de Opción 2
        other_specs = [
            ("AF-Mec-Espalda-h28", AF_MEC_PNG / "espalda-completa-mecanica-30cm-300dpi.png", 1, 28.0, None),
            ("AF-Mec-Pecho", AF_MEC_PNG / "pecho-af-mecanica-10x11cm-300dpi.png", 1, None, None),
            ("AF-Camion-VW-27.5cm", TANDA2_TX / "af-camion-vw-desobstruccion-30cm-300dpi.png", 3, None, 27.5),
            ("AF-Camion-IVECO-27.5cm", TANDA2_TX / "af-camion-iveco-desobstruccion-30cm-300dpi.png", 3, None, 27.5),
            ("AF-Logo-Desob", TANDA2_TX / "af-engranaje-desobstruccion-10x11cm-300dpi.png", 6, None, None),
            ("Jagger-Boca-h30", DISENO_DIR / "jagger-boca" / "png-300dpi" / "jagger-boca-remera-negra-26x38cm-300dpi.png", 1, 30.0, None),
            ("Montiel-091218-h30", DISENO_DIR / "montiel-river" / "png-300dpi" / "montiel-river-dtf-sin-fondo-26x32cm-300dpi.png", 1, 30.0, None),
            ("Escudo-River-Pecho", DISENO_DIR / "montiel-river" / "png-300dpi" / "escudo-river-pecho-10cm-300dpi.png", 1, None, None),
        ]
        for name, src_p, qty, th, tw in other_specs:
            png_p = prep_png(src_p, tmpdir / f"{name}.png", target_h_cm=th, target_w_cm=tw)
            im = Image.open(png_p)
            for idx in range(1, qty + 1):
                lbl = f"{name}#{idx}" if qty > 1 else name
                items.append((lbl, im.width, im.height, png_p))

        # 3) Buscar mejor empaquetado exacto en 2 planchas de 57x100 cm
        rng = random.Random(11)
        orders = [
            sorted(items, key=lambda x: (-x[1] * x[2], -max(x[1], x[2]))),
            sorted(items, key=lambda x: (-max(x[1], x[2]), -x[1] * x[2])),
        ]
        for _ in range(350):
            big = [x for x in items if (x[1] / PX_PER_CM) * (x[2] / PX_PER_CM) > 350]
            small = [x for x in items if (x[1] / PX_PER_CM) * (x[2] / PX_PER_CM) <= 350]
            rng.shuffle(big)
            rng.shuffle(small)
            orders.append(big + small)

        best = None
        for ord_i in orders:
            res = pack_2bins_px(ord_i, sheet_w_px, sheet_h_px, gap_px)
            if res is not None:
                if best is None or (res[0] + res[1]) < (best[0] + best[1]):
                    best = res

        if best is None:
            raise RuntimeError("No se encontró empaquetado válido en 2x100cm.")

        h0_px, h1_px, bins = best
        print(
            f"\nEMPAQUETADO EXITOSO (24 piezas, gap {GAP_CM*10:.1f} mm):\n"
            f"  Plancha 1: 57.00 x {h0_px/PX_PER_CM:.2f} cm ({len(bins[0]['placed'])} piezas)\n"
            f"  Plancha 2: 57.00 x {h1_px/PX_PER_CM:.2f} cm ({len(bins[1]['placed'])} piezas)"
        )

        # Limpiar planchas anteriores de Selena/Aguas para evitar confusiones en imprenta
        for pattern in ("plancha-selena-*.png", "plancha-1-de-2-*.png", "plancha-2-de-2-*.png"):
            for old_f in DISENO_DIR.glob(pattern):
                old_f.unlink()
                print(f"Eliminada plancha anterior: {old_f.name}")

        img_cache = {}
        for idx, b in enumerate(bins, start=1):
            placed = b["placed"]
            verify_sheet(placed, sheet_w_px, sheet_h_px, gap_px, f"Plancha-{idx}")
            canvas = Image.new("RGBA", (sheet_w_px, sheet_h_px), (0, 0, 0, 0))
            print(f"\n--- Plancha {idx} de 2 (57.00 x 100.00 cm | {len(placed)} piezas) ---")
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
                    f"  - {name:24s}: pos=({x/PX_PER_CM:5.2f}, {y/PX_PER_CM:5.2f}) cm "
                    f"| {w/PX_PER_CM:5.2f}x{h/PX_PER_CM:5.2f} cm{rot_txt}"
                )

            out_path = DISENO_DIR / f"plancha-{idx}-de-2-57x100cm-300dpi.png"
            canvas.save(out_path, dpi=(DPI, DPI))
            print(
                f"GUARDADO: {out_path.name} ({canvas.width}x{canvas.height} px, "
                f"{out_path.stat().st_size / 1024 / 1024:.2f} MB)"
            )

            # Preview visual sobre fondo oscuro con guías de corte sutiles
            prev_w = 850
            prev_h = int(round(prev_w * sheet_h_px / sheet_w_px))
            sc = prev_w / sheet_w_px
            fg = canvas.resize((prev_w, prev_h), Image.Resampling.LANCZOS)
            bg = Image.new("RGBA", (prev_w, prev_h), (34, 36, 42, 255))
            draw = ImageDraw.Draw(bg)
            for _, x, y, w, h, _, _ in placed:
                draw.rectangle(
                    [int(x * sc), int(y * sc), int((x + w) * sc), int((y + h) * sc)],
                    outline=(95, 110, 135, 180),
                    width=1,
                )
            bg.alpha_composite(fg)
            bg.convert("RGB").save(SCRATCH_DIR / f"preview_plancha_{idx}_de_2.jpg", quality=92)


if __name__ == "__main__":
    main()
