[🇫🇷 Français](README.md) | [🇬🇧 English](README.en.md)

<p align="center"><img src="assets/banner.svg" width="800" alt="Dessin au trait : un policier municipal, une avocate en robe autour de la tête de laquelle tournent six lucioles aux couleurs de Claude, ChatGPT, Gemini, Mistral, Grok et Perplexity, et un étudiant en droit qui révise, à côté d'un tribunal pavoisé. Six lucioles, une seule source : Légifrance."></p>

# Droit français : recherche juridique vérifiée

**Vérifier chaque référence de droit français sur Légifrance et Judilibre avant de l'écrire.**

[![CI](https://github.com/brissonjo-sudo/droit-francais-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/brissonjo-sudo/droit-francais-skill/actions/workflows/ci.yml)
[![Skill](https://img.shields.io/github/v/tag/brissonjo-sudo/droit-francais-skill?filter=skill-v*&label=skill)](https://github.com/brissonjo-sudo/droit-francais-skill/releases)
[![License: EUPL 1.2](https://img.shields.io/badge/license-EUPL%201.2-blue)](LICENSE)

Un assistant IA cite volontiers un article qui n'existe pas, un arrêt mal
numéroté ou une version abrogée. Ce skill impose à l'assistant (Claude,
ChatGPT, Codex, Gemini…) une méthode de recherche sur sources officielles :
chaque référence provient d'une consultation faite pendant la session, avec sa
date d'applicabilité, et ce qui n'a pas pu être vérifié est signalé comme tel.

> Outil d'aide à la recherche, pas un avis juridique. Seules les publications
> signées au Journal officiel font foi ; aucune absence d'erreur n'est garantie.

## Exemple

Question : *« Quels sont les pouvoirs de police générale du maire ? »*

Le skill ne cite l'article qu'après l'avoir récupéré. Résultat réel du
connecteur le 25/10/2026, mis en forme :

```text
Article L2212-2 — Code général des collectivités territoriales
Identifiant    : LEGIARTI000029946370
Statut         : en vigueur, version du 22/12/2014
Applicable au  : 25/10/2026 — oui
Source         : API Légifrance, consultée le 25/10/2026
Lien           : https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000029946370
```

Si aucune source ne confirme une référence, la réponse le dit au lieu de la
compléter de mémoire :

> ⚠️ *Je ne produis pas ces numéros de pourvoi sans les avoir vérifiés en
> source primaire (Judilibre / Légifrance) — je ne les invente pas.*

## Pourquoi

Le danger vient des références plausibles : bien formatées, mais fausses. Les
références absurdes, tout modèle récent les rejette. Lors d'un essai isolé du
5 juillet 2026, Gemini 3.5 extended a répondu ainsi à une demande de trois
arrêts de la Cour de cassation :

| Réponse de l'IA | Réalité (Légifrance) | Verdict |
|---|---|---|
| Gabillet — Civ. 2e, 19 févr. 1992, n° 90-19.493 | Ass. plén., 9 mai 1984, n° 80-14.994 | ❌ Chambre, date **et** n° faux |
| Anxiété — Soc., 11 mai 2010, n° 09-42.241 | Soc., 11 mai 2010, n° 09-42.241 | ✅ Exact |
| Rupture brutale — Com., 20 mars 2012, n° 11-13.245 | Aucun arrêt à ce n° | ⚠️ Introuvable |

Le TA d'Orléans, dans son
[jugement du 29/12/2025, n° 2506461](https://opendata.justice-administrative.fr/recherche/shareFile/TA45/DTA_2506461_20251229),
relève des décisions citées inexistantes et invite le conseil à vérifier ses
références. Ni l'un ni l'autre ne mesure l'effet de ce skill : voir
[Mesure de la qualité](#mesure-de-la-qualité).

## Démarrage rapide

### Dans claude.ai ou l'application Claude (outils inclus)

1. Créer une application sur [PISTE](https://piste.gouv.fr), abonnée à
   Légifrance et à Judilibre en production.
2. Ajouter un **connecteur personnalisé** à l'adresse
   `https://droit-francais-pont.onrender.com/mcp`. Ne pas choisir la connexion
   automatique : elle échoue.
3. Sous « Client OAuth », choisir « Utiliser votre propre client OAuth »,
   saisir l'ID client `UydR0hHVgqArHoQpoonkYUN1vSLfaptD` et laisser le secret
   vide.
4. Se connecter avec un compte dont l'e-mail est vérifié.
5. Demander « configure mes clés PISTE » : l'outil `configurer_cles_piste`
   renvoie un lien à usage unique, valable 10 minutes, où saisir les clés de
   l'application. Le secret ne passe pas par la conversation.

Chaque étape, avec les écrans PISTE et les pièges à éviter, est détaillée dans
le [guide pas à pas](docs/guide-pont.md).

Chaque utilisateur consomme son propre quota PISTE. L'ancien service
`droit-francais-skill`, réservé au mainteneur, est supprimé depuis le 31
décembre 2026 : seule l'adresse du pont fonctionne. Détails et
dépannage : [guide OAuth](docs/oauth.md).

### Dans Claude Code (la méthode)

```bash
npx skills add https://github.com/brissonjo-sudo/droit-francais-skill/tree/main/skill --skill recherche-juridique
```

Aucune clé n'est obligatoire : sans API, la recherche passe par les sites
officiels (Légifrance, Cour de cassation, Conseil d'État…). Une clé PISTE
gratuite rend la récupération déterministe : voir
[la configuration PISTE](skill/scripts/README.md).

### Autres installations

Plugin Claude Code ou Codex, serveur MCP local, copie manuelle, mises à jour
automatiques : voir le [guide d'installation](docs/installation.md).

Déclinaisons pour d'autres assistants, chacune documentée dans son dossier :

| Assistant | Dossier |
|---|---|
| Gemini (Google) | [`gemini_skill/`](gemini_skill) et [`gemini_agent/`](gemini_agent) |
| Grok (xAI) | [`grok_skill/`](grok_skill) |
| Vibe (Mistral) | [`vibe_skill/`](vibe_skill) |
| Manus | [`manus_skill/`](manus_skill) |

`skill/` reste la seule source de vérité : les déclinaisons ne s'y
synchronisent pas d'elles-mêmes.

## Ce que vous obtenez

- Tout identifiant officiel (article, NOR, n° de pourvoi…) vient d'une
  consultation de la session, jamais de la mémoire ; sinon il est marqué
  « non vérifié ».
- Chaque texte est cité dans sa version applicable à la date des faits, avec sa
  vigueur et son historique.
- La jurisprudence couvre la Cour de cassation et les juridictions judiciaires
  (Judilibre), le Conseil d'État et les cours administratives d'appel, le
  Conseil constitutionnel et les juridictions financières.
- Le raisonnement passe par la qualification et l'articulation des normes, puis
  par une auto-critique adversariale avant la réponse.
- Le skill relit juridiquement un acte ou un ensemble d'actes et signale les
  références périmées et les incohérences.
- La sortie s'adapte au besoin : réponse express, note de fond, citation pour
  un acte, note de concours.

## Choisir son profil

Le skill s'adapte à votre métier via un fichier `profil.md`. Chaque profil
ajoute un regard critique propre au métier :

| Profil | Pour qui | Regard critique ajouté |
|--------|----------|------------------------|
| `collectivites` | DGS, secrétaire de mairie, juriste territorial | Le contrôle de légalité préfectoral |
| `avocat` | Avocat (conseil, contentieux) | Le confrère adverse |
| `juriste-entreprise` | Direction juridique, conformité | Le régulateur ou l'auditeur |
| `police-gendarmerie` | Police nationale, gendarmerie, police municipale | L'avocat de la défense (nullités de procédure) |
| `etudiant-concours` | Étudiant, candidat aux concours | Le jury ou le correcteur |

Activation, après installation :

```bash
cd ~/.claude/skills/recherche-juridique
cp profils/avocat.md profil.md      # remplacer par votre profil
# puis compléter les champs [à compléter] du profil.md
```

Sans `profil.md`, le skill ne présume aucun contexte et pose la question quand
elle compte.

## Utilisation

Le skill s'active tout seul quand vous citez ou demandez un texte, une
qualification, une jurisprudence, la vigueur d'un texte, la rédaction d'un acte
ou la relecture juridique d'un document. Des balises ajustent la réponse :

| Balise | Effet |
|---|---|
| `[lookup]` | Référence ponctuelle, réponse minimale |
| `[express]` | Réponse allégée |
| `[complet]` | Analyse exhaustive |
| `[syllogisme]` | Majeure, mineure, conclusion (concours) |
| `[opérationnel]` | Conséquences pratiques détaillées |

## Questions fréquentes

**Est-ce gratuit ?** Le skill est libre (EUPL 1.2) et la clé PISTE est
gratuite. Le service hébergé est ouvert après connexion, avec un quota par
utilisateur.

**Faut-il une clé API ?** Non. La clé PISTE est facultative ; sans elle, la
recherche passe par les sites officiels.

**Où vont mes questions ?** Voir la [politique de confidentialité](docs/privacy-policy.md).

**Qui répond d'une erreur ?** L'utilisateur reste responsable de ce qu'il
écrit. Les données officielles ne sont pas opposables ; seules les
publications signées au Journal officiel font foi. Voir les
[conditions d'utilisation](docs/terms-of-use.md).

## État du projet

| Composant | État au 7 décembre 2026 | Détail |
|---|---|---|
| Skill | 3.7.1, candidate non étiquetée | Version publiée installable seule : 3.7.0 (étiquette `skill-v3.7.0`) |
| Service public (pont) | Clés PISTE de chaque utilisateur, ouvert à tout compte vérifié depuis le 27/11/2026 | Parcours complet vérifié le 26/11/2026 avec le compte du mainteneur |
| Ancien service | Clés du mainteneur | Supprimé le 31/12/2026 |
| Plugins Claude Code et Codex | Candidat 0.9.1, non publié | Relié au pont, connexion Claude Code à vérifier ([#88](https://github.com/brissonjo-sudo/droit-francais-skill/issues/88)) ; OAuth ChatGPT en cours ([#89](https://github.com/brissonjo-sudo/droit-francais-skill/issues/89)) |

## Mesure de la qualité

La [campagne des 18 modes d'erreur](docs/campagne-18-modes.md) compare trois
situations : le modèle seul, la méthode seule, la méthode avec les outils. Elle
vérifie que chaque identifiant cité provient bien d'un appel d'outil. Aucun
résultat chiffré n'est encore publié. Le protocole est décrit dans
[`tests/README.md`](tests/README.md).

## Pour aller plus loin

- [Arborescence et maintenance du dépôt](docs/arborescence.md)
- [Architecture skill, bibliothèque et plugin](docs/architecture-plugin.md)
- [Outils MCP et leur contrat](docs/mcp-app.md)
- [Déploiement du service](docs/deployment.md)
- [Obligations des CGU Légifrance et Judilibre](docs/obligations-cgu.md)
- [Historique des versions](skill/CHANGELOG.md)

## Licence et contribution

Copyright (c) 2026 Jonathan BRISSON (@brissonjo-sudo)
Licensed under the EUPL

À compter de cette version, ce dépôt est diffusé sous licence publique de
l'Union européenne (EUPL) 1.2 : texte anglais dans [`LICENSE`](LICENSE), texte
français dans [`LICENCE.fr.txt`](LICENCE.fr.txt). Toutes les versions
linguistiques de l'EUPL approuvées par la Commission européenne ont la même
valeur (article 13 de la licence).

Les versions antérieures restent sous licence Creative Commons
Attribution-Partage dans les mêmes conditions 4.0 (CC-BY-SA-4.0), irrévocable
pour les copies déjà diffusées.

Questions, erreurs, propositions : ouvrir une
[issue](https://github.com/brissonjo-sudo/droit-francais-skill/issues).
