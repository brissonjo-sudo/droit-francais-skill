"""Client minimal d'une API compatible OpenAI (Ollama, llama.cpp, vLLM, Mistral...).

Aucune redirection n'est suivie, et un modèle local est joint sans mandataire :
une variable HTTP_PROXY ne doit pas détourner une pièce de dossier.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request

from .config import ErreurConfig, Modele

MAX_REPONSE = 10_000_000


class ErreurModele(RuntimeError):
    pass


class _SansRedirection(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Client:
    def __init__(self, modele: Modele):
        self.modele = modele
        gestionnaires: list = [_SansRedirection()]
        if modele.local:
            gestionnaires.append(urllib.request.ProxyHandler({}))
        self._ouvreur = urllib.request.build_opener(*gestionnaires)

    def converser(self, messages: list[dict], outils: list[dict]) -> dict:
        corps = {"model": self.modele.nom, "messages": messages, "temperature": 0.1}
        if outils:
            corps["tools"] = outils
        entetes = {"Content-Type": "application/json"}
        if cle := self.modele.cle():
            entetes["Authorization"] = f"Bearer {cle}"
        requete = urllib.request.Request(
            f"{self.modele.url}/chat/completions",
            data=json.dumps(corps).encode("utf-8"),
            headers=entetes,
        )
        try:
            with self._ouvreur.open(requete, timeout=self.modele.delai) as reponse:
                brut = reponse.read(MAX_REPONSE + 1)
        except urllib.error.HTTPError as erreur:
            raise ErreurModele(f"Le modèle a répondu {erreur.code}.") from None
        except OSError as erreur:
            raise ErreurModele(f"Modèle injoignable : {erreur}") from None
        if len(brut) > MAX_REPONSE:
            raise ErreurModele("Réponse du modèle trop volumineuse.")
        try:
            message = json.loads(brut)["choices"][0]["message"]
        except (ValueError, KeyError, IndexError, TypeError):
            message = None
        if not isinstance(message, dict):
            raise ErreurModele("Réponse du modèle illisible.")
        return message


def verifier_service(modele: Modele) -> None:
    """Refuse un modèle qu'Ollama relaie vers une machine distante.

    Ollama l'indique sur ``/api/show``. Un autre serveur local ne répond pas à
    cette route : seul un pare-feu prouve alors qu'il ne relaie rien.
    """
    requete = urllib.request.Request(
        modele.url.removesuffix("/v1") + "/api/show",
        data=json.dumps({"model": modele.nom}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
    )
    ouvreur = urllib.request.build_opener(_SansRedirection(), urllib.request.ProxyHandler({}))
    try:
        with ouvreur.open(requete, timeout=10) as reponse:
            fiche = json.loads(reponse.read(MAX_REPONSE))
    except (OSError, ValueError):
        return
    if isinstance(fiche, dict) and (fiche.get("remote_host") or fiche.get("remote_model")):
        raise ErreurConfig(f"Modèle distant refusé pour l'espace dossier : {modele.nom!r}")
