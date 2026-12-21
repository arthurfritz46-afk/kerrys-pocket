# kerrys-pocket — La Scapula : l'omoplate expliquée en 3D

Un modèle 3D **professionnel et explicatif** de l'omoplate (scapula droite), pensé
pour être compréhensible même par un enfant : couleurs simples, légendes cliques,
fiches d'information en français et modes d'articulation.

## Lancer le visualiseur

```bash
python3 tools/server.py 8000
# puis ouvrir http://localhost:8000
```

## Ce que contient le site (`site/`)

- **3 modes** : *Os naturel* (ivoire) · *Muscles* (rouge = origine, bleu = insertion,
  turquoise = cartilage) · *Articulations* (humérus fantôme, clavicle, côtes).
- **16 repères anatomiques** cliqués → fiche d'information simple (anatomie,
  enfant, gestes quotidiens) + focus caméra.
- **Légende des couleurs** permanente, rotations de faits insolites, navigation
  clavier (1/2/3, Échap), 4 vues + réinitialisation.

## Pipeline de génération (`tools/`)

Le modèle n'est pas téléchargé : il est **généré procéduralement** (aucune ressource
réseau requise, licence libre garantie).

```bash
.venv/bin/python tools/generate_scapula.py   # SDF anatomique -> assets/scapula.glb
.venv/bin/python tools/export_landmarks.py   # repères -> site/data/landmarks.json
```

- `generate_scapula.py` : champ de distance analytique (contour, épine, acromion,
  coracoïde, glène concave, fosses), marching cubes, lissage Taubin, découpe à
  130 k triangles, classification couleurs (bords feutrés), exports GLB/PLY.
- `export_landmarks.py` : les 16 repères calculés sur le maillage (distance < 10 mm).
- Couleurs exportées en **linéaire** dans le GLB (three.js `COLOR_0` = linéaire) —
  les apercus Python, eux, affichent le sRGB brut.

## Dépendances

- Python : `numpy`, `scikit-image`, `scipy`, `trimesh`, `fast-simplification`, `pillow`
  (dans `.venv/`).
- Web : `three@0.170` vendorisé dans `site/vendor/three/` (aucun CDN, fonctionne
  hors-ligne).

## Tests

```bash
node tools/webtest.mjs   # nécessite : npm install --no-save puppeteer-core @sparticuz/chromium
```

Charge la page dans Chromium headless, capture les erreurs console et produit
`previews/web_*.png`.

## Aperçus

`previews/` contient les rendus de contrôle (postérieur, antérieur, latéral,
séro-latéral) ainsi que les captures du site.
