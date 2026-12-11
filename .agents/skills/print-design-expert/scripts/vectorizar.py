#!/usr/bin/env python3
import shutil
import subprocess
import sys
from pathlib import Path

if len(sys.argv) < 3:
    print("Uso: python3 vectorizar.py <imagen_entrada> <salida.svg> [color|binary]")
    sys.exit(1)

input_path = sys.argv[1]
output_path = sys.argv[2]
mode = sys.argv[3] if len(sys.argv) > 3 else "color"
clustering = "bw" if mode == "binary" else "color-cluster"

vtracer_bin = shutil.which("vtracer") or str(Path.home() / ".local" / "bin" / "vtracer")

subprocess.run(
    [
        vtracer_bin,
        "--input", input_path,
        "--output", output_path,
        "--clustering", clustering,
        "--hierarchical", "stacked",
        "--mode", "spline",
        "--filter-speckle", "4",
        "--color-precision", "6",
        "--path-precision", "3",
        "--optimize", "2",
    ],
    check=True,
)
print(f"Vectorizado exacto guardado en: {output_path}")
