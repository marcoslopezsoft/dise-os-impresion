#!/usr/bin/env python3
"""Arregla Homero y arma las planchas agrupadas con margen de corte (1.5 cm Textil, 0.85 cm UV)."""

import argparse
import glob
import os
import subprocess
from collections import deque
import numpy as np
from PIL import Image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(BASE, "referencias")
OUT_UV = os.path.join(BASE, "output", "uv")
OUT_TX = os.path.join(BASE, "output", "textil")
OUT_PLANCHAS_UV = os.path.join(OUT_UV, "planchas")
OUT_PLANCHAS_TX = os.path.join(OUT_TX, "planchas")
SRC_PLANCHAS_TX = os.path.join(BASE, "src", "textil", "planchas")
os.makedirs(OUT_PLANCHAS_UV, exist_ok=True)
os.makedirs(OUT_PLANCHAS_TX, exist_ok=True)
os.makedirs(SRC_PLANCHAS_TX, exist_ok=True)

DPI = 300


def cm_to_px(cm: float) -> int:
    return round(cm * 10 * DPI / 25.4)


def fix_homero():
    p = os.path.join(REF, "IMG-20261118-WA0008.jpg")
    if not os.path.exists(p):
        return
    im = Image.open(p).convert("RGBA")
    w, h = im.size
    crop = im.crop((int(w * 0.17), int(h * 0.08), int(w * 0.80), int(h * 0.93)))
    tmp = "/tmp/homero_hd_fix.png"
    crop.save(tmp)
    subprocess.run(["magick", tmp, "-resize", "220%", "-unsharp", "0x1.2+1.0+0.02", tmp], check=True)
    hd = Image.open(tmp).convert("RGBA")
    arr = np.array(hd)
    hh, ww, _ = arr.shape
    r, g, b = arr[:, :, 0].astype(int), arr[:, :, 1].astype(int), arr[:, :, 2].astype(int)

    # Proteger zona interna de la cabeza/ojos de Homero (no tocar blancos dentro de esa caja)
    yy, xx = np.ogrid[:hh, :ww]
    eye_protect = (yy > hh * 0.16) & (yy < hh * 0.34) & (xx > ww * 0.42) & (xx < ww * 0.78)

    is_bg = (((b > r + 25) & (b > g + 5)) | ((r > 195) & (g > 195) & (b > 195))) & (~eye_protect)
    # También limpiar franja inferior fuera del libro
    is_bg = is_bg | ((yy > hh * 0.94) & (xx < ww * 0.25))

    visited = np.zeros((hh, ww), dtype=bool)
    q = deque()
    for x in range(ww):
        if is_bg[0, x]: visited[0, x] = True; q.append((0, x))
        if is_bg[hh - 1, x] and not visited[hh - 1, x]: visited[hh - 1, x] = True; q.append((hh - 1, x))
    for y in range(hh):
        if is_bg[y, 0]: visited[y, 0] = True; q.append((y, 0))
        if is_bg[y, ww - 1] and not visited[y, ww - 1]: visited[y, ww - 1] = True; q.append((y, ww - 1))
    while q:
        cy, cx = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < hh and 0 <= nx < ww and not visited[ny, nx] and is_bg[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    arr[visited, 3] = 0
    out = Image.fromarray(arr, mode="RGBA")
    bbox = out.getbbox()
    if bbox:
        out = out.crop(bbox)
    w_px = cm_to_px(8.5)
    h_px = round(out.height * (w_px / out.width))
    out = out.resize((w_px, h_px), Image.Resampling.LANCZOS)
    out_path = os.path.join(OUT_UV, "taza-homero-fin-de-mes-8.5cm-300dpi.png")
    out.save(out_path, dpi=(DPI, DPI))
    print(f"FIXED {os.path.basename(out_path)}: {w_px}x{h_px} px")


def pack_into_pages(items, sheet_w_cm: float, max_h_cm: float, gap_cm: float):
    """Empaqueta (nombre, path, qty) en páginas de ancho fijo y alto máximo max_h_cm."""
    sheet_w_px = cm_to_px(sheet_w_cm)
    max_h_px = cm_to_px(max_h_cm)
    gap_px = cm_to_px(gap_cm)

    expanded = []
    for name, path, qty in items:
        if not os.path.exists(path):
            print(f"WARN falta {path}")
            continue
        im = Image.open(path)
        for _ in range(qty):
            expanded.append((name, im.size[0], im.size[1], path))

    expanded.sort(key=lambda x: -x[2])

    pages = []
    cur_placements = []
    x, y, row_h = gap_px, gap_px, 0

    for name, w, h, path in expanded:
        if x + w + gap_px > sheet_w_px:
            x = gap_px
            y += row_h + gap_px
            row_h = 0
        if y + h + gap_px > max_h_px and cur_placements:
            pages.append((cur_placements, y + row_h + gap_px))
            cur_placements = []
            x, y, row_h = gap_px, gap_px, 0
        cur_placements.append((name, x, y, w, h, path))
        x += w + gap_px
        row_h = max(row_h, h)

    if cur_placements:
        pages.append((cur_placements, y + row_h + gap_px))

    return pages, sheet_w_px


def pack_maxrects_pages(items, sheet_w_cm: float, max_h_cm: float, gap_cm: float, rotate_names=None):
    """Empaqueta (nombre, path, qty) con algoritmo 2D MaxRects en páginas de alto máximo max_h_cm."""
    sheet_w_px = cm_to_px(sheet_w_cm)
    max_h_px = cm_to_px(max_h_cm)
    gap_px = cm_to_px(gap_cm)
    rotate_names = set(rotate_names or ())

    expanded = []
    for name, path, qty in items:
        if not os.path.exists(path):
            print(f"WARN falta {path}")
            continue
        im = Image.open(path)
        for _ in range(qty):
            expanded.append((name, im.size[0], im.size[1], path))

    expanded.sort(key=lambda r: (-r[1], -r[2], r[0]))

    def new_bin():
        return {"free": [(0, 0, sheet_w_px - gap_px, max_h_px - gap_px)], "placed": []}

    bins = [new_bin()]
    for name, rw, rh, path in expanded:
        placed = False
        can_rot = (name in rotate_names) and (rw != rh)
        for b in bins:
            best = None
            for fx, fy, fw, fh in b["free"]:
                opts = [(rw + gap_px, rh + gap_px, False)]
                if can_rot:
                    opts.append((rh + gap_px, rw + gap_px, True))
                for pw, ph, rot in opts:
                    if pw <= fw and ph <= fh:
                        cur_max_y = max((p[2] + p[4] for p in b["placed"]), default=0)
                        score = (max(cur_max_y, fy + ph), fy, fx, min(fw - pw, fh - ph))
                        if best is None or score < best[0]:
                            best = (score, fx, fy, pw, ph, rot)
            if best is not None:
                _, px, py, pw, ph, rot = best
                b["placed"].append((name, px + gap_px, py + gap_px, pw - gap_px, ph - gap_px, rot, path))
                new_free = []
                for fx, fy, fw, fh in b["free"]:
                    if not (px >= fx + fw or px + pw <= fx or py >= fy + fh or py + ph <= fy):
                        if px > fx:
                            new_free.append((fx, fy, px - fx, fh))
                        if px + pw < fx + fw:
                            new_free.append((px + pw, fy, fx + fw - (px + pw), fh))
                        if py > fy:
                            new_free.append((fx, fy, fw, py - fy))
                        if py + ph < fy + fh:
                            new_free.append((fx, py + ph, fw, fy + fh - (py + ph)))
                    else:
                        new_free.append((fx, fy, fw, fh))
                b["free"] = [
                    r1 for i, r1 in enumerate(new_free)
                    if not any(
                        i != j and r1[0] >= r2[0] and r1[1] >= r2[1]
                        and r1[0] + r1[2] <= r2[0] + r2[2] and r1[1] + r1[3] <= r2[1] + r2[3]
                        for j, r2 in enumerate(new_free)
                    )
                ]
                placed = True
                break
        if not placed:
            b = new_bin()
            bins.append(b)
            pw, ph, rot = (rw + gap_px, rh + gap_px, False)
            if pw > sheet_w_px - gap_px and can_rot:
                pw, ph, rot = (rh + gap_px, rw + gap_px, True)
            b["placed"].append((name, gap_px, gap_px, pw - gap_px, ph - gap_px, rot, path))
            b["free"] = [
                (pw, 0, (sheet_w_px - gap_px) - pw, max_h_px - gap_px),
                (0, ph, sheet_w_px - gap_px, (max_h_px - gap_px) - ph),
            ]

    pages = []
    for b in bins:
        used_h = max((p[2] + p[4] for p in b["placed"]), default=0) + gap_px
        pages.append((b["placed"], used_h))
    return pages, sheet_w_px


def render_pages(pages, w_px: int, prefix: str, out_dir: str, fixed_h_px: int = None, svg_dir: str = None):
    for old_p in glob.glob(os.path.join(out_dir, f"{prefix}*.png")):
        os.remove(old_p)
    if svg_dir:
        for old_s in glob.glob(os.path.join(svg_dir, f"{prefix}*.svg")):
            os.remove(old_s)
    cache = {}
    for idx, (placements, used_h_px) in enumerate(pages, 1):
        h_px = fixed_h_px if fixed_h_px is not None else used_h_px
        canvas = Image.new("RGBA", (w_px, h_px), (0, 0, 0, 0))
        svg_items = []
        for item_idx, item in enumerate(placements, 1):
            if len(item) == 7:
                name, x, y, w, h, rot, path = item
            else:
                name, x, y, w, h, path = item
                rot = False
            if y + h > h_px:
                continue
            key = (path, rot)
            if key not in cache:
                im = Image.open(path).convert("RGBA")
                if rot:
                    im = im.rotate(90, expand=True)
                cache[key] = im
            canvas.paste(cache[key], (x, y), cache[key])
            if svg_dir:
                x_mm = x * 25.4 / DPI
                y_mm = y * 25.4 / DPI
                w_mm = w * 25.4 / DPI
                h_mm = h * 25.4 / DPI
                rel_p = os.path.relpath(path, svg_dir).replace(os.sep, "/")
                if rot:
                    # PIL rotate(90, expand=True) equivale en SVG a rotate(-90) trasladado (x_mm, y_mm + h_mm)
                    svg_items.append(
                        f'  <g id="{name}-{item_idx}" transform="translate({x_mm:.2f}, {y_mm + h_mm:.2f}) rotate(-90)">\n'
                        f'    <image x="0" y="0" width="{h_mm:.2f}" height="{w_mm:.2f}" preserveAspectRatio="none" href="{rel_p}" xlink:href="{rel_p}"/>\n'
                        f'  </g>'
                    )
                else:
                    svg_items.append(
                        f'  <image id="{name}-{item_idx}" x="{x_mm:.2f}" y="{y_mm:.2f}" width="{w_mm:.2f}" height="{h_mm:.2f}" '
                        f'preserveAspectRatio="none" href="{rel_p}" xlink:href="{rel_p}"/>'
                    )
        w_cm = w_px * 25.4 / DPI / 10.0
        h_cm = h_px * 25.4 / DPI / 10.0
        used_cm = used_h_px * 25.4 / DPI / 10.0
        fname = f"{prefix}-parte{idx}-{w_cm:.0f}x{h_cm:.0f}cm-300dpi.png" if len(pages) > 1 else f"{prefix}-{w_cm:.0f}x{h_cm:.0f}cm-300dpi.png"
        out_p = os.path.join(out_dir, fname)
        canvas.save(out_p, dpi=(DPI, DPI))
        print(f"OK {fname}: {w_px}x{h_px} px ({w_cm:.1f}x{h_cm:.1f} cm, usado {used_cm:.1f} cm, {len(placements)} piezas)")
        if svg_dir:
            w_mm_tot = w_px * 25.4 / DPI
            h_mm_tot = h_px * 25.4 / DPI
            svg_name = fname.replace("-300dpi.png", ".svg")
            svg_p = os.path.join(svg_dir, svg_name)
            svg_content = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                f'width="{w_mm_tot:.2f}mm" height="{h_mm_tot:.2f}mm" viewBox="0 0 {w_mm_tot:.2f} {h_mm_tot:.2f}">\n'
                + "\n".join(svg_items)
                + "\n</svg>\n"
            )
            with open(svg_p, "w", encoding="utf-8") as f:
                f.write(svg_content)
            print(f"OK SVG {svg_name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--group", choices=["all", "uv", "grupo1", "grupo2"], default="all")
    args = parser.parse_args()

    # Homero ya se vectoriza limpio con fix_three_uv.py

    if args.group in ("all", "uv"):
        # 1. PLANCHA UV EXACTA 50 x 57 cm (platos escalados a 13x13 cm para que entre TODO en una sola hoja 50x57)
        platos_13 = []
        for p in ["plato-muneco-navidad-19cm-300dpi.png", "plato-papa-noel-navidad-19cm-300dpi.png",
                  "plato-arbol-navidad-19cm-300dpi.png", "plato-corona-navidad-19cm-300dpi.png"]:
            src_p = os.path.join(OUT_UV, p)
            dst_p = os.path.join(OUT_UV, p.replace("-19cm-", "-13cm-"))
            im = Image.open(src_p).convert("RGBA").resize((cm_to_px(13.0), cm_to_px(13.0)), Image.Resampling.LANCZOS)
            im.save(dst_p, dpi=(DPI, DPI))
            platos_13.append(dst_p)

        uv_items = [
            ("taza-flork-paciencia", os.path.join(OUT_UV, "taza-flork-paciencia-8.5x11cm-300dpi.png"), 1),
            ("taza-flork-error", os.path.join(OUT_UV, "taza-flork-error-8.5x10.5cm-300dpi.png"), 1),
            ("taza-cara-de-culo", os.path.join(OUT_UV, "taza-cara-de-culo-8.5x9.5cm-300dpi.png"), 1),
            ("taza-flork-viboras", os.path.join(OUT_UV, "taza-flork-viboras-19.5x9cm-300dpi.png"), 1),
            ("taza-snoopy-egresado", os.path.join(OUT_UV, "taza-snoopy-egresado-19x8.5cm-300dpi.png"), 1),
            ("taza-milagros", os.path.join(OUT_UV, "taza-milagros-buenas-personas-9cm-300dpi.png"), 1),
            ("taza-suenos", os.path.join(OUT_UV, "taza-suenos-grandes-9cm-300dpi.png"), 1),
            ("copa-vida", os.path.join(OUT_UV, "copa-vida-momentos-6.5x6.5cm-300dpi.png"), 1),
            ("copa-magia", os.path.join(OUT_UV, "copa-magia-conectar-6.5x6.5cm-300dpi.png"), 1),
            ("copa-suerte", os.path.join(OUT_UV, "copa-suerte-coincidir-6.5x6.5cm-300dpi.png"), 1),
            ("copa-aventuras", os.path.join(OUT_UV, "copa-aventuras-esperan-6.5x6.5cm-300dpi.png"), 1),
            ("copa-brindis", os.path.join(OUT_UV, "copa-brindis-quedan-6.5x6.5cm-300dpi.png"), 1),
            ("copa-alvarez", os.path.join(OUT_UV, "copa-familia-alvarez-7x7.5cm-300dpi.png"), 1),
            ("plato-muneco-13", platos_13[0], 1),
            ("plato-noel-13", platos_13[1], 1),
            ("plato-arbol-13", platos_13[2], 1),
            ("plato-corona-13", platos_13[3], 1),
        ]
        uv_pages, uv_w = pack_into_pages(uv_items, 50.0, 57.0, 0.85)
        print(f"UV pages: {len(uv_pages)}")
        render_pages(uv_pages, uv_w, "plancha-uv", OUT_PLANCHAS_UV, fixed_h_px=cm_to_px(57.0) if len(uv_pages) == 1 else None)

    if args.group in ("all", "grupo1"):
        # 2. GRUPO A TEXTIL: Escuelita Bíblica + FRIDOC AIR (empaquetado 2D MaxRects, tope 180 cm <= 2 m)
        nombres = ["alison", "vicky", "yahir", "ambar", "romeneya", "bastian", "maribel", "enzo", "ian",
                   "oriana", "eimi", "yoselin", "selena", "abigail", "teresa", "rocio", "cristina", "walter"]
        grupo_a = [
            ("fridoc-pecho", os.path.join(OUT_TX, "fridoc-air-pecho-10x4.5cm-300dpi.png"), 4),
            ("fridoc-espalda", os.path.join(OUT_TX, "fridoc-air-espalda-30x35cm-300dpi.png"), 4),
            ("escuelita-t6-8", os.path.join(OUT_TX, "escuelita-biblica-15x15cm-talle6-8-300dpi.png"), 5),
            ("escuelita-t10-16", os.path.join(OUT_TX, "escuelita-biblica-20x25cm-talle10a16-300dpi.png"), 10),
            ("escuelita-t1-4", os.path.join(OUT_TX, "escuelita-biblica-30x30cm-talle1a4-300dpi.png"), 3),
            ("escuelita-logo-3", os.path.join(OUT_TX, "escuelita-logo-ministerio-3x3cm-300dpi.png"), 6),
            ("escuelita-logo-5", os.path.join(OUT_TX, "escuelita-logo-ministerio-5x5cm-300dpi.png"), 12),
        ] + [(f"nom-{n}", os.path.join(OUT_TX, f"escuelita-nombre-{n}-300dpi.png"), 1) for n in nombres]

        ga_pages, tx_w = pack_maxrects_pages(grupo_a, 57.0, 180.0, 1.5, rotate_names=None)
        render_pages(ga_pages, tx_w, "plancha-textil-grupo1-escuelita-fridoc", OUT_PLANCHAS_TX, svg_dir=SRC_PLANCHAS_TX)

    if args.group in ("all", "grupo2"):
        # 3. GRUPO B TEXTIL: Aguas de Formosa (3 VW 30cm + 3 Iveco 30cm + 3 Logo 25cm + 4 Engranaje 10x11cm; sin Sector Mecánica)
        #    + Bodies (2 c/u) + PR/Rock (25cm prop) + Foto Luciana (20cm) — en 1 plancha <= 180 cm (<= 2 m)
        grupo_b = [
            ("af-logo-25", os.path.join(OUT_TX, "af-logo-25x25cm-300dpi.png"), 3),
            ("af-camion-vw-30", os.path.join(OUT_TX, "af-camion-vw-desobstruccion-30cm-300dpi.png"), 3),
            ("af-camion-iveco-30", os.path.join(OUT_TX, "af-camion-iveco-desobstruccion-30cm-300dpi.png"), 3),
            ("af-engranaje-10x11", os.path.join(OUT_TX, "af-engranaje-desobstruccion-10x11cm-300dpi.png"), 4),
            ("body-trio", os.path.join(OUT_TX, "mi-primera-navidad-trio-body-16cm-300dpi.png"), 2),
            ("body-mickey", os.path.join(OUT_TX, "mi-1ra-navidad-mickey-body-16x18cm-300dpi.png"), 2),
            ("pr-pecho", os.path.join(OUT_TX, "pr-redondos-pecho-10x8cm-300dpi.png"), 1),
            ("pr-espalda-25", os.path.join(OUT_TX, "pr-redondos-espalda-25cm-300dpi.png"), 1),
            ("foto-abejita", os.path.join(OUT_TX, "foto-nena-abejita-20cm-300dpi.png"), 1),
        ]
        gb_pages, tx_w = pack_maxrects_pages(
            grupo_b, 57.0, 180.0, 1.5,
            rotate_names={"af-camion-vw-30", "af-camion-iveco-30", "af-engranaje-10x11", "body-trio", "body-mickey"},
        )
        render_pages(gb_pages, tx_w, "plancha-textil-grupo2-aguas-bodies-rock", OUT_PLANCHAS_TX, svg_dir=SRC_PLANCHAS_TX)
