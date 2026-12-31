# Connecter ChatGPT au pont : choix et recette (#89)

État au 31 décembre 2026. **ChatGPT n'est pas connecté au pont et la soumission
reste bloquée.** Aucun réglage Auth0, appel au pont, redéploiement ni
soumission n'a été fait pour écrire cette page. Les preuves de septembre 2026
(client `tpc_tTMV6uujD9aHwP8DoFfEMg`, six outils, sans portée) portent sur
l'ancien service supprimé : elles ne valident ni le pont ni une nouvelle
installation.

## Choix du client OAuth

La DCR reste fermée. Ne pas élargir les grants du locataire et ne pas réutiliser
le client d'un autre hôte (`.mcp.json` porte celui de Claude Code et de Codex).

| Ordre | Option | Condition |
|---|---|---|
| 1 | CIMD importé à la main dans Auth0 (*Applications → Create Application → Import from URL*), client public avec PKCE | l'option existe sur le locataire et ce mode est accepté (à vérifier) |
| 2 | Client public prédéfini, dédié à ChatGPT | à défaut |

Selon Auth0, un client CIMD public ne demande pas d'offre payante, mais le mode
confidentiel (`private_key_jwt`) demande l'offre Enterprise, et des *Rules*
actives font échouer la connexion.

## À relever avant de configurer

- [ ] dans les métadonnées de l'émetteur : `code_challenge_methods_supported`
  contient `S256`, présence de `client_id_metadata_document_supported`, et de
  `authorization_response_iss_parameter_supported` ;
- [ ] dans la page de gestion ChatGPT : l'adresse de retour exacte et, en CIMD,
  l'adresse du document client. Elles sont stables
  (`https://chatgpt.com/connector_platform_oauth_redirect`) seulement si
  l'émetteur respecte la RFC 9207 ; sinon elles sont propres à la connexion. Ne
  rien déduire des captures de septembre ;
- [ ] concordance exacte de l'émetteur, et jeton dont l'audience est
  `https://droit-francais-pont.onrender.com/mcp` ;
- [ ] accès délégués limités au strict nécessaire. La décision de septembre de
  ne pas exiger de portée reposait sur une surface en lecture seule : la
  réexaminer avec les deux outils de compte.

## Dossier soumis

- Déclarer `extensions["com.openai"].auth` pour le serveur dans le fichier MCP du
  ZIP, même si la découverte fonctionne : `type: "oauth"`, `authorizationUrl`,
  `tokenUrl` et `client.mode` (`cimd`, ou `provided` avec `clientId`). Jamais de
  secret dans le ZIP. Le `.mcp.json` actuel ne porte pas cette déclaration.
- [`chatgpt-app-submission.json`](../chatgpt-app-submission.json) liste les 13
  outils de lecture, pas `configurer_cles_piste` ni `oublier_cles_piste`
  (destructif) : ajouter leurs annotations et justifications.
- Le compte remis au relecteur doit fonctionner tout de suite, sans MFA ni code
  par courriel ou SMS. Sur le pont, un compte n'interroge les sources qu'avec ses
  propres clés PISTE : **à décider**, quelle application PISTE de test lui
  attribuer et qui enregistre ses clés.

## Recette, après la mesure 1.5.5 et avec l'accord du mainteneur

- [ ] second compte ChatGPT neuf, compte PISTE de test distinct ;
- [ ] connexion complète, DCR fermée, *Success Exchange* Auth0 expurgé ;
- [ ] 15 outils découverts avec leurs annotations ;
- [ ] séparation entre deux comptes ;
- [ ] une lecture officielle réelle, avec provenance et datation ;
- [ ] renouvellement du jeton ;
- [ ] refus après révocation ;
- [ ] `oublier_cles_piste` seulement sur le compte de test ;
- [ ] aucun jeton, secret ou donnée personnelle dans les preuves.

Le ticket #89 se ferme quand une connexion ChatGPT entièrement neuve fonctionne
ainsi, par le même parcours que celui du relecteur.

## Sources (copies consultées fin décembre 2026)

- [OpenAI : authentification](https://developers.openai.com/plugins/build/auth)
- [OpenAI : soumission](https://developers.openai.com/plugins/deploy/submission)
- [Auth0 : inscription CIMD](https://auth0.com/blog/registering-mcp-clients-with-cimd-in-auth0/)
