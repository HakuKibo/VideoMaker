---
name: short-ecriture
description: Écrit ou améliore le script d'un short en français, avec accroche, rythme et faits vérifiés. À utiliser pour un script, une accroche ou un texte de voix off courte.
---

# Écrire le script

## Vérifier d'abord

Cherche les faits sur le web avant d'écrire. Garde une source par affirmation dans `sources.md`, avec son lien.
Pour un prix, un classement ou une date, note aussi le jour de la vérification.

## Construire

Vise 20 à 40 secondes, soit 55 à 105 mots. Une seule idée par short.

1. Accroche, 14 mots au maximum. Le sujet et la tension sont compris avant 3 secondes.
2. Promesse tenue vite : le premier vrai fait arrive tout de suite après.
3. Relances : chaque scène ouvre une question ou répond à la précédente.
4. Le meilleur en dernier, annoncé tôt sans être dévoilé.
5. Chute courte. Si possible, elle renvoie à la première phrase pour que la vidéo boucle.

Structure « pourquoi et comment » :

- Pourquoi : ce que veut le personnage, ou ce que le spectateur gagne à savoir.
- Comment : les étapes, reliées par « mais » ou « donc », jamais par « et puis ».
- Une seule question ouverte dès le début, sa réponse à la fin. Ne dévoile pas la réponse avant.

Exemple : un chat veut un gâteau, mais le chien dort devant, donc il grimpe sur l'étagère, mais elle craque. Va-t-il s'en sortir ?

Écris trois accroches de types différents, puis choisis :

- le paradoxe : « Cet animal a trois cœurs, et nager en arrête un. »
- l'erreur commune : « Tu ranges tes tomates au frigo ? Elles perdent leur goût. »
- l'enjeu : « Ce jeu a été fait par une seule personne, en cinq ans. »

La bonne accroche est vraie, précise et compréhensible sans le son.

## Style parlé

- Une phrase, une information. Quinze mots, c'est déjà long.
- Tutoiement et mots courants. Lis à voix haute : si ça accroche, réécris.
- Pas de « salut à tous », « dans cette vidéo », « incroyable », « abonne-toi » en ouverture.
- Des chiffres et des noms précis plutôt que des adjectifs.

## Remplir short.json

Une scène fait une à deux phrases. Exemple complet : `exemples/poulpe/short.json`.

- `texte` : ce qui est dit et affiché.
- `prononciation` : la même phrase écrite comme elle se dit, seulement si la voix bute. Exemple : « Hadès » pour « Hades ».
- `accroche_ecran` : 6 mots au maximum, affichés au début. Elle complète la voix, elle ne la répète pas. Entoure la partie forte d'étoiles : `Riche pendant *55 secondes*`.
