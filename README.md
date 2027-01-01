# VideoMaker

Tu donnes une vidéo à Claude Code ou à Codex, il la dérushe et te rend des shorts verticaux sous-titrés, prêts à retoucher.

Il sait aussi créer un short à partir d'un simple sujet.

## Installer

Il faut Python 3.10 à 3.14, et [Claude Code](https://claude.com/claude-code) ou [Codex](https://openai.com/codex/).

```
git clone https://github.com/HakuKibo/VideoMaker
cd VideoMaker
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Sous Windows, la dernière ligne devient `.venv\Scripts\pip install -r requirements.txt`.

## Utiliser

Ouvre Claude Code ou Codex dans ce dossier et écris :

> Dérushe C:\Videos\live.mp4 et fais-moi un short

ou, sans vidéo de départ :

> Fais un short sur les trois cœurs du poulpe

L'assistant te demande ton accord avant de monter.

### Avec Codex

La compatibilité est prévue, mais pas encore testée dans Codex. Si ça bloque, ouvre une issue.

- Si la skill ne se lance pas seule, appelle-la : `$derush` pour une vidéo, `$short` pour un sujet.
- Codex peut demander ton accord pour accéder à Internet ou écrire hors du dossier. L'outil en a besoin à l'installation et au premier lancement, pour télécharger les modèles.

Exemple complet, avec sa vidéo : [le chat et le gâteau](exemples/chat-gateau).

[![Le chat et le gâteau](exemples/chat-gateau/apercu.jpg)](exemples/chat-gateau/short.mp4)

Pour essayer sans assistant, copie `exemples/poulpe` dans `projets/`, puis :

```
.venv/bin/python outil/short.py tout projets/poulpe
```

## Ce que tu obtiens

Dans `projets/nom/shorts/nom-du-short/sortie/`, ou `projets/nom/sortie/` sans vidéo de départ :

| Fichier | Usage |
| --- | --- |
| `short.mp4` | la vidéo finale, 1080 x 1920 |
| `davinci.xml` | le montage à ouvrir dans DaVinci Resolve |
| `capcut/` | plans numérotés, voix et sous-titres à glisser dans CapCut |
| `sous-titres.srt` | les sous-titres modifiables |
| `credits.txt` | les crédits à mettre en description |

## Les skills

| Skill | Rôle |
| --- | --- |
| `derush` | trouve les moments forts d'une vidéo et monte les shorts |
| `short` | crée un short depuis un sujet, avec deux validations |
| `short-ecriture` | sujet, faits, accroche et script |
| `short-montage` | visuels, voix, sous-titres et montage |
| `short-publication` | titres, descriptions et hashtags |

## Gratuit et usage commercial

La voix et le montage tournent sur ton ordinateur, sans clé ni abonnement.

- Transcription : faster-whisper et les modèles Whisper, licence MIT.
- Voix : Kokoro-82M, licence Apache 2.0. La voix française vient de la base SIWIS, CC BY 4.0, donc à créditer.
- Images : Openverse, limité aux licences CC0, domaine public et CC BY. Ces licences sont déclarées par les sites d'origine : vérifie la page de l'image avant un usage commercial.
- Police : Montserrat, licence SIL OFL 1.1.
- kokoro-onnx dépend d'espeak-ng et de phonemizer, sous GPL 3.0. Ils sont installés par pip, pas inclus ici.

## Images

Sans compte, Openverse accepte 10 recherches par jour. Pour en faire plus, crée une clé gratuite sur [pexels.com/api](https://www.pexels.com/api/) et mets-la dans la variable d'environnement `PEXELS_API_KEY`. Ne la mets jamais dans le dépôt.

## Licence

MIT avec Commons Clause : tu peux utiliser l'outil et vendre tes vidéos, mais pas revendre l'outil. Le texte complet est dans [LICENSE](LICENSE).

## Tests

```
.venv/bin/python -m unittest discover tests
```
