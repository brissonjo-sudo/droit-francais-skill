# Check-list de validation du connecteur ChatGPT

Cette check-list ferme la validation de bout en bout. Elle est **manuelle par
nécessité** : le harnais automatisé
([`tests/test_oauth_end_to_end.py`](../tests/test_oauth_end_to_end.py)) prouve
que le serveur se comporte correctement — jeton valide, jetons refusés, quotas,
portées — mais il ne peut pas prouver qu'un utilisateur parvient à se connecter
**depuis ChatGPT**, ce qui est le critère de fin réel.

Les deux volets sont complémentaires : le harnais empêche la régression et
tourne en CI, cette check-list constate le résultat.

**Provenance des constats.** La colonne « Constaté » distingue trois origines,
parce qu'elles n'ont pas la même force :

* **[M]** — constat du mainteneur depuis une console (ChatGPT, Auth0, Render).
  Non rejouable par un tiers, non vérifiable depuis le dépôt.
* **[D]** — vérifiable depuis le dépôt ou par une commande, donc rejouable.
* **[P]** — mesuré contre le service en production, avec la date.

Une case vide signifie « pas encore constaté », jamais « supposé bon ».

**Cible actuelle : le pont. Rien n'y est constaté depuis ChatGPT** : aucun
client OAuth n'y est configuré pour lui
([#89](https://github.com/brissonjo-sudo/droit-francais-skill/issues/89)). Les
critères des sections 1 à 7 sont à constater. Ce qui avait été constaté sur
l'ancien service est rangé à la fin, et ne vaut pas preuve pour le pont.

## Sonder les outils sans navigateur

L'ancien service acceptait un jeton machine à machine. Il est supprimé depuis le
31 décembre 2026, et ce raccourci ne vaut pas pour le pont : les clés PISTE y
sont rangées par compte utilisateur, et une application machine à machine n'en a
pas. La sonde demande donc dans `MCP_ACCESS_TOKEN` le jeton d'un compte qui a
enregistré ses clés.

```bash
python tests/check_live_tools.py
```

Elle vérifie la découverte et les annotations, puis appelle réellement chaque
outil de lecture ; elle n'appelle pas les deux outils de compte. Elle contrôle
les lectures avec texte, identifiant et provenance officielle, la datation, le
parcours `search → fetch` et l'absence non inventée. Le jeton est lu dans
l'environnement, jamais affiché ni écrit. **Ne jamais le coller dans un fichier
du dépôt, ni dans une conversation.** Cette sonde consomme le quota PISTE du
compte.

---

## 0. Prérequis — état du serveur

À faire avant d'ouvrir ChatGPT. Ces trois commandes ne demandent aucun secret.

```bash
curl -s https://droit-francais-pont.onrender.com/health
```

Attendu : `{"status":"ok","version":"…","auth":"oauth"}`. Si `auth` vaut
`disabled`, s'arrêter — la suite n'a pas de sens.

```bash
python tests/check_oauth_metadata.py https://droit-francais-pont.onrender.com --discover
```

Attendu : trois lignes vertes. Cette sonde compare l'émetteur publié à celui du
document de découverte **caractère pour caractère** et vérifie le refus
anonyme. Un échec ici bloque tout : ChatGPT applique la même comparaison.

> Le défaut le plus fréquent est une barre oblique finale de différence.
> Voir [oauth.md](oauth.md), section « Écriture exacte de l'émetteur ».

---

## 1. Création du connecteur

| # | Étape | Attendu | Constaté |
|---|---|---|---|
| 1.1 | `chatgpt.com` → **Settings → Security and login** → activer **Developer mode**, puis bouton **+** | Le formulaire de création s'ouvre | |
| 1.2 | Sur `chatgpt.com/plugins`, bouton **+** : nom, description, sous **Connection** l'URL `https://droit-francais-pont.onrender.com/mcp`, puis le client OAuth prédéfini pour ChatGPT (à créer, #89) | La connexion se crée | |
| 1.3 | Valider | Les 15 outils apparaissent ; aucune erreur de métadonnée ni de PKCE | |

> Si ChatGPT réclame `code_challenge_methods_supported` avec `S256`, le
> formulaire a été ouvert avant que le serveur ne passe en mode OAuth : fermer
> et recréer le connecteur depuis le début. Voir la section « Dépannage » de
> [oauth.md](oauth.md).

## 2. Autorisation

| # | Étape | Attendu | Constaté |
|---|---|---|---|
| 2.1 | Lancer la connexion | Redirection vers l'écran Auth0 | |
| 2.2 | S'authentifier | Retour à ChatGPT sans erreur | |
| 2.3 | Vérifier l'état du connecteur | « Connecté » | |

## 3. Découverte des outils

| # | Étape | Attendu | Constaté |
|---|---|---|---|
| 3.1 | Lister les outils exposés | **13** outils de lecture ([catalogue](../mcp_server/catalog.py)) et **2** outils de compte : `configurer_cles_piste`, `oublier_cles_piste` | |
| 3.2 | Vérifier les annotations, sans appeler les outils de compte | Les 13 et `configurer_cles_piste` : lecture seule, non destructifs ; `oublier_cles_piste` : destructif | |

## 4. Appel Légifrance réel

> Automatisable par `check_live_tools.py` — voir « Sonder les outils » ci-dessus.

Demander par exemple : « Recherche l'article L. 2212-2 du Code général des
collectivités territoriales. »

| # | Point de contrôle | Attendu | Constaté |
|---|---|---|---|
| 4.1 | Un outil Légifrance est appelé | `search_articles` ou `get_article` | |
| 4.2 | La réponse cite un identifiant `LEGIARTI…` | Identifiant réel, non inventé | |
| 4.3 | Le statut juridique est présent | `VIGUEUR` ou autre état explicite | |
| 4.4 | La date de référence est explicite | `as_of_date` et `date_basis` présents | |
| 4.5 | Aucune clé fournisseur n'apparaît | Aucun `LEGIFRANCE_*`, `JUDILIBRE_*`, `PISTE_*` | |

## 5. Appel JUDILIBRE réel

> Automatisable par `check_live_tools.py` — voir « Sonder les outils » ci-dessus.

Demander par exemple : « Trouve une décision récente de la Cour de cassation
sur la responsabilité du fait des choses. »

| # | Point de contrôle | Attendu | Constaté |
|---|---|---|---|
| 5.1 | Un outil Judilibre est appelé | `search_case_law` ou `get_decision` | |
| 5.2 | La décision est identifiée | Juridiction, date, numéro | |
| 5.3 | L'URL pointe vers une source officielle | `courdecassation.fr` | |
| 5.4 | Aucune clé fournisseur n'apparaît | Aucun identifiant technique en clair | |
| 5.5 | Le retrait d'urgence est visible | `temporarily_suppressed_results` présent dans la réponse | |

## 6. Comportement en cas d'échec

| # | Étape | Attendu | Constaté |
|---|---|---|---|
| 6.1 | Demander un article inexistant (`L. 9999-1` d'un code réel) | Le modèle dit qu'il ne l'a pas trouvé | |
| 6.2 | Vérifier la formulation | Une erreur d'accès n'est **jamais** présentée comme une vérification réussie | |
| 6.3 | Vérifier le message d'erreur | Aucune valeur sensible, aucun détail technique exploitable | |

## 7. Quota

| # | Étape | Attendu | Constaté |
|---|---|---|---|
| 7.1 | Enchaîner plus de `MCP_USER_CALLS_PER_MINUTE` appels en une minute | Message explicite de quota individuel | |
| 7.2 | Attendre une minute puis réessayer | Le service redevient disponible | |

---

## Restitution

Reporter les constats dans la colonne « Constaté », puis les transmettre. Un
seul point rouge suffit à laisser la phase 5 ouverte : les phases suivantes
(conformité, dossier de soumission, publication) en dépendent.

Le résultat est consigné dans
[roadmap-chatgpt-plugin.md](roadmap-chatgpt-plugin.md).

---

## Historique : constats sur l'ancien service (supprimé le 31/12/2026)

Relevés avec six outils, avant la suppression du service `droit-francais-skill`.
Les numéros renvoient aux lignes ci-dessus, dont les attendus ont changé.

- **1.3** : **[M] 4/9/2026** — six outils découverts, connecteur `Droit français` (`asdk_app_6a9a056c3c0481918d793e372374ca36`)
- **2.1** : **[M] 4/9/2026** — via le client public `tpc_tTMV6uujD9aHwP8DoFfEMg`, DCR déjà refermée
- **2.2** : **[M] 4/9/2026** — journal Auth0 : *Success Login* puis *Success Exchange*
- **2.3** : **[M] 4/9/2026**
- **3.1** : **[M] 4/9/2026** dans ChatGPT ; **[P] 3/9/2026** les six découverts et chacun réellement appelé avec jeton M2M (E4)
- **3.2** : **[D]** `readOnlyHint=true`, `destructiveHint=false`, `openWorldHint=false` sur les six ; concordance code ↔ dossier de soumission contrôlée à chaque CI par `check_affirmations.py`
- **4.1** : **[M] 4/9/2026** — `get_article` déclenché depuis ChatGPT
- **4.2** : **[M] 4/9/2026** — `LEGIARTI000032041571`, article 1240 du code civil ; **[P]** identifiant revérifié par appel réel le 4/9/2026
- **4.3** : **[P] 4/9/2026** — `legal_status: VIGUEUR` rendu par l'outil
- **4.4** : **[P] 4/9/2026** — les deux champs présents ; une date passée fait en outre apparaître un `caveat` explicite distinguant la version applicable du droit en vigueur
- **4.5** : **[D]** aucun de ces noms n'est joignable depuis une réponse (audit du 4/9/2026, § 2.9 de [audit-securite.md](audit-securite.md)) ; **[P] 3/9/2026** la sonde contrôle aussi la non-réapparition du jeton dans les réponses
- **5.1** : **[P] 4/9/2026** — `search_case_law` réellement appelé ; **[P] 3/9/2026** les deux outils appelés avec jeton M2M (E4)
- **5.2** : **[P] 4/9/2026** — juridiction, date, numéro et ECLI rendus, décisions du 3/9/2026
- **5.3** : **[P] 4/9/2026** — `https://www.courdecassation.fr/decision/…`
- **5.4** : **[D]/[P]** même preuve qu'en 4.5
- **5.5** : **[P] 4/9/2026** — champ présent, valeur `0` : le compteur du retrait conservatoire (E10) est bien exposé au lecteur
