#!/usr/bin/env python3
"""Reconstruct the endomembrane diagram in the hand-drawn style of the reference:
cream background, organic blobs, dark green-gray strokes, beige-green fills.
Only element NAMES as labels (no descriptive text).
"""
import os, math, random
from PIL import Image, ImageDraw, ImageFont

random.seed(2026)
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "img", "components_diagram.png")

W, H = 685, 748
def font(sz, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}", sz)

# ---- palette du style référence ----
BG    = (247, 239, 228)   # crème
STROKE= (108, 130, 114)   # vert-gris foncé (trait)
FILL  = (174, 182, 169)   # beige vert-gris (remplissage)
FILL2 = (188, 196, 184)   # variante plus claire
DARK  = (90, 110, 96)     # texte

im = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(im, "RGBA")

def wobbly_ellipse(cx, cy, rx, ry, amp=2.0, pts=72, seed=None):
    """Organic hand-drawn ellipse: radius jittered with sines."""
    s = random.Random(seed) if seed is not None else random
    pts_out = []
    for i in range(pts):
        t = 2 * math.pi * i / pts
        jx = 1 + 0.035 * math.sin(t * 3 + (seed or 0)) + s.uniform(-0.02, 0.02)
        jy = 1 + 0.035 * math.sin(t * 2.5 + (seed or 0) + 1.7) + s.uniform(-0.02, 0.02)
        pts_out.append((cx + rx * jx * math.cos(t), cy + ry * jy * math.sin(t)))
    return pts_out

def stroke_poly(pts, color, width=3):
    w = max(1, int(round(width)))
    d.line(pts, fill=color, width=w, joint="curve")
    # petit pinceau trembloté pour le look manuscrit
    for (x, y) in pts[::6]:
        d.ellipse([x - w/2, y - w/2, x + w/2, y + w/2], fill=color)

def fill_poly(pts, color, alpha=220):
    d.polygon(pts, fill=(*color, alpha), outline=None)

def wobbly_rounded_rect(x0, y0, x1, y1, r, amp=2.0, seed=None):
    """Organic rounded rectangle as a polygon."""
    s = random.Random(seed)
    pts = []
    def arc(cx, cy, a0, a1, rr):
        steps = int((a1 - a0) / 0.12)
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / max(steps, 1)
            j = 1 + s.uniform(-0.03, 0.03)
            pts.append((cx + rr * j * math.cos(t), cy + rr * j * math.sin(t)))
    # top edge left->right
    pts.append((x0 + r, y0))
    arc(x1 - r, y0 + r, -math.pi/2, 0, r)
    pts.append((x1, y0 + r + 1))
    pts.append((x1, y1 - r))
    arc(x1 - r, y1 - r, 0, math.pi/2, r)
    pts.append((x1 - r - 1, y1))
    pts.append((x0 + r + 1, y1))
    arc(x0 + r, y1 - r, math.pi/2, math.pi, r)
    pts.append((x0, y1 - r - 1))
    pts.append((x0, y0 + r))
    arc(x0 + r, y0 + r, math.pi, 3*math.pi/2, r)
    pts.append((x0 + r + 1, y0))
    return pts

def label(x, y, s, sz=13, color=DARK, bold=True, rot=0, align="left"):
    f = font(sz, bold)
    w = d.textlength(s, font=f)
    # léger tremblement du texte manuscrit
    jx, jy = random.uniform(-1, 1), random.uniform(-1, 1)
    xx = x if align == "left" else x - w
    txt = Image.new("RGBA", (int(w) + 14, sz + 10), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt)
    td.text((6 + jx, 4 + jy), s, font=f, fill=(*color, 255))
    if rot:
        txt = txt.rotate(rot, resample=Image.BICUBIC, expand=True)
    im.paste(txt, (int(xx) - 3, int(y) - 3), txt)

def hand_line(p1, p2, color, width=2.5, seed=None):
    """Jittered hand-drawn line (two passes for a slightly imperfect look)."""
    s = random.Random(seed)
    x1, y1 = p1; x2, y2 = p2
    n = 24
    pts = []
    for i in range(n + 1):
        t = i / n
        jx = s.uniform(-1.2, 1.2)
        jy = s.uniform(-1.2, 1.2)
        pts.append((x1 + (x2 - x1) * t + jx, y1 + (y2 - y1) * t + jy))
    stroke_poly(pts, color, width)

# ---------- texture papier subtile ----------
for _ in range(2600):
    x, y = random.randint(0, W - 1), random.randint(0, H - 1)
    v = random.randint(235, 252)
    d.point((x, y), fill=(v, v - 6, v - 12))

# ---------- titre manuscrit ----------
label(W // 2, 10, "SYSTÈME ENDOMEMBRANAIRE", 15, color=STROKE, align="center")

# ---------- enveloppe nucléaire (noyau) ----------
nucl = wobbly_ellipse(98, 140, 46, 44, seed=3)
fill_poly(nucl, FILL2)
stroke_poly(nucl, STROKE, 3)
inner = wobbly_ellipse(98, 140, 34, 32, seed=4)
stroke_poly(inner, STROKE, 1.5)
label(98 + 62, 118, "ENVELOPPE NUCLEAIRE", 11, color=DARK, rot=random.uniform(-1.5, 1.5))

# ---------- RER ----------
erx0, erx1 = 175, 405
for yy, seed in [(90, 11), (112, 12), (134, 13)]:
    rr = wobbly_rounded_rect(erx0, yy, erx1, yy + 17, 9, seed=seed)
    fill_poly(rr, FILL)
    stroke_poly(rr, STROKE, 2.5)
    # ribosomes (petits points)
    for rx in range(erx0 + 16, erx1 - 8, 26):
        d.ellipse([rx, yy - 4, rx + 5, yy + 1], fill=STROKE)
label(erx0, 62, "RER", 14, color=DARK, rot=random.uniform(-1.5, 1.5))

# ---------- REL ----------
for yy, seed in [(186, 21), (208, 22), (230, 23)]:
    rr = wobbly_rounded_rect(erx0, yy, erx1, yy + 13, 7, seed=seed)
    fill_poly(rr, FILL)
    stroke_poly(rr, STROKE, 2.5)
label(erx0, 256, "REL", 14, color=DARK, rot=random.uniform(-1.5, 1.5))

# ---------- appareil de Golgi ----------
gx, gy = 415, 120
for i, bw in enumerate([24, 22, 24, 22, 24]):
    rr = wobbly_rounded_rect(gx + i * 7, gy + i * 14, gx + i * 7 + bw, gy + i * 14 + 12, 6, seed=30 + i)
    fill_poly(rr, FILL)
    stroke_poly(rr, STROKE, 2.5)
label(gx - 10, gy + 98, "APPAREIL DE GOLGI", 11, color=DARK, rot=random.uniform(-1.5, 1.5))

# ---------- vésicules et endosomes ----------
for (vx, vy, r, sd) in [(405, 100, 8, 41), (424, 133, 7, 42), (440, 108, 8, 43), (560, 470, 9, 44)]:
    v = wobbly_ellipse(vx, vy, r, r, seed=sd)
    fill_poly(v, FILL)
    stroke_poly(v, STROKE, 2)
label(280, 358, "VÉSICULES ET ENDOSOMES", 11, color=DARK, rot=random.uniform(-1.5, 1.5))

# ---------- lysosomes ----------
for (lx, ly, lr, sd) in [(450, 500, 20, 51), (520, 530, 22, 52), (585, 492, 18, 53)]:
    l = wobbly_ellipse(lx, ly, lr, lr, seed=sd)
    fill_poly(l, FILL)
    stroke_poly(l, STROKE, 2.5)
label(420, 566, "LYSOSOMES", 11, color=DARK, rot=random.uniform(-1.5, 1.5))

# ---------- membrane plasmique (ligne ondulée manuscrite) ----------
mp_x = 628
pts = []
for yy in range(70, 690, 12):
    x = mp_x + 5 * math.sin(yy / 12)
    pts.append((x, yy))
hand_line((mp_x, 70), (mp_x + 5 * math.sin(690 / 12), 690), STROKE, 3, seed=60)
label(548, 44, "MEMBRANE PLASMIQUE", 11, color=DARK, rot=random.uniform(-1.5, 1.5), align="right")

im.save(OUT, quality=95)
print("diagramme généré:", OUT, im.size)
