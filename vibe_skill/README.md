# Recherche juridique — Vibe

Version **3.7.1-vibe.2**, base méthodologique **3.7.1**.

Le noyau court reprend les sept principes, neuf étapes (0, 0 bis, 1 à 7),
dix-huit modes d'erreur, six modules et quatre techniques du noyau.
Les onze références juridiques reprennent le noyau, hors renvois d'en-tête et
passages sur les voies de récupération : connecteur, sinon web, sans script.
Ces écarts sont listés et contrôlés par les tests du dépôt. Les profils sont également repris.
La règle de citation interne utilise le nom du skill et la section, sans
lien ni chemin ; seuls les liens de chargement restent relatifs.

## Installation et lecture des références

Vibe découvre le dossier `recherche-juridique/` dans `.vibe/skills/`,
`.agents/skills/` (projet approuvé) ou `~/.vibe/skills/` (utilisateur).
Depuis le dépôt, copier le paquet complet et le renommer comme son champ name :

```bash
mkdir -p .vibe/skills
cp -r vibe_skill .vibe/skills/recherche-juridique
```

`read_file` permet les lectures conditionnelles du noyau et des références.
`user-invocable: false` est conservé : activation par le modèle, sans commande
utilisateur. Le dossier voisin `skill/` n'est plus requis à l'installation.
Lancer `/reload` pour prendre en compte le skill sans redémarrer.
Le validateur générique quick_validate.py rejette ce champ propre à Vibe.
Ce contrôle reste en échec ; son validateur n'est pas modifié. Le schéma
officiel Vibe accepte ce champ, ce qui ne vaut pas recette de la plateforme.
Aucun wrapper n'est livré.

## Brancher Légifrance et Judilibre (facultatif)

Sans connecteur, le skill utilise la recherche web. Avec le connecteur, il lit
les textes et décisions dans les API officielles. Prérequis : un compte et ses
propres clés PISTE, voir le [guide du pont](https://github.com/brissonjo-sudo/droit-francais-skill/blob/main/docs/guide-pont.md).

Le réglage dépend de l'outil : l'application Vibe Desktop passe par un
connecteur du compte Mistral, le terminal par `config.toml`.

### Vibe Desktop : connecteur du compte

Essai du 30/12/2026 (Desktop 1.14.0, Windows) : une session locale ne voit pas
les serveurs de `config.toml`, même après une connexion réussie dans le
terminal. Elle voit les connecteurs du compte.

Trois rôles distincts :

- **Exploitant du pont, une seule fois** : dans Auth0, ajouter aux *Allowed
  Callback URLs* du client public du pont
  `https://callback.mistral.ai/v1/integrations_auth/oauth2_callback`.
  Un utilisateur du skill n'a pas accès à ce réglage et n'a rien à y faire.
- **Administrateur du compte Mistral** : sur chat.mistral.ai, *Context →
  Connectors → Add connector → Custom MCP Connector*. Saisir le nom
  `droit-francais`, l'adresse `https://droit-francais-pont.onrender.com/mcp`,
  l'authentification OAuth 2.1 et le Client ID
  `tpc_gCoyj4qPSuyrg1ZZWDyp4D`. Laisser le Client Secret vide.
- **Chaque utilisateur** : se connecter au pont avec sa propre identité, puis
  utiliser ses propres clés PISTE (voir le guide du pont). Ne jamais partager
  une identité ni des clés. Ouvrir ensuite une nouvelle session locale.

Seul un compte individuel, à la fois exploitant, administrateur et
utilisateur, a été essayé. Un déploiement à plusieurs utilisateurs n'est pas
vérifié : connexion d'une identité neuve, renouvellement de la connexion et
séparation des identifiants restent à contrôler avant diffusion.

### Terminal : `config.toml`

**Déconseillé avec de vrais identifiants** tant qu'une protection préventive
n'est pas vérifiée (voir « Identifiants : pas d'isolation »). Le connecteur du
compte reste lui aussi à qualifier sur ce point.

Dans `~/.vibe/config.toml` :

```toml
[[mcp_servers]]
name = "droit-francais"
transport = "streamable-http"
url = "https://droit-francais-pont.onrender.com/mcp"
prompt = "Légifrance et Judilibre : articles de code, lois, décrets, jurisprudence"

[mcp_servers.auth]
type = "oauth"
client_id = "tpc_gCoyj4qPSuyrg1ZZWDyp4D"
redirect_port = 44956
```

Puis saisir `/mcp login droit-francais` dans Vibe. `vibe mcp add` ne suffit pas :
cette commande ne propose pas de `client_id`, exigé par le pont.

Vibe attend le retour sur `http://127.0.0.1:44956/callback`. Cette adresse doit
figurer dans les *Allowed Callback URLs* du client (voir
[oauth.md](https://github.com/brissonjo-sudo/droit-francais-skill/blob/main/docs/oauth.md)).
Le `client_id` est public ; ne jamais écrire de secret dans ce fichier.

### Ce qui est vérifié au 01/01/2027

- Desktop, essai rapporté par l'utilisateur : skill 3.7.1-vibe.2 chargé, puis
  `search_articles` et `get_article` appelés avec le connecteur du compte, sur
  l'article 1240 du code civil (`LEGIARTI000032041571`, en vigueur depuis le
  1er octobre 2016). Texte cité comparé à une lecture séparée par
  `get_article` : identique. Empreinte de la copie installée non relevée.
- Terminal 3.2.9 : connexion OAuth réussie ; appel des outils par le modèle non
  essayé.
- Repli web, terminal 3.2.9 sous Windows, le 01/01/2027, outils limités au
  skill, à la lecture et au web : **échec**. `web_fetch` a reçu une erreur 403 de
  Légifrance sur trois adresses, et l'agent a quand même cité l'article entre
  guillemets d'après des résumés de recherche, avec une confiance « modérée à
  élevée », puis ajouté de mémoire un rapprochement avec l'ancien article 1382.
  Il a signalé n'avoir pas lu la page officielle. La consigne sur la page
  illisible a été durcie après cet essai ; elle n'a pas été rejouée.
- À vérifier : rejouer le repli web, Vibe sur le web, autres systèmes.

Une autre session, ouverte avant l'ajout du connecteur, ne voyait pas les
outils : l'agent a alors repris par script la connexion enregistrée par le
terminal. Ces appels ne comptent pas comme une réussite du connecteur. Le skill
l'interdit désormais, mais une consigne n'isole pas les identifiants, et elle
n'a pas été essayée en situation. **Avant diffusion** : vérifier, sans
identifiants réels, qu'un agent ne peut pas les lire, puis l'abstention et la
voie web. Sur Desktop, le connecteur du compte suffit : supprimer la connexion
du terminal sur le même poste (`/mcp logout droit-francais`) réduit ce risque,
si la déconnexion est effective. Elle efface la copie locale ; ce n'est pas une
révocation côté service. Si un jeton a pu être exposé, révoquer l'accès à part.

### Identifiants : pas d'isolation

Contrôle du 31/12/2026 des règles d'autorisation de Vibe 3.2.9 (Linux, faux
jetons, sans modèle) :

- lancer un programme ou `curl` demande un accord ; en `auto-approve`, rien
  n'est demandé, et un programme lancé sous votre compte peut lire ce que Vibe
  a enregistré ;
- si le dossier de travail est le dossier personnel, des fichiers de Vibe
  peuvent se lire sans accord.

Utiliser le connecteur du compte sans connexion du terminal, ouvrir un dossier
de projet plutôt que le dossier personnel, et ne pas utiliser `auto-approve` ni
« toujours autoriser » un interpréteur. Windows et le comportement d'un modèle
ne sont pas couverts.

`allowed-tools` du skill ne liste que les outils natifs.

## Capacités et écarts volontaires

Voie 1 : connecteur MCP, s'il est exposé. Voie 2 : `web_search`, puis
`web_fetch` pour lire intégralement la source officielle.
`scripts/legifrance.py` est une copie documentaire du noyau, qu'aucune
référence ne demande plus d'utiliser ; ne pas l'exécuter dans cette déclinaison.

La maintenance du CLI skills (3.4.x) est sans objet ici : aucune copie de
sa référence maintenance.md, aucun updater annoncé ou livré. Utiliser le
mécanisme de la plateforme ou une copie manuelle autorisée du paquet complet.
Les développements juridiques 3.4.x, DOC-AUDIT 3.5.0, fraîcheur 3.5.1,
routage court 3.7.1 et citations par nom et section sont conservés.
Les dates embarquées restent celles du noyau ; aucune nouvelle vérification
juridique n'a été effectuée. Un seul essai réel a eu lieu dans Vibe (voir plus
haut), pas une recette complète.

## Fichiers

- `SKILL.md` : noyau court et adaptations de capacité.
- `references/` : onze références chargées selon leurs déclencheurs.
- `profils/` : profils métier optionnels ; copier le profil choisi en profil.md.
- `scripts/legifrance.py` : source documentaire du noyau.
- `CHANGELOG.md` : historique de cette déclinaison.

Licence : [EUPL-1.2](https://github.com/brissonjo-sudo/droit-francais-skill/blob/main/LICENSE). [Noyau source](https://github.com/brissonjo-sudo/droit-francais-skill/blob/main/skill/SKILL.md).
