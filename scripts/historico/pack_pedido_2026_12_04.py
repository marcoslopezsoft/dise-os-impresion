#!/usr/bin/env python3
"""
Empaqueta todo el pedido DTF Textil 2026-12-04 en archivos separados con tope estricto
de MÁXIMO 1 METRO (57.00 x 100.00 cm = 6732 x 11811 px @ 300 DPI RGBA, margen 4.0 mm,
cero colisiones en cajas y máscara alfa):

  - Grupo 1 (La Profe + MATEO + Maradona + Callejeros + Mamá de Lautaro — 13 piezas)
  - Grupo 2 (Resto Textil — 26 piezas, sin Graduación Cami y con Cami suelto 12 cm)
"""

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
PEDIDO_DIR = ROOT / "diseño_individuales" / "pedido-2026-12-04"
PNG_DIR = PEDIDO_DIR / "png-300dpi"
TANDA2_TX = ROOT / "tanda-2" / "output" / "textil"
SCRATCH_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/cb3e0708-0637-4ba7-b996-761b0457f9c6/scratch")

DPI = 300
PX_PER_CM = DPI / 2.54
SHEET_W_CM = 57.0
SHEET_W_PX = int(round(SHEET_W_CM * PX_PER_CM))   # 6732 px
HALF_H_PX = int(round(50.0 * PX_PER_CM))          # 5906 px (50.00 cm)
MAX_H_CM = 100.0
MAX_H_PX = int(round(MAX_H_CM * PX_PER_CM))       # 11811 px (100.00 cm MAXIMO)
GAP_CM = 0.40
GAP_PX = int(round(GAP_CM * PX_PER_CM))           # 47 px


def load_cropped(path: Path) -> Image.Image:
    if not path.exists():
        raise FileNotFoundError(f"Falta pieza: {path}")
    im = Image.open(path).convert("RGBA")
    bb = im.getbbox()
    if bb and bb != (0, 0, im.width, im.height):
        im = im.crop(bb)
    return im


def pack_maxrects_1m(
    pieces: list[tuple[str, int, int, Image.Image]],
    sheet_w: int = SHEET_W_PX,
    max_h: int = MAX_H_PX,
    gap: int = GAP_PX,
) -> list[dict]:
    """Empaqueta en bin(es) de como máximo 57.00 x 100.00 cm (1 metro estricto)."""
    ordered = sorted(pieces, key=lambda it: (max(it[1], it[2]), it[1] * it[2]), reverse=True)
    pages: list[dict] = [{"free": [(gap, gap, sheet_w - 2 * gap, max_h - 2 * gap)], "placed": []}]

    for label, iw, ih, im in ordered:
        placed = False
        for pg in pages:
            best = None
            for fx, fy, fw, fh in pg["free"]:
                for rot_idx, (pw, ph, rot) in enumerate(((iw, ih, False), (ih, iw, True))):
                    if pw <= fw and ph <= fh:
                        sc = (fy, min(fw - pw, fh - ph), rot_idx, fx)
                        if best is None or sc < best[0]:
                            best = (sc, fx, fy, pw, ph, rot)
            if best is not None:
                _, px, py, pw, ph, rot = best
                pg["placed"].append((label, px, py, pw, ph, rot, im))
                bx1, by1, bx2, by2 = px - gap, py - gap, px + pw + gap, py + ph + gap
                nf = []
                for fx, fy, fw, fh in pg["free"]:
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
                    x1, y1, w1, h1 = r1
                    if w1 <= 0 or h1 <= 0:
                        continue
                    if not any(
                        i != j and x1 >= r2[0] and y1 >= r2[1] and x1 + w1 <= r2[0] + r2[2] and y1 + h1 <= r2[1] + r2[3]
                        for j, r2 in enumerate(nf)
                    ):
                        pruned.append(r1)
                pg["free"] = pruned
                placed = True
                break

        if not placed:
            pg = {"free": [(gap, gap, sheet_w - 2 * gap, max_h - 2 * gap)], "placed": []}
            pages.append(pg)
            fx, fy, fw, fh = pg["free"][0]
            if iw <= fw and ih <= fh:
                pw, ph, rot = iw, ih, False
            elif ih <= fw and iw <= fh:
                pw, ph, rot = ih, iw, True
            else:
                raise RuntimeError(f"La pieza {label} ({iw}x{ih}) no cabe en 57x100 cm")
            pg["placed"].append((label, fx, fy, pw, ph, rot, im))
            bx2 = fx + pw + gap
            by2 = fy + ph + gap
            pg["free"] = [
                (bx2, fy, (fx + fw) - bx2, fh),
                (fx, by2, fw, (fy + fh) - by2),
            ]
    return pages


def render_and_verify_sheet(
    placed: list[tuple[str, int, int, int, int, bool, Image.Image]],
    canvas_h_px: int,
    used_h_px: int,
    out_path: Path,
    preview_path: Path,
) -> None:
    assert canvas_h_px <= MAX_H_PX, f"Excede 1 metro: {canvas_h_px}"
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
        dr.rectangle([rx0, ry0, min(rx1, rx0 + 195), ry0 + 18], fill=(0, 0, 0, 190))
        dr.text((rx0 + 4, ry0 + 3), f"{num}. {label[:23]}{' [R]' if rot else ''}", fill=(255, 235, 80, 255))

    # Marcar franja inferior libre si queda espacio > 4 cm
    free_bot_cm = (canvas_h_px - GAP_PX - used_h_px) / PX_PER_CM
    if free_bot_cm > 4.0:
        fy0 = int(used_h_px * scale_prev)
        fy1 = int((canvas_h_px - GAP_PX) * scale_prev)
        fx0 = int(GAP_PX * scale_prev)
        fx1 = int((SHEET_W_PX - GAP_PX) * scale_prev)
        dr.rectangle([fx0, fy0, fx1, fy1], outline=(255, 165, 60, 230), width=2)
        dr.text((fx0 + 8, fy0 + 8), f"Libre abajo: 56.2 x {free_bot_cm:.1f} cm", fill=(255, 190, 90, 255))

    bg.convert("RGB").save(preview_path)


def pack_group(group_slug: str, title: str, specs: list[tuple[str, Path, int]]) -> None:
    pieces: list[tuple[str, int, int, Image.Image]] = []
    for label, path, qty in specs:
        im = load_cropped(path)
        for i in range(1, qty + 1):
            tag = f"{label} #{i}" if qty > 1 else label
            pieces.append((tag, im.width, im.height, im))

    pages = pack_maxrects_1m(pieces)
    n_pages = len(pages)
    print(f"\n=== {title} ({len(pieces)} piezas -> {n_pages} archivo(s) <= 100 cm) ===")

    for idx, pg in enumerate(pages, start=1):
        placed = pg["placed"]
        used_h_px = max(py + ph for _, _, py, _, ph, _, _ in placed) + GAP_PX
        used_h_cm = used_h_px / PX_PER_CM
        # Medio metro exacto si entra en <= 50 cm en la última página; sino 1 metro exacto
        if idx == n_pages and used_h_px <= HALF_H_PX:
            canvas_h_px = HALF_H_PX
            h_lbl = "50"
        else:
            canvas_h_px = MAX_H_PX
            h_lbl = "100"

        out_p = PNG_DIR / f"plancha-{group_slug}-parte{idx}-57x{h_lbl}cm-300dpi.png"
        prev_p = SCRATCH_DIR / f"preview_{group_slug}_parte{idx}.png"
        render_and_verify_sheet(placed, canvas_h_px, used_h_px, out_p, prev_p)

        free_cm = max(0.0, (canvas_h_px - used_h_px) / PX_PER_CM)
        print(
            f"  Parte {idx}/{n_pages}: {out_p.name} -> {SHEET_W_PX}x{canvas_h_px} px "
            f"(57.00 x {canvas_h_px/PX_PER_CM:.2f} cm) | ocupado {used_h_cm:.2f} cm | libre abajo {free_cm:.2f} cm | {len(placed)} piezas"
        )
        for num, (lbl, px, py, pw, ph, rot, _) in enumerate(placed, start=1):
            print(f"    {num:2d}. {lbl:32s} @ ({px/PX_PER_CM:5.2f},{py/PX_PER_CM:5.2f}) tam=({pw/PX_PER_CM:5.2f}x{ph/PX_PER_CM:5.2f}) cm{' [rot90]' if rot else ''}")


def main() -> None:
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    for old in PNG_DIR.glob("plancha-*.png"):
        old.unlink()
    for old in SCRATCH_DIR.glob("preview_*.png"):
        old.unlink()

    grupo1_specs = [
        ("Mamá de la profe", TANDA2_TX / "profe-mama-25x28cm-300dpi.png", 1),
        ("Papá de la profe", TANDA2_TX / "profe-papa-25x28cm-300dpi.png", 1),
        ("Hermano de la profe", TANDA2_TX / "profe-hermano-25x28cm-300dpi.png", 2),
        ("Foto ¡Felicitaciones Profe!", PNG_DIR / "profe-foto-felicitaciones-mama-papa-23.5x25cm-300dpi.png", 1),
        ("MATEO Construcciones 8x3", PNG_DIR / "mateo-construcciones-8x3cm-300dpi.png", 2),
        ("Maradona MI D10S 30cm", PNG_DIR / "maradona-mi-d10s-remera-negra-30cm-300dpi.png", 1),
        ("Callejeros Ella cantaba 30cm", PNG_DIR / "callejeros-ella-cantaba-remera-negra-30cm-300dpi.png", 1),
        ("Mamá de Lautaro Pecho 7x5", PNG_DIR / "futbol-mama-de-lautaro-pecho-7x5cm-300dpi.png", 1),
        ("Mamá de Lautaro Espalda 22cm", PNG_DIR / "futbol-mama-de-noah-espalda-22cm-300dpi.png", 1),
        ("Lautaro Pelota Frente 15cm", PNG_DIR / "futbol-pelota-estelas-frente-15cm-300dpi.png", 1),
        ("Lautaro Pelota Espalda 15cm", PNG_DIR / "futbol-pelota-estelas-espalda-15cm-300dpi.png", 1),
    ]

    grupo2_specs = [
        ("IVECO 34cm (patente pixelada)", PNG_DIR / "af-camion-iveco-34cm-patente-pixelada-300dpi.png", 3),
        ("IVECO Gonzalo 9cm", PNG_DIR / "af-camion-iveco-gonzalo-9cm-patente-pixelada-300dpi.png", 1),
        ("Logo Desobstrucción 10x11", TANDA2_TX / "af-engranaje-desobstruccion-10x11cm-300dpi.png", 4),
        ("PREVENCIÓN 30x10", PNG_DIR / "prevencion-30x10cm-300dpi.png", 2),
        ("EL SITIO manga 7cm", PNG_DIR / "prevencion-el-sitio-manga-7cm-300dpi.png", 2),
        ("Body HO HO HO 18cm", PNG_DIR / "body-ho-ho-ho-18cm-300dpi.png", 1),
        ("Body HO HO HO 15cm", PNG_DIR / "body-ho-ho-ho-15cm-300dpi.png", 1),
        ("Santino negro 3cm", PNG_DIR / "body-nombre-santino-negro-3cm-300dpi.png", 1),
        ("Santino blanco 3cm", PNG_DIR / "body-nombre-santino-blanco-3cm-300dpi.png", 1),
        ("Alanna negro 4cm", PNG_DIR / "body-nombre-alanna-negro-4cm-300dpi.png", 1),
        ("Alanna blanco 4cm", PNG_DIR / "body-nombre-alanna-blanco-4cm-300dpi.png", 1),
        ("Nombre Cami suelto 12cm", PNG_DIR / "nombre-cami-suelto-blanco-12cm-300dpi.png", 1),
        ("Graduación Sin Nombre 25cm", PNG_DIR / "graduacion-sin-nombre-remera-negra-25cm-300dpi.png", 1),
        ("Graduación Promoción 2026", PNG_DIR / "graduacion-promocion-2026-sin-nombre-25cm-300dpi.png", 2),
        ("Mamá de Noah Pecho 7x5", PNG_DIR / "futbol-mama-de-noah-pecho-7x5cm-300dpi.png", 1),
        ("Mamá de Noah Espalda 22cm", PNG_DIR / "futbol-mama-de-noah-espalda-22cm-300dpi.png", 1),
        ("Noah Pelota Frente 15cm", PNG_DIR / "futbol-pelota-estelas-frente-15cm-300dpi.png", 1),
        ("Noah Pelota Espalda 15cm", PNG_DIR / "futbol-pelota-estelas-espalda-15cm-300dpi.png", 1),
    ]

    pack_group("grupo1-profe", "GRUPO 1: La Profe + MATEO + Maradona + Callejeros + Mamá de Lautaro", grupo1_specs)
    pack_group("grupo2-resto", "GRUPO 2: Resto Textil (con Cami suelto 12 cm)", grupo2_specs)


if __name__ == "__main__":
    main()
