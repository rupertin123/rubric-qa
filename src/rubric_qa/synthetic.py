"""Seeded demo data with planted problems, so every finding of the audit has a known right answer.

The rubric grades an AI answer to a shaft design question (von Mises check of a shaft under bending and torsion).
Planted problems:
  - wording: C4 is compound and vague, C7 is vague, C10 near-duplicates C6;
  - ambiguity: raters flip their verdict on C4 and C7 far more often than on the other criteria;
  - one careless rater, r5, flips verdicts at random on every criterion.
"""

from __future__ import annotations

import random

from .model import Criterion, Rubric, Verdict

RUBRIC = Rubric(
    "shaft-bending-torsion",
    (
        Criterion("C1", "Uses σ = 32·M/(π·d³) for the bending stress", 2),
        Criterion("C2", "Uses τ = 16·T/(π·d³) for the torsional shear stress", 2),
        Criterion("C3", "Combines the stresses with von Mises, σ_eq = √(σ² + 3τ²)", 3),
        Criterion("C4", "The explanation is clear and the assumptions are appropriate", 1),
        Criterion("C5", "Reports σ_eq within 1 % of 156.5 MPa", 3),
        Criterion("C6", "Reports the safety factor within 1.5 % of 2.24", 2),
        Criterion("C7", "Uses appropriate units throughout", 1),
        Criterion("C8", "States that stress concentrations and fatigue are ignored", 1),
        Criterion("C9", "Uses the Tresca form √(σ² + 4τ²) instead of von Mises", 3, negative=True),
        Criterion("C10", "Reports the static safety factor within 1.5 % of 2.24", 2),
    ),
)

PLANTED_LINT = {("C4", "compound"), ("C4", "vague"), ("C7", "vague"), ("C10", "near_duplicate")}
PLANTED_AMBIGUOUS = {"C4", "C7"}
PLANTED_CARELESS = {"r5"}

RATERS = ("r1", "r2", "r3", "r4", "r5")
BASE_FLIP = 0.03
AMBIGUOUS_FLIP = 0.35
CARELESS_FLIP = 0.20


def generate(responses: int = 120, raters_per_response: int = 3, seed: int = 7) -> tuple[list[Verdict], list[Verdict]]:
    """Return (rater verdicts, gold verdicts). Gold is the latent truth, as an adjudicator would record it."""
    rng = random.Random(seed)
    verdicts: list[Verdict] = []
    gold: list[Verdict] = []
    for n in range(responses):
        resp = f"resp-{n:03d}"
        truth = {c.id: rng.random() < (0.2 if c.negative else 0.6) for c in RUBRIC.criteria}
        truth["C10"] = truth["C6"]  # the duplicate criterion checks the same thing
        gold += [Verdict(resp, "gold", cid, met) for cid, met in truth.items()]
        start = n % len(RATERS)
        for rater in (RATERS[(start + k) % len(RATERS)] for k in range(raters_per_response)):
            for cid, met in truth.items():
                flip = BASE_FLIP
                if cid in PLANTED_AMBIGUOUS:
                    flip = AMBIGUOUS_FLIP
                if rater in PLANTED_CARELESS:
                    flip = max(flip, CARELESS_FLIP)
                verdicts.append(Verdict(resp, rater, cid, met ^ (rng.random() < flip)))
    return verdicts, gold
