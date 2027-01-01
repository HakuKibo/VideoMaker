---
name: derush
description: Dérushe une vidéo existante (live, VOD, rush, interview) et en monte des shorts verticaux sous-titrés. À utiliser dès qu'on donne une vidéo ou un lien de VOD pour en tirer des shorts ou des clips.
---

# Dérusher une vidéo et monter les shorts

`python` désigne le Python de `.venv`. S'il n'existe pas, suis la partie « Préparer » de la skill `short`.
Les commandes se lancent depuis la racine du dépôt.

## 1. Récupérer la vidéo

- Fichier local : utilise son chemin, sans le copier.
- Lien de VOD : la personne doit en avoir les droits. Installe `yt-dlp` dans `.venv`.
- VOD de plus d'une heure : ne télécharge pas tout. Prends d'abord le son seul (`-f Audio_Only` sur Twitch), repère les scènes, puis télécharge seulement leur partie : `yt-dlp -f FORMAT --download-sections "*5:01:00-5:06:00" -o scene.mp4 LIEN`.

## 2. Analyser

`python outil/derush.py analyser chemin/scene.mp4 nom-du-projet`

Ajoute `--modele large-v3-turbo` pour une scène courte : c'est plus lent et nettement plus juste. Donne `--langue fr` si tu connais la langue. Ne force jamais une langue qui n'est pas parlée : le texte serait traduit.

Lis ensuite `projets/nom/transcription.txt`. Chaque ligne donne les secondes, le texte, `[SON FORT]` quand ça s'emballe et `[AUTRE VOIX ?]` quand la voix est nettement plus faible que d'habitude.

`[AUTRE VOIX ?]` n'est qu'un indice. Confirme sur la caméra : si la bouche du streamer est fermée pendant la phrase, c'est un coéquipier. Signale à la personne les phrases dont tu n'es pas sûr.

## 3. Choisir les moments

Regarde les images, pas seulement le texte : une bonne scène peut être muette, et un son fort peut être une alerte de stream.
`python outil/derush.py apercu projets/nom 120 122 124`

Garde un moment s'il a un enjeu, un basculement et une réaction. Il doit se comprendre sans le reste du live.
Propose trois à cinq moments dans un tableau : début, ce qui se passe, accroche, durée. Laisse la personne choisir.

## 4. Écrire le montage

Dans `projets/nom/extraits.json` :

```json
{"shorts": [{
  "nom": "riche-55-secondes",
  "titre": "Riche pendant 55 secondes",
  "style": {"accent": "#B44CFF", "fort": "#FF2D3D", "mate": "#FF2D3D", "taille": 112},
  "cadrage": {"mode": "double", "part_haut": 0.35, "haut": [0.0, 0.33, 0.24, 0.24], "bas": [0.28, 0, 0.44, 0.9]},
  "segments": [
    {"debut": 5.7, "fin": 8.2, "texte": "Là, c'est la banque full, les gars !"},
    {"debut": 126.6, "fin": 133.9, "texte": "", "zoom": 1.05}
  ]
}]}
```

Avant d'écrire, réponds en une ligne chacun :

- Pourquoi : que veut la personne, et qu'est-ce qu'elle risque ?
- Comment : par quelles étapes elle en arrive là ?
- La question que le spectateur se pose jusqu'au bout : « vont-ils s'en sortir ? ».

Relie les plans par « mais » ou « donc », jamais par « et puis ». Un plan qui ne se relie pas saute.
Exemple : ils ouvrent le coffre, donc ils ont les lingots, mais la police arrive, donc ça tire. La réponse vient à la fin.

Construction :

1. Suis l'ordre de la scène. Aucun extrait de la suite au début, sauf si la personne le demande.
2. Commence sur la première phrase qui pose l'enjeu et coupe tout ce qui la précède.
3. Fais monter. Un plan dure 1 à 3 secondes, 5 au plus pendant une action.
4. Le basculement, à vitesse normale et sans coupe.
5. La chute reste entière : laisse la réplique et la réaction aller au bout, en un seul plan. Ne coupe pas pour gagner deux secondes.
6. Termine sur une à deux secondes de respiration, avec l'étiquette de la chaîne.

Si un teaser est demandé, il pose une vraie question sans donner la réponse : « vont-ils s'en sortir ? ». Il doit se comprendre seul. Jamais une demi-seconde d'action sans contexte, ni défaite, ni victoire, ni réaction finale.

Le but est de gagner un nouveau spectateur : il doit comprendre qui il regarde et où le retrouver.

Deux formats, à demander à la personne ou à livrer ensemble :

- `"format": "court"`, par défaut : 20 à 45 secondes.
- `"format": "tiktok-remunere"` : au moins 61 secondes, car TikTok ne rémunère que les vidéos de plus d'une minute. Ajoute de vraies étapes de l'histoire, jamais du remplissage. Si la scène ne tient pas, dis-le. La règle peut changer : vérifie-la.

Ne coupe jamais une phrase au milieu, et ne garde pas un début de phrase suivi de vide.

Options d'un segment :

- `texte` : le texte relu, affiché en sous-titre et recalé sur la voix. Relis toujours : la transcription se trompe sur le jargon. `""` n'affiche rien, utile pour une alerte ou une musique.
- `qui` : `"mate"` si c'est un coéquipier qui parle. Ses mots prennent la couleur `mate`, ceux du streamer la couleur `accent`. La couleur dit qui parle, jamais quel mot est important. Un segment par voix.
- `image` : la seconde d'où vient l'image, quand la voix vient d'ailleurs. Ne change pas le sens de ce qui s'est passé.
- `vitesse` : de 0.5 à 2, seulement si la personne le demande. N'écris jamais « ralenti » ou « accéléré » à l'écran.
- `zoom` : 1.1 suffit pour appuyer un moment.
- `volume` : correction en dB. L'outil baisse déjà les cris, remonte les mates et adoucit le micro. Une saturation déjà enregistrée s'atténue, elle ne s'efface pas.
- `fixe` : `true` coupe le zoom lent. Pour prolonger un plan sous une autre voix, mets `fixe` partout et fais suivre les `image` : la coupe devient invisible.
- `silences` : `"garder"` empêche la coupe automatique des blancs. Un moment bruyant sans parole est toujours gardé.
- `cadrage` : remplace celui du short pour ce plan, par exemple un visage plus serré.

Cadrages :

- `{"mode": "double", ...}` : caméra en haut, jeu en bas. Les zones sont `[x, y, largeur, hauteur]`, entre 0 et 1, à mesurer sur un aperçu. Évite les barres de vie et le chat.
- `{"mode": "recadrer", "x": 0.5}` : une seule zone verticale. `x` va de 0, à gauche, à 1, à droite.
- `{"mode": "flou"}` : l'image entière sur un fond flou.

Étiquette de la chaîne, affichée tout du long puis en grand à la fin. Dans `reglages.json`, à la racine, ignoré par git :

```json
{"chaine": {"nom": "ma_chaine", "plateforme": "Twitch", "appel": "Rejoins le live sur Twitch", "couleur": "#9146FF"}}
```

Demande le nom exact ou lis-le sur la page de la vidéo. Une clé `chaine` dans `extraits.json` le remplace pour un projet.

`corrections`, au niveau du short, remplace un mot mal entendu partout : `{"lége": "légendaire"}`.

Ne pose pas de titre sur la vidéo : il va sur la miniature. `accroche_ecran` existe encore, seulement si la personne le demande.

Une miniature sert à toute la série d'un même stream. Dans `extraits.json`, à côté de `shorts` :

```json
"miniature": {
  "titre": "Don Tortuga", "titre_fort": "revient",
  "visage": {"instant": 143.5, "zone": [0.035, 0.335, 0.145, 0.235]},
  "jeu": {"instant": 85.3, "zone": [0.25, 0.1, 0.46, 0.8]}
}
```

Choisis une vraie réaction et un décor lisible, sans alerte ni chat. Puis : `python outil/derush.py miniature projets/nom`.

## 5. Monter et contrôler

`python outil/derush.py couper projets/nom`

Ajoute `--seulement nom-du-short` pour n'en refaire qu'un. Le résultat est dans `projets/nom/shorts/nom-du-short/sortie/`.

Regarde une image toutes les 1,5 seconde. Vérifie les visages, l'action, les sous-titres et les alertes gênantes.
Montre le short à la personne, puis passe à `short-publication`.

## Règles

- Ne mets jamais la vidéo, ses extraits ou sa transcription dans git. `projets/` est ignoré.
- Une autre personne reconnaissable, à l'image ou à la voix, doit avoir donné son accord.
