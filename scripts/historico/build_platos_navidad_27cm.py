#!/usr/bin/env python3
"""
Procesa los 4 bordes navideños para platos de 27 cm de diámetro (anillo útil 26.20 cm @ 300 DPI)
y los 3 sets de stickers navideños en tiras de 2.80 cm de alto, armando la Plancha DTF UV Parte 2
(50.0 cm x <= 100.0 cm, 300 DPI RGBA transparente):
  - 4 diseños de platos x 2 unidades c/u = 8 platos completos (32 arcos curvos de 90° sin cortar motivos)
  - Tiras horizontales de los 3 sets + bloques ordenados en grilla en el espacio derecho libre
  - Verificación estricta de >= 7.0 mm de transparencia limpia entre arcos vecinos sobre máscara alfa.
"""

import argparse
import math
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image

from hd_matte import (
    border_seeds,
    finalize_dtf_rgba,
    flood_fill_seeds,
    matte_from_white_bg,
    upscale_hd_clean,
)

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
BASE = ROOT / "diseño_individuales" / "platos-navidad-27cm"
MASTERS_DIR = BASE / "masters-hd"
PNG_DIR = BASE / "png-300dpi"
ARC_DIR = PNG_DIR / "arcos-90deg"
STICKER_DIR = PNG_DIR / "stickers-individuales"
SCRATCH_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/8f5b97c8-a74b-4a9b-aae4-6239ead88c2f/scratch")

DPI = 300
PX_PER_MM = DPI / 25.4  # 11.811023622

PLATE_DIAM_MM = 262.0  # 26.20 cm para plato de 27 cm (deja ~4 mm de borde de porcelana)
PLATE_DIAM_PX = round(PLATE_DIAM_MM * PX_PER_MM)  # 3094 px

STICKER_H_MM = 28.0  # 2.80 cm de alto para bordes de platos
STICKER_H_PX = round(STICKER_H_MM * PX_PER_MM)  # 331 px

SHEET_W_MM = 500.0
SHEET_W_PX = round(SHEET_W_MM * PX_PER_MM)  # 5906 px
MAX_SHEET_H_MM = 1000.0
MAX_SHEET_H_PX = round(MAX_SHEET_H_MM * PX_PER_MM)  # 11811 px

ARC_MIN_GAP_MM = 7.0  # mínimo estricto requerido entre píxeles de arcos vecinos


def mm_to_px(mm: float) -> int:
    return round(mm * PX_PER_MM)


def remove_plate_bg_hd(src_path: Path, clear_pure_white_pockets: bool = True) -> Image.Image:
    """
    Reescala con Catrom sin pre-sharpen al tamaño real de plato (3094 px), limpia el fondo
    blanco exterior + centro + huecos puros de papel blanco y aplica descontaminación HD
    sobre blanco para eliminar bordes de sierra blancos.
    """
    raw = Image.open(src_path).convert("RGB")
    arr0 = np.asarray(raw, dtype=np.float32)
    lum0 = 0.299 * arr0[:, :, 0] + 0.587 * arr0[:, :, 1] + 0.114 * arr0[:, :, 2]
    sat0 = arr0.max(axis=2) - arr0.min(axis=2)
    fg0 = ~((lum0 >= 244.0) & (sat0 <= 14.0))
    ys0, xs0 = np.where(fg0)
    x1, y1, x2, y2 = int(xs0.min()), int(ys0.min()), int(xs0.max()) + 1, int(ys0.max()) + 1

    side0 = max(x2 - x1, y2 - y1)
    pad0 = 12
    sq_side = side0 + 2 * pad0
    sq = Image.new("RGB", (sq_side, sq_side), (255, 255, 255))
    crop0 = raw.crop((x1, y1, x2, y2))
    sq.paste(crop0, ((sq_side - crop0.width) // 2, (sq_side - crop0.height) // 2))

    target_sq = round(PLATE_DIAM_PX * (sq_side / side0))
    up_im = upscale_hd_clean(sq, target_sq, target_sq, SCRATCH_DIR, src_path.stem)

    arr = np.asarray(up_im, dtype=np.float32)
    h, w = arr.shape[:2]
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    sat = arr.max(axis=2) - arr.min(axis=2)
    is_paper = (lum >= 243.0) & (sat <= 15.0)

    seeds = border_seeds(h, w, step=16) + [(h // 2, w // 2)]
    for deg in range(0, 360, 15):
        rad = math.radians(deg)
        seeds.append((int(h / 2 + h * 0.12 * math.sin(rad)), int(w / 2 + w * 0.12 * math.cos(rad))))

    bg_mask = flood_fill_seeds(is_paper, seeds)

    if clear_pure_white_pockets:
        rem = is_paper & (~bg_mask)
        pure_white = (lum >= 247.0) & (sat <= 12.0) & rem
        vis = np.zeros((h, w), dtype=bool)
        ys_pw, xs_pw = np.where(pure_white)
        for sy, sx in zip(ys_pw.tolist(), xs_pw.tolist()):
            if vis[sy, sx]:
                continue
            cq = deque([(sy, sx)])
            vis[sy, sx] = True
            pts = []
            while cq:
                cy, cx = cq.popleft()
                pts.append((cy, cx))
                for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < h and 0 <= nx < w and rem[ny, nx] and not vis[ny, nx]:
                        vis[ny, nx] = True
                        cq.append((ny, nx))
            if len(pts) >= 120:
                mean_l = float(np.mean([lum[p] for p in pts]))
                if mean_l >= 251.2:
                    for cy, cx in pts:
                        bg_mask[cy, cx] = True

    matted = matte_from_white_bg(up_im, bg_mask, edge_radius_px=6)
    a0 = np.asarray(matted.getchannel("A"))
    ys, xs = np.where(a0 >= 18)
    vx0, vy0, vx1, vy1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
    pad = 12
    px0 = max(0, vx0 - pad)
    py0 = max(0, vy0 - pad)
    px1 = min(matted.width, vx1 + pad)
    py1 = min(matted.height, vy1 + pad)
    sub = matted.crop((px0, py0, px1, py1))

    sx = PLATE_DIAM_PX / max(vx1 - vx0, 1)
    sy = PLATE_DIAM_PX / max(vy1 - vy0, 1)
    resized = finalize_dtf_rgba(
        sub,
        target_size=(max(1, round(sub.width * sx)), max(1, round(sub.height * sy))),
        alpha_floor=28,
        alpha_ceil=232,
        tight_crop=True,
    )
    if resized.size != (PLATE_DIAM_PX, PLATE_DIAM_PX):
        resized = resized.resize((PLATE_DIAM_PX, PLATE_DIAM_PX), Image.Resampling.LANCZOS)
    final_plate = Image.new("RGBA", (PLATE_DIAM_PX, PLATE_DIAM_PX), (0, 0, 0, 0))
    final_plate.paste(resized, (0, 0), resized)
    return final_plate


def find_best_cut_offset_deg(plate_im: Image.Image, preferred_offset: float) -> float:
    """
    Elige un ángulo de corte `offset + k*90°` cerca de `preferred_offset` que minimice la cantidad
    de píxeles no-transparentes atravesados por las 4 líneas de corte (evitando cortar moños/piñas/esferas).
    """
    a = np.asarray(plate_im.getchannel("A"))
    h, w = a.shape
    cy, cx = h / 2.0, w / 2.0
    r_vals = np.linspace(h * 0.24, h * 0.495, 220)

    best_off = preferred_offset
    best_score = float("inf")
    # Buscar dentro de +-18° alrededor del ángulo preferido para mantener arcos balanceados
    for cand in np.linspace(preferred_offset - 18.0, preferred_offset + 18.0, 73):
        score = 0.0
        for k in range(4):
            ang = math.radians(cand + k * 90.0)
            # Promedio de opacidad en banda estrecha +-1.2° alrededor del corte
            for da in (-1.0, 0.0, 1.0):
                rad = math.radians(cand + k * 90.0 + da)
                xs = np.clip((cx + r_vals * math.sin(rad)).astype(int), 0, w - 1)
                ys = np.clip((cy - r_vals * math.cos(rad)).astype(int), 0, h - 1)
                score += float((a[ys, xs] > 32).sum())
        # Penalizar levemente alejarse del preferido para desempatar
        score += abs(cand - preferred_offset) * 0.35
        if score < best_score:
            best_score = score
            best_off = float(cand)
    return best_off


def slice_plate_into_4_arcs(plate_im: Image.Image, cut_offset_deg: float) -> list[Image.Image]:
    """
    Corta un anillo completo en 4 sectores de 90° según `cut_offset_deg + k*90°`
    (ángulos medidos en sentido horario desde las 12 en punto = 0°), rota cada sector para
    que quede horizontal en forma de puente (⌒) y recorta al contenido real.
    """
    w, h = plate_im.size
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    yy, xx = np.mgrid[0:h, 0:w]
    # Ángulo horario desde las 12 en punto: 0=arriba, 90=derecha, 180=abajo, 270=izquierda
    theta = (np.degrees(np.arctan2(xx - cx, -(yy - cy))) + 360.0) % 360.0

    src_arr = np.asarray(plate_im)
    arcs: list[Image.Image] = []
    for k in range(4):
        start_deg = (cut_offset_deg + k * 90.0) % 360.0
        rel = (theta - start_deg + 360.0) % 360.0
        in_sector = rel < 90.0

        sec_arr = src_arr.copy()
        sec_arr[~in_sector, 3] = 0
        sec_im = Image.fromarray(sec_arr, mode="RGBA")

        # El centro del arco está en `mid_deg = start_deg + 45°`.
        # Rotamos `+mid_deg` en sentido horario (PIL rotate es antihorario -> `rotate(+mid_deg)` lleva `mid_deg` a 0° arriba!)
        mid_deg = start_deg + 45.0
        rot_im = sec_im.rotate(mid_deg, resample=Image.Resampling.BICUBIC, expand=True)
        ra = np.asarray(rot_im.getchannel("A"))
        ys, xs = np.where(ra >= 16)
        arc_crop = rot_im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
        arcs.append(arc_crop)
    return arcs


def find_bands(mask_1d: np.ndarray, min_len: int = 30) -> list[tuple[int, int]]:
    bands: list[tuple[int, int]] = []
    in_b = False
    start = 0
    for i, val in enumerate(mask_1d):
        if val and not in_b:
            in_b = True
            start = i
        elif not val and in_b:
            in_b = False
            if i - start >= min_len:
                bands.append((start, i))
    if in_b and len(mask_1d) - start >= min_len:
        bands.append((start, len(mask_1d)))
    return bands


def extract_sticker_icons(src_path: Path, expected_rows: int, expected_cols: int, slug: str) -> list[Image.Image]:
    """
    Extrae los íconos individuales de la grilla usando bandas vacías (filas primero o columnas primero),
    limpia el fondo blanco exterior (protegiendo todos los blancos propios internos) y
    escala cada ícono proporcionalmente a 2.80 cm (331 px) de altura @ 300 DPI.
    """
    raw = Image.open(src_path).convert("RGB")
    arr = np.asarray(raw, dtype=np.float32)
    h, w = arr.shape[:2]
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    sat = arr.max(axis=2) - arr.min(axis=2)
    is_fg = ~((lum >= 242.0) & (sat <= 16.0))

    cells: list[tuple[int, int, int, int, int, int, int, int]] = []  # (c1, r1, c2, r2, lx, ty, rx, by)
    row_bands = find_bands(is_fg.sum(axis=1) > 0, min_len=30)
    if len(row_bands) == expected_rows:
        for ri, (r1, r2) in enumerate(row_bands):
            ty = 0 if ri == 0 else (row_bands[ri - 1][1] + r1) // 2
            by = h if ri == len(row_bands) - 1 else (r2 + row_bands[ri + 1][0]) // 2
            col_bands = find_bands(is_fg[r1:r2, :].sum(axis=0) > 0, min_len=30)
            assert len(col_bands) == expected_cols, f"{src_path.name} row {r1}..{r2}: got {len(col_bands)} cols != {expected_cols}"
            for ci, (c1, c2) in enumerate(col_bands):
                lx = 0 if ci == 0 else (col_bands[ci - 1][1] + c1) // 2
                rx = w if ci == len(col_bands) - 1 else (c2 + col_bands[ci + 1][0]) // 2
                cells.append((c1, r1, c2, r2, lx, ty, rx, by))
    else:
        col_bands = find_bands(is_fg.sum(axis=0) > 0, min_len=30)
        assert len(col_bands) == expected_cols, f"{src_path.name}: rows={len(row_bands)}, cols={len(col_bands)}"
        grid_cols: list[list[tuple[int, int, int, int, int, int, int, int]]] = []
        for ci, (c1, c2) in enumerate(col_bands):
            lx = 0 if ci == 0 else (col_bands[ci - 1][1] + c1) // 2
            rx = w if ci == len(col_bands) - 1 else (c2 + col_bands[ci + 1][0]) // 2
            r_bands = find_bands(is_fg[:, c1:c2].sum(axis=1) > 0, min_len=30)
            assert len(r_bands) == expected_rows, f"{src_path.name} col {c1}..{c2}: got {len(r_bands)} rows != {expected_rows}"
            col_cells = []
            for ri, (r1, r2) in enumerate(r_bands):
                ty = 0 if ri == 0 else (r_bands[ri - 1][1] + r1) // 2
                by = h if ri == len(r_bands) - 1 else (r2 + r_bands[ri + 1][0]) // 2
                col_cells.append((c1, r1, c2, r2, lx, ty, rx, by))
            grid_cols.append(col_cells)
        for r in range(expected_rows):
            for c in range(expected_cols):
                cells.append(grid_cols[c][r])

    icons: list[Image.Image] = []
    for idx, (c1, r1, c2, r2, lx, ty, rx, by) in enumerate(cells, start=1):
        pad = 6
        cx1, cy1 = max(lx, c1 - pad), max(ty, r1 - pad)
        cx2, cy2 = min(rx, c2 + pad), min(by, r2 + pad)
        cell_rgb = raw.crop((cx1, cy1, cx2, cy2))

        # Escalar 4x con Catrom sin pre-sharpen para descontaminación HD sobre blanco
        up_cell = upscale_hd_clean(cell_rgb, cell_rgb.width * 4, cell_rgb.height * 4, SCRATCH_DIR, f"st_{slug}_{idx}")

        ca = np.asarray(up_cell, dtype=np.float32)
        ch, cw = ca.shape[:2]
        clum = 0.299 * ca[:, :, 0] + 0.587 * ca[:, :, 1] + 0.114 * ca[:, :, 2]
        csat = ca.max(axis=2) - ca.min(axis=2)
        c_paper = (clum >= 242.0) & (csat <= 16.0)

        seeds = border_seeds(ch, cw, step=1)
        if slug == "set1-acuarela" and idx == 12:
            seeds.append((ch // 2, cw // 2))
        elif slug == "set3-kawaii" and idx == 2:
            seeds.append((int(ch * 0.56), cw // 2))
        c_bg = flood_fill_seeds(c_paper, seeds)

        # Limpiar únicamente el hueco interior del asa de la taza roja (set1-acuarela #7)
        if slug == "set1-acuarela" and idx == 7:
            hx1, hx2 = int(cw * 0.76), int(cw * 0.94)
            hy1, hy2 = int(ch * 0.54), int(ch * 0.80)
            roi = c_paper[hy1:hy2, hx1:hx2] & (~c_bg[hy1:hy2, hx1:hx2])
            if roi.any():
                ry, rx = np.where(roi)
                best_i = int(np.argmax(clum[hy1 + ry, hx1 + rx]))
                c_bg |= flood_fill_seeds(c_paper, [(hy1 + int(ry[best_i]), hx1 + int(rx[best_i]))])

        matted_cell = matte_from_white_bg(up_cell, c_bg, edge_radius_px=6)
        a0 = np.asarray(matted_cell.getchannel("A"))
        ya, xa = np.where(a0 >= 18)
        vx0, vy0, vx1, vy1 = int(xa.min()), int(ya.min()), int(xa.max()) + 1, int(ya.max()) + 1
        pad_px = 12
        px0 = max(0, vx0 - pad_px)
        py0 = max(0, vy0 - pad_px)
        px1 = min(matted_cell.width, vx1 + pad_px)
        py1 = min(matted_cell.height, vy1 + pad_px)
        sub_cell = matted_cell.crop((px0, py0, px1, py1))

        # Escalar proporcionalmente a 2.80 cm (331 px) de altura sin halo de sierra blanco
        scale = STICKER_H_PX / max(vy1 - vy0, 1)
        tw = max(1, round(sub_cell.width * scale))
        th = max(1, round(sub_cell.height * scale))
        final_icon = finalize_dtf_rgba(sub_cell, target_size=(tw, th), alpha_floor=28, alpha_ceil=232, tight_crop=True)
        if final_icon.height != STICKER_H_PX:
            new_w = max(1, round(final_icon.width * (STICKER_H_PX / final_icon.height)))
            final_icon = final_icon.resize((new_w, STICKER_H_PX), Image.Resampling.LANCZOS)
        final_icon.save(STICKER_DIR / f"{slug}-{idx:02d}.png", dpi=(DPI, DPI))
        icons.append(final_icon)

    return icons


def build_horizontal_strip(icons: list[Image.Image], max_w_mm: float = 486.0, gap_mm: float = 4.5) -> Image.Image:
    """Arma una tira horizontal de hasta `max_w_mm` de ancho repitiendo en orden circular los íconos del set."""
    max_w_px = mm_to_px(max_w_mm)
    gap_px = mm_to_px(gap_mm)
    chosen: list[Image.Image] = []
    cur_w = 0
    idx = 0
    while True:
        ic = icons[idx % len(icons)]
        add_w = ic.width if not chosen else gap_px + ic.width
        if cur_w + add_w > max_w_px:
            break
        chosen.append(ic)
        cur_w += add_w
        idx += 1
        # Asegurar al menos todos los íconos del set una vez; si ya están todos, seguir llenando hasta ~max_w_px
    strip = Image.new("RGBA", (cur_w, STICKER_H_PX), (0, 0, 0, 0))
    x = 0
    for ic in chosen:
        strip.paste(ic, (x, 0), ic)
        x += ic.width + gap_px
    return strip


def dilate_euclid(mask_bool: np.ndarray, radius_px: int) -> np.ndarray:
    """Dilatación euclidiana exacta con disco circular de radio `radius_px` mediante FFT."""
    if radius_px <= 0:
        return mask_bool
    yy, xx = np.mgrid[-radius_px : radius_px + 1, -radius_px : radius_px + 1]
    disk = ((xx * xx + yy * yy) <= radius_px * radius_px).astype(np.float32)
    h, w = mask_bool.shape
    kh, kw = disk.shape
    # Acolchar para evitar wrap-around en bordes
    pad_h, pad_w = h + kh - 1, w + kw - 1
    fh = 1 << pad_h.bit_length()
    fw = 1 << pad_w.bit_length()
    conv = np.fft.irfft2(
        np.fft.rfft2(mask_bool.astype(np.float32), (fh, fw)) * np.fft.rfft2(disk, (fh, fw)),
        (fh, fw),
    )
    oy, ox = kh // 2, kw // 2
    return conv[oy : oy + h, ox : ox + w] > 0.5


def pack_hybrid_arcs_under_1m(
    all_arcs: list[tuple[str, Image.Image]],
    top_margin_px: int,
    min_gap_mm: float = 7.2,
) -> tuple[list[tuple[str, int, int, Image.Image]], int, tuple[int, int, int, int]]:
    """
    Empaqueta los 32 arcos de 90° (8 platos completos) en <= 88.5 cm de alto:
      - Fila 5 (horizontal ⌒, 2 cols x 2): 2x plato-01-arco-4 (19.14 cm) + 2x plato-02-arco-3 (17.75 cm),
        dejando un hueco libre a la derecha (~11.0 x 11.0 cm) para 9 stickers extra.
      - Filas 1-4: los 28 arcos restantes rotados 90° en 4 filas x 7 arcos verticales anidados.
    """
    scale = 4  # 75 DPI (1 px_s = 0.3387 mm)
    r_s = math.ceil(min_gap_mm * PX_PER_MM / scale)
    sheet_w_s = math.ceil(SHEET_W_PX / scale)
    margin_x_s = math.ceil(mm_to_px(5.0) / scale)
    row_gap_px = mm_to_px(7.1)

    # Separar los arcos extremos/más altos de plato-02 para la Fila 5 horizontal (2 cols x 2)
    row5_col1 = [it for it in all_arcs if it[0].startswith("plato-02-pino-casitas-vela-u") and it[0].endswith("-a4")]
    row5_col2 = [it for it in all_arcs if it[0].startswith("plato-02-pino-casitas-vela-u") and it[0].endswith("-a1")]
    row5_names = {n for n, _ in (row5_col1 + row5_col2)}
    assert len(row5_col1) == 2 and len(row5_col2) == 2

    rem_vertical = [(n, im.rotate(90, expand=True)) for n, im in all_arcs if n not in row5_names]
    assert len(rem_vertical) == 28

    # Ordenar por ancho ascendente, repartir en 4 filas de 7 y agrupar los más altos (arco-4 y arco-3 de plato-01)
    # en Fila 1 y Fila 2 para minimizar la suma de alturas de las 4 filas.
    ordered_v = sorted(rem_vertical, key=lambda x: x[1].width)
    vrows: list[list[tuple[str, Image.Image]]] = [[], [], [], []]
    for i, item in enumerate(ordered_v):
        vrows[i % 4].append(item)

    for ri in range(1, 4):
        for idx, it in enumerate(vrows[ri]):
            if "plato-01-corona-pino-mono-arco-4" in it[0]:
                best_j = min(
                    (j for j, x in enumerate(vrows[0]) if "plato-01-corona-pino-mono-arco-4" not in x[0]),
                    key=lambda j: abs(vrows[0][j][1].width - it[1].width),
                )
                vrows[ri][idx], vrows[0][best_j] = vrows[0][best_j], vrows[ri][idx]

    for ri in (0, 2, 3):
        for idx, it in enumerate(vrows[ri]):
            if "plato-01-corona-pino-mono-arco-3" in it[0]:
                best_j = min(
                    (j for j, x in enumerate(vrows[1]) if "plato-01-corona-pino-mono-arco-3" not in x[0]),
                    key=lambda j: abs(vrows[1][j][1].width - it[1].width),
                )
                vrows[ri][idx], vrows[1][best_j] = vrows[1][best_j], vrows[ri][idx]

    vrows = [sorted(r, key=lambda x: x[1].width) for r in vrows]

    placements: list[tuple[str, int, int, Image.Image]] = []
    cur_y_px = top_margin_px

    for ri, row in enumerate(vrows):
        row_h_px = max(im.height for _, im in row)
        row_h_s = math.ceil(row_h_px / scale) + 4
        occ = np.zeros((row_h_s, sheet_w_s), dtype=bool)
        row_placed = []
        max_x_s = margin_x_s
        for name, im in row:
            aw_s = max(1, math.ceil(im.width / scale))
            ah_s = max(1, math.ceil(im.height / scale))
            fg = np.asarray(im.getchannel("A").resize((aw_s, ah_s), Image.Resampling.BILINEAR)) > 8
            dil = dilate_euclid(fg, r_s)
            y_off_px = (row_h_px - im.height) // 2
            y_off_s = y_off_px // scale
            found_x_s = None
            for xs in range(margin_x_s, sheet_w_s - margin_x_s - aw_s + 1, 2):
                if not np.any(occ[y_off_s : y_off_s + ah_s, xs : xs + aw_s] & dil):
                    found_x_s = xs
                    break
            assert found_x_s is not None, f"Fila vertical {ri + 1} no pudo ubicar {name}"
            occ[y_off_s : y_off_s + ah_s, found_x_s : found_x_s + aw_s] |= fg
            max_x_s = max(max_x_s, found_x_s + aw_s)
            row_placed.append((name, found_x_s * scale, cur_y_px + y_off_px, im))

        # Centrar horizontalmente toda la fila dentro de 50.0 cm
        used_w_px = (max_x_s - margin_x_s) * scale
        shift_x = (SHEET_W_PX - used_w_px) // 2 - margin_x_s * scale
        for name, x_px, y_px, im in row_placed:
            placements.append((name, x_px + shift_x, y_px, im))

        cur_y_px += row_h_px + row_gap_px

    # Fila 5 horizontal: 2 columnas x 2 arcos anidados verticalmente (verificando contra Fila 4 para ajustar al mm)
    r5_y_start = cur_y_px - mm_to_px(10.0)
    col1_x_px = mm_to_px(5.5)
    col1_w_px = max(im.width for _, im in row5_col1)
    col2_x_px = col1_x_px + col1_w_px + mm_to_px(7.5)
    col2_w_px = max(im.width for _, im in row5_col2)

    # Construir máscara global de Filas 1-4 en zona [r5_y_start .. cur_y_px + 500*scale] para anidar Fila 5
    global_occ_h_s = math.ceil((cur_y_px + 2000) / scale)
    global_occ = np.zeros((global_occ_h_s, sheet_w_s), dtype=bool)
    for _, px, py, im in placements:
        aws = max(1, math.ceil(im.width / scale))
        ahs = max(1, math.ceil(im.height / scale))
        fg = np.asarray(im.getchannel("A").resize((aws, ahs), Image.Resampling.BILINEAR)) > 8
        xs, ys = px // scale, py // scale
        global_occ[ys : ys + ahs, xs : xs + aws] |= fg

    r5_actual_top = cur_y_px + 2000
    r5_max_bottom = r5_y_start
    for col_x_px, col_w_px, pair in ((col1_x_px, col1_w_px, row5_col1), (col2_x_px, col2_w_px, row5_col2)):
        for name, im in pair:
            aw_s = max(1, math.ceil(im.width / scale))
            ah_s = max(1, math.ceil(im.height / scale))
            fg = np.asarray(im.getchannel("A").resize((aw_s, ah_s), Image.Resampling.BILINEAR)) > 8
            dil = dilate_euclid(fg, r_s)
            xo_px = (col_w_px - im.width) // 2
            x_s = (col_x_px + xo_px) // scale
            y_start_s = r5_y_start // scale
            found_y_s = next(
                (
                    ys
                    for ys in range(y_start_s, global_occ_h_s - ah_s, 1)
                    if not np.any(global_occ[ys : ys + ah_s, x_s : x_s + aw_s] & dil)
                ),
                None,
            )
            assert found_y_s is not None, f"Fila 5 no pudo ubicar {name}"
            global_occ[found_y_s : found_y_s + ah_s, x_s : x_s + aw_s] |= fg
            py = found_y_s * scale
            placements.append((name, col_x_px + xo_px, py, im))
            r5_actual_top = min(r5_actual_top, py)
            r5_max_bottom = max(r5_max_bottom, py + im.height)

    # Rectángulo libre a la derecha de Fila 5 (dejando >= 7.5 mm de margen respecto de col2)
    right_box_x1 = col2_x_px + col2_w_px + mm_to_px(7.5)
    right_box_x2 = SHEET_W_PX - mm_to_px(5.5)
    right_box = (right_box_x1, max(r5_actual_top, cur_y_px), right_box_x2, r5_max_bottom)
    return placements, r5_max_bottom, right_box


def verify_exact_alpha_clearance(
    arc_placements: list[tuple[str, int, int, Image.Image]],
    extra_placements: list[tuple[str, int, int, Image.Image]],
    sheet_w: int,
    sheet_h: int,
    min_arc_gap_mm: float = 7.0,
    min_extra_gap_mm: float = 4.0,
) -> None:
    """
    Verifica sobre las máscaras alfa a 150 DPI (half = 2) con disco euclidiano exacto:
      - Entre cualquier par de los 32 arcos haya >= 7.0 mm de transparencia limpia.
      - Entre stickers/tiras y cualquier arco o sticker vecino haya >= 4.0 mm limpios.
    """
    half = 2
    sw, sh = math.ceil(sheet_w / half), math.ceil(sheet_h / half)
    r_arc_h = math.floor(min_arc_gap_mm * PX_PER_MM / half)
    r_ext_h = math.floor(min_extra_gap_mm * PX_PER_MM / half)

    # Construir máscara global de arcos por ID
    arc_occ = np.zeros((sh, sw), dtype=np.int16)
    for idx, (name, x, y, im) in enumerate(arc_placements, start=1):
        xs, ys = x // half, y // half
        ws, hs = max(1, math.ceil(im.width / half)), max(1, math.ceil(im.height / half))
        fg = np.asarray(im.getchannel("A").resize((ws, hs), Image.Resampling.BILINEAR)) > 12
        dil = dilate_euclid(fg, r_arc_h)

        # Chequear en ventana acolchada del tamaño de dil (ya dil tiene mismo shape que fg)
        y1, y2 = max(0, ys), min(sh, ys + hs)
        x1, x2 = max(0, xs), min(sw, xs + ws)
        roi = arc_occ[y1:y2, x1:x2]
        hits = roi[dil[: y2 - y1, : x2 - x1]]
        hits = hits[hits > 0]
        assert len(hits) == 0, f"Violación de margen (< {min_arc_gap_mm} mm) entre {name} y arco {hits[0]}"
        roi[fg[: y2 - y1, : x2 - x1]] = idx

    # Chequear tiras y stickers contra arcos y entre sí
    all_occ = (arc_occ > 0).astype(np.int16)
    for idx, (name, x, y, im) in enumerate(extra_placements, start=100):
        xs, ys = x // half, y // half
        ws, hs = max(1, math.ceil(im.width / half)), max(1, math.ceil(im.height / half))
        fg = np.asarray(im.getchannel("A").resize((ws, hs), Image.Resampling.BILINEAR)) > 12
        dil = dilate_euclid(fg, r_ext_h)
        y1, y2 = max(0, ys), min(sh, ys + hs)
        x1, x2 = max(0, xs), min(sw, xs + ws)
        roi = all_occ[y1:y2, x1:x2]
        hits = roi[dil[: y2 - y1, : x2 - x1]]
        hits = hits[hits > 0]
        assert len(hits) == 0, f"Colisión (< {min_extra_gap_mm} mm) en {name} con id {hits[0]}"
        roi[fg[: y2 - y1, : x2 - x1]] = idx

    print(
        f"VERIFICACION ALFA OK: {len(arc_placements)} arcos (>= {min_arc_gap_mm:.1f} mm euclidiano) "
        f"+ {len(extra_placements)} piezas de stickers/tiras, 0 colisiones."
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true", help="Regenerar anillos, arcos y stickers desde masters-hd")
    parser.add_argument("--assets-only", action="store_true", help="Solo regenerar anillos, arcos, stickers, tiras y previews (sin plancha Parte 2)")
    args = parser.parse_args()

    PNG_DIR.mkdir(parents=True, exist_ok=True)
    ARC_DIR.mkdir(parents=True, exist_ok=True)
    STICKER_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    for old in PNG_DIR.glob("plancha-uv-parte2-*.png"):
        old.unlink()

    plate_specs = [
        ("plato-01-corona-pino-mono", "plato-01-corona-pino-mono-hd.png", 45.0),
        ("plato-02-pino-casitas-vela", "plato-02-pino-casitas-vela-hd.png", 45.0),
        ("plato-03-esferas-colgantes", "plato-03-esferas-colgantes-hd.png", 45.0),
        ("plato-04-acebo-borde-rojo", "plato-04-acebo-borde-rojo-hd.png", 18.0),
    ]

    all_arcs_for_sheet: list[tuple[str, Image.Image]] = []
    ring_paths: list[Path] = []

    for slug, master_name, pref_deg in plate_specs:
        ring_out = PNG_DIR / f"{slug}-anillo-completo-26.2cm-300dpi.png"
        arc_outs = [ARC_DIR / f"{slug}-arco-{ai}-300dpi.png" for ai in range(1, 5)]
        if not args.force and ring_out.exists() and all(p.exists() for p in arc_outs):
            ring_paths.append(ring_out)
            arcs = [Image.open(p).convert("RGBA") for p in arc_outs]
            print(f"Cargado cache {slug}: anillo + 4 arcos")
        else:
            plate_im = remove_plate_bg_hd(MASTERS_DIR / master_name, clear_pure_white_pockets=True)
            plate_im.save(ring_out, dpi=(DPI, DPI))
            ring_paths.append(ring_out)
            cut_deg = find_best_cut_offset_deg(plate_im, pref_deg)
            arcs = slice_plate_into_4_arcs(plate_im, cut_deg)
            print(f"OK {slug}: anillo 26.2x26.2 cm + 4 arcos 90° (corte {cut_deg:.1f}°), alturas={[a.height for a in arcs]}")
            for ai, arc_im in enumerate(arcs, start=1):
                arc_im.save(arc_outs[ai - 1], dpi=(DPI, DPI))

        for ai, arc_im in enumerate(arcs, start=1):
            for copy_idx in (1, 2):
                all_arcs_for_sheet.append((f"{slug}-u{copy_idx}-a{ai}", arc_im))

    assert len(all_arcs_for_sheet) == 32

    # 2. Cargar o extraer los 3 sets de stickers a 2.80 cm de alto
    def load_or_extract(src_name: str, rows: int, cols: int, slug: str) -> list[Image.Image]:
        expected = rows * cols
        paths = [STICKER_DIR / f"{slug}-{i:02d}.png" for i in range(1, expected + 1)]
        if not args.force and all(p.exists() for p in paths):
            print(f"Cargado cache stickers {slug}: {expected} íconos")
            return [Image.open(p).convert("RGBA") for p in paths]
        return extract_sticker_icons(MASTERS_DIR / src_name, rows, cols, slug)

    set1_icons = load_or_extract("stickers-set1-acuarela-hd.png", 4, 3, "set1-acuarela")
    set2_icons = load_or_extract("stickers-set2-cartoon-hd.png", 3, 4, "set2-cartoon")
    set3_icons = load_or_extract("stickers-set3-kawaii-hd.png", 3, 5, "set3-kawaii")

    strip1 = build_horizontal_strip(set1_icons, max_w_mm=486.0, gap_mm=4.2)
    strip2 = build_horizontal_strip(set2_icons, max_w_mm=486.0, gap_mm=4.2)
    strip3 = build_horizontal_strip(set3_icons, max_w_mm=486.0, gap_mm=4.2)

    strip1_path = PNG_DIR / "tira-set1-acuarela-48.6x2.8cm-300dpi.png"
    strip2_path = PNG_DIR / "tira-set2-cartoon-48.6x2.8cm-300dpi.png"
    strip3_path = PNG_DIR / "tira-set3-kawaii-48.6x2.8cm-300dpi.png"
    strip1.save(strip1_path, dpi=(DPI, DPI))
    strip2.save(strip2_path, dpi=(DPI, DPI))
    strip3.save(strip3_path, dpi=(DPI, DPI))
    print(
        f"OK Tiras (alto {STICKER_H_MM/10:.1f} cm): "
        f"Set1={strip1.width/PX_PER_MM/10:.1f}cm, Set2={strip2.width/PX_PER_MM/10:.1f}cm, Set3={strip3.width/PX_PER_MM/10:.1f}cm"
    )

    # Previews individuales y zoom 1:1 en fondo oscuro #181A1D (siempre disponibles tras extraer activos)
    ring_grid = Image.new("RGB", (1400, 1400), (102, 108, 117))
    for i, rp in enumerate(ring_paths):
        rim = Image.open(rp).convert("RGBA").resize((660, 660), Image.Resampling.LANCZOS)
        rr, rc = divmod(i, 2)
        ring_grid.paste(rim, (20 + rc * 700, 20 + rr * 700), rim)
    ring_grid.save(SCRATCH_DIR / "preview_platos_27cm_4_anillos.png")

    strips = [strip1, strip2, strip3]
    st_bg = Image.new("RGB", (SHEET_W_PX, 3 * STICKER_H_PX + 200), (24, 26, 29))
    sy = 40
    for st in strips:
        st_bg.paste(st, ((SHEET_W_PX - st.width) // 2, sy), st)
        sy += STICKER_H_PX + 60
    st_bg.thumbnail((1600, 1600))
    st_bg.save(SCRATCH_DIR / "preview_tiras_stickers_3sets.png")

    z_uv = Image.new("RGB", (2200, 1850), (24, 26, 29))
    for i, ridx in enumerate((0, 1, 3)):
        rim = Image.open(ring_paths[ridx]).convert("RGBA")
        crop_p = rim.crop((rim.width // 2 - 330, rim.height - 620, rim.width // 2 + 330, rim.height))
        z_uv.paste(crop_p, (40 + i * 710, 30), crop_p)
    for si, st in enumerate(strips):
        s_crop = st.crop((0, 0, min(st.width, 2120), st.height))
        z_uv.paste(s_crop, (40, 700 + si * 370), s_crop)
    z_uv.save(SCRATCH_DIR / "preview_uv_zoom_dark.png")

    if args.assets_only:
        print("ASSETS + PREVIEWS OK (--assets-only).")
        return

    # 3. Empaquetado híbrido de los 32 arcos (4 filas x 7 verticales + Fila 5 2x2 horizontales)
    top_margin_px = mm_to_px(4.5)
    arc_placements, arcs_bottom_y, (rx1, ry1, rx2, ry2) = pack_hybrid_arcs_under_1m(
        all_arcs_for_sheet,
        top_margin_px=top_margin_px,
        min_gap_mm=7.2,
    )
    print(
        f"32 arcos empaquetados en altura: {arcs_bottom_y / PX_PER_MM / 10:.2f} cm | "
        f"Hueco derecho Fila 5: {(rx2 - rx1)/PX_PER_MM/10:.2f} x {(ry2 - ry1)/PX_PER_MM/10:.2f} cm"
    )

    # 4. Franja inferior con las 3 tiras horizontales completas (Set 1, Set 2, Set 3)
    strip_gap_y = mm_to_px(3.8)
    strips_top_y = arcs_bottom_y + mm_to_px(4.8)
    strips = [strip1, strip2, strip3]
    total_h_px = strips_top_y + len(strips) * STICKER_H_PX + (len(strips) - 1) * strip_gap_y + mm_to_px(4.5)
    sheet_h_cm = total_h_px / PX_PER_MM / 10.0
    assert total_h_px <= MAX_SHEET_H_PX, f"Plancha UV Parte 2 excede 100 cm: {sheet_h_cm:.2f} cm"

    extra_placements: list[tuple[str, int, int, Image.Image]] = []
    cy_strip = strips_top_y
    for s_idx, st in enumerate(strips, start=1):
        sx = (SHEET_W_PX - st.width) // 2
        extra_placements.append((f"tira-set{s_idx}", sx, cy_strip, st))
        cy_strip += STICKER_H_PX + strip_gap_y

    # 5. Llenar el hueco derecho de Fila 5 con 3 filas x 3 íconos (Set 1, Set 2, Set 3)
    right_zone_w = rx2 - rx1
    col_gap_r = mm_to_px(4.2)
    row_gap_r = mm_to_px(4.5)
    sets_extra = [("set1", set1_icons[:3]), ("set2", set2_icons[:3]), ("set3", set3_icons[:3])]
    block_h = 3 * STICKER_H_PX + 2 * row_gap_r
    cur_ry = ry1 + max(0, ((ry2 - ry1) - block_h) // 2)
    extra_sticker_count = 0
    for sname, icons3 in sets_extra:
        if cur_ry + STICKER_H_PX > ry2:
            break
        row_icons = []
        rw = 0
        for ic in icons3:
            add = ic.width if not row_icons else col_gap_r + ic.width
            if rw + add <= right_zone_w:
                row_icons.append(ic)
                rw += add
        rx = rx1 + (right_zone_w - rw) // 2
        for k, ic in enumerate(row_icons, start=1):
            extra_placements.append((f"extra-{sname}-{k}", rx, cur_ry, ic))
            rx += ic.width + col_gap_r
            extra_sticker_count += 1
        cur_ry += STICKER_H_PX + row_gap_r

    # Verificación estricta de colisiones y margen euclidiano >= 7.0 mm entre los 32 arcos
    verify_exact_alpha_clearance(
        arc_placements,
        extra_placements,
        SHEET_W_PX,
        total_h_px,
        min_arc_gap_mm=ARC_MIN_GAP_MM,
        min_extra_gap_mm=4.0,
    )

    canvas = Image.new("RGBA", (SHEET_W_PX, total_h_px), (0, 0, 0, 0))
    for _, ax, ay, aim in arc_placements:
        canvas.paste(aim, (ax, ay), aim)
    for _, ex, ey, eim in extra_placements:
        canvas.paste(eim, (ex, ey), eim)

    out_sheet = PNG_DIR / f"plancha-uv-parte2-platos27cm-y-tiras-navidad-50x{sheet_h_cm:.1f}cm-300dpi.png"
    canvas.save(out_sheet, dpi=(DPI, DPI))
    assert canvas.mode == "RGBA"
    assert canvas.size == (SHEET_W_PX, total_h_px)
    print(
        f"OK Plancha UV Parte 2: {out_sheet.name} -> {SHEET_W_PX}x{total_h_px} px "
        f"(50.0 x {sheet_h_cm:.2f} cm @ 300 DPI, 32 arcos [8 platos] + 3 tiras + {extra_sticker_count} stickers extra)"
    )

    # Previews sobre gris medio #666C75 para inspección visual obligatoria
    ring_grid = Image.new("RGB", (1400, 1400), (102, 108, 117))
    for i, rp in enumerate(ring_paths):
        rim = Image.open(rp).convert("RGBA").resize((660, 660), Image.Resampling.LANCZOS)
        rr, rc = divmod(i, 2)
        ring_grid.paste(rim, (20 + rc * 700, 20 + rr * 700), rim)
    ring_grid.save(SCRATCH_DIR / "preview_platos_27cm_4_anillos.png")

    st_bg = Image.new("RGB", (SHEET_W_PX, 3 * STICKER_H_PX + 200), (24, 26, 29))
    sy = 40
    for st in strips:
        st_bg.paste(st, ((SHEET_W_PX - st.width) // 2, sy), st)
        sy += STICKER_H_PX + 60
    st_bg.thumbnail((1600, 1600))
    st_bg.save(SCRATCH_DIR / "preview_tiras_stickers_3sets.png")

    sh_bg = Image.new("RGB", (SHEET_W_PX, total_h_px), (102, 108, 117))
    sh_bg.paste(canvas, (0, 0), canvas)
    sh_bg.thumbnail((1400, 2400))
    sh_bg.save(SCRATCH_DIR / "preview_plancha_uv_parte2_platos_tiras.png")

    zoom = sh_bg.crop((0, 0, sh_bg.width, int(sh_bg.height * 0.45)))
    zoom.save(SCRATCH_DIR / "preview_plancha_uv_parte2_zoom_arcos.png")

    # Zoom 1:1 en fondo oscuro #181A1D de platos 1/2/4 + stickers sets 1/2/3 para inspección anti-halo
    z_uv = Image.new("RGB", (2200, 1850), (24, 26, 29))
    for i, ridx in enumerate((0, 1, 3)):
        rim = Image.open(ring_paths[ridx]).convert("RGBA")
        crop_p = rim.crop((rim.width // 2 - 330, rim.height - 620, rim.width // 2 + 330, rim.height))
        z_uv.paste(crop_p, (40 + i * 710, 30), crop_p)
    for si, st in enumerate(strips):
        s_crop = st.crop((0, 0, min(st.width, 2120), st.height))
        z_uv.paste(s_crop, (40, 700 + si * 370), s_crop)
    z_uv.save(SCRATCH_DIR / "preview_uv_zoom_dark.png")
    print("VERIFICACION Y PREVIEWS OK.")


if __name__ == "__main__":
    main()
