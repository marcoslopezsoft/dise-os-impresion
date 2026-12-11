#!/usr/bin/env python3
"""
Motor compartido de recorte HD y descontaminación de color sobre fondo blanco
para impresiones DTF Textil y DTF UV (300 DPI RGBA sin bordes de sierra blancos).
"""

import subprocess
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter


def upscale_hd_clean(
    pil_rgb: Image.Image,
    target_w: int,
    target_h: int,
    scratch_dir: Path,
    tag: str,
) -> Image.Image:
    """Reescala en HD con filtro Catrom sin pre-sharpen para evitar halos de timbre blanco."""
    scratch_dir.mkdir(parents=True, exist_ok=True)
    tmp_in = scratch_dir / f"_hd_in_{tag}.png"
    tmp_out = scratch_dir / f"_hd_out_{tag}.png"
    pil_rgb.convert("RGB").save(tmp_in)
    try:
        subprocess.run(
            [
                "magick",
                str(tmp_in),
                "-filter",
                "Catrom",
                "-resize",
                f"{target_w}x{target_h}!",
                str(tmp_out),
            ],
            check=True,
        )
        return Image.open(tmp_out).convert("RGB")
    finally:
        tmp_in.unlink(missing_ok=True)
        tmp_out.unlink(missing_ok=True)


def flood_fill_seeds(is_bg: np.ndarray, seeds: list[tuple[int, int]]) -> np.ndarray:
    """Relleno BFS 4-conectado sobre la máscara booleana `is_bg` partiendo desde `seeds`."""
    h, w = is_bg.shape
    mask = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()
    for y, x in seeds:
        if 0 <= y < h and 0 <= x < w and is_bg[y, x] and not mask[y, x]:
            mask[y, x] = True
            q.append((y, x))
    while q:
        cy, cx = q.popleft()
        if cy > 0 and is_bg[cy - 1, cx] and not mask[cy - 1, cx]:
            mask[cy - 1, cx] = True
            q.append((cy - 1, cx))
        if cy + 1 < h and is_bg[cy + 1, cx] and not mask[cy + 1, cx]:
            mask[cy + 1, cx] = True
            q.append((cy + 1, cx))
        if cx > 0 and is_bg[cy, cx - 1] and not mask[cy, cx - 1]:
            mask[cy, cx - 1] = True
            q.append((cy, cx - 1))
        if cx + 1 < w and is_bg[cy, cx + 1] and not mask[cy, cx + 1]:
            mask[cy, cx + 1] = True
            q.append((cy, cx + 1))
    return mask


def border_seeds(h: int, w: int, step: int = 1) -> list[tuple[int, int]]:
    """Genera semillas a lo largo de los 4 bordes del lienzo."""
    seeds: list[tuple[int, int]] = [(0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1)]
    for x in range(0, w, step):
        seeds.append((0, x))
        seeds.append((h - 1, x))
    for y in range(0, h, step):
        seeds.append((y, 0))
        seeds.append((y, w - 1))
    return seeds


def find_internal_components(
    mask: np.ndarray,
    exclude_mask: np.ndarray,
    min_area: int = 12,
) -> list[dict]:
    """Encuentra componentes 4-conectados de `mask & (~exclude_mask)` con área >= `min_area`."""
    target = mask & (~exclude_mask)
    h, w = target.shape
    vis = np.zeros((h, w), dtype=bool)
    ys, xs = np.where(target)
    comps: list[dict] = []

    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if vis[sy, sx]:
            continue
        vis[sy, sx] = True
        q: deque[tuple[int, int]] = deque([(sy, sx)])
        coords: list[tuple[int, int]] = []
        y0 = y1 = sy
        x0 = x1 = sx
        sum_y = 0
        sum_x = 0
        touches_border = False
        while q:
            cy, cx = q.popleft()
            coords.append((cy, cx))
            sum_y += cy
            sum_x += cx
            if cy == 0 or cy == h - 1 or cx == 0 or cx == w - 1:
                touches_border = True
            if cy < y0:
                y0 = cy
            if cy > y1:
                y1 = cy
            if cx < x0:
                x0 = cx
            if cx > x1:
                x1 = cx

            if cy > 0 and target[cy - 1, cx] and not vis[cy - 1, cx]:
                vis[cy - 1, cx] = True
                q.append((cy - 1, cx))
            if cy + 1 < h and target[cy + 1, cx] and not vis[cy + 1, cx]:
                vis[cy + 1, cx] = True
                q.append((cy + 1, cx))
            if cx > 0 and target[cy, cx - 1] and not vis[cy, cx - 1]:
                vis[cy, cx - 1] = True
                q.append((cy, cx - 1))
            if cx + 1 < w and target[cy, cx + 1] and not vis[cy, cx + 1]:
                vis[cy, cx + 1] = True
                q.append((cy, cx + 1))

        area = len(coords)
        if touches_border or area < min_area:
            continue
        cy_mean = sum_y / area
        cx_mean = sum_x / area
        comps.append(
            {
                "coords": coords,
                "area": area,
                "cy": cy_mean,
                "cx": cx_mean,
                "cy_norm": cy_mean / h,
                "cx_norm": cx_mean / w,
                "y0": y0,
                "y1": y1 + 1,
                "x0": x0,
                "x1": x1 + 1,
            }
        )
    return comps


def mark_components(bg_mask: np.ndarray, comps: list[dict]) -> np.ndarray:
    """Marca las coordenadas de una lista de componentes como True en `bg_mask`."""
    for comp in comps:
        coords = comp["coords"]
        ys = [p[0] for p in coords]
        xs = [p[1] for p in coords]
        bg_mask[ys, xs] = True
    return bg_mask


def expand_bg_into(bg_mask: np.ndarray, candidate_mask: np.ndarray) -> np.ndarray:
    """Expande `bg_mask` 4-conectado hacia píxeles adyacentes dentro de `candidate_mask` en milisegundos."""
    cand = candidate_mask & (~bg_mask)
    if not cand.any():
        return bg_mask
    adj = np.zeros_like(cand)
    adj[1:, :] |= bg_mask[:-1, :]
    adj[:-1, :] |= bg_mask[1:, :]
    adj[:, 1:] |= bg_mask[:, :-1]
    adj[:, :-1] |= bg_mask[:, 1:]
    ys, xs = np.where(cand & adj)
    if len(ys) == 0:
        return bg_mask
    return bg_mask | flood_fill_seeds(cand, list(zip(ys.tolist(), xs.tolist())))


def dilate_rgb_from_known(
    rgb: np.ndarray,
    known: np.ndarray,
    iters: int,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Propagación iterativa de color (8 vecinos en NumPy) desde píxeles conocidos de frente
    hacia la banda de borde y el margen exterior transparente.
    """
    cur_rgb = rgb.astype(np.float32, copy=True)
    cur_known = known.copy()
    h, w = cur_known.shape

    for _ in range(iters):
        pad_k = np.pad(cur_known.astype(np.float32), ((1, 1), (1, 1)), mode="constant", constant_values=0.0)
        pad_c = np.pad(cur_rgb * cur_known[..., None], ((1, 1), (1, 1), (0, 0)), mode="constant", constant_values=0.0)

        sum_k = np.zeros((h, w), dtype=np.float32)
        sum_c = np.zeros((h, w, 3), dtype=np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0:
                    continue
                ys = slice(1 + dy, 1 + dy + h)
                xs = slice(1 + dx, 1 + dx + w)
                sum_k += pad_k[ys, xs]
                sum_c += pad_c[ys, xs]

        fill_mask = (~cur_known) & (sum_k >= 1.0)
        if not fill_mask.any():
            break
        cur_rgb[fill_mask] = sum_c[fill_mask] / sum_k[fill_mask, None]
        cur_known[fill_mask] = True

    return cur_rgb, cur_known


def matte_from_white_bg(
    rgb_im: Image.Image,
    bg_mask: np.ndarray,
    edge_radius_px: int = 4,
    dtf_alpha_floor: int = 24,
    dtf_alpha_ceil: int = 236,
) -> Image.Image:
    """
    Descontamina el sangrado de papel blanco en la banda de contorno mediante fórmula cerrada
    sobre fondo #FFFFFF (`C_obs = alpha * C_fg + (1 - alpha) * 255`), conservando intactos los
    objetos genuinamente blancos/crema sin contorno oscuro y sangrando color limpio hacia los
    píxeles transparentes para evitar bordes de sierra blancos al reducir a 300 DPI.
    """
    rgb = np.asarray(rgb_im.convert("RGB"), dtype=np.float32)
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    min_c = rgb.min(axis=2)

    k_size = 2 * edge_radius_px + 1
    bg_dil = (
        np.asarray(Image.fromarray((bg_mask * 255).astype(np.uint8), mode="L").filter(ImageFilter.MaxFilter(k_size)))
        > 127
    )
    core_fg = ~bg_dil
    edge_band = (~bg_mask) & bg_dil

    known_seed = core_fg | ((~bg_mask) & ((lum < 145.0) | ((min_c < 110.0) & (lum < 190.0))))
    fg_rgb, fg_known = dilate_rgb_from_known(rgb, known_seed, iters=edge_radius_px + 6)

    out_rgb = rgb.copy()
    alpha = np.where(bg_mask, 0.0, 255.0).astype(np.float32)

    d_fg = 255.0 - fg_rgb
    d_obs = 255.0 - rgb
    norm_sq = (d_fg * d_fg).sum(axis=2)

    is_colored_edge = edge_band & fg_known & (norm_sq > (34.0 * 34.0))
    if is_colored_edge.any():
        dot = (d_obs * d_fg).sum(axis=2)
        alpha_est = np.clip(dot / np.maximum(norm_sq, 1.0), 0.0, 1.0)
        out_rgb[is_colored_edge] = fg_rgb[is_colored_edge]
        alpha[is_colored_edge] = alpha_est[is_colored_edge] * 255.0

    # Suavizar bordes de piezas genuinamente blancas/crema sin contorno oscuro
    soft_mask = Image.fromarray(((~bg_mask).astype(np.uint8) * 255), mode="L").filter(ImageFilter.GaussianBlur(radius=0.6))
    soft_arr = np.asarray(soft_mask, dtype=np.float32)
    is_white_edge = edge_band & (~is_colored_edge)
    alpha[is_white_edge] = np.minimum(alpha[is_white_edge], soft_arr[is_white_edge])

    # Sangrar color del frente en el área transparente para que LANCZOS no mezcle blanco #FFFFFF
    bleed_bg = bg_mask & fg_known
    out_rgb[bleed_bg] = fg_rgb[bleed_bg]
    alpha[bg_mask] = 0.0

    _ = (dtf_alpha_floor, dtf_alpha_ceil)
    rgba = np.dstack([np.clip(out_rgb, 0.0, 255.0).astype(np.uint8), np.clip(alpha, 0.0, 255.0).astype(np.uint8)])
    return Image.fromarray(rgba, mode="RGBA")


def finalize_dtf_rgba(
    im: Image.Image,
    target_size: tuple[int, int] | None = None,
    alpha_floor: int = 28,
    alpha_ceil: int = 232,
    tight_crop: bool = True,
) -> Image.Image:
    """
    Redimensiona RGB y Alfa por separado con Lanczos (evitando aureolas por premultiplicación),
    limpia semitransparencias residuales para tinta blanca DTF, pone RGB a cero donde A == 0
    y recorta opcionalmente al bounding box visible.
    """
    rgba = im.convert("RGBA")
    if target_size is not None and rgba.size != target_size:
        rgb_im = rgba.convert("RGB").resize(target_size, Image.Resampling.LANCZOS)
        a_im = rgba.getchannel("A").resize(target_size, Image.Resampling.LANCZOS)
    else:
        rgb_im = rgba.convert("RGB")
        a_im = rgba.getchannel("A")

    rgb_arr = np.asarray(rgb_im, dtype=np.uint8).copy()
    a_arr = np.asarray(a_im, dtype=np.float32)

    out_a = np.zeros_like(a_arr)
    mid = (a_arr >= alpha_floor) & (a_arr <= alpha_ceil)
    denom = max(float(alpha_ceil - alpha_floor), 1.0)
    out_a[mid] = (a_arr[mid] - alpha_floor) * (255.0 / denom)
    out_a[a_arr > alpha_ceil] = 255.0
    final_a = np.clip(np.rint(out_a), 0.0, 255.0).astype(np.uint8)

    rgb_arr[final_a == 0] = 0
    res = Image.fromarray(np.dstack([rgb_arr, final_a]), mode="RGBA")

    if tight_crop:
        ys, xs = np.where(final_a > 0)
        if len(ys) > 0:
            res = res.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))
    return res
