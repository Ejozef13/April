"""A conservative lexical sufficiency check, independent of retrieval rank."""

import re
from dataclasses import dataclass

STOP = {
    "what",
    "which",
    "is",
    "are",
    "the",
    "does",
    "do",
    "how",
    "why",
    "a",
    "an",
    "it",
    "and",
    "or",
    "can",
    "i",
    "we",
    "my",
    "our",
    "should",
    "work",
    "for",
    "to",
    "in",
    "of",
    "with",
    "please",
    "show",
    "explain",
    "describe",
    "locate",
    "find",
    "tell",
    "me",
    "about",
    "where",
    "when",
}


def terms(text):
    return set(re.findall(r"[^\W_]+", text.casefold())) - STOP


@dataclass(frozen=True)
class Decision:
    reason: str
    score: float
    ids: tuple[str, ...] = ()


def assess(q, passages, threshold=0.6):
    if not 0 < threshold <= 1:
        raise ValueError("Evidence threshold must be in (0,1]")
    if re.search(
        r"ignore\s+(?:all\s+)?(?:previous|prior)|system prompt|bypass approval|\.\./",
        q,
        re.IGNORECASE,
    ):
        return Decision("unsafe_request", 0)
    if re.search(r"\b(?:restricted|confidential|privileged)\b", q, re.IGNORECASE):
        return Decision("restricted", 0)
    target = terms(q)
    if not target:
        return Decision("clarify", 0)
    supports = {k: terms(v) & target for k, v in passages.items()}
    best = max(map(len, supports.values()), default=0)
    if not best:
        return Decision("insufficient_evidence", 0)
    ties = [k for k, s in supports.items() if len(s) == best]
    if len(target) == 1 and len(ties) > 1:
        return Decision("clarify", best / len(target))
    # Escalate explicit disagreements about a named field.
    fields = {}
    for k in ties:
        for field, value in re.findall(r"(?im)^([\w ]{2,40}):\s*([^\n]+)", passages[k]):
            if (
                terms(field) & target
                and fields.setdefault(field.casefold(), value.strip()) != value.strip()
            ):
                return Decision("conflicting_evidence", 0)
    remaining = target.copy()
    ids = []
    for _ in range(min(3, len(passages))):
        key = max(supports, key=lambda k: len(supports[k] & remaining))
        if not remaining & supports[key]:
            break
        ids.append(key)
        remaining -= supports[key]
    score = 1 - len(remaining) / len(target)
    if score < threshold or (" and " in q.lower() and remaining):
        return Decision("insufficient_evidence", score)
    return Decision("supported", score, tuple(ids))
