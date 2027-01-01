# Historique — recherche-juridique (vibe)

## 3.7.1-vibe.2 — 2026-12-30

Adaptation à Vibe 3.2.9 ; noyau 3.7.1 inchangé, aucune règle de droit ajoutée.
Essai réel du 30/12/2026 dans Vibe Desktop 1.14.0 (Windows) : skill chargé,
`search_articles` puis `get_article` appelés sur un article du code civil.
Un seul cas, pas une recette complète.

Modifié : le connecteur MCP Légifrance/Judilibre, s'il est exposé, passe avant
la recherche web, comme dans le noyau (P1, étape 2, adaptation Vibe). La 3.7.1-vibe
le déclarait inutilisable. README : réglage du connecteur dans `config.toml`
pour le terminal, connecteur du compte Mistral pour Desktop.

Références : les passages qui faisaient passer par `scripts/legifrance.py`
suivent le même ordre (connecteur, web officiel, abstention). Écarts au noyau
listés dans `tests/fixtures/vibe-adaptations.json`.

Ajouté, d'après l'essai réel : connecteur absent, refusé ou en échec, ni script
ni appel direct au serveur ; aucun jeton ni identifiant lu ou réutilisé. Sans
les outils, un agent Desktop avait repris par script la connexion enregistrée.
C'est une consigne, pas une isolation des identifiants ; non essayée en
situation.

Essai du 01/01/2027 sans connecteur (terminal 3.2.9) : Légifrance en erreur 403,
et l'article cité quand même d'après des résumés de recherche. Consigne durcie :
page illisible, abstention sur le texte, ni guillemets ni mémoire. Non rejouée.

Ajouté : règle P1 du noyau sur le document fourni par l'utilisateur, absente
jusque-là faute de place.

## 3.7.1-vibe — 2026-12-07

Port local du noyau 3.7.1 ; aucune recette réelle de la plateforme.
Historique du noyau : dépôt amont, skill/CHANGELOG.md.

Ajouté (références alignées mot pour mot sur le noyau) : séquence outillée
pour un article codifié et date de référence (`gabarits-requetes.md` § 3 bis,
`checklist-vigueur.md` point 5) ; contrôle d'un numéro d'article venu d'une
source secondaire et parcours complet d'un chapitre (`modes-erreur.md`,
modes 4 et 12) ; pièce du Journal officiel fournie et sortie d'un autre
agent (`sources-autorisees.md`). Non rejoué sur la plateforme.

## 3.7.0-vibe — 2026-11-26

Port local du noyau 3.7.0 ; aucune recette réelle de la plateforme.
Historique du noyau : dépôt amont, skill/CHANGELOG.md.

Ajouté : `gabarits-requetes.md` §4 bis aligné sur le noyau — tenter d'abord
`search_texts` (numéro ou NOR) avant le contournement manuel d'un décret non
codifié. Non rejoué sur la plateforme.

## 3.6.0-vibe — 2026-10-24

Port local du noyau 3.6.0 ; aucune recette réelle de la plateforme.
Historique du noyau : dépôt amont, skill/CHANGELOG.md.

Retiré le 2026-10-25 : le wrapper `tools/legifrance_vibe.py`, jamais branché,
qui fabriquait un identifiant de forme LEGIARTI et présumait la vigueur.

Ajouté le 2026-11-11 : déclencheur d'abstention 3 aligné sur le noyau —
ouvrir tout résultat d'une recherche sur le numéro exact avant de déclarer
une décision introuvable (noyau, PR 170). Non rejoué sur la plateforme.

Ajouté le 2026-11-11 : P1 aligné sur le noyau — n° de loi, d'ordonnance et
de décret comptés parmi les identifiants officiels (SKILL.md et références).
Non rejoué sur la plateforme.
