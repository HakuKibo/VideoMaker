"""Transcription locale (Whisper) et volume sonore d'une vidéo."""
import json
import os
import re
import statistics
import subprocess

from montage import ffmpeg
from projet import Erreur

TAUX = 16000
EXEMPLE = {"fr": "Oui ! Alors, on y va, les gars. Tu les vois ? Non, attends…"}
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
    segments, infos = moteur.transcribe(son, language=None if langue == "auto" else langue, word_timestamps=True, vad_filter=True,
                                          # Donne l'exemple d'un texte ponctué, sinon Whisper oublie les points.
                                          initial_prompt=EXEMPLE.get(langue), condition_on_previous_text=False)
    print(f"Langue : {infos.language}", flush=True)
    bouts, annonce = [], 0
    for segment in segments:
        bouts += [(m.word, float(m.start), float(m.end)) for m in segment.words or []]
        if (part := int(segment.end / infos.duration * 10)) > annonce:
            annonce = part
            print(f"Transcription : {part * 10} %", flush=True)
    return recoller(bouts), infos.language


def debut_de_parole(son):
    """Temps du premier son net : Whisper fait toujours partir le premier mot de zéro."""
    import numpy as np
    pas = TAUX // 50
    blocs = son[:len(son) // pas * pas].reshape(-1, pas)
    if not len(blocs):
        return 0.0
    niveau = 20 * np.log10(np.sqrt((blocs ** 2).mean(axis=1)) + 1e-5)
    return float(np.argmax(niveau > np.percentile(niveau, 80) - 10)) * pas / TAUX


def repartir(mots, morceaux, depart, fin):
    """Rassemble les morceaux alignés [(texte, début)] en mots entiers."""
    lettres = [t for texte, t in morceaux for c in texte if not c.isspace()]
    debuts, position = [], 0
    for mot in mots:
        debuts.append(max(depart, lettres[min(position, len(lettres) - 1)]))
        position += sum(not c.isspace() for c in mot)
    return [{"mot": m, "debut": a, "fin": max(a, min(b, a + 1.0))} for m, a, b in zip(mots, debuts, [*debuts[1:], fin])]


class Caleur:
    """Aligne un texte relu sur le son : bien plus précis que les temps de la transcription."""

    def __init__(self, video, modele="small"):
        os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
        from faster_whisper import WhisperModel
        from faster_whisper.tokenizer import Tokenizer
        self.son = extraire_son(video)
        self.moteur = WhisperModel(modele, device="cpu", compute_type="int8")
        self.jetons = lambda langue: Tokenizer(
            self.moteur.hf_tokenizer, self.moteur.model.is_multilingual, task="transcribe", language=langue)

    def caler(self, mots, debut, fin, langue):
        from faster_whisper.audio import pad_or_trim
        son = self.son[int(debut * TAUX):int(fin * TAUX)]
        traits = self.moteur.feature_extractor(son)
        encode = self.moteur.encode(pad_or_trim(traits, self.moteur.feature_extractor.nb_max_frames))
        jetons = self.jetons(langue)
        morceaux = self.moteur.find_alignment(
            jetons, [jetons.encode(" " + " ".join(mots))], encode, traits.shape[-1])[0]
        morceaux = [(m["word"], float(m["start"])) for m in morceaux if m["word"].strip()]
        if not morceaux:
            return None
        cales = repartir(mots, morceaux, debut_de_parole(son), fin - debut)
        return [{**m, "debut": m["debut"] + debut, "fin": m["fin"] + debut} for m in cales]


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
    """Une ligne par phrase, avec les secondes à recopier, les moments forts et les voix faibles."""
    _, fort = seuils(mots, volume)

    def niveau(debut, fin):
        return max(volume[int(debut / PAS):int(fin / PAS) + 1], default=-99)

    voix = statistics.median(niveau(m["debut"], m["fin"]) for m in mots) if mots else 0

    def marque(debut, fin):
        return " [SON FORT]" if niveau(debut, fin) >= fort else ""

    lignes, phrase, precedent = [], [], 0.0

    def vider():
        if phrase:
            a, b = phrase[0]["debut"], phrase[-1]["fin"]
            lignes.append(f"{a:.1f}-{b:.1f} ({heure(a)}) {' '.join(m['mot'] for m in phrase)}{marque(a, b)}"
                          + (" [AUTRE VOIX ?]" if niveau(a, b) < voix - 7 else ""))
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
    mots, langue = transcrire(son, modele, langue)
    contenu = {"source": str(video), "langue": langue, "duree": round(len(son) / TAUX, 2), "mots": mots, "volume": volume}
    (dossier / "analyse.json").write_text(json.dumps(contenu, ensure_ascii=False), encoding="utf-8")
    ecrire_lisible(mots, volume, dossier / "transcription.txt")
    return contenu
