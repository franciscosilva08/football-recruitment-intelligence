"""Recognize explicit competition constraints using the verified catalog names."""

from dataclasses import dataclass
import re

from .player_lookup import SEASON, clean_query, season_label


ALL_COMPETITIONS = re.compile(r"\b(?:all (?:five |5 )?|five |5 )(?:available )?(?:leagues|competitions)\b")
EXCLUSION = re.compile(r"\b(?:excluding|exclude|except(?: for)?|apart from|other than|without|omit|leave out|outside of|but not|not from|no|(?:do not|don.t|never) (?:include|use))\s+(?:only\s+)?(?:(?:any )?(?:candidates?|players?) from\s+)?(?:the )?$")
INCLUSION = re.compile(r"\b(?:only|(?:limit|restrict)(?:ed)? (?:candidates? )?to|include|including|candidates? (?:from|in)|search (?:across|in)|screen (?:across|in))\s*(?:(?:candidates? )?(?:from|in)\s+)?(?:the )?$")
NEGATED_CHANGE = re.compile(r"\b(?:do not|don.t|never)\s+(?:only|restrict|limit|exclude|remove)|\bnot just\b")
KNOWN_UNAVAILABLE = re.compile(r"\b(?:liga portugal|primeira liga|eredivisie|major league soccer|mls)\b")
REFERENCE_CLAUSE = re.compile(r"\b(?:reference|benchmark|similar (?:players? )?to|resemble|resembling)\b")
SCREENING_CLAUSE = re.compile(r"\b(?:search|screen|shortlist|find (?:young )?(?:players|candidates|midfielders|defenders|forwards))\b")
SELECTED_SCOPE = re.compile(
    r"\b(?:(?:the )?(?:currently |already )?selected (?:leagues|competitions)|"
    r"(?:leagues|competitions) (?:we(?: have|'ve)|i(?: have|'ve)|you(?: have|'ve)) selected)\b"
)


@dataclass(frozen=True)
class ScopeIntent:
    reference: str | None = None
    candidates: tuple[str, ...] | None = None
    reason: str | None = None
    retain_candidates: bool = False


def interpret_scope(message, scopes, active_candidates=()):
    phrase = clean_query(message)
    labels = {}
    for key, record in scopes.items():
        labels.setdefault(clean_query(record["name"]), []).append(key)
    mentions = list(re.finditer(
        r"\b(?:" + "|".join(re.escape(label) for label in sorted(labels, key=len, reverse=True)) + r")\b",
        phrase,
    ))
    seasons = {season_label(match) for match in SEASON.finditer(phrase)}
    if seasons - {s["season"] for s in scopes.values()}:
        return ScopeIntent(reason="historical_scope")
    if any(match.group() not in labels for match in KNOWN_UNAVAILABLE.finditer(phrase)):
        return ScopeIntent(reason="historical_scope")
    if re.match(r"\b(?:what|which|list)\b.*\b(?:leagues|competitions|seasons)\b.*\bavailable\b", phrase):
        return ScopeIntent()

    all_requested = bool(ALL_COMPETITIONS.search(phrase))
    if not mentions:
        if all_requested and re.search(r"\b(?:except|exclud(?:e|ing)|apart from|other than|without|but not)\b", phrase):
            return ScopeIntent(reason="competition_scope")
        return ScopeIntent(
            candidates=tuple(scopes) if all_requested else None,
            retain_candidates=not all_requested and bool(SELECTED_SCOPE.search(phrase)),
        )
    if NEGATED_CHANGE.search(phrase) or re.search(r"\b(?:maybe|either|whichever|or)\b", phrase):
        return ScopeIntent(reason="competition_scope")

    by_role = {"reference": [], "include": [], "exclude": []}
    previous_end = 0
    previous_role = None
    for index, match in enumerate(mentions):
        prefix = SEASON.sub("", phrase[previous_end:match.start()])
        tail_end = mentions[index + 1].start() if index + 1 < len(mentions) else len(phrase)
        tail = phrase[match.end():tail_end]
        attached = SEASON.match(tail.lstrip(" ,("))
        observed_season = season_label(attached) if attached else next(iter(seasons)) if len(seasons) == 1 else None
        matching = [key for key in labels[match.group()] if observed_season is None or scopes[key]["season"] == observed_season]
        if len(matching) != 1:
            return ScopeIntent(reason="historical_scope" if not matching else "competition_scope")
        league = matching[0]
        # A qualifier next to a named reference belongs to that player. A following
        # candidate clause starts a new role instead of contributing to the reference.
        if EXCLUSION.search(prefix):
            role = "exclude"
        elif INCLUSION.search(prefix):
            role = "include"
        elif (
            re.match(r"\s+(?:as|is) (?:the |my |our )?(?:reference|benchmark)\b", tail)
            or REFERENCE_CLAUSE.search(prefix) and re.search(r"\b(?:in|from|at)\s+(?:the )?$", prefix)
        ):
            if len(mentions) == 1 and not re.search(r"\b(?:reference|benchmark)\b", prefix + tail):
                return ScopeIntent(reason="competition_scope")
            role = "reference"
        elif previous_role and re.fullmatch(r"[\s,]*(?:and\b\s*)?(?:the\s*)?", prefix):
            role = previous_role
        elif SCREENING_CLAUSE.search(prefix) and not REFERENCE_CLAUSE.search(prefix):
            role = "include"
        else:
            role = None
        if role:
            by_role[role].append(league)
        elif any(by_role.values()) or all_requested:
            return ScopeIntent(reason="competition_scope")
        previous_end = match.end()
        previous_role = role

    reference = set(by_role["reference"])
    included = set(by_role["include"])
    excluded = set(by_role["exclude"])
    if len(reference) > 1 or included & excluded or (all_requested and included):
        return ScopeIntent(reason="competition_scope")
    candidates = None
    if all_requested or included or excluded:
        pool = set(scopes) if all_requested else included or set(active_candidates)
        chosen = pool - excluded
        if not chosen:
            return ScopeIntent(reason="competition_scope")
        candidates = tuple(key for key in scopes if key in chosen)
    return ScopeIntent(
        reference=next(iter(reference), None),
        candidates=candidates,
        retain_candidates=candidates is None and bool(SELECTED_SCOPE.search(phrase)),
    )
