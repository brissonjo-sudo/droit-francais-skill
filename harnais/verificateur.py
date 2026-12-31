"""Contrôle des références d'une réponse contre les résultats d'outils.

Il prouve qu'une référence a été lue dans la session et que la version lue est
en vigueur. Dans le doute il marque « non vérifié ». Il ne dit rien du fond :
un article réel peut être mal compris.
"""

from __future__ import annotations

import datetime as dt
import re
import unicodedata
from dataclasses import dataclass, field

from .filtre import normaliser

_IDENTIFIANTS = tuple(re.compile(m) for m in (
    r"\b(?:LEGIARTI|LEGITEXT|JORFTEXT|CETATEXT|CONSTEXT|JUFITEXT)\d{12}\b",
    r"\b\d{2}-\d{2}\.?\d{3}\b",  # pourvoi
    r"\b\d{2}/\d{5}\b",  # numéro de rôle
    r"\bECLI:[A-Z]{2}:[A-Z0-9]+:\d{4}:[A-Z0-9.]+\b",
    r"\b[0-9a-f]{24}\b",  # Judilibre
))
#: « n° … » : numéro de décision ou de texte écrit sous une autre forme.
_NUMERO_CITE = re.compile(r"\bn[°o]\s*(?P<valeur>\d(?:[\d./-]*\d))", re.IGNORECASE)
_TEXTE_AVANT = re.compile(r"(?:loi|décret|ordonnance|arrêté|règlement|directive)\b[^.;\n]{0,30}$",
                          re.IGNORECASE)

_SUFFIXES = "bis|ter|quater|quinquies|sexies|septies|octies|nonies|decies"
_NUM = (rf"(?:[LRDA]\s?\.?\s?\*?\s?)?\d+(?:-\d+)*(?:\s(?:{_SUFFIXES})\b)?")
_ABREVIATIONS = {
    "c civ": "code civil",
    "c pen": "code penal",
    "c trav": "code du travail",
    "c com": "code de commerce",
    "cpc": "code de procedure civile",
    "cpp": "code de procedure penale",
    "cgct": "code general des collectivites territoriales",
    "cgi": "code general des impots",
    "csp": "code de la sante publique",
}
_CITATION = re.compile(
    rf"(?<![\w])(?i:articles?|arts?\.?)\s*(?i:n[°o]\s*)?"
    rf"(?P<nums>(?i:{_NUM})(?:\s?(?:,|/|(?i:et|ou|à))\s?(?i:{_NUM}))*)"
    r"(?:,?\s*(?i:alinéa|al\.)\s*\d+)?"
    r"(?P<source>,?\s+"
    r"(?:(?i:du|de la|de l'|des|de ce|dudit)\s*)?"
    r"(?:(?i:même\s+|présent\s+)?(?i:code|loi|décret|ordonnance|règlement|directive|convention|constitution)\b"
    # La source s'arrête avant la citation suivante, qui doit être contrôlée aussi.
    r"(?:(?!(?<![\w])(?i:articles?|arts?\.?)(?![\w]))[^,.;:()\n]){0,80}"
    r"|(?i:C\.\s?(?:civ|pén|trav|com))\b\.?"
    r"|[A-ZÀ-Ý]{2,}\b))?",
)
_UN_NUM = re.compile(_NUM, flags=re.IGNORECASE)
#: Mots qui suivent souvent le nom d'un code dans une phrase, et l'en séparent.
_SUITE = re.compile(
    r"\s+(?:est|sont|a|ne|n'|qui|que|dispose|prévoit|impose|permet|indique|pose|fixe|"
    r"énonce|précise|s'applique|pour)(?=\s|$).*$|\s+(?:et|ou)(?:\s+(?:l'|les?|la))?$",
    flags=re.IGNORECASE,
)


@dataclass
class Rapport:
    texte: str
    verifiees: list[str] = field(default_factory=list)
    non_verifiees: list[str] = field(default_factory=list)

    def resume(self) -> str:
        lignes = [f"Références contrôlées : {len(self.verifiees)} lue(s) dans les sources, "
                  f"{len(self.non_verifiees)} non vérifiée(s)."]
        lignes += [f"  lu : {r}" for r in self.verifiees]
        lignes += [f"  NON VÉRIFIÉ : {r}" for r in self.non_verifiees]
        if not self.verifiees and not self.non_verifiees:
            lignes = ["Aucune référence repérée : la réponse n'est appuyée sur aucune source contrôlée."]
        lignes.append("Ce contrôle porte sur l'existence et la version, pas sur le fond.")
        return "\n".join(lignes)


def nettoyer(texte: str) -> str:
    """Ramène tirets, apostrophes et gras Markdown à une forme analysable."""
    texte = unicodedata.normalize("NFKC", texte)
    texte = re.sub(r"[\u2010-\u2015\u2212]", "-", texte).replace("’", "'")
    texte = re.sub(r"(?<=\d)- (?=\d)", "-", texte)
    return re.sub(r"\*\*|__|`|\u00ad|\u200b", "", texte)


def _numero(brut: str) -> str:
    return re.sub(r"[\s.*]", "", brut).upper()


def _date(valeur: object) -> dt.date | None:
    try:
        return dt.date.fromisoformat(str(valeur)[:10])
    except ValueError:
        return None


def _articles_lus(resultats: list[tuple[str, dict]]) -> list[tuple[str, str, str]]:
    """(numéro, intitulé du texte parent, réserve sur la version) des articles lus."""
    aujourdhui = dt.date.today()
    lus = []
    for nom, resultat in resultats:
        if nom != "get_article":
            continue
        meta = resultat.get("metadata", {})
        debut, fin = _date(meta.get("version_start_date")), _date(meta.get("version_end_date"))
        reserve = ""
        if meta.get("applicable_at_as_of_date") is not True:
            reserve = "version lue non applicable à la date demandée ou d'applicabilité inconnue"
        elif fin and fin <= aujourdhui:
            reserve = f"version ancienne, plus en vigueur depuis le {fin:%d/%m/%Y}"
        elif debut and debut > aujourdhui:
            reserve = f"version future, en vigueur à partir du {debut:%d/%m/%Y}"
        lus.append((
            _numero(str(meta.get("number", ""))),
            normaliser(resultat.get("parent_text", {}).get("title", "")),
            reserve,
        ))
    return lus


def _numeros_prouves(resultats: list[tuple[str, dict]]) -> tuple[set[str], set[str]]:
    """Identifiants, et numéros de décision, tirés des seuls champs structurés.

    La requête recopiée par un outil et la question de l'utilisateur ne prouvent
    rien : un numéro inventé y figurerait.
    """
    identifiants, decisions = set(), set()
    for nom, resultat in resultats:
        fiches = resultat.get("results", [resultat])
        for fiche in [f for f in fiches if isinstance(f, dict)]:
            meta = fiche.get("metadata") or {}
            parent = fiche.get("parent_text") or {}
            for source in (fiche, meta, parent):
                for cle in ("id", "ecli", "jorftext_id", "nor"):
                    if source.get(cle):
                        identifiants.add(str(source[cle]))
            if nom in ("search_case_law", "get_decision"):
                for source in (fiche, meta):
                    for valeur in [source.get("number"), *(source.get("numbers") or [])]:
                        if valeur:
                            decisions.add(str(valeur).replace(".", ""))
    return identifiants, decisions


def _motif_rejet(numero: str, source: str, lus: list[tuple[str, str, str]]) -> str:
    candidats = [a for a in lus if a[0] == numero]
    if not candidats:
        return "texte non lu dans la session"
    cible = normaliser(source)
    cible = re.sub(r"^(?:du|de la|de l|des) ", "", cible)
    cible = _ABREVIATIONS.get(cible, cible)
    if cible:
        # « loi n° 71-1130 » : le numéro entier doit être dans l'intitulé lu.
        loi = re.search(r"\b\d{2,4} \d{1,5}\b", cible)
        candidats = [
            a for a in candidats
            if a[1] and (
                f"{cible} ".startswith(f"{a[1]} ")
                or (loi and f" {loi.group()} " in f" {a[1]} ")
            )
        ]
        if not candidats:
            return "source citée différente du texte lu, ou non reconnue"
    if all(reserve for _, _, reserve in candidats):
        return candidats[0][2]
    return ""


def verifier(reponse: str, resultats: list[tuple[str, dict]]) -> Rapport:
    """Marque dans la réponse chaque référence que la session ne prouve pas."""
    reponse = nettoyer(reponse)
    lus = _articles_lus(resultats)
    identifiants, decisions = _numeros_prouves(resultats)
    intitules = " ".join(f" {titre} " for _, titre, _ in lus)

    rapport = Rapport(texte=reponse)
    marques: set[int] = set()
    couverts: list[tuple[int, int]] = []

    def rejeter(libelle: str, motif: str, position: int) -> None:
        rapport.non_verifiees.append(f"{libelle} ({motif})")
        marques.add(position)

    for citation in _CITATION.finditer(reponse):
        source = _SUITE.sub("", (citation.group("source") or "").rstrip()).lstrip(",")
        couverts.append(citation.span())
        for trouve in _UN_NUM.finditer(citation.group("nums")):
            numero = _numero(trouve.group())
            libelle = f"article {trouve.group().strip()} {source.strip()}".strip()
            if motif := _motif_rejet(numero, source, lus):
                rejeter(libelle, motif, citation.start("nums") + trouve.end())
            else:
                rapport.verifiees.append(libelle)

    for motif in _IDENTIFIANTS:
        for trouve in motif.finditer(reponse):
            valeur = trouve.group()
            couverts.append(trouve.span())
            if valeur in identifiants or valeur.replace(".", "") in decisions:
                rapport.verifiees.append(valeur)
            else:
                rejeter(valeur, "absent des résultats", trouve.end())

    for trouve in _NUMERO_CITE.finditer(reponse):
        debut, fin = trouve.span("valeur")
        if any(a < fin and debut < b for a, b in couverts):
            continue
        valeur = trouve.group("valeur")
        if _TEXTE_AVANT.search(reponse[:trouve.start()]):
            prouve = f" {normaliser(valeur)} " in intitules
        else:
            prouve = valeur.replace(".", "") in decisions
        if prouve:
            rapport.verifiees.append(f"n° {valeur}")
        else:
            rejeter(f"n° {valeur}", "absent des résultats", fin)

    for position in sorted(marques, reverse=True):
        reponse = reponse[:position] + " [non vérifié]" + reponse[position:]
    rapport.texte = reponse
    return rapport
