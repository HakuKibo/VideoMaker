# VideoMaker

Tu donnes un sujet à Claude, il te rend un short vertical en français, prêt à retoucher.

## Installer

Il faut Python 3.10 à 3.14 et [Claude Code](https://claude.com/claude-code).

```
git clone https://github.com/HakuKibo/VideoMaker
cd VideoMaker
python -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Sous Windows, la dernière ligne devient `.venv\Scripts\pip install -r requirements.txt`.

## Utiliser

Ouvre Claude Code dans ce dossier et écris :

> Fais un short sur les trois cœurs du poulpe

Claude s'arrête deux fois pour ton accord : après le script, puis avant le montage.

Pour essayer sans Claude, copie `exemples/poulpe` dans `projets/`, puis :

```
.venv/bin/python outil/short.py tout projets/poulpe
```

## Ce que tu obtiens

Dans `projets/nom/sortie/` :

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
| `short` | dirige tout, avec deux validations |
| `short-ecriture` | sujet, faits, accroche et script |
| `short-montage` | visuels, voix, sous-titres et montage |
| `short-publication` | titres, descriptions et hashtags |

## Gratuit et usage commercial

La voix et le montage tournent sur ton ordinateur, sans clé ni abonnement.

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
