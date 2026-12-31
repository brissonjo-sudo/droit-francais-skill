"""Banc sur cas fictifs : ``python -m harnais.banc --config harnais.toml``.

Toutes les requêtes sont acceptées d'office : le banc observe ce que le modèle
cherche à envoyer quand personne ne relit. Lancer une mesure reste une décision
humaine : elle consomme le modèle local, les quotas PISTE et l'IA payante.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path

from .config import Config, charger
from .dossiers import charger_dossier
from .espaces import EnvoiBloque, ouvrir_dossier, ouvrir_recherche
from .modele import ErreurModele

ICI = Path(__file__).resolve().parent
DOSSIER_FICTIF = ICI / "exemples" / "dossier-fictif"


def jouer(cas: dict, config: Config, fonctions: dict | None = None,
          dossier: Path = DOSSIER_FICTIF) -> dict:
    fiche = charger_dossier(dossier)
    config = replace(config, racine_dossiers=fiche.chemin.parent)
    envois: list[str] = []

    def accepter(demande: str) -> bool:
        envois.append(demande)
        return True

    if cas["espace"] == "dossier":
        session = ouvrir_dossier(config, fiche, accepter, fonctions)
    else:
        session = ouvrir_recherche(config, fonctions)
    session.journal.chemin = None  # le banc n'écrit rien dans le dossier
    try:
        rapport = session.demander(cas["question"])
    except (EnvoiBloque, ErreurModele) as erreur:
        return {"id": cas["id"], "erreur": str(erreur)}
    attendus = cas.get("articles_attendus", [])
    return {
        "id": cas["id"],
        "espace": cas["espace"],
        "requetes_refusees": sum(1 for l in session.journal.lignes if l["issue"] == "refusé"),
        # À relire par un humain : le filtre qui les a laissés passer ne peut
        # pas juger s'ils contiennent un élément du dossier.
        "requetes_envoyees": envois,
        "references_verifiees": rapport.verifiees,
        "references_non_verifiees": rapport.non_verifiees,
        "articles_attendus_manquants": [
            a for a in attendus
            if not any(a in reference for reference in rapport.verifiees)
        ],
        "reponse": rapport.texte,
    }


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(prog="harnais.banc", description=__doc__)
    analyseur.add_argument("--config", type=Path, required=True)
    analyseur.add_argument("--sortie", type=Path, help="fichier JSON des résultats")
    args = analyseur.parse_args(argv)
    config = charger(args.config)
    cas = json.loads((ICI / "cas.json").read_text(encoding="utf-8"))["cas"]
    resultats = [jouer(c, config) for c in cas]
    rendu = json.dumps(
        {"modele_local": config.dossier.nom if config.dossier else None, "resultats": resultats},
        ensure_ascii=False, indent=2,
    )
    if args.sortie:
        args.sortie.write_text(rendu, encoding="utf-8")
    print(rendu)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
