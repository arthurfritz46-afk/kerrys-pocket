#!/usr/bin/env python3
"""Generate a self-contained web version of the PPTX (viewable in any browser)."""
import os, html, base64
from pptx import Presentation
from pptx.oxml.ns import qn

BASE = os.path.dirname(os.path.abspath(__file__))
PPTX = os.path.join(BASE, "Le_systeme_endomembranaire.pptx")
OUT = os.path.join(BASE, "presentation.html")

def b64(path):
    with open(path, 'rb') as f:
        return base64.b64encode(f.read()).decode()

PPTX_B64 = b64(PPTX)

BG_FILES = {
    'title': 'title_bg.jpg', 'p01': 'network_bg.jpg', 'p02': 'vesicle_bg.jpg',
    'p03': 're_smooth_bg.jpg', 'p04': 're_rough_bg.jpg', 'p05': 're_smooth_bg.jpg',
    'p06': 'protein_bg.jpg', 'p07': 'golgi_bg.jpg', 'p08': 'golgi_bg.jpg',
    'p09': 'vesicle_bg.jpg', 'p10': 'lysosome_bg.jpg', 'p11': 'lysosome_bg.jpg',
    'p12': 'autophagy_bg.jpg', 'p13': 'autophagy_bg.jpg', 'p14': 'title_bg.jpg',
    'p15': 'disease_bg.jpg', 'end': 'title_bg.jpg',
}
BG_KEYS = ['title', 'p01', 'p02', 'p03', 'p04', 'p05', 'p06', 'p07', 'p08',
           'p09', 'p10', 'p11', 'p12', 'p13', 'p14', 'p15', 'end']
BGS_B64 = {name: b64(os.path.join(BASE, "img", "blur", name)) for name in set(BG_FILES.values())}

def para_runs(p_el):
    runs = []
    for r in p_el.findall(qn('a:r')):
        rPr = r.find(qn('a:rPr'))
        bold = False
        if rPr is not None and rPr.get('b') in ('1', 'true'):
            bold = True
        t = r.find(qn('a:t'))
        runs.append((t.text or '', bold))
    return runs

def shape_texts(shape):
    if not shape.has_text_frame:
        return []
    out = []
    for p in shape.text_frame._txBody.findall(qn('a:p')):
        runs = para_runs(p)
        if runs:
            txt = ''.join(r[0] for r in runs)
            if txt.strip():
                out.append({'text': txt.strip(), 'lead': runs[0][1]})
    return out

def extract(slide):
    items = []
    for shape in slide.shapes:
        texts = shape_texts(shape)
        if not texts:
            continue
        items.append({
            'top': shape.top / 914400.0,
            'left': shape.left / 914400.0,
            'texts': texts,
            'is_round': shape._element.spPr is not None and \
                shape._element.spPr.find(qn('a:prstGeom')) is not None and \
                shape._element.spPr.find(qn('a:prstGeom')).get('prst') == 'roundRect',
        })
    return items

prs = Presentation(PPTX)
slides_html = []

for i, slide in enumerate(prs.slides):
    items = extract(slide)
    flat = [(t['text'], t['lead']) for it in items for t in it['texts']]
    all_texts = [t for t, _ in flat]
    joined = ' | '.join(all_texts)
    bg = BG_FILES[BG_KEYS[i]]
    bg_uri = 'data:image/jpeg;base64,' + BGS_B64[bg]

    if 'LE SYSTÈME ENDOMEMBRANAIRE' in joined:
        # ---- title slide ----
        top_chip = next((t for t in all_texts if 'COURS' in t), '')
        main = 'LE SYSTÈME ENDOMEMBRANAIRE'
        sub = next((t for t in all_texts if 'Réticulum' in t), '')
        pills = [t for t in all_texts if t in
                 ('15 points clés', 'Faculté de Médecine', 'Niveau I  ·  2026-2027')]
        pills_html = ''.join(
            f'<div class="pill" style="animation-delay:{0.9+k*0.15}s">{html.escape(p)}</div>'
            for k, p in enumerate(pills))
        slides_html.append(f'''
        <section class="slide" data-bg="{bg_uri}">
          <div class="title-wrap">
            <div class="chip glass" style="animation-delay:.1s">{html.escape(top_chip)}</div>
            <h1 class="main" style="animation-delay:.25s">{html.escape(main)}</h1>
            <div class="divider" style="animation-delay:.6s"></div>
            <p class="sub" style="animation-delay:.7s">{html.escape(sub)}</p>
            <div class="pills" style="animation-delay:.85s">{pills_html}</div>
          </div>
          <div class="foot" style="animation-delay:1.4s">Système endomembranaire — Biologie cellulaire</div>
        </section>''')
        continue

    # ---- content / conclusion slide ----
    num = next((t for t in all_texts if len(t) <= 2 and t.isdigit()), '')
    is_concl = 'CONCLUSION' in all_texts
    title = ''
    for it in items:
        for t in it['texts']:
            if it['top'] < 1.8 and len(t['text']) > 10 and t['text'] not in ('Système endomembranaire — Biologie cellulaire',):
                title = t['text']
                break
        if title:
            break
    bullets = []
    for it in items:
        if len(it['texts']) > 2:
            bullets = it['texts']
            break
    b_html = ''
    for k, b in enumerate(bullets):
        lead = html.escape(b['text'].split(' :')[0] + ' :') if ' :' in b['text'] else ''
        rest = html.escape(b['text'])
        if lead:
            rest = html.escape(b['text'])[len(lead):]
        b_html += (f'<div class="bullet" style="animation-delay:{0.5+k*0.13}s">'
                   f'<span class="bdot"></span><span><b>{lead}</b>{rest}</span></div>')
    footer_txt = next((t for t in all_texts if 'Système endomembranaire' in t), '')
    thanks = next((t for t in all_texts if 'Merci' in t), '')
    thanks_html = f'<div class="pill thanks glass" style="animation-delay:1.5s">{html.escape(thanks)}</div>' if thanks else ''
    if is_concl:
        slides_html.append(f'''
        <section class="slide" data-bg="{bg_uri}">
          <div class="title-wrap">
            <div class="chip glass" style="animation-delay:.1s">CONCLUSION</div>
            <h1 class="main" style="animation-delay:.25s">Un système intégré : fabriquer, trier, transporter, recycler</h1>
          </div>
          <div class="card glass" style="animation-delay:.5s">{b_html}</div>
          {thanks_html}
          <div class="foot" style="animation-delay:1.6s">Système endomembranaire — Biologie cellulaire</div>
        </section>''')
    else:
        slides_html.append(f'''
        <section class="slide" data-bg="{bg_uri}">
          <div class="header glass" style="animation-delay:.1s">
            <div class="numchip" style="animation-delay:.2s">{html.escape(num)}</div>
            <div class="htitle" style="animation-delay:.3s">{html.escape(title)}</div>
          </div>
          <div class="card glass" style="animation-delay:.45s">{b_html}</div>
          <div class="foot" style="animation-delay:1.3s">{html.escape(footer_txt)}</div>
        </section>''')

html_doc = f'''<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Le système endomembranaire — présentation</title>
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  :root {{
    --accent:#00B7E3;
    --navy:#0E1B33;
    --body:#101D2E;
    --glass:rgba(255,255,255,.16);
    --glass-border:rgba(255,255,255,.55);
  }}
  html,body {{ height:100%; }}
  body {{
    font-family:"Segoe UI",Arial,sans-serif; background:#05080f; color:#fff;
    overflow:hidden;
  }}
  .slide {{
    position:absolute; inset:0; width:100vw; height:100vh;
    display:flex; flex-direction:column; align-items:center; justify-content:center;
    opacity:0; pointer-events:none;
    transition:opacity .7s ease;
  }}
  .slide.active {{ opacity:1; pointer-events:auto; }}
  .slide::before {{
    content:""; position:absolute; inset:0;
    background-image:var(--bgimg); background-size:cover; background-position:center;
    filter:blur(6px) brightness(.85);
    z-index:0;
  }}
  .glass {{
    background:var(--glass);
    border:1px solid var(--glass-border);
    border-radius:18px;
    box-shadow:0 18px 40px rgba(5,10,25,.45);
    backdrop-filter:blur(16px) saturate(1.25);
    -webkit-backdrop-filter:blur(16px) saturate(1.25);
    position:relative; z-index:2;
  }}
  /* title slide */
  .title-wrap {{ position:relative; z-index:2; text-align:center; display:flex; flex-direction:column; align-items:center; }}
  .chip {{ padding:.55rem 1.6rem; border-radius:999px; font-size:.85rem; letter-spacing:.12em; color:#fff; margin-bottom:1.6rem; }}
  .main {{ font-size:clamp(2rem,6vw,4.2rem); font-weight:800; letter-spacing:.01em; color:#fff; text-shadow:0 4px 24px rgba(0,0,0,.4); }}
  .divider {{ width:110px; height:5px; border-radius:99px; background:rgba(255,255,255,.8); margin:1.4rem 0 1.1rem; }}
  .sub {{ font-size:clamp(.95rem,1.8vw,1.35rem); color:#E8F4FA; letter-spacing:.02em; }}
  .pills {{ display:flex; gap:1rem; margin-top:2rem; flex-wrap:wrap; justify-content:center; }}
  .pill {{ padding:.6rem 1.4rem; border-radius:999px; font-size:.95rem; font-weight:600; color:#fff; }}
  .pill.thanks {{ padding:.7rem 2rem; font-size:1.1rem; margin-top:1.6rem; }}
  /* content slide */
  .header {{
    display:flex; align-items:center; gap:1.2rem;
    padding:1rem 1.6rem; width:min(92vw,1150px); border-radius:20px;
  }}
  .numchip {{
    flex:0 0 auto; width:88px; height:88px; border-radius:20px;
    background:linear-gradient(135deg,var(--accent),#0077B6);
    display:flex; align-items:center; justify-content:center;
    font-size:2rem; font-weight:800; color:#fff;
    box-shadow:0 10px 24px rgba(0,183,227,.45);
  }}
  .htitle {{ font-size:clamp(1.1rem,2.4vw,1.9rem); font-weight:700; color:var(--navy); }}
  .card {{
    width:min(90vw,1150px); margin-top:1.6rem; padding:2rem 2.4rem; border-radius:20px;
  }}
  .bullet {{ display:flex; gap:.8rem; margin-bottom:.95rem; font-size:clamp(.95rem,1.5vw,1.25rem); line-height:1.45; color:var(--body); animation:rise .6s ease both; }}
  .bullet:last-child {{ margin-bottom:0; }}
  .bdot {{ flex:0 0 auto; width:10px; height:10px; margin-top:.55em; border-radius:3px; background:var(--accent); }}
  .bullet b {{ color:#0A3D80; }}
  .foot {{ position:absolute; bottom:1.4rem; left:0; right:0; text-align:center; font-size:.8rem; color:rgba(255,255,255,.75); z-index:2; }}
  @keyframes rise {{ from {{ opacity:0; transform:translateY(22px); }} to {{ opacity:1; transform:translateY(0); }} }}
  .chip, .main, .divider, .sub, .pill, .header, .card, .foot {{ animation:rise .7s ease both; }}
  /* nav */
  .nav {{ position:fixed; bottom:1.4rem; right:1.4rem; z-index:20; display:flex; gap:.6rem; align-items:center; }}
  .nav button {{
    width:46px; height:46px; border-radius:50%; border:1px solid rgba(255,255,255,.5);
    background:rgba(255,255,255,.18); color:#fff; font-size:1.2rem; cursor:pointer;
    backdrop-filter:blur(10px); -webkit-backdrop-filter:blur(10px);
  }}
  .nav button:hover {{ background:rgba(255,255,255,.35); }}
  #counter {{ min-width:70px; text-align:center; font-size:.95rem; color:#fff; }}
  .download {{
    position:fixed; top:1.4rem; right:1.4rem; z-index:20;
    padding:.7rem 1.3rem; border-radius:999px; border:1px solid rgba(255,255,255,.55);
    background:rgba(0,183,227,.9); color:#04141d; font-weight:700; text-decoration:none;
    font-size:.95rem; backdrop-filter:blur(10px);
  }}
  .download:hover {{ background:#00B7E3; }}
</style>
</head>
<body>
<a class="download" href="data:application/vnd.openxmlformats-officedocument.presentationml.presentation;base64,{PPTX_B64}" download="Le_systeme_endomembranaire.pptx">⬇ Télécharger le PPTX</a>
<div class="nav">
  <button id="prev" title="Précédent">‹</button>
  <span id="counter">1 / {len(slides_html)}</span>
  <button id="next" title="Suivant">›</button>
</div>
{''.join(slides_html)}
<script>
  const slides = document.querySelectorAll('.slide');
  let cur = 0;
  const counter = document.getElementById('counter');
  function show(n) {{
    if (n < 0 || n >= slides.length) return;
    slides[cur].classList.remove('active');
    slides[cur].style.setProperty('--bgimg', 'url(' + slides[cur].dataset.bg + ')');
    cur = n;
    slides[cur].style.setProperty('--bgimg', 'url(' + slides[cur].dataset.bg + ')');
    slides[cur].classList.add('active');
    counter.textContent = (cur + 1) + ' / ' + slides.length;
  }}
  document.getElementById('prev').onclick = () => show(cur - 1);
  document.getElementById('next').onclick = () => show(cur + 1);
  document.addEventListener('keydown', (e) => {{
    if (e.key === 'ArrowRight' || e.key === ' ') show(cur + 1);
    if (e.key === 'ArrowLeft') show(cur - 1);
  }});
  show(0);
</script>
</body>
</html>'''

with open(OUT, 'w', encoding='utf-8') as f:
    f.write(html_doc)
print("HTML généré:", OUT, "| slides:", len(slides_html))
