# Conditions d'utilisation — Droit français

Dernière mise à jour : 1er décembre 2026

## 1. Objet

Le plugin **Droit français** fournit des outils en lecture seule pour rechercher
et consulter des sources juridiques françaises officielles via Légifrance et
Judilibre. Il applique en complément une méthode de vérification et de citation
traçable distribuée dans le skill du même dépôt.

**Service indépendant.** *Droit français* n'est ni édité, ni approuvé, ni
labellisé par la DILA, Légifrance, la Cour de cassation, Judilibre, ni par
aucune autre administration française. Il consomme les API publiques mises à
disposition par PISTE, dans les conditions fixées par leurs producteurs. Le nom
de ces sources n'est employé que pour désigner l'origine des données
consultées, jamais pour suggérer un adoubement.

## 2. Absence de conseil juridique individualisé

Le service facilite l'accès aux sources. Il ne remplace pas l'analyse d'un
avocat ou d'un professionnel compétent, notamment pour un contentieux, une
sanction, un acte officiel ou une décision produisant des effets juridiques.
L'utilisateur doit vérifier la date, le champ d'application, les dispositions
transitoires et l'adéquation de la source à sa situation.

## 3. Sources, exactitude et disponibilité

Les résultats proviennent des API officielles accessibles au moment de la
requête. Les sources peuvent être incomplètes, temporairement indisponibles,
modifiées ou corrigées. Le plugin signale un échec de récupération comme une
source non vérifiée et ne doit pas présenter une réponse de substitution comme
officielle.

Le service est fourni sans garantie de disponibilité continue. Des limites de
débit, une mise en veille de l'hébergeur ou une indisponibilité de PISTE peuvent
retarder ou empêcher une recherche. La DILA ne garantit aucune disponibilité
minimale de l'API Légifrance et peut en suspendre l'accès sans préavis ; le
service ne peut donc pas offrir une disponibilité supérieure.

La copie d'un texte ou d'une décision restituée par le plugin n'a pas de valeur
officielle ; seule la publication sur Légifrance ou sur le site de la Cour de
cassation fait foi. Les données diffusées par l'API Légifrance ne sont pas
opposables : seuls les textes publiés au Journal officiel sous forme de PDF
signés le sont. La DILA ne garantit ni leur fiabilité, ni leur complétude, ni
leur fraîcheur.

## 4. Utilisations interdites

L'utilisateur s'engage à ne pas utiliser le service :

- pour tenter de réidentifier une personne occultée ou pseudonymisée ;
- pour constituer un profil de magistrats ou de membres du greffe à partir des
  décisions diffusées ;
- pour harceler, discriminer ou porter atteinte à une personne citée dans une
  décision ;
- pour contourner les quotas, mécanismes de sécurité ou conditions d'accès de
  PISTE, Légifrance, Judilibre, OpenAI, Render ou Auth0 ;
- pour publier une conclusion juridique comme certaine lorsque le plugin a
  signalé une source non vérifiée ou une limite.

## 5. Données et licences

Le code et le contenu du dépôt sont distribués sous licence
[EUPL 1.2](../LICENSE). Les données récupérées restent soumises aux droits,
licences et conditions de leurs producteurs, notamment la Licence Ouverte 2.0
et les conditions de réutilisation de Légifrance et Judilibre.

Les clés PISTE utilisées par le service historique, supprimé le 31 décembre
2026, étaient réservées à l'application et ne conféraient aucun droit d'accès
direct à l'utilisateur. Avec
le service à clés personnelles, l'utilisateur fournit les clés de sa propre
application PISTE (voir la
[politique de confidentialité](privacy-policy.md)).

## 6. Responsabilité

L'utilisateur reste responsable de l'usage des résultats et de toute décision
prise sur leur fondement. Dans les limites permises par la loi applicable,
l'éditeur ne répond pas des dommages résultant d'une source officielle
incomplète ou indisponible, d'une mauvaise interprétation, d'une absence de
mise à jour ou d'un usage contraire aux présentes conditions.

## 7. Suspension

L'accès peut être limité ou suspendu pour protéger le service, respecter une
obligation légale, répondre à un incident ou faire respecter les conditions des
fournisseurs d'API.

## 8. Modification et droit applicable

Ces conditions peuvent être mises à jour lorsque le service, l'hébergement ou
les exigences des sources évoluent. La date de la version applicable figure en
tête. Elles sont régies par le droit français, sous réserve des règles
impératives applicables à l'utilisateur.

## 9. Support

Les questions et incidents peuvent être signalés sur la
[page de support du projet](https://github.com/brissonjo-sudo/droit-francais-skill/issues).
Ne pas y publier de secret, de pièce confidentielle ou de donnée personnelle.

## Sources de référence

- [Registre des obligations CGU (Légifrance et Judilibre)](obligations-cgu.md)
- [CGU de réutilisation Judilibre](https://piste.gouv.fr/images/cgu/CGU_open_data_V8.pdf)
- [API et données ouvertes Judilibre](https://www.courdecassation.fr/acces-rapide-judilibre/donnees-ouvertes-open-data-et-api)
- [Catalogue PISTE — Légifrance et identifiant de la CGU courante](https://piste.gouv.fr/api-catalog-sandbox?filter=legifrance)
- CGU de l'API Légifrance V1.0 du 15/12/2022, articles IV.1, VI.1 et VII.1 :
  copie et empreinte dans le [registre des obligations](obligations-cgu.md)
- [Anciennes CGU Légifrance 2020 — archive uniquement](https://piste.gouv.fr/images/cgu/DILA_Legifrance_Beta_v2.pdf)
- [Licence Ouverte 2.0 (Etalab)](https://www.etalab.gouv.fr/licence-ouverte-open-licence)
