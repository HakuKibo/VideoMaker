"""Cartes graphiques dessinées localement, quand aucune image ne convient."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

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


def _remplir(image, largeur, hauteur):
    echelle = max(largeur / image.width, hauteur / image.height)
    image = image.resize((round(image.width * echelle), round(image.height * echelle)), Image.Resampling.LANCZOS)
    x, y = (image.width - largeur) // 2, (image.height - hauteur) // 2
    return image.crop((x, y, x + largeur, y + hauteur))


def miniature(visage, jeu, reglage, chaine, chemin):
    """Visage en haut, jeu en bas, titre à la jonction. Tout l'utile tient dans le 3:4 central des profils."""
    jonction, fondu = 960, 260
    fond = Image.new("RGB", (LARGEUR, HAUTEUR))
    bas = _remplir(Image.open(jeu).convert("RGB"), LARGEUR, HAUTEUR - jonction + fondu // 2)
    haut = _remplir(Image.open(visage).convert("RGB"), LARGEUR, jonction + fondu // 2)
    haut = ImageEnhance.Brightness(haut.filter(ImageFilter.UnsharpMask(4, 90, 2))).enhance(reglage.get("lumiere", 1.3))
    haut = ImageEnhance.Contrast(haut).enhance(1.1)
    bas = ImageEnhance.Color(bas).enhance(1.25)
    fond.paste(bas, (0, jonction - fondu // 2))
    masque = Image.new("L", haut.size, 255)
    d = ImageDraw.Draw(masque)
    for i in range(fondu):
        d.line((0, haut.height - fondu + i, LARGEUR, haut.height - fondu + i), fill=round(255 * (1 - i / fondu)))
    fond.paste(haut, (0, 0), masque)

    # Ombre douce derrière le titre : lisible sans bandeau ni cadre.
    ombre = Image.new("L", (LARGEUR, HAUTEUR), 0)
    ImageDraw.Draw(ombre).ellipse((-200, jonction - 300, LARGEUR + 200, jonction + 300), fill=190)
    fond.paste("#08060F", (0, 0), ombre.filter(ImageFilter.GaussianBlur(110)))

    d = ImageDraw.Draw(fond)
    petit, grand = reglage["titre"], reglage.get("titre_fort", "")
    y = jonction - 190
    for texte, taille, couleur in ((petit, 120, "#FFFFFF"), (grand, 230, reglage.get("couleur", "#B44CFF"))):
        if not texte:
            continue
        texte = texte.upper()
        while (police := ImageFont.truetype(str(POLICE), taille)) and d.textlength(texte, font=police) > 960:
            taille -= 4
        b = d.textbbox((0, 0), texte, font=police)
        d.text(((LARGEUR - b[2] - b[0]) / 2, y - b[1]), texte, font=police, fill=couleur,
               stroke_width=max(6, taille // 16), stroke_fill="#08060F")
        y += b[3] - b[1] + 44
    if chaine:
        logo = chemin.with_name("miniature-chaine.png")
        etiquette({**chaine, "appel": f"En live sur {chaine.get('plateforme', 'Twitch')}"}, logo, grande=True)
        image = Image.open(logo)
        fond.paste(image, ((LARGEUR - image.width) // 2, 1660 - image.height), image)
        logo.unlink()
    fond.save(chemin)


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
