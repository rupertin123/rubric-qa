"""Static checks on criterion wording: each criterion should be atomic, observable and distinct from the others."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .model import Rubric

# Words that make a criterion depend on the rater's taste unless an observable anchor (a number, a quoted literal,
# a named formula or unit) says what "good" means.
VAGUE = (
    "good", "well", "clear", "clearly", "appropriate", "appropriately", "adequate", "adequately", "proper",
    "properly", "reasonable", "sufficient", "relevant", "high-quality", "nice", "thorough", "concise",
)  # fmt: skip
MAX_WORDS = 35
DUPLICATE_JACCARD = 0.6


@dataclass(frozen=True)
class Finding:
    criterion: str
    rule: str
    message: str


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9'-]+", text.lower())


def _has_anchor(text: str) -> bool:
    return bool(re.search(r"\d|\"[^\"]+\"|'[^']+'|=|[A-Z]{2,}|\b(MPa|mm|N|kN|N·m)\b", text))


def compound(text: str) -> str | None:
    """Two independent checks joined by 'and'/';' cannot get a single yes/no when only one holds."""
    clauses = re.split(
        r";|\band also\b|, and\b|\band\b(?=\s+(?:the|it|its|a|an|uses|states|gives|includes|shows)\b)", text
    )
    clauses = [c for c in clauses if len(_words(c)) >= 3]
    return "joins independent checks; split it into atomic criteria" if len(clauses) > 1 else None


def vague(text: str) -> str | None:
    found = sorted({w for w in _words(text) if w in VAGUE})
    if found and not _has_anchor(text):
        return f"subjective wording ({', '.join(found)}) with no observable anchor"
    return None


def too_long(text: str) -> str | None:
    n = len(_words(text))
    return f"{n} words; a rater should read a criterion at a glance (≤ {MAX_WORDS})" if n > MAX_WORDS else None


def jaccard(a: str, b: str) -> float:
    x, y = set(_words(a)), set(_words(b))
    return len(x & y) / len(x | y) if x | y else 0.0


def lint(rubric: Rubric) -> list[Finding]:
    findings: list[Finding] = []
    for c in rubric.criteria:
        for rule, check in (("compound", compound), ("vague", vague), ("too_long", too_long)):
            message = check(c.text)
            if message:
                findings.append(Finding(c.id, rule, message))
        if c.weight <= 0:
            findings.append(Finding(c.id, "bad_weight", f"weight {c.weight:g} must be positive (use negative=true)"))
    for i, a in enumerate(rubric.criteria):
        for b in rubric.criteria[i + 1 :]:
            overlap = jaccard(a.text, b.text)
            if overlap >= DUPLICATE_JACCARD:
                findings.append(Finding(b.id, "near_duplicate", f"{overlap:.0%} word overlap with {a.id}"))
    if not any(not c.negative for c in rubric.criteria):
        findings.append(Finding("*", "no_positive", "the rubric has no positive criteria to score against"))
    return findings
