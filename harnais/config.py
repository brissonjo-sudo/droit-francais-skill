"""Configuration et garde-fous sur les destinations.

Règle : l'espace « dossier » ne parle qu'à une machine locale ou du cabinet.
Le contrôle est fait par le code, pas par la consigne donnée au modèle.
"""

from __future__ import annotations

import ipaddress
import os
import tomllib
import urllib.parse
from dataclasses import dataclass
from pathlib import Path


class ErreurConfig(ValueError):
    """Configuration refusée : on s'arrête plutôt que de deviner."""


@dataclass(frozen=True)
class Modele:
    url: str
    nom: str
    local: bool
    cle_env: str = ""
    delai: int = 600

    def cle(self) -> str:
        return os.environ.get(self.cle_env, "") if self.cle_env else ""


@dataclass(frozen=True)
class Config:
    dossier: Modele | None
    recherche: Modele | None
    racine_dossiers: Path | None
    journal_recherche: Path


def _decoupe(url: str) -> tuple[str, str]:
    morceaux = urllib.parse.urlsplit(url)
    if morceaux.scheme not in ("http", "https") or not morceaux.hostname:
        raise ErreurConfig(f"URL de modèle invalide : {url!r}")
    if morceaux.username or morceaux.password:
        raise ErreurConfig("Aucun identifiant ne doit figurer dans l'URL.")
    return morceaux.scheme, morceaux.hostname


def verifier_local(url: str, nom: str, hotes_cabinet: list[str]) -> None:
    """Refuse tout modèle « dossier » qui sortirait de la machine ou du cabinet."""
    schema, hote = _decoupe(url)
    nom = nom.strip()
    # Ollama relaie les modèles « cloud » depuis l'adresse locale : le contrôle
    # d'adresse ne suffit donc pas, le nom du modèle est vérifié aussi.
    if nom.lower().endswith((":cloud", "-cloud")):
        raise ErreurConfig(f"Modèle distant refusé pour l'espace dossier : {nom!r}")
    if hote == "localhost":
        return
    try:
        adresse = ipaddress.ip_address(hote)
    except ValueError:
        raise ErreurConfig(
            f"Espace dossier : utiliser localhost ou une adresse IP, pas un nom ({hote!r})."
        ) from None
    if adresse.is_loopback:
        return
    declares = {ipaddress.ip_address(h) for h in hotes_cabinet}
    if adresse in declares and adresse.is_private:
        if schema != "https":
            raise ErreurConfig("Un serveur du cabinet doit être joint en https.")
        return
    raise ErreurConfig(f"Espace dossier : destination non locale refusée ({hote}).")


def _modele(section: dict, *, local: bool) -> Modele:
    if "cle" in section or "api_key" in section:
        raise ErreurConfig("Pas de clé dans le fichier : indiquer « cle_env ».")
    url = str(section.get("url", "")).rstrip("/")
    nom = str(section.get("modele", "")).strip()
    if not nom:
        raise ErreurConfig("« modele » est obligatoire.")
    if local:
        verifier_local(url, nom, list(section.get("hotes_cabinet", [])))
    elif _decoupe(url)[0] != "https":
        raise ErreurConfig("Le modèle de l'espace recherche doit être joint en https.")
    return Modele(
        url=url,
        nom=nom,
        local=local,
        cle_env=str(section.get("cle_env", "")),
        delai=int(section.get("delai_secondes", 600)),
    )


def charger(chemin: Path) -> Config:
    donnees = tomllib.loads(Path(chemin).read_text(encoding="utf-8"))
    base = Path(chemin).resolve().parent
    general = donnees.get("general", {})
    racine = general.get("racine_dossiers")
    if "recherche" in donnees and not racine:
        raise ErreurConfig(
            "« racine_dossiers » est obligatoire : ses termes protègent l'espace recherche."
        )
    return Config(
        dossier=_modele(donnees["dossier"], local=True) if "dossier" in donnees else None,
        recherche=_modele(donnees["recherche"], local=False) if "recherche" in donnees else None,
        racine_dossiers=(base / racine).resolve() if racine else None,
        journal_recherche=base / general.get("journal_recherche", "journal-recherche.jsonl"),
    )
