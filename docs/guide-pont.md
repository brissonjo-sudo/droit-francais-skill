# Guide pas à pas : brancher Claude sur Légifrance et Judilibre avec ses propres clés

Ce guide est la **référence unique** pour un nouvel utilisateur du service
`droit-francais-pont`. Les autres documents renvoient ici.

Durée estimée : 20 à 30 minutes. À la fin, Claude lit les textes et la jurisprudence
dans les sources officielles avec **votre** application PISTE et **votre** quota.

## D'abord : installer le plugin par la marketplace

Le plugin apporte la **méthode** (les skills). Le connecteur, ajouté à
l'étape 5, apporte l'**accès aux sources**. Passer par la marketplace plutôt
que par un fichier importé permet de **suivre les mises à jour**.

### Choisir un seul plugin

| Votre besoin | Plugin | Dépôt à saisir |
|---|---|---|
| Travailler en **collectivité** : police municipale, RH, données, finances, commande publique, informatique **et** recherche juridique | **Collectivité territoriale** | `brissonjo-sudo/collectivite-territoriale` |
| Faire **seulement** de la recherche juridique | **Droit français** | `brissonjo-sudo/droit-francais-skill` |

**N'installez pas les deux** : Collectivité territoriale contient déjà la
recherche juridique, qui serait chargée en double.

**Attention à la version de Droit français** : jusqu'à la **0.9.0** incluse, ce
plugin vise un ancien service réservé au mainteneur (piège 8,
[suivi #88](https://github.com/brissonjo-sudo/droit-francais-skill/issues/88)).
Dans Claude Code, `claude plugin list` affiche la version installée.

### Dans claude.ai ou l'application Claude

**Offre gratuite : essayer les étapes ci-dessous** *(à vérifier)*. Les pages
officielles lues le 01/12/2026 ne disent pas clairement si elle permet
d'installer un plugin :

- [la page sur les plugins](https://support.claude.com/en/articles/13837440-use-plugins-in-claude)
  (30/10/2026) les réserve aux offres Pro, Max, Ultra, Team et Enterprise ;
- [une autre page](https://support.claude.com/en/articles/17740565-manage-plugins-skills-and-connectors-from-one-plugins-page)
  indique que l'offre gratuite a la nouvelle page **Plug-ins**, sans préciser
  ce qu'on peut y installer.

Si **Ajouter une marketplace** ou le bouton **Ajouter** du plugin n'apparaît
pas, passer à la suite : le connecteur s'utilise **sans plugin**. L'offre
gratuite est limitée à **un seul connecteur personnalisé** (aide Claude), et
celui de l'étape 5 compte comme tel. Avec Team ou Enterprise, l'organisation
peut limiter les plugins.

1. Ouvrir <https://claude.ai/customize/plugins>. Sur la page **Plug-ins**,
   cliquer **Ajouter**, puis **Ajouter une marketplace**.
2. Choisir **Ajouter depuis un dépôt**.

   ![Fenêtre Ajouter une marketplace : le choix Ajouter depuis un dépôt est encadré](images/guide-pont/00a-marketplace-depot.png)

3. Dans **URL**, saisir **une seule** de ces deux lignes.

   Pour Collectivité territoriale :

   ```text
   brissonjo-sudo/collectivite-territoriale
   ```

   Pour Droit français :

   ```text
   brissonjo-sudo/droit-francais-skill
   ```

   Cliquer **Synchro**.

   ![Fenêtre Ajouter une marketplace : le champ URL est encadré, au-dessus du bouton Synchro](images/guide-pont/00b-marketplace-url.png)

4. Sur la page **Plug-ins**, rechercher le plugin, ouvrir sa fiche, puis
   cliquer **Ajouter** (aide Claude). La fiche affiche ensuite **Ajouté**.
5. **Activer les mises à jour automatiques** : **Ajouter** → **Gérer les
   marketplaces** → menu **…** de la marketplace → **Synchroniser
   automatiquement**. L'interrupteur doit être **bleu**. Dans le même menu,
   **Rechercher des mises à jour** lance une vérification immédiate.

   ![Menu de la marketplace : Synchroniser automatiquement est encadré et activé, sous Rechercher des mises à jour](images/guide-pont/00c-synchro-auto.png)

6. **Ne pas connecter le connecteur depuis la fiche du plugin** : elle ne
   permet pas forcément de choisir le bon Client ID *(à vérifier)*. Suivre
   plutôt les étapes 0 à 6 ci-dessous. **Installer le plugin n'ajoute pas le
   connecteur** ([documentation Claude](https://claude.com/docs/plugins/overview)).

Avec **Collectivité territoriale**, une fois l'étape 6 terminée, la fiche du
plugin doit afficher le connecteur **Connecté** (constaté sur le compte du
mainteneur) :

![Fiche du plugin Collectivité territoriale : dans la partie Connecteurs, Droit Francais (pont) est Connecté](images/guide-pont/00d-fiche-connecteur.png)

*Le nom affiché est celui que vous avez donné au connecteur.*

Si **Gérer les marketplaces** indique « 1 avec avertissements » pour
Collectivité territoriale, le plugin est tout de même synchronisé. Au
30/11/2026, claude.ai raccourcit la description de cinq skills, qui peuvent
donc se déclencher moins bien. Ce point est signalé au mainteneur.

### Dans Claude Code

**Choisir une seule des deux méthodes**, pour ne pas charger le plugin en
double.

- **Avec le même compte Claude** : le plugin ajouté sur claude.ai arrive au
  démarrage suivant de Claude Code (version 2.1.273 ou plus récente). Lancer
  `/reload-plugins` s'il n'apparaît pas encore. Contrôler le numéro de version
  avec `claude plugin list` : sur le poste du mainteneur, une copie plus
  ancienne que celle de la marketplace a été constatée le 30/11/2026.
- **Seulement sur ce poste** : pour Collectivité territoriale, saisir dans
  Claude Code :

  ```text
  /plugin marketplace add brissonjo-sudo/collectivite-territoriale
  /plugin install collectivite-territoriale@collectivite-territoriale
  ```

  Pour Droit français :

  ```text
  /plugin marketplace add brissonjo-sudo/droit-francais-skill
  /plugin install droit-francais-skill@droit-francais
  ```

  Pour ces marketplaces, la mise à jour automatique est **désactivée par
  défaut** dans Claude Code. Pour l'activer : `/plugin` → onglet
  **Marketplaces** → choisir la marketplace → activer la mise à jour
  automatique
  ([documentation](https://code.claude.com/docs/en/discover-plugins)).

Avec **Collectivité territoriale** 1.5.4 ou plus récente, ou **Droit
français** 0.9.1 ou plus récente, ouvrir
ensuite une nouvelle session, lancer `/mcp`, choisir `droit-francais` et se
connecter dans le navigateur : le Client ID est déjà dans le plugin *(connexion
complète depuis Claude Code à vérifier)*. Passer alors l'étape 5. Le Client ID
inclus dans le plugin est différent de celui de l'étape 5 : **c'est normal, ne
pas le modifier**.

## Le Client ID à copier dans Claude

C'est l'étape qui bloque le plus souvent. Claude doit utiliser **ce Client
ID**, identique pour tout le monde (étape 5) :

```text
UydR0hHVgqArHoQpoonkYUN1vSLfaptD
```

Le **secret** de ce client reste **vide**. Ce Client ID n'est pas
confidentiel. Il n'y a **rien à créer sur Auth0** : le client existe déjà.

**Deux Client ID différents portent le même nom. Ne pas les inverser :**

| | Client ID du **connecteur** (Auth0) | Client ID **PISTE** |
|---|---|---|
| À quoi il sert | Connecter Claude au service | Interroger Légifrance et Judilibre |
| Où le trouver | Dans le bloc ci-dessus | Dans **votre** application PISTE (étape 4) |
| Où le saisir | Dans Claude, à l'ajout du connecteur (étape 5) | Sur la page `/compte` du service (étape 8) |
| Identique pour tous ? | **Oui** | **Non**, il est personnel |
| Secret associé | **Aucun** : laisser vide | **Obligatoire** : celui de votre application |

## Légende

- **Sans mention** : libellé relevé à l'écran sur PISTE (version V3.5.8) ou sur
  claude.ai les 29 et 30/11/2026, ou repris du code du service.
- **Aide Claude** : repris de
  l'[aide officielle](https://support.claude.com/fr/articles/11175166) lue le
  30/11/2026, sans observation directe de l'écran.
- *(à vérifier)* : étape non observée. Signalez tout écart au mainteneur.
- **Captures** : les cadres, les croix et les annotations ont été ajoutés.
  L'e-mail et le nom de l'application sont remplacés par des exemples ; les
  identifiants PISTE sont masqués. L'image marquée « SCHÉMA » (étape 8) n'est
  pas une capture et n'affiche que des valeurs fictives.

## Les 8 pièges à éviter

| # | Piège | Conséquence | Parade |
|---|---|---|---|
| 1 | Utiliser l'application **`APP_SANDBOX_<votre e-mail>`** que PISTE crée d'office à l'inscription | « PISTE a refusé ces clés » | Créer une application **PRODUCTION** (étape 2) |
| 2 | Accepter les CGU de la ligne **SANDBOX** au lieu de **PROD** | Abonnement impossible en production | Cocher les lignes **PROD** (étape 1) |
| 3 | Copier la **API Key** et sa « Clé secrète » | « PISTE a refusé ces clés » | Copier le bloc **Identifiants Oauth** (étape 4) |
| 4 | Choisir « S'enregistrer automatiquement » (la **connexion automatique**) en ajoutant le connecteur | « Impossible de s'enregistrer auprès du service de connexion » | « Utiliser votre propre client OAuth » + le **Client ID du connecteur** (étape 5) |
| 5 | Vouloir remplir ou modifier « JavaScript Origins » ou « URL de rappel » | Perte de temps : ces réglages ne servent pas ici | Ne rien modifier : `*` et une case vide sont les valeurs normales |
| 6 | Donner à l'application un **nom déjà pris** | « Sauvegarder l'application » semble ne pas répondre | Choisir un nom unique, sans espace ni accent (étape 2) |
| 7 | **Inverser les deux Client ID** (connecteur et PISTE) | La connexion ou l'enregistrement des clés échoue | Suivre le tableau ci-dessus |
| 8 | Connecter le plugin **Droit français** en version **0.9.0 ou plus ancienne** | Il vise l'ancien service, réservé au mainteneur | Dans Claude Code, attendre ou installer la **0.9.1**. Sur claude.ai, quelle que soit la version, ajouter le connecteur de l'étape 5 |

## Partie A — Votre application PISTE (piste.gouv.fr)

### Étape 0 — Créer un compte PISTE

Sur <https://piste.gouv.fr>, **Créer un compte**, puis valider l'e-mail reçu.

À l'inscription, PISTE crée tout seul une application nommée
`APP_SANDBOX_<votre e-mail>`, environnement **SANDBOX**. **Ne l'utilisez pas** :
ses clés ne fonctionnent pas avec le service (piège 1).

### Étape 1 — Accepter les CGU de Légifrance et de Judilibre en production

1. Menu **API** → **Consentement CGU API**.
2. Le tableau liste chaque API **deux fois** : une ligne `PROD`, une ligne
   `SANDBOX`. Augmenter l'affichage (« Afficher lignes » → 100) pour tout voir.
3. Cocher **Légifrance — PROD** et **JUDILIBRE — PROD**. Lire les CGU (lien PDF
   sur chaque ligne).
4. Cliquer **Valider mes choix CGU**.
5. **Rouvrir la page et contrôler** : les deux lignes **PROD** doivent être
   **cochées et grisées**. Sinon, le choix n'est pas enregistré : recommencer
   avant de continuer.

![Page Consentement CGU : les lignes JUDILIBRE PROD et Légifrance PROD sont encadrées, cochées et grisées ; la ligne SANDBOX n'est pas cochée](images/guide-pont/01-cgu-prod.png)

*Les CGU une fois acceptées. Le tableau est filtré pour la capture.*

Sans ce consentement, la case d'abonnement de ces API était grisée sur
l'application sandbox. Une fois les deux lignes **PROD** acceptées, elle est
cochable sur une application de production (constaté le 30/11/2026).

### Étape 2 — Créer l'application de production

1. Menu **APPLICATIONS** → **Créer une application**.
2. La page **« Création d'Application »** s'ouvre directement. Elle n'affiche
   pas l'environnement : PISTE a créé l'application en **PRODUCTION** par
   défaut lors du test du 30/11/2026. Si une fenêtre « Choisir
   l'environement » apparaît, choisir **PRODUCTION**, jamais SANDBOX, puis
   cliquer **Créer l'application** *(à vérifier : fenêtre présente dans la
   page, mais jamais affichée pendant le test)*.
3. Remplir les champs obligatoires : **Organisation** (« Universelle »
   proposée), **Nom de l'application**, **Email**, **Information sur la
   structure** et **Responsable d'application**. L'image, la description et le
   téléphone ne sont pas obligatoires.

   Pour le nom (piège 6) :
   - seulement des lettres sans accent, des chiffres, `-` et `_`, **sans
     espace** ;
   - un nom qui n'est pas déjà pris, même s'il n'apparaît pas dans votre liste
     d'applications : `droit_francais` était refusé le 30/11/2026. Ajouter
     quelques chiffres, par exemple `claude-legifrance-` suivi de 4 chiffres
     de votre choix.
4. Laisser **Activer l'application** coché (c'est le cas par défaut).
5. Cliquer **Sauvegarder l'application**. Ce formulaire ne propose pas les
   API : leur choix se fait à l'étape 3. **Si rien ne se passe**, changer le
   nom, puis cliquer de nouveau : un nom déjà pris bloque l'envoi, et le
   message d'erreur peut rester invisible.

![Formulaire Création d'Application, avec le champ Nom de l'application encadré ; les champs obligatoires portent un astérisque rouge](images/guide-pont/02-formulaire.png)

PISTE affiche « L'Application … a été créée avec succès » et ouvre directement
**Modifier l'application**. Pas d'attente : le statut est `Approved` dès la
création (constaté le 30/11/2026).

Dans la liste des applications, **contrôler** que la colonne **Environment**
affiche `PRODUCTION` pour la nouvelle application. Si elle affiche `SANDBOX`,
ne pas utiliser cette application et en créer une autre.

![Liste des applications : l'application APP_SANDBOX est en SANDBOX, la nouvelle application encadrée est en PRODUCTION avec le statut Approved](images/guide-pont/03-liste-production.png)

### Étape 3 — Abonner l'application à Légifrance et à Judilibre

1. Sur la page **Modifier l'application** ouverte après la création, rester sur
   l'onglet **Détails**. Aucune API n'est souscrite au départ. Pour y revenir
   plus tard : ouvrir l'application → **Modifier l'application**.
2. Section **Sélectionner les API** : cocher la colonne **Souscrite** pour
   **Légifrance** et **JUDILIBRE**. Le lien « Cliquez ici pour accèder à la
   page de consentement » ramène à l'étape 1 si la case est grisée.
3. Cliquer **Appliquer les modifications**. Message attendu : « **Les
   modifications ont été enregistrées.** »
4. Contrôler que **Légifrance** et **JUDILIBRE** sont restées cochées. Aucune
   autre API n'est nécessaire au service.

![Tableau Sélectionner les API : les lignes JUDILIBRE et Légifrance sont encadrées et cochées dans la colonne Souscrite, au-dessus du bouton Appliquer les modifications](images/guide-pont/04-abonnements.png)

*« Justice back » est cochée sur cette capture, mais elle n'est pas nécessaire.
La bande grise remplace les autres API du tableau.*

Ces deux API ne demandent pas de validation manuelle (colonne « Soumis à
validation » vide), contrairement à d'autres API du catalogue.

### Étape 4 — Relever le bon couple d'identifiants

La fiche de l'application affiche **deux blocs**. Un seul sert :

| Bloc | À utiliser ? |
|---|---|
| **API Keys** (API Key, « Afficher le secret ») | **Non** (piège 3) |
| **Identifiants Oauth** (Client ID, « Consulter le secret ») | **Oui** |

![Fiche de l'application PISTE, valeurs masquées : le bloc API Keys est barré, à ne pas utiliser ; dans le bloc Identifiants Oauth, le Client ID (1) et le bouton Consulter le secret (2) sont encadrés en vert](images/guide-pont/05-identifiants.png)

*Capture fournie par le mainteneur. Les identifiants et les dates sont masqués,
et les secrets ne sont pas affichés.*

- **1. Client ID PISTE** : la valeur de la colonne « Client ID » du bloc
  **Identifiants Oauth**. Il servira à l'étape 8, **pas** dans le connecteur
  de l'étape 5.
- **2. Secret** : bouton **Consulter le secret** sur la même ligne, colonne
  « Secret key ».
- **Ne rien modifier d'autre** (piège 5). Il est normal que « Javascript
  Origins » affiche `*`, que « URL de rappel » soit vide et que le type soit
  « Confidentiel ».

Les identifiants OAuth sont déjà présents dans une application de production
neuve (constaté par le mainteneur le 30/11/2026) : il n'y a rien à générer. Si
le bloc « Identifiants Oauth » est malgré tout vide, onglet
**Authentification** → **Générer** sous « Identifiants Oauth », type
**Confidentiel**.

Gardez cette fiche ouverte dans un onglet à part. **Ne collez jamais le secret
dans une conversation avec Claude.**

## Partie B — Le connecteur dans Claude

### Étape 5 — Ajouter le connecteur personnalisé

**À faire aussi si le plugin est déjà installé sur claude.ai** : le plugin
n'ajoute pas ce connecteur.

Si un connecteur « Droit français » a déjà échoué, le **supprimer d'abord**.
Claude ne permet pas de modifier un connecteur existant (aide Claude) et refuse
d'ajouter deux fois la même URL. *(Emplacement du bouton de suppression à
vérifier.)*

**5.1. Ouvrir la fenêtre d'ajout.** Sur claude.ai, ouvrir
<https://claude.ai/customize/connectors>. La page **Plug-ins** s'affiche.
Cliquer **Ajouter**, puis **Ajouter un connecteur personnalisé**.

![Page Plug-ins de Claude : le menu Ajouter est ouvert et la ligne Ajouter un connecteur personnalisé est encadrée](images/guide-pont/06-claude-menu.png)

Selon l'aide Claude, le chemin peut aussi être **Personnaliser →
Connecteurs**, puis le bouton **+ Ajouter**. Avec une offre **Team** ou **Enterprise**, un administrateur
ajoute le connecteur dans **Paramètres de l'organisation → Connecteurs**, puis
chaque membre clique sur **Connecter** (aide Claude).

**5.2. Saisir le nom et l'URL** (étape 1 sur 2 de la fenêtre). Nom :
`Droit français`. URL du serveur MCP, en entier :

```text
https://droit-francais-pont.onrender.com/mcp
```

Cliquer **Continuer**. Claude vérifie alors le serveur. S'il affiche
« Impossible d'atteindre cette adresse », le service est peut-être en veille :
attendre une minute et recommencer, sans cliquer sur « Continuer quand même ».

![Fenêtre Ajouter un connecteur personnalisé, avec le nom Droit français et l'URL du service](images/guide-pont/07-claude-url.png)

**5.3. Choisir le client OAuth** (étape 2 sur 2). **Ne pas garder les choix
proposés sans les vérifier.**

- Sous **Authentification**, choisir **Se connecter maintenant**.
- Sous **Client OAuth**, choisir **Utiliser votre propre client OAuth** :

| Choix proposé par Claude | À choisir ? |
|---|---|
| Utiliser l'identité publiée de Claude (Recommandé) | **Non**, même s'il est recommandé |
| S'enregistrer automatiquement | **Non** (piège 4) |
| **Utiliser votre propre client OAuth** | **Oui** |

![Étape 2 sur 2 : parmi les trois choix de Client OAuth, Utiliser votre propre client OAuth est sélectionné et encadré](images/guide-pont/08-claude-client-oauth.png)

**5.4. Coller l'ID client et laisser le secret vide.** Dans **ID client
OAuth**, coller :

```text
UydR0hHVgqArHoQpoonkYUN1vSLfaptD
```

Laisser **Secret client OAuth (optionnel)** **vide**. Ne coller ici ni le
Client ID ni le secret de PISTE (piège 7).

![Champ ID client OAuth rempli avec l'identifiant du connecteur et champ Secret client OAuth laissé vide, tous deux encadrés](images/guide-pont/09-claude-id-client.png)

*Les deux écrans de l'étape 2 sur 2 ont été capturés avec une adresse
d'exemple, car le service était déjà connecté au compte utilisé. Avec l'URL du
service, les choix cochés au départ peuvent être différents.*

**5.5. Terminer.** Vérifier qu'il n'y a pas d'espace avant ou après l'ID
client, puis cliquer **Ajouter**.

L'aide Claude demande aussi d'enregistrer une URL de redirection. **Vous n'avez
pas à le faire** : le mainteneur l'a déjà configurée.

Si Claude affiche « Impossible de s'enregistrer auprès du service de
connexion », supprimer le connecteur et reprendre au point 5.1.

L'URL commence par `droit-francais-pont`. L'adresse du dépôt GitHub ou celle du
service `droit-francais-skill` ne conviennent pas.

### Étape 6 — Se connecter

Cliquer **Se connecter**. Sur l'écran de connexion, utiliser un compte Google
ou créer un compte par e-mail et mot de passe *(choix proposés à vérifier)* ;
avec un compte par e-mail, **cliquer d'abord sur le lien de vérification
reçu**. Un e-mail non vérifié est refusé.

Le connecteur suit votre compte Claude : une fois connecté, il sert aussi sur
l'application de bureau et sur smartphone.

## Partie C — Enregistrer vos clés

### Étape 7 — Obtenir le lien de saisie

Dans une conversation, demander : « Configure mes clés PISTE ». Claude appelle
l'outil `configurer_cles_piste`, qui renvoie :

- un **lien** `https://droit-francais-pont.onrender.com/compte?t=…` ;
- l'indice du **compte** connecté ;
- la durée de validité : **10 minutes**.

Si l'outil est introuvable, le connecteur actif n'est pas le pont : revoir
l'étape 5.

### Étape 8 — Saisir les clés

1. Ouvrir le lien dans **votre** navigateur. Ne pas le transmettre.
2. Vérifier que le compte affiché est le vôtre.
3. **Identifiant (client_id)** : le Client ID **PISTE** de l'étape 4, pas
   celui du connecteur.
4. **Secret (client_secret)** : le secret de l'étape 4.
5. **Enregistrer.**

![Schéma de la page /compte : le premier champ reçoit le Client ID PISTE, le second le secret PISTE ; ne pas saisir l'ID client du connecteur](images/guide-pont/10-schema-compte.png)

Réponse attendue : « **Clés enregistrées.** Vous pouvez fermer cette page et
utiliser l'outil depuis tous vos appareils connectés à ce compte. »

La page vérifie seulement que PISTE délivre un jeton de **production** pour ce
couple. Elle ne vérifie pas les abonnements : un oubli à l'étape 3 ne se voit
qu'au premier appel.

### Étape 9 — Tester

Faire deux demandes, car les abonnements se vérifient API par API :

1. « Avec le connecteur Droit français, donne-moi l'article L512-4 du code de la
   sécurité intérieure en vigueur » : la réponse doit citer Légifrance avec un
   identifiant d'article (`LEGIARTI…`) et sa version applicable.
2. « Avec le connecteur Droit français, cherche une décision de la Cour de
   cassation sur le licenciement » : la réponse doit citer une décision avec son
   identifiant.

Contrôler que Claude a bien **appelé le connecteur** ajouté à l'étape 5. Une
réponse tirée d'une recherche web ou de sa mémoire ne prouve rien.

## Messages d'erreur

| Message (texte exact) | Cause | Correction |
|---|---|---|
| « Le nom d'application existe déjà, veuillez utiliser un autre nom. », ou aucun message quand on clique sur « Sauvegarder l'application » | Nom d'application déjà pris sur PISTE | Étape 2 : choisir un nom unique |
| « Impossible de s'enregistrer auprès du service de connexion de Droit français. » | Connexion automatique choisie | Étape 5 : supprimer le connecteur, puis le recréer avec « Utiliser votre propre client OAuth » |
| « Un connecteur avec cette URL existe déjà dans votre organisation. » | Le service est déjà dans vos connecteurs | S'il fonctionne, l'utiliser. Sinon, le supprimer, puis reprendre l'étape 5 |
| « Impossible d'atteindre cette adresse » pendant l'ajout du connecteur | Erreur dans l'URL, ou service en veille | Vérifier l'URL, attendre une minute, puis recommencer l'étape 5 |
| « PISTE a refusé ces clés. Vérifiez-les sur piste.gouv.fr (application abonnée à Légifrance et Judilibre), puis revenez en arrière pour corriger. » | Clés **SANDBOX** (le plus fréquent), API Key au lieu d'Identifiants Oauth, Client ID du connecteur au lieu de celui de PISTE, ou erreur de copie | Étapes 2 et 4, puis revenir en arrière et ressaisir |
| « Identifiant ou secret mal formé (8 à 256 caractères, sans espace). » | Espace ou caractère parasite copié | Recopier sans espace |
| « Lien expiré ou déjà utilisé. Redemandez un lien avec l'outil configurer_cles_piste. » | Plus de 10 minutes, ou clés déjà enregistrées | Étape 7 |
| « Aucune clé PISTE enregistrée pour votre compte : appelez l'outil configurer_cles_piste… » | Étape 8 non faite | Étapes 7 et 8 |
| « Enregistrement impossible pour le moment : réessayez plus tard avec un nouveau lien. » | Incident du service | Réessayer plus tard ; sinon prévenir le mainteneur |
| « Impossible de joindre » le serveur | Service en veille (hébergement gratuit) | Réessayer après une minute |

Pour signaler un problème : le texte du message, sans e-mail ni identifiant,
l'heure et l'étape.
**Jamais le secret ni le lien de saisie.**

## Supprimer ses clés

Demander « Supprime mes clés PISTE » : l'outil `oublier_cles_piste` les efface
définitivement. Vous pouvez aussi révoquer les identifiants sur piste.gouv.fr.

## Pour aller plus loin

- [Skill d'accompagnement](skills/configurer-droit-francais/SKILL.md) : pour que
  Claude guide ces étapes sans jamais voir vos clés. Hors du plugin.
- [Politique de confidentialité](privacy-policy.md) : ce qui est stocké et où.
- [Guide OAuth](oauth.md) : configuration côté mainteneur et dépannage avancé.
