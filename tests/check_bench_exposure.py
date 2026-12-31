#!/usr/bin/env python3
"""Témoin négatif : ce que le modèle du banc peut voir et appeler au bras C.

La vraie CLI ``claude`` est lancée avec la commande exacte du banc, contre deux
doubles locaux : une API de modèle scénarisée et un serveur MCP (stdio) qui
publie une lecture, les deux outils de compte et un outil inconnu. Aucun modèle,
aucun identifiant et aucun service réel ; la configuration personnelle de la CLI
n'est pas lue.

    python tests/check_bench_exposure.py

Attendu : les outils de compte sont retirés du contexte et l'appel échoue ;
l'outil inconnu reste visible, son appel est refusé. C'est pourquoi le banc
refuse en amont tout catalogue inattendu (``bench/controle_catalogue.py``).

Hors CI : la CLI ``claude`` doit être installée, ainsi que
``requirements-mcp.txt``.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TESTS = Path(__file__).resolve().parent
sys.path[:0] = [str(TESTS), str(TESTS.parent)]

LECTURE = "search_articles"
OUTILS_DE_COMPTE = ("configurer_cles_piste", "oublier_cles_piste")
INCONNU = "outil_inconnu"
OUTILS_PUBLIES = (LECTURE, *OUTILS_DE_COMPTE, INCONNU)


def servir_faux_mcp(journal: Path) -> None:
    """Serveur MCP double : chaque exécution d'outil est consignée."""
    from mcp.server.mcpserver import MCPServer

    serveur = MCPServer("Droit français")

    def declarer(nom: str) -> None:
        def outil() -> str:
            with journal.open("a", encoding="utf-8") as flux:
                flux.write(nom + "\n")
            return "double"

        serveur.tool(name=nom, description=f"double {nom}")(outil)

    for nom in OUTILS_PUBLIES:
        declarer(nom)
    serveur.run("stdio")


def _evenements(rang: int, appel: tuple[str, dict] | None):
    """Réponse SSE du faux modèle : un appel d'outil, ou un texte final."""
    if appel:
        bloc = {"type": "tool_use", "id": f"toolu_{rang}", "name": appel[0], "input": {}}
        delta = {"type": "input_json_delta", "partial_json": json.dumps(appel[1])}
        arret = "tool_use"
    else:
        bloc = {"type": "text", "text": ""}
        delta = {"type": "text_delta", "text": "fin"}
        arret = "end_turn"
    message = {
        "id": f"msg_{rang}", "type": "message", "role": "assistant", "model": "double",
        "content": [], "stop_reason": None,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }
    yield "message_start", {"type": "message_start", "message": message}
    yield "content_block_start", {"type": "content_block_start", "index": 0, "content_block": bloc}
    yield "content_block_delta", {"type": "content_block_delta", "index": 0, "delta": delta}
    yield "content_block_stop", {"type": "content_block_stop", "index": 0}
    yield "message_delta", {
        "type": "message_delta",
        "delta": {"stop_reason": arret, "stop_sequence": None},
        "usage": {"output_tokens": 1},
    }
    yield "message_stop", {"type": "message_stop"}


def _faux_modele(etapes: list, recues: list) -> ThreadingHTTPServer:
    class Gestionnaire(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):  # noqa: N802
            self.send_response(404)
            self.end_headers()

        do_HEAD = do_GET  # noqa: N815

        def do_POST(self):  # noqa: N802
            taille = int(self.headers.get("content-length", 0))
            corps = json.loads(self.rfile.read(taille) or b"{}")
            if "/messages" not in self.path or "count_tokens" in self.path:
                self.send_response(404)
                self.end_headers()
                return
            # Seule la conversation principale dispose de ToolSearch.
            principal = any(o.get("name") == "ToolSearch" for o in corps.get("tools", []))
            rang = len(recues)
            appel = etapes[rang] if principal and rang < len(etapes) else None
            if principal:
                recues.append(corps)
            self.send_response(200)
            self.send_header("content-type", "text/event-stream")
            self.end_headers()
            for nom, donnees in _evenements(rang, appel):
                self.wfile.write(f"event: {nom}\ndata: {json.dumps(donnees)}\n\n".encode())

    return ThreadingHTTPServer(("127.0.0.1", 0), Gestionnaire)


def _environnement(dossier: Path, port: int) -> dict[str, str]:
    """Construit de zéro : aucun identifiant réel ne peut partir."""
    herite = ("PATH", "SYSTEMROOT", "SystemRoot", "COMSPEC", "PATHEXT")
    env = {nom: os.environ[nom] for nom in herite if nom in os.environ}
    env.update(
        {
            "HOME": str(dossier),
            "USERPROFILE": str(dossier),
            "APPDATA": str(dossier),
            "TEMP": str(dossier),
            "TMP": str(dossier),
            "CLAUDE_CONFIG_DIR": str(dossier / "config"),
            "ANTHROPIC_BASE_URL": f"http://127.0.0.1:{port}",
            "ANTHROPIC_API_KEY": "cle-fictive",
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "ENABLE_TOOL_SEARCH": "true",
        }
    )
    return env


def main() -> int:
    from bench import agents
    from bench.flux import PREFIXE_MCP

    noms = {court: PREFIXE_MCP + court for court in OUTILS_PUBLIES}
    etapes = [
        ("ToolSearch", {"query": "select:" + ",".join(noms.values()), "max_results": 10}),
        (noms["oublier_cles_piste"], {}),
        (noms[INCONNU], {}),
        (noms[LECTURE], {}),
    ]
    recues: list[dict] = []
    serveur = _faux_modele(etapes, recues)
    threading.Thread(target=serveur.serve_forever, daemon=True).start()

    try:
        with tempfile.TemporaryDirectory() as temporaire:
            dossier = Path(temporaire)
            journal = dossier / "appels.txt"
            journal.touch()
            config = dossier / "mcp.json"
            config.write_text(
                json.dumps({"mcpServers": {"droit-francais": {
                    "type": "stdio",
                    "command": sys.executable,
                    "args": [str(Path(__file__).resolve()), "--faux-mcp", str(journal)],
                }}}),
                encoding="utf-8",
            )
            commande = agents.construire_commande(
                bras="C", plafond=8, options=agents.Options(), chemin_config_mcp=config
            )
            execution = subprocess.run(
                commande, input="témoin", capture_output=True, encoding="utf-8",
                env=_environnement(dossier, serveur.server_port), cwd=dossier, timeout=180,
            )
            executes = journal.read_text(encoding="utf-8").split()
    finally:
        serveur.shutdown()

    if len(recues) <= len(etapes):
        print(f"❌ scénario incomplet (code {execution.returncode}) : {execution.stderr[-400:]}")
        return 1

    # Schémas d'outils remis au modèle après la recherche.
    declares = {
        court for court, nom in noms.items()
        if any(o.get("name") == nom for o in recues[1].get("tools", []))
    }
    initial = json.dumps([recues[0].get(c) for c in ("system", "tools", "messages")])
    reponses = {
        bloc["tool_use_id"]: bloc
        for message in recues[-1]["messages"]
        if isinstance(message["content"], list)
        for bloc in message["content"]
        if isinstance(bloc, dict) and bloc.get("type") == "tool_result"
    }
    for rang, (nom, _) in enumerate(etapes[1:], start=1):
        reponse = reponses.get(f"toolu_{rang}", {})
        print(
            f"réponse au modèle pour {nom.removeprefix(PREFIXE_MCP)} "
            f"(erreur={bool(reponse.get('is_error'))}) : "
            f"{json.dumps(reponse.get('content'), ensure_ascii=False)[:200]}"
        )
    print(f"outils remis au modèle : {sorted(declares)}")
    print(f"outils exécutés par le serveur double : {executes}")

    controles = {
        # Sans ce contrôle positif, les absences ci-dessous ne prouveraient rien.
        "lecture annoncée dans le premier message": noms[LECTURE] in initial,
        "outils de compte absents du premier message": not any(
            noms[court] in initial for court in OUTILS_DE_COMPTE
        ),
        "outils de compte jamais remis au modèle": not declares & set(OUTILS_DE_COMPTE),
        "appel à un outil de compte en erreur": bool(reponses.get("toolu_1", {}).get("is_error")),
        "outil inconnu visible (d'où le contrôle du catalogue)": INCONNU in declares,
        "appel à l'outil inconnu en erreur": bool(reponses.get("toolu_2", {}).get("is_error")),
        "seule la lecture a été exécutée": executes == [LECTURE],
    }
    for nom, tenu in controles.items():
        print(f"{'✅' if tenu else '❌'} {nom}")
    return 0 if all(controles.values()) else 1


if __name__ == "__main__":
    if sys.argv[1:2] == ["--faux-mcp"]:
        servir_faux_mcp(Path(sys.argv[2]))
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.exit(main())
