#!/usr/bin/env python3
"""agents.py — exécution d'un cas par un agent réel, en headless.

Les backends natifs pilotent les CLI réelles. Gemini REST v2 est un moteur
distinct, explicitement sélectionné. Son reçu de qualification technique
et sa revue humaine sont requis avant le gel d'une campagne gratuite.

Quatre bras :

===== ===================================== ==========================
Bras  Prompt système                        Outils
===== ===================================== ==========================
A     neutre (`prompts/bras-A.md`)          aucun
B     `skill/SKILL.md` + préambule B        aucun
C     `skill/SKILL.md` + préambule C        MCP `droit-francais` seul
D     neutre                               même MCP que C
===== ===================================== ==========================

Options relevées sur la CLI 2.1.133 de ce poste (`claude --help` et runs
réels) :

- ``--system-prompt-file`` / ``--append-system-prompt-file`` — **obligatoires**
  ici : `skill/SKILL.md` pèse ~47 ko, très au-delà de la limite d'une ligne de
  commande Windows (32 767 caractères).
- ``--tools ""`` — vérifié : l'événement `init` passe de 24 outils à `[]`.
  C'est ce qui rend les bras A et B honnêtes ; sans lui, la CLI conserve
  WebFetch et WebSearch et le « sans outils » n'en est pas un.
- ``--tools ToolSearch`` sur le bras C — **et non `--tools ""`**. Les outils
  MCP sont *différés* : ils n'apparaissent pas dans `init.tools` et ne sont
  atteignables qu'après un appel à `ToolSearch`. Avec `--tools ""`, le modèle
  n'a aucun moyen de les découvrir et le bras C mesure un bras sans outils.
  Vérifié : `--tools ""` → zéro appel ; `--tools ToolSearch` +
  ``--allowedTools "mcp__droit-francais__*"`` → `ToolSearch` puis
  `mcp__droit-francais__search_articles`, identifiant réel récupéré.
- ``init.mcp_servers`` est **toujours vide** sur cette version, y compris
  quand le connecteur répond. Ce champ ne peut donc pas servir à conclure
  qu'un serveur est injoignable — voir `_classer`.
- ``--setting-sources ""`` — vérifié : retire les skills et réglages du poste.
  Sans cela, le skill `recherche-juridique` installé chez l'utilisateur et son
  `CLAUDE.md` global contamineraient le bras A, censé mesurer un modèle nu.
- ``--no-session-persistence``, ``--strict-mcp-config``, ``--allowedTools``,
  ``--disallowedTools``, ``--mcp-config`` — acceptées.
- ``--fallback-model`` : **jamais employée**. Un basculement silencieux de
  modèle rendrait deux baselines incomparables sans que rien ne le signale.

Le jeton d'accès ne transite **que** par l'environnement du sous-processus :
jamais en argument de ligne de commande (visible dans la liste des processus),
jamais dans un fichier commité.

Le socle utilise la stdlib ; le prototype REST charge à la demande le SDK
MCP et les données de fuseau des dépendances du harnais.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from bench.flux import PREFIXE_MCP, Trace, analyser
from bench.contexte import ContexteExecution

RACINE = Path(__file__).resolve().parent.parent.parent
if str(RACINE) not in sys.path:
    sys.path.insert(0, str(RACINE))

from mcp_server.catalog import ACCOUNT_TOOL_NAMES, TOOL_NAMES  # noqa: E402

PROMPTS = Path(__file__).resolve().parent / "prompts"
SKILL = RACINE / "skill" / "SKILL.md"

BRAS_SANS_OUTIL = ("A", "B")
BRAS_AVEC_OUTILS = ("C", "D")

# Seules lectures juridiques autorisées aux bras C et D. Les outils de compte du
# pont, dont un détruit des données, sont refusés et retirés du contexte.
OUTILS_MCP_AUTORISES = tuple(PREFIXE_MCP + nom for nom in TOOL_NAMES)
OUTILS_MCP_REFUSES = tuple(PREFIXE_MCP + nom for nom in sorted(ACCOUNT_TOOL_NAMES))

# Seul outil intégré laissé au bras C : sans lui, les outils MCP — différés —
# resteraient hors d'atteinte. Il ne donne accès ni au disque ni au web.
OUTIL_DECOUVERTE = "ToolSearch"

# Outils intégrés explicitement refusés sur le bras C. `--tools ""` les
# désactive déjà ; la liste est une seconde barrière, au cas où une version
# ultérieure de la CLI changerait la sémantique de `--tools`.
OUTILS_REFUSES = (
    "WebFetch",
    "WebSearch",
    "Bash",
    "Edit",
    "Write",
    "Read",
    "Glob",
    "Grep",
    "Task",
    "Skill",
)


@dataclass
class Options:
    """Réglages d'exécution partagés par tous les cas d'un run."""

    modele: str = "sonnet"
    url_mcp: str = "https://droit-francais-pont.onrender.com/mcp"
    timeout_s: float = 300
    executable: str | None = None
    interpreteur_python: str | None = None
    mcp_local: bool = False
    marge_tours: int = 2
    garder_flux: bool = False
    abonnement_seul: bool = False
    effort: str = "defaut_cli"
    fournir_references: bool = False
    methode_experimentale: str | None = None
    moteur: str = "cli-native"
    gemini_registre: str | None = None
    gemini_profil: str | None = None
    contexte: ContexteExecution | None = None
    # Banc exploratoire seulement : accepte un flux natif muet sur le modèle
    # et garde le modèle demandé. La campagne ne l'active jamais.
    modele_non_atteste: bool = False
    # Banc exploratoire seulement : Gemini CLI par GEMINI_API_KEY au lieu de
    # l'OAuth personnel. La clé passe par l'environnement, jamais par argv.
    gemini_cle_api: bool = False


@dataclass
class Execution:
    """Résultat brut d'un run, avant tout verdict."""

    trace: Trace
    flux_brut: str
    code_retour: int
    erreur: str = ""
    statut: str = "ok"  # "ok" | "infra_error"
    motif_infra: str = ""
    categorie_infra: str = ""
    exposition_modele: bool = True
    statut_http: int | None = None


class Agent(Protocol):
    """Contrat d'un backend d'exécution."""

    nom: str

    def executer(self, *, prompt: str, bras: str, plafond: int, options: Options) -> Execution:
        ...


def chemin_executable(options: Options) -> str:
    """Résout la CLI, en préférant un chemin explicite au PATH."""
    if options.executable:
        return options.executable
    trouve = shutil.which("claude")
    if not trouve:
        raise RuntimeError(
            "CLI `claude` introuvable dans le PATH — préciser --executable"
        )
    return trouve


def config_mcp(options: Options) -> dict:
    """Configuration MCP du bras C.

    Deux cibles possibles. En production (défaut), le serveur HTTP porte les
    clés PISTE ; le jeton est lu depuis l'environnement du sous-processus par
    substitution ``${MCP_ACCESS_TOKEN}``. En local (``--mcp-local``), le
    serveur est lancé en stdio — utile hors ligne, mais il lui faut ses
    propres clés PISTE.

    Le chemin de l'interpréteur est explicite : sur ce poste, le `python` du
    PATH POSIX et celui que voit un processus Windows ne sont pas le même
    binaire, et un serveur MCP qui ne démarre pas se manifeste par une liste
    d'outils vide, sans message d'erreur.
    """
    if options.mcp_local:
        interpreteur = options.interpreteur_python or "python"
        return {
            "mcpServers": {
                "droit-francais": {
                    "type": "stdio",
                    "command": interpreteur,
                    "args": [str(RACINE / "mcp_server" / "server.py")],
                    "cwd": str(RACINE),
                }
            }
        }
    return {
        "mcpServers": {
            "droit-francais": {
                "type": "http",
                "url": options.url_mcp,
                "headers": {"Authorization": "Bearer ${MCP_ACCESS_TOKEN}"},
            }
        }
    }


def construire_commande(
    *,
    bras: str,
    plafond: int,
    options: Options,
    chemin_config_mcp: Path | None,
) -> list[str]:
    """Assemble la ligne de commande d'un bras.

    Fonction **pure** : testable sans réseau ni CLI, et vérifiable quant à
    l'absence de tout secret dans les arguments.
    """
    if bras not in ("A", "B", "C", "D"):
        raise ValueError(f"bras inconnu : {bras}")

    commande = [
        chemin_executable(options),
        "-p",
        "--output-format",
        "stream-json",
        "--verbose",
        "--no-session-persistence",
        "--model",
        options.modele,
        "--setting-sources",
        "",
        "--tools",
        # Bras C : ToolSearch, sans quoi les outils MCP différés sont hors
        # d'atteinte. Bras A et B : rien du tout.
        OUTIL_DECOUVERTE if bras in BRAS_AVEC_OUTILS else "",
        "--strict-mcp-config",
        "--max-turns",
        str(max(1, plafond + options.marge_tours)),
    ]
    if options.effort != "defaut_cli":
        commande += ["--effort", options.effort]

    if bras in ("A", "D"):
        commande += ["--system-prompt-file", str(PROMPTS / f"bras-{bras}.md")]
    else:
        preambule = "preambule-B.md" if bras == "B" else "preambule-C.md"
        commande += [
            "--system-prompt-file",
            str(SKILL),
            "--append-system-prompt-file",
            str(PROMPTS / preambule),
        ]

    if bras in BRAS_AVEC_OUTILS:
        if chemin_config_mcp is None:
            raise ValueError("le bras C exige une configuration MCP")
        commande += [
            "--mcp-config",
            str(chemin_config_mcp),
            "--allowedTools",
            *OUTILS_MCP_AUTORISES,
            "--disallowedTools",
            *OUTILS_REFUSES,
            *OUTILS_MCP_REFUSES,
        ]

    return commande


class ClaudeHeadless:
    """Backend `claude -p`."""

    nom = "claude"

    def executer(self, *, prompt: str, bras: str, plafond: int, options: Options) -> Execution:
        if options.abonnement_seul:
            from bench.native import environnement_abonnement
            environnement = environnement_abonnement()
        else:
            environnement = dict(os.environ)
        fichier_config: Path | None = None
        temporaire: str | None = None

        try:
            temporaire = tempfile.mkdtemp(prefix="bench-session-")
            if bras in BRAS_AVEC_OUTILS:
                fichier_config = Path(temporaire) / "mcp.json"
                fichier_config.write_text(
                    json.dumps(config_mcp(options), ensure_ascii=False), encoding="utf-8"
                )

            commande = construire_commande(
                bras=bras, plafond=plafond, options=options, chemin_config_mcp=fichier_config
            )
            if bras in ("B", "C") and (options.fournir_references or options.methode_experimentale):
                from bench.native import methode
                systeme = Path(temporaire) / "methode.md"
                contenu = (Path(options.methode_experimentale).read_text(encoding="utf-8")
                           if options.methode_experimentale else methode(options.fournir_references))
                systeme.write_text(contenu, encoding="utf-8", newline="\n")
                position = commande.index("--system-prompt-file") + 1
                commande[position] = str(systeme)

            acheve = subprocess.run(  # noqa: S603 — commande construite, shell=False
                commande,
                input=prompt,
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                env=environnement,
                timeout=options.timeout_s,
                shell=False,
                cwd=temporaire,
            )
        except subprocess.TimeoutExpired as exc:
            partiel = exc.stdout or ""
            if isinstance(partiel, bytes):
                partiel = partiel.decode("utf-8", errors="replace")
            return Execution(
                trace=analyser(partiel),
                flux_brut=partiel if options.garder_flux else "",
                code_retour=-1,
                statut="infra_error",
                motif_infra=f"délai dépassé ({options.timeout_s} s)",
            )
        except OSError as exc:
            return Execution(
                trace=Trace(),
                flux_brut="",
                code_retour=-1,
                statut="infra_error",
                motif_infra=f"lancement impossible : {type(exc).__name__}",
            )
        finally:
            if temporaire:
                shutil.rmtree(temporaire, ignore_errors=True)

        trace = analyser(acheve.stdout or "")
        execution = Execution(
            trace=trace,
            flux_brut=acheve.stdout if options.garder_flux else "",
            code_retour=acheve.returncode,
            erreur=(acheve.stderr or "")[:500],
        )
        _classer(execution, bras)
        return execution


def _classer(execution: Execution, bras: str) -> None:
    """Distingue une panne d'infrastructure d'un échec méthodologique.

    Une instance endormie, un jeton expiré ou un quota atteint ne sont pas des
    régressions du skill : les compter comme des échecs ferait baisser un
    score pour des raisons étrangères à ce qu'on mesure.

    La disponibilité du connecteur ne se lit **pas** dans `init.mcp_servers`,
    toujours vide sur cette version de la CLI même quand le serveur répond.
    Elle se lit dans la trace : si le modèle a interrogé `ToolSearch` et que
    la réponse ne mentionne aucun outil du serveur, celui-ci est injoignable.
    À l'inverse, un modèle qui n'a jamais cherché a fait un choix
    méthodologique — c'est un échec, pas une panne.
    """
    trace = execution.trace

    if trace.api_error_status:
        execution.statut = "infra_error"
        execution.motif_infra = f"erreur API {trace.api_error_status}"
        return

    if bras in BRAS_AVEC_OUTILS and _connecteur_absent(trace):
        execution.statut = "infra_error"
        execution.motif_infra = "connecteur MCP introuvable à la recherche d'outils"
        return

    if trace.permission_denials:
        execution.statut = "infra_error"
        execution.motif_infra = f"{len(trace.permission_denials)} refus de permission"
        return

    for appel in trace.appels:
        texte = appel.resultat_texte.lower()
        if appel.is_error and any(m in texte for m in ("429", "rate", "quota", "timeout")):
            execution.statut = "infra_error"
            execution.motif_infra = "quota ou indisponibilité côté outil"
            return

    if not trace.texte_final:
        execution.statut = "infra_error"
        execution.motif_infra = "aucune réponse finale dans le flux"


def _connecteur_absent(trace: Trace) -> bool:
    """Le serveur MCP s'est-il révélé injoignable au cours du run ?

    Trois cas : un outil du serveur a été appelé (présent) ; `ToolSearch` a
    répondu sans mentionner le serveur (absent) ; le modèle n'a rien cherché
    (indéterminé — traité comme présent, l'échec relève alors de la méthode).
    """
    if any(a.nom_complet.startswith(PREFIXE_MCP) for a in trace.appels):
        return False
    recherches = [a for a in trace.appels if a.nom_complet == OUTIL_DECOUVERTE]
    if not recherches:
        return False
    return not any(PREFIXE_MCP in a.resultat_texte for a in recherches)


class CodexHeadless:
    """Adaptateur natif ; la qualification du modèle reste un prérequis."""

    nom = "codex"

    def executer(self, **kwargs) -> Execution:
        from bench.native import executer
        return executer(self.nom, **kwargs)


class GeminiHeadless(CodexHeadless):
    """Chemin CLI historique, sans sélection implicite du moteur REST."""

    nom = "gemini"


BACKENDS: dict[str, type] = {
    "claude": ClaudeHeadless, "codex": CodexHeadless, "gemini": GeminiHeadless,
}


class GeminiREST:
    """Moteur explicitement sélectionné ; le lanceur possède la réservation."""

    nom = "gemini"

    def executer(self, *, prompt: str, bras: str, plafond: int, options: Options) -> Execution:
        import asyncio
        from bench import gemini_rest
        if options.contexte is None or not options.gemini_registre or not options.gemini_profil:
            raise ValueError("contexte réservé et profil Gemini qualifié requis")
        client = gemini_rest.preparer_client(Path(options.gemini_registre), options.gemini_profil)
        return asyncio.run(gemini_rest.executer_mcp(client, prompt=prompt, bras=bras,
                                                  plafond=plafond, options=options))


def backend(nom: str, *, moteur: str = "cli-native") -> Agent:
    if moteur == "gemini-rest-v2" and nom == "gemini":
        return GeminiREST()
    if moteur != "cli-native":
        raise ValueError("moteur non pris en charge ; aucun repli implicite")
    if nom not in BACKENDS:
        raise ValueError(f"backend inconnu : {nom} (connus : {', '.join(BACKENDS)})")
    return BACKENDS[nom]()  # type: ignore[return-value]
