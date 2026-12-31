# Déploiement public du serveur MCP

## État de cette étape

**Candidat local v0.9.1 — non déployé** : la 0.9.1 relie le plugin au pont
(01/12/2026), sans autre changement du serveur. La préparation de l'extension à
douze outils est décrite dans [livraison-0.9.0.md](livraison-0.9.0.md). Les observations
datées ci-dessous concernent le service antérieur à six outils et ne valident
pas les nouvelles consultations. Ne pas exécuter le déploiement sans accord.

Le serveur public est le pont, à l'adresse
`https://droit-francais-pont.onrender.com/mcp`. L'ancien service
`droit-francais-skill`, sur lequel portent les observations ci-après, a été
supprimé le 31 décembre 2026. Le 30 août 2026, la sonde de
santé, la découverte des six outils MCP et un appel réel vers chacune des API
Légifrance et Judilibre ont réussi. Le skill historique et le serveur local
déclaré dans `.mcp.json` restent inchangés dans leur mode d'installation.

```text
ChatGPT / Codex
      │ HTTPS — Streamable HTTP
      ▼
    /mcp
      │ outils en lecture seule
      ▼
Serveur MCP non-root
      │ limite concurrence + débit par instance
      ▼
API PISTE Légifrance et Judilibre
```

Les identifiants PISTE sont des secrets **du serveur**. Ils ne sont ni des
paramètres d'outil, ni copiés dans l'image Docker, ni renvoyés à OpenAI ou aux
utilisateurs.

## Construire et vérifier l'image

```bash
docker build -t droit-francais-mcp .
```

Pour un test local du conteneur, fournir les secrets au démarrage depuis un
gestionnaire de secrets ou un fichier local ignoré par Git :

```bash
docker run --rm -p 8000:8000 --env-file .env.production droit-francais-mcp
```

Le conteneur démarre en utilisateur non privilégié, écoute sur le port indiqué
par `PORT` et expose :

- `POST /mcp` : transport MCP Streamable HTTP ;
- `GET /health` : sonde minimale (`status` et version, sans secret) ;
- `GET /.well-known/openai-apps-challenge` : vérification de domaine OpenAI,
  inactive tant que `OPENAI_APPS_CHALLENGE` n'est pas défini ;
- `GET /.well-known/oauth-protected-resource/mcp` : métadonnées de ressource
  protégée (RFC 9728), publiées dès que `MCP_AUTH_MODE=oauth`. La même charge
  utile est servie sur `/.well-known/oauth-protected-resource` pour les clients
  qui interrogent la racine.

Le TLS doit être terminé par la plateforme d'hébergement ou un reverse proxy :
la connexion soumise à ChatGPT doit être une URL publique `https://…/mcp`.

## Variables d'environnement

### Obligatoires en production

| Variable | Rôle |
|---|---|
| `MCP_ENV=production` | Active les contrôles de démarrage stricts |
| `LEGIFRANCE_CLIENT_ID` | Identifiant OAuth PISTE Légifrance |
| `LEGIFRANCE_CLIENT_SECRET` | Secret OAuth PISTE Légifrance |
| `JUDILIBRE_KEY_ID` | Clé Judilibre (`PISTE_KEY_ID` reste accepté comme alias) |
| `LEGIFRANCE_ENV=prod` | Interdit le sandbox sur le service public |
| `JUDILIBRE_ENV=prod` | Interdit le sandbox sur le service public |
| `MCP_AUTH_MODE=oauth` | Exige un jeton OAuth 2.1 valide sur `/mcp` |
| `MCP_PUBLIC_URL` | URL publique du service, sans `/mcp` (https obligatoire) |
| `MCP_OAUTH_ISSUER` | Émetteur, recopié **à l'identique** depuis le champ `issuer` du document de découverte, barre oblique finale comprise (https obligatoire) — voir [oauth.md](oauth.md) |

Le démarrage échoue si `MCP_ENV=production` et `MCP_AUTH_MODE=disabled` :
une passerelle MCP publique anonyme consommerait les quotas Légifrance et
Judilibre sous la seule responsabilité du titulaire des clés PISTE. La
procédure de configuration de l'émetteur figure dans [`oauth.md`](oauth.md).

### Clés PISTE des appelants : modes `caller` et `account`

| Variable | Défaut | Effet |
|---|---|---|
| `MCP_PISTE_CREDENTIALS` | `server` | `server` : clés PISTE de l'exploitant ci-dessus. `caller` : pont, chaque appel porte les identifiants de l'appelant dans les en-têtes `X-Piste-Client-Id` et `X-Piste-Client-Secret`. `account` : l'utilisateur se connecte par OAuth et le serveur utilise les clés PISTE enregistrées dans **son** compte |
| `MCP_CREDENTIALS_KEY` | — | Mode `account` : clé AES-256 (32 octets en base64) qui chiffre les clés PISTE stockées. La perdre rend toutes les clés stockées illisibles |
| `AUTH0_MGMT_CLIENT_ID` / `AUTH0_MGMT_CLIENT_SECRET` | — | Mode `account` : application M2M Auth0 autorisée sur l'API Management (`read:users`, `update:users_app_metadata`) |
| `AUTH0_MGMT_DOMAIN` | hôte de `MCP_OAUTH_ISSUER` | Mode `account` : domaine canonique du tenant, si l'émetteur est un domaine personnalisé |

En modes `caller` et `account`, la production refuse de démarrer si une clé
PISTE d'exploitant est présente (`LEGIFRANCE_CLIENT_ID`,
`LEGIFRANCE_CLIENT_SECRET`, `JUDILIBRE_KEY_ID`, `PISTE_KEY_ID`). Le mode
`account` exige en plus `MCP_AUTH_MODE=oauth` et les trois variables
ci-dessus. Les deux modes exigent le SDK MCP 2.x et le transport
`streamable-http`. Décisions : [ADR 0001](adr/0001-pont-identifiants-appelant.md),
[ADR 0002](adr/0002-comptes-cles-piste.md).

**Service Render `droit-francais-pont`** (plan free, Francfort, branche `main`,
auto-déploiement), cible : mode `account`. Procédure Auth0 :
[oauth.md](oauth.md) § « Comptes à clés PISTE personnelles ». Côté
utilisateur, sur n'importe quel client, smartphone compris (détail écran par
écran : [guide pas à pas](guide-pont.md)) :

1. ajouter un **connecteur personnalisé** `https://droit-francais-pont.onrender.com/mcp`,
   choisir « Utiliser votre propre client OAuth » sous « Client OAuth »,
   saisir l'ID client `UydR0hHVgqArHoQpoonkYUN1vSLfaptD`, laisser le secret vide, puis se connecter avec un
   compte dont l'e-mail est vérifié. La connexion automatique échoue, car
   l'enregistrement dynamique (DCR) est fermé. Depuis le 27/11/2026, tout
   compte vérifié est admis, sauf ceux de la liste de blocage
   ([oauth.md](oauth.md) § « Comptes à clés PISTE personnelles ») ;
2. demander « configure mes clés PISTE » : l'outil `configurer_cles_piste`
   renvoie un lien valable 10 minutes, à usage unique ;
3. ouvrir le lien et saisir l'identifiant et le secret de son application
   PISTE. Ils sont vérifiés auprès de PISTE, puis chiffrés dans le compte.
   `oublier_cles_piste` les supprime.

### Facultatives — authentification

| Variable | Défaut | Effet |
|---|---|---|
| `MCP_OAUTH_AUDIENCE` | `MCP_PUBLIC_URL` + `/mcp` | Audience exigée dans le jeton (RFC 8707) |
| `MCP_OAUTH_JWKS_URL` | `MCP_OAUTH_ISSUER` sans barre finale + `/.well-known/jwks.json` | Clés publiques de vérification |
| `MCP_OAUTH_REQUIRED_SCOPES` | `legal:read` | Portées exigées, séparées par des virgules ou des espaces. Seules les valeurs `-`, `none` et `aucune` désactivent le contrôle de portée, sans jamais désactiver l'authentification. **Vider la variable ou la supprimer ne la désactive pas** : le repli est la valeur par défaut `legal:read`, et le service répondra `403` à tout jeton qui ne la porte pas. Le comportement est volontairement fermant (`mcp_server/runtime.py:73-89`) |
| `MCP_JUDILIBRE_SUPPRESSED_IDS` | vide | Identifiants Judilibre retirés temporairement, séparés par des virgules (24 caractères hexadécimaux chacun, casse indifférente). Une entrée malformée refuse le démarrage ; le nombre d'identifiants chargés est journalisé, jamais leur valeur. Voir `incident-response.md` |

Le conteneur définit déjà `MCP_ENV=production`, `MCP_HOST=0.0.0.0` et
`PORT=8000`. La commande suivante permet de contrôler la configuration sans
lancer le service :

```bash
python mcp_server/server.py --check-config
```

### Garde-fous réglables

| Variable | Défaut | Effet |
|---|---:|---|
| `MCP_MAX_CONCURRENT_REQUESTS` | `8` | Budget commun : nombre maximal d'appels d'outils simultanés par instance (en pont sans OAuth, s'y ajoutent les places de `MCP_NEW_CALLERS_PER_MINUTE`) |
| `MCP_TOOL_CALLS_PER_MINUTE` | `120` | Budget glissant d'appels d'outils par instance |
| `MCP_USER_CALLS_PER_MINUTE` | `20` | Budget glissant d'appels d'outils par utilisateur authentifié |
| `MCP_NEW_CALLERS_PER_MINUTE` | `30` | Mode pont sans OAuth : budget glissant, par instance, des paires PISTE que PISTE n'a pas encore validées ; ce budget a ses propres places simultanées (le quart de `MCP_MAX_CONCURRENT_REQUESTS`, au moins 1), donc la capacité totale en pont sans OAuth est la somme des deux budgets |
| `MCP_QUEUE_TIMEOUT_SECONDS` | `2` | Attente maximale avant une erreur de surcharge explicite |
| `MCP_MAX_REQUEST_BODY_BYTES` | `1048576` | Taille maximale d'une requête HTTP MCP |
| `MCP_LOG_LEVEL` | `INFO` local, `WARNING` dans l'image | Niveau des journaux applicatifs et du SDK MCP |
| `OPENAI_APPS_CHALLENGE` | absent | Jeton temporaire de vérification du domaine |

La limite est locale à chaque instance et est remise à zéro au redémarrage.
Tant qu'aucun limiteur global atomique n'est déployé, conserver **un seul
réplica**. Avec plusieurs réplicas, ajouter une limite globale au niveau de la
plateforme afin de rester dans les quotas PISTE.
Le budget porte sur les appels d'outils ; une opération peut effectuer plusieurs
requêtes techniques (authentification puis lecture). Régler donc cette valeur de
façon conservatrice selon les quotas réellement accordés à l'application PISTE.

## Confidentialité et exploitation

Le journal métier ajouté par l'application ne contient que le nom technique de
l'opération, son résultat (`success`, `upstream_error` ou `throttled`), sa
durée et une empreinte tronquée du sujet authentifié. Une ligne
`upstream_error` porte en plus un identifiant de corrélation (`ref=`), rendu
au client dans le message d'erreur, et le détail technique de l'erreur amont
(hôte, URL, fragment de réponse), secrets masqués — ce détail ne quitte jamais
le journal. Cette empreinte est une
donnée personnelle pseudonymisée, et non anonyme. Le jeton, sa charge utile
et l'identifiant brut du compte ne sont jamais journalisés. Il ne journalise ni les arguments, ni les textes juridiques, ni les
résultats, ni les clés. L'image utilise `WARNING` par défaut afin de supprimer
les journaux informatifs du SDK MCP et du serveur HTTP. Si `INFO` est réactivé
pour diagnostiquer un incident, ces composants peuvent journaliser une adresse
réseau, un chemin HTTP et un identifiant de session MCP éphémère. Les journaux
d'accès de l'hébergeur peuvent contenir les mêmes métadonnées : leur durée de
conservation doit être réglée et décrite dans la politique de confidentialité.

Les réponses Judilibre peuvent contenir des données personnelles présentes
dans des décisions publiques. Le service doit conserver les mécanismes de
pseudonymisation et les restrictions de réutilisation de la source ; il ne doit
pas servir au profilage des magistrats ou des greffiers.

Le service est déjà exposé au réseau public, avec OAuth obligatoire. Avant sa
publication dans l'annuaire OpenAI, finaliser la [checklist de confidentialité](privacy-checklist.md),
dérouler le [plan d'audit sécurité](audit-securite.md) et le
[registre des obligations CGU](obligations-cgu.md), puis vérifier les quotas et
conditions attachés aux abonnements PISTE utilisés. La correction des findings
critiques et élevés de l'audit conditionne la publication dans l'annuaire.
La [politique de confidentialité](privacy-policy.md), les
[conditions d'utilisation](terms-of-use.md) et le
[guide de soumission ChatGPT](chatgpt-submission.md) décrivent l'état public.

## Passage en mode développeur ChatGPT

1. Utiliser l'origine HTTPS stable
   `https://droit-francais-pont.onrender.com`. Le changement ultérieur de
   l'origine (`scheme`, hôte ou port) peut imposer une nouvelle soumission.
2. Vérifier le pont sans jeton, puis avec le jeton d'un compte qui a
   enregistré ses clés PISTE, placé dans `MCP_ACCESS_TOKEN` :

   ```bash
   python tests/check_oauth_metadata.py https://droit-francais-pont.onrender.com --discover
   python tests/check_live_tools.py
   ```

   `tests/check_mcp_http.py` n'envoie aucun jeton et n'attend que les outils de
   lecture : il ne vaut que pour un serveur local sans authentification, pas
   pour le pont.
3. Dans ChatGPT, activer le mode développeur et créer une application MCP avec
   l'URL complète `https://droit-francais-pont.onrender.com/mcp`. Le pont demande
   d'abord un client OAuth pour ChatGPT, pas encore configuré
   ([#89](https://github.com/brissonjo-sudo/droit-francais-skill/issues/89)).
4. Vérifier les outils. Le pont ajoute aux outils de lecture deux outils de
   compte, dont `oublier_cles_piste`, destructif : ne pas l'appeler pour un
   essai. Les outils de lecture doivent annoncer : `readOnlyHint: true`,
   `destructiveHint: false` et `openWorldHint: false` : ils ne modifient
   aucun état publiquement visible d'internet, même s'ils consultent des API
   externes et consomment leurs quotas.
5. Exécuter les jeux d'évaluation positifs et négatifs, puis conserver les
   résultats de cette version.
6. Lors de la soumission, placer le jeton fourni par OpenAI dans
   `OPENAI_APPS_CHALLENGE`, vérifier le domaine, puis retirer la variable après
   validation.

Ne pas ajouter `.app.json` avec un faux identifiant. Ce fichier ne sera ajouté
qu'après création de la connexion réelle à laquelle le plugin local doit se
rattacher.

## Matériel encore requis pour la publication

- identité développeur ou entreprise vérifiée et droit `Apps Management: Write` ;
- alignement du moyen de contact privé avec l'identité publiée ;
- validation finale et téléversement du logo `assets/logo.png` ;
- vérification du domaine dans le portail OpenAI ;
- surveillance de l'instance : plan gratuit conservé le 1er septembre 2026.
  Le maintien hors veille **ne repose pas** sur `surveillance.yml` — cette voie
  a été essayée puis réfutée par la mesure, GitHub n'exécutant les workflows
  planifiés qu'en « meilleur effort ». `surveillance.yml` ne fait que
  *constater* l'état ; c'est un **ping externe toutes les cinq minutes** qui
  maintient l'instance éveillée, en service depuis le 3 septembre 2026 entre
  14:24 et 18:32 UTC. Voir [exploitation.md](exploitation.md) et
  [pieces-humaines.md](pieces-humaines.md) § 11 ;
- **quota d'heures d'instance Render** : une instance maintenue éveillée en
  permanence consomme des heures en continu, là où une instance endormie les
  économise. Le plan gratuit borne ce total par mois et le partage entre les
  services gratuits du compte. À vérifier au tableau de bord avant publication :
  une suspension en fin de mois serait plus visible qu'un réveil.

Les descriptions, les politiques publiques, l'URL MCP et les cinq cas de test
positifs et trois négatifs sont préparés dans
[`chatgpt-app-submission.json`](../chatgpt-app-submission.json).

Références : [connexion et test du plugin][connect], [soumission][submission],
[exigences de revue MCP][review] et [sécurité et confidentialité][security].

[connect]: https://developers.openai.com/plugins/deploy/connect-chatgpt
[submission]: https://developers.openai.com/plugins/deploy/submission
[review]: https://developers.openai.com/plugins/deploy/app-review
[security]: https://developers.openai.com/plugins/guides/security-privacy
