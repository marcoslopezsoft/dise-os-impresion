#!/usr/bin/env python3
"""Build 5 clean Spanish Christmas vector designs from the user's Freepik .ai packs
and export 300 DPI RGBA PNGs to output/platos-copas-vasos/ for platos (19cm), vasos (8cm), copas (6cm).
"""

import copy
import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path
from PIL import Image

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
FP_DIR = ROOT / "src" / "freepik-navidad"
OUT_DIR = ROOT / "output" / "platos-copas-vasos"

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")

SIZES = [
    ("plato", 19.0),
    ("vaso", 8.0),
    ("copa", 6.0),
]


def path_bbox(d: str):
    nums = [float(x) for x in re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", d)]
    if len(nums) < 2:
        return None
    xs = nums[0::2]
    ys = nums[1::2]
    return min(xs), min(ys), max(xs), max(ys)


def strip_elements(root: ET.Element, remove_rects=True, remove_all_g=False, g_indices=None, path_pred=None):
    to_remove = []
    for i, el in enumerate(list(root)):
        tag = el.tag.split("}")[-1]
        if remove_rects and tag == "rect":
            to_remove.append(el)
        elif tag == "g":
            if remove_all_g or (g_indices is not None and i in g_indices):
                to_remove.append(el)
        elif tag == "path" and path_pred is not None:
            bb = path_bbox(el.attrib.get("d", ""))
            if bb is not None and path_pred(bb, el):
                to_remove.append(el)
    for el in to_remove:
        root.remove(el)


def add_text(root: ET.Element, text_str: str, x: float, y: float, font: str, size: float,
             fill: str, weight: str = "normal", style: str = "normal",
             letter_spacing: str = "0", stroke: str = None, stroke_width: float = 0):
    el = ET.SubElement(root, f"{{{SVG_NS}}}text")
    el.set("x", f"{x}")
    el.set("y", f"{y}")
    el.set("text-anchor", "middle")
    el.set("font-family", font)
    el.set("font-size", f"{size}")
    el.set("font-weight", weight)
    el.set("font-style", style)
    if letter_spacing != "0":
        el.set("letter-spacing", letter_spacing)
    el.set("fill", fill)
    if stroke:
        el.set("stroke", stroke)
        el.set("stroke-width", f"{stroke_width}")
        el.set("stroke-linejoin", "round")
        el.set("stroke-linecap", "round")
        el.set("paint-order", "stroke fill")
    el.text = text_str
    return el


def build_corona():
    """1. Corona navideña floral (decorative.svg) -> Feliz Navidad / Y PRÓSPERO AÑO NUEVO"""
    tree = ET.parse(FP_DIR / "decorative.svg")
    root = tree.getroot()
    strip_elements(
        root,
        remove_rects=True,
        remove_all_g=True,
        path_pred=lambda bb, el: bb[1] > 465.0,
    )
    add_text(root, "Feliz", 250, 224, "ChopinScript", 62, "#1F1B1C", stroke="#1F1B1C", stroke_width=0.9)
    add_text(root, "Navidad", 250, 282, "ChopinScript", 62, "#1F1B1C", stroke="#1F1B1C", stroke_width=0.9)
    add_text(root, "Y PRÓSPERO AÑO NUEVO", 250, 322, "Cormorant Garamond", 14.2, "#B88C42",
             weight="700", letter_spacing="2.0", stroke="#B88C42", stroke_width=0.35)

    out_svg = FP_DIR / "clean-corona-navidad.svg"
    tree.write(out_svg, encoding="utf-8", xml_declaration=True)
    return "corona-navidad", out_svg


def build_arbol():
    """2. Árbol de Navidad (story-1.svg) -> Feliz Navidad"""
    tree = ET.parse(FP_DIR / "story-1.svg")
    root = tree.getroot()
    # Remove white bg, English text <g>, and ALL top string lights (y0 < 470) so tree starts cleanly at its star
    strip_elements(
        root,
        remove_rects=True,
        remove_all_g=True,
        path_pred=lambda bb, el: bb[1] < 470.0,
    )
    add_text(root, "Feliz", 540, 1485, "ChopinScript", 145, "#023339", stroke="#023339", stroke_width=3.5)
    add_text(root, "Navidad", 540, 1630, "ChopinScript", 145, "#D12627", stroke="#D12627", stroke_width=3.5)

    out_svg = FP_DIR / "clean-arbol-navidad.svg"
    tree.write(out_svg, encoding="utf-8", xml_declaration=True)
    return "arbol-navidad", out_svg


def build_papa_noel():
    """3. Papá Noel (story-2.svg) -> Feliz Navidad"""
    tree = ET.parse(FP_DIR / "story-2.svg")
    root = tree.getroot()
    strip_elements(
        root,
        remove_rects=True,
        g_indices={43, 44},
        path_pred=lambda bb, el: bb[3] < 410.0 or bb[1] > 1520.0,
    )
    # Tint floating white snowflakes outside Santa's face/hat to festive icy-teal so they show on white plates
    for el in root:
        if el.tag.split("}")[-1] == "path":
            bb = path_bbox(el.attrib.get("d", ""))
            if not bb:
                continue
            x0, y0, x1, y1 = bb
            # Floating snowflakes/rings are small (< 140pt) and outside Santa's hat/beard
            is_small_decor = (x1 - x0) < 130 and (y1 - y0) < 130 and (x1 < 400 or x0 > 680 or y0 > 1300)
            if is_small_decor:
                if "100%, 100%, 100%" in el.attrib.get("fill", ""):
                    el.set("fill", "#266D75")
                if "100%, 100%, 100%" in el.attrib.get("stroke", ""):
                    el.set("stroke", "#266D75")

    # Replace the incomplete left bow loop (248..373, 1484..1560) with a clean 4-layer mirror
    # of the right bow loop along the candy-cane axis (~30 deg) so both sides have identical
    # smooth rounded shapes and back-to-front shading order.
    bow_folds = []
    old_left_bow = None
    for el in root:
        if el.tag.split("}")[-1] == "path":
            bb = path_bbox(el.attrib.get("d", ""))
            if not bb:
                continue
            x0, y0, x1, y1 = bb
            if 244 <= x0 <= 255 and 368 <= x1 <= 378 and 1480 <= y0 <= 1490:
                old_left_bow = el
            elif 365 <= x0 <= 398 and 450 <= x1 <= 508 and 1395 <= y0 <= 1496 and 1525 <= y1 <= 1556:
                cloned = copy.deepcopy(el)
                cloned.set(
                    "transform",
                    "translate(373.8, 1533.1) rotate(-16) scale(-1, 1) rotate(16) translate(-373.8, -1533.1)",
                )
                bow_folds.append(cloned)

    if old_left_bow is not None:
        root.remove(old_left_bow)

    # Insert mirrored left-loop layers right before the center knot so knot stays on top
    knot_idx = None
    for idx, el in enumerate(list(root)):
        if el.tag.split("}")[-1] == "path":
            bb = path_bbox(el.attrib.get("d", ""))
            if bb and 335 <= bb[0] <= 345 and 1493 <= bb[1] <= 1503 and "48.626709%" in el.attrib.get("fill", ""):
                knot_idx = idx
                break
    for cloned in bow_folds:
        if knot_idx is not None:
            root.insert(knot_idx, cloned)
            knot_idx += 1
        else:
            root.append(cloned)

    # Place text cleanly BELOW the candy cane (y=1790) so it never touches the cane tip
    add_text(root, "Feliz Navidad", 540, 1790, "ChopinScript", 145, "#D12627",
             stroke="#D12627", stroke_width=3.0)

    out_svg = FP_DIR / "clean-papa-noel-navidad.svg"
    tree.write(out_svg, encoding="utf-8", xml_declaration=True)
    return "papa-noel-navidad", out_svg


def build_botas():
    """4. Botas navideñas (story-3.svg) -> Felices Fiestas"""
    tree = ET.parse(FP_DIR / "story-3.svg")
    root = tree.getroot()
    strip_elements(
        root,
        remove_rects=True,
        remove_all_g=True,
        path_pred=lambda bb, el: bb[3] < 445.0 or bb[1] > 1380.0,
    )
    add_text(root, "Felices", 540, 1340, "ChopinScript", 145, "#023339", stroke="#023339", stroke_width=3.5)
    add_text(root, "Fiestas", 540, 1480, "ChopinScript", 145, "#D12627", stroke="#D12627", stroke_width=3.5)

    out_svg = FP_DIR / "clean-botas-fiestas.svg"
    tree.write(out_svg, encoding="utf-8", xml_declaration=True)
    return "botas-fiestas", out_svg


def build_muneco():
    """5. Muñeco de nieve (story-4.svg) -> Feliz Navidad"""
    tree = ET.parse(FP_DIR / "story-4.svg")
    root = tree.getroot()
    strip_elements(
        root,
        remove_rects=True,
        g_indices={2, 3},
        path_pred=lambda bb, el: bb[3] < 290.0 or bb[1] > 1580.0,
    )
    # Keep snowman face pure white (with subtle teal outline so it's visible on white plates!),
    # and tint only small floating snowflakes/rings outside the head to icy-teal.
    for el in root:
        if el.tag.split("}")[-1] == "path":
            bb = path_bbox(el.attrib.get("d", ""))
            if not bb:
                continue
            x0, y0, x1, y1 = bb
            w, h = x1 - x0, y1 - y0
            is_small_decor = w < 150 and h < 150 and (x1 < 330 or x0 > 740)
            if is_small_decor:
                if "100%, 100%, 100%" in el.attrib.get("fill", ""):
                    el.set("fill", "#266D75")
                if "100%, 100%, 100%" in el.attrib.get("stroke", ""):
                    el.set("stroke", "#266D75")

    add_text(root, "Feliz Navidad", 540, 1515, "ChopinScript", 145, "#D12627",
             stroke="#D12627", stroke_width=3.0)

    out_svg = FP_DIR / "clean-muneco-navidad.svg"
    tree.write(out_svg, encoding="utf-8", xml_declaration=True)
    return "muneco-navidad", out_svg


def export_svg_sizes(slug: str, svg_path: Path) -> Image.Image:
    tmp_master = OUT_DIR / f"_tmp_{slug}.png"
    subprocess.run(
        [
            "inkscape",
            str(svg_path),
            f"--export-filename={tmp_master}",
            "--export-dpi=350",
            "--export-area-drawing",
        ],
        check=True,
    )

    im = Image.open(tmp_master).convert("RGBA")
    bbox = im.getbbox()
    if bbox:
        pad = 12
        im = im.crop((
            max(0, bbox[0] - pad),
            max(0, bbox[1] - pad),
            min(im.width, bbox[2] + pad),
            min(im.height, bbox[3] + pad),
        ))
    im.save(tmp_master, format="PNG", dpi=(300, 300))

    for kind, max_cm in SIZES:
        target_px = round(max_cm / 2.54 * 300)
        out_path = OUT_DIR / f"{kind}-{slug}-{int(max_cm)}cm-300dpi.png"
        subprocess.run(
            [
                "magick",
                str(tmp_master),
                "-filter", "Lanczos",
                "-resize", f"{target_px}x{target_px}",
                "-units", "PixelsPerInch",
                "-density", "300",
                str(out_path),
            ],
            check=True,
        )
        check = Image.open(out_path)
        print(
            f"  -> {out_path.name}: {check.size[0]}x{check.size[1]} px "
            f"({check.size[0]/300*2.54:.2f}x{check.size[1]/300*2.54:.2f} cm) mode={check.mode}"
        )

    tmp_master.unlink(missing_ok=True)
    return im


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    builders = [build_corona, build_arbol, build_papa_noel, build_botas, build_muneco]
    masters = []
    for fn in builders:
        slug, svg_path = fn()
        print(f"Exporting {slug} from {svg_path.name}...")
        im = export_svg_sizes(slug, svg_path)
        masters.append((slug, im))

    cell = 440
    n = len(masters)
    sheet = Image.new("RGBA", (cell * n, cell * 2), (255, 255, 255, 255))
    dark_band = Image.new("RGBA", (cell * n, cell), (18, 45, 52, 255))
    sheet.paste(dark_band, (0, cell))

    for i, (slug, im) in enumerate(masters):
        thumb = im.copy()
        thumb.thumbnail((cell - 36, cell - 36), Image.Resampling.LANCZOS)
        x = i * cell + (cell - thumb.width) // 2
        y_top = (cell - thumb.height) // 2
        y_bot = cell + (cell - thumb.height) // 2
        sheet.paste(thumb, (x, y_top), thumb)
        sheet.paste(thumb, (x, y_bot), thumb)

    preview_path = OUT_DIR / "_preview_freepik_all.png"
    sheet.save(preview_path, format="PNG")
    print(f"Saved preview sheet: {preview_path}")


if __name__ == "__main__":
    main()
