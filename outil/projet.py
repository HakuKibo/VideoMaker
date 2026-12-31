"""Lecture et vérification du fichier short.json d'un projet."""
import json
from pathlib import Path

LARGEUR, HAUTEUR, IPS = 1080, 1920, 30
MOTS_PAR_SECONDE = 2.7
VIDEOS = {".mp4", ".mov", ".webm", ".mkv", ".m4v"}
IMAGES = {".jpg", ".jpeg", ".png", ".webp"}

VOIX_DEFAUT = {"nom": "ff_siwis", "vitesse": 1.1}
STYLE_DEFAUT = {
    "accent": "#FFD60A", "fort": "#FF2D3D", "accroche": ["#101010", "#FFFFFF"],
    "taille": 124, "mots_par_ligne": 3, "majuscules": True,
}


class Erreur(Exception):
    """Problème que l'utilisateur peut corriger lui-même."""


def charger(dossier):
    dossier = Path(dossier).resolve()
    fichier = dossier / "short.json"
    if not fichier.exists():
        raise Erreur(f"{fichier} n'existe pas. Lance d'abord : python outil/short.py nouveau <nom>")
    try:
        short = json.loads(fichier.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise Erreur(f"short.json est mal formé, ligne {e.lineno} : {e.msg}") from e
    short["voix"] = {**VOIX_DEFAUT, **short.get("voix", {})}
    short["style"] = {**STYLE_DEFAUT, **short.get("style", {})}
    return dossier, short


def fichier_du_projet(dossier, nom):
    """Chemin d'un média, qui doit rester dans le dossier du projet."""
    chemin = (dossier / nom).resolve()
    if not chemin.is_relative_to(dossier):
        raise Erreur(f"{nom} est en dehors du projet. Copie le fichier dans medias/.")
    return chemin


def credits(dossier):
    fichier = dossier / "medias" / "credits.json"
    return json.loads(fichier.read_text(encoding="utf-8")) if fichier.exists() else {}


def verifier(dossier, short):
    """Renvoie (erreurs, avertissements)."""
    erreurs, avis = [], []
    scenes = short.get("scenes") or []
    if not scenes:
        return ["Aucune scène dans short.json."], avis
    connus = credits(dossier)

    for n, scene in enumerate(scenes, 1):
        texte = scene.get("texte", "").strip()
        if not texte:
            erreurs.append(f"Scène {n} : pas de texte.")
        visuels = scene.get("visuels") or []
        if not visuels:
            erreurs.append(f"Scène {n} : aucun visuel.")
        for visuel in visuels:
            if "carte" in visuel:
                if not visuel["carte"].get("titre") and not visuel["carte"].get("grand"):
                    erreurs.append(f"Scène {n} : carte vide, il faut « grand » ou « titre ».")
                continue
            nom = visuel.get("fichier")
            if not nom:
                erreurs.append(f"Scène {n} : visuel sans « fichier » ni « carte ».")
                continue
            chemin = fichier_du_projet(dossier, nom)
            if not chemin.exists():
                erreurs.append(f"Scène {n} : {nom} est introuvable.")
            elif chemin.suffix.lower() not in VIDEOS | IMAGES:
                erreurs.append(f"Scène {n} : format non pris en charge pour {nom}.")
            elif chemin.name not in connus:
                avis.append(f"Scène {n} : origine de {nom} inconnue. As-tu le droit de l'utiliser ?")
        duree = len(texte.split()) / MOTS_PAR_SECONDE
        if visuels and duree / len(visuels) > 5:
            avis.append(f"Scène {n} : environ {duree:.0f} s pour {len(visuels)} visuel(s), ajoutes-en un.")

    musique = short.get("musique")
    if musique:
        if not fichier_du_projet(dossier, musique).exists():
            erreurs.append(f"Musique introuvable : {musique}")
        elif Path(musique).name not in connus:
            avis.append(f"Origine de {musique} inconnue. As-tu le droit de l'utiliser ?")

    accroche = len(scenes[0].get("texte", "").split())
    if accroche > 14:
        avis.append(f"L'accroche fait {accroche} mots. Vise 14 au maximum.")
    total = sum(len(s.get("texte", "").split()) for s in scenes) / MOTS_PAR_SECONDE
    if total > 60:
        avis.append(f"Durée estimée : {total:.0f} s. Au-delà de 45 s, il faut une bonne raison.")
    return erreurs, avis
