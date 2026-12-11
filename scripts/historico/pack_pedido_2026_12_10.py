#!/usr/bin/env python3
"""
Arma la plancha DTF Textil del pedido Miriam Alvarez (2026-12-10) en `57,00 x 100,00 cm` exactos
(`6732 x 11811 px` @ 300 DPI RGBA transparente, 12 piezas permitiendo rotación 90°):
  - 2x Hermana de la profe. (25.22 x 30.00 cm)
  - 1x Collage 20 Adidas (28.00 x 26.82 cm)
  - 1x Hermano de la profe. (21.02 x 25.00 cm)
  - 1x Manos entrelazadas (20.59 x 25.00 cm)
  - 1x Sobrina de la profe. (18.43 x 22.00 cm)
  - 3x Sobrino de la profe. (16.75 x 20.00 cm)
  - 1x Mi 1er añito Melody Oriana (14.16 x 15.00 cm)
  - 1x Sobrino de la profe. body (10.00 x 11.94 cm)
  - 1x Emily blanco (5.15 x 3.00 cm)
"""

import random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
PEDIDO_DIR = ROOT / "diseño_individuales" / "pedido-2026-12-10"
PNG_DIR = PEDIDO_DIR / "png-300dpi"
SCRATCH_DIR = Path(
    "/home/j4ckp0t/.gemini/antigravity-cli/brain/644d087d-1523-48c0-811e-5ac8754071f2/scratch"
)

DPI = 300
PX_PER_CM = DPI / 2.54
SHEET_W_PX = int(round(57.0 * PX_PER_CM))   # 6732 px
SHEET_H_PX = int(round(100.0 * PX_PER_CM))  # 11811 px


def load_cropped(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    return im


def _pack_order(
    ordered: list[tuple[str, Image.Image]],
    sheet_w: int,
    sheet_h: int,
    gap_px: int,
    score_mode: str,
) -> tuple[list[tuple[str, int, int, Image.Image, bool]], int, list[tuple[int, int, int, int]]] | None:
    """Empaqueta una ordenación dada permitiendo rotación 90° en plancha con margen `gap_px`."""
    free: list[tuple[int, int, int, int]] = [
        (gap_px, gap_px, sheet_w - 2 * gap_px, sheet_h - 2 * gap_px)
    ]
    placed: list[tuple[str, int, int, Image.Image, bool]] = []

    for label, im in ordered:
        pw, ph = im.size
        orients: list[tuple[int, int, bool]] = [(pw, ph, False)]
        if pw != ph:
            orients.append((ph, pw, True))
        best = None
        for fx, fy, fw, fh in free:
            for ow, oh, rot in orients:
                if ow <= fw and oh <= fh:
                    if score_mode == "bl":
                        sc = (fy, fx, min(fw - ow, fh - oh))
                    elif score_mode == "bssf":
                        sc = (min(fw - ow, fh - oh), max(fw - ow, fh - oh), fy, fx)
                    elif score_mode == "baf":
                        sc = (fw * fh - ow * oh, fy, fx)
                    else:
                        sc = (fy, min(fw - ow, fh - oh), fx)
                    if best is None or sc < best[0]:
                        best = (sc, fx, fy, ow, oh, rot)
        if best is None:
            return None
        _, bx, by, ow, oh, rot = best
        placed_im = im.transpose(Image.Transpose.ROTATE_90) if rot else im
        placed.append((label, bx, by, placed_im, rot))

        px0, py0 = bx - gap_px, by - gap_px
        px1, py1 = bx + ow + gap_px, by + oh + gap_px
        new_free: list[tuple[int, int, int, int]] = []
        for fx, fy, fw, fh in free:
            fx1, fy1 = fx + fw, fy + fh
            if px1 <= fx or px0 >= fx1 or py1 <= fy or py0 >= fy1:
                new_free.append((fx, fy, fw, fh))
                continue
            if px0 > fx:
                new_free.append((fx, fy, px0 - fx, fh))
            if px1 < fx1:
                new_free.append((px1, fy, fx1 - px1, fh))
            if py0 > fy:
                new_free.append((fx, fy, fw, py0 - fy))
            if py1 < fy1:
                new_free.append((fx, py1, fw, fy1 - py1))

        pruned: list[tuple[int, int, int, int]] = []
        for i, r1 in enumerate(new_free):
            if r1[2] <= 4 or r1[3] <= 4:
                continue
            contained = False
            for j, r2 in enumerate(new_free):
                if (
                    i != j
                    and r1[0] >= r2[0]
                    and r1[1] >= r2[1]
                    and r1[0] + r1[2] <= r2[0] + r2[2]
                    and r1[1] + r1[3] <= r2[1] + r2[3]
                ):
                    contained = True
                    break
            if not contained:
                pruned.append(r1)
        free = pruned

    used_h = max(y + im.height for _, _, y, im, _ in placed) + gap_px
    return placed, used_h, free


def pack_maxrects(
    items: list[tuple[str, Image.Image]],
    sheet_w: int,
    sheet_h: int,
    gap_px: int,
    prefer_upright_label: str = "Collage 20 Adidas",
) -> tuple[list[tuple[str, int, int, Image.Image, bool]], int, list[tuple[int, int, int, int]]]:
    """Búsqueda determinista MaxRects (rotación 90°) priorizando `prefer_upright_label` derecho."""
    by_area = sorted(items, key=lambda it: it[1].width * it[1].height, reverse=True)
    orders: list[list[tuple[str, Image.Image]]] = [
        by_area,
        sorted(items, key=lambda it: max(it[1].width, it[1].height), reverse=True),
        sorted(items, key=lambda it: it[1].height, reverse=True),
        sorted(items, key=lambda it: it[1].width, reverse=True),
    ]
    rng = random.Random(42)
    for _ in range(120):
        a = list(by_area[:7])
        b = list(by_area[7:])
        rng.shuffle(a)
        rng.shuffle(b)
        orders.append(a + b)

    fallback = None
    for ord_items in orders:
        for sc in ("bssf", "bl", "baf", "bl2"):
            res = _pack_order(ord_items, sheet_w, sheet_h, gap_px, sc)
            if res is None:
                continue
            placed, used_h, free = res
            upright_ok = any(lbl == prefer_upright_label and not rot for lbl, _, _, _, rot in placed)
            if upright_ok:
                return placed, used_h, free
            if fallback is None:
                fallback = (placed, used_h, free)

    if fallback is not None:
        return fallback
    raise RuntimeError(f"Las {len(items)} piezas no entran en {sheet_w}x{sheet_h} con gap={gap_px}px")


def main() -> None:
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    catalog = [
        ("Hermana de la profe #1", "profe-hermana-30cm-300dpi.png"),
        ("Hermana de la profe #2", "profe-hermana-30cm-300dpi.png"),
        ("Collage 20 Adidas", "collage-20-adidas-28x27cm-300dpi.png"),
        ("Hermano de la profe", "profe-hermano-25cm-300dpi.png"),
        ("Manos entrelazadas", "manos-entrelazadas-25cm-300dpi.png"),
        ("Sobrina de la profe", "profe-sobrina-20x22cm-300dpi.png"),
        ("Sobrino de la profe #1", "profe-sobrino-18x20cm-300dpi.png"),
        ("Sobrino de la profe #2", "profe-sobrino-18x20cm-300dpi.png"),
        ("Sobrino de la profe #3", "profe-sobrino-18x20cm-300dpi.png"),
        ("Melody Oriana 15x15", "melody-oriana-15cm-300dpi.png"),
        ("Sobrino body 10x16", "profe-sobrino-body-10x16cm-300dpi.png"),
        ("Emily blanco", "nombre-emily-blanco-6x3cm-300dpi.png"),
    ]
    items = [(lbl, load_cropped(PNG_DIR / fname)) for lbl, fname in catalog]

    # Probar 5.0 mm de margen primero; si excede 100 cm usar 4.5 / 4.0 mm
    chosen = None
    chosen_gap_cm = None
    for gap_cm in (0.50, 0.45, 0.40):
        gap_px = int(round(gap_cm * PX_PER_CM))
        try:
            placed, used_h, free = pack_maxrects(items, SHEET_W_PX, SHEET_H_PX, gap_px)
            chosen = (placed, used_h, free, gap_px)
            chosen_gap_cm = gap_cm
            break
        except RuntimeError:
            continue

    assert chosen is not None, "Las 12 piezas no entraron en 57 x 100 cm ni con 4.0 mm de margen"
    placed, used_h, free, gap_px = chosen

    # Verificaciones estrictas y composición
    canvas = Image.new("RGBA", (SHEET_W_PX, SHEET_H_PX), (0, 0, 0, 0))
    occ = np.zeros((SHEET_H_PX, SHEET_W_PX), dtype=np.uint8)
    for i, (l1, x1, y1, im1, _rot1) in enumerate(placed):
        w1, h1 = im1.size
        assert (
            x1 >= gap_px
            and y1 >= gap_px
            and x1 + w1 <= SHEET_W_PX - gap_px
            and y1 + h1 <= SHEET_H_PX - gap_px
        ), f"{l1} fuera de límites"
        for l2, x2, y2, im2, _rot2 in placed[i + 1 :]:
            w2, h2 = im2.size
            assert (
                x1 + w1 + gap_px <= x2
                or x2 + w2 + gap_px <= x1
                or y1 + h1 + gap_px <= y2
                or y2 + h2 + gap_px <= y1
            ), f"Colisión con margen entre {l1} y {l2}"
        a_np = (np.asarray(im1.getchannel("A")) > 0).astype(np.uint8)
        assert not np.any((occ[y1 : y1 + h1, x1 : x1 + w1] > 0) & (a_np > 0)), f"Colisión alfa en {l1}"
        occ[y1 : y1 + h1, x1 : x1 + w1] |= a_np
        canvas.alpha_composite(im1, (x1, y1))

    out_path = PNG_DIR / "plancha-dtf-textil-12uds-57x100cm-300dpi.png"
    canvas.save(out_path, dpi=(DPI, DPI))
    old_path = PNG_DIR / "plancha-dtf-textil-11uds-57x100cm-300dpi.png"
    old_path.unlink(missing_ok=True)

    # Preview anotado sobre fondo #22252A
    scale_prev = 0.16
    pw, ph = int(round(SHEET_W_PX * scale_prev)), int(round(SHEET_H_PX * scale_prev))
    prev = Image.new("RGBA", (pw, ph), (34, 37, 42, 255))
    prev.alpha_composite(canvas.resize((pw, ph), Image.Resampling.LANCZOS))
    dr = ImageDraw.Draw(prev)
    for lbl, px, py, im, rot in sorted(placed, key=lambda t: (t[2], t[1])):
        rx0, ry0 = int(px * scale_prev), int(py * scale_prev)
        rx1, ry1 = int((px + im.width) * scale_prev), int((py + im.height) * scale_prev)
        dr.rectangle([rx0, ry0, rx1, ry1], outline=(0, 220, 190, 220), width=2)
        rot_tag = " [90°]" if rot else ""
        tag = f"{lbl}{rot_tag} ({im.width/PX_PER_CM:.1f}x{im.height/PX_PER_CM:.1f})"
        dr.rectangle([rx0, ry0, min(rx1, rx0 + len(tag) * 6 + 10), ry0 + 16], fill=(0, 0, 0, 200))
        dr.text((rx0 + 4, ry0 + 2), tag, fill=(255, 235, 80, 255))

    # Marcar zona inferior libre si existe
    if used_h < SHEET_H_PX - gap_px:
        fy0 = int(used_h * scale_prev)
        fy1 = int((SHEET_H_PX - gap_px) * scale_prev)
        dr.rectangle([4, fy0, pw - 4, fy1], outline=(255, 160, 60, 220), width=2)
        dr.text(
            (10, fy0 + 6),
            f"Libre inferior: 56.0 x {(SHEET_H_PX - used_h)/PX_PER_CM:.2f} cm",
            fill=(255, 180, 80, 255),
        )
    prev.convert("RGB").save(SCRATCH_DIR / "preview_plancha_2026_12_10_12uds.png")

    used_cm = used_h / PX_PER_CM
    area_cm2 = sum((im.width / PX_PER_CM) * (im.height / PX_PER_CM) for _, _, _, im, _ in placed)
    print(
        f"OK Plancha {out_path.name}: {SHEET_W_PX}x{SHEET_H_PX} px (57.00 x 100.00 cm @ 300 DPI) | "
        f"gap={chosen_gap_cm*10:.1f} mm | alto ocupado={used_cm:.2f} cm | ocupación={area_cm2/57:.1f}%"
    )
    for lbl, px, py, im, rot in sorted(placed, key=lambda t: (t[2], t[1])):
        rot_s = "rot90" if rot else "right"
        print(
            f"  {lbl:25s}: {im.width/PX_PER_CM:5.2f} x {im.height/PX_PER_CM:5.2f} cm ({rot_s}) @ "
            f"({px/PX_PER_CM:5.2f}, {py/PX_PER_CM:5.2f})"
        )


if __name__ == "__main__":
    main()
