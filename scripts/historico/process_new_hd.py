#!/usr/bin/env python3
"""
1. Generates 300 DPI DTF PNGs from the new HD transparent master:
   'La magia Polirubro_ sublimación y regalos.png' (1254x1254 RGBA)
   -> 12x12 cm (pecho), 10x5 cm (gorra), 6x6 cm (gorra)
2. Removes the exterior white background via border flood-fill (preserving the
   white patterned shirt on the bottom-right) from:
   'Gemini_Generated_Image_28lhre28lhre28lh.jpg' (1824x2332)
   -> Full-HD transparent PNG + 6.0 cm cap-size PNG @ 300 DPI.
"""
import os
from collections import deque
import numpy as np
from PIL import Image, ImageFilter

BASE_DIR = "/home/j4ckp0t/Proyectos/diseños-impresion"
OUT_DIR = os.path.join(BASE_DIR, "output")
os.makedirs(OUT_DIR, exist_ok=True)


def process_magia_hd():
    src = os.path.join(BASE_DIR, "La magia Polirubro_ sublimación y regalos.png")
    im = Image.open(src).convert("RGBA")
    bbox = im.getbbox()
    if bbox:
        im = im.crop(bbox)

    # 12x12 cm (1417x1417)
    p12 = im.resize((1417, 1417), Image.Resampling.LANCZOS)
    p12.save(os.path.join(OUT_DIR, "la-magia-pecho-12x12cm-300dpi.png"), dpi=(300, 300))

    # 6x6 cm (709x709)
    p6 = im.resize((709, 709), Image.Resampling.LANCZOS)
    p6.save(os.path.join(OUT_DIR, "la-magia-gorra-6x6cm-300dpi.png"), dpi=(300, 300))

    # 10x5 cm (1181x591) with 5x5 cm centered
    tw, th = round(10.0 / 2.54 * 300), round(5.0 / 2.54 * 300)
    s = min(tw / im.width, th / im.height)
    nw, nh = round(im.width * s), round(im.height * s)
    res = im.resize((nw, nh), Image.Resampling.LANCZOS)
    can = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    can.paste(res, ((tw - nw) // 2, (th - nh) // 2), res)
    can.save(os.path.join(OUT_DIR, "la-magia-gorra-10x5cm-300dpi.png"), dpi=(300, 300))
    print("Updated La Magia HD outputs (12x12, 10x5, 6x6 cm @ 300 DPI).")


def process_photo_bg():
    src = os.path.join(BASE_DIR, "Gemini_Generated_Image_28lhre28lhre28lh.jpg")
    im = Image.open(src).convert("RGBA")
    arr = np.array(im)
    h, w, _ = arr.shape
    r, g, b = arr[:, :, 0].astype(np.int16), arr[:, :, 1].astype(np.int16), arr[:, :, 2].astype(np.int16)

    # White background (flood-fill only from top, left, and upper-right borders
    # so we never touch the white shirt on the bottom-right)
    max_c = np.maximum(np.maximum(r, g), b)
    min_c = np.minimum(np.minimum(r, g), b)
    is_white = (r > 235) & (g > 235) & (b > 235) & ((max_c - min_c) < 18)

    visited = np.zeros((h, w), dtype=bool)
    q = deque()

    # Seed from top edge, left edge (upper 85%), and right edge (upper 55% above shoulder)
    for x in range(w):
        if is_white[0, x] and not visited[0, x]:
            visited[0, x] = True
            q.append((0, x))
    for y in range(int(h * 0.88)):
        if is_white[y, 0] and not visited[y, 0]:
            visited[y, 0] = True
            q.append((y, 0))
    for y in range(int(h * 0.55)):
        if is_white[y, w - 1] and not visited[y, w - 1]:
            visited[y, w - 1] = True
            q.append((y, w - 1))
    # Also seed the enclosed white triangle between the man's neck/ear and the boy's chin
    sy, sx = int(h * 0.73), int(w * 0.48)
    if is_white[sy, sx] and not visited[sy, sx]:
        visited[sy, sx] = True
        q.append((sy, sx))

    while q:
        y, x = q.popleft()
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not visited[ny, nx] and is_white[ny, nx]:
                visited[ny, nx] = True
                q.append((ny, nx))

    # 1px dilation + smooth 1.2px Gaussian feathering to avoid white fringe around hair/cap
    ext_img = Image.fromarray(np.where(visited, 255, 0).astype(np.uint8), mode="L")
    ext_dilated = ext_img.filter(ImageFilter.MaxFilter(3))
    alpha_raw = np.where(np.array(ext_dilated) > 127, 0, 255).astype(np.uint8)
    alpha_smooth = Image.fromarray(alpha_raw, mode="L").filter(ImageFilter.GaussianBlur(radius=1.2))
    arr[:, :, 3] = np.array(alpha_smooth)

    full_rgba = Image.fromarray(arr, mode="RGBA")
    hd_path = os.path.join(OUT_DIR, "foto-chico-senor-sin-fondo-hd.png")
    full_rgba.save(hd_path, dpi=(300, 300))

    # Cap size: 6.0 cm height (709 px @ 300 DPI)
    th = round(6.0 / 2.54 * 300)
    tw = round(th * full_rgba.width / full_rgba.height)
    cap_im = full_rgba.resize((tw, th), Image.Resampling.LANCZOS)
    cap_path = os.path.join(OUT_DIR, "foto-gorra-6cm-300dpi.png")
    cap_im.save(cap_path, dpi=(300, 300))
    print(f"foto-chico-senor-sin-fondo-hd.png: {full_rgba.width}x{full_rgba.height} px")
    print(f"foto-gorra-6cm-300dpi.png: {tw}x{th} px | {tw/300*2.54:.1f} x {th/300*2.54:.1f} cm")


if __name__ == "__main__":
    process_magia_hd()
    process_photo_bg()
