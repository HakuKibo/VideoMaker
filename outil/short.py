#!/usr/bin/env python3
"""Fabrique un short vertical à partir d'un fichier short.json."""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import projet  # noqa: E402

PROJETS = Path(__file__).resolve().parent.parent / "projets"


def nouveau(nom):
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", nom):
        raise projet.Erreur("Le nom doit être en minuscules, avec des tirets : jeux-indes-2026")
    dossier = PROJETS / nom
    if dossier.exists():
        raise projet.Erreur(f"{dossier} existe déjà.")
    (dossier / "medias").mkdir(parents=True)
    modele = {
        "titre": nom, "accroche_ecran": "", "voix": projet.VOIX_DEFAUT, "style": projet.STYLE_DEFAUT,
        "musique": None, "scenes": [{"texte": "", "visuels": [{"carte": {"grand": "", "titre": ""}}]}],
    }
    (dossier / "short.json").write_text(json.dumps(modele, ensure_ascii=False, indent=2), encoding="utf-8")
    print(dossier)


def controler(dossier, short, voix_seule=False):
    erreurs, avis = projet.verifier(dossier, short)
    if voix_seule:  # les médias peuvent être créés après la voix, pour se caler dessus
        erreurs = [e for e in erreurs if "introuvable" not in e]
    for a in avis:
        print("À voir :", a)
    if erreurs:
        raise projet.Erreur("\n".join(erreurs))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="action", required=True)
    s.add_parser("nouveau", help="créer un projet").add_argument("nom")
    i = s.add_parser("images", help="chercher des images libres")
    i.add_argument("projet")
    i.add_argument("recherche", help="en anglais, les résultats sont meilleurs")
    i.add_argument("--nombre", type=int, default=4, choices=range(1, 11), metavar="1-10")
    for nom, aide in (("verifier", "contrôler short.json"), ("voix", "générer la voix"),
                      ("monter", "monter la vidéo et les exports"), ("tout", "voix puis montage")):
        s.add_parser(nom, help=aide).add_argument("projet")
    a = p.parse_args()

    if a.action == "nouveau":
        return nouveau(a.nom)
    dossier, short = projet.charger(a.projet)
    if a.action == "images":
        import images
        trouves = images.chercher(dossier, a.recherche, a.nombre)
        print("\n".join(f"medias/{t}" for t in trouves) or "Aucune image trouvée, essaie d'autres mots.")
        return
    controler(dossier, short, a.action == "voix")
    if a.action == "verifier":
        print("short.json est correct.")
    if a.action in ("voix", "tout"):
        import voix
        print(f"Voix prête : {voix.generer(dossier, short)['duree']:.1f} s")
    if a.action in ("monter", "tout"):
        import export
        import montage
        plans = montage.monter(dossier, short)
        export.exporter(dossier, short, plans)
        print(f"Vidéo prête : {dossier / 'sortie' / 'short.mp4'}")


if __name__ == "__main__":
    for flux in (sys.stdout, sys.stderr):
        flux.reconfigure(encoding="utf-8")
    try:
        main()
    except projet.Erreur as e:
        sys.exit(f"Erreur : {e}")
