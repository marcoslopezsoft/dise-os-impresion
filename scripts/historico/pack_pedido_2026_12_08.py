#!/usr/bin/env python3
"""
Empaqueta el pedido DTF Textil 2026-12-08 (Miriam Alvarez) en:
  1) Plancha completa (22 piezas): `plancha-completa-22uds-57x100cm-300dpi.png` (57.00 x 100.00 cm)
  2) Opción Medio Metro (16 piezas: todo lo no-body + 1 unidad de c/u 13/15/18 cm):
     `plancha-opcion-medio-metro-16uds-57x50cm-300dpi.png` (57.00 x 50.00 cm)
Además evalúa e imprime la altura de la alternativa medio metro (2x13 + 2x15 sin 18 cm = 18 piezas)
y genera previews de inspección visual de todas las piezas y planchas.
"""

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
PEDIDO_DIR = ROOT / "diseño_individuales" / "pedido-2026-12-08"
PNG_DIR = PEDIDO_DIR / "png-300dpi"
SCRATCH_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/edb4c3c3-8670-4027-aa40-bacd4324b856/scratch/previews")

DPI = 300
PX_PER_CM = DPI / 2.54
SHEET_W_CM = 57.0
SHEET_W_PX = int(round(SHEET_W_CM * PX_PER_CM))  # 6732 px
HALF_H_PX = int(round(50.0 * PX_PER_CM))         # 5906 px
FULL_H_PX = int(round(100.0 * PX_PER_CM))        # 11811 px
GAP_CM = 0.40
GAP_PX = int(round(GAP_CM * PX_PER_CM))          # 47 px


def load_cropped(path: Path) -> Image.Image:
    if not path.exists():
        raise FileNotFoundError(f"Falta pieza: {path}")
    im = Image.open(path).convert("RGBA")
    bb = im.getbbox()
    if bb and bb != (0, 0, im.width, im.height):
        im = im.crop(bb)
    return im


def pack_single_bin(
    pieces: list[tuple[str, int, int, Image.Image]],
    sheet_w: int,
    max_h: int,
    gap: int,
    sort_key,
    score_mode: str,
) -> tuple[int, list[tuple[str, int, int, int, int, bool, Image.Image]]] | None:
    ordered = sorted(pieces, key=sort_key, reverse=True)
    free = [(gap, gap, sheet_w - 2 * gap, max_h - 2 * gap)]
    placed = []
    for label, iw, ih, im in ordered:
        best = None
        for fx, fy, fw, fh in free:
            for rot_idx, (pw, ph, rot) in enumerate(((iw, ih, False), (ih, iw, True))):
                if pw <= fw and ph <= fh:
                    if score_mode == "y_bssf":
                        sc = (fy + ph, min(fw - pw, fh - ph), rot_idx, fx)
                    elif score_mode == "bl":
                        sc = (fy, fx, fy + ph, rot_idx)
                    elif score_mode == "bssf":
                        sc = (min(fw - pw, fh - ph), max(fw - pw, fh - ph), fy, rot_idx)
                    else:
                        sc = (fw * fh - pw * ph, fy, fx, rot_idx)
                    if best is None or sc < best[0]:
                        best = (sc, fx, fy, pw, ph, rot)
        if best is None:
            return None
        _, px, py, pw, ph, rot = best
        placed.append((label, px, py, pw, ph, rot, im))
        bx1, by1, bx2, by2 = px - gap, py - gap, px + pw + gap, py + ph + gap
        nf = []
        for fx, fy, fw, fh in free:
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
        free = [
            a
            for i, a in enumerate(nf)
            if a[2] > 0
            and a[3] > 0
            and not any(
                i != j
                and a[0] >= b[0]
                and a[1] >= b[1]
                and a[0] + a[2] <= b[0] + b[2]
                and a[1] + a[3] <= b[1] + b[3]
                for j, b in enumerate(nf)
            )
        ]
    used_h = max(py + ph for _, _, py, _, ph, _, _ in placed) + gap
    return used_h, placed


def best_pack_1bin(
    pieces: list[tuple[str, int, int, Image.Image]],
    sheet_w: int = SHEET_W_PX,
    max_h: int = FULL_H_PX,
    gap: int = GAP_PX,
) -> tuple[int, list[tuple[str, int, int, int, int, bool, Image.Image]]]:
    sort_keys = [
        lambda x: (max(x[1], x[2]), x[1] * x[2]),
        lambda x: (x[1] * x[2], max(x[1], x[2])),
        lambda x: (x[1] + x[2], x[1] * x[2]),
        lambda x: (min(x[1], x[2]), max(x[1], x[2])),
        lambda x: (x[2], x[1]),
    ]
    best_res = None
    for sk in sort_keys:
        for mode in ("y_bssf", "bl", "bssf", "baf"):
            res = pack_single_bin(pieces, sheet_w, max_h, gap, sk, mode)
            if res is not None:
                if best_res is None or res[0] < best_res[0]:
                    best_res = res
    if best_res is None:
        raise RuntimeError(f"Las {len(pieces)} piezas no caben en 57 x {max_h/PX_PER_CM:.1f} cm")
    return best_res


def render_and_verify_sheet(
    placed: list[tuple[str, int, int, int, int, bool, Image.Image]],
    canvas_h_px: int,
    used_h_px: int,
    out_path: Path,
    preview_path: Path,
) -> None:
    canvas = Image.new("RGBA", (SHEET_W_PX, canvas_h_px), (0, 0, 0, 0))
    occ_alpha = np.zeros((canvas_h_px, SHEET_W_PX), dtype=np.uint8)

    for i, (l1, x1, y1, w1, h1, _, _) in enumerate(placed):
        assert x1 >= GAP_PX and y1 >= GAP_PX and x1 + w1 <= SHEET_W_PX - GAP_PX and y1 + h1 <= canvas_h_px - GAP_PX, (
            f"{l1} fuera de límites"
        )
        for l2, x2, y2, w2, h2, _, _ in placed[i + 1 :]:
            assert x1 + w1 <= x2 or x2 + w2 <= x1 or y1 + h1 <= y2 or y2 + h2 <= y1, (
                f"Colisión de cajas entre {l1} y {l2}"
            )

    for label, px, py, pw, ph, rot, im in placed:
        piece = im.transpose(Image.Transpose.ROTATE_90) if rot else im
        assert piece.size == (pw, ph)
        a_np = (np.asarray(piece.getchannel("A")) > 0).astype(np.uint8)
        assert not np.any((occ_alpha[py : py + ph, px : px + pw] > 0) & (a_np > 0)), f"Colisión alfa en {label}"
        occ_alpha[py : py + ph, px : px + pw] |= a_np
        canvas.alpha_composite(piece, (px, py))

    canvas.save(out_path, dpi=(DPI, DPI))

    scale_prev = 0.16
    pw_prev = int(round(SHEET_W_PX * scale_prev))
    ph_prev = int(round(canvas_h_px * scale_prev))
    bg = Image.new("RGBA", (pw_prev, ph_prev), (34, 37, 42, 255))
    bg.alpha_composite(canvas.resize((pw_prev, ph_prev), Image.Resampling.LANCZOS))
    dr = ImageDraw.Draw(bg)
    for num, (label, px, py, pw, ph, rot, _) in enumerate(placed, start=1):
        rx0, ry0 = int(px * scale_prev), int(py * scale_prev)
        rx1, ry1 = int((px + pw) * scale_prev), int((py + ph) * scale_prev)
        dr.rectangle([rx0, ry0, rx1, ry1], outline=(0, 215, 185, 220), width=2)
        dr.rectangle([rx0, ry0, min(rx1, rx0 + 185), ry0 + 16], fill=(0, 0, 0, 195))
        dr.text((rx0 + 4, ry0 + 2), f"{num}. {label[:22]}{' [R]' if rot else ''}", fill=(255, 235, 80, 255))

    free_bot_cm = (canvas_h_px - GAP_PX - used_h_px) / PX_PER_CM
    if free_bot_cm > 2.5:
        fy0 = int(used_h_px * scale_prev)
        fy1 = int((canvas_h_px - GAP_PX) * scale_prev)
        fx0 = int(GAP_PX * scale_prev)
        fx1 = int((SHEET_W_PX - GAP_PX) * scale_prev)
        dr.rectangle([fx0, fy0, fx1, fy1], outline=(255, 165, 60, 230), width=2)
        dr.text((fx0 + 8, fy0 + 8), f"Libre abajo: 56.2 x {free_bot_cm:.1f} cm", fill=(255, 190, 90, 255))

    bg.convert("RGB").save(preview_path)


def expand_specs(specs: list[tuple[str, Path, int]]) -> list[tuple[str, int, int, Image.Image]]:
    pieces = []
    for label, path, qty in specs:
        im = load_cropped(path)
        for i in range(1, qty + 1):
            tag = f"{label} #{i}" if qty > 1 else label
            pieces.append((tag, im.width, im.height, im))
    return pieces


def build_individual_previews() -> None:
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    bg_dark = (24, 26, 29)

    # 1) X PARTY CLUB sobre fondo negro/oscuro
    xpc = Image.open(PNG_DIR / "manga-x-party-club-8cm-300dpi.png").convert("RGBA")
    p_xpc = Image.new("RGB", (xpc.width + 120, xpc.height + 120), (16, 17, 20))
    p_xpc.paste(xpc, (60, 60), xpc)
    p_xpc.save(SCRATCH_DIR / "preview_x_party_club_dark.png")

    # 2) Nombres Federico y Morena (blanco sobre oscuro + negro sobre claro)
    fb = Image.open(PNG_DIR / "body-nombre-federico-blanco-5cm-300dpi.png").convert("RGBA")
    fn = Image.open(PNG_DIR / "body-nombre-federico-negro-5cm-300dpi.png").convert("RGBA")
    mb = Image.open(PNG_DIR / "body-nombre-morena-blanco-5cm-300dpi.png").convert("RGBA")
    mn = Image.open(PNG_DIR / "body-nombre-morena-negro-5cm-300dpi.png").convert("RGBA")
    nw = max(fb.width, mb.width) + 100
    nh_top = fb.height + mb.height + 90
    nh_bot = fn.height + mn.height + 90
    p_names = Image.new("RGB", (nw, nh_top + nh_bot), bg_dark)
    p_names.paste((245, 245, 245), (0, nh_top, nw, nh_top + nh_bot))
    p_names.paste(fb, (50, 30), fb)
    p_names.paste(mb, (50, 60 + fb.height), mb)
    p_names.paste(fn, (50, nh_top + 30), fn)
    p_names.paste(mn, (50, nh_top + 60 + fn.height), mn)
    p_names.save(SCRATCH_DIR / "preview_nombres_federico_morena.png")

    # 3) Kit Vialidad Nacional / New Holland modificado sobre negro
    vp = Image.open(PNG_DIR / "pecho-vialidad-nacional-8cm-300dpi.png").convert("RGBA")
    vb = Image.open(PNG_DIR / "manga-bandera-argentina-7cm-300dpi.png").convert("RGBA")
    vh = Image.open(PNG_DIR / "espalda-header-vialidad-nacional-12x9cm-300dpi.png").convert("RGBA")
    ve = Image.open(PNG_DIR / "espalda-vialidad-newholland-sin-b95b-25cm-300dpi.png").convert("RGBA")
    right_w = ve.width
    left_w = max(vp.width, vb.width, vh.width) + 80
    total_h = max(ve.height + 80, vp.height + vb.height + vh.height + 160)
    p_vial = Image.new("RGB", (left_w + right_w + 80, total_h), (16, 17, 20))
    p_vial.paste(vp, (40, 40), vp)
    p_vial.paste(vb, (40, 80 + vp.height), vb)
    p_vial.paste(vh, (40, 120 + vp.height + vb.height), vh)
    p_vial.paste(ve, (left_w + 40, 40), ve)
    p_vial.thumbnail((1600, 1600))
    p_vial.save(SCRATCH_DIR / "preview_vialidad_kit_dark.png")

    # 4) Bodies Navidad sobre rojo oscuro (#B01018) + Año Nuevo sobre gris oscuro (#181A1D)
    bnav = Image.open(PNG_DIR / "body-mi-primera-navidad-18cm-300dpi.png").convert("RGBA")
    ban = Image.open(PNG_DIR / "body-mi-primer-ano-nuevo-18cm-300dpi.png").convert("RGBA")
    bh = max(bnav.height, ban.height) + 80
    bw = bnav.width + ban.width + 120
    p_bod = Image.new("RGB", (bw, bh), bg_dark)
    p_bod.paste((176, 16, 24), (0, 0, bnav.width + 60, bh))
    p_bod.paste(bnav, (30, 40), bnav)
    p_bod.paste(ban, (bnav.width + 90, 40), ban)
    p_bod.thumbnail((1600, 1600))
    p_bod.save(SCRATCH_DIR / "preview_bodies_check.png")


def main() -> None:
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    for old in PNG_DIR.glob("plancha-*.png"):
        old.unlink()

    non_body_specs = [
        ("Manga X PARTY CLUB 8cm", PNG_DIR / "manga-x-party-club-8cm-300dpi.png", 2),
        ("Federico blanco 5cm", PNG_DIR / "body-nombre-federico-blanco-5cm-300dpi.png", 1),
        ("Federico negro 5cm", PNG_DIR / "body-nombre-federico-negro-5cm-300dpi.png", 1),
        ("Morena blanco 5cm", PNG_DIR / "body-nombre-morena-blanco-5cm-300dpi.png", 1),
        ("Morena negro 5cm", PNG_DIR / "body-nombre-morena-negro-5cm-300dpi.png", 1),
        ("Vialidad Pecho 8cm", PNG_DIR / "pecho-vialidad-nacional-8cm-300dpi.png", 1),
        ("Manga Bandera Arg 7cm", PNG_DIR / "manga-bandera-argentina-7cm-300dpi.png", 1),
        ("Vialidad Espalda 12x9", PNG_DIR / "espalda-header-vialidad-nacional-12x9cm-300dpi.png", 1),
        ("New Holland Retro 25cm", PNG_DIR / "espalda-vialidad-newholland-sin-b95b-25cm-300dpi.png", 1),
    ]

    bodies_full_specs = [
        ("Body Navidad 18cm", PNG_DIR / "body-mi-primera-navidad-18cm-300dpi.png", 2),
        ("Body Ano Nuevo 18cm", PNG_DIR / "body-mi-primer-ano-nuevo-18cm-300dpi.png", 2),
        ("Body Navidad 15cm", PNG_DIR / "body-mi-primera-navidad-15cm-300dpi.png", 2),
        ("Body Ano Nuevo 15cm", PNG_DIR / "body-mi-primer-ano-nuevo-15cm-300dpi.png", 2),
        ("Body Navidad 13cm", PNG_DIR / "body-mi-primera-navidad-13cm-300dpi.png", 2),
        ("Body Ano Nuevo 13cm", PNG_DIR / "body-mi-primer-ano-nuevo-13cm-300dpi.png", 2),
    ]

    # 1) Plancha completa (22 piezas -> 57 x 100 cm)
    pieces_22 = expand_specs(non_body_specs + bodies_full_specs)
    used_22, placed_22 = best_pack_1bin(pieces_22, SHEET_W_PX, FULL_H_PX, GAP_PX)
    out_full = PNG_DIR / "plancha-completa-22uds-57x100cm-300dpi.png"
    render_and_verify_sheet(
        placed_22, FULL_H_PX, used_22, out_full, SCRATCH_DIR / "preview_plancha_completa_1m.png"
    )
    print(
        f"=== PLANCHA COMPLETA (22 piezas -> 57.00 x 100.00 cm) ===\n"
        f"  Archivo: {out_full.name}\n"
        f"  Ocupado: {used_22/PX_PER_CM:.2f} cm | Libre abajo: {(FULL_H_PX - used_22)/PX_PER_CM:.2f} cm"
    )
    for idx, (lbl, px, py, pw, ph, rot, _) in enumerate(placed_22, start=1):
        print(f"    {idx:2d}. {lbl:28s} @ ({px/PX_PER_CM:5.2f},{py/PX_PER_CM:5.2f}) tam=({pw/PX_PER_CM:5.2f}x{ph/PX_PER_CM:5.2f}) cm{' [rot90]' if rot else ''}")

    # 2) Opción Medio Metro (16 piezas: 10 no-body + 1 unidad por medida de body 13/15/18 cm)
    bodies_half_specs = [(lbl, p, 1) for lbl, p, _ in bodies_full_specs]
    pieces_16 = expand_specs(non_body_specs + bodies_half_specs)
    used_16, placed_16 = best_pack_1bin(pieces_16, SHEET_W_PX, HALF_H_PX, GAP_PX)
    out_half = PNG_DIR / "plancha-opcion-medio-metro-16uds-57x50cm-300dpi.png"
    render_and_verify_sheet(
        placed_16, HALF_H_PX, used_16, out_half, SCRATCH_DIR / "preview_plancha_medio_metro.png"
    )
    print(
        f"\n=== OPCIÓN MEDIO METRO (16 piezas -> 57.00 x 50.00 cm) ===\n"
        f"  Archivo: {out_half.name}\n"
        f"  Ocupado: {used_16/PX_PER_CM:.2f} cm | Libre abajo: {(HALF_H_PX - used_16)/PX_PER_CM:.2f} cm"
    )
    for idx, (lbl, px, py, pw, ph, rot, _) in enumerate(placed_16, start=1):
        print(f"    {idx:2d}. {lbl:28s} @ ({px/PX_PER_CM:5.2f},{py/PX_PER_CM:5.2f}) tam=({pw/PX_PER_CM:5.2f}x{ph/PX_PER_CM:5.2f}) cm{' [rot90]' if rot else ''}")

    # 3) Verificar alternativa medio metro (2x13 + 2x15 sin las de 18 cm = 18 piezas)
    bodies_no18_specs = [it for it in bodies_full_specs if "18cm" not in it[0]]
    pieces_18 = expand_specs(non_body_specs + bodies_no18_specs)
    used_18, _ = best_pack_1bin(pieces_18, SHEET_W_PX, HALF_H_PX, GAP_PX)
    print(
        f"\n=== ALTERNATIVA MEDIO METRO (18 piezas: 2x13 + 2x15 sin 18cm) ===\n"
        f"  Entra en 57.00 x 50.00 cm -> Ocupado: {used_18/PX_PER_CM:.2f} cm (Libre abajo: {(HALF_H_PX - used_18)/PX_PER_CM:.2f} cm)"
    )

    build_individual_previews()
    print("\nPreviews generados en:", SCRATCH_DIR)


if __name__ == "__main__":
    main()
