"""Weighted rubric scores per response and rater, and responses whose raters disagree enough to need adjudication."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from .model import Rubric, Verdict

SPREAD_MAX = 0.25  # a 0–1 score that differs by more than this between raters goes to adjudication


@dataclass(frozen=True)
class ResponseScore:
    response: str
    by_rater: dict[str, float]

    @property
    def mean(self) -> float:
        return sum(self.by_rater.values()) / len(self.by_rater)

    @property
    def spread(self) -> float:
        return max(self.by_rater.values()) - min(self.by_rater.values())


def score(rubric: Rubric, met: dict[str, bool]) -> float:
    """(Σ weights of met positive criteria − Σ weights of met negative ones) / Σ positive weights, clipped to [0, 1]."""
    positive = sum(c.weight for c in rubric.criteria if not c.negative)
    gained = sum(c.weight for c in rubric.criteria if not c.negative and met.get(c.id, False))
    lost = sum(c.weight for c in rubric.criteria if c.negative and met.get(c.id, False))
    return min(1.0, max(0.0, (gained - lost) / positive))


def response_scores(rubric: Rubric, verdicts: list[Verdict]) -> list[ResponseScore]:
    grid: dict[str, dict[str, dict[str, bool]]] = defaultdict(lambda: defaultdict(dict))
    for v in verdicts:
        grid[v.response][v.rater][v.criterion] = v.met
    return [
        ResponseScore(resp, {rater: score(rubric, met) for rater, met in sorted(raters.items())})
        for resp, raters in sorted(grid.items())
    ]


def needs_adjudication(scores: list[ResponseScore]) -> list[ResponseScore]:
    return [s for s in scores if len(s.by_rater) >= 2 and s.spread > SPREAD_MAX]
