#!/usr/bin/env python3
"""
make_banner.py - genera el banner del perfil de GitHub.

Estetica: terminal neon. Negro profundo, rojo neon (#ff2d55), wordmark condensado
de peso heavy, mono para los datos. Sin fuentes web: todo se rasteriza en local,
asi que el PNG se ve igual en cualquier lado.

Coordenadas: TODO el lienzo se razona en 1200x300 logicos y se multiplica por S
al dibujar. No mezclar unidades.

Uso:
    python3 tools/make_banner.py
Salida:
    assets/banner.png   (2400x600)
    assets/banner.svg   (fuente vectorial editable)
"""
import os
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

BG        = (6, 6, 9)
BG2       = (11, 11, 15)
NEON      = (255, 45, 85)
NEON_HOT  = (255, 122, 148)
NEON_DEEP = (150, 10, 32)
WHITE     = (236, 236, 240)
MUTED     = (132, 132, 146)

S = 2
LW, LH = 1200, 300          # lienzo logico
W, H = LW * S, LH * S       # lienzo fisico

# Rutas de fuentes del sistema (Linux). En otra maquina, ajustarlas a un
# condensed bold y a un mono de ancho fijo.
DISPLAY = "/usr/share/fonts/gsfonts/NimbusSansNarrow-Bold.otf"
MONO    = "/usr/share/fonts/TTF/DejaVuSansMono.ttf"


def F(path, size):
    return ImageFont.truetype(path, size * S)


def spacing(draw, xy, text, font, fill, track=0):
    """Texto con interletraje manual. xy en pixeles fisicos."""
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + track * S
    return x - xy[0]


def glow_layer(size, mask, radius, color, alpha):
    layer = Image.new("RGB", size, color)
    layer.putalpha(mask.filter(ImageFilter.GaussianBlur(radius)).point(lambda v: int(v * alpha)))
    return layer


def neon_text(base, xy, text, font, color=NEON, glow=20, strength=0.9, core=NEON_HOT):
    """Texto con halo neon: capas de desenfoque + nucleo solido."""
    mask = Image.new("L", base.size, 0)
    ImageDraw.Draw(mask).text(xy, text, font=font, fill=255)
    out = base
    for r, a in ((glow * S, strength * 0.30), (glow * 0.55 * S, strength * 0.45),
                 (glow * 0.22 * S, strength * 0.7)):
        out = Image.alpha_composite(out, glow_layer(base.size, mask, r, color, a))
    solid = Image.new("RGB", base.size, color)
    solid.putalpha(mask)
    out = Image.alpha_composite(out, solid)
    if core:
        hot = Image.new("RGB", base.size, core)
        hot.putalpha(mask)
        out = Image.alpha_composite(out, hot)
    return out


def outline_text(base, xy, text, font, color=NEON, width=2, glow=10, alpha=0.62):
    """Texto hueco: se calcula el contorno como (trazo - relleno)."""
    size = base.size
    glyph = Image.new("L", size, 0)
    ImageDraw.Draw(glyph).text(xy, text, font=font, fill=255)
    stroke = Image.new("L", size, 0)
    ImageDraw.Draw(stroke).text(xy, text, font=font, fill=0,
                                stroke_width=width * S, stroke_fill=255)
    ring = ImageChops.subtract(stroke, glyph)
    out = base
    for r, a in ((glow * S, 0.30), (glow * 0.45 * S, 0.45)):
        out = Image.alpha_composite(out, glow_layer(size, ring, r, color, a))
    solid = Image.new("RGB", size, color)
    solid.putalpha(ring.point(lambda v: int(v * alpha)))
    return Image.alpha_composite(out, solid)


def build_png():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)

    # ---------------------------------------------------------- fondo
    img = np.zeros((H, W, 3), np.float32)
    img[...] = BG
    for (cx, cy, rad, amt, col) in ((330, 120, 420, 0.32, NEON),
                                     (960, 80, 300, 0.16, NEON_DEEP)):
        r = np.sqrt((xx - cx * S) ** 2 + (yy - cy * S) ** 2) / (rad * S)
        g = np.clip(1 - r, 0, 1) ** 2.3
        img += np.array(col, np.float32) * (g * amt)[..., None]
    band = np.clip((yy - LH * 0.66 * S) / (LH * 0.34 * S), 0, 1) ** 2
    img += np.array((9, 9, 13), np.float32) * band[..., None]
    base = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")

    # ---------------------------------------------------------- grilla en perspectiva (solo abajo)
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grid)
    horizon = int(LH * 0.66 * S)
    for i in range(1, 22):
        t = i / 22
        y = horizon + int((H - horizon) * (t ** 2.4))
        gd.line([(0, y), (W, y)], fill=NEON + (int(30 * (1 - t) + 5),), width=S)
    vx = W / 2
    for i in range(-13, 14):
        gd.line([(vx + i * 30 * S, horizon), (vx + i * 330 * S, H)], fill=NEON + (13,), width=S)
    base = Image.alpha_composite(base, grid)

    # ---------------------------------------------------------- brackets de esquina
    hud = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hud)
    m, ln = 22 * S, 28 * S
    for (x, y, dx, dy) in ((m, m, 1, 1), (W - m, m, -1, 1),
                           (m, H - m, 1, -1), (W - m, H - m, -1, -1)):
        hd.line([(x, y), (x + dx * ln, y)], fill=NEON + (185,), width=2 * S)
        hd.line([(x, y), (x, y + dy * ln)], fill=NEON + (185,), width=2 * S)

    # ---------------------------------------------------------- linea de scan superior
    sy = int(34 * S)
    scan = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scan)
    sd.rectangle([0, sy, W, sy + S], fill=NEON + (24,))
    sd.rectangle([int(36 * S), sy, int(330 * S), sy + S], fill=NEON + (145,))
    base = Image.alpha_composite(base, scan)
    base = Image.alpha_composite(base, glow_layer((W, H), scan.split()[3], 10 * S, NEON, 0.5))

    # ---------------------------------------------------------- tipografia
    mono_lg = F(MONO, 17)
    mono_sm = F(MONO, 13)
    disp = F(DISPLAY, 94)
    disp2 = F(DISPLAY, 38)

    x0 = 52 * S

    # eyebrow con cursor de bloque
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    w = spacing(od, (x0, 52 * S), "~/kmodeexception", mono_lg, NEON + (235,), track=2.5)
    od.rectangle([x0 + w + 12 * S, 53 * S, x0 + w + 12 * S + 13 * S, 71 * S], fill=NEON + (235,))
    base = Image.alpha_composite(base, ov)

    # wordmark: KMODE solido + EXCEPTION en contorno
    base = neon_text(base, (x0 - 2 * S, 80 * S), "KMODE", disp, NEON, glow=18, strength=0.95)

    base = outline_text(base, (x0 + 2 * S, 166 * S), "EXCEPTION", disp2,
                         NEON, width=2, glow=11, alpha=0.72)

    # subtitulo
    sub = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    spacing(ImageDraw.Draw(sub), (x0 + 3 * S, 214 * S),
            "PYTHON / DJANGO / GODOT / LOCAL-FIRST AI",
            mono_sm, MUTED + (255,), track=1.6)
    base = Image.alpha_composite(base, sub)

    # ---------------------------------------------------------- divisor vertical
    div = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dvd = ImageDraw.Draw(div)
    dvd.rectangle([722 * S, 58 * S, 723 * S, 226 * S], fill=NEON + (60,))
    dvd.text((738 * S, 132 * S), "0x4B4D4F44", font=F(MONO, 11), fill=NEON + (120,))
    base = Image.alpha_composite(base, div)
    base = Image.alpha_composite(base, glow_layer((W, H), div.split()[3], 7 * S, NEON, 0.35))

    # ---------------------------------------------------------- panel HUD derecho
    px0, py0, px1, py1 = 790 * S, 52 * S, 1148 * S, 232 * S
    hd.rectangle([px0, py0, px1, py1], outline=NEON + (62,), width=2 * S)
    for (x, y, dx, dy) in ((px0, py0, 1, 1), (px1, py0, -1, 1),
                           (px0, py1, 1, -1), (px1, py1, -1, -1)):
        hd.line([(x, y), (x + dx * 20 * S, y)], fill=NEON + (210,), width=3 * S)
        hd.line([(x, y), (x, y + dy * 20 * S)], fill=NEON + (210,), width=3 * S)

    rows = [("LANG", "PY / DJ"), ("GAME", "GODOT 4.7"), ("AI", "LOCAL"), ("LICENSE", "AGPL-3.0")]
    ry = py0 + 22 * S
    for i, (k, v) in enumerate(rows):
        hd.text((px0 + 20 * S, ry), k, font=mono_sm, fill=MUTED + (255,))
        hd.text((px1 - 20 * S - hd.textlength(v, font=mono_sm), ry), v,
                font=mono_sm, fill=NEON + (255,))
        if i < len(rows) - 1:
            hd.line([(px0 + 20 * S, ry + 19 * S), (px1 - 20 * S, ry + 19 * S)],
                    fill=NEON + (38,), width=S)
        ry += 31 * S

    bx, by = px0 + 20 * S, py1 - 26 * S
    bw = (px1 - px0) - 40 * S
    hd.text((bx, by - 20 * S), "STATUS", font=mono_sm, fill=MUTED + (255,))
    hd.text((bx + bw - hd.textlength("BUILDING", font=mono_sm), by - 20 * S),
            "BUILDING", font=mono_sm, fill=NEON + (255,))
    hd.rectangle([bx, by, bx + bw, by + 5 * S], outline=NEON + (110,), width=S)
    hd.rectangle([bx + 2 * S, by + 2 * S, bx + bw * 0.72, by + 3 * S], fill=NEON + (235,))
    base = Image.alpha_composite(base, hud)

    # ---------------------------------------------------------- scanlines + viñeta + grano
    sl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sld = ImageDraw.Draw(sl)
    for y in range(0, H, 5 * S):
        sld.rectangle([0, y, W, y + S], fill=(0, 0, 0, 26))
    base = Image.alpha_composite(base, sl)

    arr = np.asarray(base.convert("RGB")).astype(np.float32)
    vig = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
    arr *= np.clip(1.05 - 0.40 * vig ** 2.0, 0.38, 1.05)[..., None]
    arr += np.random.default_rng(7).normal(0, 0.8, arr.shape).astype(np.float32)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")


SVG = """<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="300" viewBox="0 0 1200 300" role="img" aria-label="KmodeException">
  <defs>
    <radialGradient id="g1" cx="0.27" cy="0.40" r="0.42">
      <stop offset="0%" stop-color="#ff2d55" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#ff2d55" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="g2" cx="0.80" cy="0.27" r="0.32">
      <stop offset="0%" stop-color="#960a20" stop-opacity="0.20"/>
      <stop offset="100%" stop-color="#960a20" stop-opacity="0"/>
    </radialGradient>
    <filter id="neon" x="-30%" y="-50%" width="160%" height="200%">
      <feGaussianBlur stdDeviation="10" result="b1"/>
      <feGaussianBlur in="SourceGraphic" stdDeviation="3" result="b2"/>
      <feMerge><feMergeNode in="b1"/><feMergeNode in="b2"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
    <filter id="soft" x="-20%" y="-50%" width="140%" height="200%">
      <feGaussianBlur stdDeviation="5"/>
    </filter>
  </defs>
  <rect width="1200" height="300" fill="#060609"/>
  <rect width="1200" height="300" fill="url(#g1)"/>
  <rect width="1200" height="300" fill="url(#g2)"/>
  <g stroke="#ff2d55" stroke-opacity="0.09" fill="none">
    <path d="M0 198 H1200 M0 209 H1200 M0 222 H1200 M0 237 H1200 M0 254 H1200 M0 274 H1200 M0 297 H1200"/>
    <path d="M600 198 L-120 300 M645 198 L80 300 M690 198 L280 300 M735 198 L480 300
             M780 198 L680 300 M825 198 L880 300 M870 198 L1080 300 M915 198 L1280 300
             M960 198 L1480 300 M1005 198 L1680 300 M1050 198 L1880 300 M1095 198 L2080 300"/>
  </g>
  <g stroke="#ff2d55" stroke-opacity="0.7" stroke-width="2" fill="none">
    <path d="M22 22 h28 M22 22 v28"/><path d="M1178 22 h-28 M1178 22 v28"/>
    <path d="M22 278 h28 M22 278 v-28"/><path d="M1178 278 h-28 M1178 278 v-28"/>
  </g>
  <rect x="0" y="34" width="1200" height="1" fill="#ff2d55" fill-opacity="0.10"/>
  <rect x="36" y="34" width="294" height="1" fill="#ff2d55" fill-opacity="0.55" filter="url(#soft)"/>
  <text x="52" y="70" font-family="'Courier New',monospace" font-size="17" letter-spacing="3"
        fill="#ff2d55" fill-opacity="0.95">~/kmodeexception</text>
  <rect x="228" y="53" width="13" height="18" fill="#ff2d55" fill-opacity="0.95"/>
  <text x="50" y="160" font-family="Impact,'Arial Narrow','Helvetica Neue',sans-serif" font-size="94"
        letter-spacing="2" fill="#ff2d55" fill-opacity="0.9" filter="url(#neon)">KMODE</text>
  <text x="52" y="196" font-family="Impact,'Arial Narrow',sans-serif" font-size="38"
        fill="none" stroke="#ff2d55" stroke-opacity="0.5" stroke-width="1.4" letter-spacing="5">EXCEPTION</text>
  <text x="54" y="228" font-family="'Courier New',monospace" font-size="13" fill="#84848f" letter-spacing="2">PYTHON / DJANGO / GODOT / LOCAL-FIRST AI</text>
  <g>
    <rect x="790" y="52" width="358" height="162" fill="none" stroke="#ff2d55" stroke-opacity="0.25"/>
    <g stroke="#ff2d55" stroke-width="2.5" fill="none">
      <path d="M790 52 h20 M790 52 v20"/><path d="M1148 52 h-20 M1148 52 v20"/>
      <path d="M790 214 h20 M790 214 v-20"/><path d="M1148 214 h-20 M1148 214 v-20"/>
    </g>
    <g font-family="'Courier New',monospace" font-size="13">
      <text x="810" y="79" fill="#84848f">LANG</text>
      <text x="1128" y="79" fill="#ff2d55" text-anchor="end">PY / DJ</text>
      <text x="810" y="109" fill="#84848f">GAME</text>
      <text x="1128" y="109" fill="#ff2d55" text-anchor="end">GODOT 4.7</text>
      <text x="810" y="139" fill="#84848f">AI</text>
      <text x="1128" y="139" fill="#ff2d55" text-anchor="end">LOCAL</text>
      <text x="810" y="169" fill="#84848f">LICENSE</text>
      <text x="1128" y="169" fill="#ff2d55" text-anchor="end">AGPL-3.0</text>
      <text x="810" y="199" fill="#84848f">STATUS</text>
      <text x="1128" y="199" fill="#ff2d55" text-anchor="end">BUILDING</text>
    </g>
    <g stroke="#ff2d55" stroke-opacity="0.16">
      <path d="M810 90 H1128 M810 120 H1128 M810 150 H1128 M810 180 H1128"/>
    </g>
    <rect x="810" y="205" width="318" height="4" fill="none" stroke="#ff2d55" stroke-opacity="0.45"/>
    <rect x="811" y="206" width="228" height="2" fill="#ff2d55"/>
  </g>
  <g fill="#000" fill-opacity="0.10">
    <rect y="0" width="1200" height="1"/><rect y="4" width="1200" height="1"/><rect y="8" width="1200" height="1"/>
  </g>
</svg>
"""


def main():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(here, "assets")
    os.makedirs(out, exist_ok=True)
    img = build_png()
    img.convert("RGB").save(os.path.join(out, "banner.png"), "PNG", optimize=True, compress_level=9)
    with open(os.path.join(out, "banner.svg"), "w", encoding="utf-8") as fh:
        fh.write(SVG)
    print("assets/banner.png  ", img.size)
    print("assets/banner.svg")


if __name__ == "__main__":
    main()
