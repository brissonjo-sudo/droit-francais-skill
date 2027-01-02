# Authentification OAuth 2.1 du serveur MCP public

État vérifié le 30 août 2026, révisé le 16 septembre 2026.

> **31 décembre 2026 : l'ancien service `droit-francais-skill` est supprimé.**
> Les adresses ci-dessous sont celles du pont. Les constats datés d'avant cette
> date portent sur l'ancien service et ne valent pas preuve pour le pont.

## Pourquoi une authentification

Les clés PISTE (Légifrance, Judilibre) sont conservées côté serveur et ne sont
jamais renvoyées au client. Ce point est conforme aux CGU. Le risque résiduel
est ailleurs : sans authentification, toute personne connaissant l'URL publique
consomme les API officielles **sous l'application PISTE du titulaire des clés**,
sans quota individuel ni imputabilité.

Les CGU PISTE réservent la clé à l'application enregistrée et laissent son
titulaire responsable de l'usage et des quotas ; les CGU Judilibre interdisent
en outre le profilage des magistrats et des greffiers. Une passerelle publique
anonyme rend ces obligations invérifiables.

L'authentification déplace donc l'usage vers un sujet identifié : quota par
utilisateur, journal imputable, révocation possible.

## Architecture retenue

| Liaison | Mécanisme |
|---|---|
| ChatGPT → serveur MCP | OAuth 2.1, jeton porteur signé |
| Serveur MCP → serveur d'autorisation | Vérification locale du JWKS public |
| Serveur MCP → PISTE | Clés du titulaire, variables d'environnement |
| Utilisateur final → clés PISTE | Aucun accès, jamais |

Le serveur MCP est un **Resource Server** : il ne délivre aucun jeton,
n'héberge aucun mot de passe et ne stocke aucun compte. Il publie ses
métadonnées (RFC 9728) et vérifie chaque jeton contre les clés publiques de
l'émetteur. Aucun état d'authentification n'est conservé en mémoire, ce qui
rend le service insensible aux redémarrages d'instance.

## Exigences imposées au serveur d'autorisation

ChatGPT découvre l'émetteur seul à partir des métadonnées du serveur MCP.
L'émetteur choisi doit offrir :

1. les métadonnées `/.well-known/oauth-authorization-server` (RFC 8414) ;
2. le flux `authorization_code` avec PKCE (S256) ;
3. l'indicateur de ressource `resource` (RFC 8707), ou à défaut une audience
   fixe configurable ;
4. des jetons d'accès signés en RS256, exposés via un JWKS public ;
5. soit l'enregistrement dynamique de client (RFC 7591), soit un client
   prédéfini — OpenAI accepte les deux, ainsi que les documents de métadonnées
   de client (CIMD).

Auth0, Stytch, Clerk, WorkOS et Descope remplissent ces cinq conditions.
Les algorithmes symétriques (`HS*`) sont refusés par le serveur : aucun secret
n'est partagé avec l'émetteur.

## Émetteur retenu : Auth0, locataire en région EU

Le serveur d'autorisation ne conserve qu'une identité de compte. Aucune
requête juridique, aucun texte et aucune clé PISTE ne transitent par lui.
Le locataire est néanmoins créé en **région EU** (`<locataire>.eu.auth0.com`),
cohérent avec un outil destiné à des collectivités françaises.

### 1. API (ressource protégée)

| Champ | Valeur |
|---|---|
| Name | `Droit français MCP` |
| Identifier | `https://droit-francais-pont.onrender.com/mcp` |
| Signing Algorithm | `RS256` |
| Allow Offline Access | activé (jetons de rafraîchissement) |

L'identifiant doit être **exactement** l'URL du transport MCP : c'est la
valeur que le serveur exige dans la revendication `aud`.

### 2. Portée, RBAC et autorisation de l'application

Dans l'onglet **Permissions** de l'API, `legal:read` (« Consultation des
sources juridiques officielles ») peut rester défini, mais sa présence ne
signifie pas que le client le demande ni que le serveur doit l'exiger. La
production conserve `MCP_OAUTH_REQUIRED_SCOPES=-` tant que les appels ChatGPT
arrivent sans cette portée ; voir l'incident n° 4 de
[exploitation.md](exploitation.md), qui porte l'arbitrage complet et à jour.

**Laisser le RBAC désactivé.** Activé, Auth0 ne place dans le jeton que les
permissions assignées à chaque utilisateur par un rôle ; sur une application
ouverte au public, aucun utilisateur n'a de rôle, le jeton arrive sans
`legal:read` et le serveur répond `403` à tout le monde. Sans RBAC, Auth0
accorde la portée demandée dès lors qu'elle est définie sur l'API.

La politique générale d'accès de l'API reste **Per-app authorization**. Deux
voies d'autorisation coexistent selon le type de client :

* **client prédéfini** : dans **Application Access**, ouvrir sa ligne, cliquer
  **Grant Access** et n'accorder que les permissions effectivement exigées par
  le serveur (`legal:read` si son contrôle est réactivé) ;
* **client tiers** — c'est le cas ici, `tpc_tTMV6uujD9aHwP8DoFfEMg` : il ne
  peut pas être autorisé à l'avance par son identifiant, et cela reste vrai
  après la fermeture de la DCR, car c'est son statut de client *tiers*, non
  son mode de création, qui l'exclut de **Application Access**. Dans
  **Default Permissions for third-party applications**,
  régler **User-delegated Access** sur **Authorized**, cliquer **None** pour
  conserver une liste vide, et laisser **Client Access** sur **Unauthorized**.
  Le grant résultant doit porter `scope: []`, `allow_all_scopes: false`,
  `subject_type: user` et `default_for: third_party_clients`.

Ce grant tiers vide autorise l'audience, pas une permission métier. Il reste
indispensable au client tiers même lorsque `MCP_OAUTH_REQUIRED_SCOPES=-`, et
la fermeture de la DCR n'y change rien : passer **User-delegated Access** à
**Unauthorized** supprime le grant et rend les outils ChatGPT inaccessibles.
Un grant individuel pour la même audience prime sur ce défaut tiers.

C'est aussi ce grant vide qui explique pourquoi le jeton reçu de ChatGPT ne
porte pas `legal:read` : la liste de permissions par défaut étant vide,
Auth0 n'a aucune permission métier à déléguer. Exiger la portée côté serveur
reviendrait donc à répondre `403` à tout le monde.

### 3. Réglages avancés du locataire

Dans **Settings → Advanced**, activer :

* **Resource Parameter Compatibility Profile** — Auth0 accepte alors le
  paramètre `resource` (RFC 8707) que les clients MCP envoient, et s'en sert
  pour fixer l'audience du jeton ;
* **Include Issuer in Authorization Responses** — ajoute `iss` à la réponse
  d'autorisation et ferme la classe d'attaques par confusion d'émetteur.

Renseigner en complément **Default Audience** (Tenant Settings → API
Authorization Settings) avec le même identifiant d'API. Sans audience, Auth0
délivre un jeton opaque destiné à `/userinfo`, que le serveur refuse : c'est
la panne la plus fréquente de cette intégration. Lorsque `resource` et
`audience` sont tous deux présents, Auth0 retient `audience` — les deux
valeurs étant identiques ici, le résultat est stable.

### 4. Client OAuth

> **⚠️ Correction du 16 septembre 2026 — la DCR fermée bloque toute nouvelle
> installation.** La voie ci-dessous affirmait qu'une fois le client obtenu,
> la connexion fonctionne DCR fermée. C'est vrai pour **la seule connexion qui
> a produit ce client**, et faux pour toute autre. Un client MCP obtient son
> client OAuth **à chaque nouvelle installation** : ChatGPT exécute la DCR
> « once per MCP server connection », et Claude essaie dans l'ordre des
> identifiants détenus par Anthropic, puis CIMD, puis la DCR. Le locataire
> n'annonçant pas CIMD et la DCR étant fermée, **un nouvel utilisateur, un
> second compte ou le relecteur OpenAI ne peut pas se connecter**, alors même
> que le document de découverte Auth0 continue d'annoncer
> `registration_endpoint`.
>
> Constaté le 16 septembre 2026 sur l'installation du plugin Claude depuis
> claude.ai, puis corrigé par un **client prédéfini** : voir « Client
> prédéfini pour Claude » plus bas. C'est désormais la voie à suivre, la DCR
> restant fermée.

**Voie du 4 septembre 2026 — enregistrement dynamique bref, puis client
durable.** Elle combine les deux approches : on laisse ChatGPT s'enregistrer
lui-même, ce qui garantit une URI de redirection exacte sans recopie manuelle,
puis on referme la porte derrière lui. **Elle ne vaut que pour la connexion
qui s'enregistre ce jour-là** — voir l'avertissement ci-dessus.

1. **Ouvrir** la DCR dans **Settings → Advanced → OIDC Dynamic Application
   Registration**.
2. **Laisser ChatGPT s'enregistrer** : créer ou actualiser la connexion côté
   ChatGPT, aller jusqu'à l'écran de consentement et le valider.
3. **Refermer la DCR immédiatement**, dans le même passage sur le tableau de
   bord. C'est l'étape que l'on oublie, et c'est la seule qui compte pour la
   sécurité : tant que la DCR reste ouverte, n'importe qui peut créer un
   client sur le locataire.
4. **Relever l'identifiant du client obtenu** dans *Applications*, et le
   consigner. Ici : `tpc_tTMV6uujD9aHwP8DoFfEMg`.

Le client ainsi créé est **public** : `token_endpoint_auth_method: none`. Il
n'a **pas de secret client**, et il ne faut donc ni en chercher un, ni en
saisir un dans le formulaire OpenAI. Sa sécurité repose entièrement sur PKCE
(S256) et sur l'exactitude de l'URI de redirection. Il survit à la fermeture
de la DCR **pour la connexion ChatGPT qui l'a créé** ; une nouvelle
installation, elle, tente un nouvel enregistrement et échoue.

Deux conséquences pratiques :

* la **connexion Google doit être promue au niveau du domaine**, sans quoi une
  application tierce ne peut pas authentifier l'utilisateur et l'autorisation
  échoue avant même l'échange du code ;
* si un jour l'URI de redirection d'OpenAI change, il faudra soit la corriger
  à la main sur ce client, soit rouvrir brièvement la DCR pour un nouvel
  enregistrement — et la refermer aussitôt.

Un client antérieur, `dRsmaHYVujnQft3RtXOynPj7qeK3rAWg`, a été **supprimé** le
4 septembre 2026 (journal Auth0 *Delete a client*). Il n'est pas réutilisable :
aucune procédure ni aucun réglage ne doit y renvoyer.

#### Client prédéfini pour Claude (claude.ai) — voie en service

**Mis en service le 16 septembre 2026**, connexion réussie depuis claude.ai. Un
client unique, créé une fois dans le tableau de bord, sert à toutes les
installations : la DCR peut rester fermée. Claude le prend en charge
officiellement — un identifiant saisi dans les réglages avancés du connecteur
passe avant CIMD et la DCR.

1. **Créer l'application** dans Auth0 → *Applications → Create Application*.
   Préférer un client **public**, sans secret — type *Native*, ou méthode
   d'authentification du point de jeton « None ». Claude traite l'identifiant
   comme un client public quand le secret est laissé vide ; une *Regular Web
   Application* exigerait au contraire un secret, et l'échange du code
   échouerait sans lui.
2. **Allowed Callback URLs** : `https://claude.ai/api/mcp/auth_callback`,
   **à l'identique**. Toute différence produit « Callback URL mismatch ».
3. **Grant Types** (*Advanced Settings*) : *Authorization Code* et *Refresh
   Token*. Claude demande `scope=offline_access` afin de renouveler la
   connexion sans reconnexion ; activer aussi *Allow Offline Access* sur l'API,
   faute de quoi la connexion tombera à l'expiration du jeton.
4. **Accès à l'API** : *Applications → APIs → Droit français MCP → Application
   Access*, autoriser cette application. Un client créé dans le tableau de
   bord est un client *first-party* ; sous la politique « Per-app
   authorization », il n'obtient rien sans cet accès explicite. **C'est le
   réglage manqué le 16 septembre** : Claude affichait seulement
   « L'autorisation a échoué » avec une référence `ofid_…`.
5. **Connexions** : vérifier que la connexion utilisée (Google, base de
   données) est activée pour cette application dans son onglet *Connections*.
6. **Côté Claude** : ajouter le connecteur, choisir « Utiliser votre propre
   client OAuth » sous « Client OAuth » et saisir l'identifiant du client
   (libellés de l'aide Claude lue le 30/11/2026 ; auparavant, « OAuth Client
   ID » dans les *Advanced settings*). Laisser le secret vide pour un client
   public. Choisir « S'enregistrer automatiquement » échoue :
   la DCR est fermée, et Claude affiche « Impossible de s'enregistrer auprès
   du service de connexion ». Il faut supprimer le connecteur et le recréer
   avec l'identifiant.

Client en service : `UydR0hHVgqArHoQpoonkYUN1vSLfaptD`, de type **Native**
(méthode d'authentification *None*) depuis le 25/11/2026. Il était auparavant
*Machine to Machine* avec secret, ce qui faisait échouer l'échange du code
(`Unauthorized`) pour tout connecteur sans secret. Un connecteur créé avant
cette date avec le secret est à recréer sans secret. Un identifiant de
client **n'est pas un secret** : il circule en clair dans l'adresse
d'autorisation que voit tout navigateur. Un éventuel secret client, lui, ne
doit jamais apparaître ni dans ce dépôt, ni dans une issue.

Ordre des pannes rencontrées, chacune tranchée par *Monitoring → Logs* :
« Callback URL mismatch » (étape 2), puis « L'autorisation a échoué »
(étape 4), puis connexion réussie.

**Claude Code** utilise le même mécanisme par une autre entrée : l'objet
`"oauth": {"clientId": …, "callbackPort": …}` dans la déclaration du serveur,
et une adresse de retour `http://localhost:PORT/callback` à ajouter aux
*Allowed Callback URLs*. État au 01/12/2026 :

- **Plugin de ce dépôt (0.9.1)** : son `.mcp.json` vise désormais le pont, avec
  le même client tiers public et le même port que le plugin
  collectivite-territoriale (ligne suivante). La 0.9.0 visait le service
  historique sans identifiant : une installation Claude Code échouait avec
  « Incompatible auth server: does not support dynamic client registration ».
- **Plugin collectivite-territoriale (1.5.4)** : il vise le pont avec le client
  tiers public `tpc_gCoyj4qPSuyrg1ZZWDyp4D` et `callbackPort` 44956. La
  connexion par Codex au pont a réussi le 27/11/2026.
- **Adresse de retour de Claude Code** : le 01/12/2026, une requête
  `/authorize` sans connexion, avec ce client, la ressource du pont et
  `http://localhost:44956/callback`, renvoie vers la page de connexion (302).
  Une adresse témoin non enregistrée est refusée (403). La connexion complète
  et un appel réel depuis Claude Code restent **à vérifier** ; [#88](https://github.com/brissonjo-sudo/droit-francais-skill/issues/88)
  reste ouverte jusque-là.
- **Piège Codex** : Codex construit un chemin de rappel propre à chaque serveur
  (`http://127.0.0.1:44956/callback/<suffixe>`). Chaque chemin doit figurer
  dans les *Allowed Callback URLs* du client ; `/callback` seul est refusé.
- **Vibe (Mistral), lu dans le code de la version 3.2.9** : retour sur
  `http://127.0.0.1:44956/callback`, sans suffixe, avec `redirect_port = 44956`.
  Adresse ajoutée aux *Allowed Callback URLs* ; connexion réussie depuis le
  terminal le 30/12/2026.
- **Vibe Desktop (Mistral)** : les sessions locales ne voient pas les serveurs de
  `config.toml` (version 1.14.0). Connecteur personnalisé du compte Mistral avec
  le même client, sans secret, retour sur
  `https://callback.mistral.ai/v1/integrations_auth/oauth2_callback` ; appel
  réussi le 30/12/2026.

**ChatGPT** accepte aussi un client prédéfini — la documentation OpenAI cite
« CIMD, DCR, or a predefined OAuth client » —, ainsi que CIMD, qu'elle
préfère. **Aucun des deux n'est configuré** : à régler avant la soumission,
sans quoi le relecteur OpenAI ne pourra pas se connecter. Suivi :
[#89](https://github.com/brissonjo-sudo/droit-francais-skill/issues/89).

ChatGPT lit `/.well-known/openid-configuration` et demande les portées qui y
sont annoncées. Si l'autorisation échoue en `OAUTH_SCOPES_MISMATCH`, ajouter
une *Post-Login Action* accordant explicitement les portées OIDC demandées
(`openid`, `profile`, `email`, `offline_access`).

**Cette phrase ne dit pas tout, et il faut le savoir.** Le document de
l'émetteur n'est que la **troisième** source qu'un client MCP consulte pour
choisir ses portées : viennent d'abord l'en-tête `WWW-Authenticate`, puis
`scopes_supported` des métadonnées de ressource protégée que ce serveur publie
lui-même (`mcp/client/auth/utils.py:109-119`). Pour les portées OIDC
standard, le raccourci ci-dessus reste opérant. Pour une portée d'API
personnalisée comme `legal:read`, il est trompeur : voir
[exploitation.md](exploitation.md), incident n° 4.

### 5. Valeurs à relever

* Émetteur : recopier le champ `issuer` du document de découverte **tel quel**.
  Auth0 y écrit une barre oblique finale : `https://<locataire>.eu.auth0.com/`.
  Voir « Écriture exacte de l'émetteur » ci-dessous — c'est le point qui a
  bloqué la première tentative de connexion.
* JWKS : `https://<locataire>.eu.auth0.com/.well-known/jwks.json`

Le champ **Allowed Callback URLs** de l'application est un composant à
étiquettes : la valeur doit être validée par la touche Entrée pour que le
bouton d'enregistrement apparaisse.

Auth0 écrit la revendication `iss` avec une barre oblique finale, absente des
écrans de configuration. Aucune tolérance n'est appliquée nulle part : la
revendication `iss` du jeton est comparée **caractère pour caractère** à
`MCP_OAUTH_ISSUER`, au même titre que la métadonnée publiée. C'est donc
l'écriture du document de découverte — barre finale comprise — qu'il faut
recopier dans la configuration, faute de quoi tout jeton est refusé en `401`.
Voir « Écriture exacte de l'émetteur » ci-dessous.

## Configuration côté serveur

Variables à définir sur l'hébergeur :

```bash
MCP_AUTH_MODE=oauth
MCP_PUBLIC_URL=https://droit-francais-pont.onrender.com
# Recopier à l'identique le champ « issuer » du document de découverte,
# barre oblique finale comprise si l'émetteur en écrit une (cas d'Auth0).
MCP_OAUTH_ISSUER=https://<votre-emetteur>/
# Facultatif — valeurs déduites si absentes :
# MCP_OAUTH_AUDIENCE=https://droit-francais-pont.onrender.com/mcp
# MCP_OAUTH_JWKS_URL=https://<votre-emetteur>/.well-known/jwks.json
# MCP_OAUTH_REQUIRED_SCOPES=legal:read
MCP_USER_CALLS_PER_MINUTE=20
```

### Écriture exacte de l'émetteur

`MCP_OAUTH_ISSUER` est publié **verbatim** dans les métadonnées RFC 9728, sans
aucune normalisation. C'est délibéré : OpenAI rapproche par comparaison
textuelle stricte l'`issuer` annoncé par le serveur d'autorisation et celui que
publie le serveur MCP. Une barre oblique finale ajoutée ou retirée suffit à
faire échouer la création du connecteur, alors même que les deux chaînes
désignent le même émetteur.

La règle est donc : **recopier le champ `issuer` du document de découverte, tel
quel**. Auth0 y écrit une barre finale ; d'autres émetteurs n'en écrivent pas.
Le serveur ne devine ni n'ajoute rien.

La barre finale ne pose plus de problème de concaténation : les URL dérivées
(JWKS, découverte) sont construites sur une forme tronquée interne, jamais sur
la forme canonique.

Contrôle avant déploiement, sans lancer le service :

```bash
python mcp_server/server.py --check-config
```

Contrôle de l'écriture de l'émetteur, avec un appel réseau à l'émetteur —
échoue avec un code non nul si la chaîne configurée diffère de celle publiée :

```bash
python mcp_server/server.py --check-issuer
```

Ce contrôle n'est jamais joué au démarrage : le service ne doit pas dépendre de
la disponibilité de l'émetteur pour démarrer.

En production, `MCP_AUTH_MODE=disabled` fait échouer le démarrage.

## Comptes à clés PISTE personnelles (service `droit-francais-pont`)

Mode `MCP_PISTE_CREDENTIALS=account` ([ADR 0002](adr/0002-comptes-cles-piste.md)).
Chaque utilisateur se connecte par OAuth et le serveur utilise **ses** clés
PISTE, chiffrées dans son `app_metadata` Auth0. Étapes dans le tableau de bord
Auth0 :

1. **APIs → Create API** :
   - identifiant `https://droit-francais-pont.onrender.com/mcp` ;
   - signature RS256 ;
   - permission `legal:read` ;
   - *Allow Offline Access* activé.
2. **Applications → client Claude prédéfini** (et le client ChatGPT s'il sert) :
   autoriser cette nouvelle API, comme au § 4 pour l'API historique. Le client
   tiers de Claude Code et de Codex (`tpc_gCoyj4qPSuyrg1ZZWDyp4D`) passe, lui,
   par *Default Permissions for third-party applications* → *User-delegated
   Access* = *Authorized*, avec une liste de permissions vide.
3. **Actions → post-login « Accès réservé au mainteneur »**, filtrée par API
   via `event.resource_server.identifier`. Comportement en vigueur depuis le
   27/11/2026 (décision d'ouvrir le pont à tout compte vérifié) :
   - un e-mail vérifié est exigé partout ;
   - l'API historique reste réservée au mainteneur ;
   - l'API du pont accepte **tout compte dont l'e-mail est vérifié**, sauf les
     adresses du secret d'Action `BLOQUES_PONT` (liste de blocage). Cette
     liste remplace la liste blanche `CONTACTS_PONT`, abandonnée ;
   - toute autre API est refusée par défaut.

   Les inscriptions (connexion base de données) sont ouvertes. À déployer après
   la création de l'API.
4. **Applications → Create Application → Machine to Machine** :
   - autoriser *Auth0 Management API* avec les seules portées `read:users` et
     `update:users_app_metadata` ;
   - relever le *Client ID* et le *Client Secret*.
5. **Clé de chiffrement**, à générer une fois et à conserver dans un
   gestionnaire de mots de passe, car sa perte rend les clés stockées
   illisibles :
   `python -c "import base64,secrets;print(base64.b64encode(secrets.token_bytes(32)).decode())"`
6. **Render, service `droit-francais-pont`**, seulement **après** le déploiement
   du code qui connaît le mode `account` (sinon le service refuse de démarrer).
   Variables à poser :
   - `MCP_PISTE_CREDENTIALS=account` ;
   - `MCP_AUTH_MODE=oauth` ;
   - `MCP_PUBLIC_URL=https://droit-francais-pont.onrender.com` ;
   - `MCP_OAUTH_ISSUER`, identique au service historique ;
   - `MCP_OAUTH_REQUIRED_SCOPES`, identique au service historique ;
   - `MCP_CREDENTIALS_KEY`, `AUTH0_MGMT_CLIENT_ID` et `AUTH0_MGMT_CLIENT_SECRET`.

**Audience (à vérifier au premier essai).** Le profil de compatibilité
`resource` (§ 3) devrait fixer l'`aud` du jeton à l'identifiant de la nouvelle
API. Si le pont répond `401` avec `auth_rejected reason=InvalidAudienceError`,
c'est que le client envoie aussi une `audience`. Il faut alors comparer avec
le service historique avant toute autre modification. **Ne pas** se replier
sur l'identifiant de l'API historique (`MCP_OAUTH_AUDIENCE`) : l'Action de
l'étape 3 traiterait alors les connexions au pont comme des connexions au
service historique, et refuserait les contacts.

Le lien de saisie porte un jeton signé, valable 10 minutes et à usage unique,
dans sa requête. Quiconque lit les journaux de requêtes pendant ces 10 minutes
pourrait l'utiliser avant l'utilisateur. Le risque est limité à l'accès aux
journaux Render.

## Vérification après déploiement

```bash
# 1. Métadonnées de ressource protégée
curl -s https://droit-francais-pont.onrender.com/.well-known/oauth-protected-resource/mcp

# 2. Refus attendu sans jeton : 401 + en-tête WWW-Authenticate
curl -si -X POST https://droit-francais-pont.onrender.com/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}' | head -n 8

# 3. Métadonnées du serveur d'autorisation
curl -s https://<votre-emetteur>/.well-known/oauth-authorization-server
```

Les **trois** valeurs suivantes doivent être identiques, caractère pour
caractère. C'est le contrôle qui conditionne l'acceptation du connecteur :

```bash
curl -s https://<votre-emetteur>/.well-known/openid-configuration | grep -o '"issuer":"[^"]*"'
curl -s https://droit-francais-pont.onrender.com/.well-known/oauth-protected-resource | grep -o '"authorization_servers":\["[^"]*"'
curl -s https://droit-francais-pont.onrender.com/.well-known/oauth-protected-resource/mcp | grep -o '"authorization_servers":\["[^"]*"'
```

La route suffixée par `/mcp` est celle vers laquelle pointe le
`WWW-Authenticate` du `401`, donc celle que ChatGPT lit réellement. La route
racine n'est qu'un alias de compatibilité.

Ces trois contrôles sont automatisés — l'émetteur attendu est alors lu dans le
document de découverte, et le refus anonyme est vérifié dans la foulée :

```bash
python tests/check_oauth_metadata.py https://droit-francais-pont.onrender.com --discover
```

La réponse attendue en 2 comporte
`www-authenticate: Bearer error="invalid_token", …, resource_metadata="…"`.
C'est cet en-tête qui déclenche la découverte automatique par ChatGPT.

## Contrôles appliqués à chaque jeton

* signature vérifiée contre le JWKS de l'émetteur (RS256 uniquement) ;
* `iss` strictement égal à l'émetteur canonique configuré ;
* `aud` contenant l'audience configurée — un jeton émis pour une autre API est
  refusé, ce qui bloque la réutilisation d'un jeton dérobé ailleurs ;
* `exp` et `nbf` contrôlés, avec 30 secondes de tolérance d'horloge ;
* portées requises vérifiées avant l'exécution de l'outil — **contrôle
  configurable, désactivé en production** : `MCP_OAUTH_REQUIRED_SCOPES=-` y
  supprime l'exigence de portée, sans jamais rendre le jeton facultatif. Motif
  et conditions de réactivation : [`conformite.md`](conformite.md) § 5 ;
* quota glissant par sujet authentifié, distinct du quota global d'instance.

Un jeton invalide — signature, `iss`, `aud` ou expiration — renvoie `401` sans
détail exploitable. Un jeton valide auquel manque une portée exigée renvoie
`403`. Le motif technique est journalisé sous forme de nom de classe d'erreur,
jamais avec le jeton.

Le journal métier (`droit_francais.mcp`) reste en `INFO` même lorsque l'image
tourne en `WARNING` : c'est la seule trace permettant de rattacher un appel
d'outil à un utilisateur, donc de tenir l'engagement d'imputabilité pris
envers PISTE. Chaque ligne porte l'outil, l'issue, la durée, une empreinte
tronquée du sujet et les **portées reçues** — jamais le jeton ni l'identifiant
brut du compte.

```
tool_call tool=search principal=a1b2c3d4e5f6 scopes=legal:read outcome=success duration_ms=412
```

Le champ `scopes=` n'est pas décoratif : c'est lui qui dira si le contrôle de
portée peut être réactivé sans casser le connecteur. Une portée n'est pas une
donnée personnelle ; la journaliser ne coûte rien à la vie privée.

## Dépannage

**« OAuth authorization server metadata must advertise PKCE support with
code_challenge_methods_supported containing S256 »** — le formulaire de
création du connecteur a été ouvert *avant* que le serveur ne passe en mode
OAuth. ChatGPT découvre les endpoints à l'ouverture du formulaire ; une
découverte faite contre un serveur encore anonyme reste vide et n'est pas
rejouée. Fermer le formulaire et recréer le connecteur depuis le début : les
endpoints se pré-remplissent alors seuls. Vérifier au préalable, à la main,
que l'émetteur annonce bien `S256` :

```bash
curl -s https://<emetteur>/.well-known/oauth-authorization-server | grep -o 'code_challenge_methods_supported[^]]*]'
```

**Connecteur refusé alors que l'authentification fonctionne, ou émetteur jugé
non concordant** — les deux chaînes diffèrent d'une barre oblique finale.
Comparer les trois valeurs de la section « Vérification après déploiement », ou
lancer `--check-issuer`. Historiquement, la consigne inverse figurait ici : ne
pas écrire la barre finale, parce qu'elle produisait une double barre dans
l'URL de découverte. Ce défaut de concaténation est corrigé — la forme
canonique et la forme servant de préfixe sont désormais distinctes — et c'est
bien la **recopie exacte** qui est attendue.

**Jeton opaque refusé par le serveur** — `Default Audience` n'est pas
renseignée côté locataire ; Auth0 délivre alors un jeton destiné à
`/userinfo` au lieu d'un JWT pour l'API.

**`403` alors que l'authentification réussit** — le jeton est valide mais ne
porte pas `legal:read`. Les journaux du serveur le montrent sans ambiguïté :
un `401` suivi d'une lecture des métadonnées, puis un `403`, sans aucune ligne
`auth_rejected` — signature, émetteur, audience et expiration sont donc bons.

Trois causes possibles, dans cet ordre de fréquence :

1. le client n'a jamais demandé la portée. Un émetteur n'annonce dans
   `scopes_supported` que ses portées OIDC ; une portée d'API personnalisée
   n'y figure pas, et certains clients ne demandent que ce qui y est annoncé.
   Aucun réglage côté émetteur n'y change quoi que ce soit ;
2. le RBAC est activé sans rôle assigné à l'utilisateur ;
3. l'application n'est pas autorisée sur l'API (onglet **Application Access**),
   ou la valeur *Default Permissions for third-party applications* est restée
   à « Unauthorized ».

Pour le cas 1, poser `MCP_OAUTH_REQUIRED_SCOPES=-`. Le transport exige alors
un jeton valide sans exiger de portée particulière. L'imputabilité est
préservée : elle repose sur le sujet du jeton, pas sur la portée. Le serveur
journalise `auth_scope_gate disabled` au démarrage pour que ce choix reste
visible en exploitation.

## Limites connues

* Le quota par utilisateur est local à une instance. Avec plusieurs réplicas,
  il faut une limitation partagée au niveau de la plateforme.
* La révocation dépend de l'émetteur : le serveur ne consulte pas d'endpoint
  d'introspection et respecte donc la durée de vie du jeton.
* Le contrôle des usages interdits par les CGU Judilibre (profilage des
  magistrats et des greffiers) reste à implémenter dans les outils de
  jurisprudence ; l'authentification le rend imputable, pas impossible.
