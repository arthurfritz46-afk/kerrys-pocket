#!/usr/bin/env python3
"""
Build: Le système endomembranaire — presentation PPTX professionnelle
Style: fonds floutés + cartes « liquid glass » (iOS 27) + animations d'entrée
et transitions sur toutes les slides.
"""
import os, re
from PIL import Image, ImageEnhance, ImageFilter
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from lxml import etree

BASE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(BASE, "img")
BLUR = os.path.join(BASE, "img", "blur")
os.makedirs(BLUR, exist_ok=True)

# ---------------------------------------------------------------- palette
ACCENT      = RGBColor(0x00, 0xB7, 0xE3)   # cyan
ACCENT_DK   = RGBColor(0x05, 0x25, 0x4E)   # bleu profond (lead-ins)
NAVY        = RGBColor(0x0E, 0x1B, 0x33)   # texte titre (sur fond clair)
BODY        = RGBColor(0x10, 0x1D, 0x2E)   # texte corps
WHITE       = RGBColor(0xFF, 0xFF, 0xFF)
FONT        = "Segoe UI"

SW, SH = Inches(13.333), Inches(7.5)

# ---------------------------------------------------------------- helpers
def blur_bg(name, radius=40, brightness=0.75, contrast=1.08):
    src = os.path.join(IMG, name)
    dst = os.path.join(BLUR, name)
    if os.path.exists(dst):
        return dst
    im = Image.open(src).convert("RGB")
    # cover 16:9
    tw, th = 1600, 900
    s = max(tw / im.width, th / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
    x, y = (im.width - tw) // 2, (im.height - th) // 2
    im = im.crop((x, y, x + tw, y + th))
    im = im.filter(ImageFilter.GaussianBlur(radius))
    im = ImageEnhance.Brightness(im).enhance(brightness)
    im = ImageEnhance.Contrast(im).enhance(contrast)
    im.save(dst, quality=88)
    return dst

def card_img(name, w_in, h_in):
    """Crop-cover an image to the exact aspect of a slide frame."""
    src = os.path.join(IMG, name)
    dst = os.path.join(IMG, "card", name)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if os.path.exists(dst):
        return dst
    im = Image.open(src).convert("RGB")
    target = w_in / h_in
    if im.width / im.height > target:
        nw = int(im.height * target)
        x = (im.width - nw) // 2
        im = im.crop((x, 0, x + nw, im.height))
    else:
        nh = int(im.width / target)
        y = (im.height - nh) // 2
        im = im.crop((0, y, im.width, y + nh))
    px_w, px_h = int(w_in * 170), int(h_in * 170)
    im = im.resize((px_w, px_h), Image.LANCZOS)
    im.save(dst, quality=90)
    return dst

def set_alpha(color_element, alpha_pct):
    """Attach an <a:alpha> to an srgbClr element (alpha_pct 0..100)."""
    srgb = color_element
    a = srgb.makeelement(qn('a:alpha'), {'val': str(int(alpha_pct * 1000))})
    srgb.append(a)

def fill_alpha(shape, pct, color=WHITE):
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    sf = shape.fill._xPr.find(qn('a:solidFill'))
    srgb = sf.find(qn('a:srgbClr'))
    set_alpha(srgb, pct)

def line_alpha(shape, pct):
    ln = shape._element.spPr.find(qn('a:ln'))
    if ln is None:
        return
    sf = ln.find(qn('a:solidFill'))
    if sf is None:
        return
    srgb = sf.find(qn('a:srgbClr'))
    set_alpha(srgb, pct)

def no_line(shape):
    shape.line.fill.background()

def soft_shadow(shape, blur_pt=20, alpha=30, dist_pt=6, color="0B1B33"):
    spPr = shape._element.spPr
    eff = spPr.find(qn('a:effectLst'))
    if eff is None:
        eff = spPr.makeelement(qn('a:effectLst'), {})
        spPr.append(eff)
    shd = eff.makeelement(qn('a:outerShdw'), {
        'blurRad': str(int(blur_pt * 12700)),
        'dist': str(int(dist_pt * 12700)),
        'dir': str(int(90 * 60000)),
        'rotWithShape': '0',
    })
    srgb = shd.makeelement(qn('a:srgbClr'), {'val': color})
    srgb.append(shd.makeelement(qn('a:alpha'), {'val': str(int(alpha * 1000))}))
    shd.append(srgb)
    eff.append(shd)

def glass_card(slide, l, t, w, h, fill_pct=16, line_pct=55, radius=0.045,
               shadow=True):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, l, t, w, h)
    shp.adjustments[0] = radius
    fill_alpha(shp, fill_pct)
    shp.line.color.rgb = WHITE
    shp.line.width = Pt(1.1)
    line_alpha(shp, line_pct)
    shp.shadow.inherit = False
    if shadow:
        soft_shadow(shp)
    return shp

def pill(slide, l, t, w, h, text, size, text_color=WHITE, fill_pct=18,
         line_pct=60, bold=True, radius=0.5, align=PP_ALIGN.CENTER, shadow=True):
    shp = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, l, t, w, h)
    shp.adjustments[0] = radius
    fill_alpha(shp, fill_pct)
    shp.line.color.rgb = WHITE
    shp.line.width = Pt(1)
    line_alpha(shp, line_pct)
    shp.shadow.inherit = False
    if shadow:
        soft_shadow(shp, blur_pt=14, alpha=22, dist_pt=4)
    tf = shp.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Emu(0)
    tf.margin_top = tf.margin_bottom = Emu(0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run(); r.text = text
    r.font.name = FONT; r.font.size = Pt(size); r.font.bold = bold
    r.font.color.rgb = text_color
    return shp

def textbox(slide, l, t, w, h, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(l, t, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Emu(0)
    tf.margin_top = tf.margin_bottom = Emu(0)
    tf.vertical_anchor = anchor
    tf.auto_size = MSO_AUTO_SIZE.NONE
    return tb, tf

def set_bullet(p, color_hex, char="▪", size_pct=95, indent_in=0.24):
    """Deep-blue square bullet + hanging indent."""
    pPr = p._p.get_or_add_pPr()
    pPr.set('marL', str(int(indent_in * 914400)))
    pPr.set('indent', str(-int(indent_in * 914400)))
    buClr = pPr.makeelement(qn('a:buClr'), {})
    srgb = buClr.makeelement(qn('a:srgbClr'), {'val': color_hex})
    buClr.append(srgb)
    buSz = pPr.makeelement(qn('a:buSzPct'), {'val': str(int(size_pct * 1000))})
    buFont = pPr.makeelement(qn('a:buFont'), {'typeface': 'Arial'})
    buChar = pPr.makeelement(qn('a:buChar'), {'char': char})
    for el in (buClr, buSz, buFont, buChar):
        pPr.append(el)

def add_para(tf, lead, body, size=15, first=False, sub=False, space_after=10):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.space_after = Pt(space_after)
    p.line_spacing = 1.04
    if sub:
        pPr = p._p.get_or_add_pPr()
        pPr.set('marL', str(int(0.52 * 914400)))
        pPr.set('indent', str(-int(0.24 * 914400)))
        buClr = pPr.makeelement(qn('a:buClr'), {})
        srgb = buClr.makeelement(qn('a:srgbClr'), {'val': '8FA3BD'})
        buClr.append(srgb)
        buSz = pPr.makeelement(qn('a:buSzPct'), {'val': '80000'})
        buFont = pPr.makeelement(qn('a:buFont'), {'typeface': 'Arial'})
        buChar = pPr.makeelement(qn('a:buChar'), {'char': '–'})
        for el in (buClr, buSz, buFont, buChar):
            pPr.append(el)
    else:
        set_bullet(p, '05254E', '▪', 95)
    r1 = p.add_run(); r1.text = lead
    r1.font.name = FONT; r1.font.size = Pt(size); r1.font.bold = True
    r1.font.color.rgb = ACCENT_DK
    r2 = p.add_run(); r2.text = body
    r2.font.name = FONT; r2.font.size = Pt(size); r2.font.bold = False
    r2.font.color.rgb = BODY if not sub else RGBColor(0x39, 0x49, 0x64)
    return p

# ---------------------------------------------------------------- animations
P = 'http://schemas.openxmlformats.org/presentationml/2006/main'
A = 'http://schemas.openxmlformats.org/drawingml/2006/main'

def el(name, attrs=None):
    """Element in the p: namespace by plain name."""
    return etree.Element('{%s}%s' % (P, name), attrs or {})

def anim_ids():
    c = [100]
    def nid():
        c[0] += 1
        return c[0]
    return nid

def make_effect(spid, kind, dur_ms, delay_ms, nid, first=False):
    """One entrance effect group (auto-chained via nodeType)."""
    # outer grouping par
    grp = el('par')
    ctn = el('cTn', {'id': str(nid()), 'fill': 'hold'})
    st = el('stCondLst'); cond = el('cond', {'delay': str(delay_ms)})
    st.append(cond); ctn.append(st)
    inner = el('childTnLst')
    ctn.append(inner)
    grp.append(ctn)

    # effect par
    eff = el('par')
    ectn = el('cTn', {'id': str(nid()), 'fill': 'hold', 'grpId': '0',
                      'nodeType': 'withEffect' if first else 'afterEffect'})
    if kind == 'fly':
        ectn.set('presetID', '2'); ectn.set('presetClass', 'entr'); ectn.set('presetSubtype', '0')
    else:
        ectn.set('presetID', '10'); ectn.set('presetClass', 'entr'); ectn.set('presetSubtype', '0')
    st2 = el('stCondLst'); cond2 = el('cond', {'delay': '0'})
    st2.append(cond2); ectn.append(st2)
    ch = el('childTnLst'); ectn.append(ch); eff.append(ectn)

    # set visibility
    set_el = el('set')
    cb = el('cBhvr')
    ctn_set = el('cTn', {'id': str(nid()), 'dur': '1', 'fill': 'hold'})
    st3 = el('stCondLst'); cond3 = el('cond', {'delay': '0'}); st3.append(cond3)
    ctn_set.append(st3)
    cb.append(ctn_set)
    tgt = el('tgtEl'); sp = el('spTgt', {'spid': str(spid)}); tgt.append(sp); cb.append(tgt)
    attr = el('attrNameLst'); an = el('attrName'); an.text = 'style.visibility'; attr.append(an)
    cb.append(attr)
    set_el.append(cb)
    to = el('to'); sv = el('strVal', {'val': 'visible'}); to.append(sv); set_el.append(to)
    ch.append(set_el)

    # animEffect fade
    aef = el('animEffect', {'transition': 'in', 'filter': 'fade'})
    cb2 = el('cBhvr')
    ctn_ef = el('cTn', {'id': str(nid()), 'dur': str(dur_ms)})
    cb2.append(ctn_ef)
    tgt2 = el('tgtEl'); sp2 = el('spTgt', {'spid': str(spid)}); tgt2.append(sp2); cb2.append(tgt2)
    aef.append(cb2)
    ch.append(aef)

    # fly-in from bottom (ppt_y)
    if kind == 'fly':
        anx = el('anim', {'calcmode': 'lin', 'valueType': 'num'})
        cb3 = el('cBhvr')
        ctn_an = el('cTn', {'id': str(nid()), 'dur': str(dur_ms), 'fill': 'hold'})
        cb3.append(ctn_an)
        tgt3 = el('tgtEl'); sp3 = el('spTgt', {'spid': str(spid)}); tgt3.append(sp3); cb3.append(tgt3)
        attr3 = el('attrNameLst'); an3 = el('attrName'); an3.text = 'ppt_y'; attr3.append(an3)
        cb3.append(attr3)
        anx.append(cb3)
        tavLst = el('tavLst')
        t0 = el('tav', {'time': '0'}); v0 = el('val'); sv0 = el('strVal', {'val': '1+#ppt_h/2'}); v0.append(sv0); t0.append(v0)
        t1 = el('tav', {'time': '100000'}); v1 = el('val'); sv1 = el('strVal', {'val': '#ppt_y'}); v1.append(sv1); t1.append(v1)
        tavLst.append(t0); tavLst.append(t1)
        anx.append(tavLst)
        ch.append(anx)

    inner.append(eff)
    return grp

def add_slide_animations(slide, plan, para_builds=None):
    """
    plan: list of (spid, kind, dur_ms, delay_ms)
    para_builds: dict spid -> number of paragraphs (bullets) animated separately
    """
    slide_el = slide._element
    nid = anim_ids()

    # transition (fade, slow)
    trans = el('transition', {'spd': 'slow'})
    trans.append(el('fade'))
    # insert after clrMapOvr
    clr = slide_el.find(qn('p:clrMapOvr'))
    if clr is not None:
        clr.addnext(trans)
    else:
        slide_el.append(trans)

    # timing tree
    timing = el('timing')
    tnLst = el('tnLst')
    root = el('par')
    root_ctn = el('cTn', {'id': str(nid()), 'dur': 'indefinite',
                          'restart': 'never', 'nodeType': 'tmRoot'})
    root.append(root_ctn)
    root_ch = el('childTnLst'); root_ctn.append(root_ch)
    tnLst.append(root)

    seq = el('seq', {'concurrent': '1', 'nextAc': 'seek'})
    root_ch.append(seq)
    seq_ctn = el('cTn', {'id': str(nid()), 'dur': 'indefinite', 'nodeType': 'mainSeq'})
    seq.append(seq_ctn)
    seq_ch = el('childTnLst'); seq_ctn.append(seq_ch)
    # previous condition (PowerPoint standard)
    prev_cl = el('prevCondLst')
    cond_prev = el('cond', {'evt': 'onPrev', 'delay': '0'})
    tgt_prev = el('tgtEl'); sld_tgt_prev = el('sldTgt'); tgt_prev.append(sld_tgt_prev)
    cond_prev.append(tgt_prev); prev_cl.append(cond_prev)
    seq.append(prev_cl)
    # advance condition (click anywhere) — same as PowerPoint export
    next_cl = el('nextCondLst')
    cond_next = el('cond', {'evt': 'onClick', 'delay': '0'})
    tgt_next = el('tgtEl'); sld_tgt = el('sldTgt'); tgt_next.append(sld_tgt)
    cond_next.append(tgt_next); next_cl.append(cond_next)
    seq.append(next_cl)

    # one auto-start group per planned effect
    for i, (spid, kind, dur, delay) in enumerate(plan):
        g = make_effect(spid, kind, dur, delay, nid, first=(i == 0))
        seq_ch.append(g)

    timing.append(tnLst)

    # build list for paragraph-level animations
    if para_builds:
        bldLst = el('bldLst')
        for spid, n in para_builds.items():
            for _ in range(n):
                bp = el('bldP', {'spid': str(spid), 'grpId': '0'})
                bldLst.append(bp)
        timing.append(bldLst)

    trans.addnext(timing)

# ---------------------------------------------------------------- content
prs = Presentation()
prs.slide_width = SW
prs.slide_height = SH
BLANK = prs.slide_layouts[6]

# slide -> background image mapping
BG = {
    'title':    'title_bg.jpg',
    'p01': 'network_bg.jpg', 'p02': 'vesicle_bg.jpg', 'p03': 're_smooth_bg.jpg',
    'p04': 're_rough_bg.jpg', 'p05': 're_smooth_bg.jpg', 'p06': 'protein_bg.jpg',
    'p07': 'golgi_bg.jpg',   'p08': 'golgi_bg.jpg',   'p09': 'vesicle_bg.jpg',
    'p10': 'lysosome_bg.jpg','p11': 'lysosome_bg.jpg','p12': 'autophagy_bg.jpg',
    'p13': 'autophagy_bg.jpg','p14': 'title_bg.jpg',   'p15': 'disease_bg.jpg',
    'end': 'title_bg.jpg',
}

def add_bg(slide, key):
    path = blur_bg(BG[key])
    slide.shapes.add_picture(path, 0, 0, width=SW, height=SH)
    return slide.shapes[-1].shape_id

def footer(slide, num, dark=False):
    c = WHITE if dark else RGBColor(0xC3, 0xD0, 0xE2)
    tb, tf = textbox(slide, Inches(0.55), Inches(7.02), Inches(8), Inches(0.3))
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = "Système endomembranaire — Biologie cellulaire"
    r.font.name = FONT; r.font.size = Pt(9); r.font.color.rgb = c
    r.font.color.rgb = c
    tb2, tf2 = textbox(slide, Inches(11.8), Inches(7.02), Inches(1.0), Inches(0.3))
    p2 = tf2.paragraphs[0]; p2.alignment = PP_ALIGN.RIGHT
    r2 = p2.add_run(); r2.text = str(num)
    r2.font.name = FONT; r2.font.size = Pt(9); r2.font.color.rgb = c
    return [slide.shapes[-1].shape_id, slide.shapes[-2].shape_id]

# ---------------------------------------------------------------- title slide
s = prs.slides.add_slide(BLANK)
bg1 = add_bg(s, 'title')
chip = pill(s, Inches(5.17), Inches(1.15), Inches(3.0), Inches(0.5),
            "COURS DE BIOLOGIE CELLULAIRE", 12, text_color=WHITE, fill_pct=22)

tb, tf = textbox(s, Inches(0.9), Inches(2.15), Inches(11.53), Inches(1.6),
                 anchor=MSO_ANCHOR.MIDDLE)
p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
r = p.add_run(); r.text = "LE SYSTÈME ENDOMEMBRANAIRE"
r.font.name = FONT; r.font.size = Pt(46); r.font.bold = True; r.font.color.rgb = WHITE
title_shp = tb

div = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(5.72), Inches(3.95),
                         Inches(1.9), Inches(0.055))
div.adjustments[0] = 0.5
fill_alpha(div, 75); no_line(div); div.shadow.inherit = False

tb2, tf2 = textbox(s, Inches(1.5), Inches(4.25), Inches(10.33), Inches(0.9),
                   anchor=MSO_ANCHOR.TOP)
p2 = tf2.paragraphs[0]; p2.alignment = PP_ALIGN.CENTER
r2 = p2.add_run(); r2.text = "Réticulum endoplasmique  ·  Appareil de Golgi  ·  Lysosomes  ·  Autophagie"
r2.font.name = FONT; r2.font.size = Pt(17); r2.font.color.rgb = RGBColor(0xE8, 0xF4, 0xFA)
sub_shp = tb2

pill1 = pill(s, Inches(2.35), Inches(5.55), Inches(2.75), Inches(0.52),
             "15 points clés", 13)
pill2 = pill(s, Inches(5.3), Inches(5.55), Inches(2.75), Inches(0.52),
             "Faculté de Médecine", 13)
pill3 = pill(s, Inches(8.25), Inches(5.55), Inches(2.75), Inches(0.52),
             "Niveau I  ·  2026-2027", 13)

f1, f2 = footer(s, 0, dark=True)

add_slide_animations(s, [
    (chip.shape_id, 'fly', 700, 150),
    (title_shp.shape_id, 'fly', 800, 300),
    (div.shape_id, 'fade', 500, 700),
    (sub_shp.shape_id, 'fade', 600, 900),
    (pill1.shape_id, 'fly', 650, 1150),
    (pill2.shape_id, 'fly', 650, 1300),
    (pill3.shape_id, 'fly', 650, 1450),
    (f1, 'fade', 400, 1700),
    (f2, 'fade', 400, 1800),
])

# ---------------------------------------------------------------- content slides
SLIDES = [
 # (num, title, bg_key, bullets[(lead, body, sub?)])
 ("01", "Généralités sur le système endomembranaire", 'p01', [
    ("Définition : ", "ensemble des membranes internes interconnectées — réticulum endoplasmique, appareil de Golgi, vésicules, endosomes et lysosomes.", False),
    ("Origine : ", "apparu avec la cellule eucaryote ; la compartimentation sépare les réactions incompatibles et crée des milieux chimiques distincts (pH neutre du RE, pH acide du lysosome).", False),
    ("Organisation : ", "le lumen de chaque compartiment reste toujours isolé du cytosol ; les organites communiquent par un trafic continu de vésicules.", False),
    ("Importance : ", "fabrication et exportation des protéines, construction de la membrane plasmique, digestion et recyclage, protection de la cellule.", False),
 ]),
 ("02", "Les composants du système endomembranaire", 'p02', [
    ("RER : ", "synthèse des protéines destinées à être exportées ou intégrées aux membranes.", False),
    ("REL : ", "synthèse des lipides, détoxification et stockage du calcium.", False),
    ("Appareil de Golgi : ", "modification, maturation et tri des protéines et des lipides.", False),
    ("Vésicules et endosomes : ", "transport des molécules d'un compartiment à l'autre et tri après endocytose ; lysosomes : digestion.", False),
    ("Voie principale : ", "RE → appareil de Golgi → membrane plasmique ; les lysosomes reçoivent le matériel de l'extérieur et de l'intérieur.", False),
 ]),
 ("03", "Le réticulum endoplasmique : structure", 'p03', [
    ("Le RE est ", "le compartiment membranaire le plus étendu : réseau de sacs aplatis et de tubules entre le noyau et le cytoplasme.", False),
    ("Localisation : ", "en continuité avec l'enveloppe du noyau ; très développé dans les cellules très sécrétantes (pancréas, plasmocytes).", False),
    ("Membrane : ", "bicouche de phospholipides riche en enzymes, transporteurs et, pour le RER, ribosomes.", False),
    ("Lumen : ", "pH neutre, protéines chaperonnes, stock de calcium et enzymes de formation des ponts disulfures.", False),
    ("Deux régions : ", "RER (citernes aplaties) et REL (tubules), en continuité l'une avec l'autre.", False),
 ]),
 ("04", "Le réticulum endoplasmique rugueux (RER)", 'p04', [
    ("Structure : ", "citernes aplaties empilées, couvertes de ribosomes sur la face tournée vers le cytoplasme — aspect « rugueux ».", False),
    ("Ribosomes liés : ", "fabriquent les protéines exportées ou membranaires ; les ribosomes libres fabriquent les protéines du cytoplasme.", False),
    ("Repliement : ", "les chaperonnes du lumen aident la protéine à prendre sa forme définitive ; une protéine mal repliée est retenue et détruite.", False),
    ("Première modification : ", "ajout d'une chaîne de sucres (glycosylation), marque pour la suite du trajet.", False),
    ("Départ : ", "les protéines terminées quittent le RER dans des vésicules vers l'appareil de Golgi.", False),
 ]),
 ("05", "Le réticulum endoplasmique lisse (REL)", 'p05', [
    ("Structure : ", "tubules ramifiés sans ribosomes — aspect lisse ; région en continuité avec le RER.", False),
    ("Synthèse des lipides : ", "phospholipides, cholestérol et hormones stéroïdes (glandes surrénales, gonades) ; distribution à tout le système.", False),
    ("Détoxification : ", "dans le foie, transformation des toxines et médicaments en produits plus faciles à éliminer.", False),
    ("Stockage du calcium : ", "libération contrôlée de Ca²⁺ déclenche la contraction musculaire, la sécrétion d'insuline et la neurotransmission.", False),
    ("Réticulum sarcoplasmique : ", "REL spécialisé de la fibre musculaire, libérant puis reprenant le calcium à chaque contraction.", False),
 ]),
 ("06", "Synthèse et transport des protéines", 'p06', [
    ("Synthèse cotraductionnelle : ", "la protéine entre dans le RER pendant sa fabrication ; les protéines du cytoplasme, du noyau ou des mitochondries n'ont pas ce signal.", False),
    ("Peptide signal : ", "courte séquence hydrophobe en tête de la chaîne, reconnue par la particule SRP.", False),
    ("Translocon SEC61 : ", "la SRP guide le ribosome jusqu'au canal du RER ; le peptide signal est ensuite coupé.", False),
    ("Repliement et contrôle : ", "chaperonnes, glycosylation dans le lumen ; une protéine mal repliée est détruite et ne quitte pas le RER.", False),
    ("Destinations : ", "sécrétion, membrane plasmique ou lysosomes — départ en vésicules COPII vers le Golgi.", False),
 ]),
 ("07", "L'appareil de Golgi : structure", 'p07', [
    ("Historique : ", "décrit par Camillo Golgi en 1898 ; situé entre le réticulum endoplasmique et la membrane plasmique.", False),
    ("Citernes : ", "4 à 8 sacs aplatis et courbes empilés comme une pile d'assiettes ; chaque citerne possède ses enzymes.", False),
    ("Face cis : ", "face convexe tournée vers le RER ; reçoit les vésicules et accueille les premières modifications.", False),
    ("Face trans et TGN : ", "face concave tournée vers la périphérie ; le réseau trans-golgien est la zone de tri final.", False),
    ("Polarité : ", "les produits entrent par cis, mûrissent en traversant la pile et sortent par trans.", False),
 ]),
 ("08", "Les fonctions de l'appareil de Golgi", 'p08', [
    ("Modification : ", "glycosylation finale, sulfatation, phosphorylation, clivage (proinsuline → insuline), synthèse des glycolipides.", False),
    ("Maturation : ", "en traversant la pile, chaque protéine devient progressivement fonctionnelle ; seuls les produits terminés quittent le TGN.", False),
    ("Tri et distribution : ", "par défaut vers la membrane plasmique ; vers les lysosomes par l'étiquette mannose-6-phosphate ; sécrétion régulée (insuline).", False),
    ("Importance clinique : ", "la glycosylation golgienne détermine les groupes ABO et la durée de vie des protéines du sang.", False),
    ("Erreurs : ", "un défaut de glycosylation perturbe de nombreux organes — conséquences systémiques.", False),
 ]),
 ("09", "Le transport vésiculaire", 'p09', [
    ("Formation : ", "bourgeonnement de la membrane ; les protéines de manteau choisissent le chargement et courbent la membrane.", False),
    ("Trois familles : ", "COPII (RER → Golgi), COPI (Golgi → RER, retour), clathrine (Golgi → lysosomes et endocytose).", False),
    ("Déplacement : ", "les vésicules voyagent sur les microtubules grâce à la kinésine et à la dynéine — indispensable dans les neurones.", False),
    ("Fusion spécifique : ", "les protéines Rab marquent chaque compartiment, les protéines SNARE rapprochent les membranes jusqu'à la fusion.", False),
    ("Éxo- et endocytose : ", "fusion à la membrane plasmique libère le contenu (exocytose) ; l'endocytose internalise les substances.", False),
 ]),
 ("10", "Les lysosomes : structure et composition", 'p10', [
    ("Historique : ", "décrits par Christian de Duve en 1955 ; vésicules digestives de 0,1 à 1,2 µm dans toutes les cellules animales.", False),
    ("Membrane : ", "riche en glycoprotéines protectrices, notamment LAMP1 et LAMP2, qui protègent la cellule de ses propres enzymes.", False),
    ("Enzymes : ", "plus de 60 hydrolases acides — protéases, lipases, glycosidases, nucléases — fabriquées dans le RER et étiquetées au Golgi.", False),
    ("Conditions : ", "pH acide 4,5 à 5,0 maintenu par la pompe V-ATPase (ATP) ; enzymes activées uniquement par l'acidité.", False),
    ("Sécurité : ", "une membrane intacte contient les enzymes ; si le pH s'élève, la digestion s'arrête et les déchets s'accumulent.", False),
 ]),
 ("11", "Les fonctions des lysosomes", 'p11', [
    ("Matériel extérieur : ", "phagocytose → phagosome → phagolysosome ; un macrophage détruit une bactérie en quelques minutes.", False),
    ("Déchets internes : ", "dégradation des organites usés et des protéines anormales capturés par l'autophagie.", False),
    ("Recyclage : ", "libération d'acides aminés, sucres, acides gras et nucléotides, réutilisés par la cellule.", False),
    ("Défense immunitaire : ", "préparation des fragments de microbes présentés aux lymphocytes.", False),
    ("Remodelage : ", "recyclage indispensable au développement — destruction de la queue du têtard à la métamorphose.", False),
 ]),
 ("12", "L'autophagie : définition et mécanisme", 'p12', [
    ("Définition : ", "« se manger soi-même » — capture contrôlée d'une partie du contenu cellulaire, envoyée aux lysosomes pour digestion et recyclage.", False),
    ("Historique : ", "mécanismes moléculaires découverts chez la levure par Yoshinori Ohsumi, prix Nobel 2016.", False),
    ("Regulation : ", "bas niveau en conditions nourricées ; fortement augmentée lors du jeûne, du stress ou de l'infection.", False),
    ("Étapes : ", "initiation (mTOR) → phagophore → autophagosome → fusion avec le lysosome (autolysosome) → digestion et recyclage.", False),
    ("Rôle des lysosomes : ", "l'autophagosome apporte la cargaison, le lysosome fournit le milieu acide et les enzymes de digestion.", False),
 ]),
 ("13", "Les différents types d'autophagie", 'p13', [
    ("Macroautophagie : ", "forme la plus importante ; autophagosome à double membrane capture le matériel, puis fusion avec le lysosome.", False),
    ("Sélectivité : ", "elle peut dégrader le cytoplasme en vrac (jeûne) ou un organite précis — mitophagie pour la mitochondrie usée.", False),
    ("Microautophagie : ", "pas d'autophagosome ; la membrane lysosomale s'invagine et capture directement un fragment de cytoplasme.", False),
    ("Autophagie médiée par les chaperonnes : ", "très sélective ; reconnaissance une à une, traversée de la membrane par LAMP2A, aucune vésicule.", False),
    ("Vie et âge : ", "la CMA augmente lors des jeûnes prolongés et diminue avec l'âge, favorisant l'accumulation de protéines anormales.", False),
 ]),
 ("14", "Le rôle de l'autophagie dans la santé cellulaire", 'p14', [
    ("Renouvellement : ", "élimination des mitochondries endommagées par mitophagie — cruciale dans les cellules durables comme les neurones.", False),
    ("Adaptation au stress : ", "jeûne → acides aminés pour le foie et le cerveau ; infection → destruction des microbes ; nettoyage des protéines mal repliées.", False),
    ("Équilibre cellulaire : ", "dégradation et reconstruction permanentes des protéines et des organites — homéostasie.", False),
    ("Dose juste : ", "trop peu → accumulation de déchets toxiques ; trop → risque d'endommager la cellule.", False),
    ("Portée : ", "mécanisme d'entretien permanent, qui fonctionne à l'échelle de la cellule et de l'organisme entier.", False),
 ]),
 ("15", "Les dysfonctionnements du système endomembranaire", 'p15', [
    ("Anomalies du RE et du Golgi : ", "mucoviscidose (CFTR mal replié et détruit dans le RER), déficit en alpha-1 antitrypsine, troubles de la glycosylation.", False),
    ("Stress du RE : ", "lorsqu'il persiste avec accumulation de protéines anormales, il peut déclencher la mort de la cellule.", False),
    ("Surcharge lysosomale : ", "une enzyme manquante fait s'accumuler son substrat — maladies de Tay-Sachs, Gaucher et Pompe.", False),
    ("Défaut d'autophagie : ", "accumulation d'organites usés et de protéines anormales dans les neurones ; Alzheimer, Parkinson, certains cancers.", False),
    ("Traitement : ", "enzymothérapie substitutive — l'enzyme manquante fabriquée en laboratoire est adressée aux lysosomes par le mannose-6-phosphate.", False),
 ]),
]

# demonstrative topic image per content slide
IMG_MAP = {
    "01": "network_bg.jpg", "02": "network_bg.jpg", "03": "re_smooth_bg.jpg",
    "04": "re_rough_bg.jpg", "05": "re_smooth_bg.jpg", "06": "protein_bg.jpg",
    "07": "golgi_bg.jpg", "08": "golgi_bg.jpg", "09": "vesicle_bg.jpg",
    "10": "lysosome_bg.jpg", "11": "lysosome_bg.jpg", "12": "autophagy_bg.jpg",
    "13": "autophagy_bg.jpg", "14": "title_bg.jpg", "15": "disease_bg.jpg",
}

for idx, (num, title, bgkey, bullets) in enumerate(SLIDES, start=1):
    s = prs.slides.add_slide(BLANK)
    bg = add_bg(s, bgkey)  # background stays always visible (never blank)

    # liquid-glass header bar (static)
    header = glass_card(s, Inches(0.55), Inches(0.4), Inches(12.23), Inches(1.4),
                        fill_pct=32, line_pct=55, radius=0.09, shadow=True)

    # number chip inside header (animated)
    chip = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.78), Inches(0.52),
                              Inches(1.0), Inches(0.96))
    chip.adjustments[0] = 0.2
    chip.fill.solid(); chip.fill.fore_color.rgb = ACCENT
    no_line(chip); chip.shadow.inherit = False
    soft_shadow(chip, blur_pt=14, alpha=35, dist_pt=4, color="00B7E3")
    tfc = chip.text_frame
    tfc.margin_left = tfc.margin_right = Emu(0)
    tfc.margin_top = tfc.margin_bottom = Emu(0)
    tfc.vertical_anchor = MSO_ANCHOR.MIDDLE
    pc = tfc.paragraphs[0]; pc.alignment = PP_ALIGN.CENTER
    rc = pc.add_run(); rc.text = num
    rc.font.name = FONT; rc.font.size = Pt(24); rc.font.bold = True
    rc.font.color.rgb = WHITE

    # title inside header (animated)
    tb, tf = textbox(s, Inches(2.05), Inches(0.52), Inches(10.35), Inches(0.96),
                     anchor=MSO_ANCHOR.MIDDLE)
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = title
    r.font.name = FONT; r.font.size = Pt(23); r.font.bold = True
    r.font.color.rgb = NAVY
    title_shp = tb

    # accent underline inside header (animated)
    under = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(2.08), Inches(1.42),
                               Inches(2.4), Inches(0.055))
    under.adjustments[0] = 0.5
    under.fill.solid(); under.fill.fore_color.rgb = ACCENT
    no_line(under); under.shadow.inherit = False

    # text card (static — always visible)
    tcard = glass_card(s, Inches(0.55), Inches(1.95), Inches(7.6), Inches(4.8),
                       fill_pct=32, line_pct=50, radius=0.045, shadow=True)

    # demonstrative topic image card (static) + image (animated)
    icard = glass_card(s, Inches(8.35), Inches(1.95), Inches(4.43), Inches(4.8),
                       fill_pct=22, line_pct=55, radius=0.045, shadow=True)
    img_name = IMG_MAP[num]
    ipath = card_img(img_name, 4.03, 4.4)
    pic = s.shapes.add_picture(ipath, Inches(8.55), Inches(2.15),
                               width=Inches(4.03), height=Inches(4.4))

    # bullets (animated, per paragraph)
    tbb, tfb = textbox(s, Inches(0.95), Inches(2.28), Inches(7.2), Inches(4.35))
    for i, (lead, body, sub) in enumerate(bullets):
        add_para(tfb, lead, body, size=13, first=(i == 0), sub=sub,
                 space_after=9)
    bullets_shp = tbb

    fl, fr = footer(s, idx)

    plan = [
        (chip.shape_id, 'fly', 700, 150),
        (title_shp.shape_id, 'fly', 800, 300),
        (under.shape_id, 'fade', 450, 650),
        (pic.shape_id, 'fade', 500, 500),
        (bullets_shp.shape_id, 'fade', 450, 700),
        (fl, 'fade', 400, 1500),
        (fr, 'fade', 400, 1600),
    ]
    n_par = len(bullets)
    add_slide_animations(s, plan, para_builds={bullets_shp.shape_id: n_par})

# ---------------------------------------------------------------- conclusion slide
s = prs.slides.add_slide(BLANK)
bg = add_bg(s, 'end')
chip = pill(s, Inches(5.17), Inches(0.85), Inches(3.0), Inches(0.5),
            "CONCLUSION", 13)
tb, tf = textbox(s, Inches(0.9), Inches(1.6), Inches(11.53), Inches(0.9),
                 anchor=MSO_ANCHOR.MIDDLE)
p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
r = p.add_run(); r.text = "Un système intégré : fabriquer, trier, transporter, recycler"
r.font.name = FONT; r.font.size = Pt(30); r.font.bold = True; r.font.color.rgb = WHITE
title_shp = tb

card = glass_card(s, Inches(0.55), Inches(2.55), Inches(7.6), Inches(3.75),
                  fill_pct=32)
icard = glass_card(s, Inches(8.35), Inches(2.55), Inches(4.43), Inches(3.75),
                   fill_pct=22, line_pct=55, radius=0.045, shadow=True)
ipath = card_img("network_bg.jpg", 4.03, 3.45)
pic = s.shapes.add_picture(ipath, Inches(8.55), Inches(2.7),
                           width=Inches(4.03), height=Inches(3.45))
tbb, tfb = textbox(s, Inches(0.95), Inches(2.85), Inches(7.2), Inches(3.3))
concl = [
    ("Fabrication : ", "le réticulum endoplasmique fabrique les protéines et les lipides."),
    ("Finition et tri : ", "l'appareil de Golgi termine et distribue les produits ; les vésicules transportent."),
    ("Digestion et recyclage : ", "les lysosomes, aidés par l'autophagie, nettoient la cellule."),
    ("La clinique : ", "derrière chaque maladie, une protéine mal fabriquée, mal adressée ou mal digérée — repérer à quelle étape du trajet le système a failli."),
]
for i, (lead, body) in enumerate(concl):
    add_para(tfb, lead, body, size=13.5, first=(i == 0), space_after=10)
bullets_shp = tbb

thanks = pill(s, Inches(4.82), Inches(6.5), Inches(3.7), Inches(0.45),
              "Merci de votre attention — Questions ?", 15)
fl, fr = footer(s, len(SLIDES) + 1, dark=True)

add_slide_animations(s, [
    (chip.shape_id, 'fly', 700, 150),
    (title_shp.shape_id, 'fly', 800, 300),
    (pic.shape_id, 'fade', 500, 500),
    (bullets_shp.shape_id, 'fade', 450, 700),
    (thanks.shape_id, 'fly', 700, 1600),
    (fl, 'fade', 400, 1800),
    (fr, 'fade', 400, 1900),
], para_builds={bullets_shp.shape_id: len(concl)})

OUT = os.path.join(BASE, "Le_systeme_endomembranaire.pptx")
prs.save(OUT)
print("saved:", OUT, "| slides:", len(prs.slides._sldIdLst))
