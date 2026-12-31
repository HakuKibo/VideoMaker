"""Recherche d'images libres pour un usage commercial, avec leurs crédits."""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from projet import Erreur, credits

AGENT = {"User-Agent": "videomaker/1.0"}
# Pas de BY-SA : cette licence pourrait s'étendre à la vidéo entière.
LICENCES = "cc0,pdm,by"
EXTENSIONS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
TAILLE_MAX = 30 * 1024 * 1024


def _json(url, entetes=None):
    requete = urllib.request.Request(url, headers={**AGENT, **(entetes or {})})
    with urllib.request.urlopen(requete, timeout=30) as reponse:
        return json.load(reponse)


def openverse(recherche, nombre):
    parametres = {"q": recherche, "license": LICENCES, "page_size": min(20, nombre * 2), "mature": "false"}
    donnees = _json("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode(parametres))
    for r in donnees.get("results", []):
        yield {
            "url": r["url"], "titre": r.get("title") or "Sans titre", "auteur": r.get("creator") or "inconnu",
            "licence": f"{r['license'].upper()} {r.get('license_version') or ''}".strip(),
            "licence_url": r.get("license_url") or "", "page": r.get("foreign_landing_url") or "",
        }


def pexels(recherche, nombre, cle):
    parametres = {"query": recherche, "per_page": nombre, "orientation": "portrait"}
    donnees = _json("https://api.pexels.com/v1/search?" + urllib.parse.urlencode(parametres), {"Authorization": cle})
    for r in donnees.get("photos", []):
        yield {
            "url": r["src"]["large2x"], "titre": r.get("alt") or "Photo", "auteur": r["photographer"],
            "licence": "Pexels", "licence_url": "https://www.pexels.com/license/", "page": r["url"],
        }


def chercher(dossier, recherche, nombre=4):
    """Télécharge des candidats dans medias/ et note leur origine."""
    cle = os.environ.get("PEXELS_API_KEY")
    medias = dossier / "medias"
    medias.mkdir(exist_ok=True)
    base = re.sub(r"[^a-z0-9]+", "-", recherche.lower()).strip("-") or "image"
    connus, trouves = credits(dossier), []
    try:
        candidats = list(pexels(recherche, nombre, cle) if cle else openverse(recherche, nombre))
    except urllib.error.HTTPError as e:
        if e.code == 429 and not cle:
            raise Erreur("Openverse limite les recherches sans compte à 10 par jour. "
                         "Réessaie demain, ou crée une clé gratuite sur pexels.com/api "
                         "et mets-la dans la variable PEXELS_API_KEY.") from e
        if e.code == 401 and cle:
            raise Erreur("Pexels refuse la clé PEXELS_API_KEY. Vérifie-la sur pexels.com/api.") from e
        raise Erreur(f"Recherche d'images impossible : {e}") from e
    except OSError as e:
        raise Erreur(f"Recherche d'images impossible : {e}") from e
    for image in candidats:
        if len(trouves) >= nombre:
            break
        try:
            requete = urllib.request.Request(image["url"], headers=AGENT)
            with urllib.request.urlopen(requete, timeout=30) as reponse:
                extension = EXTENSIONS.get(reponse.headers.get_content_type())
                contenu = reponse.read(TAILLE_MAX + 1)
        except OSError:
            continue
        if not extension or len(contenu) > TAILLE_MAX:
            continue
        numero = 1
        while any((medias / f"{base}-{numero}{e}").exists() for e in EXTENSIONS.values()):
            numero += 1
        nom = f"{base}-{numero}{extension}"
        (medias / nom).write_bytes(contenu)
        connus[nom] = {k: v for k, v in image.items() if k != "url"}
        trouves.append(nom)
    (medias / "credits.json").write_text(json.dumps(connus, ensure_ascii=False, indent=1), encoding="utf-8")
    return trouves
