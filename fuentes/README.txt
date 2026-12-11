FUENTES OFL DEL TALLER (para Inkscape / Python / Corel / Illustrator)
=======================================================================

Estas 18 tipografias (licencia abierta SIL Open Font License) se usan en los
disenos de copas, frascos, bodies, remeras y nombres personalizados.

IMPORTANTE: Si vas a abrir SVG con texto editable o correr scripts Python que
convierten texto a curvas con Inkscape, instala primero estas fuentes en tu PC.
(Los SVG finales entregados para imprenta ya tienen el texto convertido a
curvas <path>, pero tener las fuentes instaladas permite generar nuevos pedidos
con nombres distintos).

1. LINUX (Ubuntu / Debian / Arch / Mint)
----------------------------------------
Copia todos los archivos .ttf y .otf a ~/.local/share/fonts/ y refresca la cache:

  mkdir -p ~/.local/share/fonts
  cp *.ttf *.otf ~/.local/share/fonts/
  fc-cache -fv

2. WINDOWS 10 / 11
------------------
1. Abre esta carpeta `fuentes/`.
2. Selecciona todos los archivos `.ttf` y `.otf` (Ctrl + A, deseleccionando este README.txt).
3. Clic derecho -> "Instalar" (o "Instalar para todos los usuarios").

3. macOS
--------
1. Selecciona todos los archivos `.ttf` y `.otf`.
2. Doble clic para abrirlos en "Catalogo Tipografico" (Font Book) -> "Instalar tipo de letra".
