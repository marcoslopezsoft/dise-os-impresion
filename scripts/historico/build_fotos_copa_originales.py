#!/usr/bin/env python3
"""
Prepara las 4 fotos ORIGINALES de la clienta en diseño_individuales/fotos_copa/
hacia PNG RGBA 300 DPI de 5.5 x 6.8 cm (650 x 803 px) con esquinas redondeadas suaves (r = 4.0 mm)
para estampado DTF UV en copas (sin IA ni modificación de los JPEG originales).

Salidas en diseño_individuales/fotos_copa/png-original-300dpi/:
  - foto-orig-01-nene-mama-5.5x6.8cm-300dpi.png
  - foto-orig-02-chico-argentina-5.5x6.8cm-300dpi.png
  - foto-orig-03-nena-remera-rosa-5.5x6.8cm-300dpi.png
  - foto-orig-04-familia-sol-5.5x6.8cm-300dpi.png
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
FOTOS_DIR = ROOT / "diseño_individuales" / "fotos_copa"
OUT_DIR = FOTOS_DIR / "png-original-300dpi"
SCRATCH_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/b4fc2b83-4ff2-4a07-9831-ee5ab1850a53/scratch")

DPI = 300
TARGET_W_CM = 5.5
TARGET_H_CM = 6.8
TARGET_W_PX = round(TARGET_W_CM * 10.0 * DPI / 25.4)  # 650 px
TARGET_H_PX = round(TARGET_H_CM * 10.0 * DPI / 25.4)  # 803 px
RADIUS_PX = round(4.0 * DPI / 25.4)  # 4.0 mm = 47 px

JOBS = [
    # (archivo_origen, archivo_salida, y_bias, enhance_solar)
    ("WhatsApp Image 2026-11-30 at 16.51.528.jpeg", "foto-orig-01-nene-mama-5.5x6.8cm-300dpi.png", 0.50, False),
    ("WhatsApp Image 2026-11-30 at 16.51.57.jpeg", "foto-orig-02-chico-argentina-5.5x6.8cm-300dpi.png", 0.12, False),
    ("WhatsApp Image 2026-11-30 at 16.51.58.jpeg", "foto-orig-03-nena-remera-rosa-5.5x6.8cm-300dpi.png", 0.04, False),
    ("WhatsApp Image 2026-11-30 at 16.51.582.jpeg", "foto-orig-04-familia-sol-5.5x6.8cm-300dpi.png", 0.72, True),
]


def crop_proportional_with_bias(im: Image.Image, target_w: int, target_h: int, y_bias: float) -> Image.Image:
    """Recorte proporcional sin deformar para llenar exactamente (target_w, target_h)."""
    src_w, src_h = im.size
    target_ratio = target_w / target_h
    src_ratio = src_w / src_h

    if src_ratio > target_ratio:
        # Sobran los costados -> recortar ancho centrado
        crop_h = src_h
        crop_w = round(src_h * target_ratio)
        x0 = (src_w - crop_w) // 2
        y0 = 0
    else:
        # Sobra vertical -> recortar alto según y_bias (0=arriba, 0.5=centro, 1=abajo)
        crop_w = src_w
        crop_h = round(src_w / target_ratio)
        x0 = 0
        max_y0 = max(0, src_h - crop_h)
        y0 = round(max_y0 * y_bias)

    cropped = im.crop((x0, y0, x0 + crop_w, y0 + crop_h))
    return cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)


def apply_rounded_alpha(im: Image.Image, radius: int) -> Image.Image:
    """Aplica máscara de esquinas redondeadas antialiasadas (4x supersampling) en canal alfa RGBA."""
    w, h = im.size
    mask_hi = Image.new("L", (w * 4, h * 4), 0)
    draw = ImageDraw.Draw(mask_hi)
    draw.rounded_rectangle((0, 0, w * 4 - 1, h * 4 - 1), radius=radius * 4, fill=255)
    mask = mask_hi.resize((w, h), Image.Resampling.LANCZOS)
    rgba = im.convert("RGBA")
    rgba.putalpha(mask)
    return rgba


def process_one(src_name: str, out_name: str, y_bias: float, enhance_solar: bool) -> Path:
    src_p = FOTOS_DIR / src_name
    assert src_p.exists(), f"No existe {src_p}"
    im = ImageOps.exif_transpose(Image.open(src_p)).convert("RGB")

    framed = crop_proportional_with_bias(im, TARGET_W_PX, TARGET_H_PX, y_bias=y_bias)
    if enhance_solar:
        # Suave recuperación de contraste y saturación por bruma solar sin perder naturalidad
        framed = ImageEnhance.Contrast(framed).enhance(1.12)
        framed = ImageEnhance.Color(framed).enhance(1.08)

    # Realce suave de nitidez tras el reescalado
    framed = framed.filter(ImageFilter.UnsharpMask(radius=1.1, percent=65, threshold=2))
    final_im = apply_rounded_alpha(framed, RADIUS_PX)

    out_p = OUT_DIR / out_name
    final_im.save(out_p, dpi=(DPI, DPI))
    w_cm = final_im.width * 25.4 / DPI / 10.0
    h_cm = final_im.height * 25.4 / DPI / 10.0
    print(f"OK {out_p.name}: {final_im.size} {final_im.mode} ({w_cm:.2f} x {h_cm:.2f} cm @ 300 DPI)")
    return out_p


def make_preview(paths: list[Path]) -> None:
    ims = [Image.open(p).convert("RGBA") for p in paths]
    pad = 36
    w = sum(im.width for im in ims) + pad * (len(ims) + 1)
    h = max(im.height for im in ims) + pad * 2
    bg = Image.new("RGB", (w, h), (45, 50, 58))
    x = pad
    for im in ims:
        bg.paste(im, (x, pad), im)
        x += im.width + pad
    bg.thumbnail((1600, 900))
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)
    out = SCRATCH_DIR / "preview_fotos_originales_4.png"
    bg.save(out)
    print("Saved preview:", out)


if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_DIR.glob("*.png"):
        old.unlink()

    outs = [process_one(src, dst, yb, enh) for src, dst, yb, enh in JOBS]
    make_preview(outs)
