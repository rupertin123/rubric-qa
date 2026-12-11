"""The full audit: wording findings, agreement per criterion and per rater, and the adjudication queue."""

from __future__ import annotations

from dataclasses import dataclass

from .agreement import CriterionAgreement, RaterAgreement, outlier_raters, per_criterion, per_rater
from .lint import Finding, lint
from .model import Rubric, Verdict
from .scoring import ResponseScore, needs_adjudication, response_scores


@dataclass(frozen=True)
class Audit:
    rubric: Rubric
    findings: list[Finding]
    criteria: list[CriterionAgreement]
    criteria_without_outliers: list[CriterionAgreement]
    raters: list[RaterAgreement]
    outliers: list[RaterAgreement]
    adjudicate: list[ResponseScore]

    @property
    def ambiguous(self) -> list[str]:
        """Ambiguous after removing careless raters, so one bad rater does not make a good criterion look unclear."""
        return [c.criterion for c in self.criteria_without_outliers if c.ambiguous]


def run(rubric: Rubric, verdicts: list[Verdict], gold: list[Verdict] | None = None) -> Audit:
    raters = per_rater(verdicts, gold)
    outliers = outlier_raters(raters)
    flagged = {r.rater for r in outliers}
    kept = [v for v in verdicts if v.rater not in flagged]
    return Audit(
        rubric=rubric,
        findings=lint(rubric),
        criteria=per_criterion(rubric, verdicts),
        criteria_without_outliers=per_criterion(rubric, kept),
        raters=raters,
        outliers=outliers,
        adjudicate=needs_adjudication(response_scores(rubric, kept)),
    )
