#!/usr/bin/env python3
"""
Arma la Media Plancha DTF Textil exclusiva "La Profe" (57.00 x 50.00 cm exactos,
6732 x 5906 px @ 300 DPI RGBA, margen de corte 3.5 mm, todas derechas sin rotar, 5 piezas):
  - Fila 1: 1x Mamá + 1x Papá + 1x Hermano #1 (18.50 x 22.11 cm c/u proporcional)
  - Fila 2: 1x Hermano #2 (18.50 x 22.11 cm) + 1x Foto ¡Felicitaciones Profe! (~23.53 x 25.00 cm)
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
SHEET_W_PX = int(round(57.0 * PX_PER_CM))  # 6732 px
SHEET_H_PX = int(round(50.0 * PX_PER_CM))  # 5906 px
GAP_CM = 0.35
GAP_PX = int(round(GAP_CM * PX_PER_CM))    # 41 px
FLORK_W_PX = int(round(18.50 * PX_PER_CM)) # 2185 px


def load_flork_scaled(path: Path) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    target_h = int(round(im.height * (FLORK_W_PX / im.width)))
    rgb = im.convert("RGB").resize((FLORK_W_PX, target_h), Image.Resampling.LANCZOS)
    a = im.getchannel("A").resize((FLORK_W_PX, target_h), Image.Resampling.LANCZOS)
    rgb_arr = np.asarray(rgb, dtype=np.uint8).copy()
    a_arr = np.asarray(a, dtype=np.uint8)
    rgb_arr[a_arr == 0] = 0
    return Image.fromarray(np.dstack([rgb_arr, a_arr]), mode="RGBA")


def main() -> None:
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    mama = load_flork_scaled(TANDA2_TX / "profe-mama-25x28cm-300dpi.png")
    papa = load_flork_scaled(TANDA2_TX / "profe-papa-25x28cm-300dpi.png")
    herm1 = load_flork_scaled(TANDA2_TX / "profe-hermano-25x28cm-300dpi.png")
    herm2 = herm1.copy()
    foto = Image.open(PNG_DIR / "profe-foto-felicitaciones-mama-papa-23.5x25cm-300dpi.png").convert("RGBA")
    bb = foto.getbbox()
    if bb:
        foto = foto.crop(bb)

    # Distribuir fila 1 centrando el margen horizontal
    row1_w = mama.width + papa.width + herm1.width + 2 * GAP_PX
    x0_r1 = (SHEET_W_PX - row1_w) // 2
    assert x0_r1 >= GAP_PX, "Fila 1 excede ancho de 57 cm"
    row1_h = max(mama.height, papa.height, herm1.height)

    placements = [
        ("1. Mamá de la profe", x0_r1, GAP_PX, mama),
        ("2. Papá de la profe", x0_r1 + mama.width + GAP_PX, GAP_PX, papa),
        ("3. Hermano de la profe #1", x0_r1 + mama.width + papa.width + 2 * GAP_PX, GAP_PX, herm1),
    ]

    y_r2 = GAP_PX + row1_h + GAP_PX
    placements.append(("4. Hermano de la profe #2", x0_r1, y_r2, herm2))
    placements.append(("5. Foto ¡Felicitaciones Profe!", x0_r1 + herm2.width + GAP_PX, y_r2, foto))

    # Verificar límites, cajas con margen y máscara alfa
    canvas = Image.new("RGBA", (SHEET_W_PX, SHEET_H_PX), (0, 0, 0, 0))
    occ = np.zeros((SHEET_H_PX, SHEET_W_PX), dtype=np.uint8)
    for i, (l1, x1, y1, im1) in enumerate(placements):
        w1, h1 = im1.size
        assert x1 >= GAP_PX and y1 >= GAP_PX and x1 + w1 <= SHEET_W_PX - GAP_PX and y1 + h1 <= SHEET_H_PX - GAP_PX, (
            f"{l1} fuera de límites ({x1},{y1},{w1},{h1})"
        )
        for l2, x2, y2, im2 in placements[i + 1 :]:
            w2, h2 = im2.size
            assert (x1 + w1 + GAP_PX <= x2 or x2 + w2 + GAP_PX <= x1 or y1 + h1 + GAP_PX <= y2 or y2 + h2 + GAP_PX <= y1), (
                f"Colisión con margen entre {l1} y {l2}"
            )
        a_np = (np.asarray(im1.getchannel("A")) > 0).astype(np.uint8)
        assert not np.any((occ[y1 : y1 + h1, x1 : x1 + w1] > 0) & (a_np > 0)), f"Colisión alfa en {l1}"
        occ[y1 : y1 + h1, x1 : x1 + w1] |= a_np
        canvas.alpha_composite(im1, (x1, y1))

    out_p = PNG_DIR / "plancha-dtf-textil-profe-5uds-57x50cm-300dpi.png"
    canvas.save(out_p, dpi=(DPI, DPI))

    # Preview sobre fondo #22252A
    scale_prev = 0.22
    pw, ph = int(round(SHEET_W_PX * scale_prev)), int(round(SHEET_H_PX * scale_prev))
    prev = Image.new("RGBA", (pw, ph), (34, 37, 42, 255))
    prev.alpha_composite(canvas.resize((pw, ph), Image.Resampling.LANCZOS))
    dr = ImageDraw.Draw(prev)
    for lbl, px, py, im in placements:
        rx0, ry0 = int(px * scale_prev), int(py * scale_prev)
        rx1, ry1 = int((px + im.width) * scale_prev), int((py + im.height) * scale_prev)
        dr.rectangle([rx0, ry0, rx1, ry1], outline=(0, 220, 190, 220), width=2)
        dr.rectangle([rx0, ry0, min(rx1, rx0 + 230), ry0 + 20], fill=(0, 0, 0, 190))
        dr.text((rx0 + 5, ry0 + 3), f"{lbl} ({im.width/PX_PER_CM:.1f}x{im.height/PX_PER_CM:.1f})", fill=(255, 235, 80, 255))

    # Marcar zona libre disponible abajo a la derecha
    free_x = x0_r1 + herm2.width + GAP_PX + foto.width + GAP_PX
    free_w_cm = (SHEET_W_PX - GAP_PX - free_x) / PX_PER_CM
    free_h_cm = (SHEET_H_PX - GAP_PX - y_r2) / PX_PER_CM
    fx0, fy0 = int(free_x * scale_prev), int(y_r2 * scale_prev)
    fx1, fy1 = int((SHEET_W_PX - GAP_PX) * scale_prev), int((SHEET_H_PX - GAP_PX) * scale_prev)
    dr.rectangle([fx0, fy0, fx1, fy1], outline=(255, 160, 60, 220), width=2)
    dr.text((fx0 + 6, fy0 + 6), f"Libre {free_w_cm:.1f}x{free_h_cm:.1f}cm", fill=(255, 180, 80, 255))
    prev.convert("RGB").save(SCRATCH_DIR / "preview_plancha_profe_57x50.png")

    print(f"OK Media Plancha Profe: {out_p.name} -> {SHEET_W_PX}x{SHEET_H_PX} px (57.00 x 50.00 cm @ 300 DPI)")
    for lbl, px, py, im in placements:
        print(f"  {lbl:30s}: {im.width/PX_PER_CM:5.2f} x {im.height/PX_PER_CM:5.2f} cm @ ({px/PX_PER_CM:5.2f}, {py/PX_PER_CM:5.2f})")
    print(f"  Espacio libre inf-der: {free_w_cm:.2f} x {free_h_cm:.2f} cm")


if __name__ == "__main__":
    main()
