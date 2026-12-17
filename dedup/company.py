"""
Whether two spellings of a company name are the same employer (#40).

Boards write one employer several ways: "APG|SGA", "APG | SGA AG",
"Allgemeine Plakatgesellschaft APG|SGA AG". The exact hash in dedup/exact.py
keeps each spelling as its own job; this is the looser comparison it falls back
on when the title and the town already agree.

Two names are the same employer when, once legal forms (AG, GmbH, SA, ...) and
accents are set aside,

- every word of one is in the other ("APG" and "APG SGA"), or
- one has a word made of the other's initials ("APG" or "APG|SGA" and
  "Allgemeine Plakat Gesellschaft").

It leans towards keeping two jobs apart: a missed duplicate is one extra row,
a false merge hides a real job. Two names that only share a word ("Swiss Re"
and "Swiss Life") are different employers.
"""
from __future__ import annotations

import re
import unicodedata

#: Words that say what kind of company it is, not which one.
LEGAL_FORMS = frozenset({
    "ag", "sa", "gmbh", "sarl", "sagl", "ltd", "llc", "inc", "plc", "kg", "co",
    "holding", "group", "gruppe", "groupe", "the",
})


def _fold(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in decomposed if not unicodedata.combining(c))


def company_words(name: str | None) -> list[str]:
    """The name's distinctive words, lower-case and without accents."""
    words = re.findall(r"[a-z0-9]+", _fold(name or ""))
    return [w for w in words if w not in LEGAL_FORMS]


def _initials(words: list[str]) -> str:
    return "".join(w[0] for w in words)


def same_company(a: str | None, b: str | None) -> bool:
    wa, wb = company_words(a), company_words(b)
    if not wa or not wb:
        return False
    sa, sb = set(wa), set(wb)
    if sa <= sb or sb <= sa:
        return True
    for words, other in ((sa, wb), (sb, wa)):
        if len(other) >= 2 and _initials(other) in words:
            return True
    return False


def same_town(a: str | None, b: str | None) -> bool:
    """The first part of the location, accents folded: "Zürich" and
    "Zurich, Zurich, Switzerland" are one town."""
    def town(loc: str | None) -> str:
        return " ".join(re.findall(r"[a-z]+", _fold((loc or "").split(",")[0])))
    ta, tb = town(a), town(b)
    return bool(ta) and ta == tb
