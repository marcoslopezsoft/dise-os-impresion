import subprocess
from collections import deque
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
OUT_DIR = ROOT / "output"
TMP_DIR = ROOT / "scripts" / "tmp_exact"
OUT_DIR.mkdir(parents=True, exist_ok=True)
TMP_DIR.mkdir(parents=True, exist_ok=True)

SRC_BACK = ROOT / "WhatsApp Image 2026-11-15 at 22.27.36.jpeg"
SRC_FRONT = ROOT / "WhatsApp Image 2026-11-15 at 22.29.19.jpeg"


def prepare_round_front(src: Path, dst: Path) -> None:
    """
    Fix the clipped outer edges (left, right, top) of the front round crest:
    1. Pad canvas so the outer circle has clean margin on all 4 sides.
    2. Normalize slight vertical squash if needed so it is a true circle.
    3. Redraw the outermost concentric blue ring cleanly 360 degrees.
    4. Erase everything outside the outer circle to pure white (for clean alpha removal).
    """
    im = Image.open(src).convert("RGB")
    w, h = im.size  # 1254 x 1254

    # In 22.29.19.jpeg, inner 2nd blue ring spans x: 22..1229 (rx=598), y: 19..1173 (ry=572)
    # Stretch vertically slightly (1207 / 1154 = 1.0459) so all rings are 100% circular
    new_h = int(round(h * (1207.0 / 1154.0)))
    im = im.resize((w, new_h), Image.Resampling.LANCZOS)

    # Pad all around by 60px white so outer ring has generous margin
    pad = 60
    cw, ch = w + 2 * pad, new_h + 2 * pad
    canvas = Image.new("RGB", (cw, ch), (255, 255, 255))
    canvas.paste(im, (pad, pad))

    # Measure exact center of 2nd blue ring on padded canvas
    arr = np.array(canvas)
    blue = (arr[:, :, 2].astype(int) - arr[:, :, 0].astype(int)) > 60
    # Sample blue color from the 2nd ring
    blue_pixels = arr[blue]
    ring_blue = tuple(int(v) for v in np.median(blue_pixels, axis=0))

    cx = pad + 625.5
    cy = pad + 595.5 * (1207.0 / 1154.0)
    # 2nd blue ring outer edge is at r ~ 601.5; white gap ~ 11px; outer ring ~ 18px (r = 614.0 .. 632.0)
    r_clear_start = 602.5
    r_outer_in = 614.0
    r_outer_out = 632.0

    yy, xx = np.ogrid[:ch, :cw]
    dist = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)

    # Clear everything outside r_clear_start to pure white (removes clipped outer ring fragments)
    arr[dist >= r_clear_start] = [255, 255, 255]
    # Draw clean anti-aliased 360-degree outer blue ring
    canvas = Image.fromarray(arr, mode="RGB")
    # Oversample 4x for crisp anti-aliased ring
    s = 4
    ring_layer = Image.new("RGBA", (cw * s, ch * s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ring_layer)
    cx_s, cy_s = cx * s, cy * s
    r_out_s, r_in_s = r_outer_out * s, r_outer_in * s
    draw.ellipse([cx_s - r_out_s, cy_s - r_out_s, cx_s + r_out_s, cy_s + r_out_s], fill=ring_blue + (255,))
    draw.ellipse([cx_s - r_in_s, cy_s - r_in_s, cx_s + r_in_s, cy_s + r_in_s], fill=(0, 0, 0, 0))
    ring_layer = ring_layer.resize((cw, ch), Image.Resampling.LANCZOS)

    canvas_rgba = canvas.convert("RGBA")
    canvas_rgba = Image.alpha_composite(canvas_rgba, ring_layer)

    # Crop symmetrically around (cx, cy) with 28px margin outside r_outer_out
    half = int(round(r_outer_out + 28))
    x0, y0 = int(round(cx)) - half, int(round(cy)) - half
    cropped = canvas_rgba.crop((x0, y0, x0 + 2 * half, y0 + 2 * half)).convert("RGB")
    cropped.save(dst, format="PNG")


def upscale_clean(src: Path, dst: Path, size: int) -> None:
    subprocess.run(
        [
            "magick",
            str(src),
            "-filter", "Lanczos",
            "-resize", f"{size}x{size}!",
            "-unsharp", "0x1.2+0.8+0.02",
            str(dst),
        ],
        check=True,
    )


def remove_bg_front(img_path: Path, out_path: Path, white_thresh: int = 232, chroma_max: int = 24) -> None:
    """Flood-fill exterior white background for the round front crest."""
    im = Image.open(img_path).convert("RGBA")
    arr = np.array(im, dtype=np.uint8)
    h, w, _ = arr.shape
    rgb = arr[:, :, :3].astype(np.int16)

    min_c = rgb.min(axis=2)
    max_c = rgb.max(axis=2)
    is_bg = (min_c >= white_thresh) & ((max_c - min_c) <= chroma_max)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_bg[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg[y, x] and not visited[y, x]:
                visited[y, x] = True
                q.append((y, x))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and is_bg[ny, nx] and not visited[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    alpha = np.where(visited, 0, 255).astype(np.uint8)
    blurred = Image.fromarray(alpha, mode="L").filter(ImageFilter.GaussianBlur(radius=0.8))
    b_arr = np.array(blurred, dtype=np.uint8)
    final_alpha = np.where(visited, np.minimum(b_arr, 110), 255).astype(np.uint8)
    final_alpha = np.where(final_alpha < 12, 0, final_alpha).astype(np.uint8)

    arr[:, :, 3] = final_alpha
    Image.fromarray(arr, mode="RGBA").save(out_path, format="PNG", dpi=(300, 300), optimize=True)


def remove_bg_back(img_path: Path, out_path: Path, white_thresh: int = 230, chroma_max: int = 28) -> None:
    """
    For the back design:
    1. Flood-fill exterior white background from borders.
    2. Also remove enclosed white pockets between letters (which do NOT touch red letter fills),
       while protecting:
       - Center crest circle
       - 6 flanking stars' white outlines
       - Bottom date banner (14 / 11 / 2026 + 2 white stars)
    """
    im = Image.open(img_path).convert("RGBA")
    arr = np.array(im, dtype=np.uint8)
    h, w, _ = arr.shape
    rgb = arr[:, :, :3].astype(np.int16)

    min_c = rgb.min(axis=2)
    max_c = rgb.max(axis=2)
    is_bg = (min_c >= white_thresh) & ((max_c - min_c) <= chroma_max)

    # Red letter fills
    red = (rgb[:, :, 0] > 180) & (rgb[:, :, 1] < 75) & (rgb[:, :, 2] < 75)
    red_dil = red.copy()
    step = max(2, int(round(w / 600)))
    for dy in range(-step, step + 1):
        for dx in range(-step, step + 1):
            red_dil |= np.roll(np.roll(red, dy, axis=0), dx, axis=1)

    # Protected zones mask (crest center, 6 stars, bottom date banner)
    yy, xx = np.ogrid[:h, :w]
    crest_cx, crest_cy = 0.50 * w, 0.465 * h
    protected = ((xx - crest_cx) ** 2 + (yy - crest_cy) ** 2) <= (0.21 * w) ** 2
    # Bottom date banner
    protected |= (yy >= 0.87 * h)
    # 6 flanking stars (x around 0.175w / 0.825w, y around 0.38w, 0.47w, 0.56w)
    star_centers = [
        (0.175 * w, 0.378 * h), (0.175 * w, 0.472 * h), (0.175 * w, 0.565 * h),
        (0.825 * w, 0.378 * h), (0.825 * w, 0.472 * h), (0.825 * w, 0.565 * h),
    ]
    for sx, sy in star_centers:
        protected |= ((xx - sx) ** 2 + (yy - sy) ** 2) <= (0.065 * w) ** 2

    # 1. Exterior BFS
    bg_mask = np.zeros((h, w), dtype=bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if is_bg[y, x] and not bg_mask[y, x]:
                bg_mask[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if is_bg[y, x] and not bg_mask[y, x]:
                bg_mask[y, x] = True
                q.append((y, x))

    while q:
        cy, cx = q.popleft()
        for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
            if 0 <= ny < h and 0 <= nx < w and is_bg[ny, nx] and not bg_mask[ny, nx]:
                bg_mask[ny, nx] = True
                q.append((ny, nx))

    # 2. Scan remaining non-protected white components; if they don't touch red, they are trapped background gaps
    visited = bg_mask.copy()
    for y in range(h):
        for x in range(w):
            if is_bg[y, x] and not visited[y, x] and not protected[y, x]:
                cq = deque([(y, x)])
                visited[y, x] = True
                comp = []
                touches_red = False
                touches_prot = False
                while cq:
                    cy, cx = cq.popleft()
                    comp.append((cy, cx))
                    if red_dil[cy, cx]:
                        touches_red = True
                    if protected[cy, cx]:
                        touches_prot = True
                    for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                        if 0 <= ny < h and 0 <= nx < w and is_bg[ny, nx] and not visited[ny, nx]:
                            visited[ny, nx] = True
                            cq.append((ny, nx))
                if not touches_red and not touches_prot:
                    for py, px in comp:
                        bg_mask[py, px] = True

    alpha = np.where(bg_mask, 0, 255).astype(np.uint8)
    blurred = Image.fromarray(alpha, mode="L").filter(ImageFilter.GaussianBlur(radius=0.8))
    b_arr = np.array(blurred, dtype=np.uint8)
    final_alpha = np.where(bg_mask, np.minimum(b_arr, 110), 255).astype(np.uint8)
    final_alpha = np.where(final_alpha < 12, 0, final_alpha).astype(np.uint8)

    arr[:, :, 3] = final_alpha
    Image.fromarray(arr, mode="RGBA").save(out_path, format="PNG", dpi=(300, 300), optimize=True)


def make_dark_preview(png_path: Path, preview_path: Path) -> None:
    im = Image.open(png_path).convert("RGBA")
    bg = Image.new("RGBA", im.size, (32, 34, 40, 255))
    comp = Image.alpha_composite(bg, im).convert("RGB")
    comp.thumbnail((1000, 1000), Image.Resampling.LANCZOS)
    comp.save(preview_path, format="PNG")


def verify_png(png_path: Path) -> None:
    im = Image.open(png_path)
    print(f"{png_path.name}: size={im.size}, mode={im.mode}, dpi={im.info.get('dpi')}, corner_alpha={im.getpixel((0, 0))[3]}")


def main() -> None:
    round_front = TMP_DIR / "front_round_fixed.png"
    prepare_round_front(SRC_FRONT, round_front)

    for px, name, prev in [
        (1417, "frente-escudo-12x12cm-300dpi.png", TMP_DIR / "preview-frente.png"),
        (2362, "frente-mediano-20x20cm-300dpi.png", None),
    ]:
        up = TMP_DIR / f"up_{px}_front.png"
        upscale_clean(round_front, up, px)
        out_p = OUT_DIR / name
        remove_bg_front(up, out_p)
        verify_png(out_p)
        if prev is not None:
            make_dark_preview(out_p, prev)

    up_back = TMP_DIR / "up_3543_back.png"
    upscale_clean(SRC_BACK, up_back, 3543)
    out_back = OUT_DIR / "espalda-campeon-30x30cm-300dpi.png"
    remove_bg_back(up_back, out_back)
    verify_png(out_back)
    make_dark_preview(out_back, TMP_DIR / "preview-espalda.png")


if __name__ == "__main__":
    main()
