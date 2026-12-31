#!/usr/bin/env python3
"""Catalogue des outils MCP publiés — source unique du dépôt.

Le nom des outils apparaissait dans quatre fichiers indépendants : le serveur,
la sonde HTTP, le contrôle du socle plugin et les tests de protocole. Ajouter
ou renommer un outil demandait quatre éditions cohérentes, sans garde-fou.

Ce module ne dépend que de la bibliothèque standard : `tests/check_plugin.py`
peut l'importer sans installer le SDK MCP. L'accord entre ce catalogue et les
outils réellement enregistrés par `mcp_server/server.py` est vérifié par le
test de protocole stdio de `tests/test_mcp_app.py`.
"""
from __future__ import annotations

from collections.abc import Iterable
from urllib.parse import urlsplit

#: Outils annoncés au client, dans l'ordre de déclaration du serveur.
TOOL_NAMES: tuple[str, ...] = (
    "search",
    "fetch",
    "search_articles",
    "get_article",
    "get_article_history",
    "search_texts",
    "search_case_law",
    "get_decision",
    "search_admin_case_law",
    "search_constitutional_decisions",
    "search_financial_case_law",
    "get_section",
    "get_text",
)

#: Outils de gestion du compte, ajoutés par le seul service à clés personnelles
#: (mode ``account``, ``mcp_server/compte.py``). Ils ne lisent aucune source.
ACCOUNT_TOOL_NAMES: frozenset[str] = frozenset(
    {"configurer_cles_piste", "oublier_cles_piste"}
)

#: Même contrat, sous la forme attendue par les comparaisons d'ensembles.
EXPECTED_TOOLS: frozenset[str] = frozenset(TOOL_NAMES)

#: Hôte du service public à clés personnelles : le seul où les outils de compte
#: sont obligatoires, et où un jeton machine à machine ne sert à rien.
HOTE_PONT = "droit-francais-pont.onrender.com"


def vise_le_pont(url: str) -> bool:
    return (urlsplit(url).hostname or "").rstrip(".") == HOTE_PONT


def catalogue_conforme(noms: Iterable[str], url: str) -> bool:
    """Catalogue exact de la cible, sans outil en plus, en moins ou en double.

    Sur le pont : les lectures et les deux outils de compte. Ailleurs : les
    lectures, avec ou sans les deux outils de compte.
    """
    recus = list(noms)
    uniques = frozenset(recus)
    if len(recus) != len(uniques):
        return False
    if uniques == EXPECTED_TOOLS | ACCOUNT_TOOL_NAMES:
        return True
    return uniques == EXPECTED_TOOLS and not vise_le_pont(url)
