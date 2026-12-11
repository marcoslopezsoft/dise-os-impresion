# Guía Rápida del Taller de Diseños DTF (`LEEME-HERMANO.md`)

Esta carpeta tiene **todos los pedidos organizados por fecha**, las **planchas listas para mandar a imprenta**, los **diseños sueltos (PNG 300 DPI y SVG)**, las **referencias originales de los clientes**, las **fuentes** y las **instrucciones listas para usar con IA (Antigravity y Claude Code)**.

---

## 1. Cómo está organizada esta carpeta

```text
diseños-impresion/
├── pedidos/                     <- Todos los pedidos ordenados del más viejo al más nuevo
│   └── YYYY-MM-DD_nombre/
│       ├── planchas/            <- Archivos finales listos para enviar a la imprenta
│       ├── diseños/             <- Piezas individuales (PNG 300 DPI, SVG editables, masters HD)
│       └── referencias/         <- Fotos/capturas originales del cliente (NO borrar ni pisar)
├── scripts/
│   ├── hd_matte.py              <- Motor de recorte limpio HD sin halos blancos
│   ├── vectorizar.py            <- Calco automático de imágenes a SVG (vtracer)
│   ├── rgb_to_cmyk.sh           <- Conversión SVG a PDF CMYK para imprenta gráfica
│   └── historico/               <- Scripts de pedidos anteriores (sirven de plantilla)
├── fuentes/                     <- 18 tipografías OFL usadas en los diseños + README.txt
├── .agents/skills/              <- Skills automáticas para Antigravity
├── .claude/skills/              <- Skills automáticas para Claude Code
├── AGENTS.md                    <- Reglas automáticas para Antigravity
├── CLAUDE.md                    <- Reglas automáticas para Claude Code
├── CONTEXT.md                   <- Bitácora técnica completa del taller
└── LEEME-HERMANO.md             <- Esta guía
```

---

## 2. Qué instalar la primera vez en tu PC

Antes de pedirle a Antigravity o Claude Code que genere diseños o planchas, instala estas herramientas gratuitas y las fuentes de `fuentes/`:

### A. Linux (Ubuntu / Debian / Mint)
```bash
sudo apt update
sudo apt install -y python3 python3-pip inkscape potrace imagemagick ghostscript
pip3 install --user pillow numpy
```
*(Si usas Arch/Manjaro: `sudo pacman -S python python-pillow python-numpy inkscape potrace imagemagick ghostscript`)*

**Instalar `vtracer` (opcional, para calcar ilustraciones a color):**
Descarga el binario de [github.com/visioncortex/vtracer/releases](https://github.com/visioncortex/vtracer/releases) o instala con Cargo (`cargo install vtracer`) y asegúrate de que quede en el `PATH` (por ejemplo `~/.local/bin/vtracer`).

**Instalar las fuentes del taller:**
```bash
mkdir -p ~/.local/share/fonts
cp fuentes/*.ttf fuentes/*.otf ~/.local/share/fonts/
fc-cache -fv
```

### B. Windows 10 / 11 (recomendado usar WSL Ubuntu, o Python + herramientas nativas)
1. Instala **Python 3** (marca *"Add Python to PATH"*) y ejecuta en PowerShell: `pip install pillow numpy`.
2. Instala **Inkscape**, **ImageMagick**, **Ghostscript** y **Potrace** (agregándolos al `PATH`), o usa **WSL (Ubuntu)** con los comandos de Linux de arriba.
3. Abre la carpeta `fuentes/`, selecciona los `.ttf` y `.otf`, clic derecho → **Instalar**.

### C. macOS (con Homebrew)
```bash
brew install python inkscape potrace imagemagick ghostscript
pip3 install pillow numpy
```
Luego abre `fuentes/` y haz doble clic en los archivos de fuente → **Instalar tipo de letra**.

---

## 3. Cómo trabajar con IA (Antigravity o Claude Code)

### Opción A: Con **Antigravity**
1. Abre esta carpeta (`diseños-impresion/`) como workspace en Antigravity.
2. Automáticamente lee `AGENTS.md`, `CONTEXT.md` y las skills en `.agents/skills/` (`dtf-graphic-design` y `print-design-expert`).
3. Si una imagen del cliente está borrosa o con marca de agua, Antigravity además puede usar su subagente `image-generator` para regenerarla en HD antes de recortarla o vectorizarla.

### Opción B: Con **Claude Code**
1. Abre una terminal dentro de esta carpeta (`cd diseños-impresion`) y ejecuta:
   ```bash
   claude
   ```
2. Automáticamente lee `CLAUDE.md` y las skills en `.claude/skills/` (`dtf-graphic-design` y `print-design-expert`).
3. Si llega una foto muy borrosa que no se puede vectorizar directo, pídele a Claude el prompt para generarla en HD con fondo blanco puro (por ejemplo en Gemini / Nano Banana), la guardas en `masters-hd/` y Claude la recorta y arma la plancha.

---

## 4. Prompts listos para copiar y pegar

Cuando te llegue un pedido nuevo:
1. Crea una carpeta nueva por fecha, por ejemplo: `pedidos/2026-12-15_cliente-camisetas/referencias/`
2. Mete ahí las fotos o capturas de WhatsApp del cliente.
3. Pégale a Antigravity o Claude uno de estos mensajes:

- **Pedido completo DTF Textil:**
  > Tengo un pedido nuevo en `pedidos/2026-12-15_cliente-camisetas/referencias/`. Léelas, dime qué medidas ves o si falta algún dato, prepara los PNG a 300 DPI sin fondo (sin halos blancos) y ármame la plancha DTF Textil de 57x100cm máx.

- **Pedido DTF UV (tazas / copas / platos):**
  > Tengo un pedido DTF UV en `pedidos/2026-12-15_tazas-egresados/referencias/`. Arma las piezas en 300 DPI y empaquétalas en plancha DTF UV de 50x57cm mínimo (o 50x100cm si hace falta).

- **Cambiar un nombre o medida de un pedido ya hecho:**
  > Toma el diseño de `pedidos/2026-11-30_a_12-01_egresados-platos-bodies-epes57/diseños/egresados-2026-copas-frascos/`, créame una copia con el nombre "Sofía Gómez" en 4.5x8.5 cm, verifica que el SVG tenga textos en curvas y guárdalo en un pedido nuevo con la fecha de hoy.

- **Revisar si un PNG tiene halos antes de mandar a imprimir:**
  > Revisa este PNG sobre fondo oscuro (`#181A1D`) con zoom y dime si tiene bordes blancos o restos de fondo antes de mandarlo a la imprenta.

---

## 5. Reglas rápidas de la imprenta (para no gastar de más ni que lo rechacen)

- **DTF Textil (remeras, bodies, gorras, pilusos):**
  - Ancho fijo: **`57 cm`**.
  - Medio metro: **`57 × 50 cm`** | Plancha completa: **máximo `57 × 100 cm`** por archivo.
  - Todo PNG debe ir en **300 DPI**, modo **RGBA**, fondo transparente.
- **DTF UV (tazas, copas, vasos, platos, globos):**
  - Ancho fijo: **`50 cm`**.
  - **Alto mínimo obligatorio: `57 cm`** (`50 × 57 cm`), aunque sobre espacio transparente abajo. Plancha completa: **`50 × 100 cm`**.
- **Nunca toques los archivos de `referencias/`** y si ves blanco dentro de un escudo, dientes, barbas o remera blanca en el diseño, **NO hay que borrarlo** (ese blanco es el que imprime la tinta blanca DTF).

---

## 6. Índice de los 8 pedidos históricos en `pedidos/`

| Fecha | Carpeta | Qué contiene | Dónde están las planchas listas |
| :--- | :--- | :--- | :--- |
| **2026-11-15 al 17** | `pedidos/2026-11-15_a_17_tanda-1-liborsi-hcf-navidad/` | El Bicho de Liborsi (remera/gorra/piluso), Chomba HCF + nombres, La Magia Polirubro, Araña/telaraña, Sanatorio Formosa, Graduación, Vajilla navideña Freepik | `planchas/` (`57×100` y `57×180 cm`) |
| **2026-11-23 al 24** | `pedidos/2026-11-23_a_24_tanda-2-escuelita-fridoc-aguas-uv/` | Escuelita Bíblica + 18 nombres, FRIDOC AIR, Aguas de Formosa (camiones VW/Iveco, engranajes, mecánica), Bodies Navidad, Los Redondos, Tazas Flork/Snoopy/Homero, Copas y Platos | `planchas/DTF-TEXTIL/` (3 partes) y `planchas/DTF-UV/` (`50×57 cm`) |
| **2026-11-26 al 27** | `pedidos/2026-11-26_a_27_selena-aguas-vialidad-futbol/` | Colección SVGs "Selena, la Odontóloga" (7 piezas), AF Aguas de Formosa Mecánica, Vialidad Nacional B95B, Jagger/Boca, Montiel River `09/12/18` + escudo | `planchas/DTF-TEXTIL/` (`plancha-1-de-2` y `plancha-2-de-2` de `57×100 cm`) |
| **2026-11-30** | `pedidos/2026-11-30_globos-sigue-tus-suenos/` | Diseño para globos burbuja de `23 cm` ("Sigue tus sueños" + birrete en `13,5×11,3 cm`, 30 uds) | `planchas/DTF-TEXTIL-1m/` (`57×100 cm`) o `planchas/DTF-UV-50x57/` (2 paños) |
| **2026-11-30 al 12-01** | `pedidos/2026-11-30_a_12-01_egresados-platos-bodies-epes57/` | Egresados/Promo 2026 copas y frascos, 4 retratos copa (sketch y originales), Platos navideños `27 cm` + 39 stickers, Bodies Simón/Dante/Bruno/Bianca + ositos + Escudo EPES Nº 57 | `planchas/DTF-UV/` (`50×100` y `50×57 cm`) y `planchas/DTF-TEXTIL/` (`57×50 cm`) |
| **2026-12-04** | `pedidos/2026-12-04_pedido-textil-y-uv/` | Camión Iveco patente pixelada, Prevención/El Sitio, Mateo Construcciones, Bodies Ho Ho Ho + nombres, Graduación, Fútbol Mamá Noah/Lautaro, Profe foto, Maradona, Callejeros; UV: Taza Abuelita Ramona, 5 copas Promo, 9 tazas Superhéroes, 5 stickers Marvel | `planchas/DTF-TEXTIL/` (3 archivos `<= 1 m`) y `planchas/DTF-UV/` (`50×57 cm`) |
| **2026-12-08** | `pedidos/2026-12-08_pedido-xparty-vialidad-bodies/` | Manga `X PARTY CLUB`, nombres Federico/Morena, Vialidad Nacional sin `B95B`, 12 bodies `13/15/18 cm` | `planchas/DTF-TEXTIL/` (completa `57×100 cm` y opción `57×50 cm`) |
| **2026-12-10** | `pedidos/2026-12-10_pedido-profe-manos-melody-adidas/` | Familia de la profe (8 uds), Manos entrelazadas, Melody Oriana, Emily blanco, Alanna negro 3 cm, Collage 20 Adidas (`28×27 cm`) | `planchas/DTF-TEXTIL/` (`57×100 cm`, 13 uds) |
