import io
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "outil"))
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
            plans = [{"fichier": "a b.mp4", "debut": 0, "images": 30}]
            export.ecrire_xml(Path(d).resolve(), "Chats & chiens", plans, cible)
            racine = ET.parse(cible).getroot()
            self.assertEqual(racine.findtext("sequence/name"), "Chats & chiens")
            self.assertIn("a%20b.mp4", racine.findtext(".//pathurl"))


class Projet(unittest.TestCase):
    def test_media_hors_du_projet(self):
        with self.assertRaises(projet.Erreur):
            projet.fichier_du_projet(Path("/tmp/x").resolve(), "../secret.jpg")

    def test_exemple_valide(self):
        dossier, short = projet.charger(Path(__file__).parent.parent / "exemples" / "poulpe")
        self.assertEqual(projet.verifier(dossier, short), ([], []))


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
