#!/usr/bin/env python3
"""Tire des shorts verticaux d'une vidéo existante."""
import argparse
import difflib
import json
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ecoute  # noqa: E402
import montage  # noqa: E402
import soustitres  # noqa: E402
from projet import HAUTEUR, IPS, LARGEUR, STYLE_DEFAUT, Erreur  # noqa: E402
from voix import mots_ecrits  # noqa: E402

PROJETS = Path(__file__).resolve().parent.parent / "projets"
REGLAGES = PROJETS.parent / "reglages.json"  # propre à chacun, ignoré par git
NOM = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
AVANT, APRES = 0.12, 0.22  # marge gardée autour de la parole, en secondes
SILENCE_MIN = 0.6
TAUX_SON = 48000
VOLUME_VOIX = -20.0  # dB, avant le réglage final


def verifier_nom(nom):
    if not isinstance(nom, str) or not NOM.fullmatch(nom):
        raise Erreur(f"Nom invalide : {nom!r}. En minuscules, avec des tirets : boss-final")


def lire(chemin, conseil):
    if not chemin.exists():
        raise Erreur(f"{chemin} n'existe pas. {conseil}")
    try:
        return json.loads(chemin.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise Erreur(f"{chemin.name} est mal formé, ligne {e.lineno} : {e.msg}") from e


def intervalles(mots, debut, fin, volume, silence, couper=True):
    """Parties du segment à garder : on enlève les blancs, jamais un moment bruyant sans parole."""
    if mots:
        debut, fin = min(debut, mots[0]["debut"]), max(fin, mots[-1]["fin"])
    if not mots or not couper:
        return [(debut, fin)]

    def calme(a, b):
        return max(volume[int(a / ecoute.PAS):int(b / ecoute.PAS) + 1], default=-99) < silence

    gardes, depart = [], debut
    if mots[0]["debut"] - debut > AVANT and calme(debut, mots[0]["debut"] - AVANT - ecoute.PAS):
        depart = mots[0]["debut"] - AVANT
    for mot, suivant in zip(mots, mots[1:]):
        a, b = mot["fin"] + APRES, suivant["debut"] - AVANT
        if suivant["debut"] - mot["fin"] > SILENCE_MIN and calme(a, max(a, b - ecoute.PAS)):
            gardes.append((depart, a))
            depart = b
    dernier = mots[-1]["fin"]
    if fin - dernier > APRES and calme(dernier + APRES, fin):
        fin = dernier + APRES
    return [*gardes, (depart, fin)]


def corriger(mot, corrections):
    """Remplace un mot mal entendu en gardant sa ponctuation."""
    for faux, juste in corrections.items():
        mot = re.sub(rf"(?<!\w){re.escape(faux)}(?!\w)", lambda _: juste, mot, flags=re.IGNORECASE)
    return mot


def reecrire(mots, voulus, debut, fin):
    """Remplace la transcription par les mots relus, en gardant les temps des mots reconnus."""
    temps = [None] * len(voulus)
    accord = difflib.SequenceMatcher(None, [soustitres.nu(m["mot"]) for m in mots],
                                     [soustitres.nu(v) for v in voulus], autojunk=False)
    for genre, a, b, c, d in accord.get_opcodes():
        if genre == "equal" or (genre == "replace" and b - a == d - c):
            for k in range(b - a):
                temps[c + k] = (mots[a + k]["debut"], mots[a + k]["fin"])
        elif genre == "replace":
            x, pas = mots[a]["debut"], (mots[b - 1]["fin"] - mots[a]["debut"]) / (d - c)
            for k in range(d - c):
                temps[c + k] = (x + pas * k, x + pas * (k + 1))
    i = 0
    while i < len(voulus):
        if temps[i] is None:  # mots que Whisper n'a pas entendus : répartis dans le trou
            j = i
            while j < len(voulus) and temps[j] is None:
                j += 1
            a = temps[i - 1][1] if i else debut
            b = temps[j][0] if j < len(voulus) else fin
            pas = max(0.0, b - a) / (j - i)
            for k in range(i, j):
                temps[k] = (a + pas * (k - i), a + pas * (k - i + 1))
            i = j
        i += 1
    return [{"mot": m, "debut": t[0], "fin": t[1]} for m, t in zip(voulus, temps)]


def preparer(short, analyse, caleur=None):
    """Renvoie les plans (en images entières) et le minutage des mots."""
    silence, _ = ecoute.seuils(analyse["mots"], analyse["volume"])
    corrections = short.get("corrections", {})
    plans, scenes, position = [], [], 0
    for segment in short["segments"]:
        debut, fin = float(segment["debut"]), min(float(segment["fin"]), analyse["duree"])
        mots = [m for m in analyse["mots"] if debut <= (m["debut"] + m["fin"]) / 2 <= fin]
        if "texte" in segment:
            voulus = mots_ecrits(segment["texte"])
            cales = caleur.caler(voulus, debut, fin, analyse["langue"]) if caleur and voulus else None
            mots = cales or reecrire(mots, voulus, debut, fin)
        vitesse = float(segment.get("vitesse", 1))
        # Image prise ailleurs, vitesse changée ou segment sans texte : on garde le passage tel quel.
        entier = "image" in segment or vitesse != 1 or not mots
        couper = not entier and segment.get("silences", short.get("silences")) != "garder"
        gardes = [(debut, fin)] if entier else intervalles(mots, debut, fin, analyse["volume"], silence, couper)
        for i, (a, b) in enumerate(gardes):
            a = max(0.0, a)
            images = round((b - a) / vitesse * IPS)
            if images < 1:
                continue
            depart, limite = position / IPS, (position + images) / IPS
            scenes.append({
                "debut": depart, "fin": limite,
                "mots": [{"mot": corriger(m["mot"], corrections),
                          "debut": round(max(depart, depart + (m["debut"] - a) / vitesse), 3),
                          "fin": round(min(limite, depart + (m["fin"] - a) / vitesse), 3),
                          **({"qui": "mate"} if segment.get("qui") == "mate" else {})}
                         for m in mots if a <= (m["debut"] + m["fin"]) / 2 < b],
            })
            plans.append({
                "son": a, "source": float(segment["image"]) if "image" in segment else a, "vitesse": vitesse,
                "debut": position, "images": images, "zoom": float(segment.get("zoom", 1)) * (1 + 0.07 * (i % 2)),
                "volume": float(segment.get("volume", 0)),
                "fixe": bool(segment.get("fixe")),
                "cadrage": segment.get("cadrage") or short.get("cadrage", {}),
            })
            position += images
    return plans, {"duree": position / IPS, "scenes": scenes}


def _zone(zone, largeur, hauteur):
    x, y, l, h = zone
    return (f"crop=iw*{l}:ih*{h}:iw*{x}:ih*{y},"
            f"scale={largeur}:{hauteur}:force_original_aspect_ratio=increase,crop={largeur}:{hauteur}")


def hauteur_du_haut(cadrage):
    return round(HAUTEUR * cadrage.get("part_haut", 0.35) / 2) * 2


def _pousser(largeur, hauteur, images, zoom, fixe=False):
    """Zoom lent et continu. L'image est doublée avant, sinon le mouvement tremble."""
    z = f"{zoom:.3f}" if fixe else f"{zoom:.3f}+0.06*min(1\\,on/{images})"
    return (f"fps={IPS},scale={largeur * 2}:{hauteur * 2},"
            f"zoompan=z='{z}':x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2':d=1:s={largeur}x{hauteur}:fps={IPS}")


def filtre(cadrage, zoom=1.0, images=1, vitesse=1.0, fixe=False):
    entree = f"[0:v]setpts=(PTS-STARTPTS)/{vitesse}"
    mode = cadrage.get("mode", "recadrer")
    if mode == "flou":
        return f"{entree}[t];" + montage.cadre(LARGEUR, HAUTEUR, True).replace("[0:v]", "[t]")
    if mode == "double":
        haut = hauteur_du_haut(cadrage)
        return (f"{entree},split[c][j];[c]{_zone(cadrage['haut'], LARGEUR, haut)}[h];"
                f"[j]{_zone(cadrage['bas'], LARGEUR, HAUTEUR - haut)},{_pousser(LARGEUR, HAUTEUR - haut, images, zoom, fixe)}[b];[h][b]vstack,setsar=1")
    return (f"{entree},scale={LARGEUR}:{HAUTEUR}:force_original_aspect_ratio=increase,"
            f"crop={LARGEUR}:{HAUTEUR}:(iw-ow)*{float(cadrage.get('x', 0.5))}:(ih-oh)/2,"
            f"{_pousser(LARGEUR, HAUTEUR, images, zoom, fixe)},setsar=1")


def verifier(shorts, analyse):
    if not isinstance(shorts, list) or not shorts:
        raise Erreur("extraits.json doit contenir une liste « shorts ».")
    noms = [s.get("nom") for s in shorts]
    for short in shorts:
        verifier_nom(short.get("nom"))
        nom, cadrage = short["nom"], short.get("cadrage", {})
        if noms.count(nom) > 1:
            raise Erreur(f"Deux shorts s'appellent {nom}.")
        if not short.get("segments"):
            raise Erreur(f"{nom} : aucun segment.")
        for s in short["segments"]:
            if s.get("qui", "streamer") not in ("streamer", "mate"):
                raise Erreur(f"{nom} : « qui » vaut streamer ou mate, pas {s['qui']}.")
            if not 0.5 <= float(s.get("vitesse", 1)) <= 2:
                raise Erreur(f"{nom} : « vitesse » doit être entre 0.5 et 2.")
            if not 0 <= float(s["debut"]) < float(s["fin"]) or float(s["debut"]) >= analyse["duree"]:
                raise Erreur(f"{nom} : segment impossible, {s['debut']} à {s['fin']} s.")
        if short.get("format", "court") not in ("court", "tiktok-remunere"):
            raise Erreur(f"{nom} : format inconnu, {short['format']}. Choix : court, tiktok-remunere.")
        if cadrage.get("mode", "recadrer") not in ("recadrer", "flou", "double"):
            raise Erreur(f"{nom} : cadrage inconnu, {cadrage['mode']}.")
        if cadrage.get("mode") == "double":
            for zone in ("haut", "bas"):
                z = cadrage.get(zone) or []
                if len(z) != 4 or min(z[2:]) <= 0 or min(z) < 0 or z[0] + z[2] > 1.001 or z[1] + z[3] > 1.001:
                    raise Erreur(f"{nom} : « {zone} » attend [x, y, largeur, hauteur] entre 0 et 1.")
            if not 0.1 <= cadrage.get("part_haut", 0.35) <= 0.9:
                raise Erreur(f"{nom} : « part_haut » doit être entre 0.1 et 0.9.")


def equilibrer(son, plan, parle):
    """Gain d'un plan : les cris baissent, les coéquipiers trop faibles montent."""
    import numpy as np
    pas = TAUX_SON // 20
    blocs = son[:len(son) // pas * pas].reshape(-1, pas * son.shape[1])
    if not len(blocs):
        return 0.0
    niveau = np.percentile(20 * np.log10(np.sqrt((blocs ** 2).mean(axis=1)) + 1e-5), 85)
    ecart = VOLUME_VOIX - float(niveau)
    # Sans parole, on baisse seulement ce qui dépasse : pas question de gonfler un bruit de fond.
    return min(9.0, max(-14.0, ecart)) if parle else min(0.0, max(-14.0, ecart + 2))


def conseil_duree(format_, duree):
    """Marge d'une seconde : TikTok rémunère au-delà d'une minute, pas à une minute pile."""
    if format_ == "tiktok-remunere":
        return f"{duree:.1f} s, il faut au moins 61 s pour TikTok rémunéré." if duree < 61 else None
    return f"{duree:.0f} s, vise 20 à 45 s pour un format court." if duree > 60 else None


def monter_un(dossier, short, analyse, caleur=None):
    import export
    import numpy as np
    import soundfile as sf

    source = Path(analyse["source"])
    if not source.exists():
        raise Erreur(f"La vidéo d'origine a bougé : {source}")
    cible = dossier / "shorts" / short["nom"]
    plans, minutage = preparer(short, analyse, caleur)
    duree = minutage["duree"]
    print(f"{short['nom']} : {duree:.0f} s, {len(plans)} plans", flush=True)
    if conseil := conseil_duree(short.get("format", "court"), duree):
        print("À voir :", conseil)
    montage.vider_plans(cible)
    cadrage = short.get("cadrage", {})

    def rendre(x):
        numero, plan = x
        base = f"sortie/plans/plan-{numero:02}"
        montre, ecoute_ = (["-ss", f"{plan[c]:.3f}", "-i", source] for c in ("source", "son"))
        video = f"{filtre(plan['cadrage'], plan['zoom'], plan['images'], plan['vitesse'], plan['fixe'])},fps={IPS},tpad=stop_mode=clone:stop_duration=1,format=yuv420p[v]"
        montage.lancer([*montre, "-filter_complex", video, "-map", "[v]", "-an", "-frames:v", plan["images"],
                        *montage.ENCODAGE_PLAN, f"{base}.mp4"], cible)
        montage.lancer([*ecoute_, "-map", "0:a:0", "-vn", "-af", f"atempo={plan['vitesse']}", "-t", f"{plan['images'] / IPS:.4f}", "-ac", 2,
                        "-ar", TAUX_SON, f"{base}.wav"], cible)
        plan["fichier"] = f"{base}.mp4"

    with ThreadPoolExecutor(2) as groupe:
        list(groupe.map(rendre, enumerate(plans, 1)))

    morceaux, fondu = [], np.linspace(0, 1, 384, dtype="float32")[:, None]
    precedent = None
    for plan, scene in zip(plans, minutage["scenes"]):
        fichier = (cible / plan["fichier"]).with_suffix(".wav")
        son = sf.read(fichier, dtype="float32", always_2d=True)[0]
        attendu = plan["images"] * TAUX_SON // IPS
        son = np.pad(son[:attendu], ((0, max(0, attendu - len(son))), (0, 0)))
        # Passage d'un volume à l'autre en 60 ms, pour ne pas l'entendre.
        gain = 10 ** ((equilibrer(son, plan, bool(scene["mots"])) + plan["volume"]) / 20)
        rampe = np.linspace(precedent or gain, gain, min(2880, len(son)), dtype="float32")[:, None]
        son[:len(rampe)] *= rampe
        son[len(rampe):] *= gain
        precedent = gain
        # Fondu de 8 ms de chaque côté, pour éviter un clic à la coupe.
        son[:384] *= fondu
        son[-384:] *= fondu[::-1]
        morceaux.append(son)
        fichier.unlink()
    sf.write(cible / "sortie" / "voix.wav", np.concatenate(morceaux), TAUX_SON)

    style = {**STYLE_DEFAUT, **short.get("style", {})}
    if cadrage.get("mode") == "double":
        # Mots à cheval sur la jonction : ni le visage ni l'action ne sont cachés.
        haut = hauteur_du_haut(cadrage)
        style.setdefault("marge_mots", round(HAUTEUR - haut - style["taille"] * 0.55))
        style.setdefault("marge_accroche", round(haut + style["taille"] * 0.8))
    montage.assembler(cible, {**short, "style": style}, plans, minutage)
    export.exporter(cible, short, plans)
    return cible / "sortie" / "short.mp4"


def miniature(dossier, analyse, extraits, chaine):
    """Couverture commune à tous les shorts d'un même stream."""
    import cartes
    reglage = extraits.get("miniature")
    if not reglage:
        raise Erreur("Ajoute une partie « miniature » dans extraits.json.")
    (dossier / "apercus").mkdir(exist_ok=True)
    for nom in ("visage", "jeu"):
        x, y, l, h = reglage[nom]["zone"]
        montage.lancer(["-ss", reglage[nom]["instant"], "-i", analyse["source"], "-frames:v", 1,
                        "-vf", f"crop=iw*{l}:ih*{h}:iw*{x}:ih*{y}", f"apercus/miniature-{nom}.png"], dossier)
    cible = dossier / "miniature.png"
    cartes.miniature(dossier / "apercus" / "miniature-visage.png", dossier / "apercus" / "miniature-jeu.png",
                     reglage, chaine, cible)
    return cible


def apercu(dossier, analyse, instants):
    (dossier / "apercus").mkdir(exist_ok=True)
    for t in instants:
        nom = f"apercus/{t:.1f}.jpg"
        montage.lancer(["-ss", t, "-i", analyse["source"], "-frames:v", 1, "-vf", "scale=1280:-2", nom], dossier)
        print(dossier / nom)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="action", required=True)
    a = s.add_parser("analyser", help="transcrire une vidéo")
    a.add_argument("video")
    a.add_argument("nom", help="nom du projet, par exemple live-31-decembre")
    a.add_argument("--modele", default="small", help="small par défaut, large-v3-turbo pour plus de précision")
    a.add_argument("--langue", default="auto", help="fr, en… détectée toute seule par défaut")
    v = s.add_parser("apercu", help="extraire des images de la vidéo")
    v.add_argument("projet")
    v.add_argument("instants", type=float, nargs="+", help="en secondes")
    s.add_parser("miniature", help="créer la couverture de la série").add_argument("projet")
    c = s.add_parser("couper", help="monter les shorts décrits dans extraits.json")
    c.add_argument("projet")
    c.add_argument("--seulement", metavar="NOM", help="ne refaire que ce short")
    args = p.parse_args()

    if args.action == "analyser":
        verifier_nom(args.nom)
        video = Path(args.video).expanduser().resolve()
        if not video.is_file():
            raise Erreur(f"Vidéo introuvable : {video}")
        dossier = PROJETS / args.nom
        if (dossier / "analyse.json").exists() or (dossier / "short.json").exists():
            raise Erreur(f"Le projet {args.nom} existe déjà. Choisis un autre nom.")
        dossier.mkdir(parents=True, exist_ok=True)
        ecoute.analyser(dossier, video, args.modele, args.langue)
        print(f"À lire : {dossier / 'transcription.txt'}")
        return

    dossier = Path(args.projet).resolve()
    analyse = lire(dossier / "analyse.json", "Lance d'abord « analyser ».")
    if args.action == "apercu":
        return apercu(dossier, analyse, args.instants)
    extraits = lire(dossier / "extraits.json", "Décris-y les shorts à monter.")
    chaine = extraits.get("chaine") or (lire(REGLAGES, "").get("chaine") if REGLAGES.exists() else None)
    if chaine:
        if not chaine.get("nom"):
            raise Erreur("« chaine » doit avoir un « nom ».")
    if args.action == "miniature":
        print(f"Miniature prête : {miniature(dossier, analyse, extraits, chaine)}")
        return
    shorts = extraits.get("shorts")
    verifier(shorts, analyse)
    if chaine:
        shorts = [{"chaine": chaine, **x} for x in shorts]
    if args.seulement:
        shorts = [x for x in shorts if x["nom"] == args.seulement]
        if not shorts:
            raise Erreur(f"Aucun short nommé {args.seulement}.")
    caleur = None
    if any(s.get("texte") for x in shorts for s in x["segments"]) and Path(analyse["source"]).exists():
        print("Calage des textes relus sur la voix…", flush=True)
        caleur = ecoute.Caleur(analyse["source"])
    for short in shorts:
        print(f"Vidéo prête : {monter_un(dossier, short, analyse, caleur)}")


if __name__ == "__main__":
    for flux in (sys.stdout, sys.stderr):
        flux.reconfigure(encoding="utf-8")
    try:
        main()
    except Erreur as e:
        sys.exit(f"Erreur : {e}")
