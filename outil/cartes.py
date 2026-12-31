"""Cartes graphiques dessinées localement, quand aucune image ne convient."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

from projet import HAUTEUR, LARGEUR

POLICE = Path(__file__).parent / "polices" / "Montserrat-ExtraBold.ttf"
PALETTES = {
    "nuit": ("#0B1026", "#3A2E8C", "#16A3C7"),
    "braise": ("#2B0A1E", "#A8324A", "#F08A3C"),
    "foret": ("#06231F", "#12705A", "#B4C94A"),
    "encre": ("#101114", "#2B3140", "#6E7C99"),
}


def etiquette(chaine, chemin, grande=False):
    """Étiquette de la chaîne : discrète pendant le short, grande avec un appel à la fin."""
    echelle = 1.0 if grande else 0.62
    fond, encre = chaine.get("couleur", "#9146FF"), "#FFFFFF"
    p_nom = ImageFont.truetype(str(POLICE), round(84 * echelle))
    p_petit = ImageFont.truetype(str(POLICE), round(40 * echelle))
    haut = chaine.get("appel", "Rejoins le live") if grande else f"EN LIVE SUR {chaine.get('plateforme', 'Twitch').upper()}"
    marge, ecart = round(44 * echelle), round(18 * echelle)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    b_haut, b_nom = d.textbbox((0, 0), haut, font=p_petit), d.textbbox((0, 0), chaine["nom"], font=p_nom)
    bande = b_haut[3] - b_haut[1] + 2 * ecart
    largeur = round(max(b_haut[2], b_nom[2]) + 2 * marge)
    hauteur = round(bande + b_nom[3] - b_nom[1] + 2 * marge * 0.7)
    image = Image.new("RGBA", (largeur, hauteur), (0, 0, 0, 0))
    d = ImageDraw.Draw(image)
    rayon = round(26 * echelle)
    d.rounded_rectangle((0, 0, largeur - 1, hauteur - 1), rayon, fill="#101010")
    d.rounded_rectangle((0, 0, largeur - 1, bande), rayon, fill=fond, corners=(True, True, False, False))
    d.text(((largeur - b_haut[2]) / 2, ecart - b_haut[1]), haut, font=p_petit, fill=encre)
    d.text(((largeur - b_nom[2]) / 2, bande + marge * 0.7 - b_nom[1]), chaine["nom"], font=p_nom, fill=encre)
    image.save(chemin)


def _ajuster(dessin, texte, taille, largeur):
    """Réduit la taille puis coupe en lignes pour tenir dans la largeur."""
    while True:
        police = ImageFont.truetype(str(POLICE), taille)
        lignes, courante = [], ""
        for mot in texte.split():
            essai = f"{courante} {mot}".strip()
            if courante and dessin.textlength(essai, font=police) > largeur:
                lignes.append(courante)
                courante = mot
            else:
                courante = essai
        lignes.append(courante)
        if taille <= 40 or all(dessin.textlength(ligne, font=police) <= largeur for ligne in lignes):
            return police, "\n".join(lignes)
        taille -= 8


def dessiner(carte, chemin):
    fond, milieu, vif = PALETTES.get(carte.get("palette", "nuit"), PALETTES["nuit"])
    # Halos dessinés en petit puis agrandis : flou très doux et rapide.
    l, h = LARGEUR // 8, HAUTEUR // 8
    image = Image.new("RGB", (l, h), fond)
    d = ImageDraw.Draw(image)
    d.ellipse((-l * 0.5, h * 0.08, l * 0.9, h * 0.62), fill=milieu)
    d.ellipse((l * 0.55, -h * 0.12, l * 1.4, h * 0.3), fill=vif)
    image = image.filter(ImageFilter.GaussianBlur(24)).resize((LARGEUR, HAUTEUR), Image.Resampling.BICUBIC)
    d = ImageDraw.Draw(image)

    blocs = []
    if carte.get("grand"):
        blocs.append((*_ajuster(d, str(carte["grand"]), 420, 860), "white"))
    if carte.get("titre"):
        blocs.append((*_ajuster(d, carte["titre"], 120, 820), "white"))
    boites = [d.multiline_textbbox((0, 0), t, font=p, align="center", spacing=16) for p, t, _ in blocs]
    hauteur = sum(b[3] - b[1] for b in boites) + 60 * (len(blocs) - 1)
    # Centré à 40 % de la hauteur : les sous-titres occupent la zone du dessous.
    y = HAUTEUR * 0.40 - hauteur / 2
    for (police, texte, couleur), b in zip(blocs, boites):
        x = (LARGEUR - (b[2] - b[0])) / 2 - b[0]
        d.multiline_text((x, y - b[1]), texte, font=police, fill=couleur, align="center", spacing=16)
        y += b[3] - b[1] + 60
    image.save(chemin)
