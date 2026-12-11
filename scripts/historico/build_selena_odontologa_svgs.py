#!/usr/bin/env python3
"""
Vectoriza fielmente los 6 diseños individuales de la carpeta `diseño_individuales/`
("... de Selena, la Odontóloga") a archivos SVG puros en medidas físicas (mm),
sin fondo de remera y corrigiendo el error tipográfico del mockup "Novio de"
("la Oontologa" -> "la Odontóloga" + coma en "Selena,").
"""

import re
import shutil
import subprocess
import tempfile
from collections import deque
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image, ImageFilter

ROOT = Path("/home/j4ckp0t/Proyectos/diseños-impresion")
SRC_DIR = ROOT / "diseño_individuales"
OUT_SVG_DIR = SRC_DIR / "svg"
PREVIEW_DIR = Path("/home/j4ckp0t/.gemini/antigravity-cli/brain/53e29af0-67ab-4220-a9fc-acb4b92f57c7/scratch/previews")

# Proporción solicitada por el cliente: la muelita debe ocupar solo el 25% de la imagen
TOOTH_TARGET_RATIO = 0.25

VTRACER = shutil.which("vtracer") or str(Path.home() / ".local" / "bin" / "vtracer")
POTRACE = shutil.which("potrace") or "/usr/bin/potrace"
INKSCAPE = shutil.which("inkscape") or "/usr/bin/inkscape"

# Color crimson-magenta unificado para todo el set familiar (fiel al promedio de los 6 mockups)
BRAND_MAGENTA = "#D8034A"

# Referencia base limpia para los elementos compartidos (Selena,, muela, la Odontóloga)
BASE_REF = SRC_DIR / "WhatsApp Image 2026-11-26 at 12.27.54 (2).jpeg"
HD_TOOTH_IMG = ROOT / "scripts" / "assets" / "muelita_hd.jpg"

DESIGNS = [
    ("cunada-de-selena-la-odontologa", "WhatsApp Image 2026-11-26 at 12.27.54.jpeg", "Cuñada de"),
    ("papa-de-selena-la-odontologa", "WhatsApp Image 2026-11-26 at 12.27.54 (1).jpeg", "Papá de"),
    ("hermana-de-selena-la-odontologa", "WhatsApp Image 2026-11-26 at 12.27.54 (2).jpeg", "Hermana de"),
    ("novio-de-selena-la-odontologa", "WhatsApp Image 2026-11-26 at 12.27.54 (3).jpeg", "Novio de"),
    ("hermano-de-selena-la-odontologa", "WhatsApp Image 2026-11-26 at 12.27.55.jpeg", "Hermano de"),
    ("mama-de-selena-la-odontologa", "WhatsApp Image 2026-11-26 at 12.27.55 (1).jpeg", "Mamá de"),
]


def connected_components_mask(binary: np.ndarray):
    """Etiqueta componentes conectados (8-conectividad) usando BFS en NumPy/Python."""
    h, w = binary.shape
    labels = np.zeros((h, w), dtype=np.int32)
    comps = []
    cid = 0
    # Usar vecinos 4-conectados (rápido y suficiente para texto)
    ys, xs = np.where(binary)
    for y0, x0 in zip(ys, xs):
        if labels[y0, x0] != 0:
            continue
        cid += 1
        q = deque([(y0, x0)])
        labels[y0, x0] = cid
        min_x = max_x = x0
        min_y = max_y = y0
        sum_y = 0
        count = 0
        while q:
            y, x = q.popleft()
            count += 1
            sum_y += y
            if x < min_x:
                min_x = x
            if x > max_x:
                max_x = x
            if y < min_y:
                min_y = y
            if y > max_y:
                max_y = y
            if y > 0 and binary[y - 1, x] and labels[y - 1, x] == 0:
                labels[y - 1, x] = cid
                q.append((y - 1, x))
            if y + 1 < h and binary[y + 1, x] and labels[y + 1, x] == 0:
                labels[y + 1, x] = cid
                q.append((y + 1, x))
            if x > 0 and binary[y, x - 1] and labels[y, x - 1] == 0:
                labels[y, x - 1] = cid
                q.append((y, x - 1))
            if x + 1 < w and binary[y, x + 1] and labels[y, x + 1] == 0:
                labels[y, x + 1] = cid
                q.append((y, x + 1))
        comps.append(
            {
                "id": cid,
                "count": count,
                "bbox": (min_x, min_y, max_x, max_y),
                "cy": sum_y / count,
            }
        )
    return labels, comps


def magenta_score(arr_rgb: np.ndarray) -> np.ndarray:
    """Mapa continuo [0..255] de intensidad magenta/carmesí que ignora arrugas grises de remera."""
    r = arr_rgb[:, :, 0].astype(np.float32)
    g = arr_rgb[:, :, 1].astype(np.float32)
    b = arr_rgb[:, :, 2].astype(np.float32)
    # En tela blanca/gris: R ≈ G ≈ B => rg ≈ 0.
    # En letras magenta-carmesí: R ~ 210, G ~ 5, B ~ 70 => rg ~ 205.
    rg = np.clip(r - g, 0, 255)
    # Penalizar un poco si es amarillo puro (borla dorada): amarillo tiene G alto, así que rg ya es bajo.
    score = np.clip((rg - 25.0) * (255.0 / 160.0), 0, 255)
    return score


def potrace_mask_to_paths(score_crop: np.ndarray, scale: int = 4, tmpdir: Path = None) -> tuple[list[str], tuple[int, int]]:
    """
    Reescala el mapa continuo de máscara 4x con Lanczos + umbral suave y traza con potrace.
    Devuelve (lista de strings 'd' de <path>, (w_orig, h_orig)) en coordenadas del crop original.
    """
    h, w = score_crop.shape
    im_s = Image.fromarray(score_crop.astype(np.uint8), mode="L")
    im_up = im_s.resize((w * scale, h * scale), Image.Resampling.LANCZOS)
    im_up = im_up.filter(ImageFilter.GaussianBlur(radius=0.8))
    arr_up = np.array(im_up)
    # Potrace traza los píxeles NEGROS (0) sobre BLANCO (255)
    bw = np.where(arr_up >= 120, 0, 255).astype(np.uint8)

    pbm_path = tmpdir / "trace.pgm"
    svg_path = tmpdir / "trace.svg"
    Image.fromarray(bw, mode="L").save(pbm_path)

    subprocess.run(
        [
            POTRACE,
            str(pbm_path),
            "-s",
            "-o",
            str(svg_path),
            "--alphamax",
            "1.0",
            "--opttolerance",
            "0.25",
            "--turdsize",
            str(12 * scale),
        ],
        check=True,
    )

    tree = ET.parse(svg_path)
    root = tree.getroot()
    ns = {"svg": "http://www.w3.org/2000/svg"}
    g = root.find("svg:g", ns)
    transform = g.attrib.get("transform", "")
    # potrace emite transform="translate(0.000000,H) scale(0.100000,-0.100000)"
    paths = [p.attrib["d"] for p in g.findall("svg:path", ns)]
    return paths, transform, (w * scale, h * scale), (w, h)


def extract_band_mask(img_path: Path, band: str) -> tuple[np.ndarray, tuple[int, int, int, int]]:
    """
    Extrae el mapa continuo (score) de una banda de texto específica:
    - 'top': primera línea (Cuñada de / Papá de / Hermana de / Novio de / Hermano de / Mamá de)
    - 'selena': 'Selena,' + trazo curvo
    - 'bottom': 'la Odontóloga' + trazo curvo inferior
    Devuelve (score_crop, (x0, y0, x1, y1)) en coordenadas de la imagen original.
    """
    im = Image.open(img_path).convert("RGB")
    arr = np.array(im)
    h, w, _ = arr.shape
    score = magenta_score(arr)

    # Restringir horizontalmente al torso para evitar cualquier ruido en bordes
    torso_x0, torso_x1 = int(w * 0.18), int(w * 0.82)
    binary = score >= 110
    binary[:, :torso_x0] = False
    binary[:, torso_x1:] = False

    labels, comps = connected_components_mask(binary)

    # Determinar cortes en Y relativos a la altura del diseño total
    # En 1293x1217: top ~ 195..365, selena ~ 365..595, muela ~ 595..835, bottom ~ 835..1075
    # En 1240x1269 (Papá de): top ~ 239..425, selena ~ 410..635, muela ~ 635..880, bottom ~ 880..1072
    ys_all = np.where(binary)[0]
    y_min_all, y_max_all = int(ys_all.min()), int(ys_all.max())
    span = y_max_all - y_min_all

    # Filtrar componentes por centroide relativo dentro del span vertical del diseño
    selected_ids = set()
    for c in comps:
        if c["count"] < 25:
            continue
        rel_cy = (c["cy"] - y_min_all) / span
        min_x, min_y, max_x, max_y = c["bbox"]
        rel_top = (min_y - y_min_all) / span
        rel_bot = (max_y - y_min_all) / span

        if band == "top":
            # Línea superior: centroide en el primer ~21% del diseño
            if rel_cy < 0.215 and rel_bot < 0.27:
                selected_ids.add(c["id"])
        elif band == "selena":
            # "Selena," + swoosh debajo
            if 0.215 <= rel_cy < 0.47 and rel_top >= 0.17:
                selected_ids.add(c["id"])
        elif band == "bottom":
            # "la Odontóloga" + swoosh inferior
            if rel_cy >= 0.76:
                selected_ids.add(c["id"])

    if not selected_ids:
        raise RuntimeError(f"No se encontraron componentes para band={band} en {img_path.name}")

    sel_mask = np.isin(labels, list(selected_ids))
    # Dilatar ligeramente 3px la máscara de selección para preservar el suavizado original de los bordes
    sel_pil = Image.fromarray((sel_mask.astype(np.uint8) * 255), mode="L").filter(ImageFilter.MaxFilter(7))
    sel_dil = np.array(sel_pil) > 0

    ys, xs = np.where(sel_mask)
    pad = 8
    x0 = max(0, int(xs.min()) - pad)
    y0 = max(0, int(ys.min()) - pad)
    x1 = min(w, int(xs.max()) + pad + 1)
    y1 = min(h, int(ys.max()) + pad + 1)

    out_score = np.where(sel_dil[y0:y1, x0:x1], score[y0:y1, x0:x1], 0.0)
    return out_score, (x0, y0, x1, y1)


def extract_and_vectorize_tooth(img_path: Path, tmpdir: Path) -> tuple[list[str], float, tuple[float, float, float, float], list[str], str, tuple[int, int, int, int]]:
    """
    Extrae las 6 rayitas laterales desde la referencia original con potrace en BRAND_MAGENTA,
    y vectoriza la muelita en ULTRA-HD desde `HD_TOOTH_IMG` con vtracer (fondo transparente puro),
    encajándola exactamente en el bbox original de la muelita entre las 6 rayitas.
    """
    im = Image.open(img_path).convert("RGB")
    arr = np.array(im)

    # 1) Extraer las 6 rayitas laterales (burst lines) en la franja de la muela
    y_top, y_bot = 575, 852
    x_left, x_right = 400, 895
    sub = arr[y_top:y_bot, x_left:x_right]
    score_sub = magenta_score(sub)

    burst_bin = score_sub >= 110
    labels_b, comps_b = connected_components_mask(burst_bin)
    burst_ids = set()
    for c in comps_b:
        bx0, by0, bx1, by1 = c["bbox"]
        bcx = (bx0 + bx1) / 2.0
        bcy = (by0 + by1) / 2.0
        # Solo las 6 rayitas laterales (3 izq, 3 der), excluyendo el borde inferior de la 'S' de Selena arriba
        if c["count"] >= 20 and (bcx < 120 or bcx > 345) and (55 <= bcy <= 230):
            burst_ids.add(c["id"])

    burst_mask = np.isin(labels_b, list(burst_ids))
    burst_dil = np.array(Image.fromarray((burst_mask.astype(np.uint8) * 255), mode="L").filter(ImageFilter.MaxFilter(7))) > 0
    bys, bxs = np.where(burst_mask)
    bpad = 8
    bx0 = max(0, int(bxs.min()) - bpad)
    by0 = max(0, int(bys.min()) - bpad)
    bx1 = min(sub.shape[1], int(bxs.max()) + bpad + 1)
    by1 = min(sub.shape[0], int(bys.max()) + bpad + 1)
    burst_score_crop = np.where(burst_dil[by0:by1, bx0:bx1], score_sub[by0:by1, bx0:bx1], 0.0)
    burst_paths, burst_tr, _, _ = potrace_mask_to_paths(burst_score_crop, scale=4, tmpdir=tmpdir)
    burst_bbox = (x_left + bx0, y_top + by0, x_left + bx1, y_top + by1)

    # 2) Medir el bbox exacto de la muelita original para posicionar la HD en el mismo lugar y escala
    r = sub[:, :, 0].astype(np.int16)
    g = sub[:, :, 1].astype(np.int16)
    b = sub[:, :, 2].astype(np.int16)
    sat = np.maximum(np.maximum(r, g), b) - np.minimum(np.minimum(r, g), b)
    lum = (r + g + b) / 3.0
    ink = ((sat > 24) | (lum < 175)) & (~burst_dil)
    # Restringir horizontalmente al área central de la muelita para no capturar la 'S' de Selena arriba a la izq.
    ink[:, :120] = False
    ink[:, 375:] = False
    ys, xs = np.where(ink)
    orig_x0 = x_left + int(xs.min())
    orig_y0 = y_top + int(ys.min())
    orig_x1 = x_left + int(xs.max())
    orig_y1 = y_top + int(ys.max())
    orig_cx = (orig_x0 + orig_x1) / 2.0
    orig_cy = (orig_y0 + orig_y1) / 2.0
    orig_w = orig_x1 - orig_x0
    orig_h = orig_y1 - orig_y0

    # 3) Cargar muelita HD, remover fondo blanco exterior por flood-fill, recortar y vectorizar con vtracer
    im_hd = Image.open(HD_TOOTH_IMG).convert("RGB")
    hd_arr = np.array(im_hd)
    hh, hw, _ = hd_arr.shape

    hr = hd_arr[:, :, 0].astype(np.int16)
    hg = hd_arr[:, :, 1].astype(np.int16)
    hb = hd_arr[:, :, 2].astype(np.int16)
    hsat = np.maximum(np.maximum(hr, hg), hb) - np.minimum(np.minimum(hr, hg), hb)
    hlum = (hr + hg + hb) / 3.0
    is_bg_cand = (hsat <= 14) & (hlum >= 242)

    bg = np.zeros((hh, hw), dtype=bool)
    q = deque()
    for x in range(hw):
        if is_bg_cand[0, x]:
            bg[0, x] = True
            q.append((0, x))
        if is_bg_cand[hh - 1, x]:
            bg[hh - 1, x] = True
            q.append((hh - 1, x))
    for y in range(hh):
        if is_bg_cand[y, 0] and not bg[y, 0]:
            bg[y, 0] = True
            q.append((y, 0))
        if is_bg_cand[y, hw - 1] and not bg[y, hw - 1]:
            bg[y, hw - 1] = True
            q.append((y, hw - 1))

    # Sembrar también el triángulo blanco encerrado entre las dos raíces de la muela (arriba de la sombra rosa)
    seed_y, seed_x = int(hh * 0.80), int(hw * 0.49)
    if is_bg_cand[seed_y, seed_x] and not bg[seed_y, seed_x]:
        bg[seed_y, seed_x] = True
        q.append((seed_y, seed_x))

    while q:
        y, x = q.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < hh and 0 <= nx < hw and not bg[ny, nx] and is_bg_cand[ny, nx]:
                bg[ny, nx] = True
                q.append((ny, nx))

    # Expandir 1px sobre halo blanco de antialiasing exterior para borde 100% limpio
    bg_dil = np.array(Image.fromarray((bg.astype(np.uint8) * 255), mode="L").filter(ImageFilter.MaxFilter(3))) > 0
    bg = bg | (bg_dil & (hsat <= 20) & (hlum >= 210))

    # Recortar ajustado al contenido no transparente
    fg_mask = ~bg
    fys, fxs = np.where(fg_mask)
    fpad = 6
    fx0 = max(0, int(fxs.min()) - fpad)
    fy0 = max(0, int(fys.min()) - fpad)
    fx1 = min(hw, int(fxs.max()) + fpad + 1)
    fy1 = min(hh, int(fys.max()) + fpad + 1)

    crop_rgb = hd_arr[fy0:fy1, fx0:fx1]
    crop_a = np.where(bg[fy0:fy1, fx0:fx1], 0, 255).astype(np.uint8)
    rgba = np.dstack([crop_rgb, crop_a])
    cw, ch = fx1 - fx0, fy1 - fy0

    tooth_png = tmpdir / "tooth_hd_clean.png"
    tooth_svg = tmpdir / "tooth_hd_vtracer.svg"
    Image.fromarray(rgba, mode="RGBA").save(tooth_png)

    subprocess.run(
        [
            VTRACER,
            "--input",
            str(tooth_png),
            "--output",
            str(tooth_svg),
            "--clustering",
            "color-cluster",
            "--hierarchical",
            "stacked",
            "--mode",
            "spline",
            "--filter-speckle",
            "24",
            "--color-precision",
            "5",
            "--path-precision",
            "3",
            "--optimize",
            "2",
        ],
        check=True,
    )

    svg_text = tooth_svg.read_text(encoding="utf-8")
    path_tags = re.findall(r"<path\b[^>]*/>", svg_text)

    # Calcular factor de escala y posición para centrar la muelita HD exactamente en el espacio original
    fit_scale = min(orig_w / cw, orig_h / ch)
    placed_w = cw * fit_scale
    placed_h = ch * fit_scale
    px0 = orig_cx - placed_w / 2.0
    py0 = orig_cy - placed_h / 2.0
    bbox_orig = (px0, py0, px0 + placed_w, py0 + placed_h)
    return path_tags, 1.0 / fit_scale, bbox_orig, burst_paths, burst_tr, burst_bbox


def build_potrace_group(group_id: str, paths: list[str], potrace_transform: str, scale: int, dx: float, dy: float, fill: str, extra_scale: float = 1.0) -> str:
    """Construye un <g> SVG con los paths de potrace posicionados exactamente en (dx, dy)."""
    # potrace_transform es "translate(0.000000,H_up) scale(0.100000,-0.100000)"
    # Primero dividimos por `scale` para volver a píxeles de imagen original, y aplicamos extra_scale y (dx, dy)
    inv_s = extra_scale / scale
    inner = "\n    ".join(f'<path d="{d}" fill="{fill}" stroke="none"/>' for d in paths)
    return (
        f'  <g id="{group_id}" transform="translate({dx:.3f},{dy:.3f}) scale({inv_s:.6f})">\n'
        f'    <g transform="{potrace_transform}">\n'
        f'    {inner}\n'
        f'    </g>\n'
        f'  </g>'
    )


def main():
    OUT_SVG_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        tmpdir = Path(td)

        print("1. Vectorizando elementos compartidos desde referencia base:", BASE_REF.name)
        selena_score, selena_bbox = extract_band_mask(BASE_REF, "selena")
        selena_paths, selena_tr, _, _ = potrace_mask_to_paths(selena_score, scale=4, tmpdir=tmpdir)

        bottom_score, bottom_bbox = extract_band_mask(BASE_REF, "bottom")
        bottom_paths, bottom_tr, _, _ = potrace_mask_to_paths(bottom_score, scale=4, tmpdir=tmpdir)

        tooth_paths, tooth_scale, tooth_bbox, burst_paths, burst_tr, burst_bbox = extract_and_vectorize_tooth(BASE_REF, tmpdir=tmpdir)

        # Centro horizontal de referencia de Selena, (en px de BASE_REF)
        ref_cx = (selena_bbox[0] + selena_bbox[2]) / 2.0
        # Y de referencia del tope de Selena,
        ref_selena_top = selena_bbox[1]

        # Ajustar tamaño de la muelita (y sus 6 destellos) al 25% del ancho del diseño base
        # manteniendo el mismo aire vertical arriba y abajo (acercando "la Odontóloga")
        base_content_w = max(selena_bbox[2], bottom_bbox[2]) - min(selena_bbox[0], bottom_bbox[0])
        orig_tooth_w = tooth_bbox[2] - tooth_bbox[0]
        orig_tooth_h = tooth_bbox[3] - tooth_bbox[1]
        orig_tooth_cx = (tooth_bbox[0] + tooth_bbox[2]) / 2.0
        orig_tooth_cy = (tooth_bbox[1] + tooth_bbox[3]) / 2.0

        target_tooth_w = base_content_w * TOOTH_TARGET_RATIO
        tooth_rel_scale = target_tooth_w / orig_tooth_w
        new_tooth_w = orig_tooth_w * tooth_rel_scale
        new_tooth_h = orig_tooth_h * tooth_rel_scale

        # Mantener la parte superior de la muelita en la misma posición relativa debajo de "Selena,"
        # y subir "la Odontóloga" la diferencia exacta de altura para evitar huecos vacíos
        new_tooth_x0 = orig_tooth_cx - new_tooth_w / 2.0
        new_tooth_y0 = tooth_bbox[1]
        new_tooth_cx = orig_tooth_cx
        new_tooth_cy = new_tooth_y0 + new_tooth_h / 2.0
        new_tooth_bbox = (new_tooth_x0, new_tooth_y0, new_tooth_x0 + new_tooth_w, new_tooth_y0 + new_tooth_h)

        # Escalar proporcionalmente los destellos laterales alrededor del centro de la muelita
        burst_x0_new = new_tooth_cx + (burst_bbox[0] - orig_tooth_cx) * tooth_rel_scale
        burst_y0_new = new_tooth_cy + (burst_bbox[1] - orig_tooth_cy) * tooth_rel_scale
        burst_x1_new = new_tooth_cx + (burst_bbox[2] - orig_tooth_cx) * tooth_rel_scale
        burst_y1_new = new_tooth_cy + (burst_bbox[3] - orig_tooth_cy) * tooth_rel_scale
        new_burst_bbox = (burst_x0_new, burst_y0_new, burst_x1_new, burst_y1_new)

        # Subir el bloque inferior ("la Odontóloga") exactamente lo que se achicó la muelita
        delta_y_bottom = -(orig_tooth_h - new_tooth_h)
        new_bottom_bbox = (
            bottom_bbox[0],
            bottom_bbox[1] + delta_y_bottom,
            bottom_bbox[2],
            bottom_bbox[3] + delta_y_bottom,
        )

        print(f"   Escala muelita: {tooth_rel_scale:.4f} (ancho {orig_tooth_w:.1f} -> {new_tooth_w:.1f} px = {100*new_tooth_w/base_content_w:.1f}% del ancho)")
        print(f"   Selena bbox={selena_bbox} | Tooth bbox={tuple(round(v, 1) for v in new_tooth_bbox)} | Bottom bbox={tuple(round(v, 1) for v in new_bottom_bbox)}")
        print(f"   Tooth paths={len(tooth_paths)} | Burst paths={len(burst_paths)}")

        for slug, filename, label in DESIGNS:
            src_img = SRC_DIR / filename
            print(f"2. Procesando '{label}' ({filename})...")
            top_score, top_bbox = extract_band_mask(src_img, "top")
            top_paths, top_tr, _, (tw, th) = potrace_mask_to_paths(top_score, scale=4, tmpdir=tmpdir)

            # Si es "Papá de" (imagen 1240x1269 con escala ligeramente distinta), escalamos para mantener
            # exactamente la misma proporción respecto al ancho de "Selena," en su propia imagen.
            if src_img.name == "WhatsApp Image 2026-11-26 at 12.27.54 (1).jpeg":
                _, papa_selena_bbox = extract_band_mask(src_img, "selena")
                papa_sel_w = papa_selena_bbox[2] - papa_selena_bbox[0]
                ref_sel_w = selena_bbox[2] - selena_bbox[0]
                top_scale = ref_sel_w / papa_sel_w
                # Posición relativa respecto al centro y tope de Selena en su propia imagen
                papa_sel_cx = (papa_selena_bbox[0] + papa_selena_bbox[2]) / 2.0
                rel_dx = (top_bbox[0] - papa_sel_cx) * top_scale
                rel_dy = (top_bbox[1] - papa_selena_bbox[1]) * top_scale
                top_x = ref_cx + rel_dx
                top_y = ref_selena_top + rel_dy
            else:
                top_scale = 1.0
                top_x = float(top_bbox[0])
                top_y = float(top_bbox[1])

            # Calcular bounding box global del diseño completo en coordenadas de BASE_REF (px)
            all_x0 = min(top_x, selena_bbox[0], new_tooth_bbox[0], new_burst_bbox[0], new_bottom_bbox[0])
            all_y0 = min(top_y, selena_bbox[1], new_tooth_bbox[1], new_burst_bbox[1], new_bottom_bbox[1])
            all_x1 = max(top_x + tw * top_scale, selena_bbox[2], new_tooth_bbox[2], new_burst_bbox[2], new_bottom_bbox[2])
            all_y1 = max(top_y + th * top_scale, selena_bbox[3], new_tooth_bbox[3], new_burst_bbox[3], new_bottom_bbox[3])

            margin_px = 12.0
            vx = all_x0 - margin_px
            vy = all_y0 - margin_px
            vw = (all_x1 - all_x0) + 2 * margin_px
            vh = (all_y1 - all_y0) + 2 * margin_px

            # Medidas físicas reales en mm (ancho estándar frente remera: 240 mm, alto proporcional)
            width_mm = 240.0
            height_mm = round(width_mm * (vh / vw), 2)

            # Construir grupos SVG
            g_top = build_potrace_group("texto-superior", top_paths, top_tr, 4, top_x, top_y, BRAND_MAGENTA, top_scale)
            g_selena = build_potrace_group("texto-selena", selena_paths, selena_tr, 4, float(selena_bbox[0]), float(selena_bbox[1]), BRAND_MAGENTA, 1.0)
            g_burst = build_potrace_group("destellos-laterales", burst_paths, burst_tr, 4, float(new_burst_bbox[0]), float(new_burst_bbox[1]), BRAND_MAGENTA, tooth_rel_scale)
            g_bottom = build_potrace_group("texto-inferior", bottom_paths, bottom_tr, 4, float(new_bottom_bbox[0]), float(new_bottom_bbox[1]), BRAND_MAGENTA, 1.0)

            tooth_inv = tooth_rel_scale / tooth_scale
            tooth_inner = "\n    ".join(tooth_paths)
            g_tooth = (
                f'  <g id="ilustracion-muela" transform="translate({new_tooth_bbox[0]:.3f},{new_tooth_bbox[1]:.3f}) scale({tooth_inv:.6f})">\n'
                f'    {tooth_inner}\n'
                f'  </g>'
            )

            svg_content = (
                f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<svg xmlns="http://www.w3.org/2000/svg"\n'
                f'     width="{width_mm:.2f}mm" height="{height_mm:.2f}mm"\n'
                f'     viewBox="{vx:.3f} {vy:.3f} {vw:.3f} {vh:.3f}">\n'
                f'  <title>{label} Selena, la Odontóloga</title>\n'
                f'{g_top}\n'
                f'{g_selena}\n'
                f'{g_burst}\n'
                f'{g_tooth}\n'
                f'{g_bottom}\n'
                f'</svg>\n'
            )

            out_svg = OUT_SVG_DIR / f"{slug}.svg"
            out_svg.write_text(svg_content, encoding="utf-8")
            print(f"   -> Guardado: {out_svg.name} ({width_mm:.1f} x {height_mm:.1f} mm)")

            # Renderizar preview PNG sobre fondo gris claro (#E6E6E6) para inspección visual
            raw_png = tmpdir / f"{slug}_raw.png"
            subprocess.run(
                [
                    INKSCAPE,
                    str(out_svg),
                    "--export-type=png",
                    f"--export-filename={raw_png}",
                    "--export-width=900",
                ],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            fg = Image.open(raw_png).convert("RGBA")
            bg = Image.new("RGBA", fg.size, (232, 232, 236, 255))
            bg.alpha_composite(fg)
            bg.convert("RGB").save(PREVIEW_DIR / f"{slug}_preview.png")

    print("Listo. Todos los SVG y previews generados.")


if __name__ == "__main__":
    main()
