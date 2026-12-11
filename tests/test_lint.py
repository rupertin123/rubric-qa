import pytest

from rubric_qa.lint import compound, lint, too_long, vague
from rubric_qa.model import Criterion, Rubric


@pytest.mark.parametrize(
    "text",
    [
        "The explanation is clear and the assumptions are appropriate",
        "Gives the equivalent stress; states the safety factor",
    ],
)
def test_compound_criteria_are_flagged(text):
    assert compound(text)


@pytest.mark.parametrize(
    "text",
    ["States that stress concentrations and fatigue are ignored", "Uses σ = 32·M/(π·d³) for the bending stress"],
)
def test_a_list_of_nouns_is_not_compound(text):
    assert compound(text) is None


def test_vague_words_need_an_anchor():
    assert vague("Uses appropriate units throughout")
    assert vague("Reports a reasonable safety factor (at least 2)") is None  # the number anchors it
    assert vague('Uses appropriate units, i.e. "MPa" for stress') is None


def test_long_criteria():
    assert too_long(" ".join(["word"] * 36))
    assert too_long(" ".join(["word"] * 35)) is None


def test_rubric_level_rules():
    rubric = Rubric(
        "t",
        (
            Criterion("A", "Reports the safety factor within 1.5 % of 2.24", 0),
            Criterion("B", "Reports the static safety factor within 1.5 % of 2.24", 1, negative=True),
        ),
    )
    rules = {(f.criterion, f.rule) for f in lint(rubric)}
    assert rules == {("A", "bad_weight"), ("B", "near_duplicate")}


def test_rubric_without_positive_criteria():
    rubric = Rubric("t", (Criterion("N", "Uses the Tresca form instead of von Mises", 2, negative=True),))
    assert [(f.criterion, f.rule) for f in lint(rubric)] == [("*", "no_positive")]
