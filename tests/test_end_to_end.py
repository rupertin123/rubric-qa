"""The demo data has planted wording problems, two ambiguous criteria and one careless rater. The audit, run through
the command line exactly as a reviewer would, must report those and nothing else, with or without gold labels."""

import json

import pytest

from rubric_qa import synthetic
from rubric_qa.cli import main


def audit_json(tmp_path, capsys, seed, gold):
    assert main(["demo", str(tmp_path), "--seed", str(seed)]) == 0
    capsys.readouterr()
    args = ["audit", str(tmp_path / "rubric.json"), str(tmp_path / "verdicts.csv"), "--json"]
    if gold:
        args += ["--gold", str(tmp_path / "gold.csv")]
    assert main(args) == 0
    return json.loads(capsys.readouterr().out)


@pytest.mark.parametrize("seed", [7, 1, 2, 3, 4])
@pytest.mark.parametrize("gold", [False, True])
def test_audit_recovers_exactly_the_planted_problems(tmp_path, capsys, seed, gold):
    result = audit_json(tmp_path, capsys, seed, gold)
    assert {(f["criterion"], f["rule"]) for f in result["findings"]} == synthetic.PLANTED_LINT
    assert set(result["ambiguous"]) == synthetic.PLANTED_AMBIGUOUS
    assert set(result["flagged_raters"]) == synthetic.PLANTED_CARELESS


def test_removing_the_careless_rater_raises_agreement_on_clear_criteria(tmp_path, capsys):
    result = audit_json(tmp_path, capsys, 7, gold=False)
    clear = [c for c in result["criteria"] if c["criterion"] not in synthetic.PLANTED_AMBIGUOUS]
    assert min(c["kappa"] for c in clear) > 0.75


def test_markdown_report(tmp_path, capsys):
    main(["demo", str(tmp_path)])
    capsys.readouterr()
    main(["audit", str(tmp_path / "rubric.json"), str(tmp_path / "verdicts.csv")])
    report = capsys.readouterr().out
    assert "Ambiguous criteria (κ < 0.4 and agreement < 85%): C4, C7" in report
    assert "| r5 ⚠ |" in report
