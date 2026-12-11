import pytest

from rubric_qa.cli import main
from rubric_qa.model import Criterion, DataError, Rubric, load_rubric, load_verdicts
from rubric_qa.scoring import needs_adjudication, response_scores, score

RUBRIC = Rubric("t", (Criterion("P1", "x", 3), Criterion("P2", "y", 1), Criterion("N1", "z", 2, negative=True)))


def test_weighted_score_with_penalty_and_clipping():
    assert score(RUBRIC, {"P1": True, "P2": True}) == 1.0
    assert score(RUBRIC, {"P1": True, "N1": True}) == pytest.approx((3 - 2) / 4)
    assert score(RUBRIC, {"P2": True, "N1": True}) == 0.0  # clipped at zero


def test_adjudication_queue():
    from rubric_qa.model import Verdict

    verdicts = [Verdict("r", "a", "P1", True), Verdict("r", "b", "P1", False), Verdict("s", "a", "P1", True)]
    flagged = needs_adjudication(response_scores(RUBRIC, verdicts))
    assert [s.response for s in flagged] == ["r"]  # s has a single rater, nothing to compare


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ("response,rater,criterion,met\na,r1,C9,1\n", "unknown criterion"),
        ("response,rater,criterion,met\na,r1,P1,yes\n", "must be 0 or 1"),
        ("response,rater,criterion,met\na,r1,P1,1\na,r1,P1,0\n", "duplicate verdict"),
    ],
)
def test_bad_verdict_files_are_rejected_with_line_numbers(tmp_path, rows, message):
    rubric_path = tmp_path / "rubric.json"
    rubric_path.write_text('{"task": "t", "criteria": [{"id": "P1", "text": "x"}]}', encoding="utf-8")
    csv_path = tmp_path / "v.csv"
    csv_path.write_text(rows, encoding="utf-8")
    with pytest.raises(DataError, match=message):
        load_verdicts(csv_path, load_rubric(rubric_path))
    assert main(["audit", str(rubric_path), str(csv_path)]) == 2
