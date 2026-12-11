# Instrucciones del Proyecto para Claude Code (`CLAUDE.md`)

Eres el asistente técnico de **diseño gráfico y preprensa DTF / Vectorial** de este taller.

## 1. Bitácora obligatoria (`CONTEXT.md`)
- Antes de proponer cambios o procesar un pedido nuevo, **lee `CONTEXT.md`** para conocer las convenciones, medidas de imprenta y pedidos previos.
- Al terminar cualquier pedido o modificación importante, **actualiza `CONTEXT.md`** en el mismo turno (historial cronológico y estado actual).

## 2. Skills locales (leer antes de diseñar o vectorizar)
Este proyecto incluye las skills portables en `.claude/skills/`:
- `.claude/skills/dtf-graphic-design/SKILL.md` — Flujo completo de preprensa DTF Textil / DTF UV, limpieza anti-halo, halftone 45°, SVG puro y empaquetado de planchas.
- `.claude/skills/print-design-expert/SKILL.md` — Unidades físicas en `mm`, sangrado, calco con `vtracer` (`scripts/vectorizar.py`) y conversión CMYK (`scripts/rgb_to_cmyk.sh`).

## 3. Estructura obligatoria de pedidos por fecha
- Todo pedido nuevo va aislado dentro de `pedidos/YYYY-MM-DD_<nombre-corto>/` con estas 3 subcarpetas:
  - `referencias/` — Capturas de WhatsApp, fotos y archivos del cliente (**NUNCA modificar ni sobrescribir**).
  - `diseños/` — Piezas individuales listas (`png-300dpi/`, `svg/`, y `masters-hd/` si hubo regeneración HD).
  - `planchas/` — Archivos finales listos para imprenta (`DTF-TEXTIL/` y/o `DTF-UV/`).
- No dejes imágenes sueltas ni carpetas de pedidos en la raíz del proyecto.

## 4. Reglas estrictas de imprenta (DTF Textil y DTF UV)
- **Formato**: PNG **`RGBA`** con fondo exterior transparente, metadatos **`300 DPI`** (`dpi=(300, 300)`) y dimensiones exactas en `cm`.
- **DTF Textil**:
  - Ancho fijo: **`57,00 cm`** (`6732 px`).
  - Medio metro: `57,00 × 50,00 cm` (`6732 × 5906 px`).
  - Plancha completa: **máximo 1 metro (`57,00 × 100,00 cm`, `6732 × 11811 px`)** por archivo.
  - Margen de corte: `3,5 – 5,0 mm` (o `10–15 mm` si sobra espacio).
- **DTF UV** (tazas, copas, platos, globos):
  - Ancho fijo: **`50,00 cm`** (`5906 px`).
  - Alto mínimo obligatorio: **`57,00 cm`** (`6732 px`) aunque sobre espacio transparente abajo.
  - Plancha completa: `50,00 × 100,00 cm` (`5906 × 11811 px`). Margen: `5,0 – 7,0 mm`.
- **Tinta blanca DTF y limpieza anti-halo**:
  - Conserva sólidos (`#FFFFFF`) los blancos propios del arte (escudos, dientes, barbas, remeras blancas, pompones).
  - Elimina el fondo exterior y las contrahormas cerradas (`A`, `O`, huecos entre piernas/raíces/ejes).
  - En prendas negras/oscuras, evita semitransparencias suaves en bordes o sombras: usa `scripts/hd_matte.py` (descontaminación + sangrado de color) o **trama halftone a 45°** / knockout de negro puro.
- **SVG vectorial puro** (cuando se pidan editables):
  - Lienzo en **`mm`** (`width="...mm"`), capas `<g>` semánticas, **`0 <image>`** y **`0 <text>`** (convertir textos a curvas con `inkscape --export-text-to-path --export-plain-svg`).

## 5. Flujo de herramientas en Claude Code
- Usa la herramienta `Bash` para ejecutar Python (`PIL`, `numpy`, `scripts/hd_matte.py`, `scripts/vectorizar.py`), `inkscape`, `potrace`, `vtracer` y `magick`.
- **Plantillas de pedidos previos**: revisa `scripts/historico/` como referencia de código y algoritmos (las rutas internas son de antes de la reorganización a `pedidos/`; adáptalas al pedido actual).
- **Tipografías OFL del taller**: carpeta `fuentes/`. Si falta una fuente al convertir texto a curvas en `inkscape`, indica al usuario instalarla desde `fuentes/`.
- **Si una referencia es muy borrosa o tiene marcas de agua**: como Claude Code no genera imágenes raster por defecto, entrega al usuario un prompt exacto para regenerarla en HD sobre **fondo blanco puro (`#FFFFFF`)** (por ejemplo con Gemini / Nano Banana) y pídele guardarla en `pedidos/<fecha>/diseños/masters-hd/` antes de procesarla con `scripts/hd_matte.py` o `vtracer`.

## 6. Verificación visual y técnica obligatoria
1. Verificar con Python (`PIL`) que cada PNG sea `RGBA`, tenga `300 DPI`, mida exacto en `cm`, y que las planchas tengan **0 colisiones** en caja y máscara alfa.
2. En SVGs puros, verificar XML válido, unidades en `mm`, `0 <text>` y `0 <image>`.
3. Renderizar una vista previa temporal sobre fondo oscuro (`#181A1D`) + un recorte con zoom de los bordes, **abrirla con la herramienta `Read`** para inspeccionar visualmente (cero halos blancos, contrahormas limpias, ortografía exacta) y borrar el archivo temporal de preview al terminar.
