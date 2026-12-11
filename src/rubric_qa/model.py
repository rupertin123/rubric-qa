"""Data model and loaders: a rubric (criteria with weights) and binary verdicts given by raters to responses."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path


class DataError(ValueError):
    """Input files that cannot be audited as they are (unknown ids, duplicates, verdicts other than 0/1)."""


@dataclass(frozen=True)
class Criterion:
    id: str
    text: str
    weight: float
    negative: bool = False  # a penalty criterion ("states a wrong formula") subtracts its weight when met


@dataclass(frozen=True)
class Rubric:
    task: str
    criteria: tuple[Criterion, ...]

    def ids(self) -> list[str]:
        return [c.id for c in self.criteria]

    def get(self, criterion_id: str) -> Criterion:
        for c in self.criteria:
            if c.id == criterion_id:
                return c
        raise KeyError(criterion_id)


@dataclass(frozen=True)
class Verdict:
    response: str
    rater: str
    criterion: str
    met: bool


def load_rubric(path: Path) -> Rubric:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    criteria = tuple(
        Criterion(c["id"], c["text"], float(c.get("weight", 1)), bool(c.get("negative", False)))
        for c in data["criteria"]
    )
    ids = [c.id for c in criteria]
    if len(ids) != len(set(ids)):
        raise DataError(f"duplicate criterion ids in {path}")
    return Rubric(data.get("task", Path(path).stem), criteria)


def load_verdicts(path: Path, rubric: Rubric, *, with_rater: bool = True) -> list[Verdict]:
    """Read `response,rater,criterion,met` rows (gold files have no rater column)."""
    known = set(rubric.ids())
    seen: set[tuple[str, str, str]] = set()
    out: list[Verdict] = []
    with Path(path).open(newline="", encoding="utf-8") as f:
        for line, row in enumerate(csv.DictReader(f), start=2):
            rater = row["rater"] if with_rater else "gold"
            key = (row["response"], rater, row["criterion"])
            if row["criterion"] not in known:
                raise DataError(f"{path}:{line}: unknown criterion {row['criterion']!r}")
            if row["met"] not in {"0", "1"}:
                raise DataError(f"{path}:{line}: verdict must be 0 or 1, got {row['met']!r}")
            if key in seen:
                raise DataError(f"{path}:{line}: duplicate verdict for {key}")
            seen.add(key)
            out.append(Verdict(row["response"], rater, row["criterion"], row["met"] == "1"))
    return out


def write_verdicts(path: Path, verdicts: list[Verdict], *, with_rater: bool = True) -> None:
    fields = ["response", "rater", "criterion", "met"] if with_rater else ["response", "criterion", "met"]
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for v in verdicts:
            row = {"response": v.response, "rater": v.rater, "criterion": v.criterion, "met": int(v.met)}
            w.writerow({k: row[k] for k in fields})
