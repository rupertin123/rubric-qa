"""Markdown report for a reviewer and JSON for pipelines."""

from __future__ import annotations

import json

from .agreement import KAPPA_MIN, PERCENT_MIN
from .audit import Audit
from .lint import Finding


def findings_markdown(findings: list[Finding]) -> str:
    if not findings:
        return "No wording problems found.\n"
    rows = ["| Criterion | Rule | Problem |", "|---|---|---|"]
    rows += [f"| {f.criterion} | {f.rule} | {f.message} |" for f in findings]
    return "\n".join(rows) + "\n"


def markdown(a: Audit, max_adjudicate: int = 10) -> str:
    out = [f"# Rubric audit: `{a.rubric.task}`", "", "## Summary", ""]
    out.append(f"- Wording problems: {len(a.findings)} in {len({f.criterion for f in a.findings})} criteria")
    out.append(
        f"- Ambiguous criteria (κ < {KAPPA_MIN} and agreement < {PERCENT_MIN:.0%}): {', '.join(a.ambiguous) or 'none'}"
    )
    out.append(f"- Raters flagged: {', '.join(r.rater for r in a.outliers) or 'none'}")
    out.append(f"- Responses to adjudicate (after removing flagged raters): {len(a.adjudicate)}")
    out += ["", "## Wording", "", findings_markdown(a.findings)]
    out += [
        "## Agreement per criterion",
        "",
        "| Criterion | Items | Agreement | Fleiss κ | κ without flagged raters | Met |",
    ]
    out.append("|---|---|---|---|---|---|")
    for c, k in zip(a.criteria, a.criteria_without_outliers, strict=True):
        name = f"{c.criterion} ⚠" if c.criterion in a.ambiguous else c.criterion
        cells = [name, str(c.items), f"{c.percent:.0%}", f"{c.kappa:.2f}", f"{k.kappa:.2f}", f"{c.prevalence:.0%}"]
        out.append("| " + " | ".join(cells) + " |")
    against = a.raters[0].against if a.raters else "—"
    out += [
        "",
        f"## Raters (agreement with {against})",
        "",
        "| Rater | Verdicts compared | Agreement |",
        "|---|---|---|",
    ]
    flagged = {r.rater for r in a.outliers}
    out += [f"| {r.rater}{' ⚠' if r.rater in flagged else ''} | {r.compared} | {r.agreement:.1%} |" for r in a.raters]
    out += ["", "## Adjudication queue (largest score spread first)", ""]
    worst = sorted(a.adjudicate, key=lambda s: -s.spread)[:max_adjudicate]
    out += [f"- {s.response}: " + ", ".join(f"{r} {v:.2f}" for r, v in s.by_rater.items()) for s in worst] or ["none"]
    return "\n".join(out) + "\n"


def as_json(a: Audit) -> str:
    return json.dumps(
        {
            "task": a.rubric.task,
            "findings": [f.__dict__ for f in a.findings],
            "ambiguous": a.ambiguous,
            "criteria": [c.__dict__ for c in a.criteria_without_outliers],
            "raters": [r.__dict__ for r in a.raters],
            "flagged_raters": [r.rater for r in a.outliers],
            "adjudicate": [{"response": s.response, "scores": s.by_rater} for s in a.adjudicate],
        },
        indent=2,
        ensure_ascii=False,
    )
