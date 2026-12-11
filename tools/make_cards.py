#!/usr/bin/env python3
"""
make_cards.py - genera los recursos graficos del README del perfil.

GitHub elimina los atributos style del HTML en los README, asi que toda la
estetica (negro + rojo neon) tiene que viajar en imagenes. Este script genera:

    assets/terminal.png   tarjeta de terminal (2000x740)
    assets/rule.png       regla divisoria con nodo neon (2400x22)

Aqui todo se razona en PIXELES FISICOS: no hay escala implicita.
"""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BG      = (10, 10, 12)
BG_SOFT = (17, 17, 21)
NEON    = (255, 45, 85)
NEON_HOT= (255, 122, 148)
WHITE   = (228, 228, 233)
MUTED   = (128, 128, 142)
LINE    = (48, 48, 56)

MONO = "/usr/share/fonts/TTF/DejaVuSansMono.ttf"


def F(size):
    return ImageFont.truetype(MONO, size)


def terminal(w=2000, h=740):
    """Tarjeta de terminal: barra de titulo + consola con prompt rojo."""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = 16
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=BG)

    # barra de titulo
    bar_h = 92
    d.rounded_rectangle([0, 0, w - 1, bar_h * 2], radius=r, fill=BG_SOFT)
    d.rectangle([0, bar_h, w, bar_h + 40], fill=BG_SOFT)
    d.line([(0, bar_h), (w, bar_h)], fill=LINE, width=2)
    for i, col in enumerate([NEON, (198, 30, 62), (118, 18, 38)]):
        cx = 48 + i * 40
        d.ellipse([cx, bar_h // 2 - 13, cx + 26, bar_h // 2 + 13], fill=col)
    d.rectangle([210, bar_h // 2 - 14, 238, bar_h // 2 + 14], fill=NEON)
    d.text((258, bar_h // 2 - 22), "kmode ~ zsh", font=F(30), fill=MUTED)

    # consola
    mono, mono_s = F(44), F(40)
    x, y, lh = 80, bar_h + 56, 60

    def cmd(prompt, text):
        nonlocal y
        d.text((x, y), prompt, font=mono, fill=NEON)
        d.text((x + mono.getlength(prompt), y), text, font=mono, fill=WHITE)
        y += lh

    def body(text, col=MUTED, indent=16):
        nonlocal y
        d.text((x + indent, y), text, font=mono_s, fill=col)
        y += lh

    cmd("$ ", "whoami")
    body("Luis Mansilla - backend y tooling.", WHITE)
    body("Construyo software que se puede instalar, auditar y hostear")
    body("sin depender de un tercero.")
    y += 12
    cmd("$ ", "stack --short")
    body("python  django  htmx  postgres  redis  godot  linux  docker")
    y += 12
    cmd("$ ", "currently")
    body("saas AGPL  ·  juegos procedurales  ·  IA local  ·  riesgo cuantificado", NEON_HOT)

    # cursor de bloque
    d.rectangle([x + 16, y - 8, x + 16 + 26, y + 42], fill=NEON)

    # borde neon por encima
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=r, outline=NEON, width=3)

    # halo
    glow = img.filter(ImageFilter.GaussianBlur(14))
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out.paste(glow, (0, 0), glow)
    return Image.alpha_composite(out, img)


def rule(w=2400, h=22):
    """Regla horizontal: linea con nodo neon que se apaga hacia los bordes."""
    arr = np.zeros((h, w, 4), np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    cx = int(w * 0.30)
    prof = np.exp(-((xx - cx) ** 2) / (2 * (w * 0.17) ** 2))
    line_y = h // 2
    band = np.clip(1 - np.abs(yy - line_y) / 3.4, 0, 1)
    a = prof * band
    arr[..., 0] = NEON[0] * a
    arr[..., 1] = NEON[1] * a
    arr[..., 2] = NEON[2] * a
    arr[..., 3] = a * 235
    img = Image.fromarray(arr.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(img)
    d.rectangle([cx - 56, line_y - 3, cx + 56, line_y + 3], fill=NEON_HOT + (255,))
    return img


def main():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(here, "assets")
    os.makedirs(out, exist_ok=True)
    terminal().save(os.path.join(out, "terminal.png"), "PNG", optimize=True)
    rule().save(os.path.join(out, "rule.png"), "PNG", optimize=True)
    for f in ("terminal.png", "rule.png"):
        p = os.path.join(out, f)
        print("assets/" + f, Image.open(p).size, os.path.getsize(p) // 1024, "KB")


if __name__ == "__main__":
    main()
