#!/usr/bin/env bash
# Uso: ./rgb_to_cmyk.sh entrada.svg salida_cmyk.pdf

INPUT_SVG="$1"
TEMP_PDF="/tmp/temp_print_rgb.pdf"
OUTPUT_PDF="$2"

if [ -z "$INPUT_SVG" ] || [ -z "$OUTPUT_PDF" ]; then
  echo "Uso: $0 <archivo.svg> <salida_cmyk.pdf>"
  exit 1
fi

inkscape "$INPUT_SVG" --export-type=pdf --export-dpi=300 --export-filename="$TEMP_PDF"

gs -dSAFER -dBATCH -dNOPAUSE -dNOCACHE \
   -sDEVICE=pdfwrite \
   -sColorConversionStrategy=CMYK \
   -dProcessColorModel=/DeviceCMYK \
   -sOutputFile="$OUTPUT_PDF" \
   "$TEMP_PDF"

rm -f "$TEMP_PDF"
echo "PDF CMYK generado en: $OUTPUT_PDF"
