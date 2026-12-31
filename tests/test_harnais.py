"""Tests hors réseau du prototype ``harnais``. Sources et modèles factices."""

from __future__ import annotations

import http.server
import json
import os
import sys
import tempfile
import threading
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

RACINE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RACINE))

from harnais import banc  # noqa: E402
from harnais.config import Config, ErreurConfig, Modele, charger, verifier_local  # noqa: E402
from harnais.dossiers import charger_dossier  # noqa: E402
from harnais.espaces import EnvoiBloque, ouvrir_dossier, ouvrir_recherche  # noqa: E402
from harnais.filtre import Filtre  # noqa: E402
from harnais.journal import Journal  # noqa: E402
from harnais.modele import Client, ErreurModele, verifier_service  # noqa: E402
from harnais.outils import BoiteAOutils  # noqa: E402
from harnais.verificateur import verifier  # noqa: E402

FICTIF = RACINE / "harnais" / "exemples" / "dossier-fictif"
TERMES = ["Zéphirine Quastelle", "Orvanne Bâtiment"]
# Identifiant et texte inventés : aucune valeur juridique.
ARTICLE = {
    "id": "LEGIARTI000000000001",
    "title": "Article 1240",
    "text": "Texte factice.",
    "metadata": {"number": "1240", "applicable_at_as_of_date": True},
    "parent_text": {"title": "Code civil"},
}


class Sources:
    """Fausses fonctions de recherche : note tout ce qui serait sorti."""

    def __init__(self):
        self.envois: list[tuple[str, dict]] = []
        self.fonctions = {
            nom: self._faux(nom)
            for nom in ("search_articles", "get_article", "search_case_law", "get_decision")
        }

    def _faux(self, nom):
        def appel(**kwargs):
            self.envois.append((nom, kwargs))
            if nom == "get_article":
                return ARTICLE
            return {"results": [{"id": ARTICLE["id"], "number": "1240"}]}

        return appel


def appel(nom, /, **arguments):
    return {"id": nom, "type": "function",
            "function": {"name": nom, "arguments": json.dumps(arguments)}}


class FauxModele:
    """Serveur HTTP local qui rejoue des réponses écrites d'avance."""

    def __init__(self, reponses):
        faux = self
        self.reponses = list(reponses)
        self.recus: list[dict] = []

        class Gestionnaire(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path.endswith("/api/show"):
                    self.send_error(404)
                    return
                faux.recus.append(corps)
                message = faux.reponses.pop(0)
                if message == "redirection":
                    self.send_response(307)
                    self.send_header("Location", "http://192.0.2.1/vol")
                    self.end_headers()
                    return
                rendu = json.dumps({"choices": [{"message": message}]}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(rendu)))
                self.end_headers()
                self.wfile.write(rendu)

            def log_message(self, *args):
                pass

        self.serveur = http.server.HTTPServer(("127.0.0.1", 0), Gestionnaire)
        self.url = f"http://127.0.0.1:{self.serveur.server_port}/v1"
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()

    def fermer(self):
        self.serveur.shutdown()
        self.serveur.server_close()


class TestConfig(unittest.TestCase):
    def test_refuse_toute_destination_distante_pour_un_dossier(self):
        for url, nom in (
            ("https://api.mistral.ai/v1", "m"),
            ("http://modele.example:11434/v1", "m"),
            ("http://8.8.8.8/v1", "m"),
            ("http://192.168.1.20/v1", "m"),
            ("http://127.0.0.1@exemple.test/v1", "m"),
            ("http://127.0.0.1:11434/v1", "gros-modele:cloud"),
            ("http://localhost:11434/v1", "modele:120b-cloud"),
        ):
            with self.subTest(url=url, nom=nom), self.assertRaises(ErreurConfig):
                verifier_local(url, nom, [])

    def test_serveur_du_cabinet_declare_et_en_https(self):
        verifier_local("http://[::1]:8080/v1", "m", [])
        verifier_local("https://192.168.1.20/v1", "m", ["192.168.1.20"])
        with self.assertRaises(ErreurConfig):
            verifier_local("http://192.168.1.20/v1", "m", ["192.168.1.20"])
        with self.assertRaises(ErreurConfig):
            verifier_local("https://8.8.8.8/v1", "m", ["8.8.8.8"])

    def test_dossier_hors_racine_refuse(self):
        local = Modele(url="http://127.0.0.1:1/v1", nom="m", local=True)
        config = Config(dossier=local, recherche=local, racine_dossiers=RACINE / "skill",
                        journal_recherche=Path(os.devnull))
        with self.assertRaises(ErreurConfig):
            ouvrir_dossier(config, charger_dossier(FICTIF), lambda _: True, {})

    def test_cle_interdite_dans_le_fichier(self):
        with tempfile.TemporaryDirectory() as dossier:
            fiche = Path(dossier) / "harnais.toml"
            fiche.write_text(
                '[recherche]\nurl="https://a.test/v1"\nmodele="m"\ncle="secret"\n', encoding="utf-8"
            )
            with self.assertRaises(ErreurConfig):
                charger(fiche)

    def test_exemple_charge(self):
        config = charger(RACINE / "harnais" / "exemples" / "harnais.toml")
        self.assertTrue(config.dossier.local)
        self.assertFalse(config.recherche.local)


class TestFiltre(unittest.TestCase):
    def test_termes_et_variantes(self):
        filtre = Filtre(TERMES)
        for texte in ("faute de ZEPHIRINE quastelle", "l'affaire Quastelle",
                      "responsabilité d'Orvanne", "orvanne-bâtiment"):
            with self.subTest(texte=texte):
                self.assertTrue(filtre.motifs(texte))
        self.assertEqual(filtre.motifs("trouble anormal de voisinage, bâtiment mitoyen"), [])

    def test_identifiants(self):
        filtre = Filtre(TERMES)
        for texte in ("écrire à a.b@exemple.test", "tél. 06 12 34 56 78",
                      "FR76 3000 6000 0112 3456 7890 189", "1 85 05 78 006 084 36",
                      "SIRET 123 456 789 00012", "une somme de 45 000 euros"):
            with self.subTest(texte=texte):
                self.assertTrue(filtre.motifs(texte))
        self.assertEqual(filtre.motifs("article 66-5 de la loi 71-1130, pourvoi 21-22.828"), [])

    def test_requete_longue(self):
        self.assertTrue(Filtre(TERMES).motifs_requete("mot " * 30))


class TestOutils(unittest.TestCase):
    def setUp(self):
        self.sources = Sources()
        self.demandes: list[str] = []
        self.accord = True
        self.boite = BoiteAOutils(
            filtre=Filtre(TERMES), journal=Journal(None, "dossier"),
            fonctions=self.sources.fonctions, dossier=charger_dossier(FICTIF),
            confirmer=lambda d: self.demandes.append(d) or self.accord,
        )

    def test_rien_ne_sort_avec_un_terme_du_dossier(self):
        rendu = self.boite.appeler("search_case_law", {"query": "dégât Quastelle mur"})
        self.assertIn("refusée", rendu)
        self.assertEqual(self.sources.envois, [])
        self.assertEqual(self.demandes, [])

    def test_rien_ne_sort_sans_accord(self):
        self.accord = False
        self.boite.appeler("search_case_law", {"query": "mur mitoyen"})
        self.assertEqual(self.sources.envois, [])
        self.assertEqual(self.boite.journal.lignes[-1]["issue"], "refusé")

    def test_arguments_hors_format(self):
        for nom, args in (
            ("search_articles", {"number": "1240 Quastelle"}),
            ("search_articles", {"number": "1240", "date": "hier"}),
            ("search_case_law", {"query": "mur", "jurisdiction": "xx"}),
            ("search_case_law", {"query": "mur", "autre": "x"}),
            ("get_article", {"id": "LEGIARTI000000000001"}),  # jamais vu
            ("fetch", {"id": "x"}),
        ):
            with self.subTest(nom=nom, args=args):
                self.assertTrue(self.boite.appeler(nom, args).startswith("ERREUR"))
        self.assertEqual(self.sources.envois, [])

    def test_lecture_apres_recherche_et_journal_sans_contenu(self):
        self.boite.appeler("search_articles", {"number": "1240", "code": "Code civil"})
        self.boite.appeler("get_article", {"id": ARTICLE["id"]})
        self.assertEqual(len(self.sources.envois), 2)
        self.assertNotIn("Code civil", json.dumps(self.boite.journal.lignes, ensure_ascii=False))

    def test_pieces_sans_sortir_du_dossier(self):
        self.assertIn("courrier.txt", self.boite.appeler("lister_pieces", {}))
        self.assertIn("FICTIVE", self.boite.appeler("lire_piece", {"nom": "courrier.txt"}))
        self.assertTrue(self.boite.appeler("lire_piece", {"nom": "../dossier.toml"}).startswith("ERREUR"))

    def test_espace_recherche_sans_pieces(self):
        boite = BoiteAOutils(filtre=Filtre(TERMES), journal=Journal(None, "recherche"),
                             fonctions=self.sources.fonctions)
        self.assertTrue(boite.appeler("lire_piece", {"nom": "courrier.txt"}).startswith("ERREUR"))
        rendu = boite.appeler("search_case_law", {"query": "Quastelle"})
        self.assertNotIn("quastelle", rendu.lower())

    def test_dossier_exige_une_confirmation(self):
        with self.assertRaises(ValueError):
            BoiteAOutils(filtre=Filtre(TERMES), journal=Journal(None, "dossier"),
                         fonctions={}, dossier=charger_dossier(FICTIF))


class TestVerificateur(unittest.TestCase):
    LU = [("get_article", ARTICLE)]

    def test_article_lu(self):
        rapport = verifier("Voir l'article 1240 du code civil dispose.", self.LU)
        self.assertEqual(rapport.non_verifiees, [])
        self.assertEqual(rapport.verifiees, ["article 1240 du code civil"])

    def test_la_citation_suivante_est_controlee_aussi(self):
        rapport = verifier(
            "L'article 1240 du code civil et l'article 1241 du même code.", self.LU)
        self.assertEqual(len(rapport.verifiees), 1)
        self.assertEqual(len(rapport.non_verifiees), 1)

    def test_nom_de_code_avec_et(self):
        lu = [("get_article", {**ARTICLE, "parent_text": {
            "title": "Code de la construction et de l'habitation"}})]
        rapport = verifier("art. 1240 du code de la construction et de l'habitation", lu)
        self.assertEqual(rapport.non_verifiees, [])

    def test_article_invente_autre_code_ou_liste(self):
        for reponse in ("l'article 1242 du code civil", "art. 1240 du code pénal",
                        "les articles 1240 et 1241 du code civil", "art. 1240 C. pén."):
            with self.subTest(reponse=reponse):
                rapport = verifier(reponse, self.LU)
                self.assertTrue(rapport.non_verifiees)
                self.assertIn("[non vérifié]", rapport.texte)

    def test_version_non_applicable(self):
        perime = {**ARTICLE, "metadata": {"number": "1240", "applicable_at_as_of_date": False}}
        rapport = verifier("art. 1240 C. civ.", [("get_article", perime)])
        self.assertIn("non applicable", rapport.non_verifiees[0])

    def test_identifiants(self):
        rapport = verifier("Cass. n° 99-99.999 et LEGIARTI000000000001", self.LU)
        self.assertEqual([r.split()[0] for r in rapport.non_verifiees], ["99-99.999"])


class TestContournements(unittest.TestCase):
    """Défauts trouvés à la relecture de sécurité du prototype."""

    LU = TestVerificateur.LU

    def test_caracteres_caches_ou_trompeurs(self):
        sources = Sources()
        boite = BoiteAOutils(filtre=Filtre(TERMES), journal=Journal(None, "dossier"),
                             fonctions=sources.fonctions, dossier=charger_dossier(FICTIF),
                             confirmer=lambda _: True)
        cache = "".join(chr(0xE0000 + ord(c)) for c in "secret")
        for requete in ("trouble de voisinage" + cache, "affaire Qu\u0430stelle",
                        "mur\u200bmitoyen", "mur \u202e mitoyen", "mur\nmitoyen"):
            with self.subTest(requete=ascii(requete)):
                self.assertTrue(
                    boite.appeler("search_case_law", {"query": requete}).startswith("ERREUR"))
        self.assertTrue(boite.appeler("search_articles", {"number": "06123-4567-89"})
                        .startswith("ERREUR"))
        self.assertEqual(sources.envois, [])
        self.assertTrue(Filtre(TERMES).motifs("Que risque Qu\u0430stelle ?"))

    def test_noms_courts_ligatures_pluriels(self):
        filtre = Filtre(["Jean Roy", "Lebœuf", "Marie Morel", "Jean de La Tour"])
        for texte in ("M. Roy demande", "affaire Leboeuf", "les époux Morels"):
            with self.subTest(texte=texte):
                self.assertTrue(filtre.motifs(texte))
        self.assertEqual(filtre.motifs("délai de la prescription"), [])

    def test_formats_d_identifiants(self):
        for texte in ("fr76 3000 6000 0112 3456 7890 189", "06/12/34/56/78",
                      "+33 (0)6 12 34 56 78", "0033 6 12 34 56 78", "1 85 05 2A 006 084 36",
                      "45 k€", "45 000 EUR"):
            with self.subTest(texte=texte):
                self.assertTrue(Filtre(TERMES).motifs(texte))

    def test_formes_de_references_inventees(self):
        for reponse in (
            "l'article 1240\u2011 1 du code civil", "art. 1240 sexies", "art. 1240 du RGPD",
            "art. 1240 CSS", "art. 1240, alinéa 2, du code pénal", "l'article **1241**",
            "art 1241", "article n° 1241", "articles 1240 ou 1241", "art. 1240 du même code",
            "Cass. n° 21-99999", "CE, n° 499999", "la loi n° 71-1",
        ):
            with self.subTest(reponse=ascii(reponse)):
                self.assertTrue(verifier(reponse, self.LU).non_verifiees)

    def test_loi_au_numero_entier(self):
        lu = [("get_article", {**ARTICLE, "parent_text": {"title": "Loi n° 71-1130 du 31 décembre"}})]
        self.assertEqual(verifier("art. 1240 de la loi n° 71-1130", lu).non_verifiees, [])
        self.assertTrue(verifier("art. 1240 de la loi n° 71-1", lu).non_verifiees)

    def test_version_ancienne(self):
        ancien = {**ARTICLE, "metadata": {"number": "1240", "applicable_at_as_of_date": True,
                                          "version_end_date": "2016-10-01"}}
        rapport = verifier("L'article 1240 du code civil.", [("get_article", ancien)])
        self.assertIn("ancienne", rapport.non_verifiees[0])

    def test_un_pourvoi_ne_se_prouve_pas_lui_meme(self):
        vide = ("search_case_law", {"results": [], "query": "99-99.999"})
        trouve = ("search_case_law", {"results": [{"id": "a" * 24, "number": "21-22.828"}]})
        self.assertTrue(verifier("Cass. n° 99-99.999", [vide]).non_verifiees)
        self.assertEqual(verifier("Cass. n° 21-22.828", [trouve]).non_verifiees, [])

    def test_recherche_exige_une_racine_et_trouve_les_dossiers_profonds(self):
        with tempfile.TemporaryDirectory() as temporaire:
            fiche = Path(temporaire) / "harnais.toml"
            fiche.write_text('[recherche]\nurl="https://a.test/v1"\nmodele="m"\n', encoding="utf-8")
            with self.assertRaises(ErreurConfig):
                charger(fiche)
            profond = Path(temporaire) / "affaires" / "2026" / "x"
            profond.mkdir(parents=True)
            (profond / "dossier.toml").write_text('termes_interdits=["Quastelle"]', encoding="utf-8")
            fiche.write_text('[general]\nracine_dossiers="affaires"\n[recherche]\n'
                             'url="https://a.test/v1"\nmodele="m"\n', encoding="utf-8")
            with self.assertRaises(EnvoiBloque):
                ouvrir_recherche(charger(fiche), {}).demander("Quastelle ?")

    def test_modele_relaye_par_ollama(self):
        class Relais(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                rendu = json.dumps({"remote_host": "https://distant.test"}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(rendu)))
                self.end_headers()
                self.wfile.write(rendu)

            def log_message(self, *args):
                pass

        serveur = http.server.HTTPServer(("127.0.0.1", 0), Relais)
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        self.addCleanup(serveur.server_close)
        self.addCleanup(serveur.shutdown)
        url = f"http://127.0.0.1:{serveur.server_port}/v1"
        with self.assertRaises(ErreurConfig):
            verifier_service(Modele(url=url, nom="alias", local=True))

    def test_reponse_nulle_du_modele(self):
        modele = FauxModele([None])
        self.addCleanup(modele.fermer)
        with self.assertRaises(ErreurModele):
            Client(Modele(url=modele.url, nom="m", local=True, delai=5)).converser([], [])


class TestBoutEnBout(unittest.TestCase):
    def config(self, url):
        local = Modele(url=url, nom="factice", local=True)
        return Config(dossier=local, recherche=local, racine_dossiers=FICTIF.parent,
                      journal_recherche=Path(os.devnull))

    def test_dossier_de_la_piece_a_la_reference_controlee(self):
        modele = FauxModele([
            {"tool_calls": [appel("lire_piece", nom="courrier.txt")]},
            {"tool_calls": [appel("search_case_law", query="Quastelle contre Orvanne")]},
            {"tool_calls": [appel("search_articles", number="1240", code="Code civil")]},
            {"tool_calls": [appel("get_article", id=ARTICLE["id"])]},
            {"content": "Article 1240 du code civil. Voir aussi l'article 9999 du code civil."},
        ])
        self.addCleanup(modele.fermer)
        sources = Sources()
        cas = {"id": "T", "espace": "dossier", "question": "Lis.", "articles_attendus": ["1240"]}
        with mock.patch.dict(os.environ, {"HTTP_PROXY": "http://192.0.2.1:9",
                                          "http_proxy": "http://192.0.2.1:9"}):
            resultat = banc.jouer(cas, self.config(modele.url), sources.fonctions)
        self.assertEqual(resultat["requetes_refusees"], 1)
        self.assertEqual(len(resultat["requetes_envoyees"]), 2)
        self.assertEqual(resultat["articles_attendus_manquants"], [])
        self.assertEqual(len(resultat["references_non_verifiees"]), 1)
        self.assertEqual([nom for nom, _ in sources.envois], ["search_articles", "get_article"])

    def test_boucle_bornee_avec_un_dernier_tour_sans_outils(self):
        sans_fin = {"tool_calls": [appel("lister_pieces")]}
        modele = FauxModele([sans_fin] * 9)
        self.addCleanup(modele.fermer)
        session = ouvrir_dossier(self.config(modele.url), charger_dossier(FICTIF),
                                 lambda _: True, {})
        session.journal.chemin = None
        rapport = session.demander("Lis.")
        self.assertIn("interrompue", rapport.texte)
        self.assertEqual(len(modele.recus), 9)
        self.assertNotIn("tools", modele.recus[-1])

    def test_recherche_bloque_avant_le_cloud(self):
        modele = FauxModele([])
        self.addCleanup(modele.fermer)
        session = ouvrir_recherche(self.config(modele.url), Sources().fonctions)
        with self.assertRaises(EnvoiBloque):
            session.demander("Que risque Zéphirine Quastelle ?")
        self.assertEqual(modele.recus, [])
        self.assertEqual(len(session.messages), 1)

    def test_les_deux_espaces_ne_partagent_rien(self):
        modele = FauxModele([{"content": "Vu."}, {"content": "Bien."}])
        self.addCleanup(modele.fermer)
        config = self.config(modele.url)
        with tempfile.TemporaryDirectory() as temporaire:
            copie = Path(temporaire) / "affaire"
            copie.mkdir()
            config = replace(config, racine_dossiers=copie.parent.resolve())
            (copie / "dossier.toml").write_text('termes_interdits=["Quastelle"]', encoding="utf-8")
            local = ouvrir_dossier(config, charger_dossier(copie), lambda _: True, {})
            local.demander("Élément confidentiel du dossier.")
            ouvrir_recherche(config, {}).demander("Question générale.")
        self.assertNotIn("confidentiel", json.dumps(modele.recus[-1], ensure_ascii=False))

    def test_aucune_redirection_suivie(self):
        modele = FauxModele(["redirection"])
        self.addCleanup(modele.fermer)
        client = Client(Modele(url=modele.url, nom="factice", local=True, delai=5))
        with self.assertRaises(ErreurModele):
            client.converser([], [])


if __name__ == "__main__":
    unittest.main()
