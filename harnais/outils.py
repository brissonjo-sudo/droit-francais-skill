"""Outils offerts au modèle, avec contrôle de chaque argument avant sortie.

La liste est volontairement courte : un petit modèle s'y retrouve mieux, et
chaque argument libre est un canal par lequel une donnée peut partir.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path
from typing import Callable

from .dossiers import Dossier
from .filtre import Filtre, hors_liste_blanche
from .journal import Journal

MAX_RESULTAT = 12_000
PISTE = "PISTE (Légifrance, Judilibre)"

_NUMERO = re.compile(
    r"(?:[LRDA]\.?\s?\*?)?\d{1,5}(?:-\d{1,4}){0,3}"
    r"(?:\s(?:bis|ter|quater|quinquies|sexies|septies|octies)(?:\s[A-Z])?)?"
)
_ID_ARTICLE = re.compile(r"LEGIARTI\d{12}")
_ID_DECISION = re.compile(r"[0-9a-f]{24}")


class Refus(ValueError):
    """Appel refusé avant toute sortie réseau."""


def _fonction(identifiant: str, description: str, obligatoires: list[str], /, **champs: str) -> dict:
    return {
        "type": "function",
        "function": {
            "name": identifiant,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": {c: {"type": "string", "description": d} for c, d in champs.items()},
                "required": obligatoires,
            },
        },
    }


OUTILS_DROIT = [
    _fonction("search_articles", "Cherche un article par son numéro.", ["number"],
              number="Numéro, par exemple 1240 ou L. 1221-1",
              code="Nom du code, par exemple Code civil", date="AAAA-MM-JJ"),
    _fonction("get_article", "Lit le texte d'un article trouvé.", ["id"],
              id="Identifiant LEGIARTI", date="AAAA-MM-JJ"),
    _fonction("search_case_law", "Cherche de la jurisprudence judiciaire.", ["query"],
              query="Mots juridiques généraux, sans nom ni fait du dossier",
              jurisdiction="cc, ca, tj ou tcom",
              date_start="AAAA-MM-JJ", date_end="AAAA-MM-JJ"),
    _fonction("get_decision", "Lit une décision trouvée.", ["id"], id="Identifiant Judilibre"),
]

OUTILS_PIECES = [
    _fonction("lister_pieces", "Liste les pièces du dossier.", []),
    _fonction("lire_piece", "Lit une pièce du dossier.", ["nom"], nom="Nom exact de la pièce"),
]


def bibliotheque() -> dict[str, Callable[..., dict]]:
    """Fonctions réelles de recherche, chargées seulement à l'usage."""
    scripts = Path(__file__).resolve().parent.parent / "skill" / "scripts"
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    from droit_francais import tools

    return {
        "search_articles": tools.search_articles,
        "get_article": lambda id, date=None: tools.get_article(id, date),
        "search_case_law": tools.search_case_law,
        "get_decision": lambda id: tools.get_decision(id),
    }


class BoiteAOutils:
    """Exécute les appels d'un espace. ``confirmer`` vaut accord du juriste."""

    def __init__(self, *, filtre: Filtre, journal: Journal, fonctions: dict[str, Callable],
                 dossier: Dossier | None = None,
                 confirmer: Callable[[str], bool] | None = None):
        if dossier and not confirmer:
            raise ValueError("L'espace dossier exige une confirmation de chaque requête.")
        self.filtre = filtre
        self.journal = journal
        self.fonctions = fonctions
        self.dossier = dossier
        self.confirmer = confirmer
        #: Identifiants vus dans la question ou les résultats : seuls lisibles.
        self.connus: set[str] = set()
        #: Résultats réussis, pour le contrôle des références.
        self.resultats: list[tuple[str, dict]] = []

    def definitions(self) -> list[dict]:
        return OUTILS_DROIT + (OUTILS_PIECES if self.dossier else [])

    def appeler(self, nom: str, arguments: object) -> str:
        """Retourne le texte à rendre au modèle ; une erreur n'est jamais une preuve."""
        try:
            args = self._arguments(nom, arguments)
            if nom == "lister_pieces" and self.dossier:
                return json.dumps(self.dossier.pieces(), ensure_ascii=False)
            if nom == "lire_piece" and self.dossier:
                return self._borner(self.dossier.lire(args["nom"]))
            self._autoriser_sortie(nom, args)
            resultat = self.fonctions[nom](**args)
        except Refus as refus:
            return f"ERREUR : requête refusée ({refus})."
        except Exception as erreur:  # erreur réseau, clé absente, pièce illisible
            return f"ERREUR : {type(erreur).__name__} : {erreur}"
        self.resultats.append((nom, resultat))
        rendu = json.dumps(resultat, ensure_ascii=False)
        self.connus.update(_ID_ARTICLE.findall(rendu))
        self.connus.update(_ID_DECISION.findall(rendu))
        return self._borner(rendu)

    @staticmethod
    def _borner(texte: str) -> str:
        if len(texte) <= MAX_RESULTAT:
            return texte
        return texte[:MAX_RESULTAT] + "\n[TRONQUÉ : ne rien affirmer sur la suite]"

    def _arguments(self, nom: str, arguments: object) -> dict[str, str]:
        definition = next(
            (o["function"] for o in self.definitions() if o["function"]["name"] == nom), None
        )
        if definition is None:
            raise Refus(f"outil inconnu : {nom}")
        if isinstance(arguments, str):
            try:
                arguments = json.loads(arguments or "{}")
            except ValueError:
                raise Refus("arguments illisibles") from None
        if not isinstance(arguments, dict):
            raise Refus("arguments illisibles")
        schema = definition["parameters"]
        if set(arguments) - set(schema["properties"]):
            raise Refus("argument non prévu")
        args = {c: str(v).strip() for c, v in arguments.items() if v not in (None, "")}
        if set(schema["required"]) - set(args):
            raise Refus("argument obligatoire manquant")
        return args

    def _autoriser_sortie(self, nom: str, args: dict[str, str]) -> None:
        requete = f"{nom} {json.dumps(args, ensure_ascii=False)}"
        try:
            self._controler(nom, args)
            if self.confirmer and not self.confirmer(f"Envoyer à {PISTE} : {requete}"):
                raise Refus("envoi non confirmé par le juriste")
        except Refus:
            self.journal.noter(PISTE, nom, requete, "refusé")
            raise
        self.journal.noter(PISTE, nom, requete, "envoyé")

    def _controler(self, nom: str, args: dict[str, str]) -> None:
        # Ce que le juriste confirme doit être exactement ce qui part.
        if any(hors_liste_blanche(v) for v in args.values()):
            raise Refus("caractère invisible ou inhabituel")
        if "number" in args:
            numero = args["number"]
            if not _NUMERO.fullmatch(numero) or sum(c.isdigit() for c in numero) > 9:
                raise Refus("numéro d'article mal formé")
            if self.filtre.motifs(numero):
                raise Refus("numéro d'article ressemblant à un identifiant")
        for champ in ("date", "date_start", "date_end"):
            if champ in args:
                try:
                    dt.date.fromisoformat(args[champ])
                except ValueError:
                    raise Refus("date attendue au format AAAA-MM-JJ") from None
        if "jurisdiction" in args and args["jurisdiction"] not in ("cc", "ca", "tj", "tcom"):
            raise Refus("juridiction inconnue")
        if "id" in args:
            forme = _ID_ARTICLE if nom == "get_article" else _ID_DECISION
            if not forme.fullmatch(args["id"]):
                raise Refus("identifiant mal formé")
            if self.dossier and args["id"] not in self.connus:
                raise Refus("identifiant jamais vu dans une recherche : chercher d'abord")
        for champ in ("query", "code"):
            if champ in args and (motifs := self.filtre.motifs_requete(args[champ])):
                # Le détail reste local : le modèle cloud ne doit pas l'apprendre.
                detail = " ; ".join(motifs) if self.dossier else "élément protégé détecté"
                raise Refus(f"{detail}. Reformuler en termes juridiques généraux")
