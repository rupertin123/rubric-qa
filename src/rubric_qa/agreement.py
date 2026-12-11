"""Inter-rater agreement per criterion (Fleiss' kappa) and per rater (agreement with the others or with gold)."""

from __future__ import annotations

import statistics
from collections import defaultdict
from dataclasses import dataclass

from .model import Rubric, Verdict

KAPPA_MIN = 0.40  # Landis & Koch: below 0.41 agreement is at most "fair"
PERCENT_MIN = 0.85  # kappa alone misleads when almost every verdict is "met" (prevalence paradox)
RATER_GAP = 0.12  # a rater this far below the median agreement is flagged
MIN_SHARED = 20  # verdicts a rater must share with others before being judged


@dataclass(frozen=True)
class CriterionAgreement:
    criterion: str
    items: int
    percent: float  # mean pairwise agreement
    kappa: float
    prevalence: float  # share of "met" verdicts

    @property
    def ambiguous(self) -> bool:
        return self.items > 0 and self.kappa < KAPPA_MIN and self.percent < PERCENT_MIN


@dataclass(frozen=True)
class RaterAgreement:
    rater: str
    compared: int
    agreement: float
    against: str  # "consensus of the other raters" or "gold"


def _by_item(verdicts: list[Verdict]) -> dict[tuple[str, str], list[bool]]:
    items: dict[tuple[str, str], list[bool]] = defaultdict(list)
    for v in verdicts:
        items[(v.response, v.criterion)].append(v.met)
    return items


def fleiss_kappa(items: list[list[bool]]) -> tuple[float, float, float]:
    """Fleiss' kappa for binary ratings with a varying number of raters per item (each item needs ≥ 2).

    Returns (kappa, mean observed pairwise agreement, prevalence of 'met').
    """
    items = [r for r in items if len(r) >= 2]
    if not items:
        return float("nan"), float("nan"), float("nan")
    observed = statistics.fmean(_pair_agreement(r) for r in items)
    total = sum(len(r) for r in items)
    p_met = sum(sum(r) for r in items) / total
    expected = p_met**2 + (1 - p_met) ** 2
    kappa = 1.0 if expected == 1 else (observed - expected) / (1 - expected)
    return kappa, observed, p_met


def _pair_agreement(ratings: list[bool]) -> float:
    n, met = len(ratings), sum(ratings)
    return (met * (met - 1) + (n - met) * (n - met - 1)) / (n * (n - 1))


def per_criterion(rubric: Rubric, verdicts: list[Verdict]) -> list[CriterionAgreement]:
    items = _by_item(verdicts)
    out = []
    for cid in rubric.ids():
        ratings = [r for (_, c), r in items.items() if c == cid]
        kappa, percent, prevalence = fleiss_kappa(ratings)
        out.append(CriterionAgreement(cid, sum(len(r) >= 2 for r in ratings), percent, kappa, prevalence))
    return out


def per_rater(verdicts: list[Verdict], gold: list[Verdict] | None = None) -> list[RaterAgreement]:
    """Compare each rater with gold when available, otherwise with the majority of the OTHER raters on the item."""
    reference = {(g.response, g.criterion): g.met for g in gold or []}
    items: dict[tuple[str, str], dict[str, bool]] = defaultdict(dict)
    for v in verdicts:
        items[(v.response, v.criterion)][v.rater] = v.met
    hits: dict[str, list[bool]] = defaultdict(list)
    for key, ratings in items.items():
        for rater, met in ratings.items():
            if gold is not None:
                if key in reference:
                    hits[rater].append(met == reference[key])
                continue
            others = [m for r, m in ratings.items() if r != rater]
            if len(others) >= 2 and sum(others) * 2 != len(others):  # skip ties
                hits[rater].append(met == (sum(others) * 2 > len(others)))
    against = "gold" if gold is not None else "consensus of the other raters"
    return [RaterAgreement(r, len(h), sum(h) / len(h), against) for r, h in sorted(hits.items()) if h]


def outlier_raters(raters: list[RaterAgreement]) -> list[RaterAgreement]:
    judged = [r for r in raters if r.compared >= MIN_SHARED]
    if len(judged) < 3:
        return []
    median = statistics.median(r.agreement for r in judged)
    return [r for r in judged if r.agreement < median - RATER_GAP]
