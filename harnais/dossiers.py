"""Lecture d'un dossier : ``dossier.toml`` et ses pièces en texte."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

from .config import ErreurConfig
from .filtre import normaliser

EXTENSIONS = (".txt", ".md")


@dataclass(frozen=True)
class Dossier:
    chemin: Path
    nom: str
    termes: list[str]

    def pieces(self) -> list[str]:
        racine = self.chemin / "pieces"
        if not racine.is_dir():
            return []
        return sorted(
            p.name for p in racine.iterdir()
            if p.suffix.lower() in EXTENSIONS and p.is_file() and not p.is_symlink()
        )

    def lire(self, nom: str) -> str:
        # Seuls les noms listés sont lisibles : aucun chemin fourni par le modèle.
        if nom not in self.pieces():
            raise ErreurConfig(f"Pièce inconnue : {nom!r}")
        return (self.chemin / "pieces" / nom).read_text(encoding="utf-8", errors="replace")


def charger_dossier(chemin: Path) -> Dossier:
    chemin = Path(chemin).resolve()
    fiche = chemin / "dossier.toml"
    if not fiche.is_file():
        raise ErreurConfig(f"Fiche absente : {fiche}")
    donnees = tomllib.loads(fiche.read_text(encoding="utf-8"))
    termes = [str(t).strip() for t in donnees.get("termes_interdits", []) if str(t).strip()]
    if not termes:
        raise ErreurConfig(
            "« termes_interdits » est vide : déclarer au moins les noms des parties."
        )
    if any(not normaliser(t) for t in termes):
        raise ErreurConfig(f"Terme illisible pour le filtre dans {fiche}.")
    return Dossier(chemin=chemin, nom=str(donnees.get("nom", chemin.name)), termes=termes)


def termes_de_tous(racine: Path | None) -> list[str]:
    """Termes de tous les dossiers, pour protéger l'espace recherche."""
    if not racine:
        return []
    if not racine.is_dir():
        raise ErreurConfig(f"Racine des dossiers introuvable : {racine}")
    termes: list[str] = []
    for fiche in sorted(racine.rglob("dossier.toml")):
        termes += charger_dossier(fiche.parent).termes
    return termes
