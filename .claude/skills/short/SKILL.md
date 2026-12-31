---
name: short
description: Crée un short vertical en français à partir d'un simple sujet, sans vidéo de départ. Si une vidéo ou une VOD est fournie, utiliser derush à la place.
---

# Short, de l'idée à la vidéo

Tu diriges la fabrication. Tu suis les étapes dans l'ordre et tu t'arrêtes deux fois pour faire valider.
Toutes les commandes se lancent depuis la racine du dépôt.

## Préparer

- Utilise le Python de `.venv` : `.venv/bin/python`, ou `.venv\Scripts\python` sous Windows.
- S'il n'existe pas : `python -m venv .venv`, puis installe `requirements.txt` avec ce Python-là.
- Dans la suite, `python` désigne toujours celui de `.venv`.

## Étapes

1. Cadrer. Il faut un sujet et un angle. Si le sujet est flou, pose une seule question. Sinon, choisis l'angle et annonce-le.
2. Créer le projet : `python outil/short.py nouveau nom-du-sujet`.
3. Écrire le script avec la skill `short-ecriture`.
4. Pause 1. Montre l'accroche retenue, les deux autres accroches, le texte complet, la durée estimée et les sources. Attends l'accord.
5. Préparer les visuels avec la skill `short-montage`.
6. Pause 2. Montre un tableau scène, texte, visuel. Signale chaque média dont l'origine est inconnue. Attends l'accord.
7. Générer la voix et monter, toujours avec `short-montage`.
8. Écrire les textes de publication avec la skill `short-publication`.
9. Livrer : `sortie/short.mp4`, le dossier de retouche et `publication.md`.

Si la personne dit de tout faire d'une traite, saute les pauses et résume tes choix à la fin.

## Retouches

Ne refais que ce qui change :

- texte, prononciation, voix ou vitesse : `tout`
- visuel, couleur, musique ou accroche à l'écran : `monter`

## Règles

- N'invente jamais un fait. Un fait sans source sort du script.
- N'utilise que des médias libres pour un usage commercial, ou fournis par la personne.
- Ne publie rien toi-même.
