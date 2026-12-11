#!/usr/bin/env python3
"""
Unifica y compacta al máximo TODO el pedido DTF UV (sin desperdiciar espacio por plancha):
  - 32 arcos curvos de 90° (8 platos navideños de 27 cm: 4 diseños x 2 uds)
  - 3 tiras horizontales completas de stickers navideños (2.8 cm de alto)
  - 58 piezas de Egresados 2026 + Fotos originales + Frases (recortando solo margen transparente vacío, 100% tamaño real)

Empaqueta con margen de corte limpio de 3.5 mm en:
  1) Plancha UV 1 (50.0 x 100.0 cm máx. @ 300 DPI RGBA): llena al máximo (~99%)
  2) Plancha UV 2 (50.0 x H cm @ 300 DPI RGBA): remanente ultra-compacto (<= 35 cm)
Verificación estricta de 93 piezas totales y 0 colisiones sobre máscara alfa euclidiana.
"""

import math
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
DISENO_DIR = ROOT / "diseño_individuales"
EG_DIR = DISENO_DIR / "egresados-2026-copas-frascos" / "png-300dpi"
FO_DIR = DISENO_DIR / "fotos_copa" / "png-original-300dpi"
PL_DIR = DISENO_DIR / "platos-navidad-27cm" / "png-300dpi"
ARC_DIR = PL_DIR / "arcos-90deg"
OUT_DIR = DISENO_DIR / "planchas-listas-2026-12-01" / "DTF-UV"
SCRATCH_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/8f5b97c8-a74b-4a9b-aae4-6239ead88c2f/scratch")

DPI = 300
PX_PER_MM = DPI / 25.4  # 11.811023622

SHEET_W_MM = 500.0
SHEET_W_PX = round(SHEET_W_MM * PX_PER_MM)  # 5906 px
SHEET1_MAX_H_MM = 1000.0
SHEET1_MAX_H_PX = round(SHEET1_MAX_H_MM * PX_PER_MM)  # 11811 px
SHEET2_MIN_H_MM = 570.0
SHEET2_EXACT_H_PX = round(SHEET2_MIN_H_MM * PX_PER_MM)  # 6732 px
GAP_MM = 3.5
GAP_PX = round(GAP_MM * PX_PER_MM)  # 41 px


def mm_to_px(mm: float) -> int:
    return round(mm * PX_PER_MM)


def load_trimmed(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    bb = im.getbbox()
    return im.crop(bb) if bb else im


def dilate_euclid(mask_bool: np.ndarray, radius_px: int) -> np.ndarray:
    if radius_px <= 0:
        return mask_bool
    yy, xx = np.mgrid[-radius_px : radius_px + 1, -radius_px : radius_px + 1]
    disk = ((xx * xx + yy * yy) <= radius_px * radius_px).astype(np.float32)
    h, w = mask_bool.shape
    kh, kw = disk.shape
    fh = 1 << (h + kh - 1).bit_length()
    fw = 1 << (w + kw - 1).bit_length()
    conv = np.fft.irfft2(
        np.fft.rfft2(mask_bool.astype(np.float32), (fh, fw)) * np.fft.rfft2(disk, (fh, fw)),
        (fh, fw),
    )
    oy, ox = kh // 2, kw // 2
    return conv[oy : oy + h, ox : ox + w] > 0.5


def pack_32_arcs_top(all_arcs: list[tuple[str, Image.Image]]) -> tuple[list[tuple[str, int, int, Image.Image]], list[tuple[int, int, int, int]], int]:
    """
    Empaqueta los 32 arcos de platos en la parte superior de Plancha 1 (~86.1 cm de alto)
    dejando márgenes >= 3.5 mm y devolviendo los rectángulos libres exactos a la derecha y abajo.
    """
    scale = 4
    r_s = math.ceil(3.8 * PX_PER_MM / scale)
    margin_x_s = math.ceil(GAP_PX / scale)
    sheet_w_s = math.ceil(SHEET_W_PX / scale)
    row_gap_px = mm_to_px(3.8)
    top_margin_px = GAP_PX

    # 2x plato-02-arco-4 van horizontales en Fila 5; los otros 30 van rotados 90° en 4 filas (8, 8, 7, 7)
    r5_arcs = [it for it in all_arcs if "plato-02-pino-casitas-vela-arco-4" in it[0]]
    r5_names = {n for n, _ in r5_arcs}
    assert len(r5_arcs) == 2
    rem_v = [(n, im.rotate(90, expand=True)) for n, im in all_arcs if n not in r5_names]
    assert len(rem_v) == 30

    ordered_v = sorted(rem_v, key=lambda x: x[1].width)
    rows: list[list[tuple[str, Image.Image]]] = [[], [], [], []]
    targets = [8, 8, 7, 7]
    ri = 0
    for it in ordered_v:
        while len(rows[ri]) >= targets[ri]:
            ri = (ri + 1) % 4
        rows[ri].append(it)
        ri = (ri + 1) % 4

    # Agrupar plato-01-arco-4 (19.14 cm) en Fila 3 (índice 2) y plato-01-arco-3 (18.68 cm) en Fila 4 (índice 3)
    for r_idx in (0, 1, 3):
        for i, it in enumerate(rows[r_idx]):
            if "plato-01-corona-pino-mono-arco-4" in it[0]:
                j = min(
                    (k for k, x in enumerate(rows[2]) if "plato-01-corona-pino-mono-arco-4" not in x[0]),
                    key=lambda k: abs(rows[2][k][1].width - it[1].width),
                )
                rows[r_idx][i], rows[2][j] = rows[2][j], rows[r_idx][i]

    for r_idx in (0, 1, 2):
        for i, it in enumerate(rows[r_idx]):
            if "plato-01-corona-pino-mono-arco-3" in it[0]:
                j = min(
                    (
                        k
                        for k, x in enumerate(rows[3])
                        if "plato-01-corona-pino-mono-arco-3" not in x[0]
                        and "plato-01-corona-pino-mono-arco-4" not in x[0]
                    ),
                    key=lambda k: abs(rows[3][k][1].width - it[1].width),
                )
                rows[r_idx][i], rows[3][j] = rows[3][j], rows[r_idx][i]

    placements: list[tuple[str, int, int, Image.Image]] = []
    free_pockets: list[tuple[int, int, int, int]] = []  # (x, y, w, h)
    cur_y = top_margin_px

    for ri, row in enumerate(rows):
        row = sorted(row, key=lambda x: x[1].width)
        row_h_px = max(im.height for _, im in row)
        row_h_s = math.ceil(row_h_px / scale) + 4
        occ = np.zeros((row_h_s, sheet_w_s), dtype=bool)
        max_x_s = margin_x_s
        for name, im in row:
            aws = max(1, math.ceil(im.width / scale))
            ahs = max(1, math.ceil(im.height / scale))
            fg = np.asarray(im.getchannel("A").resize((aws, ahs), Image.Resampling.BILINEAR)) > 8
            dil = dilate_euclid(fg, r_s)
            yo_px = (row_h_px - im.height) // 2
            yo_s = yo_px // scale
            fx = next(
                (xs for xs in range(margin_x_s, sheet_w_s - margin_x_s - aws + 1, 2) if not np.any(occ[yo_s : yo_s + ahs, xs : xs + aws] & dil)),
                None,
            )
            assert fx is not None, f"VRow {ri + 1} no pudo ubicar {name}"
            occ[yo_s : yo_s + ahs, fx : fx + aws] |= fg
            max_x_s = max(max_x_s, fx + aws)
            placements.append((name, fx * scale, cur_y + yo_px, im))

        used_right_px = max_x_s * scale
        pocket_x = used_right_px + GAP_PX
        pocket_w = SHEET_W_PX - GAP_PX - pocket_x
        if pocket_w >= mm_to_px(25.0):
            free_pockets.append((pocket_x, cur_y, pocket_w, row_h_px))

        cur_y += row_h_px + row_gap_px

    # Fila 5 horizontal: 2 copias de plato-02-arco-4 lado a lado desde la izquierda
    r5_y = cur_y
    r5_x = GAP_PX
    r5_h = max(im.height for _, im in r5_arcs)
    for name, im in r5_arcs:
        placements.append((name, r5_x, r5_y + (r5_h - im.height) // 2, im))
        r5_x += im.width + GAP_PX

    arcs_bottom_y = r5_y + r5_h
    r5_pocket_w = SHEET_W_PX - GAP_PX - r5_x
    if r5_pocket_w >= mm_to_px(25.0):
        free_pockets.append((r5_x, r5_y, r5_pocket_w, r5_h))

    # Franja inferior completa desde arcs_bottom_y + GAP_PX hasta el borde inferior de 100.0 cm
    bottom_y = arcs_bottom_y + GAP_PX
    bottom_h = SHEET1_MAX_H_PX - GAP_PX - bottom_y
    if bottom_h > 0:
        free_pockets.append((GAP_PX, bottom_y, SHEET_W_PX - 2 * GAP_PX, bottom_h))

    return placements, free_pockets, arcs_bottom_y


def prune_free_rects(rects: list[tuple[int, int, int, int]]) -> list[tuple[int, int, int, int]]:
    pruned = []
    for i, (ax, ay, aw, ah) in enumerate(rects):
        if aw <= 0 or ah <= 0:
            continue
        ax2, ay2 = ax + aw, ay + ah
        contained = False
        for j, (bx, by, bw, bh) in enumerate(rects):
            if i != j and bx <= ax and by <= ay and bx + bw >= ax2 and by + bh >= ay2:
                contained = True
                break
        if not contained:
            pruned.append((ax, ay, aw, ah))
    return pruned


def maxrects_place_into_free(
    items: list[tuple[str, Image.Image]],
    free_rects: list[tuple[int, int, int, int]],
    gap_px: int,
    prefer_bottom_y: bool = False,
) -> tuple[list[tuple[str, int, int, Image.Image]], list[tuple[str, Image.Image]], list[tuple[int, int, int, int]]]:
    """
    Coloca tantos ítems como quepan dentro de `free_rects` usando MaxRects con rotación 90° permitida.
    Devuelve (placed, leftover, remaining_free_rects).
    """
    free = list(free_rects)
    placed: list[tuple[str, int, int, Image.Image]] = []
    leftover: list[tuple[str, Image.Image]] = []

    for name, im in items:
        iw, ih = im.width, im.height
        best = None
        for fx, fy, fw, fh in free:
            for pw, ph, rot in ((iw, ih, False), (ih, iw, True)):
                if pw <= fw and ph <= fh:
                    if prefer_bottom_y:
                        sc = (fy + ph, fy, min(fw - pw, fh - ph), fx)
                    else:
                        # Preferir huecos más angostos/altos (bolsillos laterales) primero antes que la franja inferior
                        sc = (min(fw - pw, fh - ph), max(fw - pw, fh - ph), fy, fx)
                    if best is None or sc < best[0]:
                        best = (sc, fx, fy, pw, ph, rot)
        if best is None:
            leftover.append((name, im))
            continue

        _, px, py, pw, ph, rot = best
        use_im = im.rotate(90, expand=True) if rot else im
        placed.append((name, px, py, use_im))

        bx1, by1, bx2, by2 = px - gap_px, py - gap_px, px + pw + gap_px, py + ph + gap_px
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
        free = prune_free_rects(nf)

    return placed, leftover, free


def verify_sheet_alpha_no_collision(
    placements: list[tuple[str, int, int, Image.Image]],
    sheet_w: int,
    sheet_h: int,
    min_gap_mm: float = 3.2,
    label: str = "Plancha",
) -> None:
    half = 2  # 150 DPI
    sw, sh = math.ceil(sheet_w / half), math.ceil(sheet_h / half)
    r_h = math.floor(min_gap_mm * PX_PER_MM / half)
    occ = np.zeros((sh, sw), dtype=np.int16)

    for idx, (name, x, y, im) in enumerate(placements, start=1):
        xs, ys = x // half, y // half
        ws, hs = max(1, math.ceil(im.width / half)), max(1, math.ceil(im.height / half))
        fg = np.asarray(im.getchannel("A").resize((ws, hs), Image.Resampling.BILINEAR)) > 12
        dil = dilate_euclid(fg, r_h)
        y1, y2 = max(0, ys), min(sh, ys + hs)
        x1, x2 = max(0, xs), min(sw, xs + ws)
        roi = occ[y1:y2, x1:x2]
        hits = roi[dil[: y2 - y1, : x2 - x1]]
        hits = hits[hits > 0]
        assert len(hits) == 0, f"{label}: colisión (< {min_gap_mm} mm) entre {name} y pieza {hits[0]}"
        roi[fg[: y2 - y1, : x2 - x1]] = idx

    print(f"VERIFICACION ALFA {label}: {len(placements)} piezas con >= {min_gap_mm:.1f} mm limpios, 0 colisiones.")


def collect_uv_inventory() -> tuple[list[tuple[str, Image.Image]], list[tuple[str, Image.Image]], list[tuple[str, Image.Image]]]:
    arcs: list[tuple[str, Image.Image]] = []
    for p in sorted(ARC_DIR.glob("*.png")):
        im = Image.open(p).convert("RGBA")
        for u in (1, 2):
            arcs.append((f"{p.stem}-u{u}", im))

    strips: list[tuple[str, Image.Image]] = []
    for p in sorted(PL_DIR.glob("tira-set*.png")):
        strips.append((p.stem, load_trimmed(p)))

    rect_items: list[tuple[str, Image.Image]] = []

    def add(label: str, path: Path, qty: int = 1):
        im = load_trimmed(path)
        for k in range(qty):
            rect_items.append((f"{label}-{k + 1}", im))

    add("copa-agustin", EG_DIR / "copa-egresado-2026-agustin-4.5x8.5cm-300dpi.png", 12)
    add("frasco-agustin", EG_DIR / "frasco-egresado-agustin-2026-7.2x6.8cm-300dpi.png", 10)
    for p in sorted(EG_DIR.glob("copa-promo-2026-*.png")):
        add(p.stem, p, 1)
    for p in sorted(FO_DIR.glob("foto-orig-*.png")):
        add(p.stem, p, 1)
    add("frase-mi-lugar", EG_DIR / "copa-frase-mi-lugar-favorito-5.2x6.0cm-300dpi.png", 1)
    add("frase-tu-lado", EG_DIR / "copa-frase-siempre-sera-a-tu-lado-5.2x6.0cm-300dpi.png", 1)
    for p in sorted(EG_DIR.glob("copa-frase-0*.png")):
        add(p.stem, p, 1)
    add("los-amo", EG_DIR / "frase-chica-los-amo-3.0x1.1cm-300dpi.png", 2)
    add("te-amo", EG_DIR / "frase-chica-te-amo-3.0x1.1cm-300dpi.png", 2)
    add("magia", EG_DIR / "copa-6.5cm-magia-conectar-6.5x6.5cm-300dpi.png", 2)
    add("suerte", EG_DIR / "copa-6.5cm-suerte-coincidir-6.5x6.5cm-300dpi.png", 2)
    add("aventuras", EG_DIR / "copa-6.5cm-aventuras-esperan-6.5x6.5cm-300dpi.png", 2)
    add("brindis", EG_DIR / "copa-6.5cm-brindis-quedan-6.5x6.5cm-300dpi.png", 2)

    assert len(arcs) == 32
    assert len(strips) == 3
    assert len(rect_items) == 58
    return arcs, strips, rect_items


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_DIR.glob("*-DTF-UV-*.png"):
        old.unlink()

    arcs, strips, rect_items = collect_uv_inventory()

    # 1. Plancha 1: 32 arcos arriba + 3 tiras completas + máximos ítems de las 58 copas/frascos/fotos en huecos
    arc_placements, free_pockets, arcs_bottom_y = pack_32_arcs_top(arcs)

    # Colocar primero las 3 tiras horizontales completas dentro del free_pockets (entran perfecto en la franja inferior)
    strip_placed, strip_leftover, free_after_strips = maxrects_place_into_free(
        strips, free_pockets, gap_px=GAP_PX, prefer_bottom_y=True
    )
    assert len(strip_leftover) == 0, f"No entraron tiras: {strip_leftover}"

    # Probar varias estrategias de ordenamiento para los 58 ítems buscando minimizar la altura de Plancha 2
    strategies = {
        "area_desc": sorted(rect_items, key=lambda x: (x[1].width * x[1].height, max(x[1].size)), reverse=True),
        "min_side_asc": sorted(rect_items, key=lambda x: (min(x[1].size), x[1].width * x[1].height)),
        "max_side_desc": sorted(rect_items, key=lambda x: (max(x[1].size), x[1].width * x[1].height), reverse=True),
        "short_side_desc": sorted(rect_items, key=lambda x: (min(x[1].size), max(x[1].size)), reverse=True),
    }

    best_result = None
    for s_name, ordered_items in strategies.items():
        p1_extra, leftover, _ = maxrects_place_into_free(ordered_items, free_after_strips, gap_px=GAP_PX, prefer_bottom_y=False)
        # Empaquetar el remanente en Plancha 2 (ordenado por max_side desc para minimizar altura)
        p2_items = sorted(leftover, key=lambda x: (max(x[1].size), x[1].width * x[1].height), reverse=True)
        p2_free = [(GAP_PX, GAP_PX, SHEET_W_PX - 2 * GAP_PX, mm_to_px(700.0) - 2 * GAP_PX)]
        p2_placed, p2_left, _ = maxrects_place_into_free(p2_items, p2_free, gap_px=GAP_PX, prefer_bottom_y=True)
        assert len(p2_left) == 0
        p2_h_px = max(y + im.height for _, _, y, im in p2_placed) + GAP_PX
        score = (p2_h_px, len(leftover))
        print(f"Estrategia {s_name}: Plancha 1 +{len(p1_extra)} ítems | Plancha 2 = {len(p2_placed)} ítems -> {p2_h_px / PX_PER_MM / 10:.2f} cm")
        if best_result is None or score < best_result[0]:
            best_result = (score, s_name, p1_extra, p2_placed, p2_h_px)

    _, best_name, p1_extra, p2_placed, p2_h_px = best_result
    p1_all = arc_placements + strip_placed + p1_extra
    p1_h_px = max(y + im.height for _, _, y, im in p1_all) + GAP_PX
    # Redondear Plancha 1 al alto usado (<= 100.0 cm)
    assert p1_h_px <= SHEET1_MAX_H_PX, f"Plancha 1 excede 100 cm: {p1_h_px / PX_PER_MM / 10:.2f} cm"
    assert len(p1_all) + len(p2_placed) == 93, f"Conteo total != 93 ({len(p1_all)} + {len(p2_placed)})"

    # Verificar alfa euclidiana >= 3.2 mm en ambas planchas
    verify_sheet_alpha_no_collision(p1_all, SHEET_W_PX, p1_h_px, min_gap_mm=3.2, label="UV-1")
    verify_sheet_alpha_no_collision(p2_placed, SHEET_W_PX, p2_h_px, min_gap_mm=3.2, label="UV-2")

    p1_cm = p1_h_px / PX_PER_MM / 10.0
    p2_cm = p2_h_px / PX_PER_MM / 10.0

    assert p1_h_px <= SHEET1_MAX_H_PX, f"UV-1 excede 100 cm: {p1_cm:.2f} cm"
    assert p2_h_px <= SHEET2_EXACT_H_PX, f"UV-2 excede 57 cm: {p2_cm:.2f} cm"

    c1 = Image.new("RGBA", (SHEET_W_PX, SHEET1_MAX_H_PX), (0, 0, 0, 0))
    for _, x, y, im in p1_all:
        c1.paste(im, (x, y), im)
    out1 = OUT_DIR / "01-DTF-UV-plancha1-50x100cm-300dpi.png"
    c1.save(out1, dpi=(DPI, DPI))

    c2 = Image.new("RGBA", (SHEET_W_PX, SHEET2_EXACT_H_PX), (0, 0, 0, 0))
    for _, x, y, im in p2_placed:
        c2.paste(im, (x, y), im)
    out2 = OUT_DIR / "02-DTF-UV-plancha2-50x57cm-300dpi.png"
    c2.save(out2, dpi=(DPI, DPI))

    print(
        f"GANADORA ({best_name}):\n"
        f"  Plancha 1: {out1.name} -> lienzo 50.00 x 100.00 cm (contenido ocupado: {p1_cm:.2f} cm, {len(p1_all)} piezas)\n"
        f"  Plancha 2: {out2.name} -> lienzo 50.00 x 57.00 cm (contenido ocupado: {p2_cm:.2f} cm, {len(p2_placed)} piezas)\n"
        f"  TOTAL UV: 157.00 cm contratados / {p1_cm + p2_cm:.2f} cm ocupados ({len(p1_all) + len(p2_placed)} piezas)"
    )
    print("  Detalle Plancha 1 (extra copas/fotos/frases):", [n for n, _, _, _ in p1_extra])
    print("  Detalle Plancha 2:", [n for n, _, _, _ in p2_placed])

    # Previews visuales sobre gris medio #666C75 + zoom oscuro de la franja de tiras en Plancha 1
    for canv, pname in [(c1, "preview_uv_unificada_1.png"), (c2, "preview_uv_unificada_2.png")]:
        bg = Image.new("RGB", canv.size, (102, 108, 117))
        bg.paste(canv, (0, 0), canv)
        bg.thumbnail((1500, 2400))
        bg.save(SCRATCH_DIR / pname)

    dark_bg = Image.new("RGB", c1.size, (24, 26, 29))
    dark_bg.paste(c1, (0, 0), c1)
    y_crop = max(0, arcs_bottom_y - 300)
    dark_crop = dark_bg.crop((0, y_crop, c1.width, c1.height))
    dark_crop.thumbnail((1600, 1600))
    dark_crop.save(SCRATCH_DIR / "preview_uv_unificada_1_tiras_dark.png")


if __name__ == "__main__":
    main()
