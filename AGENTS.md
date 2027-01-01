# VideoMaker

Outil de montage de shorts. Avant d'agir, lis la skill qui correspond à la demande :

- Une vidéo, un live ou une VOD est fourni : `.claude/skills/derush/SKILL.md`.
- Un simple sujet, sans vidéo : `.claude/skills/short/SKILL.md`.
- Un script à écrire : `.claude/skills/short-ecriture/SKILL.md`.
- Un short existant à retoucher : `.claude/skills/short-montage/SKILL.md`.
- Des titres ou hashtags : `.claude/skills/short-publication/SKILL.md`.

Quand une skill en cite une autre, ouvre son fichier au même endroit.
Lance les commandes depuis la racine du dépôt, avec le Python de `.venv`.
Réponds dans la langue de la personne.

`.agents/skills` ne contient que des renvois vers `.claude/skills`. Modifie toujours l'original. Si tu changes un nom ou une description, reporte-le dans le renvoi : un test le vérifie.
