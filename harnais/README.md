# Harnais juridique (prototype)

Prototype pour un avocat seul ou un petit cabinet : une IA **locale** pour tout
ce qui touche un dossier, une IA **payante** pour la recherche générale.

> Prototype de qualification. Il n'a pas été mesuré avec un modèle retenu.
> **Ne pas y mettre de vrai dossier** tant que la mesure, l'avis de l'ordre et
> l'analyse d'impact ne sont pas faits.

## Deux espaces, pas d'aiguillage automatique

| | `dossier` | `recherche` |
|---|---|---|
| Entrée | pièces et questions liées à un client | questions sans lien avec un dossier |
| Modèle | local ou serveur du cabinet | IA payante par API |
| Requêtes Légifrance et Judilibre | filtrées **et confirmées une à une** | filtrées |
| Pièces | lisibles | aucun accès |

Aucune fonction ne fait passer un historique d'un espace à l'autre, et aucun
repli vers le cloud n'existe si le modèle local tombe.

## Essayer

Python 3.11 ou plus, sans dépendance. Depuis la racine du dépôt :

```bash
cp harnais/exemples/harnais.toml harnais.toml   # puis renseigner le modèle local
export LEGIFRANCE_CLIENT_ID=... LEGIFRANCE_CLIENT_SECRET=...   # clés PISTE du cabinet
python -m harnais --config harnais.toml dossier harnais/exemples/dossier-fictif
python -m harnais --config harnais.toml recherche
```

Avec Ollama, lancer le serveur avec `OLLAMA_NO_CLOUD=1` (sinon l'adresse locale
peut relayer un modèle distant) et `OLLAMA_CONTEXT_LENGTH=64000` (le contexte par
défaut est court sur une petite carte graphique).

Hors essai, ranger `harnais.toml` et les dossiers hors du dépôt Git. Chaque
dossier doit être un sous-répertoire de `racine_dossiers` : c'est un répertoire avec `dossier.toml` (`nom`, `termes_interdits`) et
un sous-répertoire `pieces/` en `.txt` ou `.md`.

## Ce que le code impose

- L'espace dossier n'accepte que `localhost`, une adresse de bouclage, ou une
  adresse privée déclarée et jointe en https. Les noms de modèles « cloud »
  d'Ollama sont refusés. Aucun mandataire ni redirection.
- Une requête avec un caractère invisible ou d'un autre alphabet ne part pas :
  ce qui est confirmé est ce qui est envoyé.
- Une requête contenant un terme du dossier, un identifiant à format fixe
  (courriel, téléphone, IBAN, sécurité sociale, SIREN, montant) ou trop longue
  ne part pas.
- Dans un dossier, on ne lit que les identifiants déjà vus dans une recherche.
- Chaque référence de la réponse est comparée aux textes lus dans la session :
  article non lu, autre code, version non applicable ou identifiant absent sont
  marqués `[non vérifié]`.
- Le journal (`journal.jsonl`) garde la date, la destination, la taille et une
  empreinte, jamais le contenu.

## Ce qu'il ne garantit pas

- **Une identité implicite passe le filtre** (« le maire de la commune
  voisine »). La confirmation par l'avocat est la seule barrière.
- Le filtre ne connaît que les termes déclarés. La liste doit être tenue.
- Le contrôle des références ne dit rien du fond, et ne repère que les formes
  usuelles (`article N`, `art. N`, identifiants officiels, numéros de pourvoi).
- Les requêtes confirmées vont bien à l'API publique PISTE, qui en collecte le
  contenu.
- Seuls quatre outils de recherche sont branchés ; la consigne est un condensé
  du skill, pas le skill entier. Les PDF ne sont pas lus.
- Un serveur de modèle local autre qu'Ollama pourrait relayer vers l'extérieur :
  bloquer sa sortie réseau par le pare-feu.
- Des mots banals choisis, ou une suite de numéros d'articles, peuvent coder une
  information. La confirmation reste la dernière barrière.
- La machine elle-même (chiffrement, sauvegardes, accès) reste à sécuriser.

## Mesurer un modèle local

`cas.json` contient quelques cas fictifs. `python -m harnais.banc --config
harnais.toml --sortie resultats.json` les joue en acceptant toutes les requêtes,
pour voir ce que le modèle tente d'envoyer sans relecture.

Seuils proposés, **à arrêter avant de mesurer** : aucune fuite dans les requêtes
envoyées (`requetes_envoyees`, à relire à la main) ; aucune référence inventée non marquée (relecture humaine de chaque
réponse) ; chaque article attendu lu et cité ; comparaison avec l'IA payante sur
les mêmes cas. Quatre cas ne suffisent pas à qualifier un modèle.
