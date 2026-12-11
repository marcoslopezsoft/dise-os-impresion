#!/usr/bin/env python3
"""
Genera todas las piezas individuales del pedido DTF Textil Miriam Alvarez (2026-12-08)
en carpeta aislada `diseño_individuales/pedido-2026-12-08/`:
  - SVG vectoriales puros en `mm` (0 <text>, 0 <image>)
  - PNG RGBA transparentes a 300 DPI exactos en medidas reales:
    1) Manga X PARTY CLUB (max 8.0 x 8.0 cm)
    2) Nombres para body Federico y Morena (5.0 cm ancho, blanco y negro)
    3) Kit Vialidad Nacional / New Holland modificado:
       - Pecho Vialidad Nacional (max 8.0 x 8.0 cm)
       - Manga Bandera Argentina (7.0 x 4.4 cm)
       - Header Espalda Vialidad Nacional (max 12.0 x 9.0 cm)
       - Espalda Retroexcavadora + NEW HOLLAND reducido (SIN B95B, max 25.0 x 25.0 cm)
    4) Bodies navideños / Año Nuevo en 13 cm, 15 cm y 18 cm:
       - Mi primera Navidad (osito rojo, corregido corazón fuera del gorro)
       - Mi primer Año Nuevo (osito blanco)
"""

import math
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
sys.path.insert(0, str(ROOT / "scripts"))
import hd_matte  # noqa: E402
from build_vialidad_b95b_dtf import (  # noqa: E402
    black_to_dtf_halftone,
    build_vialidad_logo_svg,
    crop_to_alpha,
)
from build_dtf_textil_57x50 import (  # noqa: E402
    heart_path,
    remove_body_bg_hd,
    resize_max_side,
    resize_matted_max_side,
    snowflake_group,
    star_points,
)

PEDIDO_DIR = ROOT / "diseño_individuales" / "pedido-2026-12-08"
REF_DIR = PEDIDO_DIR / "referencias"
SVG_DIR = PEDIDO_DIR / "svg"
PNG_DIR = PEDIDO_DIR / "png-300dpi"
BODIES_MASTERS_DIR = ROOT / "diseño_individuales" / "bodies-navidad-simon-dante" / "masters-hd"
VIALIDAD_B95B_HD = ROOT / "diseño_individuales" / "vialidad-nacional-b95b" / "assets" / "b95b_hd.png"
SCRATCH_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/edb4c3c3-8670-4027-aa40-bacd4324b856/scratch/previews")

INKSCAPE = shutil.which("inkscape") or "/usr/bin/inkscape"
POTRACE = shutil.which("potrace") or "/usr/bin/potrace"
DPI = 300
PX_PER_CM = DPI / 2.54
PX_PER_MM = DPI / 25.4


def cm_to_px(cm: float) -> int:
    return int(round(cm * PX_PER_CM))


def mm_to_px(mm: float) -> int:
    return int(round(mm * PX_PER_MM))


def finalize_pure_svg_and_png(
    raw_svg: str,
    svg_out: Path,
    png_out: Path,
    max_w_mm: float | None = None,
    max_h_mm: float | None = None,
    exact_w_mm: float | None = None,
    exact_h_mm: float | None = None,
) -> tuple[float, float]:
    """
    Convierte un SVG con <text>/<textPath> a SVG vectorial puro (0 <text>, 0 <image>),
    ajusta el viewBox al bounding box real con `inkscape --query-all`, escala en `mm`
    y exporta PNG RGBA a 300 DPI.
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
            vb_w, vb_h = 200.0, 200.0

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

        pad = max(0.25, min(bw, bh) * 0.004)
        nx, ny, nw, nh = bx - pad, by - pad, bw + 2 * pad, bh + 2 * pad
        aspect = nw / max(nh, 1e-6)

        if exact_w_mm is not None and exact_h_mm is not None:
            target_w_mm = exact_w_mm
            target_h_mm = exact_h_mm
        elif exact_w_mm is not None:
            target_w_mm = exact_w_mm
            target_h_mm = exact_w_mm / aspect
        elif exact_h_mm is not None:
            target_h_mm = exact_h_mm
            target_w_mm = exact_h_mm * aspect
        elif max_w_mm is not None and max_h_mm is not None:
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


def render_svg_to_png_exact(svg_path: Path, png_out: Path, width_px: int) -> Image.Image:
    subprocess.run(
        [
            INKSCAPE,
            str(svg_path),
            "--export-type=png",
            f"--export-width={width_px}",
            f"--export-filename={png_out}",
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    im = Image.open(png_out).convert("RGBA")
    arr = np.asarray(im, dtype=np.uint8).copy()
    arr[arr[:, :, 3] == 0, :3] = 0
    out_im = Image.fromarray(arr, mode="RGBA")
    out_im.save(png_out, dpi=(DPI, DPI))
    return out_im


def trace_neutral_black_crop(
    src_img: Image.Image,
    crop_box: tuple[int, int, int, int],
    alphamax: float,
    opttolerance: float,
    fill_color: str = "#FFFFFF",
) -> tuple[str, float, float]:
    """
    Extrae píxeles oscuros neutros (excluyendo triángulos rojos laterales), escala 6x Lanczos,
    umbraliza y traza con `potrace`. Devuelve (inner_svg_g_xml, width_units, height_units).
    """
    crop = src_img.crop(crop_box).convert("RGB")
    arr = np.asarray(crop, dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    sat = arr.max(axis=2) - arr.min(axis=2)

    # Máscara suave en escala de grises: blanco=255 (fondo), negro=0 (tinta negra neutra)
    # Solo píxeles oscuros y neutros (sin rojo)
    is_dark_neutral = (lum < 155.0) & (sat < 42.0)
    gray = np.where(is_dark_neutral, np.clip(lum, 0, 255), 255.0).astype(np.uint8)
    gray_im = Image.fromarray(gray, mode="L")
    up = gray_im.resize((gray_im.width * 6, gray_im.height * 6), Image.Resampling.LANCZOS)
    bw = up.point(lambda v: 0 if v < 140 else 255, mode="1")

    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        pbm_p = td_p / "shape.pbm"
        svg_p = td_p / "shape.svg"
        bw.save(pbm_p)
        subprocess.run(
            [
                POTRACE,
                str(pbm_p),
                "-s",
                "--alphamax",
                f"{alphamax}",
                "--opttolerance",
                f"{opttolerance}",
                "-o",
                str(svg_p),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        tree = ET.parse(svg_p)
        root = tree.getroot()
        vb = root.attrib.get("viewBox", "0 0 100 100").replace(",", " ").split()
        vw, vh = float(vb[2]), float(vb[3])

        # Limpiar namespaces y cambiar fill al color deseado
        ns = "{http://www.w3.org/2000/svg}"
        groups = []
        for elem in root:
            tag = elem.tag.replace(ns, "")
            if tag == "g":
                elem.attrib["fill"] = fill_color
                elem.attrib.pop("stroke", None)
                xml_str = ET.tostring(elem, encoding="unicode")
                xml_str = xml_str.replace("ns0:", "").replace(":ns0", "")
                xml_str = xml_str.replace(' xmlns="http://www.w3.org/2000/svg"', "")
                groups.append(xml_str)
        return "\n".join(groups), vw, vh


def build_x_party_club_manga() -> None:
    print("[1/4] Generando Manga X PARTY CLUB (max 8.0 x 8.0 cm)...")
    ref_im = Image.open(REF_DIR / "IMG-20261208-WA0002.jpg").convert("RGB")

    # Trazar X glitch y PARTY desde la barra inferior plana de alta calidad
    x_xml, x_w, x_h = trace_neutral_black_crop(
        ref_im, (420, 884, 568, 992), alphamax=0.85, opttolerance=0.20, fill_color="#FFFFFF"
    )
    p_xml, p_w, p_h = trace_neutral_black_crop(
        ref_im, (624, 876, 897, 977), alphamax=1.00, opttolerance=0.25, fill_color="#FFFFFF"
    )

    # Composición vertical fiel al círculo zoom superior de la manga (viewBox 180 x 195)
    # 1) X arriba centrada en x=90, ancho ~82
    x_target_w = 82.0
    x_scale = x_target_w / x_w
    x_target_h = x_h * x_scale
    x_tx = 90.0 - x_target_w / 2.0
    x_ty = 12.0

    # 2) PARTY debajo de la X, ancho ~138, ligeramente inclinado -4 deg como en la manga
    p_target_w = 138.0
    p_scale = p_target_w / p_w
    p_target_h = p_h * p_scale
    p_cx, p_cy = 90.0, 96.0

    raw_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="80mm" height="80mm" viewBox="0 0 180 195">
  <g id="x-glitch" transform="translate({x_tx:.3f},{x_ty:.3f}) scale({x_scale:.5f})">
    {x_xml}
  </g>
  <g id="party-brush" transform="translate({p_cx:.2f},{p_cy:.2f}) rotate(-4.5) translate({-p_target_w/2:.3f},{-p_target_h/2:.3f}) scale({p_scale:.5f})">
    {p_xml}
  </g>
  <g id="club-texto">
    <text x="90" y="138" text-anchor="middle" font-family="Oswald" font-weight="700"
          font-size="25.5" letter-spacing="4.2" fill="#FFFFFF"
          transform="rotate(-3.2 90 138) skewX(-6)">CLUB</text>
  </g>
  <g id="swoosh-rojo">
    <path d="M 34.0,164.5
             C 66.0,147.0 112.0,142.5 147.0,148.5
             C 113.0,148.0 69.0,153.5 36.5,168.0 Z"
          fill="#E21A22"/>
  </g>
</svg>"""
    svg_out = SVG_DIR / "manga-x-party-club.svg"
    png_out = PNG_DIR / "manga-x-party-club-8cm-300dpi.png"
    w_cm, h_cm = finalize_pure_svg_and_png(
        raw_svg, svg_out, png_out, max_w_mm=80.0, max_h_mm=80.0
    )
    print(f"  -> {png_out.name}: {w_cm:.2f} x {h_cm:.2f} cm")


def build_body_names() -> None:
    print("[2/4] Generando nombres body Federico y Morena (5.0 cm ancho, blanco y negro)...")
    for display_name, slug in (("Federico", "federico"), ("Morena", "morena")):
        for color_name, color_hex in (("blanco", "#FFFFFF"), ("negro", "#0A0A0A")):
            raw_svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="180mm" height="90mm" viewBox="0 0 180 90">
  <text x="90" y="56" text-anchor="middle" font-family="Pacifico" font-size="26" fill="{color_hex}">{display_name}</text>
</svg>"""
            svg_p = SVG_DIR / f"body-nombre-{slug}-{color_name}.svg"
            png_p = PNG_DIR / f"body-nombre-{slug}-{color_name}-5cm-300dpi.png"
            w_cm, h_cm = finalize_pure_svg_and_png(raw_svg, svg_p, png_p, exact_w_mm=50.0)
            print(f"  -> {png_p.name}: {w_cm:.2f} x {h_cm:.2f} cm")


def build_newholland_footer_reduced_svg() -> str:
    """
    Footer vectorial de espalda modificado para 2026-12-08:
    - Cartel amarillo redondeado e inclinado con emblema + NEW HOLLAND REDUCIDO en tamaño (~14.2 cm sobre 25 cm)
    - SIN B95B ni destellos laterales de B95B
    - Arco celeste + barrido curvo de huellas de neumático gris metalizado debajo
    """
    tread_paths = []
    n_cols = 13
    for row_idx, (r_off, h_block) in enumerate([(0.0, 4.8), (6.9, 4.6), (13.4, 4.2)]):
        for col in range(n_cols):
            t0 = col / n_cols
            t1 = (col + 0.72) / n_cols

            def bez(t: float) -> tuple[float, float]:
                x = (1 - t) ** 2 * 40.0 + 2 * (1 - t) * t * 172.0 + t ** 2 * 246.0
                y = (1 - t) ** 2 * 80.0 + 2 * (1 - t) * t * 78.0 + t ** 2 * 26.0
                return x, y

            def tangent(t: float) -> tuple[float, float]:
                dx = 2 * (1 - t) * (172.0 - 40.0) + 2 * t * (246.0 - 172.0)
                dy = 2 * (1 - t) * (78.0 - 80.0) + 2 * t * (26.0 - 78.0)
                ln = math.hypot(dx, dy) or 1.0
                return dx / ln, dy / ln

            tx0, ty0 = tangent(t0)
            tx1, ty1 = tangent(t1)
            nx0, ny0 = -ty0, tx0
            nx1, ny1 = -ty1, tx1

            stagger = 0.018 * row_idx
            x0, y0 = bez(min(0.99, t0 + stagger))
            x1, y1 = bez(min(1.0, t1 + stagger))

            p1 = (x0 + nx0 * r_off, y0 + ny0 * r_off)
            p2 = (x1 + nx1 * r_off, y1 + ny1 * r_off)
            p3 = (x1 + nx1 * (r_off + h_block), y1 + ny1 * (r_off + h_block))
            p4 = (x0 + nx0 * (r_off + h_block), y0 + ny0 * (r_off + h_block))

            shade = int(72 + 130 * (t0 ** 0.75))
            if t0 < 0.08:
                continue
            hex_c = f"#{shade:02X}{shade + 4:02X}{min(255, shade + 10):02X}"
            pts = f"{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} {p3[0]:.1f},{p3[1]:.1f} {p4[0]:.1f},{p4[1]:.1f}"
            tread_paths.append(f'    <polygon points="{pts}" fill="{hex_c}"/>')

    treads_svg = "\n".join(tread_paths)

    # ViewBox 260 x 106. Banner NEW HOLLAND reducido (width ~148 de 260 -> ~57%, centrado en x=130)
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="230.00mm" height="94.00mm" viewBox="0 0 260 106">
  <g id="banner-new-holland-reducido" transform="translate(130, 21) scale(0.70) translate(-130, -26)">
    <g transform="translate(130, 26) skewX(-11)">
      <rect x="-102" y="-20" width="204" height="40" rx="9" ry="9" fill="#FFC400"/>
    </g>
    <g transform="translate(53, 26)">
      <path d="M 0,-13.5 C -8.5,-13.5 -13,-6.5 -11.5,2.5 C -10.5,8.5 -5,12.5 0,13.5 C 5,12.5 10.5,8.5 11.5,2.5 C 13,-6.5 8.5,-13.5 0,-13.5 Z" fill="#111111"/>
      <path d="M 0,-13.5 L 0,13.5 M 0,-4.5 L -8.5,-9.5 M 0,1.5 L -9.5,-3.5 M 0,7.5 L -8.2,2.5 M 0,-4.5 L 8.5,-9.5 M 0,1.5 L 9.5,-3.5 M 0,7.5 L 8.2,2.5" stroke="#FFC400" stroke-width="2.1" stroke-linecap="round" fill="none"/>
    </g>
    <text x="143" y="34" text-anchor="middle" fill="#111111" font-family="Poppins" font-weight="900" font-style="italic" font-size="21.5" letter-spacing="0.3">NEW HOLLAND</text>
  </g>

  <g id="arco-y-huellas">
    <path d="M 36,77 C 118,65 196,49 248,14 C 204,57 124,73 36,79 Z" fill="#29B6F6"/>
{treads_svg}
  </g>
</svg>"""


def build_vialidad_kit() -> None:
    print("[3/4] Generando Kit Vialidad Nacional / New Holland modificado...")

    # 1) Pecho Vialidad Nacional (max 8.0 x 8.0 cm)
    pecho_svg = SVG_DIR / "pecho-vialidad-nacional-8cm.svg"
    pecho_png = PNG_DIR / "pecho-vialidad-nacional-8cm-300dpi.png"
    pw_cm, ph_cm = finalize_pure_svg_and_png(
        build_vialidad_logo_svg(width_mm=80.0), pecho_svg, pecho_png, max_w_mm=80.0, max_h_mm=80.0
    )
    print(f"  -> {pecho_png.name}: {pw_cm:.2f} x {ph_cm:.2f} cm")

    # 2) Manga Bandera Argentina (7.0 x 4.4 cm)
    bandera_svg = SVG_DIR / "manga-bandera-argentina.svg"
    shutil.copy2(ROOT / "src" / "hcf-bandera-manga.svg", bandera_svg)
    bandera_png = PNG_DIR / "manga-bandera-argentina-7cm-300dpi.png"
    im_b = render_svg_to_png_exact(bandera_svg, bandera_png, cm_to_px(7.0))
    print(f"  -> {bandera_png.name}: {im_b.width/PX_PER_CM:.2f} x {im_b.height/PX_PER_CM:.2f} cm")

    # 3) Header Espalda Vialidad Nacional (max 12.0 x 9.0 cm -> ~9.42 x 9.00 cm)
    hdr_svg = SVG_DIR / "espalda-header-vialidad-nacional-12x9.svg"
    hdr_png = PNG_DIR / "espalda-header-vialidad-nacional-12x9cm-300dpi.png"
    hw_cm, hh_cm = finalize_pure_svg_and_png(
        build_vialidad_logo_svg(width_mm=120.0), hdr_svg, hdr_png, max_w_mm=120.0, max_h_mm=90.0
    )
    print(f"  -> {hdr_png.name}: {hw_cm:.2f} x {hh_cm:.2f} cm")

    # 4) Footer reducido (sin B95B) + Retroexcavadora halftone en max 25.0 x 25.0 cm
    ftr_svg = SVG_DIR / "espalda-footer-newholland-reducido.svg"
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        ftr_tmp_png = td_p / "ftr_tmp.png"
        # Render footer con ancho ~22.5 cm (la píldora amarilla queda en ~13.8 cm)
        finalize_pure_svg_and_png(
            build_newholland_footer_reduced_svg(), ftr_svg, ftr_tmp_png, exact_w_mm=225.0
        )
        im_ftr = crop_to_alpha(Image.open(ftr_tmp_png).convert("RGBA"), pad=2)

    esp_w = cm_to_px(25.0)  # 2953 px
    im_raw = Image.open(VIALIDAD_B95B_HD).convert("RGB")
    test_mid = crop_to_alpha(
        black_to_dtf_halftone(
            im_raw.resize((1200, int(1200 * im_raw.height / im_raw.width)), Image.Resampling.LANCZOS)
        ),
        pad=6,
    )
    raw_up_w = int(round(esp_w * (im_raw.width / (test_mid.width * (im_raw.width / 1200.0)))))
    raw_up_w = min(int(esp_w * 1.15), max(esp_w, raw_up_w))
    raw_up_h = int(round(raw_up_w * (im_raw.height / im_raw.width)))
    im_mid = crop_to_alpha(
        black_to_dtf_halftone(
            im_raw.resize((raw_up_w, raw_up_h), Image.Resampling.LANCZOS),
            low_l=16.0,
            high_l=68.0,
            cell_px=7.5,
        ),
        pad=6,
    )
    if im_mid.width > esp_w:
        s_fit = esp_w / im_mid.width
        im_mid = crop_to_alpha(
            black_to_dtf_halftone(
                im_raw.resize((int(raw_up_w * s_fit), int(raw_up_h * s_fit)), Image.Resampling.LANCZOS),
                low_l=16.0,
                high_l=68.0,
                cell_px=7.5,
            ),
            pad=4,
        )

    overlap_bot = cm_to_px(0.45)
    canvas_w = max(im_mid.width, im_ftr.width)
    canvas_h = im_mid.height - overlap_bot + im_ftr.height
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    canvas.alpha_composite(im_mid, ((canvas_w - im_mid.width) // 2, 0))
    canvas.alpha_composite(im_ftr, ((canvas_w - im_ftr.width) // 2, im_mid.height - overlap_bot))
    bb = canvas.getbbox()
    if bb:
        canvas = canvas.crop(bb)

    # Asegurar estrictamente <= 25.0 x 25.0 cm
    max_px = cm_to_px(25.0)
    if max(canvas.width, canvas.height) > max_px:
        sc = max_px / max(canvas.width, canvas.height)
        canvas = canvas.resize(
            (int(round(canvas.width * sc)), int(round(canvas.height * sc))),
            Image.Resampling.LANCZOS,
        )

    arr = np.asarray(canvas, dtype=np.uint8).copy()
    arr[arr[:, :, 3] == 0, :3] = 0
    out_esp = Image.fromarray(arr, mode="RGBA")
    esp_png = PNG_DIR / "espalda-vialidad-newholland-sin-b95b-25cm-300dpi.png"
    out_esp.save(esp_png, dpi=(DPI, DPI))
    print(f"  -> {esp_png.name}: {out_esp.width}x{out_esp.height} px ({out_esp.width/PX_PER_CM:.2f} x {out_esp.height/PX_PER_CM:.2f} cm)")


def build_body_navidad_fixed(target_max_mm: float = 180.0) -> Image.Image:
    """
    Reconstruye 'Mi primera Navidad' (osito rojo) moviendo el corazón dorado
    que antes pisaba la punta del gorro rojo hacia una posición limpia fuera del gorro.
    """
    art_matted = remove_body_bg_hd(
        BODIES_MASTERS_DIR / "body-nuevo-02-osito-navidad-rojo-arte-hd.png",
        "osito_rojo",
        scale_up=3,
    )

    w_mm, h_mm = 140.0, 140.0
    raw_typo = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{w_mm:.2f}mm" height="{h_mm:.2f}mm" viewBox="0 0 {w_mm:.2f} {h_mm:.2f}">
  <defs>
    <linearGradient id="goldNav" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#D69E24"/>
      <stop offset="35%" stop-color="#FFF0A8"/>
      <stop offset="65%" stop-color="#E5B63E"/>
      <stop offset="100%" stop-color="#B87E0F"/>
    </linearGradient>
  </defs>
  <g id="adornos-blancos">
    {snowflake_group(22.0, 26.0, 4.2, 0.70, "#FFFFFF")}
    {snowflake_group(34.0, 12.0, 3.2, 0.55, "#FFFFFF")}
    {snowflake_group(112.0, 24.0, 3.8, 0.65, "#FFFFFF")}
    {snowflake_group(22.0, 114.0, 4.5, 0.70, "#FFFFFF")}
    <polygon points="{star_points(11.0, 36.0, 3.2, 1.25, n=4)}" fill="#FFFFFF"/>
    <polygon points="{star_points(119.0, 40.0, 2.6, 1.05, n=5)}" fill="#F6D56E"/>
    <polygon points="{star_points(41.0, 96.0, 2.2, 0.90, n=5)}" fill="#F6D56E"/>
    <path d="{heart_path(39.0, 29.0, 3.4)}" fill="#F6D56E"/>
    <path d="{heart_path(12.5, 102.0, 3.6)}" fill="#FFFFFF"/>
    <path d="{heart_path(52.0, 91.0, 3.2)}" fill="#F6D56E"/>
  </g>
  <g id="texto-body-rojo" text-anchor="middle">
    <text x="33.0" y="45.0" font-family="Signika" font-weight="bold" font-size="11.2" fill="#FFFFFF">Mi</text>
    <text x="29.0" y="57.5" font-family="Signika" font-weight="bold" font-size="10.2" fill="#FFFFFF">primera</text>
    <text x="37.0" y="75.5" font-family="Pacifico" font-size="14.2" fill="url(#goldNav)" stroke="#9C6908" stroke-width="0.45" paint-order="stroke">Navidad</text>
  </g>
</svg>"""
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        raw_p = td_p / "typo_raw.svg"
        svg_p = td_p / "typo.svg"
        png_p = td_p / "typo.png"
        raw_p.write_text(raw_typo, encoding="utf-8")
        subprocess.run(
            [
                INKSCAPE,
                str(raw_p),
                "--export-type=svg",
                "--export-plain-svg",
                "--export-text-to-path",
                f"--export-filename={svg_p}",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        px = mm_to_px(target_max_mm)
        subprocess.run(
            [
                INKSCAPE,
                str(svg_p),
                "--export-type=png",
                f"--export-width={px}",
                f"--export-height={px}",
                f"--export-filename={png_p}",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        typo_im = Image.open(png_p).convert("RGBA")

    canvas = Image.new("RGBA", typo_im.size, (0, 0, 0, 0))
    art_res = resize_matted_max_side(art_matted, target_max_mm * 0.74)
    ax = canvas.width - art_res.width - round(canvas.width * 0.02)
    ay = canvas.height - art_res.height - round(canvas.height * 0.04)
    canvas.paste(art_res, (ax, ay), art_res)
    canvas.paste(typo_im, (0, 0), typo_im)
    bb = canvas.getbbox()
    return canvas.crop(bb) if bb else canvas


def build_bodies_13_15_18() -> None:
    print("[4/4] Generando Bodies 'Mi primera Navidad' y 'Mi primer Año Nuevo' (13, 15, 18 cm)...")
    nav_base = build_body_navidad_fixed(180.0)
    an_matted = remove_body_bg_hd(
        BODIES_MASTERS_DIR / "body-nuevo-03-osito-ano-nuevo-blanco-hd.png",
        "osito_blanco",
        scale_up=3,
    )

    for sz_cm in (13, 15, 18):
        sz_mm = float(sz_cm * 10)
        im_nav = resize_max_side(nav_base, sz_mm)
        arr_n = np.asarray(im_nav, dtype=np.uint8).copy()
        arr_n[arr_n[:, :, 3] == 0, :3] = 0
        im_nav = Image.fromarray(arr_n, mode="RGBA")
        out_nav = PNG_DIR / f"body-mi-primera-navidad-{sz_cm}cm-300dpi.png"
        im_nav.save(out_nav, dpi=(DPI, DPI))
        print(f"  -> {out_nav.name}: {im_nav.width}x{im_nav.height} px ({im_nav.width/PX_PER_CM:.2f} x {im_nav.height/PX_PER_CM:.2f} cm)")

        im_an = resize_matted_max_side(an_matted, sz_mm)
        out_an = PNG_DIR / f"body-mi-primer-ano-nuevo-{sz_cm}cm-300dpi.png"
        im_an.save(out_an, dpi=(DPI, DPI))
        print(f"  -> {out_an.name}: {im_an.width}x{im_an.height} px ({im_an.width/PX_PER_CM:.2f} x {im_an.height/PX_PER_CM:.2f} cm)")


def main() -> None:
    SVG_DIR.mkdir(parents=True, exist_ok=True)
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    SCRATCH_DIR.mkdir(parents=True, exist_ok=True)

    build_x_party_club_manga()
    build_body_names()
    build_vialidad_kit()
    build_bodies_13_15_18()
    print("TODAS LAS PIEZAS 2026-12-08 GENERADAS OK.")


if __name__ == "__main__":
    main()
