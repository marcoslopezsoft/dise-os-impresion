import subprocess
from pathlib import Path
import numpy as np
from PIL import Image

root = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
img = Image.open(root / "WhatsApp Image 2026-11-15 at 22.29.19.jpeg").convert("RGB")
w, h = img.size

# Crop the central white circle region where the red map shape lives
# In 1254x1254, the map shape is roughly in the middle
cx, cy = w // 2, h // 2
crop_box = (int(w * 0.28), int(h * 0.39), int(w * 0.76), int(h * 0.67))
crop = img.crop(crop_box)
arr = np.array(crop)

# Red mask: high R, low G, low B
red_mask = (arr[:, :, 0] > 170) & (arr[:, :, 1] < 80) & (arr[:, :, 2] < 80)

# Save as PBM (P1 or P4) via PIL 1-bit image
# Note: in potrace, black (0) is foreground
bw = Image.fromarray(np.where(red_mask, 0, 255).astype(np.uint8), mode="L").convert("1")
pbm_path = root / "scripts" / "liborsi_shape.pbm"
svg_path = root / "scripts" / "liborsi_shape.svg"
bw.save(pbm_path)

subprocess.run(
    ["potrace", str(pbm_path), "-s", "-o", str(svg_path), "--turdsize", "10", "--opttolerance", "0.2"],
    check=True,
)
print("Extracted:", svg_path)
print(svg_path.read_text()[:1200])
