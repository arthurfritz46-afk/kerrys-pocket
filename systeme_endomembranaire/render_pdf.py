#!/usr/bin/env python3
"""Render a faithful PDF preview of the PPTX (views the real deck in any viewer)."""
import io
import os
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.oxml.ns import qn

BASE = os.path.dirname(os.path.abspath(__file__))
PPTX = os.path.join(BASE, "Le_systeme_endomembranaire.pptx")
OUT = os.path.join(BASE, "Le_systeme_endomembranaire_preview.pdf")

SCALE = 96.0            # px per inch (1280 / 13.333)
W, H = 1280, 720
EMU_PER_IN = 914400

FONT_R = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_fonts = {}

def font(sz_pt, bold=False):
    key = (round(sz_pt, 1), bold)
    if key not in _fonts:
        px = max(8, int(round(sz_pt * SCALE / 72)))
        _fonts[key] = ImageFont.truetype(FONT_B if bold else FONT_R, px)
    return _fonts[key]

def px(v):
    return int(round(v / EMU_PER_IN * SCALE))

def get_fill(shape):
    spPr = shape._element.spPr
    sf = spPr.find(qn('a:solidFill'))
    if sf is None:
        return None
    srgb = sf.find(qn('a:srgbClr'))
    if srgb is None:
        return None
    alpha = 100
    a = srgb.find(qn('a:alpha'))
    if a is not None:
        alpha = int(a.get('val')) / 1000
    return (srgb.get('val'), alpha)

def get_line(shape):
    spPr = shape._element.spPr
    ln = spPr.find(qn('a:ln'))
    if ln is None:
        return None
    w = ln.get('w')
    rgb = None
    alpha = 100
    sf = ln.find(qn('a:solidFill'))
    if sf is not None:
        srgb = sf.find(qn('a:srgbClr'))
        if srgb is not None:
            rgb = srgb.get('val')
            a = srgb.find(qn('a:alpha'))
            if a is not None:
                alpha = int(a.get('val')) / 1000
    return (rgb, alpha, int(w) if w else None)

def get_radius(shape):
    spPr = shape._element.spPr
    geom = spPr.find(qn('a:prstGeom'))
    if geom is None or geom.get('prst') != 'roundRect':
        return 0
    av = geom.find(qn('a:avLst'))
    if av is None:
        return 0.06
    gd = av.find(qn('a:gd'))
    if gd is None:
        return 0.06
    try:
        return float(gd.get('fmla', 'val 0.06').split()[-1])
    except ValueError:
        return 0.06

def get_anchor(shape):
    if not shape.has_text_frame:
        return 't'
    bodyPr = shape.text_frame._txBody.find(qn('a:bodyPr'))
    if bodyPr is None:
        return 't'
    return bodyPr.get('anchor') or 't'

def para_info(p_el):
    pPr = p_el.find(qn('a:pPr'))
    info = {'marL': 0, 'indent': 0, 'algn': None, 'buChar': None,
            'spcAft': 0, 'lnSpc': 1.0, 'runs': []}
    if pPr is not None:
        info['marL'] = int(pPr.get('marL', 0))
        info['indent'] = int(pPr.get('indent', 0))
        info['algn'] = pPr.get('algn')
        bc = pPr.find(qn('a:buChar'))
        if bc is not None:
            info['buChar'] = bc.get('char')
        sa = pPr.find(qn('a:spcAft'))
        if sa is not None:
            sp = sa.find(qn('a:spcPts'))
            if sp is not None:
                info['spcAft'] = int(sp.get('val')) / 100
        ls = pPr.find(qn('a:lnSpc'))
        if ls is not None:
            sp = ls.find(qn('a:spcPct'))
            if sp is not None:
                info['lnSpc'] = int(sp.get('val')) / 100000.0
    for r in p_el.findall(qn('a:r')):
        rPr = r.find(qn('a:rPr'))
        sz = 18.0
        bold = False
        color = '1A1A1A'
        if rPr is not None:
            if rPr.get('sz'):
                sz = int(rPr.get('sz')) / 100.0
            if rPr.get('b') in ('1', 'true'):
                bold = True
            sf = rPr.find(qn('a:solidFill'))
            if sf is not None:
                srgb = sf.find(qn('a:srgbClr'))
                if srgb is not None:
                    color = srgb.get('val')
        t = r.find(qn('a:t'))
        info['runs'].append((t.text or '', sz, bold, color))
    return info

def wrap_runs(runs, width, draw):
    """Greedy wrap of mixed-run tokens -> list of lines [(tokens), ...]."""
    tokens = []
    for text, sz, bold, color in runs:
        for w in text.split(' '):
            if w:
                tokens.append((w, font(sz, bold), color, sz))
    lines, cur, cur_w = [], [], 0
    space_w = font(14).getlength(' ')
    for tok in tokens:
        tw = draw.textlength(tok[0], font=tok[1])
        if cur and cur_w + space_w + tw > width:
            lines.append(cur)
            cur, cur_w = [tok], tw
        else:
            cur.append(tok)
            cur_w += (space_w if len(cur) > 1 else 0) + tw
    if cur:
        lines.append(cur)
    return lines

def draw_text_block(draw, shape, base_img, overlay):
    """Draw all text of a shape onto final canvas (above fills)."""
    if not shape.has_text_frame:
        return
    tf = shape.text_frame
    x, y, w, h = shape.left, shape.top, shape.width, shape.height
    x0, y0 = px(x), px(y)
    w0, h0 = px(w), px(h)
    # shape fills were drawn on overlay; draw text on final canvas
    d = ImageDraw.Draw(base_img)
    anchor = get_anchor(shape)
    paras = [para_info(p) for p in tf._txBody.findall(qn('a:p'))]
    # total height
    def para_height(info):
        lines = wrap_runs(info['runs'], w0 - 8, d)
        maxsz = max([r[1] for r in info['runs']], default=18)
        return len(lines) * maxsz * 1.35 * info['lnSpc'] + info['spcAft'] * SCALE / 72, lines, maxsz
    heights = [para_height(i) for i in paras if i['runs']]
    total = sum(hh for hh, _, _ in heights)
    cy = y0
    if anchor == 'ctr':
        cy = y0 + (h0 - total) / 2
    elif anchor == 'b':
        cy = y0 + (h0 - total)
    for (hh, lines, maxsz), info in zip(heights, [i for i in paras if i['runs']]):
        # bullet
        bullet_x = x0 + 4
        text_x = x0 + px(info['marL']) if info['marL'] else x0 + 4
        line_y = cy
        for line in lines:
            line_max = max([t[3] for t in line], default=18)
            if info['algn'] == 'ctr':
                line_w = sum(d.textlength(t[0], font=t[1]) + font(14).getlength(' ') for t in line) - font(14).getlength(' ')
                lx = x0 + (w0 - line_w) / 2
            else:
                lx = text_x
            if info['buChar']:
                d.text((bullet_x, line_y + (line_max * 1.35 - line_max) / 2),
                       info['buChar'], font=font(line_max * 0.7, True),
                       fill='#05254E')
            cx = lx
            for tok in line:
                d.text((cx, line_y), tok[0], font=tok[1], fill='#' + tok[2])
                cx += d.textlength(tok[0], font=tok[1]) + font(14).getlength(' ')
            line_y += line_max * 1.35 * info['lnSpc']
        cy += hh

def render_slide(slide, page):
    base = Image.new('RGB', (W, H), (10, 16, 30))
    overlay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for shape in slide.shapes:
        st = shape.shape_type
        if st == 13:  # PICTURE
            try:
                img = Image.open(io_bytes(shape.image.blob)).convert('RGB')
                img = img.resize((px(shape.width), px(shape.height)), Image.LANCZOS)
                base.paste(img, (px(shape.left), px(shape.top)))
            except Exception:
                pass
            continue
        x0, y0, w0, h0 = px(shape.left), px(shape.top), px(shape.width), px(shape.height)
        # fill
        fl = get_fill(shape)
        if fl:
            rgb, alpha = fl
            r = get_radius(shape)
            rad = int(r * min(w0, h0) / 2) if r else 0
            if alpha < 100:
                od.rounded_rectangle([x0, y0, x0 + w0, y0 + h0], radius=rad,
                                     fill=(int(rgb[0:2], 16), int(rgb[2:4], 16),
                                           int(rgb[4:6], 16), int(255 * alpha / 100)))
            else:
                od.rounded_rectangle([x0, y0, x0 + w0, y0 + h0], radius=rad,
                                     fill=(int(rgb[0:2], 16), int(rgb[2:4], 16),
                                           int(rgb[4:6], 16), 255))
        # line
        ln = get_line(shape)
        if ln and ln[0]:
            rgb, alpha, wpt = ln
            r = get_radius(shape)
            rad = int(r * min(w0, h0) / 2) if r else 0
            wdt = max(1, px(wpt) if wpt else 1)
            od.rounded_rectangle([x0, y0, x0 + w0, y0 + h0], radius=rad,
                                 outline=(int(rgb[0:2], 16), int(rgb[2:4], 16),
                                          int(rgb[4:6], 16), int(255 * alpha / 100)),
                                 width=wdt)
    base = Image.alpha_composite(base.convert('RGBA'), overlay).convert('RGB')
    for shape in slide.shapes:
        draw_text_block(ImageDraw.Draw(base), shape, base, overlay)
    page.append(base)

import io
def io_bytes(blob):
    return io.BytesIO(blob)

def main():
    prs = Presentation(PPTX)
    pages = []
    for slide in prs.slides:
        render_slide(slide, pages)
    pages[0].save(OUT, 'PDF', resolution=150.0, save_all=True, append_images=pages[1:])
    pngdir = os.path.join(BASE, "img", "slides")
    os.makedirs(pngdir, exist_ok=True)
    for i, img in enumerate(pages):
        img.save(os.path.join(pngdir, f"slide_{i+1:02d}.png"))
    print("PDF généré:", OUT, "| pages:", len(pages))
    print("PNG générés dans:", pngdir)

if __name__ == '__main__':
    main()
