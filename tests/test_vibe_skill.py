"""Garde-fous de contenu pour la déclinaison Vibe du skill juridique."""
import json
from pathlib import Path
import re
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
VIBE = ROOT / "vibe_skill"
SKILL = VIBE / "SKILL.md"
REFERENCES = VIBE / "references"
CORE_AUDIT = ROOT / "skill" / "references" / "audit-documentaire.md"

NATIVE_TOOLS = {"web_search", "web_fetch"}


class VibeSkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.skill = SKILL.read_text(encoding="utf-8")
        cls.modules = (REFERENCES / "modules.md").read_text(encoding="utf-8")
        cls.audit = (REFERENCES / "audit-documentaire.md").read_text(encoding="utf-8")
        cls.modes = (REFERENCES / "modes-erreur.md").read_text(encoding="utf-8")
        cls.files = {
            path.relative_to(VIBE).as_posix(): path.read_text(encoding="utf-8")
            for path in VIBE.rglob("*.md")
        }

    def test_version_vibe(self):
        self.assertIn("version: 3.7.1-vibe.2\n", self.skill)
        self.assertIn("# Skill : recherche-juridique (v3.7.1-vibe.2)", self.skill)

    def test_connecteur_passe_avant_le_web(self):
        etape = re.search(r"(?ms)^### Étape 2 — .*?(?=^###)", self.skill)[0]
        self.assertLess(etape.index("connecteur MCP officiel"), etape.index("`web_search`"))
        self.assertIn("si les voies échouent, abstention", etape)
        self.assertNotIn("ne sont pas exécutables dans cette déclinaison", self.skill)

    def test_document_fourni_ne_vaut_pas_preuve(self):
        noyau = (ROOT / "skill/SKILL.md").read_text(encoding="utf-8")
        regle = re.search(r"(?m)^Document fourni .*$", noyau)[0]
        self.assertIn(regle, self.skill)

    def test_connecteur_absent_ne_se_contourne_pas(self):
        self.assertIn("Connecteur absent, refusé ou en échec : ni script ni appel "
                      "direct au serveur.", self.skill)
        self.assertIn("Jetons et identifiants : ni lus ni réutilisés.", self.skill)

    def test_page_illisible_impose_l_abstention(self):
        for regle in ("Page illisible (403, vide) : abstention sur le texte",
                      "ni guillemets ni mémoire",
                      "Des résumés concordants ne valent pas lecture"):
            self.assertIn(regle, self.skill)

    def test_reglage_du_connecteur_est_coherent_avec_le_plugin(self):
        readme = (VIBE / "README.md").read_text(encoding="utf-8")
        bloc = re.search(r"(?s)```toml\n(.*?)```", readme)[1]
        serveur = tomllib.loads(bloc)["mcp_servers"][0]
        plugin = json.loads((ROOT / ".mcp.json").read_text(encoding="utf-8"))
        attendu = next(iter(plugin["mcpServers"].values()))
        self.assertEqual(serveur["url"], attendu["url"])
        self.assertEqual(serveur["auth"]["client_id"], attendu["oauth"]["clientId"])
        self.assertEqual(serveur["auth"]["redirect_port"], attendu["oauth"]["callbackPort"])

    def test_doc_audit_3_5_0_controls_are_present(self):
        for name, text in (("SKILL.md", self.skill), ("modules.md", self.modules),
                           ("audit-documentaire.md", self.audit)):
            for fragment in ("exécution forcée d'office", "amende forfaitaire",
                             "classe de contravention"):
                with self.subTest(file=name, fragment=fragment):
                    self.assertIn(fragment.lower(), text.lower())

    def test_audit_protocol_matches_core_except_header(self):
        core = CORE_AUDIT.read_text(encoding="utf-8").splitlines()
        vibe = self.audit.splitlines()
        self.assertEqual(len(core), len(vibe))
        differences = [i for i, (a, b) in enumerate(zip(core, vibe)) if a != b]
        self.assertEqual(differences, [2], "Seule la ligne de renvoi d'en-tête peut différer du noyau")

    def test_eighteen_error_modes_are_listed_and_referenced(self):
        rows = re.findall(r"(?m)^(\d+)\. \*\*", self.modes)
        self.assertEqual([int(n) for n in rows], list(range(1, 19)))
        self.assertIn("references/modes-erreur.md", self.skill)

    def test_references_are_linked_from_skill(self):
        for name in ("modules.md", "sources-autorisees.md", "audit-documentaire.md",
                     "modes-erreur.md"):
            with self.subTest(reference=name):
                self.assertIn(f"references/{name}", self.skill)

    def test_no_undefined_markers(self):
        for path, text in self.files.items():
            with self.subTest(path=path):
                self.assertNotRegex(text, r"(?m)^→ Bloque modes(?! [0-9])")
                self.assertNotIn("npx skills update", text)

    def test_modules_title_is_unversioned(self):
        self.assertEqual(self.modules.splitlines()[0], "# Modules activables — détail")

    def test_abstention_and_applicability_are_present(self):
        self.assertIn("applicable_at_as_of_date", self.skill)
        self.assertIn("`verified: true` atteste seulement la réponse officielle", self.skill)

    def test_only_known_native_tools_are_named(self):
        named = set(re.findall(r"`(web_\w+|open_\w+|browser_\w+)`", self.skill))
        self.assertTrue(named, "Aucun outil natif nommé dans SKILL.md")
        self.assertLessEqual(named, NATIVE_TOOLS)


    def test_references_ne_renvoient_pas_au_script(self):
        for path in REFERENCES.glob("*.md"):
            with self.subTest(reference=path.name):
                self.assertNotIn("legifrance.py", path.read_text(encoding="utf-8"))
        echelle = (REFERENCES / "procedure-detaillee.md").read_text(encoding="utf-8")
        echelle = echelle[echelle.index("#### Échelle de récupération"):]
        ordre = [echelle.index(m) for m in ("connecteur MCP", "**Voie de repli web**", "**Abstention**")]
        self.assertEqual(ordre, sorted(ordre))

    def test_readme_reste_lisible_hors_du_depot(self):
        self.assertNotIn("](../", self.files["README.md"])

    def test_all_legal_references_match_core_except_listed_adaptations(self):
        adaptations = json.loads((ROOT / "tests/fixtures/vibe-adaptations.json").read_text(encoding="utf-8"))
        names = {p.name for p in (ROOT / "skill/references").glob("*.md")} - {"maintenance.md"}
        self.assertEqual({p.name for p in REFERENCES.glob("*.md")}, names)
        for name in names:
            with self.subTest(reference=name):
                core = (ROOT / "skill/references" / name).read_text(encoding="utf-8")
                for ecart in adaptations:
                    if ecart["fichier"] == name:
                        self.assertEqual(core.count(ecart["noyau"]), 1, ecart["noyau"])
                        core = core.replace(ecart["noyau"], ecart["vibe"])
                core = core.splitlines()
                port = (REFERENCES / name).read_text(encoding="utf-8").splitlines()
                if name in {"audit-documentaire.md", "modules.md"}:
                    core[2] = port[2]
                self.assertEqual(port, core)

    def test_core_is_short_and_all_routes_resolve(self):
        self.assertLessEqual(len(self.skill.splitlines()), 400)
        self.assertLessEqual(len(self.skill), 21000)
        for name in ("procedure-detaillee.md", "techniques-raisonnement.md", "modes-et-profils.md",
                     "gabarits-sortie.md", "gabarits-requetes.md", "format-citation.md", "checklist-vigueur.md"):
            self.assertIn(f"references/{name}", self.skill)
        for link in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", self.skill):
            if "://" not in link:
                self.assertTrue((SKILL.parent / link).resolve().exists(), link)

    def test_nine_steps_and_seven_principles_are_preserved(self):
        for step in ("0", "0 bis", "1", "2", "3", "4", "5", "6", "7"):
            self.assertRegex(self.skill, rf"(?m)^### Étape {step} — ")
        for principle in range(1, 8):
            self.assertIn(f"### P{principle} — ", self.skill)
        self.assertIn("question obligatoire et fond suspendu", self.skill)
        self.assertIn("jamais gabarit C", self.skill)

    def test_temporal_history_and_internal_citation_rules(self):
        details = (REFERENCES / "procedure-detaillee.md").read_text(encoding="utf-8")
        for state in ("get_article_history", "VIGUEUR_DIFF", "ABROGE_DIFF", "_MORT_NE", "modifications_available"):
            self.assertIn(state, details)
        templates = (REFERENCES / "gabarits-sortie.md").read_text(encoding="utf-8")
        self.assertIn("skill et la section", templates)
        self.assertIn("jamais par un lien Markdown", templates)
        self.assertIn("sans lien Markdown ni chemin relatif/absolu", self.skill)

    def test_no_updater_is_promised_and_support_is_verbatim(self):
        self.assertIn("Aucun updater livré", self.skill)
        self.assertFalse((SKILL.parent / "scripts/update_skill.py").exists())
        self.assertFalse((REFERENCES / "maintenance.md").exists())
        self.assertEqual((SKILL.parent / "scripts/legifrance.py").read_bytes(),
                         (ROOT / "skill/scripts/legifrance.py").read_bytes())
        for path in (ROOT / "skill/profils").glob("*.md"):
            self.assertEqual((SKILL.parent / "profils" / path.name).read_bytes(), path.read_bytes())

    def test_source_dates_are_inherited_without_new_legal_validation(self):
        core = (ROOT / "skill/SKILL.md").read_text(encoding="utf-8")
        for key in ("date_derniere_revue_methodologique", "date_derniere_verification_sources"):
            self.assertEqual(re.search(rf"{key}: (.+)", self.skill)[1], re.search(rf"{key}: (.+)", core)[1])

    def test_platform_independent_core_rules_are_verbatim(self):
        core = (ROOT / "skill/SKILL.md").read_text(encoding="utf-8")
        headings = [f"### P{n} — " for n in range(2, 8)]
        headings += [f"### Étape {n} — " for n in ("0", "0 bis", "1", "3", "4", "5", "6", "7")]
        for heading in headings:
            with self.subTest(section=heading):
                pattern = rf"(?ms)^{re.escape(heading)}.*?(?=^##|\Z)"
                self.assertEqual(re.search(pattern, self.skill)[0], re.search(pattern, core)[0])

    def test_vibe_mechanism_and_wrapper_limits_are_preserved(self):
        self.assertIn("user-invocable: false", self.skill)
        for tool in ("web_search", "web_fetch", "read_file", "ask_user_question"):
            self.assertIn(f"  - {tool}\n", self.skill)
        # Le wrapper retiré fabriquait un LEGIARTI et présumait la vigueur.
        self.assertFalse((SKILL.parent / "tools").exists())
        self.assertNotIn("legifrance_vibe", self.skill)
        self.assertIn("Aucun module d'intégration n'est livré", self.skill)
        readme = (SKILL.parent / "README.md").read_text(encoding="utf-8")
        for folder in (".vibe/skills/", ".agents/skills/", "~/.vibe/skills/"):
            self.assertIn(folder, readme)


if __name__ == "__main__":
    unittest.main()
