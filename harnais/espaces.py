"""Les deux espaces. Aucune fonction ne fait passer un historique de l'un à l'autre."""

from __future__ import annotations

from typing import Callable

from .config import Config, ErreurConfig
from .consignes import NOYAU
from .dossiers import Dossier, termes_de_tous
from .filtre import Filtre
from .journal import Journal
from .modele import Client, verifier_service
from .outils import BoiteAOutils, bibliotheque
from .verificateur import Rapport, verifier

MAX_TOURS = 8


class EnvoiBloque(ValueError):
    """Le message ne part pas vers le cloud."""


class Session:
    """Conversation d'un espace, en mémoire seulement."""

    def __init__(self, client, outils: BoiteAOutils, *,
                 filtre_message: Filtre | None = None, journal: Journal):
        self.client = client
        self.outils = outils
        self.filtre_message = filtre_message
        self.journal = journal
        self.termes_proteges = 0
        self.messages: list[dict] = [{"role": "system", "content": NOYAU}]

    def demander(self, question: str) -> Rapport:
        if self.filtre_message and (motifs := self.filtre_message.motifs(question)):
            self.journal.noter("cloud", "message", question, "bloqué")
            raise EnvoiBloque(
                "Message non envoyé (" + " ; ".join(motifs) + "). "
                "Traiter cette question dans l'espace dossier."
            )
        depart = len(self.messages)
        self.messages.append({"role": "user", "content": question})
        self.outils.connus.update(
            mot.strip(".,;:()«»") for mot in question.split() if mot.startswith("LEGIARTI")
        )
        try:
            return self._boucle()
        except Exception:
            # Un tour interrompu ne laisse pas d'historique bancal.
            del self.messages[depart:]
            raise

    def _boucle(self) -> Rapport:
        destination = "modèle local" if self.client.modele.local else "cloud"
        for tour in range(MAX_TOURS + 1):
            # Dernier tour sans outils : le modèle doit conclure avec ce qu'il a lu.
            dernier = tour == MAX_TOURS
            definitions = [] if dernier else self.outils.definitions()
            self.journal.noter(destination, "conversation", str(self.messages), "envoyé")
            reponse = self.client.converser(self.messages, definitions)
            appels = [] if dernier else reponse.get("tool_calls") or []
            contenu = reponse.get("content") or ""
            if dernier and not contenu:
                contenu = "Recherche interrompue : trop d'appels d'outils sans conclusion."
            message = {"role": "assistant", "content": contenu}
            if appels:
                message["tool_calls"] = appels
            self.messages.append(message)
            if not appels:
                return verifier(contenu, self.outils.resultats)
            for appel in appels:
                fonction = appel.get("function", {})
                self.messages.append({
                    "role": "tool",
                    "tool_call_id": appel.get("id", ""),
                    "content": self.outils.appeler(fonction.get("name", ""),
                                                   fonction.get("arguments")),
                })
        raise AssertionError("le dernier tour répond toujours")


def ouvrir_dossier(config: Config, dossier: Dossier, confirmer: Callable[[str], bool],
                   fonctions: dict | None = None) -> Session:
    if not config.dossier:
        raise ErreurConfig("Section [dossier] absente de la configuration.")
    racine = config.racine_dossiers
    if config.recherche and not (racine and dossier.chemin.is_relative_to(racine)):
        # Sinon ses termes ne protégeraient pas l'espace recherche.
        raise ErreurConfig("Ce dossier doit être rangé dans « racine_dossiers ».")
    verifier_service(config.dossier)
    journal = Journal(dossier.chemin / "journal.jsonl", "dossier")
    outils = BoiteAOutils(
        filtre=Filtre(dossier.termes), journal=journal, dossier=dossier,
        confirmer=confirmer, fonctions=fonctions or bibliotheque(),
    )
    return Session(Client(config.dossier), outils, journal=journal)


def ouvrir_recherche(config: Config, fonctions: dict | None = None) -> Session:
    if not config.recherche:
        raise ErreurConfig("Section [recherche] absente de la configuration.")
    if not config.racine_dossiers:
        raise ErreurConfig("« racine_dossiers » est obligatoire pour l'espace recherche.")
    termes = termes_de_tous(config.racine_dossiers)
    filtre = Filtre(termes)
    journal = Journal(config.journal_recherche, "recherche")
    outils = BoiteAOutils(filtre=filtre, journal=journal, fonctions=fonctions or bibliotheque())
    session = Session(Client(config.recherche), outils, filtre_message=filtre, journal=journal)
    session.termes_proteges = len(termes)
    return session
