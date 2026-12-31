---
name: short-montage
description: Pour un short créé depuis un sujet : trouve les visuels, génère la voix et les sous-titres, puis monte un short à partir de short.json. À utiliser pour monter, refaire ou retoucher un short existant.
---

# Monter le short

## Choisir les visuels

Prévois un changement de visuel toutes les 2 à 4 secondes. Dans l'ordre de préférence :

1. Les images et vidéos de la personne, copiées dans `medias/`.
2. Une image libre : `python outil/short.py images projets/nom "red octopus" --nombre 4`. Cherche en anglais. Ouvre chaque image avant de la choisir et écarte celles qui ont un logo, un texte ou un filigrane.
3. Une carte dessinée, pour un chiffre ou un mot fort.

La recherche passe par Openverse, sans compte, mais avec 10 recherches par jour : groupe-les. Avec une clé gratuite dans `PEXELS_API_KEY`, elle passe par Pexels, et c'est mieux si on fait plusieurs shorts.
Les bandes-annonces, captures de jeux et affiches appartiennent à leurs auteurs : ne les télécharge pas de toi-même.

```json
"visuels": [
  {"fichier": "medias/red-octopus-1.jpg", "mouvement": "avant"},
  {"fichier": "medias/capture.png", "cadrage": "entier"},
  {"fichier": "medias/clip.mp4", "debut": 3.5},
  {"carte": {"grand": "3", "titre": "cœurs", "palette": "nuit"}}
]
```

- `mouvement`, pour une image : `avant`, `arriere`, `gauche`, `droite`.
- `cadrage` : `entier` montre tout le visuel sur un fond flou. Utile pour une image large.
- `palette` : `nuit`, `braise`, `foret`, `encre`.

Un média ajouté à la main se déclare dans `medias/credits.json` :

```json
{"capture.png": {"titre": "Capture", "auteur": "Kibo", "licence": "création personnelle"}}
```

## Régler le style

Dans `short.json`, au choix :

- `voix` : `{"nom": "ff_siwis", "vitesse": 1.1}`
- `style` : `{"accent": "#FFD60A", "taille": 124, "mots_par_ligne": 3, "majuscules": true}`
- `musique` : `"medias/fond.mp3"`. Elle baisse seule quand la voix parle. `volume_musique` vaut 0.18.

## Lancer

```
python outil/short.py verifier projets/nom
python outil/short.py tout projets/nom
```

Le premier lancement télécharge le modèle de voix, environ 350 Mo.

## Contrôler avant de livrer

Extrais une image toutes les 2 secondes et regarde-les :
`ffmpeg -i sortie/short.mp4 -vf "fps=1/2,scale=300:-1,tile=5x4" -frames:v 1 sortie/planche.png`

- Les sous-titres se lisent sur chaque visuel.
- Aucun sujet important n'est coupé ou caché.
- L'accroche se comprend sans le son.

Tu n'entends pas la voix : demande à la personne d'écouter les noms propres.

## Retoucher ailleurs

- DaVinci Resolve : onglet Edit, clic droit dans le Media Pool, importer `sortie/davinci.xml`, puis `sortie/sous-titres.srt`. Le XML contient les chemins complets : ne déplace pas le projet avant l'import.
- CapCut : glisser les fichiers de `sortie/capcut/` dans l'ordre des numéros, puis importer le `.srt`.

Dans les deux cas, les plans arrivent sans sous-titres incrustés et sans la musique.
