"""Projet retouchable : XML pour DaVinci Resolve, fichiers numérotés pour CapCut."""
import shutil
import wave
import xml.etree.ElementTree as ET

from projet import HAUTEUR, IPS, LARGEUR, credits

CREDIT_VOIX = "Voix : Kokoro-82M (Apache 2.0), voix ff_siwis d'après la base SIWIS (CC BY 4.0)."


def _ajouter(parent, nom, texte=None, **attributs):
    element = ET.SubElement(parent, nom, attributs)
    if texte is not None:
        element.text = str(texte)
    return element


def _cadence(parent):
    cadence = _ajouter(parent, "rate")
    _ajouter(cadence, "timebase", IPS)
    _ajouter(cadence, "ntsc", "FALSE")


def _format_video(parent):
    c = _ajouter(_ajouter(parent, "format"), "samplecharacteristics")
    _ajouter(c, "width", LARGEUR)
    _ajouter(c, "height", HAUTEUR)
    _ajouter(c, "pixelaspectratio", "square")
    _cadence(c)


def _clip(piste, identifiant, chemin, debut, duree, genre, son=None):
    clip = _ajouter(piste, "clipitem", id=identifiant)
    _ajouter(clip, "name", chemin.name)
    _ajouter(clip, "duration", duree)
    _cadence(clip)
    for nom, valeur in (("start", debut), ("end", debut + duree), ("in", 0), ("out", duree)):
        _ajouter(clip, nom, valeur)
    fichier = _ajouter(clip, "file", id=f"fichier-{identifiant}")
    _ajouter(fichier, "name", chemin.name)
    _ajouter(fichier, "pathurl", chemin.as_uri().replace("file:///", "file://localhost/"))
    _cadence(fichier)
    _ajouter(fichier, "duration", duree)
    media = _ajouter(_ajouter(fichier, "media"), genre)
    if genre == "video":
        c = _ajouter(media, "samplecharacteristics")
        _ajouter(c, "width", LARGEUR)
        _ajouter(c, "height", HAUTEUR)
    else:
        c = _ajouter(media, "samplecharacteristics")
        _ajouter(c, "depth", 16)
        _ajouter(c, "samplerate", son["taux"])
        _ajouter(media, "channelcount", son["canaux"])
        source = _ajouter(clip, "sourcetrack")
        _ajouter(source, "mediatype", "audio")
        _ajouter(source, "trackindex", son["piste"])


def ecrire_xml(dossier, titre, plans, cible):
    voix = dossier / "sortie" / "voix.wav"
    with wave.open(str(voix)) as f:
        taux, canaux = f.getframerate(), f.getnchannels()
    total = sum(p["images"] for p in plans)
    racine = ET.Element("xmeml", version="5")
    sequence = _ajouter(racine, "sequence", id="sequence-1")
    _ajouter(sequence, "name", titre)
    _ajouter(sequence, "duration", total)
    _cadence(sequence)
    media = _ajouter(sequence, "media")
    video = _ajouter(media, "video")
    _format_video(video)
    piste = _ajouter(video, "track")
    for n, plan in enumerate(plans, 1):
        _clip(piste, f"plan-{n}", dossier / plan["fichier"], plan["debut"], plan["images"], "video")
    audio = _ajouter(media, "audio")
    for canal in range(1, canaux + 1):
        son = {"taux": taux, "canaux": canaux, "piste": canal}
        _clip(_ajouter(audio, "track"), f"voix-{canal}", voix, 0, total, "audio", son)
    ET.indent(racine)
    contenu = ET.tostring(racine, encoding="unicode")
    cible.write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE xmeml>\n{contenu}\n', encoding="utf-8")


def ecrire_credits(dossier, short, cible):
    connus = credits(dossier)
    noms = [v["fichier"] for s in short.get("scenes", []) for v in s["visuels"] if "fichier" in v]
    if short.get("musique"):
        noms.append(short["musique"])
    lignes = []
    for nom in dict.fromkeys(n.replace("\\", "/").rsplit("/", 1)[-1] for n in noms):
        if c := connus.get(nom):
            lignes.append(" ".join(filter(None, (
                f"« {c.get('titre', nom)} », {c.get('auteur', 'inconnu')},", c.get("licence"),
                c.get("licence_url"), c.get("page")))))
        else:
            lignes.append(f"{nom} : origine à compléter")
    if "scenes" in short:  # voix de synthèse : seulement pour un short créé depuis un sujet
        lignes.append(CREDIT_VOIX)
    cible.write_text("\n".join(lignes) + "\n", encoding="utf-8")


def exporter(dossier, short, plans):
    sortie = dossier / "sortie"
    ecrire_xml(dossier, short.get("titre") or dossier.name, plans, sortie / "davinci.xml")
    ecrire_credits(dossier, short, sortie / "credits.txt")
    capcut = sortie / "capcut"
    shutil.rmtree(capcut, ignore_errors=True)
    capcut.mkdir()
    for plan in plans:
        shutil.copy(dossier / plan["fichier"], capcut)
    for nom in ("voix.wav", "sous-titres.srt"):
        shutil.copy(sortie / nom, capcut)
