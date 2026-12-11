#!/usr/bin/env python3
"""
Extracts and vectorizes the white graphic elements (Christmas tree + gifts,
Nativity scene, and '¡Felices Fiestas!' lettering) from the HCF polo mockup
using high-resolution upscaling + adaptive thresholding + potrace.
"""
import os
import subprocess
import numpy as np
from PIL import Image, ImageFilter

SRC_IMG = "/home/j4ckp0t/Proyectos/diseños-impresion/WhatsApp Image 2026-11-15 at 22.23.57.jpeg"
TMP_DIR = "/home/j4ckp0t/Proyectos/diseños-impresion/scripts/tmp_hcf"
os.makedirs(TMP_DIR, exist_ok=True)

img = Image.open(SRC_IMG).convert("RGB")
w, h = img.size
print(f"Source image: {w}x{h}")

# Regions (x1, y1, x2, y2) in normalized coordinates -> pixel coords
# Let's check exact regions on 1024x936:
# Front bottom-left tree + gifts: x: 0.08..0.33, y: 0.58..0.88
# Back nativity scene: x: 0.62..0.85, y: 0.45..0.62
# Back ¡Felices Fiestas!: x: 0.60..0.87, y: 0.60..0.69
regions = {
    "tree_gifts": (int(w * 0.08), int(h * 0.58), int(w * 0.33), int(h * 0.88)),
    "nativity": (int(w * 0.61), int(h * 0.45), int(w * 0.86), int(h * 0.615)),
    "felices_fiestas": (int(w * 0.60), int(h * 0.60), int(w * 0.87), int(h * 0.695)),
}

for name, box in regions.items():
    crop = img.crop(box)
    # Upscale 4x with Lanczos for smooth potrace curves
    cw, ch = crop.size
    up = crop.resize((cw * 4, ch * 4), Image.Resampling.LANCZOS)
    arr = np.array(up, dtype=np.float32)

    # White graphics on dark burgundy/black: high brightness & low saturation
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    sat = np.where(max_c > 0, (max_c - min_c) / max_c, 0)

    # Mask: bright white/light-gray pixels
    mask = (lum > 145) & (sat < 0.38)
    # Potrace traces black pixels on white background -> invert: 0 = foreground (black), 255 = background (white)
    bw = np.where(mask, 0, 255).astype(np.uint8)
    bw_img = Image.fromarray(bw, mode="L")

    pbm_path = os.path.join(TMP_DIR, f"{name}.pbm")
    svg_path = os.path.join(TMP_DIR, f"{name}.svg")
    preview_path = os.path.join(TMP_DIR, f"{name}_preview.png")

    bw_img.save(pbm_path)
    crop.save(preview_path)

    # Run potrace with smooth corner/curve settings
    subprocess.run([
        "potrace", pbm_path,
        "-s",
        "-o", svg_path,
        "--turdsize", "25",
        "--alphamax", "1.0",
        "--opttolerance", "0.2"
    ], check=True)
    print(f"Extracted {name}: crop={cw}x{ch} -> {svg_path}")
