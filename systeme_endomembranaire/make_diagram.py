#!/usr/bin/env python3
"""Labeled diagram of the endomembrane system: each element is simply NAMED.
No descriptive text, no pathway arrows — only names of the compartments.
"""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "img", "components_diagram.png")

W, H = 685, 748
def f(sz, bold=False):
    dejavu = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{dejavu}", sz)

BG    = (11, 26, 51)
WHITE = (242, 247, 252)
CYAN  = (0, 200, 235)
VIOLET= (150, 130, 235)
MAGENTA= (210, 90, 160)
BLUE  = (90, 140, 215)
DEEP  = (27, 58, 107)

im = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(im, "RGBA")

def glow(cx, cy, r, color, alpha):
    for i in range(r, 0, -6):
        a = int(alpha * (1 - i / r) ** 2)
        d.ellipse([cx - i, cy - i, cx + i, cy + i], fill=(*color, a))

def label(x, y, s, font, color, align="left"):
    w = d.textlength(s, font=font)
    xx = x if align == "left" else x - w
    # subtle pill background
    pad = 6
    d.rounded_rectangle([xx - pad, y - pad, xx + w + pad, y + font.size + pad],
                        radius=8, fill=(10, 22, 44), outline=color, width=1)
    d.text((xx, y), s, font=font, fill=color)

# background glows (atmosphere only)
glow(110, 150, 120, CYAN, 38)
glow(430, 200, 130, VIOLET, 40)
glow(470, 510, 120, MAGENTA, 34)
glow(560, 260, 110, BLUE, 32)

# small title
t = "SYSTÈME ENDOMEMBRANAIRE"
d.text(((W - d.textlength(t, font=f(13, True))) / 2, 12), t,
       font=f(13, True), fill=(159, 216, 245))

# ---------- Nucleus (enveloppe nucléaire) ----------
nx, ny, nr = 95, 140, 44
d.ellipse([nx - nr, ny - nr, nx + nr, ny + nr], fill=DEEP, outline=BLUE, width=3)
d.ellipse([nx - nr + 5, ny - nr + 5, nx + nr - 5, ny + nr - 5], outline=BLUE, width=1)
for (dx, dy) in [(-16,-12),(10,-18),(18,6),(-10,14),(-20,6),(10,18)]:
    d.ellipse([nx+dx-2, ny+dy-2, nx+dx+2, ny+dy+2], fill=(127,179,232))
label(nx + nr + 8, ny - 14, "ENVELLOPPE NUCLEAIRE", f(11, True), CYAN)

# ---------- RER ----------
er_x0, er_x1 = 160, 410
for yy in [88, 110, 132]:
    d.rounded_rectangle([er_x0, yy, er_x1, yy + 16], radius=8,
                        fill=(35, 78, 130), outline=CYAN, width=2)
    for rx in range(er_x0 + 12, er_x1 - 8, 26):
        d.ellipse([rx, yy - 5, rx + 5, yy], fill=(255, 210, 122))
label(er_x0, 60, "RER", f(13, True), CYAN)

# ---------- REL ----------
for yy in [186, 208, 230]:
    d.rounded_rectangle([er_x0, yy, er_x1, yy + 12], radius=6,
                        fill=(46, 111, 168), outline=CYAN, width=2)
label(er_x0, 254, "REL", f(13, True), CYAN)

# ---------- Golgi ----------
gx, gy = 418, 120
for i, bw in enumerate([22, 20, 22, 20, 22]):
    col = VIOLET if i < 2 else (108, 90, 200) if i < 4 else CYAN
    d.rounded_rectangle([gx + i * 6, gy + i * 14, gx + i * 6 + bw, gy + i * 14 + 11],
                        radius=5, fill=col, outline=(200, 180, 255), width=1)
label(gx - 6, gy + 96, "APPAREIL DE GOLGI", f(11, True), VIOLET)

# ---------- vesicles / endosomes ----------
for (vx, vy, r) in [(400, 100, 7), (424, 132, 6), (440, 110, 7), (560, 470, 8)]:
    d.ellipse([vx - r, vy - r, vx + r, vy + r], fill=CYAN, outline=WHITE, width=1)
label(280, 360, "VÉSICULES ET ENDOSOMES", f(11, True), BLUE)

# ---------- lysosomes ----------
for (lx, ly, lr) in [(450, 500, 20), (520, 530, 22), (585, 492, 18)]:
    d.ellipse([lx - lr, ly - lr, lx + lr, ly + lr], fill=(90, 40, 78),
              outline=MAGENTA, width=2)
    d.ellipse([lx - lr + 4, ly - lr + 4, lx + lr - 4, ly + lr - 4],
              outline=MAGENTA, width=1)
label(420, 566, "LYSOSOMES", f(11, True), MAGENTA)

# ---------- membrane plasmique ----------
mp_x = 628
pts = [(mp_x, 70)]
for yy in range(70, 690, 14):
    pts.append((mp_x + (6 if yy % 28 == 0 else -6), yy))
d.line(pts, fill=BLUE, width=3)
label(546, 44, "MEMBRANE PLASMIQUE", f(11, True), BLUE, align="right")

im.save(OUT, quality=95)
print("diagramme généré:", OUT, im.size)
