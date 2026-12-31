"""Journal des sorties : quoi, vers où, quand. Jamais le contenu."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path


class Journal:
    def __init__(self, chemin: Path | None, espace: str):
        self.chemin = chemin
        self.espace = espace
        self.lignes: list[dict] = []

    def noter(self, destination: str, action: str, contenu: str, issue: str) -> None:
        ligne = {
            "date": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            "espace": self.espace,
            "destination": destination,
            "action": action,
            "taille": len(contenu),
            "empreinte": hashlib.sha256(contenu.encode("utf-8")).hexdigest()[:16],
            "issue": issue,
        }
        self.lignes.append(ligne)
        if self.chemin:
            with self.chemin.open("a", encoding="utf-8") as fichier:
                fichier.write(json.dumps(ligne, ensure_ascii=False) + "\n")
