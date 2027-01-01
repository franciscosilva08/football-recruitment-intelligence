"""Deterministic matching of historical identity fields and legacy lookup text."""

import re
import unicodedata


SEASON = re.compile(r"\b((?:19|20)\d{2})\s*[/–-]\s*((?:19|20)?\d{2})\b")


class HistoricalScopeError(ValueError):
    """The catalog cannot support the requested competition-season."""


def clean_query(value):
    return " ".join(
        "".join(
            c for c in unicodedata.normalize("NFKD", value.casefold())
            if not unicodedata.combining(c)
        ).split()
    )


def season_label(match):
    start, end = match.groups()
    full_end = str(int(start) + 1)
    if end not in (full_end, full_end[-2:]):
        return match.group()
    return f"{start}/{full_end[-2:]}"


def tokens(value):
    return tuple(re.findall(r"[^\W_]+", clean_query(value)))


def matches_name(terms, source, *, initials=False):
    if not terms:
        return False
    for offset in range(len(source) - len(terms) + 1):
        pairs = tuple(zip(terms, source[offset:]))
        expand = initials and any(asked == known and len(asked) > 1 for asked, known in pairs)
        if all(
            asked == known or (
                expand and (len(asked) == 1 or len(known) == 1)
                and asked[0] == known[0]
            )
            for asked, known in pairs
        ):
            return True
    return False


def legacy_terms(query, competition_names):
    """Extract recognizable trailing qualifiers before matching player and club."""
    text = clean_query(query)
    seasons = {season_label(match) for match in SEASON.finditer(text)}
    if len(seasons) > 1:
        raise HistoricalScopeError("Conflicting historical season restrictions")
    text = SEASON.sub("", text).rstrip(" ,;()")
    competition = None
    for label in sorted(competition_names, key=len, reverse=True):
        qualifier = re.search(
            rf"(?:\s+(?:in\s+(?:the\s+)?)?|[,(]\s*){re.escape(label)}$",
            text,
        )
        if qualifier:
            competition = label
            text = text[:qualifier.start()].rstrip(" ,;()")
            break
    qualified = re.fullmatch(r"(.+?)\s+(?:from|at)\s+(.+)", text)
    if qualified:
        name, club = qualified.groups()
    else:
        name, club = text, None
    return name, club, competition, next(iter(seasons), None)
