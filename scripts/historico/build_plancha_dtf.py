#!/usr/bin/env python3
"""Pack all 61 DTF pieces at 300 DPI into the two exact files requested by the print shop:
1. Parte 1 (1 metro): output/plancha-dtf-parte1-57x100cm-300dpi.png (6732 x 11811 px, 57.00 x 100.00 cm @ 300 DPI)
2. Parte 2 (180 cm):  output/plancha-dtf-parte2-57x180cm-300dpi.png (6732 x 21260 px, 57.00 x 180.00 cm @ 300 DPI)
"""

from pathlib import Path
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
OUT = ROOT / "output"
PCV = OUT / "platos-copas-vasos"

DPI = 300
PX_PER_CM = DPI / 2.54  # 118.110236 px/cm
CELL_PX = 15            # ~1.27 mm per cell (exact fit for 29.9 + 15.0 + 11.5 = 56.4 cm <= 57.0 cm!)
MARGIN_CELLS = 1        # ~1.27 mm clear gap between adjacent pieces


def cm_to_px(cm: float) -> int:
    return round(cm * PX_PER_CM)


def scissor_friendly_hull(grid_a: np.ndarray) -> np.ndarray:
    """Build a solid outer hull for a single design so internal gaps are filled
    while outer corners (like L-shape of HCF tree or T-shape of HCF back) stay open for nesting.
    """
    gh, gw = grid_a.shape
    active_rows = np.where(grid_a.any(axis=1))[0]
    if len(active_rows) == 0:
        return np.zeros_like(grid_a, dtype=bool)

    y0, y1 = int(active_rows[0]), int(active_rows[-1])
    xl = np.full(gh, gw, dtype=np.int32)
    xr = np.full(gh, -1, dtype=np.int32)

    for y in range(y0, y1 + 1):
        xs = np.where(grid_a[y])[0]
        if len(xs) > 0:
            xl[y] = int(xs[0])
            xr[y] = int(xs[-1])

    last_l, last_r = xl[y0], xr[y0]
    for y in range(y0, y1 + 1):
        if xr[y] < 0:
            xl[y] = last_l
            xr[y] = last_r
        else:
            last_l, last_r = xl[y], xr[y]

    win = 28  # ~3.5 cm window: keeps multi-part designs rectangular/clean while leaving top corners open
    xl_s = xl.copy()
    xr_s = xr.copy()
    for y in range(y0, y1 + 1):
        a = max(y0, y - win)
        b = min(y1, y + win)
        xl_s[y] = int(xl[a:b + 1].min())
        xr_s[y] = int(xr[a:b + 1].max())

    hull = np.zeros_like(grid_a, dtype=bool)
    for y in range(y0, y1 + 1):
        hull[y, xl_s[y]:xr_s[y] + 1] = True

    return hull


def dilate_mask(mask: np.ndarray, radius: int) -> np.ndarray:
    """One-sided dilation (up/left by 1 cell = ~1.3mm gap between any two pieces)
    so 3 pieces across 57cm only need 2 inter-piece gaps instead of 6 outer margins.
    """
    out = mask.copy()
    for _ in range(radius):
        nxt = out.copy()
        nxt[:-1, :] |= out[1:, :]
        nxt[:, :-1] |= out[:, 1:]
        nxt[:-1, :-1] |= out[1:, 1:]
        out = nxt
    return out


def make_piece_masks(im: Image.Image):
    variants = []
    for rot in (0, 90):
        im_r = im if rot == 0 else im.transpose(Image.Transpose.ROTATE_90)
        w, h = im_r.size
        gw = (w + CELL_PX - 1) // CELL_PX
        gh = (h + CELL_PX - 1) // CELL_PX

        alpha = np.array(im_r.getchannel("A"), dtype=np.uint8)
        pad_h = gh * CELL_PX - h
        pad_w = gw * CELL_PX - w
        if pad_h > 0 or pad_w > 0:
            alpha = np.pad(alpha, ((0, pad_h), (0, pad_w)), mode="constant", constant_values=0)
        grid_a = alpha.reshape(gh, CELL_PX, gw, CELL_PX).max(axis=(1, 3)) > 16
        solid = scissor_friendly_hull(grid_a)
        dilated = dilate_mask(solid, MARGIN_CELLS)

        py_idx, px_idx = np.where(dilated)
        if len(py_idx) >= 5:
            step_p = len(py_idx) // 5
            probes = [(int(py_idx[i * step_p]), int(px_idx[i * step_p])) for i in range(5)]
        else:
            probes = []

        variants.append({
            "rot": rot,
            "im": im_r,
            "gw": gw,
            "gh": gh,
            "solid": solid,
            "dilated": dilated,
            "probes": probes,
            "hull_area": int(solid.sum()),
            "bbox_area": gw * gh,
        })
    return variants


def load_inventory():
    specs = [
        ("sanatorio-pecho", OUT / "sanatorio-formosa-pecho-10cm-remera-oscura-300dpi.png", 4, None),
        ("navidad-plato-arbol-15cm", PCV / "plato-arbol-navidad-19cm-300dpi.png", 1, 15.0),
        ("navidad-plato-papa-noel-15cm", PCV / "plato-papa-noel-navidad-19cm-300dpi.png", 1, 15.0),
        ("navidad-plato-botas-15cm", PCV / "plato-botas-fiestas-19cm-300dpi.png", 1, 15.0),
        ("navidad-plato-muneco-15cm", PCV / "plato-muneco-navidad-19cm-300dpi.png", 1, 15.0),
        ("navidad-plato-corona-15cm", PCV / "plato-corona-navidad-19cm-300dpi.png", 1, 15.0),
        ("graduacion-hijo-oscura", OUT / "graduacion-hijo-mama-remera-oscura-300dpi.png", 2, None),
        ("graduacion-hija-blanca", OUT / "graduacion-hija-papa-remera-blanca-300dpi.png", 2, None),
        ("hcf-pecho", OUT / "hcf-pecho-escudo-9x9cm-300dpi.png", 6, None),
        ("hcf-frente-arbol", OUT / "hcf-frente-arbol-navidad-16x18cm-300dpi.png", 6, None),
        ("hcf-espalda", OUT / "hcf-espalda-completa-28x34cm-300dpi.png", 6, None),
        ("nombre-rossy", OUT / "nombre-rossy-mediano-300dpi.png", 1, None),
        ("nombre-irene", OUT / "nombre-irene-mediano-300dpi.png", 1, None),
        ("nombre-graciela", OUT / "nombre-graciela-mediano-300dpi.png", 1, None),
        ("liborsi-frente-12cm", OUT / "frente-escudo-12x12cm-300dpi.png", 5, None),
        ("liborsi-espalda-30cm", OUT / "espalda-campeon-30x30cm-300dpi.png", 5, None),
        ("liborsi-gorra-9x6cm", OUT / "bicho-gorra-9x6cm-300dpi.png", 5, None),
        ("liborsi-piluso-7.5cm", OUT / "bicho-piluso-7.5cm-300dpi.png", 5, None),
        ("la-magia-pecho-12cm", OUT / "la-magia-pecho-12x12cm-300dpi.png", 2, None),
        ("la-magia-gorra-6cm", OUT / "la-magia-gorra-6x6cm-300dpi.png", 2, None),
        ("foto-gorra-6cm", OUT / "gorra-6cm-300dpi.png", 1, None),
        ("arana-remera-12cm", OUT / "arana-frente-logo-12x12cm-300dpi.png", 1, None),
        ("arana-gorra-6cm", OUT / "arana-gorra-6x6cm-300dpi.png", 1, None),
    ]

    pieces = []
    for name, path, qty, max_cm in specs:
        im = Image.open(path).convert("RGBA")
        bb = im.getbbox()
        if bb:
            im = im.crop(bb)
        if max_cm is not None:
            target_px = cm_to_px(max_cm)
            scale = target_px / max(im.width, im.height)
            new_w = round(im.width * scale)
            new_h = round(im.height * scale)
            im = im.resize((new_w, new_h), Image.Resampling.LANCZOS)
            out_15 = PCV / f"{name}-300dpi.png"
            im.save(out_15, format="PNG", dpi=(300, 300))

        variants = make_piece_masks(im)
        for idx in range(qty):
            pieces.append({
                "name": f"{name}#{idx+1}",
                "base_name": name,
                "variants": variants,
                "sort_key": (variants[0]["hull_area"], variants[0]["bbox_area"]),
            })

    pieces.sort(key=lambda p: p["sort_key"], reverse=True)
    return pieces


def find_best_position(board: np.ndarray, variants, max_gh: int):
    bh, bw = board.shape
    best = None

    occupied_rows = np.where(board.any(axis=1))[0]
    current_top = int(occupied_rows[-1]) + 1 if len(occupied_rows) > 0 else 0

    for var in variants:
        gh, gw = var["gh"], var["gw"]
        if gw > bw or gh > max_gh:
            continue

        dil = var["dilated"]
        probes = var["probes"]
        y_max = min(max_gh - gh, current_top + 1)
        found_for_var = None

        for gy in range(0, y_max + 1):
            sub_rows = board[gy:gy + gh, :]
            if not sub_rows.any():
                gx = 0
                score = (gy, gx, gw)
                found_for_var = (score, gy, gx, var)
                break

            for gx in range(0, bw - gw + 1):
                if probes and (
                    sub_rows[probes[0][0], gx + probes[0][1]]
                    or sub_rows[probes[1][0], gx + probes[1][1]]
                    or sub_rows[probes[2][0], gx + probes[2][1]]
                    or sub_rows[probes[3][0], gx + probes[3][1]]
                    or sub_rows[probes[4][0], gx + probes[4][1]]
                ):
                    continue
                patch = sub_rows[:, gx:gx + gw]
                if not (patch & dil).any():
                    score = (gy, gx, gw)
                    found_for_var = (score, gy, gx, var)
                    break
            if found_for_var is not None:
                break

        if found_for_var is not None:
            if best is None or found_for_var[0] < best[0]:
                best = found_for_var

    return best


def pack_two_parts(pieces):
    """Pack all 61 pieces into:
    - Part 1: 57 x 100 cm (6732 x 11811 px)
    - Part 2: 57 x 180 cm (6732 x 21260 px)
    """
    w_px = cm_to_px(57.0)
    h1_px = cm_to_px(100.0)
    h2_px = cm_to_px(180.0)

    gw = w_px // CELL_PX
    gh1 = h1_px // CELL_PX
    gh2 = h2_px // CELL_PX

    board1 = np.zeros((gh1, gw), dtype=bool)
    board2 = np.zeros((gh2, gw), dtype=bool)
    pl1, pl2 = [], []

    for p in pieces:
        res1 = find_best_position(board1, p["variants"], max_gh=gh1)
        if res1 is not None:
            _, gy, gx, var = res1
            board1[gy:gy + var["gh"], gx:gx + var["gw"]] |= var["solid"]
            pl1.append((p["name"], gx * CELL_PX, gy * CELL_PX, var["im"]))
            continue

        res2 = find_best_position(board2, p["variants"], max_gh=gh2)
        if res2 is not None:
            _, gy, gx, var = res2
            board2[gy:gy + var["gh"], gx:gx + var["gw"]] |= var["solid"]
            pl2.append((p["name"], gx * CELL_PX, gy * CELL_PX, var["im"]))
            continue

        raise RuntimeError(f"Piece {p['name']} did not fit in 100cm + 180cm!")

    return (w_px, h1_px, board1, pl1), (w_px, h2_px, board2, pl2)


def render_sheet(w_px: int, h_px: int, placements, out_path: Path, preview_path: Path):
    canvas = Image.new("RGBA", (w_px, h_px), (0, 0, 0, 0))
    for name, x, y, im in placements:
        canvas.paste(im, (x, y), im)
    canvas.save(out_path, format="PNG", dpi=(300, 300))

    prev_w = 950
    prev_h = round(h_px * (prev_w / w_px))
    prev = Image.new("RGBA", (prev_w, prev_h), (24, 28, 36, 255))
    thumb = canvas.resize((prev_w, prev_h), Image.Resampling.LANCZOS)
    prev.paste(thumb, (0, 0), thumb)
    prev.save(preview_path, format="PNG")


def main():
    print("Loading 61 pieces at 300 DPI...")
    pieces = load_inventory()

    part1, part2 = pack_two_parts(pieces)
    w1, h1, b1, pl1 = part1
    w2, h2, b2, pl2 = part2

    out1 = OUT / "plancha-dtf-parte1-57x100cm-300dpi.png"
    out2 = OUT / "plancha-dtf-parte2-57x180cm-300dpi.png"
    prev1 = OUT / "_preview_parte1.png"
    prev2 = OUT / "_preview_parte2.png"

    render_sheet(w1, h1, pl1, out1, prev1)
    render_sheet(w2, h2, pl2, out2, prev2)

    used_h1 = (int(np.where(b1.any(axis=1))[0][-1]) + 1) * CELL_PX / PX_PER_CM
    used_h2 = (int(np.where(b2.any(axis=1))[0][-1]) + 1) * CELL_PX / PX_PER_CM
    print(f"Parte 1 saved: {out1.name} -> {w1}x{h1} px (57.00x100.00 cm @ 300 DPI) | {len(pl1)} piezas (ocupado hasta {used_h1:.1f} cm)")
    print(f"Parte 2 saved: {out2.name} -> {w2}x{h2} px (57.00x180.00 cm @ 300 DPI) | {len(pl2)} piezas (ocupado hasta {used_h2:.1f} cm)")
    print(f"Total piezas ubicadas: {len(pl1) + len(pl2)} / {len(pieces)}")


if __name__ == "__main__":
    main()
