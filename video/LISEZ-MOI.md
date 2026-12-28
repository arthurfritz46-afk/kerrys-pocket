# Victor et Alma — La course des billes

Vidéo verticale 9:16 (1080×1920, 30 i/s, ~2 min 41) adaptée du script fourni,
inspirée du format narratif de la vidéo TikTok de @tikcast_fr.

## Fichier final
`out/victor_et_alma_la_course_des_billes.mp4`

## Contenu
- 12 illustrations 3D style blocs (façon Roblox), générées sur mesure
- Voix off française (Victor, le narrateur), 10 segments
- Sous-titres incrustés, synchronisés sur la narration
- Effet Ken Burns (zoom lent) + fondus enchaînés entre les scènes
- Carte de fin « Et toi, qu'aurais-tu choisi ? » (appel à commenter)

## Scènes
| # | Début | Contenu |
|---|-------|---------|
| 1 | 0:00 | La règle du jeu — le circuit à billes |
| 2 | 0:09 | Les trois destins (Cité d'or / Ville-usine / Ville inachevée) |
| 3 | 0:35 | Victor et Alma, la maison en carton |
| 4 | 0:52 | Le bouton rouge et le compteur d'âge |
| 5 | 1:09 | Le dernier anniversaire |
| 6 | 1:16 | Les portes s'ouvrent |
| 7 | 1:18 | La course et la bille d'Alma bloquée |
| 8 | 1:38 | Le choix : « m'oublie pas » |
| 9 | 1:51 | Le prix : 50 ans en 50 secondes |
| 10 | 2:17 | Dix ans plus tard, la maison construite |
| fin | 2:38 | Carte de fin |

## Régénérer
```bash
pip install --break-system-packages imageio-ffmpeg numpy pillow
python3 video/build_video.py          # rendu complet (~8 min)
REUSE=1 python3 video/build_video.py  # réencode seulement (montage conservé)
```

Les images sont dans `images/`, les voix dans `audio/`, les intermédiaires dans `work/`.
Le style des sous-titres se règle dans `ASS_HEADER` (police, taille, marges).

## À savoir
- La musique et les bruitages ne sont pas inclus (ils étaient proposés, non écoutés
  dans le script) : ajoute une piste depuis la bibliothèque TikTok.
- L'histoire originale et ses visuels appartiennent à leur créateur. Pour publier,
  garde la structure et l'esprit, mais écris tes propres phrases avec tes personnages.
