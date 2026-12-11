"""rubric-qa: lint a rubric, audit rater verdicts against it, or write the seeded demo data."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import audit, synthetic
from .lint import lint
from .model import DataError, load_rubric, load_verdicts, write_verdicts
from .report import as_json, findings_markdown, markdown


def _demo(folder: Path, seed: int) -> str:
    folder.mkdir(parents=True, exist_ok=True)
    verdicts, gold = synthetic.generate(seed=seed)
    rubric = {
        "task": synthetic.RUBRIC.task,
        "criteria": [c.__dict__ for c in synthetic.RUBRIC.criteria],
    }
    (folder / "rubric.json").write_text(json.dumps(rubric, indent=2, ensure_ascii=False), encoding="utf-8")
    write_verdicts(folder / "verdicts.csv", verdicts)
    write_verdicts(folder / "gold.csv", gold, with_rater=False)
    return f"wrote rubric.json, verdicts.csv ({len(verdicts)} rows) and gold.csv ({len(gold)} rows) to {folder}\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="rubric-qa", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("lint", help="check criterion wording").add_argument("rubric", type=Path)
    a = sub.add_parser("audit", help="lint + agreement + raters + adjudication queue")
    a.add_argument("rubric", type=Path)
    a.add_argument("verdicts", type=Path)
    a.add_argument("--gold", type=Path, help="adjudicated verdicts (response,criterion,met)")
    a.add_argument("--json", action="store_true")
    d = sub.add_parser("demo", help="write seeded demo data with planted problems")
    d.add_argument("folder", type=Path)
    d.add_argument("--seed", type=int, default=7)
    args = ap.parse_args(argv)

    try:
        if args.cmd == "demo":
            out = _demo(args.folder, args.seed)
        elif args.cmd == "lint":
            out = findings_markdown(lint(load_rubric(args.rubric)))
        else:
            rubric = load_rubric(args.rubric)
            verdicts = load_verdicts(args.verdicts, rubric)
            gold = load_verdicts(args.gold, rubric, with_rater=False) if args.gold else None
            result = audit.run(rubric, verdicts, gold)
            out = as_json(result) if args.json else markdown(result)
    except DataError as e:
        sys.stderr.write(f"error: {e}\n")
        return 2
    sys.stdout.write(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
