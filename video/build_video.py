#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Assemble la vidéo verticale 9:16 « Victor et Alma, la course des billes » :
  - effet Ken Burns (zoom/pan) sur chaque image
  - fondus enchaînés entre les scènes
  - sous-titres incrustés synchronisés sur la voix off
  - mixage de la narration aux bons décalages
"""
import os
import re
import json
import wave
import struct
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
ROOT = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(ROOT, "images")
AUD = os.path.join(ROOT, "audio")
WORK = os.path.join(ROOT, "work")
OUT = ROOT  # fichier final à la racine de video/ (chemin simple, persisté)
os.makedirs(WORK, exist_ok=True)
os.makedirs(OUT, exist_ok=True)

W, H = 1080, 1920
FPS = 30
LEAD = 0.25      # silence avant la voix dans une scène
TAIL = 0.55      # respiration après la voix
XFADE = 0.45     # durée du fondu enchaîné
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# ---------------------------------------------------------------- scènes ----
# (id, [images], texte de la narration, durée minimale)
SCENES = [
    ("s01", ["scene1.jpg"],
     "Dans cette ville, le jour de tes 12 ans, tu entres dans un circuit à billes "
     "géant qui décide du reste de ta vie. Trois arrivées possibles.", 0),
    ("s02", ["scene2a.jpg", "scene2b.jpg", "scene2c.jpg"],
     "La Cité d'or, où tout le monde vit dans le luxe et où personne ne travaille. "
     "La Ville-usine, où on passe 12 heures par jour dans des usines immenses. "
     "Et la Ville inachevée : on te donne une boîte à outils, on te dit bonne chance. "
     "Là-bas, même les escaliers s'arrêtent au milieu. Les enfants grandissent avec "
     "leurs parents. Mais une fois la course terminée, tu ne peux plus jamais quitter "
     "ta nouvelle maison.", 0),
    ("s03", ["scene3.jpg"],
     "Moi, c'est Victor. Elle, c'est ma sœur jumelle, Alma. J'ai 3 minutes de plus "
     "qu'elle, je lui rappelle tous les jours. On a grandi à la Ville-usine en rêvant "
     "d'une belle maison à deux à la Cité d'or. On avait même construit une toute "
     "petite maison dans notre chambre.", 0),
    ("s04", ["scene4.jpg"],
     "Mais il faut que tu saches une chose. Dans chaque bille, il y a un bouton rouge "
     "qui permet de rouler en arrière. Et à chaque seconde où tu appuies, ton corps "
     "vieillit d'un an. Notre voisin voulait tellement la Cité d'or qu'il y est arrivé "
     "à 70 ans. Il a adoré. Surtout les siestes.", 0),
    ("s05", ["scene5.jpg"],
     "Aujourd'hui, c'était notre anniversaire. Papa nous a serrés très fort, "
     "peut-être pour la dernière fois.", 3.2),
    ("s06", ["scene6.jpg"],
     "Les portes sont ouvertes.", 3.0),
    ("s07", ["scene7.jpg"],
     "Au début, c'était le plus beau jour de ma vie. Des loopings, des tunnels, des "
     "sauts au-dessus des nuages. Tout se passait parfaitement, jusqu'à ce que je voie "
     "la bille d'Alma coincée sur une plateforme qui s'effondrait. Moi, j'arrivais déjà "
     "à la Cité d'or. Revenir jusqu'à elle, c'était 50 secondes. 50 ans de ma vie.", 0),
    ("s08", ["scene8.jpg"],
     "Et là, je l'ai entendue crier : « Victor, m'oublie pas, d'accord ? » Je me suis "
     "souvenu de notre promesse quand on était petits : on vieillira ensemble. Je "
     "préférais 10 ans avec ma sœur que 60 sans elle.", 0),
    ("s09", ["scene9.jpg"],
     "Alors j'ai appuyé. 10 secondes : j'étais déjà un homme. 20 secondes : j'avais la "
     "barbe de papa. « Arrête, tu perds toute ta vie à cause de moi ! » Je n'ai pas "
     "lâché. 40 secondes : mes cheveux étaient gris. Mes mains tremblaient. 50 secondes : "
     "j'étais un vieux monsieur. Elle avait toujours 12 ans. J'ai poussé sa bille sur la "
     "voie de secours, et on a fini tous les deux à la Ville inachevée.", 0),
    ("s10", ["scene10.jpg"],
     "« Victor, qu'est-ce que t'as fait ? » C'était il y a 10 ans. Depuis, on a "
     "construit la maison de nos rêves, planche par planche. Alma a 22 ans. Mon corps "
     "en a 72. Chaque matin, elle demande comment va mon dos. Avant, j'avais 3 minutes "
     "de plus que ma jumelle. Maintenant, j'ai 50 ans de plus. Je referais tout demain.", 0),
]

END_CARD = 3.6


def audio_duration(path):
    out = subprocess.run([FF, "-i", path], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", out)
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg failed:\n{' '.join(cmd)}\n{p.stderr[-3000:]}")
    return p


# ------------------------------------------------------------ sous-titres ---
def chunks(text, maxlen=62):
    """Découpe la narration en sous-titres courts, en coupant de préférence
    aux ponctuations (virgules, deux-points) puis aux espaces."""
    sents = re.split(r"(?<=[.!?])\s+", text.strip())
    out = []
    for s in sents:
        if len(s) <= maxlen:
            out.append(s)
            continue
        clauses = re.split(r"(?<=[,;:…—])\s+", s)
        cur = ""
        for c in clauses:
            if not cur:
                cur = c
            elif len(cur) + 1 + len(c) <= maxlen:
                cur += " " + c
            else:
                out.append(cur)
                cur = c
        if cur:
            out.append(cur)
    # fusionne les fragments trop courts avec le suivant (évite les flashs)
    merged = []
    for c in out:
        if merged and len(merged[-1]) < 26 and len(merged[-1]) + 1 + len(c) <= 80:
            merged[-1] += " " + c
        else:
            merged.append(c)
    clean = []
    for c in merged:
        c = c.replace("«", "").replace("»", "")
        c = re.sub(r"\s+", " ", c).strip()
        if c:
            clean.append(c)
    return clean


def ass_time(t):
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h:d}:{m:02d}:{s:05.2f}"


ASS_HEADER = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Sub,DejaVu Sans,50,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,60,60,310,1
Style: Title,DejaVu Sans,90,&H0000D7FF,&H00FFFFFF,&H00101010,&H80000000,-1,0,0,0,100,100,2,0,1,6,3,2,70,70,300,1
Style: Card,DejaVu Sans,74,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,1,0,1,5,2,5,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def build_timeline():
    """Calcule les durées, les offsets vidéo et les sous-titres."""
    scenes, t = [], 0.0
    for i, (sid, imgs, text, mind) in enumerate(SCENES):
        ad = audio_duration(os.path.join(AUD, f"scene{int(sid[1:])}.mp3"))
        dur = max(LEAD + ad + TAIL, mind)
        start = t - (XFADE if i else 0)
        scenes.append(dict(id=sid, imgs=imgs, text=text, ad=ad, dur=dur,
                           start=start, voice_at=start + LEAD))
        t = start + dur
    return scenes, t


def subtitle_events(scenes):
    ev = []
    for sc in scenes:
        cs = chunks(sc["text"])
        total = sum(len(c) for c in cs)
        cur = sc["voice_at"]
        span = sc["ad"]
        for j, c in enumerate(cs):
            d = span * len(c) / total
            st, en = cur, cur + max(d, 1.0)
            if j == len(cs) - 1:
                en = min(sc["voice_at"] + span + 0.15, sc["start"] + sc["dur"])
            ev.append((st, en, c))
            cur += d
    return ev


# ----------------------------------------------------------- rendu scènes ---
def make_part(img, dur, out, direction=1):
    """Zoom lent (Ken Burns) sur une image -> clip 1080x1920."""
    n = max(int(dur * FPS), 2)
    z0, z1 = 1.0, 1.13
    if direction < 0:
        z0, z1 = 1.13, 1.0
    zexpr = f"{z0}+({z1}-{z0})*on/{n}"
    # léger panoramique horizontal, alterné selon la scène
    px = "'iw/2-(iw/zoom/2)'" if direction > 0 else "'iw/2-(iw/zoom/2)+(iw/60)*sin(on/40)'"
    vf = (
        f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,"
        f"crop={W*2}:{H*2},"
        f"zoompan=z='{zexpr}':x={px}:y='ih/2-(ih/zoom/2)':d={n}:s={W}x{H}:fps={FPS},"
        f"format=yuv420p"
    )
    run([FF, "-y", "-loop", "1", "-i", img, "-vf", vf,
         "-frames:v", str(n), "-r", str(FPS),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
         "-pix_fmt", "yuv420p", out])
    return out


def make_text_card(bg, lines, out, dur=END_CARD):
    """Carte de fin : image assombrie + texte."""
    base = Image.open(bg).convert("RGB").resize((W, H), Image.LANCZOS)
    base = base.filter(ImageFilter.GaussianBlur(6))
    ov = Image.new("RGB", (W, H), (8, 10, 18))
    base = Image.blend(base, ov, 0.68)
    d = ImageDraw.Draw(base)
    f_big = ImageFont.truetype(FONT, 96)
    f_mid = ImageFont.truetype(FONT, 58)
    f_sm = ImageFont.truetype(FONT, 46)

    def center(txt, y, font, fill, stroke=4):
        bb = d.textbbox((0, 0), txt, font=font, stroke_width=stroke)
        d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y), txt, font=font,
               fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))

    center("VICTOR & ALMA", 620, f_big, (255, 214, 0))
    center("La course des billes", 760, f_mid, (255, 255, 255))
    d.line([(W // 2 - 150, 880), (W // 2 + 150, 880)], fill=(255, 214, 0), width=5)
    center("Et toi,", 990, f_sm, (235, 235, 235))
    center("qu'aurais-tu choisi ?", 1060, f_sm, (235, 235, 235))
    base.save(out)
    return make_part(out, dur, out.replace(".png", ".mp4"), 1)


# ------------------------------------------------------------------ audio ---
def read_wav(path):
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        data = w.readframes(n)
    return np.frombuffer(data, dtype=np.int16).reshape(-1, 2).astype(np.float32) / 32768.0


def build_audio(scenes, total):
    SR = 48000
    buf = np.zeros((int(total * SR) + SR, 2), dtype=np.float32)
    for sc in scenes:
        raw = os.path.join(WORK, sc["id"] + ".wav")
        run([FF, "-y", "-i", os.path.join(AUD, f"scene{int(sc['id'][1:])}.mp3"),
             "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", raw])
        a = read_wav(raw)
        i0 = int(sc["voice_at"] * SR)
        i1 = min(i0 + len(a), len(buf))
        buf[i0:i1] += a[: i1 - i0]
    # normalisation douce + fondu global
    peak = np.max(np.abs(buf)) or 1.0
    buf = buf / peak * 0.89
    f = int(0.4 * SR)
    buf[:f] *= np.linspace(0, 1, f)[:, None]
    buf[-f:] *= np.linspace(1, 0, f)[:, None]
    out = os.path.join(WORK, "mix.wav")
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(buf, -1, 1) * 32767).astype(np.int16).tobytes())
    return out


# ------------------------------------------------------------------- main ---
def main():
    scenes, total = build_timeline()
    print(f"[i] durée estimée : {total:.1f}s ({int(total // 60)}:{total % 60:04.1f})")

    silent = os.path.join(WORK, "silent.mp4")
    reuse = os.environ.get("REUSE") and os.path.exists(silent)

    # 1. clips de chaque scène (les scènes multi-images sont découpées)
    parts = []
    if reuse:
        print("  [=] montage image réutilisé (silent.mp4)")

    if not reuse:
        for idx, sc in enumerate(scenes):
            n = len(sc["imgs"])
            for k, img in enumerate(sc["imgs"]):
                d = sc["dur"] / n
                p = os.path.join(WORK, f"{sc['id']}_{k}.mp4")
                make_part(os.path.join(IMG, img), d, p, 1 if (idx + k) % 2 == 0 else -1)
                parts.append((sc["id"], k, p, d))
            print(f"  [ok] {sc['id']} ({n} img, {sc['dur']:.1f}s)")

        # 2. carte de fin
        end_png = os.path.join(WORK, "endcard.png")
        end_mp4 = make_text_card(os.path.join(IMG, "scene10.jpg"), [], end_png)
        parts.append(("end", 0, end_mp4, END_CARD))
        print("  [ok] carte de fin")

        # 3. fondus enchaînés -> vidéo muette
        inputs, filters = [], []
        for p in parts:
            inputs += ["-i", p[2]]
        cur = "[0:v]"
        offset = 0.0
        for i in range(1, len(parts)):
            offset += parts[i - 1][3] - XFADE
            lbl = f"[v{i}]"
            filters.append(f"{cur}[{i}:v]xfade=transition=fade:duration={XFADE}:offset={offset:.3f}{lbl}")
            cur = lbl
        vfilter = ";".join(filters) + f";{cur}format=yuv420p[vout]"
        silent = os.path.join(WORK, "silent.mp4")
        run([FF, "-y", *inputs, "-filter_complex", vfilter, "-map", "[vout]",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
             "-pix_fmt", "yuv420p", "-r", str(FPS), silent])
        print("  [ok] montage image (fondus)")

    # 4. sous-titres
    evs = subtitle_events(scenes)
    ass = ASS_HEADER
    for st, en, txt in evs:
        txt = txt.replace("\n", " ").replace("{", "(").replace("}", ")")
        ass += f"Dialogue: 0,{ass_time(st)},{ass_time(en)},Sub,,0,0,0,,{txt}\n"
    ass += (f"Dialogue: 0,{ass_time(total)},{ass_time(total + END_CARD - 0.2)},Card,,0,0,0,,"
            "Et toi, qu'aurais-tu choisi ?\n")
    ass_path = os.path.join(WORK, "subs.ass")
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(ass)

    # 5. audio + incrustation des sous-titres
    audio = build_audio(scenes, total + END_CARD)
    final = os.path.join(OUT, "victor_et_alma_la_course_des_billes.mp4")
    run([FF, "-y", "-i", silent, "-i", audio,
         "-vf", f"subtitles={ass_path}:fontsdir=/usr/share/fonts/truetype/dejavu,format=yuv420p",
         "-map", "0:v", "-map", "1:a",
         "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p",
         "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", final])
    print(f"[OK] {final}")
    meta = dict(duration=total + END_CARD, scenes=len(SCENES),
                subtitles=len(evs), file=final)
    with open(os.path.join(OUT, "infos.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
