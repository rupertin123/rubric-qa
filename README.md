# rubric-qa

Quality control for **expert-written grading rubrics** used to evaluate AI answers: find criteria that are badly
worded, criteria that raters cannot apply consistently, raters who are careless, and responses whose scores need a
second look. Pure Python, no dependencies.

![CI](https://github.com/rupertin123/rubric-qa/actions/workflows/ci.yml/badge.svg)

## The problem

Rubric-based evaluation is only as good as its weakest criterion. In practice the same few failures repeat:

- **Compound criteria** ("the explanation is clear *and* the assumptions are appropriate") get one yes/no although
  only half may hold.
- **Vague criteria** ("uses appropriate units") turn the score into the rater's taste.
- **Duplicated criteria** count the same thing twice and silently change the weights.
- **Ambiguity only shows up in the data**: experts read a criterion differently, and their verdicts disagree.
- **One careless rater** lowers agreement on every criterion and makes clear criteria look ambiguous.

## The approach

| Step | Method |
|---|---|
| Wording lint | rules for compound, vague (unless anchored by a number, literal, formula or unit), too long, near-duplicate (word Jaccard ≥ 0.6), non-positive weight, no positive criteria |
| Agreement per criterion | Fleiss' κ for binary verdicts with a varying number of raters per item, plus mean pairwise agreement and prevalence; a criterion is *ambiguous* only if κ < 0.40 **and** agreement < 85 %, so the prevalence paradox (κ low because almost everything is "met") is not reported as ambiguity |
| Raters | agreement of each rater with the majority of the **other** raters on the same item (ties skipped), or with gold labels when available; flagged when more than 12 points below the median |
| Order | flagged raters are removed **before** judging the criteria, so one careless person does not make a clear criterion look unclear |
| Adjudication | weighted 0–1 score per response and rater (penalty criteria subtract); responses whose raters differ by more than 0.25 go to a queue |

Input is plain files: `rubric.json` (criteria with id, text, weight, optional `negative`) and `verdicts.csv`
(`response,rater,criterion,met`); gold labels are optional (`response,criterion,met`). Bad files are rejected
with the line number (unknown criterion, verdict other than 0/1, duplicate verdict).

## How to run it

```bash
pip install -e ".[dev]"
rubric-qa demo examples/shaft-rubric      # seeded data with planted problems (already in the repo)
rubric-qa lint examples/shaft-rubric/rubric.json
rubric-qa audit examples/shaft-rubric/rubric.json examples/shaft-rubric/verdicts.csv [--gold examples/shaft-rubric/gold.csv] [--json]
```

## Real output

The example rubric grades an AI answer to a shaft design question (von Mises check under bending and torsion),
rated by five raters, three per response, 120 responses:

```
$ rubric-qa audit examples/shaft-rubric/rubric.json examples/shaft-rubric/verdicts.csv
# Rubric audit: `shaft-bending-torsion`

## Summary

- Wording problems: 4 in 3 criteria
- Ambiguous criteria (κ < 0.4 and agreement < 85%): C4, C7
- Raters flagged: r5
- Responses to adjudicate (after removing flagged raters): 4

## Wording

| Criterion | Rule | Problem |
|---|---|---|
| C4 | compound | joins independent checks; split it into atomic criteria |
| C4 | vague | subjective wording (appropriate, clear) with no observable anchor |
| C7 | vague | subjective wording (appropriate) with no observable anchor |
| C10 | near_duplicate | 91% word overlap with C6 |

## Agreement per criterion

| Criterion | Items | Agreement | Fleiss κ | κ without flagged raters | Met |
|---|---|---|---|---|---|
| C1 | 120 | 88% | 0.74 | 0.88 | 63% |
| C2 | 120 | 87% | 0.74 | 0.87 | 59% |
| C3 | 120 | 84% | 0.67 | 0.81 | 56% |
| C4 ⚠ | 120 | 53% | 0.05 | -0.00 | 55% |
| C5 | 120 | 91% | 0.80 | 0.90 | 63% |
| C6 | 120 | 88% | 0.76 | 0.96 | 59% |
| C7 ⚠ | 120 | 59% | 0.19 | 0.26 | 52% |
| C8 | 120 | 87% | 0.73 | 0.92 | 56% |
| C9 | 120 | 89% | 0.73 | 0.90 | 27% |
| C10 | 120 | 88% | 0.74 | 0.87 | 61% |

## Raters (agreement with consensus of the other raters)

| Rater | Verdicts compared | Agreement |
|---|---|---|
| r1 | 549 | 92.5% |
| r2 | 602 | 90.4% |
| r3 | 592 | 92.9% |
| r4 | 557 | 91.9% |
| r5 ⚠ | 630 | 76.3% |

## Adjudication queue (largest score spread first)

- resp-010: r1 0.53, r2 0.24, r3 0.47
- resp-054: r1 0.59, r2 0.29
- resp-086: r2 0.47, r3 0.24, r4 0.53
- resp-061: r2 0.82, r3 1.00, r4 0.71
```

Removing r5 is what makes the clear criteria look clear again: κ for C6 rises from 0.76 to 0.96, while C4 and C7 stay
near zero, because their problem is the wording, not the raters.

## How it is validated

- **Planted problems, recovered exactly.** `synthetic.py` builds the demo data with known problems: wording issues
  in C4, C7 and C10, raters who flip C4 and C7 35 % of the time, and one rater (r5) who flips 20 % of everything.
  The end-to-end test runs the CLI on five different seeds, with and without gold labels, and requires exactly those
  findings, ambiguous criteria and flagged raters, nothing more and nothing less.
- **Hand-computed statistics.** Fleiss' κ is checked against a worked example (κ = 1/3), its limits (+1, −1) and
  the prevalence paradox; rater agreement against a case with ties and single-rater items.
- **Lint rules** have positive and negative examples (a list of nouns joined by "and" is not compound; a number or
  a quoted unit anchors a vague word).
- **Input validation** and the CLI exit code (2) for bad files.

CI runs `ruff check`, `ruff format --check` and `pytest` on Python 3.11 and 3.12.

## Notes

Built with an AI coding assistant and validated by the tests above. Thresholds (κ 0.40, 85 %, 12 points, 0.25) are
constants at the top of each module, chosen to be conservative; a team would tune them on its own historical data.

MIT licence.
