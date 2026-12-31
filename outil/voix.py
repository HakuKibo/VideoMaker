"""Voix off locale (Kokoro) et position de chaque mot dans l'audio."""
import difflib
import hashlib
import json
import re
import unicodedata
import urllib.request
from pathlib import Path

from projet import Erreur

SOURCE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/"
MODELES = {
    "kokoro-v1.0.onnx": "beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}
CACHE = Path.home() / ".cache" / "videomaker"
SILENCE = 0.12  # secondes entre deux scènes


def telecharger_modele():
    """Télécharge le modèle une seule fois (environ 350 Mo)."""
    CACHE.mkdir(parents=True, exist_ok=True)
    for nom, attendu in MODELES.items():
        cible = CACHE / nom
        if cible.exists():
            continue
        print(f"Téléchargement de {nom}, une seule fois…", flush=True)
        partiel = cible.with_suffix(".partiel")
        empreinte = hashlib.sha256()
        with urllib.request.urlopen(SOURCE + nom, timeout=60) as reponse, partiel.open("wb") as f:
            while bloc := reponse.read(1 << 20):
                empreinte.update(bloc)
                f.write(bloc)
        if empreinte.hexdigest() != attendu:
            partiel.unlink()
            raise Erreur(f"{nom} est arrivé abîmé. Relance la commande.")
        partiel.replace(cible)
    return CACHE


def mots_ecrits(texte):
    """Découpe en mots, en collant la ponctuation isolée (« ! », « ? ») au mot voisin."""
    mots, debut = [], ""
    for bout in texte.split():
        if re.search(r"\w", bout):
            mots.append(debut + bout)
            debut = ""
        elif mots and bout not in "«([":
            mots[-1] += "\u00a0" + bout
        else:
            debut += bout + "\u00a0"
    return mots


def _phonemes_nus(texte):
    texte = unicodedata.normalize("NFD", texte)
    return [c for c in texte if c.isalpha() and unicodedata.category(c) != "Lm"]


def caler_mots(mots, phonemes_par_mot, sons, duree):
    """Place chaque mot dans l'audio.

    `phonemes_par_mot` vient de chaque mot prononcé seul, `sons` est la suite
    (phonème, début, fin) réellement dite. Les deux diffèrent à cause des
    liaisons : on aligne, puis on interpole les mots restés sans repère.
    """
    attendus, proprietaire = [], []
    for i, phonemes in enumerate(phonemes_par_mot):
        for c in _phonemes_nus(phonemes):
            attendus.append(c)
            proprietaire.append(i)
    dits = [(c, debut, fin) for p, debut, fin in sons for c in _phonemes_nus(p)]
    debuts = [None] * len(mots)
    accord = difflib.SequenceMatcher(None, attendus, [d[0] for d in dits], autojunk=False)
    for a, b, taille in accord.get_matching_blocks():
        for k in range(taille):
            i = proprietaire[a + k]
            if debuts[i] is None:
                debuts[i] = dits[b + k][1]

    if debuts and debuts[0] is None:
        debuts[0] = dits[0][1] if dits else 0.0
    bornes = debuts + [dits[-1][2] if dits else duree]
    i = 1
    while i < len(mots):
        if bornes[i] is None:
            j = i
            while bornes[j] is None:
                j += 1
            pas = (bornes[j] - bornes[i - 1]) / (j - i + 1)
            for k in range(i, j):
                bornes[k] = bornes[i - 1] + pas * (k - i + 1)
            i = j
        i += 1
    return [
        {"mot": mot, "debut": round(bornes[i], 3), "fin": round(max(bornes[i + 1], bornes[i]), 3)}
        for i, mot in enumerate(mots)
    ]


def generer(dossier, short):
    """Écrit sortie/voix.wav et sortie/minutage.json."""
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro

    cache = telecharger_modele()
    moteur = Kokoro(str(cache / "kokoro-v1.0.onnx"), str(cache / "voices-v1.0.bin"))
    nom, vitesse = short["voix"]["nom"], short["voix"]["vitesse"]
    if nom not in moteur.voices:
        raise Erreur(f"La voix {nom} n'existe pas. En français : ff_siwis.")

    morceaux, scenes, position = [], [], 0.0
    for n, scene in enumerate(short["scenes"], 1):
        print(f"Voix : scène {n}/{len(short['scenes'])}", flush=True)
        dit = scene.get("prononciation") or scene["texte"]
        audio, taux, sons = moteur.create_timed(dit, nom, vitesse, "fr-fr")
        duree = len(audio) / taux
        mots = mots_ecrits(scene["texte"])
        phonemes = [moteur.tokenizer.phonemize(m, "fr-fr") for m in mots]
        cales = caler_mots(mots, phonemes, [(s.phoneme, s.start, s.end) for s in sons], duree)
        for mot in cales:
            mot["debut"] = round(mot["debut"] + position, 3)
            mot["fin"] = round(mot["fin"] + position, 3)
        silence = np.zeros(int(SILENCE * taux), dtype=audio.dtype)
        morceaux += [audio, silence]
        fin = position + duree + len(silence) / taux
        scenes.append({"debut": round(position, 3), "fin": round(fin, 3), "mots": cales})
        position = fin

    sortie = dossier / "sortie"
    sortie.mkdir(exist_ok=True)
    sf.write(sortie / "voix.wav", np.concatenate(morceaux), taux)
    minutage = {"duree": round(position, 3), "scenes": scenes}
    (sortie / "minutage.json").write_text(json.dumps(minutage, ensure_ascii=False, indent=1), encoding="utf-8")
    return minutage
