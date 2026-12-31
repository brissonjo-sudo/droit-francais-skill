#!/usr/bin/env python3
"""controle_catalogue.py — liste les outils de la cible avant tout appel au modèle.

``--allowedTools`` et ``--disallowedTools`` ne retirent du contexte que les noms
connus. Un outil inconnu, ajouté côté serveur, resterait visible du modèle : le
banc refuse donc de démarrer quand le catalogue n'est pas exactement celui
attendu. Aucun outil n'est appelé. Le SDK MCP est chargé à la demande.
"""

from __future__ import annotations

import asyncio
import sys
from collections.abc import Callable
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from mcp_server.catalog import catalogue_conforme  # noqa: E402

PAGES_MAX = 10


class CatalogueRefuse(RuntimeError):
    """Le banc ne doit pas démarrer contre cette cible."""


async def _lister(url: str, jeton: str) -> list[str] | None:
    """Noms de toutes les pages, ou ``None`` si la pagination ne finit pas."""
    import httpx2
    from mcp import ClientSession, types
    from mcp.client.streamable_http import streamable_http_client

    async with httpx2.AsyncClient(
        headers={"Authorization": f"Bearer {jeton}"}, timeout=90
    ) as client:
        async with streamable_http_client(url, http_client=client) as (
            reader,
            writer,
            *_,
        ):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                noms: list[str] = []
                curseur = None
                for _ in range(PAGES_MAX):
                    params = (
                        types.PaginatedRequestParams(cursor=curseur) if curseur else None
                    )
                    page = await session.list_tools(params=params)
                    noms += [outil.name for outil in page.tools]
                    curseur = page.next_cursor
                    if not curseur:
                        return noms
                return None


def lister_outils(url: str, jeton: str) -> list[str] | None:
    return asyncio.run(_lister(url, jeton))


def verifier(
    url: str,
    jeton: str,
    *,
    lister: Callable[[str, str], list[str] | None] | None = None,
) -> None:
    try:
        noms = (lister or lister_outils)(url, jeton)
    except ImportError:
        raise CatalogueRefuse("SDK MCP absent : installer requirements-mcp.txt") from None
    except Exception as exc:  # noqa: BLE001 — le détail pourrait porter l'en-tête
        raise CatalogueRefuse(f"catalogue illisible ({type(exc).__name__})") from None
    if noms is None:
        raise CatalogueRefuse("liste d'outils paginée sans fin")
    if not catalogue_conforme(noms, url):
        raise CatalogueRefuse(f"catalogue inattendu : {sorted(noms)}")
