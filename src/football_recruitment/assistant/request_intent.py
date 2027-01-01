"""Server-side constraints for explicit requests and their required evidence."""

from dataclasses import dataclass
import re

from .contracts import Normalisation
from .player_lookup import clean_query
from .scope_intent import ScopeIntent, interpret_scope


PREVIEW = re.compile(r"\b(?:preview|simulate|hypothetical|what if|suppose|what would)\b")
READ_ONLY = re.compile(r"\bread[- ]only\b")
NO_CHANGE = re.compile(
    r"\b(?:without (?:changing|modifying|altering|applying)|"
    r"(?:do not|don't|never) (?:change|modify|alter|apply|update|adjust)|"
    r"leave .* unchanged|keep .* unchanged)\b"
)
COVERAGE = re.compile(
    r"\b(?:which|what|list|show me|tell me|explain)\b.*(?:"
    r"\b(?:available|supported)\s+(?:leagues?|competitions?|seasons?)\b|"
    r"\b(?:leagues?|competitions?|seasons?|coverage)\b.*"
    r"\b(?:available|covered|covers|supports?|supported|included|in the (?:catalog|dataset|workspace))\b)"
)
RECRUITMENT_ACTION = re.compile(r"\b(?:shortlist|rerank|preview|restrict|limit|filter|exclude|compare|search)\b")
MODE_CHANGE = re.compile(
    r"\b(?:preview|simulate|switch|change|set|use|apply|rerank|recalculate|what if|what would)\b"
)
NEGATED_MODE = re.compile(
    r"\b(?:(?:do not|don't|never)\s+(?:use|apply|switch|set|pool)|avoid|without using)\b"
)
POOL = re.compile(r"\b(?:pooled|pool)\b")
WITHIN = re.compile(r"\b(?:within[- ](?:competition|league)|(?:within|by) each (?:competition|league))\b")
PERCENTILES = re.compile(r"\b(?:percentiles?|normali[sz]ation)\b")


@dataclass(frozen=True)
class RequestIntent:
    scope: ScopeIntent
    read_only: bool
    normalisation: Normalisation | None = None
    required_tool: str | None = None
    reason: str | None = None


def read_only_request(phrase):
    preview = bool(PREVIEW.search(phrase))
    return bool(READ_ONLY.search(phrase) or (not preview and NO_CHANGE.search(phrase)))


def interpret_request(message, scopes, active_candidates=(), *, read_only=False):
    """Keep unknown language with tool-based interpretation and bind explicit controls."""
    phrase = clean_query(message)
    scope = interpret_scope(message, scopes, active_candidates)
    read_only = read_only or read_only_request(phrase)
    if scope.reason != "historical_scope" and COVERAGE.search(phrase) and not RECRUITMENT_ACTION.search(phrase):
        return RequestIntent(ScopeIntent(), True, required_tool="get_data_quality_information")
    if scope.reason:
        return RequestIntent(scope, read_only, reason=scope.reason)
    if PERCENTILES.search(phrase) and MODE_CHANGE.search(phrase):
        pooled = bool(POOL.search(phrase))
        within = bool(WITHIN.search(phrase))
        if pooled or within:
            if (pooled and within) or read_only or NEGATED_MODE.search(phrase):
                return RequestIntent(scope, read_only, reason="normalisation")
            return RequestIntent(scope, read_only, "pooled" if pooled else "within_competition", "set_recruitment_scenario")
    return RequestIntent(scope, read_only)
