"""Transcription locale (Whisper) et volume sonore d'une vidéo."""
import json
import os
import re
import statistics
import subprocess

from montage import ffmpeg
from projet import Erreur

TAUX = 16000
PAS = 0.25  # secondes par mesure de volume


def extraire_son(video):
    import numpy as np
    commande = [ffmpeg(), "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", str(TAUX), "-f", "s16le", "-"]
    resultat = subprocess.run(commande, capture_output=True)
    if resultat.returncode or not resultat.stdout:
        raise Erreur("Impossible de lire le son de cette vidéo.\n" + resultat.stderr.decode(errors="replace")[-500:])
    return np.frombuffer(resultat.stdout, dtype=np.int16).astype(np.float32) / 32768


def mesurer_volume(son):
    """Volume en dB, une valeur toutes les PAS secondes."""
    import numpy as np
    taille = int(TAUX * PAS)
    blocs = np.pad(son, (0, -len(son) % taille)).reshape(-1, taille)
    return [round(float(v), 1) for v in 20 * np.log10(np.sqrt((blocs ** 2).mean(axis=1)) + 1e-5)]


def recoller(bouts):
    """Whisper coupe « j'étais » ou « là-bas » en morceaux : on refait des mots entiers."""
    mots = []
    for texte, debut, fin in bouts:
        propre = texte.strip()
        if not propre:
            continue
        ponctuation = not re.search(r"\w", propre)
        if mots and (ponctuation or not texte.startswith(" ")):
            espace = "\u00a0" if ponctuation and texte.startswith(" ") else ""
            mots[-1]["mot"] += espace + propre
            if not ponctuation:
                mots[-1]["fin"] = round(fin, 3)
        else:
            mots.append({"mot": propre, "debut": round(debut, 3), "fin": round(fin, 3)})
    return mots


def transcrire(son, modele="small", langue="fr"):
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    from faster_whisper import WhisperModel
    print(f"Chargement du modèle {modele} (téléchargé la première fois)…", flush=True)
    moteur = WhisperModel(modele, device="cpu", compute_type="int8")
    segments, infos = moteur.transcribe(son, language=langue, word_timestamps=True, vad_filter=True)
    bouts, annonce = [], 0
    for segment in segments:
        bouts += [(m.word, float(m.start), float(m.end)) for m in segment.words or []]
        if (part := int(segment.end / infos.duration * 10)) > annonce:
            annonce = part
            print(f"Transcription : {part * 10} %", flush=True)
    return recoller(bouts)


def seuils(mots, volume):
    """(volume sous lequel c'est un silence, volume au-dessus duquel ça s'emballe)."""
    parole = [volume[min(int((m["debut"] + m["fin"]) / 2 / PAS), len(volume) - 1)] for m in mots]
    if not parole:
        return -45.0, -10.0
    parole.sort()
    return statistics.median(parole) - 14, parole[int(len(parole) * 0.97)] + 1


def heure(t):
    return f"{int(t) // 3600}:{int(t) // 60 % 60:02}:{t % 60:04.1f}"


def ecrire_lisible(mots, volume, chemin):
    """Une ligne par phrase, avec les secondes à recopier et les moments forts."""
    _, fort = seuils(mots, volume)

    def marque(debut, fin):
        tranche = volume[int(debut / PAS):int(fin / PAS) + 1]
        return " [SON FORT]" if tranche and max(tranche) >= fort else ""

    lignes, phrase, precedent = [], [], 0.0

    def vider():
        if phrase:
            a, b = phrase[0]["debut"], phrase[-1]["fin"]
            lignes.append(f"{a:.1f}-{b:.1f} ({heure(a)}) {' '.join(m['mot'] for m in phrase)}{marque(a, b)}")
            phrase.clear()

    for mot in [*mots, None]:
        debut = mot["debut"] if mot else len(volume) * PAS
        if debut - precedent > 1.0:
            vider()
            if debut - precedent > 3:
                lignes.append(f"{precedent:.1f}-{debut:.1f} (sans parole){marque(precedent + PAS, debut - PAS)}")
        if mot:
            phrase.append(mot)
            precedent = mot["fin"]
            if mot["mot"].endswith((".", "!", "?", "…")):
                vider()
    vider()
    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")


def analyser(dossier, video, modele, langue):
    son = extraire_son(video)
    volume = mesurer_volume(son)
    mots = transcrire(son, modele, langue)
    contenu = {"source": str(video), "duree": round(len(son) / TAUX, 2), "mots": mots, "volume": volume}
    (dossier / "analyse.json").write_text(json.dumps(contenu, ensure_ascii=False), encoding="utf-8")
    ecrire_lisible(mots, volume, dossier / "transcription.txt")
    return contenu
