"""Filtre des textes qui sortent de la machine.

Il bloque ce qu'il sait reconnaître : les caractères cachés ou trompeurs, les
termes du dossier déclarés par le juriste et quelques identifiants à format
fixe. Il ne sait pas reconnaître une identité implicite (« le maire de la
commune voisine ») : dans l'espace dossier, chaque requête est donc aussi
montrée et confirmée par le juriste.
"""

from __future__ import annotations

import re
import unicodedata

MAX_CARACTERES = 160
MAX_MOTS = 20

#: Particules et formes sociales, jamais bloquées seules.
_PARTICULES = frozenset(
    "de du des la le les et van von di da el al sa sas sarl sci me mr mme".split()
)
# Mots d'une raison sociale trop banals pour être bloqués seuls. Le nom complet
# reste bloqué ; en cas de doute, ne pas ajouter de mot ici.
_MOTS_COURANTS = frozenset(
    "societe sasu eurl association commune ville monsieur madame maitre cabinet "
    "epoux epouse consorts france groupe batiment travaux construction "
    "immobilier services conseil transport commerce entreprise".split()
)
_PONCTUATION = frozenset(" '’-.,;:()/«»\"°§?!&%+€$@_")

_IDENTIFIANTS = tuple((libelle, re.compile(motif, re.IGNORECASE)) for libelle, motif in (
    ("adresse électronique", r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    ("numéro de téléphone",
     r"(?<!\d)(?:(?:\+|00)33[\s./-]?(?:\(0\))?[\s./-]?|0)[1-9](?:[\s./-]?\d{2}){4}(?!\d)"),
    ("IBAN", r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}(?:\s?[A-Z0-9]{1,3})?\b"),
    ("numéro de sécurité sociale",
     r"(?<!\d)[12]\s?\d{2}\s?\d{2}\s?(?:\d{2}|2[AB])\s?\d{3}\s?\d{3}(?:\s?\d{2})?(?!\d)"),
    ("numéro SIREN ou SIRET", r"(?<!\d)\d{3}[\s.]?\d{3}[\s.]?\d{3}(?:[\s.]?\d{5})?(?!\d)"),
    ("montant en euros", r"\d[\d\s.,]*\s?(?:[km]\s?)?(?:€|euros?\b|eur\b)"),
))


def normaliser(texte: str) -> str:
    decompose = unicodedata.normalize("NFKD", texte.casefold())
    sans_accents = "".join(c for c in decompose if not unicodedata.combining(c))
    sans_accents = sans_accents.replace("œ", "oe").replace("æ", "ae")
    return " ".join(re.findall(r"[a-z0-9]+", sans_accents))


def _latin(caractere: str) -> bool:
    return unicodedata.name(caractere, "").startswith("LATIN")


def caracteres_suspects(texte: str) -> bool:
    """Caractères invisibles, de contrôle, ou lettres d'un autre alphabet."""
    return any(
        (unicodedata.category(c)[0] == "C" and c not in "\n\t\r")
        or (c.isalpha() and not _latin(c))
        for c in texte
    )


def hors_liste_blanche(texte: str) -> bool:
    """Une requête n'admet que lettres latines, chiffres et ponctuation usuelle."""
    return any(
        not (c in _PONCTUATION or c in "0123456789" or (c.isalpha() and _latin(c)))
        for c in texte
    )


class Filtre:
    def __init__(self, termes: list[str]):
        entiers = {normaliser(t) for t in termes}
        mots = {
            mot
            for terme in entiers
            for mot in terme.split()
            if len(mot) >= 2 and not mot.isdigit() and mot not in _MOTS_COURANTS
        }
        self._termes = sorted(t for t in (entiers | mots) - _PARTICULES if len(t) >= 2)

    def motifs(self, texte: str) -> list[str]:
        """Raisons de blocage, vides si rien n'est reconnu."""
        raisons = []
        if caracteres_suspects(texte):
            raisons.append("caractère invisible ou d'un autre alphabet")
        entoure = f" {normaliser(texte)} "
        colle = entoure.replace(" ", "")
        for terme in self._termes:
            compact = terme.replace(" ", "")
            present = any(f" {terme}{fin} " in entoure for fin in ("", "s", "x"))
            if present or (len(compact) >= 6 and compact in colle):
                raisons.append(f"terme du dossier : « {terme} »")
        propre = unicodedata.normalize("NFKC", texte)
        for libelle, motif in _IDENTIFIANTS:
            if motif.search(propre):
                raisons.append(libelle)
        return raisons

    def motifs_requete(self, texte: str) -> list[str]:
        """Contrôle d'une requête de recherche : courte et sans élément du dossier."""
        raisons = self.motifs(texte)
        if len(texte) > MAX_CARACTERES or len(texte.split()) > MAX_MOTS:
            raisons.append("requête trop longue (des faits du dossier pourraient y être)")
        return raisons
