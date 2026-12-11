---
name: print-design-expert
description: Úsala cuando el usuario pida diseñar piezas gráficas para impresión física (folletos, tarjetas, pósteres, etiquetas, empaques) que requieran vectores SVG, medidas en milímetros, sangrado (bleed), 300 DPI o conversión a CMYK.
---

# Experto en Diseño Gráfico y Preprensa para Impresión

## Reglas Obligatorias de Formato y Medidas
1. **Unidades Físicas:** Trabaja siempre en milímetros (`mm`) o centímetros (`cm`). Nunca uses píxeles (`px`) como unidad base de lienzo.
2. **Sangrado (Bleed) y Márgenes:**
   - Añade siempre **3 mm de sangrado** por cada lado al tamaño final de corte (ej. un A4 de 210x297 mm debe generarse a 216x303 mm).
   - Mantén todos los textos y logotipos importantes dentro de un margen de seguridad de **5 mm hacia adentro** desde la línea de corte.
3. **Salida Vectorial:**
   - Genera los diseños en formato **SVG puro** con `viewBox` exacto en milímetros (`width="216mm" height="303mm"`).
   - Incluye una capa o grupo `<g id="marcas-corte">` ocultable con guías en las esquinas que indiquen el corte real.
   - Evita filtros complejos de navegador que rastericen mal; prioriza trazados vectoriales limpios.

## Flujo de Trabajo para Exportar a Imprenta (PDF / CMYK)
1. **Generación del Arte:** Crea el archivo `.svg` aplicando composición visual de alta calidad.
2. **Tipografías:** Convierte los textos a curvas/contornos con `inkscape --export-text-to-path --export-plain-svg` antes de enviar a imprenta.
3. **Conversión a PDF CMYK:** Si el usuario solicita el archivo final listo para imprenta, ejecuta el script `scripts/rgb_to_cmyk.sh` dentro de esta skill (o `scripts/rgb_to_cmyk.sh` en la raíz del proyecto; requiere `inkscape` y `ghostscript`) para transformar el SVG a PDF en perfil CMYK.

## Calco y Vectorización Exacta de Imágenes
- Si el usuario proporciona una imagen (PNG, JPG, WebP) y pide calcarla o vectorizarla con fidelidad exacta:
  1. **Prohibido** intentar recrear las curvas manualmente escribiendo `<path>` a mano.
  2. Ejecuta siempre el script `python3 scripts/vectorizar.py <ruta_imagen> <salida.svg> <color|binary>` (disponible en la raíz de `scripts/` del proyecto o en `./scripts/vectorizar.py` dentro de esta skill).
  3. Una vez generado el `.svg` vectorizado, ábrelo o insértalo dentro del lienzo final con medidas en milímetros, sangrado de 3 mm y marcas de corte antes de convertirlo a PDF CMYK (o expórtalo a PNG a 300 DPI si es para DTF).
