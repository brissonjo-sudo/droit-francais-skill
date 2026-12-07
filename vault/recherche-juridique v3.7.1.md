---
tags: [skill/recherche-juridique, changelog, v3.7.1]
date: 2026-12-07
version: 3.7.1
---

# recherche-juridique v3.7.1

Préparée le 2026-12-07 (étiquette `skill-v3.7.1` à poser à la fusion). Voir [[index-recherche-juridique]].

## Type : précisions de méthode dans les références (CORRECTIF)

Principes P1–P7, neuf étapes, modules et 18 modes inchangés. `SKILL.md` ne
change que par son numéro de version.

## Apports

| Point | Exigence |
|-------|----------|
| Gabarits § 3 bis | Article codifié : `search_articles` (code et numéro), puis `get_article` par identifiant, puis contrôle de `applicable_at_as_of_date` |
| Date de référence | Date autre qu'aujourd'hui, y compris future : la passer aux deux outils ; `fetch` n'en prend pas |
| Checklist de vigueur, point 5 | Distinguer avertissement, applicabilité et début de version |
| Modes 4 et 12 | Numéro d'article venu d'une source secondaire contrôlé sur le texte primaire ; chapitre parcouru en entier avant de conclure qu'un mécanisme est introuvable |
| Pièce du Journal officiel | Texte pas encore accessible par les outils : « pièce fournie, non confirmée par l'outil », lecture descriptive, abstention sur le fond |
| Sortie d'un autre agent | Rapport de recherche automatisée : piste à relire par outil, jamais preuve |

## Limites

Aucune mesure modèle n'accompagne cette version. Les déclinaisons Gemini et
Manus, adaptations manuelles, ne reçoivent que le numéro de version.

## Fichiers modifiés

- `skill/SKILL.md` (version), `skill/CHANGELOG.md`, `skill/references/`
  (`gabarits-requetes.md`, `checklist-vigueur.md`, `modes-erreur.md`,
  `sources-autorisees.md`) et leurs copies Grok et Vibe.
- Déclinaisons Gemini et Manus (version 3.7.1).
- `README.md`, `README.en.md`, `docs/installation.md`.
- `vault/index-recherche-juridique.md`, `vault/recherche-juridique v3.7.0.md`.

## Fichiers créés

- `vault/recherche-juridique v3.7.1.md` (cette note).

## Liens (maillage Graphify)

- [[index-recherche-juridique]] — navigation principale
- [[recherche-juridique v3.7.0]] — version précédente
- [[procedure-compacte]] — étapes et critères de sortie
