"""Sous-titres animés (ASS) pour la vidéo et simples (SRT) pour le montage."""
import re
import unicodedata

from projet import HAUTEUR, LARGEUR

FIN_DE_PHRASE = (".", "!", "?", "…")
PAUSE = (",", ";", ":")
LECTURE_MIN = 0.5  # un groupe coupé à une virgule reste au moins ce temps à l'écran


def grouper(mots, maximum=3, caracteres=18):
    """Petits groupes lisibles d'un coup d'œil, coupés à la ponctuation."""
    groupes, courant = [], []
    for mot in mots:
        longueur = sum(len(m["mot"]) + 1 for m in courant) + len(mot["mot"])
        if courant and (len(courant) >= maximum or longueur > caracteres):
            groupes.append(courant)
            courant = []
        courant.append(mot)
        fin, duree = mot["mot"].rstrip("»\u00a0 "), mot["fin"] - courant[0]["debut"]
        if fin.endswith(FIN_DE_PHRASE) or (fin.endswith(PAUSE) and duree >= LECTURE_MIN):
            groupes.append(courant)
            courant = []
    if courant:
        groupes.append(courant)
    return groupes


def tous_les_groupes(minutage, maximum):
    return [g for scene in minutage["scenes"] for g in grouper(scene["mots"], maximum)]


def _temps(secondes, centiemes=True):
    unite = 100 if centiemes else 1000
    total = round(secondes * unite)
    reste, h, m, s = total % unite, total // unite // 3600, total // unite // 60 % 60, total // unite % 60
    return f"{h}:{m:02}:{s:02}.{reste:02}" if centiemes else f"{h:02}:{m:02}:{s:02},{reste:03}"


def _couleur(hexa):
    r, v, b = hexa.lstrip("#")[0:2], hexa.lstrip("#")[2:4], hexa.lstrip("#")[4:6]
    return f"&H{b}{v}{r}&".upper()


def nu(texte):
    """Mot sans accent ni ponctuation, pour comparer."""
    texte = unicodedata.normalize("NFD", texte.lower())
    return "".join(c for c in texte if c.isalnum())


def _propre(texte):
    return texte.replace("\\", "/").replace("{", "(").replace("}", ")")


def _fins(groupes, duree):
    """Un groupe reste affiché jusqu'au suivant, sauf si le silence est long."""
    for i, groupe in enumerate(groupes):
        suivant = groupes[i + 1][0]["debut"] if i + 1 < len(groupes) else duree
        yield groupe, min(suivant, groupe[-1]["fin"] + 0.4)


def ecrire_srt(minutage, chemin, maximum=3):
    lignes = []
    groupes = tous_les_groupes(minutage, maximum)
    for n, (groupe, fin) in enumerate(_fins(groupes, minutage["duree"]), 1):
        texte = " ".join(m["mot"] for m in groupe)
        lignes.append(f"{n}\n{_temps(groupe[0]['debut'], False)} --> {_temps(fin, False)}\n{texte}\n")
    chemin.write_text("\n".join(lignes), encoding="utf-8")


def _titre(accroche, style):
    """Titre posé sur l'image, sans fond. La partie entre *étoiles* passe en grand et en couleur."""
    lignes = []
    for i, bout in enumerate(re.split(r"\*(.+?)\*", accroche)):
        bout = _propre(bout.strip()).upper()
        if not bout:
            continue
        if i % 2:
            lignes.append(f"{{\\fs{round(style['taille'] * 1.35)}\\c{_couleur(style['fort'])}}}{bout}{{\\r}}")
        else:
            lignes.append(bout)
    entree = "{\\fad(0,180)\\frz2\\fscx80\\fscy80\\t(0,120,\\fscx104\\fscy104)\\t(120,200,\\fscx100\\fscy100)}"
    return entree + "\\N".join(lignes)


def ecrire_ass(short, minutage, chemin):
    style = short["style"]
    accent, taille = _couleur(style["accent"]), style["taille"]
    lignes = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {LARGEUR}", f"PlayResY: {HAUTEUR}",
        "WrapStyle: 0", "ScaledBorderAndShadow: yes", "", "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        # Marge basse de 620 par défaut : au-dessus de la description et des boutons des applis.
        f"Style: Mots,Montserrat ExtraBold,{taille},&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,"
        f"0,0,0,0,100,100,0,0,1,{round(taille / 14)},3,2,110,110,{style.get('marge_mots', 620)},1",
        f"Style: Accroche,Montserrat ExtraBold,{round(taille * 0.72)},&H00FFFFFF,&H00FFFFFF,&H00101010,&H90000000,"
        f"0,0,0,0,100,100,0,0,1,{round(taille / 16)},5,8,70,70,{style.get('marge_accroche', 300)},1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]

    def evenement(debut, fin, nom, texte):
        lignes.append(f"Dialogue: 0,{_temps(debut)},{_temps(fin)},{nom},,0,0,0,,{texte}")

    accroche = short.get("accroche_ecran")
    if accroche:
        fin = min(3.0, minutage["duree"])
        evenement(0, fin, "Accroche", _titre(accroche, style))

    groupes = tous_les_groupes(minutage, style["mots_par_ligne"])
    for groupe, fin in _fins(groupes, minutage["duree"]):
        textes = [_propre(m["mot"].upper() if style["majuscules"] else m["mot"]) for m in groupe]
        for i, mot in enumerate(groupe):
            jusque = groupe[i + 1]["debut"] if i + 1 < len(groupe) else fin
            if jusque <= mot["debut"]:
                continue
            effet = "{\\fscx88\\fscy88\\t(0,90,\\fscx100\\fscy100)}" if i == 0 else ""
            teinte = _couleur(style["mate"]) if mot.get("qui") == "mate" else accent
            rendu = " ".join(f"{{\\c{teinte}}}{t}{{\\c&HFFFFFF&}}" if j == i else t for j, t in enumerate(textes))
            evenement(mot["debut"], jusque, "Mots", effet + rendu)
    chemin.write_text("\n".join(lignes) + "\n", encoding="utf-8")
