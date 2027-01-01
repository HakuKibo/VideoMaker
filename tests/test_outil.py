import io
import json
import sys
import tempfile
import unittest
import wave
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outil"))
import derush  # noqa: E402
import ecoute  # noqa: E402
import export  # noqa: E402
import images  # noqa: E402
import montage  # noqa: E402
import projet  # noqa: E402
import soustitres  # noqa: E402
import voix  # noqa: E402


def mot(texte, debut, fin):
    return {"mot": texte, "debut": debut, "fin": fin}


class Voix(unittest.TestCase):
    def test_ponctuation_collee(self):
        self.assertEqual(voix.mots_ecrits("Oui ! « Non » ?"), ["Oui\u00a0!", "«\u00a0Non\u00a0»\u00a0?"])

    def test_mots_cales_et_interpoles(self):
        sons = [("a", 0.0, 0.1), ("b", 0.1, 0.2), ("e", 0.6, 0.8)]
        cales = voix.caler_mots(["un", "deux", "trois"], ["ab", "xy", "e"], sons, 1.0)
        self.assertEqual([m["debut"] for m in cales], [0.0, 0.3, 0.6])
        self.assertEqual(cales[-1]["fin"], 0.8)


class SousTitres(unittest.TestCase):
    def test_coupe_a_la_ponctuation(self):
        mots = [mot(t, i, i + 1) for i, t in enumerate(["Salut,", "toi", "et", "moi", "aussi"])]
        groupes = [[m["mot"] for m in g] for g in soustitres.grouper(mots)]
        self.assertEqual(groupes, [["Salut,"], ["toi", "et", "moi"], ["aussi"]])

    def test_marges_du_style(self):
        style = {**projet.STYLE_DEFAUT, "marge_mots": 1186}
        minutage = {"duree": 1, "scenes": [{"debut": 0, "fin": 1, "mots": [mot("Oui", 0, 1)]}]}
        with tempfile.TemporaryDirectory() as d:
            soustitres.ecrire_ass({"style": style}, minutage, Path(d) / "s.ass")
            texte = (Path(d) / "s.ass").read_text(encoding="utf-8")
        self.assertIn("110,110,1186,1\n", texte)

    def test_titre_sans_fond(self):
        titre = soustitres._titre("Riche *55 secondes*", projet.STYLE_DEFAUT)
        self.assertIn("RICHE\\N{\\fs", titre)
        self.assertIn("&H3D2DFF&}55 SECONDES", titre)

    def test_temps(self):
        self.assertEqual(soustitres._temps(59.999), "0:01:00.00")
        self.assertEqual(soustitres._temps(3661.5, False), "01:01:01,500")


class Montage(unittest.TestCase):
    def test_plans_sans_trou(self):
        short = {"scenes": [{"visuels": [1, 2, 3]}, {"visuels": [4]}]}
        plans = montage.decouper(short, {"scenes": [{"debut": 0, "fin": 1.237}, {"debut": 1.237, "fin": 2.5}]})
        position = 0
        for plan in plans:
            self.assertEqual(plan["debut"], position)
            position += plan["images"]
        self.assertEqual(position, 75)

    def test_xml(self):
        with tempfile.TemporaryDirectory() as d:
            cible = Path(d) / "t.xml"
            (Path(d) / "sortie").mkdir()
            with wave.open(str(Path(d) / "sortie" / "voix.wav"), "wb") as f:
                f.setparams((2, 2, 48000, 0, "NONE", ""))
            plans = [{"fichier": "a b.mp4", "debut": 0, "images": 30}]
            export.ecrire_xml(Path(d).resolve(), "Chats & chiens", plans, cible)
            racine = ET.parse(cible).getroot()
            self.assertEqual(racine.findtext("sequence/name"), "Chats & chiens")
            self.assertIn("a%20b.mp4", racine.findtext(".//pathurl"))


class Derush(unittest.TestCase):
    def test_recoller(self):
        bouts = [(" J", 0, 1), ("'ai", 1, 2), (" vu", 2, 3), (" ?", 3, 9)]
        self.assertEqual(ecoute.recoller(bouts), [mot("J'ai", 0, 2), mot("vu\u00a0?", 2, 3)])

    def test_enleve_les_blancs_mais_pas_le_bruit(self):
        mots = [mot("a", 1.0, 1.5), mot("b", 4.0, 4.5)]
        calme = [-60.0] * 40
        self.assertEqual(derush.intervalles(mots, 0.5, 5.5, calme, -40), [(0.88, 1.72), (3.88, 4.72)])
        cri = [*calme[:11], -5.0, *calme[12:]]
        self.assertEqual(derush.intervalles(mots, 0.5, 5.5, cri, -40), [(0.88, 4.72)])
        self.assertEqual(derush.intervalles(mots, 0.5, 5.5, calme, -40, False), [(0.5, 5.5)])

    def test_mots_replaces_apres_coupe(self):
        analyse = {"duree": 10, "volume": [-20.0] * 4 + [-60.0] * 12 + [-20.0] * 24,
                   "mots": [mot("Un", 0.5, 1.0), mot("lien.", 4.0, 4.5)]}
        short = {"segments": [{"debut": 0.2, "fin": 4.5}], "corrections": {"lien": "chien"}}
        plans, minutage = derush.preparer(short, analyse)
        self.assertEqual(len(plans), 2)
        dernier = minutage["scenes"][1]["mots"][0]
        self.assertEqual(dernier["mot"], "chien.")
        self.assertAlmostEqual(dernier["debut"], plans[1]["debut"] / 30 + 0.12, places=2)

    def test_texte_relu_garde_les_temps(self):
        mots = [mot("Coff", 1.0, 1.2), mot("mythique,", 1.2, 1.6), mot("lege.", 2.0, 2.4)]
        relus = derush.reecrire(mots, "Coffre mythique, coffre légendaire.".split(), 0.5, 3)
        self.assertEqual([m["mot"] for m in relus], ["Coffre", "mythique,", "coffre", "légendaire."])
        self.assertEqual([m["debut"] for m in relus][:3], [1.0, 1.2, 2.0])
        self.assertEqual(derush.reecrire(mots, [], 0, 3), [])

    def test_repartir(self):
        morceaux = [(" J", 0.0), ("'ai", 0.4), (" vu", 0.6), (" !", 0.9)]
        mots = ecoute.repartir(["J'ai", "vu\u00a0!"], morceaux, 0.2, 1.0)
        self.assertEqual(mots, [mot("J'ai", 0.2, 0.6), mot("vu\u00a0!", 0.6, 1.0)])

    def test_duree_selon_le_format(self):
        self.assertIsNone(derush.conseil_duree("court", 32))
        self.assertIn("61 s", derush.conseil_duree("tiktok-remunere", 60.4))
        self.assertIsNone(derush.conseil_duree("tiktok-remunere", 65))

    def test_ralenti(self):
        analyse = {"duree": 10, "volume": [-20.0] * 40, "mots": [mot("Non", 1.5, 2.0)]}
        plans, minutage = derush.preparer({"segments": [{"debut": 1, "fin": 2, "vitesse": 0.5}]}, analyse)
        self.assertEqual(plans[0]["images"], 60)
        self.assertEqual(minutage["scenes"][0]["mots"], [mot("Non", 1.0, 2.0)])

    def test_equilibre_des_voix(self):
        import numpy as np
        fort, faible = np.full((48000, 2), 0.5, "float32"), np.full((48000, 2), 0.02, "float32")
        self.assertAlmostEqual(derush.equilibrer(fort, {}, True), -14.0, places=1)
        self.assertEqual(derush.equilibrer(faible, {}, True), 9.0)
        self.assertEqual(derush.equilibrer(faible, {}, False), 0.0)

    def test_couleur_selon_la_voix(self):
        analyse = {"duree": 10, "volume": [-20.0] * 40, "mots": [mot("Oui", 1.0, 1.5), mot("Non", 4.0, 4.5)]}
        short = {"style": projet.STYLE_DEFAUT, "segments": [
            {"debut": 1, "fin": 2}, {"debut": 4, "fin": 5, "qui": "mate"}]}
        _, minutage = derush.preparer(short, analyse)
        with tempfile.TemporaryDirectory() as d:
            soustitres.ecrire_ass(short, minutage, Path(d) / "s.ass")
            texte = (Path(d) / "s.ass").read_text(encoding="utf-8")
        self.assertIn("{\\c&H0AD6FF&}OUI", texte)
        self.assertIn("{\\c&H3D2DFF&}NON", texte)

    def test_zone_refusee(self):
        short = {"nom": "x", "segments": [{"debut": 0, "fin": 1}],
                 "cadrage": {"mode": "double", "haut": [0.9, 0, 0.5, 1], "bas": [0, 0, 1, 1]}}
        with self.assertRaises(projet.Erreur):
            derush.verifier([short], {"duree": 5})


class Projet(unittest.TestCase):
    def test_media_hors_du_projet(self):
        with self.assertRaises(projet.Erreur):
            projet.fichier_du_projet(Path("/tmp/x").resolve(), "../secret.jpg")

    def test_exemple_valide(self):
        dossier, short = projet.charger(Path(__file__).parent.parent / "exemples" / "poulpe")
        self.assertEqual(projet.verifier(dossier, short), ([], []))


class Skills(unittest.TestCase):
    def test_renvois_codex_a_jour(self):
        racine = Path(__file__).parent.parent
        originaux = {f.parent.name: f.read_text(encoding="utf-8") for f in (racine / ".claude/skills").glob("*/SKILL.md")}
        renvois = {f.parent.name: f.read_text(encoding="utf-8") for f in (racine / ".agents/skills").glob("*/SKILL.md")}
        self.assertEqual(originaux.keys(), renvois.keys())
        for nom, texte in originaux.items():
            entete = texte.split("---")[1]
            self.assertEqual(entete, renvois[nom].split("---")[1])
            self.assertIn(f".claude/skills/{nom}/SKILL.md", renvois[nom])
            # Un « : » dans une valeur rend l'en-tête YAML invalide : la skill serait ignorée.
            for ligne in entete.strip().splitlines():
                self.assertNotIn(": ", ligne.split(": ", 1)[1])


class Images(unittest.TestCase):
    def test_credits_et_licences(self):
        adresses = []

        def ouvrir(requete, timeout):
            adresses.append(requete.full_url)
            if "api.openverse.org" in requete.full_url:
                corps = {"results": [{"url": "https://exemple.org/a.jpg", "title": "A", "creator": "B", "license": "by"}]}
                return io.BytesIO(json.dumps(corps).encode())
            reponse = io.BytesIO(b"image")
            reponse.headers = mock.Mock(get_content_type=lambda: "image/jpeg")
            return reponse

        with tempfile.TemporaryDirectory() as d, mock.patch("urllib.request.urlopen", ouvrir), \
                mock.patch.dict("os.environ", {"PEXELS_API_KEY": ""}):
            self.assertEqual(images.chercher(Path(d), "Red Octopus"), ["red-octopus-1.jpg"])
            self.assertEqual(projet.credits(Path(d))["red-octopus-1.jpg"]["licence"], "BY")
        self.assertIn("license=cc0%2Cpdm%2Cby&", adresses[0])


if __name__ == "__main__":
    unittest.main()
