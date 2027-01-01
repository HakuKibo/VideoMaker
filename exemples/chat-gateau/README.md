# Le chat et le gâteau

Un short de 62 secondes qui explique comment monter une vidéo, avec la structure « pourquoi et comment ».

![Quatre images du short](apercu.jpg)

[Voir la vidéo](short.mp4)

Tout est créé par l'outil : dessins, musique, bruitages et voix de synthèse. Aucun média externe.

## La refaire

Il faut Node.js, Playwright et ffmpeg, en plus de l'installation habituelle.

```
python outil/short.py voix exemples/chat-gateau
python exemples/chat-gateau/source/ambiance.py
node exemples/chat-gateau/source/rendre.js
python outil/short.py monter exemples/chat-gateau
```

- `source/anim.js` : les scènes, calées sur les mots de la voix.
- `source/realiste.js` : le pelage, les matières et les ombres.
- Si tu changes le texte, relance les quatre commandes. Les mots utilisés comme repères dans `anim.js` doivent rester dans le script.
