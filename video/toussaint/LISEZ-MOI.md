# Toussaint Louverture, enfermé dans le froid

Vidéo verticale 9:16 (1080×1920, 30 i/s, **2 min 27**) — récit historique
cinématographique en 8 scènes.

## Fichier final
`toussaint_louverture_enferme_dans_le_froid.mp4`

## Contenu
- 9 illustrations photoréalistes (style « ultra-realistic cinematic still »),
  générées à partir d'un **portrait de référence** pour garder le même visage
  et le même uniforme d'une scène à l'autre
- Voix off française, ralentie à **0,88×** pour un débit solennel
- Sous-titres incrustés synchronisés + **étiquettes lieu · date** en haut
- Zoom lent (Ken Burns) + fondus enchaînés
- Carte de fin : le portrait, les dates et la citation de l'arbre de la liberté

## Découpage
| # | Début | Étiquette | Contenu |
|---|-------|-----------|---------|
| 1 | 0:00 | Fort de Joux · 1802 | L'accroche : la cellule, la neige |
| 2 | 0:11 | Saint-Domingue · vers 1743 | Né esclave, plantation Bréda |
| 3 | 0:29 | Plaine du Nord · août 1791 | La révolte, les champs en feu |
| 4 | 0:45 | 1794 – 1801 | Le général, la constitution |
| 5 | 1:07 | Cap Français · début 1802 | La flotte de Leclerc |
| 6 | 1:24 | Juin 1802 | Le piège, l'arrestation |
| 7 | 1:45 | Fort de Joux · 1803 | La prison, la mort |
| 8 | 2:02 | Vertières · 18 novembre 1803 | Les racines, l'indépendance |
| fin | 2:23 | — | Carte de fin + citation |

## Régénérer
```bash
pip install --break-system-packages imageio-ffmpeg numpy pillow
python3 video/toussaint/build.py
```

## Points de vigilance historiques
- La phrase sur l'arbre de la liberté est **rapportée** : le commentaire garde
  bien « il aurait lancé ».
- La date de naissance (1743) est approximative.
- **Drapeau de la scène 4** : l'image générée montre un drapeau bleu-rouge avec
  armoiries, alors qu'entre 1794 et 1801 Toussaint combat sous le drapeau
  français. À régénérer si tu veux une exactitude stricte.
- La scène 6 n'a qu'un seul plan (le guet-apens) : le plan du pont du navire
  n'a pas pu être généré (quota d'images atteint).
