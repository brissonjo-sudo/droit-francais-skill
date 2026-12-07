# Historique — recherche-juridique (vibe)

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
