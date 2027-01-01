"""Assemblage vidéo avec ffmpeg."""
import json
import re
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from functools import cache

import cartes
import soustitres
from projet import HAUTEUR, IMAGES, IPS, LARGEUR, Erreur, fichier_du_projet

MOUVEMENTS = ("avant", "arriere")  # en alternance, sauf choix contraire
ENCODAGE_PLAN = ("-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-r", IPS)


@cache
def ffmpeg():
    """Le ffmpeg installé s'il sait incruster les sous-titres, sinon celui de pip."""
    if chemin := shutil.which("ffmpeg"):
        filtres = subprocess.run([chemin, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        if " ass " in filtres:
            return chemin
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def lancer(arguments, dossier):
    commande = [ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", *map(str, arguments)]
    resultat = subprocess.run(commande, cwd=dossier, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if resultat.returncode:
        raise Erreur("ffmpeg a échoué :\n" + resultat.stderr[-1500:])


def lire_minutage(dossier, short):
    fichier = dossier / "sortie" / "minutage.json"
    if not fichier.exists():
        raise Erreur("La voix n'est pas encore générée. Lance : python outil/short.py voix <projet>")
    minutage = json.loads(fichier.read_text(encoding="utf-8"))
    from voix import mots_ecrits
    actuel = [mots_ecrits(s["texte"]) for s in short["scenes"]]
    if actuel != [[m["mot"] for m in s["mots"]] for s in minutage["scenes"]]:
        raise Erreur("Le texte a changé depuis la voix. Relance : python outil/short.py voix <projet>")
    return minutage


def decouper(short, minutage):
    """Répartit les visuels de chaque scène, en images entières et sans dérive."""
    plans = []
    for scene, temps in zip(short["scenes"], minutage["scenes"]):
        debut, fin = round(temps["debut"] * IPS), round(temps["fin"] * IPS)
        visuels = scene["visuels"]
        for i, visuel in enumerate(visuels):
            a = debut + (fin - debut) * i // len(visuels)
            b = debut + (fin - debut) * (i + 1) // len(visuels)
            if b > a:
                plans.append({"visuel": visuel, "debut": a, "images": b - a})
    return plans


def cadre(largeur, hauteur, entier):
    """Remplit l'écran vertical, ou montre tout le visuel sur un fond flou."""
    remplir = f"scale={largeur}:{hauteur}:force_original_aspect_ratio=increase,crop={largeur}:{hauteur}"
    if not entier:
        return f"[0:v]{remplir},setsar=1"
    return (
        f"[0:v]split[a][b];[a]{remplir},boxblur=40:2,eq=brightness=-0.15[fond];"
        f"[b]scale={largeur}:{hauteur}:force_original_aspect_ratio=decrease[net];"
        "[fond][net]overlay=(W-w)/2:(H-h)/2,setsar=1"
    )


def rendre_plan(dossier, plan, numero):
    visuel, n = plan["visuel"], plan["images"]
    sortie = f"sortie/plans/plan-{numero:02}.mp4"
    if "carte" in visuel:
        source = dossier / "sortie" / "plans" / f"carte-{numero:02}.png"
        cartes.dessiner(visuel["carte"], source)
    else:
        source = fichier_du_projet(dossier, visuel["fichier"])
    entier = visuel.get("cadrage") == "entier"

    if source.suffix.lower() in IMAGES:
        mouvement = visuel.get("mouvement") or MOUVEMENTS[(numero - 1) % 2]
        p = f"on/{max(1, n - 1)}"
        zoom = {"avant": f"1+0.10*{p}", "arriere": f"1.10-0.10*{p}"}.get(mouvement, "1.10")
        x = {"gauche": f"(iw-iw/zoom)*(1-{p})", "droite": f"(iw-iw/zoom)*{p}"}.get(mouvement, "(iw-iw/zoom)/2")
        # Image doublée avant le zoom, sinon le mouvement tremble.
        filtre = (
            f"{cadre(LARGEUR * 2, HAUTEUR * 2, entier)},"
            f"zoompan=z='{zoom}':x='{x}':y='(ih-ih/zoom)/2':d={n}:s={LARGEUR}x{HAUTEUR}:fps={IPS}"
        )
        entree = ["-i", source]
    else:
        filtre = f"{cadre(LARGEUR, HAUTEUR, entier)},fps={IPS}"
        entree = ["-stream_loop", "-1", "-ss", visuel.get("debut", 0), "-i", source]
    lancer([*entree, "-filter_complex", f"{filtre},format=yuv420p[v]", "-map", "[v]", "-an", "-frames:v", n,
            *ENCODAGE_PLAN, sortie], dossier)
    return sortie


def vider_plans(dossier):
    shutil.rmtree(dossier / "sortie" / "plans", ignore_errors=True)
    (dossier / "sortie" / "plans").mkdir(parents=True)


def monter(dossier, short):
    minutage = lire_minutage(dossier, short)
    vider_plans(dossier)
    plans = decouper(short, minutage)
    print(f"Rendu de {len(plans)} plans…", flush=True)
    with ThreadPoolExecutor(2) as groupe:
        fichiers = list(groupe.map(lambda x: rendre_plan(dossier, x[1], x[0]), enumerate(plans, 1)))
    for plan, fichier in zip(plans, fichiers):
        plan["fichier"] = fichier
    assembler(dossier, short, plans, minutage)
    return plans


ADOUCIR = (  # micro trop fort : moins de graves sourds et d'aigus agressifs, cris contenus
    "highpass=f=80,equalizer=f=3300:t=q:w=1.2:g=-3,deesser=i=0.35,"
    "acompressor=threshold=-20dB:ratio=3.5:attack=4:release=140:knee=6"
)


def egaliser(entrees, graphe, dossier):
    """Mesure le volume, puis l'amène à -14 LUFS par un gain fixe : aucun effet de pompe."""
    commande = [ffmpeg(), "-hide_banner", "-nostats", *map(str, entrees), "-filter_complex",
                f"{graphe},loudnorm=print_format=json[a]", "-map", "[a]", "-f", "null", "-"]
    sortie = subprocess.run(commande, cwd=dossier, capture_output=True, text=True, encoding="utf-8", errors="replace")
    mesure = re.search(r'"input_i"\s*:\s*"(-?[\d.]+)"', sortie.stderr)
    if not mesure:
        raise Erreur("Mesure du volume impossible :\n" + sortie.stderr[-800:])
    gain = -14 - float(mesure[1])
    return f"{graphe},volume={gain:.2f}dB,aresample=192000,alimiter=limit=0.8:level=false:attack=3:release=60,aresample=48000[a]"


def assembler(dossier, short, plans, minutage):
    """Colle les plans, ajoute la voix, la musique et les sous-titres."""
    sortie = dossier / "sortie"
    fichiers = [p["fichier"] for p in plans]
    soustitres.ecrire_ass(short, minutage, sortie / "sous-titres.ass")
    soustitres.ecrire_srt(minutage, sortie / "sous-titres.srt", short["style"]["mots_par_ligne"])
    # Chemins relatifs : les « : » de Windows cassent les filtres ffmpeg.
    (sortie / "polices").mkdir(exist_ok=True)
    shutil.copy(cartes.POLICE, sortie / "polices")
    (sortie / "liste.txt").write_text("".join(f"file '{f.removeprefix('sortie/')}'\n" for f in fichiers))

    entrees = ["-f", "concat", "-i", "sortie/liste.txt", "-i", "sortie/voix.wav"]
    video = "[0:v]ass=sortie/sous-titres.ass:fontsdir=sortie/polices[v]"
    if musique := short.get("musique"):
        entrees += ["-stream_loop", "-1", "-i", fichier_du_projet(dossier, musique)]
        volume = float(short.get("volume_musique", 0.18))
        son = (
            f"[1:a]aresample=48000,{ADOUCIR},asplit[voix][cle];"
            f"[2:a]aresample=48000,volume={volume}[fond];"
            "[fond][cle]sidechaincompress=threshold=0.03:ratio=6:release=350[bas];"
            "[voix][bas]amix=inputs=2:duration=first:normalize=0"
        )
    else:
        son = f"[1:a]aresample=48000,{ADOUCIR}"
    son = egaliser(entrees, son, dossier)
    print("Assemblage final…", flush=True)
    total = sum(p["images"] for p in plans)
    if chaine := short.get("chaine"):
        n = entrees.count("-i")
        cartes.etiquette(chaine, sortie / "etiquette.png")
        cartes.etiquette(chaine, sortie / "etiquette-fin.png", grande=True)
        for nom in ("etiquette", "etiquette-fin"):
            entrees += ["-loop", "1", "-framerate", IPS, "-i", f"sortie/{nom}.png"]
        # La petite reste en haut à gauche, la grande la remplace pour la chute.
        fin = max(0.0, total / IPS - float(chaine.get("duree_fin", 3)))
        video = (video.removesuffix("[v]") + f"[s];[{n + 1}:v]format=rgba,fade=in:st={fin:.2f}:d=0.25:alpha=1[grande];"
                 f"[s][{n}:v]overlay=40:150:enable='lt(t,{fin:.2f})'[p];"
                 f"[p][grande]overlay=(W-w)/2:1000-h/2:enable='gte(t,{fin:.2f})',format=yuv420p[v]")
    lancer([*entrees, "-filter_complex", f"{video};{son}", "-map", "[v]", "-map", "[a]",
            "-frames:v", total, "-t", f"{total / IPS:.4f}", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-movflags", "+faststart", "sortie/short.mp4"], dossier)
    (sortie / "liste.txt").unlink()
