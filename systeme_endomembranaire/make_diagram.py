#!/usr/bin/env python3
"""Reconstruct a labeled diagram of the endomembrane system:
compartments (nucleus envelope, RER, REL, Golgi, lysosomes, vesicles/endosomes)
with the protein pathway relations (RE -> Golgi -> plasma membrane, lysosomes).
"""
import os
from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "img", "components_diagram.png")

W, H = 685, 748
FR = "DejaVuSans"
FB = "DejaVuSans-Bold"
def f(sz, bold=False):
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{FB if bold else FR}.ttf", sz)

# palette
BG      = (11, 26, 51)
WHITE   = (242, 247, 252)
SOFT    = (198, 216, 238)
CYAN    = (0, 183, 227)
CYAN_D  = (0, 119, 182)
VIOLET  = (106, 79, 184)
MAGENTA = (194, 75, 138)
BLUE    = (74, 123, 200)
DEEP    = (27, 58, 107)
GOLD    = (255, 210, 122)

im = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(im, "RGBA")

def glow(cx, cy, r, color, alpha):
    for i in range(r, 0, -6):
        a = int(alpha * (1 - i / r) ** 2)
        d.ellipse([cx - i, cy - i, cx + i, cy + i], fill=(*color, a))

def wrap(text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw:
            cur = t
        else:
            if cur: lines.append(cur)
            cur = w
    if cur: lines.append(cur)
    return lines

def text(x, y, s, font, color, maxw=None, align="left"):
    if maxw:
        lines = wrap(s, font, maxw)
    else:
        lines = [s]
    for ln in lines:
        w = d.textlength(ln, font=font)
        if align == "left":
            xx = x
        elif align == "center":
            ref = maxw if maxw else W
            xx = x + (ref - w) / 2
        else:
            xx = x - w
        d.text((xx, y), ln, font=font, fill=color)
        y += font.size + 3
    return y

def arrow(p1, p2, color, width=3, head=9):
    d.line([p1, p2], fill=color, width=width)
    import math
    x1, y1 = p1; x2, y2 = p2
    ang = math.atan2(y2 - y1, x2 - x1)
    for da in (math.radians(150), math.radians(-150)):
        d.line([(x2, y2), (x2 + head * math.cos(ang + da), y2 + head * math.sin(ang + da))],
               fill=color, width=width)

# ---------- background glows ----------
glow(95, 120, 110, CYAN, 40)
glow(470, 230, 120, VIOLET, 42)
glow(480, 500, 110, MAGENTA, 36)
glow(630, 300, 110, BLUE, 34)

# ---------- title ----------
text(W // 2, 12, "SYSTÈME ENDOMEMBRANAIRE — COMPOSANTS ET RELATIONS",
     f(13, True), (159, 216, 245), align="center")

# ---------- nucleus ----------
nx, ny, nr = 95, 120, 46
d.ellipse([nx - nr, ny - nr, nx + nr, ny + nr], fill=DEEP, outline=BLUE, width=3)
d.ellipse([nx - nr + 5, ny - nr + 5, nx + nr - 5, ny + nr - 5], outline=BLUE, width=1)
# chromatin dots
for (dx, dy) in [(-18,-12),(8,-20),(20,6),(-10,14),(-24,8),(12,20),(-4,-2),(2,-26),(-22,-2)]:
    d.ellipse([nx+dx-2, ny+dy-2, nx+dx+2, ny+dy+2], fill=(127, 179, 232))
# continuity arrow nucleus -> ER
arrow((nx + nr + 2, ny - 4), (nx + nr + 34, ny - 4), CYAN, 2, 7)
text(nx + nr + 4, ny - 22, "continuité", f(8), CYAN)

# ---------- ER (RER + REL) ----------
er_x0, er_x1 = 150, 405
# RER cisternae (upper) with ribosome dots
for i, yy in enumerate([88, 112, 136]):
    d.rounded_rectangle([er_x0, yy, er_x1, yy + 16], radius=8,
                        fill=(35, 78, 130), outline=CYAN_D, width=2)
    for rx in range(er_x0 + 12, er_x1 - 8, 26):
        d.ellipse([rx, yy - 5, rx + 5, yy], fill=GOLD)   # ribosomes
text(er_x0, 58, "RER", f(12, True), WHITE)
text(er_x0 + 30, 58, "synthèse des protéines destinées à être exportées ou intégrées aux membranes",
     f(8.5), SOFT, maxw=250)
# REL tubules (lower)
for yy in [176, 200, 224]:
    d.rounded_rectangle([er_x0, yy, er_x1, yy + 12], radius=6,
                        fill=(46, 111, 168), outline=CYAN_D, width=2)
text(er_x0, 246, "REL", f(12, True), WHITE)
text(er_x0 + 30, 246, "synthèse des lipides, détoxification et stockage du calcium",
     f(8.5), SOFT, maxw=250)

# ---------- Golgi ----------
gx, gy = 405, 150
bars = [(0, 22), (6, 20), (12, 22), (18, 20), (24, 22)]
for i, (off, bw) in enumerate(bars):
    col = VIOLET if i < 2 else (108, 90, 200) if i < 4 else CYAN_D
    d.rounded_rectangle([gx + off, gy + i * 14, gx + off + bw, gy + i * 14 + 11],
                        radius=5, fill=col, outline=(200, 180, 255), width=1)
# curved feel: small offsets
text(gx - 6, gy + 92, "APPAREIL DE GOLGI", f(12, True), WHITE)
text(gx - 6, gy + 108, "modification, maturation et tri des protéines et des lipides",
     f(8.5), SOFT, maxw=180)

# ---------- vesicles between ER and Golgi ----------
for (vx, vy, r) in [(398, 100, 7), (412, 120, 6), (424, 140, 7), (436, 96, 6)]:
    d.ellipse([vx - r, vy - r, vx + r, vy + r], fill=CYAN, outline=WHITE, width=1)

# ---------- plasma membrane (right) ----------
mp_x = 628
pts = [(mp_x, 55)]
for yy in range(55, 690, 14):
    pts.append((mp_x + (6 if yy % 28 == 0 else -6), yy))
d.line(pts, fill=BLUE, width=3)
text(540, 42, "MEMBRANE PLASMIQUE", f(10, True), WHITE, align="center")

# ---------- arrows : pathway ----------
# ER -> Golgi (vesicles)
arrow((405, 100), (405, 150), CYAN, 3, 9)
text(412, 108, "vésicules COPII", f(8), CYAN)
# Golgi -> membrane (secretion)
arrow((gx + 52, gy + 10), (mp_x - 6, 120), CYAN, 3, 9)
text(486, 78, "sécrétion", f(8), CYAN)
# Golgi -> lysosome
arrow((gx + 18, gy + 95), (gx + 18, 452), MAGENTA, 3, 9)
text(gx + 24, 330, "tri (M6P)", f(8), MAGENTA)
# membrane -> endosome -> lysosome (endocytosis)
arrow((mp_x - 8, 520), (548, 488), MAGENTA, 3, 9)
text(556, 506, "endocytose", f(8), MAGENTA)

# ---------- lysosomes ----------
for (lx, ly, lr) in [(450, 470, 20), (520, 500, 22), (585, 458, 18)]:
    d.ellipse([lx - lr, ly - lr, lx + lr, ly + lr], fill=(90, 40, 78),
              outline=MAGENTA, width=2)
    d.ellipse([lx - lr + 4, ly - lr + 4, lx + lr - 4, ly + lr - 4],
              outline=MAGENTA, width=1)
text(398, 545, "LYSOSOMES", f(12, True), WHITE)
text(398, 561, "digestion des déchets, des microbes et des organites usés",
     f(8.5), SOFT, maxw=200)

# ---------- vesicles/endosomes label ----------
text(296, 380, "VÉSICULES ET ENDOSOMES", f(12, True), WHITE)
text(296, 396, "transport des molécules d'un compartiment à l'autre et tri après endocytose",
     f(8.5), SOFT, maxw=230)
# small endosome near membrane
d.ellipse([606, 500, 622, 516], fill=CYAN, outline=WHITE, width=1)

# ---------- main pathway footer ----------
d.rounded_rectangle([24, 648, W - 24, 736], radius=12, fill=(16, 38, 74),
                    outline=CYAN, width=2)
text(40, 660, "VOIE PRINCIPALE : RÉTICULUM ENDOPLASMIQUE → APPAREIL DE GOLGI → MEMBRANE PLASMIQUE",
     f(10, True), (159, 216, 245))
text(40, 684, "les lysosomes reçoivent le matériel de l'extérieur (endocytose) et de l'intérieur (autophagie)",
     f(9), SOFT)

im.save(OUT, quality=95)
print("diagramme généré:", OUT, im.size)
