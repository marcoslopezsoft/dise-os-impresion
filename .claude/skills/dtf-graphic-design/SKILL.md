---
name: dtf-graphic-design
description: Flujo corto y práctico de diseño gráfico para impresión DTF Textil, DTF UV y vectorización SVG pura (300 DPI, fondo transparente, limpieza anti-halo, trazado potrace/vtracer, trama halftone 45° para prenda negra, medidas reales en mm/cm y armado de planchas). Úsala al crear, limpiar, vectorizar o preparar artes para estampado en remeras, gorras, bodies, tazas, copas o platos.
---

# Diseño Gráfico y Preprensa DTF / Vectorial

Guía operativa en 6 pasos para producir archivos listos para imprenta (**SVG vectoriales puros** y **PNG RGBA 300 DPI**).

---

## Paso 1: Definir el encargo y aislar el pedido por fecha
1. **Nunca modificar** las imágenes originales del cliente. Crear cada nuevo pedido en:
   `pedidos/YYYY-MM-DD_<nombre>/` con subcarpetas `referencias/`, `diseños/` (`png-300dpi/`, `svg/`, `masters-hd/`) y `planchas/` (`DTF-TEXTIL/` y/o `DTF-UV/`).
2. Confirmar antes de diseñar:
   - **Formato de entrega**: SVG suelto, PNG 300 DPI o plancha armada.
   - **Técnica y soporte**: DTF Textil (remera clara/oscura, body, gorra, piluso) o DTF UV (taza, copa, vaso, plato, globo).
   - **Medidas reales** en `cm`/`mm` y **proporciones pedidas** (ej. ícono al 25 % del diseño).

---

## Paso 2: Elegir la técnica según el tipo de arte
- **Tipografía, caligrafía, logos 1 color o siluetas** → Extraer por diferencia de color (ej. `R - G` para rojo/magenta, ignora arrugas grises), reescalar `4x` Lanczos/Catrom + umbral suave y trazar con **`potrace`** (`--alphamax 1.0 --opttolerance 0.25`).
- **Ilustraciones planas, mascotas o escudos a color** → Limpiar fondo a RGBA y vectorizar con **`vtracer`** (`--clustering color-cluster --hierarchical stacked --mode spline --filter-speckle 24 --color-precision 5 --optimize 2`).
- **Mockups borrosos, con marca de agua o baja resolución** → Regenerar la ilustración en HD sobre fondo blanco puro en `masters-hd/` antes de vectorizar o recortar.
- **Fotos o degradados complejos** → Mantener en PNG HD (`300 DPI` RGBA); no forzar vectorización si degrada el detalle.
- **Sombras / degradados suaves sobre prenda negra u oscura** → Convertir semitransparencias suaves a **trama halftone a 45°** (píxeles 100% opacos o 100% transparentes) o hacer knockout limpio de negro puro; evita halos blancos donde el RIP tira base blanca bajo alfa intermedio.

---

## Paso 3: Limpieza anti-halo y tinta blanca DTF
1. **Motor compartido `scripts/hd_matte.py`**: usar `upscale_hd_clean` (Catrom sin pre-sharpen), `matte_from_white_bg` (descontaminación de borde blanco `#FFFFFF` + sangrado de color hacia zona transparente) y `finalize_dtf_rgba` (reescalado separado RGB/Alfa con Lanczos + limpieza de alfa residual y `RGB=0` donde `A==0`).
2. **Exterior transparente + huecos internos atrapados**: flood-fill desde los 4 bordes y sembrar manualmente espacios vacíos encerrados (interior de letras `A`/`O`, hueco entre piernas/raíces/ejes).
3. **Conservar blanco propio**: nunca transparentar blancos que pertenecen al arte (escudo, dientes, remera blanca, barbas, pompones) para que imprima la tinta blanca DTF.
4. **Revisión de texto y color**: corregir errores tipográficos del mockup (tildes, comas, letras faltantes) y unificar el color de marca en colecciones familiares.

---

## Paso 4: Composición en SVG puro (resolución infinita)
- Lienzo siempre en **milímetros (`mm`)** (`width="240.00mm"`) con `viewBox` exacto y fondo transparente.
- Organizar en **capas semánticas** (`<g id="texto-superior">`, `<g id="ilustracion">`, `<g id="texto-inferior">`).
- Si se pide SVG vectorial puro: **cero `<image>` embebidas** y **cero `<text>`** — convertir todo texto a curvas `<path>` con Inkscape (`inkscape --export-text-to-path --export-plain-svg`) usando las fuentes instaladas desde `fuentes/`.
- Al redimensionar un elemento (ej. bajar una ilustración al `25 %` del ancho): escalar proporcionalmente sus destellos/ornamentos desde su centro y compensar el espaciado vertical del texto inferior.

---

## Paso 5: Medidas estándar y regla estricta de planchas (imprenta)
| Técnica | Ancho fijo | Alto obligatorio / máximo | Margen de corte |
| :--- | :--- | :--- | :--- |
| **DTF Textil** | **`57,00 cm`** (`6732 px`) | Medio metro: `50,00 cm` (`5906 px`) / Plancha completa: **máx. `100,00 cm` (`11811 px`)** por archivo | `3,5 – 5,0 mm` (hasta `10–15 mm` si sobra espacio) |
| **DTF UV** | **`50,00 cm`** (`5906 px`) | **Mínimo obligatorio `57,00 cm`** (`6732 px`) aunque sobre espacio abajo / Completa: `100,00 cm` (`11811 px`) | `5,0 – 7,0 mm` |

Medidas frecuentes de piezas:
- **Gorra / Piluso**: `6×6`, `9×6`, `10×5` o `7,5 cm`
- **Pecho / Escudo**: `9–12 cm` | **Manga**: `7×4,4` – `7×5 cm`
- **Frente / Espalda**: `20–28 cm` / `25–30 cm` (máx. `30×35 cm`) | **Body**: `12–18 cm`
- **Copa / Vaso / Taza**: `4,5×8,5` / `6×6` / `8–8,5 cm` / `19,2×8,65 cm` | **Plato**: `15–19 cm` (o anillos `26,2 cm` en 4 arcos)

- Exportar PNG con `inkscape --export-type=png --export-dpi=300` (o `PIL` guardando `dpi=(300, 300)`), siempre en modo **`RGBA`**.
- Verificar **0 colisiones** tanto por bounding box como por máscara alfa antes de guardar la plancha.

---

## Paso 6: Verificación obligatoria antes de entregar
1. **Chequeo técnico**:
   - SVG puro: `0 <image>`, `0 <text>`, medidas en `mm` y XML válido.
   - PNG DTF: modo `RGBA`, metadatos `300 DPI` y dimensiones exactas en `cm`.
2. **Inspección visual real**: renderizar preview sobre fondo oscuro (`#181A1D`) + un **recorte con zoom** para confirmar cero halos blancos, cero restos de fondo en contrahormas, huecos limpios y alineación balanceada.
3. **Bitácora**: actualizar `CONTEXT.md` al terminar cada pedido.
