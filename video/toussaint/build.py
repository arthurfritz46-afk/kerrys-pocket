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
LEAD = 0.45      # silence avant la voix dans une scène
TAIL = 1.10      # respiration après la voix
ATEMPO = 0.88    # ralentit légèrement la diction (récit solennel)
XFADE = 0.45     # durée du fondu enchaîné
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# ---------------------------------------------------------------- scènes ----
# (id, [images], texte de la narration, durée minimale)
SCENES = [
    ("s01", ["s01_cell.jpg"],
     "Un homme grelotte seul dans une cellule, au fond des montagnes de France. "
     "Napoléon pense qu'il vient d'éteindre une révolution. Il se trompe.", 11.0),
    ("s02", ["s02_plantation.jpg"],
     "Saint-Domingue, vers 1743. Un enfant naît esclave sur la plantation Bréda. "
     "Il soigne les bêtes, apprend les plantes, puis à lire. Vers la trentaine, "
     "il est affranchi. Personne ne sait encore qui il deviendra.", 18.0),
    ("s03", ["s03_revolt.jpg"],
     "Août 1791. La plaine du Nord s'embrase : les esclaves se soulèvent. Toussaint "
     "les rejoint. Il soigne, il organise, puis il commande. Bientôt, on l'appelle "
     "Louverture.", 17.0),
    ("s04", ["s04_general.jpg"],
     "En 1794, la France abolit l'esclavage, et Toussaint se range à ses côtés. Il "
     "repousse les Espagnols et les Anglais. En 1801, il donne à l'île une "
     "constitution et devient gouverneur à vie. À Paris, un homme n'apprécie pas du "
     "tout : Napoléon Bonaparte.", 22.0),
    ("s05", ["s05_fleet.jpg"],
     "Début 1802, des dizaines de navires apparaissent à l'horizon. À leur tête, le "
     "général Leclerc, beau-frère de Napoléon. Officiellement, il vient maintenir "
     "l'ordre. En réalité, il doit briser Toussaint.", 18.0),
    ("s06", ["s06a_trap.jpg", "s06b_ship.jpg"],
     "Après des mois de combats, Toussaint accepte la paix. Puis, en juin, on "
     "l'invite à un rendez-vous. C'est un piège. Arrêté, embarqué de force, il "
     "aurait lancé qu'on n'avait abattu que le tronc de l'arbre de la liberté, et "
     "qu'il repousserait par ses racines.", 21.0),
    ("s07", ["s07a_fortress.jpg", "s07b_cell.jpg"],
     "On l'enferme au fort de Joux, dans le Jura. Loin de sa famille, sans procès, "
     "dans le froid. Le 7 avril 1803, il meurt. Napoléon croit l'histoire terminée.", 18.0),
    ("s08", ["s08_victory.jpg"],
     "Mais les racines tiennent. Dessalines reprend le combat. Le 18 novembre 1803, "
     "à Vertières, l'armée française est vaincue. Le 1er janvier 1804, Haïti "
     "proclame son indépendance. Napoléon avait enfermé un homme. Il n'a jamais pu "
     "enfermer la liberté.", 21.0),
]

# étiquette de chapitre affichée en haut de l'écran (lieu · date)
LABELS = {
    "s01": "Fort de Joux · 1802",
    "s02": "Saint-Domingue · vers 1743",
    "s03": "Plaine du Nord · août 1791",
    "s04": "1794 – 1801",
    "s05": "Cap Français · début 1802",
    "s06": "Juin 1802",
    "s07": "Fort de Joux · 1803",
    "s08": "Vertières · 18 novembre 1803",
}

END_CARD = 4.6


def audio_duration(path):
    out = subprocess.run([FF, "-i", path], capture_output=True, text=True).stderr
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", out)
    h, mi, s = m.groups()
    return (int(h) * 3600 + int(mi) * 60 + float(s)) / ATEMPO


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
Style: Label,DejaVu Sans,38,&H00B4D4E8,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,2,0,1,3,2,7,70,70,230,1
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
    f_big = ImageFont.truetype(FONT, 76)
    f_mid = ImageFont.truetype(FONT, 58)
    f_sm = ImageFont.truetype(FONT, 46)

    def center(txt, y, font, fill, stroke=4, maxw=W - 110):
        size = font.size
        while size > 22 and d.textbbox((0, 0), txt, font=font,
                                       stroke_width=stroke)[2] > maxw:
            size -= 2
            font = ImageFont.truetype(FONT, size)
        bb = d.textbbox((0, 0), txt, font=font, stroke_width=stroke)
        d.text(((W - (bb[2] - bb[0])) / 2 - bb[0], y), txt, font=font,
               fill=fill, stroke_width=stroke, stroke_fill=(0, 0, 0))

    OR = (212, 175, 55)
    center("TOUSSAINT LOUVERTURE", 600, f_big, OR)
    center("1743 – 1803", 730, f_mid, (255, 255, 255))
    d.line([(W // 2 - 175, 830), (W // 2 + 175, 830)], fill=OR, width=5)
    center("« En me renversant, on n'a abattu", 950, f_sm, (238, 238, 238))
    center("que le tronc de l'arbre de la liberté ;", 1020, f_sm, (238, 238, 238))
    center("il repoussera par les racines. »", 1090, f_sm, (238, 238, 238))
    center("Il est mort en prison.", 1195, f_sm, OR)
    center("La liberté, elle, est sortie.", 1258, f_sm, OR)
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
             "-filter:a", f"atempo={ATEMPO}", "-ar", str(SR), "-ac", "2",
             "-c:a", "pcm_s16le", raw])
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
            sc["imgs"] = [i for i in sc["imgs"] if os.path.exists(os.path.join(IMG, i))] or sc["imgs"][:1]
            n = len(sc["imgs"])
            for k, img in enumerate(sc["imgs"]):
                d = sc["dur"] / n
                p = os.path.join(WORK, f"{sc['id']}_{k}.mp4")
                make_part(os.path.join(IMG, img), d, p, 1 if (idx + k) % 2 == 0 else -1)
                parts.append((sc["id"], k, p, d))
            print(f"  [ok] {sc['id']} ({n} img, {sc['dur']:.1f}s)")

        # 2. carte de fin
        end_png = os.path.join(WORK, "endcard.png")
        end_mp4 = make_text_card(os.path.join(IMG, "s08_victory.jpg"), [], end_png)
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
    # étiquettes lieu · date, en haut de l'écran
    for sc in scenes:
        lab = LABELS.get(sc["id"])
        if not lab:
            continue
        st = sc["start"] + 0.6
        en = min(sc["start"] + sc["dur"] - 0.15, sc["voice_at"] + sc["ad"] + 0.7)
        ass += f"Dialogue: 1,{ass_time(st)},{ass_time(en)},Label,,0,0,0,,{lab}\n"
    ass_path = os.path.join(WORK, "subs.ass")
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(ass)

    # 5. audio + incrustation des sous-titres
    audio = build_audio(scenes, total + END_CARD)
    final = os.path.join(OUT, "toussaint_louverture_enferme_dans_le_froid.mp4")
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
