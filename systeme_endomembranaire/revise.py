#!/usr/bin/env python3
"""Révision complète du PPTX : validité, transitions, animations, contenu."""
import os, zipfile
from lxml import etree
from pptx import Presentation
from pptx.oxml.ns import qn

BASE = os.path.dirname(os.path.abspath(__file__))
PPTX = os.path.join(BASE, "Le_systeme_endomembranaire.pptx")

P = 'http://schemas.openxmlformats.org/presentationml/2006/main'

prs = Presentation(PPTX)
print("=== OUVERTURE python-pptx: OK, slides =", len(prs.slides._sldIdLst))

z = zipfile.ZipFile(PPTX)
bad = z.testzip()
print("=== ZIP integrity:", "OK" if bad is None else f"CORROMPU {bad}")

media = [n for n in z.namelist() if n.startswith('ppt/media/')]
print("=== media embedded:", len(media), "fichiers")

errors = []
for idx, slide in enumerate(prs.slides, start=1):
    el = slide._element
    spids = set()
    for shp in slide.shapes:
        spids.add(str(shp.shape_id))
    # transition
    trans = el.find(qn('p:transition'))
    trans_type = None
    if trans is not None:
        for child in trans:
            trans_type = etree.QName(child).localname
    # timing
    timing = el.find(qn('p:timing'))
    n_effects = 0
    n_builds = 0
    spids_animated = set()
    if timing is not None:
        n_effects = len(timing.findall('.//' + qn('p:animEffect')))
        n_sets = len(timing.findall('.//' + qn('p:set')))
        n_anim = len(timing.findall('.//' + qn('p:anim')))
        n_builds = len(timing.findall(qn('p:bldLst') + '/' + qn('p:bldP')))
        for t in timing.findall('.//' + qn('p:spTgt')):
            spids_animated.add(t.get('spid'))
    # text
    texts = []
    for sp in el.findall('.//' + qn('p:txBody')):
        txt = " ".join("".join(t.text or "" for t in p.findall('.//' + qn('a:t'))) for p in sp.findall(qn('a:p')))
        texts.append(txt.strip())
    title = texts[0] if texts else ""
    # checks
    if trans is None:
        errors.append(f"slide {idx}: pas de transition")
    if timing is None:
        errors.append(f"slide {idx}: pas de timing")
    else:
        if n_effects == 0:
            errors.append(f"slide {idx}: pas d'effet d'animation")
        if n_sets == 0:
            errors.append(f"slide {idx}: pas de set visibility")
    if not spids_animated:
        errors.append(f"slide {idx}: aucun spid animé")
    # spid referenced but missing
    missing = spids_animated - spids
    if missing:
        errors.append(f"slide {idx}: spid(s) animé(s) introuvable(s): {missing}")
    # shapes not animated at all (warn only)
    all_spids = set(spids) - spids_animated
    print(f"slide {idx:>2} | trans={trans_type or 'ABSENT':<6} | effets={n_effects:>2} "
          f"(set={n_sets:>2}, fly={n_anim:>2}, bldP={n_builds}) | shapes={len(spids)} "
          f"| non-animés={sorted(all_spids) if all_spids else '-'} | {title[:60]}")

print("\n=== TEXTES COMPLETS ===")
for idx, slide in enumerate(prs.slides, start=1):
    print(f"\n----- SLIDE {idx} -----")
    for sp in slide._element.findall('.//' + qn('p:txBody')):
        for p in sp.findall(qn('a:p')):
            txt = "".join(t.text or "" for t in p.findall('.//' + qn('a:t'))).strip()
            if txt:
                print("  ", txt)

print("\n=== CONCLUSION RÉVISION ===")
if errors:
    for e in errors:
        print("ERREUR:", e)
else:
    print("Aucune erreur structurelle détectée.")
