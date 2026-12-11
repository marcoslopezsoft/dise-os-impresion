#!/usr/bin/env python3
"""
Genera todas las piezas individuales del pedido DTF Textil Miriam Alvarez (2026-12-10)
en carpeta aislada `diseño_individuales/pedido-2026-12-10/`:
  - SVG vectoriales puros en `mm` (0 <text>, 0 <image>) y PNG RGBA a 300 DPI:
    1) Familia de la profe (5 variantes vectoriales desde tanda-2/src/textil/):
       - Hermano de la profe. (max 25.0 x 25.0 cm)
       - Hermana de la profe. (max 30.0 x 30.0 cm)
       - Sobrina de la profe. (max 20.0 x 22.0 cm)
       - Sobrino de la profe. (max 18.0 x 20.0 cm)
       - Sobrino de la profe. body (max 10.0 ancho x 16.0 alto cm)
    2) Nombre `Emily` en blanco #FFFFFF, tipografía Pacifico (max 6.0 x 3.0 cm)
    3) Manos entrelazadas híbrido (ilustración HD sobre #FFFFFF + textos vectoriales SVG puros, max 25.0 x 25.0 cm)
  - PNG HD RGBA a 300 DPI (recorte limpio sin halos, sin sombra de piso y sin micro-islas):
    4) "Mi 1er añito Melody Oriana" (max 15.0 x 15.0 cm)
"""

import argparse
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
sys.path.insert(0, str(ROOT / "scripts"))
import hd_matte  # noqa: E402

PEDIDO_DIR = ROOT / "diseño_individuales" / "pedido-2026-12-10"
REF_DIR = PEDIDO_DIR / "referencias"
MASTERS_DIR = PEDIDO_DIR / "masters-hd"
SVG_DIR = PEDIDO_DIR / "svg"
PNG_DIR = PEDIDO_DIR / "png-300dpi"
TANDA2_SVG_DIR = ROOT / "tanda-2" / "src" / "textil"
SCRATCH_DIR = Path(
    "/home/j4ckp0t/.gemini/antigravity-cli/brain/644d087d-1523-48c0-811e-5ac8754071f2/scratch"
)

INKSCAPE = shutil.which("inkscape") or "/usr/bin/inkscape"
DPI = 300
PX_PER_CM = DPI / 2.54
PX_PER_MM = DPI / 25.4


def cm_to_px(cm: float) -> int:
    return int(round(cm * PX_PER_CM))


def mm_to_px(mm: float) -> int:
    return int(round(mm * PX_PER_MM))


def remove_small_alpha_islands(rgba_im: Image.Image, min_area_px: int) -> Image.Image:
    """Elimina cualquier componente 4-conectado opaco (alpha > 0) con área < `min_area_px`."""
    arr = np.asarray(rgba_im.convert("RGBA"), dtype=np.uint8).copy()
    fg = arr[:, :, 3] > 0
    h, w = fg.shape
    vis = np.zeros((h, w), dtype=bool)
    ys, xs = np.where(fg)
    removed = 0
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if vis[sy, sx]:
            continue
        vis[sy, sx] = True
        q: deque[tuple[int, int]] = deque([(sy, sx)])
        comp: list[tuple[int, int]] = []
        while q:
            cy, cx = q.popleft()
            comp.append((cy, cx))
            if cy > 0 and fg[cy - 1, cx] and not vis[cy - 1, cx]:
                vis[cy - 1, cx] = True
                q.append((cy - 1, cx))
            if cy + 1 < h and fg[cy + 1, cx] and not vis[cy + 1, cx]:
                vis[cy + 1, cx] = True
                q.append((cy + 1, cx))
            if cx > 0 and fg[cy, cx - 1] and not vis[cy, cx - 1]:
                vis[cy, cx - 1] = True
                q.append((cy, cx - 1))
            if cx + 1 < w and fg[cy, cx + 1] and not vis[cy, cx + 1]:
                vis[cy, cx + 1] = True
                q.append((cy, cx + 1))
        if len(comp) < min_area_px:
            cys = [p[0] for p in comp]
            cxs = [p[1] for p in comp]
            arr[cys, cxs] = 0
            removed += 1
    if removed:
        print(f"  remove_small_alpha_islands(<{min_area_px}px): {removed} micro-islas eliminadas")
    return Image.fromarray(arr, mode="RGBA")


def finalize_pure_svg_and_png(
    raw_svg: str,
    svg_out: Path,
    png_out: Path,
    max_w_mm: float | None = None,
    max_h_mm: float | None = None,
    preserve_canvas: bool = False,
) -> tuple[float, float]:
    """
    Convierte un SVG con <text>/<textPath> a SVG vectorial puro (0 <text>, 0 <image>).
    Si `preserve_canvas=False`, recorta el viewBox al bbox real con `inkscape --query-all`.
    """
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    PNG_DIR.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        td_path = Path(td)
        raw_path = td_path / "raw.svg"
        plain_path = td_path / "plain.svg"
        query_path = td_path / "query.svg"
        raw_path.write_text(raw_svg, encoding="utf-8")

        subprocess.run(
            [
                INKSCAPE,
                str(raw_path),
                "--export-plain-svg",
                "--export-text-to-path",
                f"--export-filename={plain_path}",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        tree = ET.parse(plain_path)
        root = tree.getroot()
        vb = root.attrib.get("viewBox")
        if vb:
            vb_parts = [float(x) for x in vb.replace(",", " ").split()]
            vb_w, vb_h = vb_parts[2], vb_parts[3]
        else:
            vb_w, vb_h = 250.0, 280.0

        if preserve_canvas:
            nx, ny, nw, nh = 0.0, 0.0, vb_w, vb_h
        else:
            q_tree = ET.parse(plain_path)
            q_root = q_tree.getroot()
            q_root.attrib["width"] = f"{vb_w}px"
            q_root.attrib["height"] = f"{vb_h}px"
            q_root.attrib["viewBox"] = f"0 0 {vb_w} {vb_h}"
            ET.register_namespace("", "http://www.w3.org/2000/svg")
            q_tree.write(query_path, encoding="utf-8", xml_declaration=True)

            q_out = subprocess.check_output(
                [INKSCAPE, "--query-all", str(query_path)],
                stderr=subprocess.DEVNULL,
            ).decode()
            first_line = q_out.strip().splitlines()[0].split(",")
            bx, by, bw, bh = (
                float(first_line[1]),
                float(first_line[2]),
                float(first_line[3]),
                float(first_line[4]),
            )
            pad = max(0.20, min(bw, bh) * 0.003)
            nx, ny, nw, nh = bx - pad, by - pad, bw + 2 * pad, bh + 2 * pad

        if max_w_mm is not None and max_h_mm is not None:
            scale = min(max_w_mm / nw, max_h_mm / nh)
            target_w_mm = nw * scale
            target_h_mm = nh * scale
        else:
            target_w_mm = nw
            target_h_mm = nh

        root.attrib["width"] = f"{target_w_mm:.2f}mm"
        root.attrib["height"] = f"{target_h_mm:.2f}mm"
        root.attrib["viewBox"] = f"{nx:.4f} {ny:.4f} {nw:.4f} {nh:.4f}"
        ET.register_namespace("", "http://www.w3.org/2000/svg")
        tree.write(svg_out, encoding="utf-8", xml_declaration=True)

    target_w_px = mm_to_px(target_w_mm)
    target_h_px = mm_to_px(target_h_mm)
    subprocess.run(
        [
            INKSCAPE,
            str(svg_out),
            "--export-type=png",
            f"--export-width={target_w_px}",
            f"--export-height={target_h_px}",
            f"--export-filename={png_out}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    im = Image.open(png_out).convert("RGBA")
    arr = np.asarray(im, dtype=np.uint8).copy()
    arr[arr[:, :, 3] == 0, :3] = 0
    Image.fromarray(arr, mode="RGBA").save(png_out, dpi=(DPI, DPI))
    return target_w_mm / 10.0, target_h_mm / 10.0


def build_profe_variants() -> None:
    specs = [
        ("profe-hermano.svg", "profe-hermano-25cm.svg", "profe-hermano-25cm-300dpi.png", 250.0, 250.0),
        ("profe-hermana.svg", "profe-hermana-30cm.svg", "profe-hermana-30cm-300dpi.png", 300.0, 300.0),
        ("profe-sobrina.svg", "profe-sobrina-20x22cm.svg", "profe-sobrina-20x22cm-300dpi.png", 200.0, 220.0),
        ("profe-sobrino.svg", "profe-sobrino-18x20cm.svg", "profe-sobrino-18x20cm-300dpi.png", 180.0, 200.0),
        ("profe-sobrino.svg", "profe-sobrino-body-10x16cm.svg", "profe-sobrino-body-10x16cm-300dpi.png", 100.0, 160.0),
    ]
    for src_name, svg_name, png_name, mw, mh in specs:
        raw_svg = (TANDA2_SVG_DIR / src_name).read_text(encoding="utf-8")
        w_cm, h_cm = finalize_pure_svg_and_png(
            raw_svg,
            SVG_DIR / svg_name,
            PNG_DIR / png_name,
            max_w_mm=mw,
            max_h_mm=mh,
        )
        print(f"OK {png_name}: {w_cm:.2f} x {h_cm:.2f} cm @ 300 DPI")


def build_emily_name() -> None:
    raw_svg = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="80mm" height="40mm" viewBox="0 0 80 40">
  <text x="40" y="27" font-family="'Pacifico', cursive" font-size="22" fill="#FFFFFF" text-anchor="middle">Emily</text>
</svg>
"""
    w_cm, h_cm = finalize_pure_svg_and_png(
        raw_svg,
        SVG_DIR / "nombre-emily-blanco.svg",
        PNG_DIR / "nombre-emily-blanco-6x3cm-300dpi.png",
        max_w_mm=60.0,
        max_h_mm=30.0,
    )
    print(f"OK nombre-emily-blanco-6x3cm-300dpi.png: {w_cm:.2f} x {h_cm:.2f} cm @ 300 DPI")


def matte_from_bg_color(
    rgb_im: Image.Image,
    bg_mask: np.ndarray,
    bg_color: np.ndarray,
    edge_radius_px: int = 5,
    fg_dist_thresh: float = 40.0,
    dark_lum_thresh: float = 80.0,
) -> Image.Image:
    """
    Descontamina el sangrado del color de fondo `bg_color` en la banda de contorno
    (`C_obs = alpha * C_fg + (1 - alpha) * C_bg`) muestreando únicamente el frente sólido
    interior para evitar halos blancos/grises sobre prendas oscuras.
    """
    rgb = np.asarray(rgb_im.convert("RGB"), dtype=np.float32)
    bg_vec = np.asarray(bg_color, dtype=np.float32).reshape(1, 1, 3)
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    sat = rgb.max(axis=2) - rgb.min(axis=2)

    k_size = 2 * edge_radius_px + 1
    bg_dil = (
        np.asarray(
            Image.fromarray((bg_mask * 255).astype(np.uint8), mode="L").filter(
                ImageFilter.MaxFilter(k_size)
            )
        )
        > 127
    )
    core_fg = ~bg_dil
    edge_band = (~bg_mask) & bg_dil

    dist_bg = np.linalg.norm(rgb - bg_vec, axis=2)
    known_seed = core_fg | (
        (~bg_mask) & (((sat >= 22.0) & (dist_bg > fg_dist_thresh)) | (lum < dark_lum_thresh))
    )
    fg_rgb, fg_known = hd_matte.dilate_rgb_from_known(
        rgb, known_seed, iters=edge_radius_px + 8
    )

    out_rgb = rgb.copy()
    alpha = np.where(bg_mask, 0.0, 255.0).astype(np.float32)

    d_fg = bg_vec - fg_rgb
    d_obs = bg_vec - rgb
    norm_sq = (d_fg * d_fg).sum(axis=2)

    is_colored_edge = edge_band & fg_known & (norm_sq > (26.0 * 26.0))
    if is_colored_edge.any():
        dot = (d_obs * d_fg).sum(axis=2)
        alpha_est = np.clip(dot / np.maximum(norm_sq, 1.0), 0.0, 1.0)
        out_rgb[is_colored_edge] = fg_rgb[is_colored_edge]
        alpha[is_colored_edge] = alpha_est[is_colored_edge] * 255.0

    soft_mask = Image.fromarray(
        ((~bg_mask).astype(np.uint8) * 255), mode="L"
    ).filter(ImageFilter.GaussianBlur(radius=0.6))
    soft_arr = np.asarray(soft_mask, dtype=np.float32)
    is_plain_edge = edge_band & (~is_colored_edge)
    alpha[is_plain_edge] = np.minimum(alpha[is_plain_edge], soft_arr[is_plain_edge])

    bleed_bg = bg_mask & fg_known
    out_rgb[bleed_bg] = fg_rgb[bleed_bg]
    alpha[bg_mask] = 0.0

    rgba = np.dstack(
        [
            np.clip(out_rgb, 0.0, 255.0).astype(np.uint8),
            np.clip(alpha, 0.0, 255.0).astype(np.uint8),
        ]
    )
    return Image.fromarray(rgba, mode="RGBA")


def build_manos_entrelazadas() -> Image.Image:
    """
    Composición híbrida HD + Vector puro:
    - Ilustración central desde `masters-hd/manos-entrelazadas-arte-hd.png` (fondo #FFFFFF plano,
      remates definidos, sin textos), recortada con `hd_matte` y sin micro-islas.
    - Todos los textos en SVG vectorial puro (`svg/manos-entrelazadas-textos.svg`, 0 <text>, 0 <image>).
    """
    src = Image.open(MASTERS_DIR / "manos-entrelazadas-arte-hd.png").convert("RGB")
    up = hd_matte.upscale_hd_clean(src, 2560, 2560, SCRATCH_DIR, "manos_hd")
    arr = np.asarray(up, dtype=np.float32)
    h, w = arr.shape[:2]

    dist_white = np.linalg.norm(arr - 255.0, axis=2)
    sat = arr.max(axis=2) - arr.min(axis=2)
    is_bg_cand = (dist_white < 20.0) & (sat < 14.0)
    bg_mask = hd_matte.flood_fill_seeds(is_bg_cand, hd_matte.border_seeds(h, w, step=2))

    # Limpiar huecos blancos atrapados entre ramitas/arco, protegiendo zona central de manos/pulseras
    internal_cand = (dist_white < 18.0) & (sat < 12.0)
    comps = hd_matte.find_internal_components(internal_cand, bg_mask, min_area=16)
    selected_comps = []
    for c in comps:
        cy_n, cx_n = c["cy_norm"], c["cx_norm"]
        if (0.40 <= cy_n <= 0.78) and (0.22 <= cx_n <= 0.78):
            continue
        selected_comps.append(c)
    bg_mask = hd_matte.mark_components(bg_mask, selected_comps)
    bg_mask = hd_matte.expand_bg_into(bg_mask, (dist_white < 24.0) & (sat < 14.0))
    print(f"Manos HD: internal_comps_marked={len(selected_comps)} / {len(comps)}")

    matted = hd_matte.matte_from_white_bg(up, bg_mask, edge_radius_px=6)
    art_im = hd_matte.finalize_dtf_rgba(
        matted, target_size=None, alpha_floor=36, alpha_ceil=230, tight_crop=True
    )
    art_im = remove_small_alpha_islands(art_im, min_area_px=60)

    # Lienzo proporcional 205 x 256 mm para textos vectoriales puros + arte centrado
    CANVAS_W_MM = 205.0
    CANVAS_H_MM = 256.0
    sparkle_d = "M 0,-3.2 L 0.85,-0.85 L 3.2,0 L 0.85,0.85 L 0,3.2 L -0.85,0.85 L -3.2,0 L -0.85,-0.85 Z"
    raw_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
     width="{CANVAS_W_MM}mm" height="{CANVAS_H_MM}mm" viewBox="0 0 {CANVAS_W_MM} {CANVAS_H_MM}">
  <defs>
    <!-- Arco suave para TOGETHER (sagitta ~29.9 mm -> cima en y=24.1, tope letras ~8.6 mm) -->
    <path id="arcTop" d="M 24 54 A 118 118 0 0 1 181 54"/>
  </defs>
  <g id="textos-superiores">
    <text font-family="'Source Serif 4', 'Lora', serif" font-size="21.5" font-weight="600"
          fill="#111111" text-anchor="middle" letter-spacing="1.0">
      <textPath xlink:href="#arcTop" startOffset="50%">TOGETHER</textPath>
    </text>
    <g transform="translate(59, 46) scale(0.95)">
      <path d="{sparkle_d}" fill="#C99D8A"/>
    </g>
    <text x="102.5" y="50" font-family="'Poppins', sans-serif" font-size="11.2" font-weight="500"
          fill="#111111" text-anchor="middle" letter-spacing="0.8">ALWAYS</text>
    <g transform="translate(146, 46) scale(0.95)">
      <path d="{sparkle_d}" fill="#C99D8A"/>
    </g>
    <text x="102.5" y="57.5" font-family="'Poppins', sans-serif" font-size="4.3" font-weight="500"
          fill="#111111" text-anchor="middle" letter-spacing="0.5">ALWAYS BY YOUR SIDE</text>
  </g>
  <g id="textos-laterales">
    <text x="30" y="196.5" font-family="'Poppins', sans-serif" font-size="4.9" font-weight="500"
          fill="#111111" text-anchor="middle" letter-spacing="0.3">YOU &amp; ME</text>
    <text x="30" y="201.8" font-family="'Poppins', sans-serif" font-size="3.3" font-weight="500"
          fill="#111111" text-anchor="middle" letter-spacing="0.3">EST. ALWAYS</text>
    <text x="175" y="196.5" font-family="'Poppins', sans-serif" font-size="4.9" font-weight="500"
          fill="#111111" text-anchor="middle" letter-spacing="0.3">CONNECTED</text>
    <text x="175" y="201.8" font-family="'Poppins', sans-serif" font-size="3.3" font-weight="500"
          fill="#111111" text-anchor="middle" letter-spacing="0.3">SOULMATES</text>
  </g>
  <g id="textos-inferiores">
    <text x="102.5" y="223.5" font-family="'Source Serif 4', 'Lora', serif" font-size="19.5" font-weight="600"
          fill="#111111" text-anchor="middle" letter-spacing="0.7">HOLDING ON</text>
    <text x="102.5" y="241.5" font-family="'Source Serif 4', 'Lora', serif" font-size="19.5" font-weight="600"
          fill="#111111" text-anchor="middle" letter-spacing="0.7">TO YOU</text>
    <text x="102.5" y="251.2" font-family="'Poppins', sans-serif" font-size="5.2" font-weight="500"
          fill="#111111" text-anchor="middle" letter-spacing="0.4">HOLDING HANDS • HOLDING HEARTS</text>
  </g>
</svg>
"""
    with tempfile.TemporaryDirectory() as td:
        txt_png = Path(td) / "textos.png"
        finalize_pure_svg_and_png(
            raw_svg,
            SVG_DIR / "manos-entrelazadas-textos.svg",
            txt_png,
            max_w_mm=CANVAS_W_MM,
            max_h_mm=CANVAS_H_MM,
            preserve_canvas=True,
        )
        txt_im = Image.open(txt_png).convert("RGBA")

    # Escalar ilustración HD a ancho 199 mm (199 x 140.4 mm) y ubicar entre y=61 mm y y=201.4 mm
    target_art_w = mm_to_px(199.0)
    target_art_h = int(round(art_im.height * (target_art_w / art_im.width)))
    art_resized = hd_matte.finalize_dtf_rgba(
        art_im, target_size=(target_art_w, target_art_h), alpha_floor=24, alpha_ceil=232, tight_crop=False
    )

    comp = Image.new("RGBA", txt_im.size, (0, 0, 0, 0))
    art_x = (comp.width - art_resized.width) // 2
    art_y = mm_to_px(61.0)
    comp.alpha_composite(art_resized, (art_x, art_y))
    comp.alpha_composite(txt_im, (0, 0))

    # Recorte exacto y ajuste final proporcional dentro de 25.0 x 25.0 cm
    bb = comp.getbbox()
    if bb:
        comp = comp.crop(bb)
    max_px = cm_to_px(25.0)
    scale = min(max_px / comp.width, max_px / comp.height)
    tw, th = int(round(comp.width * scale)), int(round(comp.height * scale))
    final_im = hd_matte.finalize_dtf_rgba(
        comp, target_size=(tw, th), alpha_floor=24, alpha_ceil=232, tight_crop=True
    )

    out_path = PNG_DIR / "manos-entrelazadas-25cm-300dpi.png"
    final_im.save(out_path, dpi=(DPI, DPI))
    print(
        f"OK {out_path.name}: {final_im.width}x{final_im.height} px "
        f"({final_im.width/PX_PER_CM:.2f} x {final_im.height/PX_PER_CM:.2f} cm @ 300 DPI)"
    )
    return final_im


def build_melody_oriana() -> Image.Image:
    """
    Recorte limpio desde la imagen original HD `ref-melody-oriana-original.jpg` (1217x1293 px):
    - Sin recorte de bordes + padding blanco #FFFFFF de 16 px en los 4 lados para que el flood-fill
      circule libremente alrededor del rodete y de `Oriana`.
    - Escala 2x Catrom + limpieza de sombra de piso bajo los zapatos y micro-islas (< 250 px).
    - Contracción muy suave (MaxFilter(3) -> 0.5 px real) + matte_from_bg_color para cero halos.
    - Protege 100 % la figura de la bebé (ojos blancos, camisa, puños y brillos de zapatos).
    """
    src = Image.open(REF_DIR / "ref-melody-oriana-original.jpg").convert("RGB")
    pad_px = 16
    padded = Image.new("RGB", (src.width + 2 * pad_px, src.height + 2 * pad_px), (255, 255, 255))
    padded.paste(src, (pad_px, pad_px))

    up = hd_matte.upscale_hd_clean(
        padded, padded.width * 2, padded.height * 2, SCRATCH_DIR, "melody"
    )
    arr = np.asarray(up, dtype=np.float32)
    h, w = arr.shape[:2]

    bg_color = np.array([254.0, 254.0, 254.0], dtype=np.float32)
    dist_white = np.linalg.norm(arr - 255.0, axis=2)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    sat = arr.max(axis=2) - arr.min(axis=2)

    yy = np.arange(h)[:, None] / float(h)
    xx = np.arange(w)[None, :] / float(w)
    floor_zone = (yy >= 0.885) & (xx <= 0.435)

    # Fondo exterior blanco puro + resplandor externo + sombra gris de piso bajo los zapatos
    is_bg_cand = (
        ((dist_white < 34.0) & (sat < 18.0))
        | ((lum > 232.0) & (sat < 26.0))
        | ((lum > 200.0) & (sat < 18.0))
        | (floor_zone & (lum > 80.0) & (sat < 35.0))
    )
    seeds = hd_matte.border_seeds(h, w, step=2)
    for sy_f, sx_f in [(0.83, 0.22), (0.912, 0.19), (0.912, 0.24), (0.918, 0.255)]:
        seeds.append((int(sy_f * h), int(sx_f * w)))
    bg_mask = hd_matte.flood_fill_seeds(is_bg_cand, seeds)
    # Limpiar explícitamente el hueco de piso entre ambos zapatos (y >= 0.898, x: 0.145..0.252)
    bg_mask |= (yy >= 0.898) & (yy <= 0.965) & (xx >= 0.145) & (xx <= 0.252) & (lum > 75.0)

    # Huecos blancos atrapados genuinos (>= 2000 px a 2x -> >= 500 px en original):
    # evita perforar el brillo de la punta del `1` (286 px) ni reflejos en `Melody`/`Oriana`
    internal_cand = (dist_white < 22.0) & (sat < 12.0) & (lum > 230.0)
    comps = hd_matte.find_internal_components(internal_cand, bg_mask, min_area=2000)
    selected_comps = [
        c
        for c in comps
        if not (c["cx_norm"] < 0.43 and 0.12 <= c["cy_norm"] <= 0.72)
        and not (c["cx_norm"] < 0.43 and c["cy_norm"] >= 0.88)
    ]
    bg_mask = hd_matte.mark_components(bg_mask, selected_comps)
    bg_mask = hd_matte.expand_bg_into(
        bg_mask,
        ((dist_white < 30.0) & (sat < 16.0))
        | (floor_zone & (lum > 80.0) & (sat < 35.0)),
    )

    # Contracción muy suave (1 px a 2x = 0.5 px real) solo sobre contorno exterior
    bg_eroded = (
        np.asarray(
            Image.fromarray((bg_mask * 255).astype(np.uint8), mode="L").filter(
                ImageFilter.MaxFilter(3)
            )
        )
        > 127
    )
    print(f"Melody Original HD: internal_comps_marked={len(selected_comps)} / {len(comps)}")

    matted = matte_from_bg_color(
        up, bg_eroded, bg_color, edge_radius_px=6, fg_dist_thresh=70.0, dark_lum_thresh=90.0
    )

    prelim = hd_matte.finalize_dtf_rgba(matted, target_size=None, alpha_floor=32, alpha_ceil=232, tight_crop=True)
    pw, ph = prelim.size
    max_px = cm_to_px(15.0)
    scale = min(max_px / pw, max_px / ph)
    tw, th = int(round(pw * scale)), int(round(ph * scale))
    final_im = hd_matte.finalize_dtf_rgba(
        prelim, target_size=(tw, th), alpha_floor=28, alpha_ceil=232, tight_crop=True
    )
    final_im = remove_small_alpha_islands(final_im, min_area_px=250)
    bb = final_im.getbbox()
    if bb:
        final_im = final_im.crop(bb)

    out_path = PNG_DIR / "melody-oriana-15cm-300dpi.png"
    final_im.save(out_path, dpi=(DPI, DPI))
    print(
        f"OK {out_path.name}: {final_im.width}x{final_im.height} px "
        f"({final_im.width/PX_PER_CM:.2f} x {final_im.height/PX_PER_CM:.2f} cm @ 300 DPI)"
    )
    return final_im


def build_collage_20_adidas() -> Image.Image:
    """
    Limpia en HD anti-halo el collage de 20 diseños Adidas (`ref-collage-20-adidas-original.webp`)
    a `28,00 cm` de ancho proporcional (`~28,00 x 26,85 cm` @ 300 DPI RGBA transparente).
    """
    src = Image.open(REF_DIR / "ref-collage-20-adidas-original.webp").convert("RGB")
    src_arr = np.asarray(src, dtype=np.uint8).copy()

    # 1) Pre-limpieza quirúrgica sobre 1024x1024:
    # 1a) Línea horizontal gris espúrea encima de R3C4 y rayita encima de R3C5 (x=640..845, y=485..491)
    strip = src_arr[485:492, 640:845]
    strip_lum = 0.299 * strip[:, :, 0] + 0.587 * strip[:, :, 1] + 0.114 * strip[:, :, 2]
    strip[strip_lum > 155.0] = 255
    src_arr[485:492, 640:845] = strip

    # 1b) Tira blanca vertical a la izquierda de ADIDAS MALMO (R1C5) y borde claro exterior del cuadro negro
    src_arr[40:255, 835:845] = 255
    src_arr[52:55, 844:1024] = 255
    src_arr[244:248, 844:1024] = 255

    # 1c) Puntito gris/blanco suelto a la izquierda de adidas rojo (R4C5)
    src_arr[944:958, 812:821] = 255

    # 1d) Eliminación total del contorno gris punteado + margen de sticker en Caja Azul (R2C5)
    #     Usamos x=808..1024 para no tocar el ala derecha del oso azul (R2C4, termina en x=807)
    rx0_box, ry0_box, rx1_box, ry1_box = 808, 270, 1024, 455
    r2 = src_arr[ry0_box:ry1_box, rx0_box:rx1_box]
    lum_r2 = 0.299 * r2[:, :, 0] + 0.587 * r2[:, :, 1] + 0.114 * r2[:, :, 2]
    is_box_ink = ((r2[:, :, 2].astype(np.int32) - r2[:, :, 0].astype(np.int32)) > 25) | (lum_r2 < 125.0)
    bh, bw = is_box_ink.shape
    vis_b = np.zeros_like(is_box_ink)
    best_pts: list[tuple[int, int]] = []
    for sy, sx in zip(*np.where(is_box_ink)):
        if vis_b[sy, sx]:
            continue
        vis_b[sy, sx] = True
        q: deque[tuple[int, int]] = deque([(sy, sx)])
        pts: list[tuple[int, int]] = []
        while q:
            cy, cx = q.popleft()
            pts.append((cy, cx))
            if cy > 0 and is_box_ink[cy - 1, cx] and not vis_b[cy - 1, cx]:
                vis_b[cy - 1, cx] = True
                q.append((cy - 1, cx))
            if cy + 1 < bh and is_box_ink[cy + 1, cx] and not vis_b[cy + 1, cx]:
                vis_b[cy + 1, cx] = True
                q.append((cy + 1, cx))
            if cx > 0 and is_box_ink[cy, cx - 1] and not vis_b[cy, cx - 1]:
                vis_b[cy, cx - 1] = True
                q.append((cy, cx - 1))
            if cx + 1 < bw and is_box_ink[cy, cx + 1] and not vis_b[cy, cx + 1]:
                vis_b[cy, cx + 1] = True
                q.append((cy, cx + 1))
        if len(pts) > len(best_pts):
            best_pts = pts
    box_largest = np.zeros_like(is_box_ink)
    if best_pts:
        bys, bxs = zip(*best_pts)
        box_largest[list(bys), list(bxs)] = True
    # Rellenar huecos internos de la caja (protege las 3 rayas blancas, logo y etiqueta blanca)
    box_holes_inv = hd_matte.flood_fill_seeds(~box_largest, hd_matte.border_seeds(bh, bw, step=1))
    box_filled = ~box_holes_inv
    box_keep = (
        np.asarray(
            Image.fromarray((box_filled * 255).astype(np.uint8), mode="L").filter(
                ImageFilter.MaxFilter(5)
            )
        )
        > 127
    )
    r2[~box_keep] = 255
    src_arr[ry0_box:ry1_box, rx0_box:rx1_box] = r2

    # Padding blanco de 24 px para que piezas en bordes queden rodeadas por blanco puro
    pad_px = 24
    padded = Image.new("RGB", (src.width + 2 * pad_px, src.height + 2 * pad_px), (255, 255, 255))
    padded.paste(Image.fromarray(src_arr, mode="RGB"), (pad_px, pad_px))

    # 2) Supermuestreo 3x Catrom sin pre-sharpen
    scale_up = 3
    up = hd_matte.upscale_hd_clean(
        padded,
        padded.width * scale_up,
        padded.height * scale_up,
        SCRATCH_DIR,
        "collage_20_adidas",
    )
    arr = np.asarray(up, dtype=np.float32)
    h, w = arr.shape[:2]
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    max_c = arr.max(axis=2)
    min_c = arr.min(axis=2)
    sat = max_c - min_c

    def roi_mask(x0: int, y0: int, x1: int, y1: int) -> np.ndarray:
        m = np.zeros((h, w), dtype=bool)
        sx0 = max(0, (x0 + pad_px) * scale_up)
        sy0 = max(0, (y0 + pad_px) * scale_up)
        sx1 = min(w, (x1 + pad_px) * scale_up)
        sy1 = min(h, (y1 + pad_px) * scale_up)
        m[sy0:sy1, sx0:sx1] = True
        return m

    # 3a) Fondo exterior blanco puro y tarjetas protegidas
    is_pure_white = (lum >= 245.0) & (sat <= 12.0)
    bg_mask = hd_matte.flood_fill_seeds(is_pure_white, hd_matte.border_seeds(h, w, step=2))

    is_card_roi = (
        roi_mask(403, 752, 598, 980)     # IST 34 beige card
        | roi_mask(600, 735, 788, 985)   # Estampilla gris card
        | roi_mask(845, 55, 1023, 244)   # ADIDAS MALMO cuadro negro
    )
    bg_mask = hd_matte.expand_bg_into(bg_mask, (lum >= 228.0) & (sat <= 20.0) & (~is_card_roi))

    # 3b) Marge Simpson (R1C2): eliminar las 4 franjas blancas atrapadas entre rizos azules,
    #     protegiendo 100 % los dos ojos blancos
    roi_marge = roi_mask(220, 35, 465, 245)
    marge_eyes = roi_mask(312, 146, 368, 178)
    is_marge_white = (lum >= 210.0) & (sat <= 26.0) & roi_marge & (~marge_eyes)
    bg_mask = hd_matte.expand_bg_into(bg_mask, is_marge_white)
    marge_internal = hd_matte.find_internal_components(is_marge_white, bg_mask, min_area=20)
    bg_mask = hd_matte.mark_components(bg_mask, marge_internal)
    bg_mask = hd_matte.expand_bg_into(bg_mask, is_marge_white)

    # 3c) Cuadro crema del Pato Donald (R1C4) y bolsas crema entre salpicaduras / letras
    roi_donald = roi_mask(622, 38, 844, 252)
    is_donald_cream = (
        (lum >= 224.0)
        & (sat <= 26.0)
        & (r >= g - 4.0)
        & (g >= b - 4.0)
    )
    bg_mask = hd_matte.expand_bg_into(bg_mask, is_donald_cream & roi_donald)

    donald_internal = hd_matte.find_internal_components(
        is_donald_cream & roi_donald, bg_mask, min_area=12
    )
    y_donald_text_thresh = (190 + pad_px) * scale_up
    donald_selected = []
    for comp in donald_internal:
        cys = [p[0] for p in comp["coords"]]
        cxs = [p[1] for p in comp["coords"]]
        mean_rb = float(np.mean(r[cys, cxs] - b[cys, cxs]))
        if mean_rb >= 6.0 or comp["cy"] >= y_donald_text_thresh:
            donald_selected.append(comp)
    bg_mask = hd_matte.mark_components(bg_mask, donald_selected)
    bg_mask = hd_matte.expand_bg_into(bg_mask, is_donald_cream & roi_donald)

    # 3d) Contrahorma blanca en la `a` izquierda de R3C4 (Mario/trébol), sin tocar guante blanco
    rm_r3c4_a = roi_mask(675, 592, 702, 616)
    comps_r3c4_a = hd_matte.find_internal_components(
        (lum >= 225.0) & (sat <= 20.0) & rm_r3c4_a, bg_mask, min_area=15
    )
    bg_mask = hd_matte.mark_components(bg_mask, comps_r3c4_a)

    # 3e) Contrahormas blancas puras en textos negros (R3C3, R4C2, R1C1) y huecos cerrados en R4C5
    is_text_white = (lum >= 242.0) & (sat <= 12.0)
    for rx0, ry0, rx1, ry1 in [
        (445, 475, 625, 640),  # R3C3 ADIDAS Originals SINCE 1949
        (245, 745, 410, 940),  # R4C2 adi / das
        (0, 175, 185, 235),    # R1C1 adidas letras
    ]:
        rm = roi_mask(rx0, ry0, rx1, ry1)
        comps = hd_matte.find_internal_components(is_text_white & rm, bg_mask, min_area=15)
        small_comps = [c for c in comps if c["area"] < 3500]
        bg_mask = hd_matte.mark_components(bg_mask, small_comps)
        bg_mask = hd_matte.expand_bg_into(bg_mask, is_text_white & rm)

    rm_r4c5 = roi_mask(805, 890, 1005, 955)
    comps_r4c5 = hd_matte.find_internal_components(is_text_white & rm_r4c5, bg_mask, min_area=15)
    holes_r4c5 = [c for c in comps_r4c5 if c["area"] < 260]
    bg_mask = hd_matte.mark_components(bg_mask, holes_r4c5)
    bg_mask = hd_matte.expand_bg_into(bg_mask, is_text_white & rm_r4c5)

    # 3f) Afeitado anti-halo en contornos oscuros (fuera de tarjetas diseñadas)
    bg_dil2 = (
        np.asarray(
            Image.fromarray((bg_mask * 255).astype(np.uint8), mode="L").filter(
                ImageFilter.MaxFilter(5)
            )
        )
        > 127
    )
    halo_band = bg_dil2 & (~bg_mask) & (~is_card_roi) & (lum >= 165.0) & (sat <= 28.0)
    bg_mask |= halo_band

    # 4) Matting y exportación proporcional a 28.00 cm de ancho @ 300 DPI
    matted = hd_matte.matte_from_white_bg(up, bg_mask, edge_radius_px=6)
    a_arr = np.asarray(matted.getchannel("A"))
    ys, xs = np.where(a_arr > 16)
    cropped = matted.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))

    target_w = cm_to_px(28.0)  # 3307 px
    target_h = int(round(target_w * cropped.height / cropped.width))
    final_im = hd_matte.finalize_dtf_rgba(
        cropped,
        target_size=(target_w, target_h),
        alpha_floor=48,
        alpha_ceil=228,
        tight_crop=True,
    )
    final_im = remove_small_alpha_islands(final_im, min_area_px=60)

    out_path = PNG_DIR / "collage-20-adidas-28x27cm-300dpi.png"
    final_im.save(out_path, dpi=(DPI, DPI))
    print(
        f"OK {out_path.name}: {final_im.width}x{final_im.height} px "
        f"({final_im.width/PX_PER_CM:.2f} x {final_im.height/PX_PER_CM:.2f} cm @ 300 DPI) | "
        f"marge_internal={len(marge_internal)}, donald_internal={len(donald_selected)}/{len(donald_internal)}, "
        f"r3c4_a={len(comps_r3c4_a)}, r4c5_holes={len(holes_r4c5)}"
    )
    return final_im


def save_preview_on_bg(im: Image.Image, out_path: Path, bg_rgb: tuple[int, int, int], max_side: int = 1200) -> None:
    scale = min(1.0, max_side / max(im.width, im.height))
    nw, nh = max(1, int(round(im.width * scale))), max(1, int(round(im.height * scale)))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", (nw + 40, nh + 40), (*bg_rgb, 255))
    canvas.alpha_composite(resized, (20, 20))
    canvas.convert("RGB").save(out_path)


def save_zoom_strip(im: Image.Image, boxes: list[tuple[str, float, float, float, float]], out_path: Path, bg_rgb: tuple[int, int, int]) -> None:
    tiles = []
    for label, x0f, y0f, x1f, y1f in boxes:
        crop = im.crop((int(im.width * x0f), int(im.height * y0f), int(im.width * x1f), int(im.height * y1f)))
        tw, th = 500, int(round(500 * crop.height / max(crop.width, 1)))
        if th > 500:
            th, tw = 500, int(round(500 * crop.width / max(crop.height, 1)))
        crop_r = crop.resize((tw, th), Image.Resampling.LANCZOS)
        tile = Image.new("RGBA", (520, 540), (*bg_rgb, 255))
        tile.alpha_composite(crop_r, ((520 - tw) // 2, 35 + (500 - th) // 2))
        dr = ImageDraw.Draw(tile)
        dr.text((12, 10), label, fill=(255, 235, 90, 255))
        tiles.append(tile)
    strip = Image.new("RGBA", (520 * len(tiles), 540), (*bg_rgb, 255))
    for i, t in enumerate(tiles):
        strip.alpha_composite(t, (i * 520, 0))
    strip.convert("RGB").save(out_path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only-collage", action="store_true")
    args = parser.parse_args()

    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    collage_im = build_collage_20_adidas()

    save_preview_on_bg(collage_im, SCRATCH_DIR / "preview_collage_20_adidas_dark.png", (27, 30, 35))
    # Mosaico 2x2 a escala 1:1 (300 DPI) de las 4 zonas críticas sobre #1B1E23
    cw, ch = collage_im.size
    zoom_boxes = [
        ("R1C2 Marge Simpson", int(cw * 0.20), 0, int(cw * 0.47), int(ch * 0.25)),
        ("R1C4 Donald + R1C5 MALMO", int(cw * 0.58), 0, cw, int(ch * 0.26)),
        ("R2C5 Caja azul + zona bajo caja", int(cw * 0.75), int(ch * 0.24), cw, int(ch * 0.48)),
        ("R3C3-C4 + R4C5 rojo", int(cw * 0.42), int(ch * 0.45), cw, ch),
    ]
    tile_w, tile_h = 1100, 760
    mosaic = Image.new("RGBA", (tile_w * 2, tile_h * 2), (27, 30, 35, 255))
    for idx, (lbl, x0, y0, x1, y1) in enumerate(zoom_boxes):
        crop = collage_im.crop((x0, y0, x1, y1))
        scale = min(1.0, (tile_w - 40) / max(crop.width, 1), (tile_h - 60) / max(crop.height, 1))
        if scale < 1.0:
            crop = crop.resize((int(round(crop.width * scale)), int(round(crop.height * scale))), Image.Resampling.LANCZOS)
        tile = Image.new("RGBA", (tile_w, tile_h), (27, 30, 35, 255))
        tile.alpha_composite(crop, ((tile_w - crop.width) // 2, 42 + (tile_h - 48 - crop.height) // 2))
        dr = ImageDraw.Draw(tile)
        dr.text((16, 12), f"{lbl} (scale={scale:.2f})", fill=(255, 235, 90, 255))
        mosaic.alpha_composite(tile, ((idx % 2) * tile_w, (idx // 2) * tile_h))
    mosaic.convert("RGB").save(SCRATCH_DIR / "preview_collage_20_adidas_zooms.png")

    if args.only_collage:
        return

    build_profe_variants()
    build_emily_name()
    manos_im = build_manos_entrelazadas()
    melody_im = build_melody_oriana()

    save_preview_on_bg(manos_im, SCRATCH_DIR / "preview_manos_dark.png", (30, 34, 40))
    save_preview_on_bg(manos_im, SCRATCH_DIR / "preview_manos_light.png", (240, 242, 244))
    save_zoom_strip(
        manos_im,
        [
            ("Top SVG text & wrists", 0.05, 0.0, 0.95, 0.42),
            ("Hands & bracelets", 0.10, 0.28, 0.90, 0.78),
            ("Bottom SVG text", 0.02, 0.66, 0.98, 1.0),
        ],
        SCRATCH_DIR / "zoom_manos_dark.png",
        (30, 34, 40),
    )

    save_preview_on_bg(melody_im, SCRATCH_DIR / "preview_melody_dark.png", (30, 34, 40))
    save_zoom_strip(
        melody_im,
        [
            ("Face, eyes & collar", 0.0, 0.05, 0.55, 0.62),
            ("Shoes & legs gap", 0.0, 0.58, 0.50, 1.0),
            ("Text Mi 1er anito Melody", 0.40, 0.0, 1.0, 0.98),
        ],
        SCRATCH_DIR / "zoom_melody_dark.png",
        (30, 34, 40),
    )


if __name__ == "__main__":
    main()
