#!/usr/bin/env python3
"""
Prepares 'La Magia Polirubro / Sublimación LELA' logo for DTF printing:
- Gorra (cap front): 6 x 6 cm (709 x 709 px @ 300 DPI)
- Pecho izquierdo (Figura 6): 12 x 12 cm (1417 x 1417 px @ 300 DPI)

Works at 2834x2834 supersampled resolution before downsampling with Lanczos:
- Removes exterior white background & rounded-corner artifacts
- Removes enclosed white pockets in the outer splash/paintbrush zone
- Keeps the white interior inside the main oval 100% solid for DTF white ink
- Smooths & defringes outer edges so there is zero white halo on dark garments.
"""
import os
import subprocess
from collections import deque
import numpy as np
from PIL import Image, ImageFilter

BASE_DIR = "/home/j4ckp0t/Proyectos/diseños-impresion"
SRC_UPLOAD = "/home/j4ckp0t/.gemini/antigravity-cli/brain/62119201-392e-4714-80d0-98daa1d64b07/.user_uploaded/uploaded_media_0_1794866854023.png"
OUT_DIR = os.path.join(BASE_DIR, "output")
TMP_DIR = os.path.join(BASE_DIR, "scripts", "tmp_magia")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TMP_DIR, exist_ok=True)


def remove_exterior_clean(pil_img: Image.Image) -> Image.Image:
    rgba = pil_img.convert("RGBA")
    arr = np.array(rgba)
    h, w, _ = arr.shape
    r = arr[:, :, 0].astype(np.int16)
    g = arr[:, :, 1].astype(np.int16)
    b = arr[:, :, 2].astype(np.int16)

    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    sat = max_c - min_c
    lum = 0.299 * r + 0.587 * g + 0.114 * b

    # Near-white mask for exterior & outer splash pockets
    is_white = (lum > 218) & (sat < 30)

    # Remove 4 tiny dark rounded-corner artifacts
    corner_r = max(16, int(w * 0.025))
    for cy, cx in [(0, 0), (0, w - 1), (h - 1, 0), (h - 1, w - 1)]:
        y0, y1 = max(0, cy - corner_r), min(h, cy + corner_r + 1)
        x0, x1 = max(0, cx - corner_r), min(w, cx + corner_r + 1)
        is_white[y0:y1, x0:x1] = True

    # Inner oval protection: never let exterior flood-fill leak inside the main red oval,
    # bottom ribbon, or behind 'Remeras / Regalos / mas...' next to the little red cap.
    yy, xx = np.ogrid[:h, :w]
    dist_norm = ((xx - 0.50 * w) / (0.455 * w)) ** 2 + ((yy - 0.51 * h) / (0.435 * h)) ** 2
    bottom_ribbon = (yy > int(0.74 * h)) & (yy < int(0.95 * h)) & (xx > int(0.15 * w)) & (xx < int(0.85 * w))
    protected_interior = (dist_norm < 0.98) | bottom_ribbon

    # 1) Border flood-fill (blocked from entering protected_interior)
    exterior = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_white[y, x] and not exterior[y, x]:
                exterior[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_white[y, x] and not exterior[y, x]:
                exterior[y, x] = True
                q.append((y, x))

    while q:
        y, x = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not exterior[ny, nx]:
                if is_white[ny, nx] and not protected_interior[ny, nx]:
                    exterior[ny, nx] = True
                    q.append((ny, nx))

    # 2) Enclosed white pockets in the top paintbrush/splash zone (y < 0.21*h)
    #    and below the bottom ribbon (y > 0.90*h)
    outer_zone = ((yy < int(0.21 * h)) & (dist_norm > 0.65)) | (yy > int(0.90 * h))
    checked = exterior.copy()
    for y in range(0, h, 2):
        for x in range(0, w, 2):
            if not checked[y, x] and is_white[y, x] and outer_zone[y, x]:
                comp = []
                cq = deque([(y, x)])
                checked[y, x] = True
                touches_protected = False
                while cq:
                    cy, cx = cq.popleft()
                    comp.append((cy, cx))
                    if protected_interior[cy, cx] and cy >= int(0.21 * h):
                        touches_protected = True
                    for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                        ny, nx = cy + dy, cx + dx
                        if 0 <= ny < h and 0 <= nx < w and not checked[ny, nx] and is_white[ny, nx]:
                            checked[ny, nx] = True
                            cq.append((ny, nx))
                if not touches_protected and len(comp) < (w * h * 0.025):
                    for cy, cx in comp:
                        exterior[cy, cx] = True

    # 3) Defringe & smooth alpha at 2834px:
    #    1px morphological expansion of exterior + 1.2px Gaussian anti-alias
    ext_img = Image.fromarray(np.where(exterior, 255, 0).astype(np.uint8), mode="L")
    ext_dilated = ext_img.filter(ImageFilter.MaxFilter(3))  # +1px at 2834px
    alpha_raw = np.where(np.array(ext_dilated) > 127, 0, 255).astype(np.uint8)
    alpha_smooth = Image.fromarray(alpha_raw, mode="L").filter(ImageFilter.GaussianBlur(radius=1.2))

    arr[:, :, 3] = np.array(alpha_smooth)
    return Image.fromarray(arr, mode="RGBA")


def main():
    ss_px = 2834
    ss_tmp = os.path.join(TMP_DIR, "ss_2834.png")

    subprocess.run([
        "magick", SRC_UPLOAD,
        "-filter", "Lanczos",
        "-resize", f"{ss_px}x{ss_px}!",
        "-unsharp", "0x1.0+0.8+0.02",
        ss_tmp
    ], check=True)

    im_ss = Image.open(ss_tmp)
    clean_ss = remove_exterior_clean(im_ss)

    variants = [
        (709, "la-magia-gorra-6x6cm-300dpi.png"),
        (1417, "la-magia-pecho-12x12cm-300dpi.png"),
    ]
    for target_px, out_name in variants:
        out_im = clean_ss.resize((target_px, target_px), Image.Resampling.LANCZOS)
        out_path = os.path.join(OUT_DIR, out_name)
        out_im.save(out_path, dpi=(300, 300))

        ver = Image.open(out_path)
        w_cm = ver.width / 300.0 * 2.54
        h_cm = ver.height / 300.0 * 2.54
        print(f"{out_name}: {ver.width}x{ver.height} px | {w_cm:.1f} x {h_cm:.1f} cm | mode={ver.mode} | dpi={ver.info.get('dpi')}")


if __name__ == "__main__":
    main()
