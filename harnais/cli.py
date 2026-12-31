"""Ligne de commande : ``python -m harnais {recherche,dossier CHEMIN}``."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import ErreurConfig, charger
from .dossiers import charger_dossier
from .espaces import EnvoiBloque, ouvrir_dossier, ouvrir_recherche
from .modele import ErreurModele


def _net(texte: str) -> str:
    """Retire les codes de contrôle qu'une pièce ou un modèle pourrait injecter."""
    return "".join(c for c in texte if c in "\n\t" or c.isprintable())


def _vider_saisie() -> None:
    """Un « o » tapé ou collé avant l'affichage ne vaut pas accord."""
    if not sys.stdin.isatty():
        return
    try:
        import termios

        termios.tcflush(sys.stdin, termios.TCIFLUSH)
    except ImportError:  # Windows
        import msvcrt

        while msvcrt.kbhit():
            msvcrt.getwch()


def _confirmer(demande: str) -> bool:
    print(end="", flush=True)
    _vider_saisie()
    return input(f"\n{_net(demande)}\nAccepter ? [o/N] ").strip().lower() == "o"


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(prog="harnais", description=__doc__)
    analyseur.add_argument("--config", type=Path, default=Path("harnais.toml"))
    commandes = analyseur.add_subparsers(dest="commande", required=True)
    commandes.add_parser("recherche", help="question sans lien avec un dossier (cloud)")
    local = commandes.add_parser("dossier", help="travail sur un dossier (modèle local)")
    local.add_argument("chemin", type=Path)
    args = analyseur.parse_args(argv)

    try:
        config = charger(args.config)
        if args.commande == "dossier":
            dossier = charger_dossier(args.chemin)
            session = ouvrir_dossier(config, dossier, _confirmer)
            titre = f"DOSSIER {dossier.nom} : modèle local {config.dossier.nom}"
        else:
            session = ouvrir_recherche(config)
            titre = (f"RECHERCHE GÉNÉRALE : modèle CLOUD {config.recherche.nom}. "
                     f"Aucun élément de dossier ({session.termes_proteges} terme(s) protégé(s)).")
    except (ErreurConfig, OSError, KeyError, ValueError) as erreur:
        print(f"Configuration refusée : {erreur}")
        return 2

    print(f"{titre}\nLigne vide pour quitter.")
    while True:
        try:
            question = input("\n> ").strip()
            if not question:
                return 0
            rapport = session.demander(question)
        except (EOFError, KeyboardInterrupt):
            return 0
        except (EnvoiBloque, ErreurModele) as erreur:
            print(_net(str(erreur)))
            continue
        print(f"\n{_net(rapport.texte)}\n\n{_net(rapport.resume())}")
