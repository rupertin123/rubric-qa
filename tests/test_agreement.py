import pytest

from rubric_qa.agreement import CriterionAgreement, RaterAgreement, fleiss_kappa, outlier_raters, per_rater
from rubric_qa.model import Verdict

T, F = True, False


def test_fleiss_kappa_hand_computed():
    # pairwise agreement per item: 1/3, 1, 1/3, 1 → 2/3; P(met) = 0.5 → Pe = 0.5 → κ = (2/3 − 0.5)/0.5 = 1/3
    kappa, observed, prevalence = fleiss_kappa([[T, T, F], [T, T, T], [F, F, T], [F, F, F]])
    assert (kappa, observed, prevalence) == pytest.approx((1 / 3, 2 / 3, 0.5))


def test_fleiss_kappa_limits_and_single_rated_items():
    assert fleiss_kappa([[T, T], [F, F]])[0] == pytest.approx(1)
    assert fleiss_kappa([[T, F], [T, F]])[0] == pytest.approx(-1)
    assert fleiss_kappa([[T]])[0] != fleiss_kappa([[T]])[0]  # NaN: nothing to compare


def test_prevalence_paradox_is_not_called_ambiguous():
    # 49 items all met by both raters, one disagreement: κ is low because nearly everything is "met",
    # but 98 % agreement says the criterion is clear.
    kappa, percent, prevalence = fleiss_kappa([[T, T]] * 49 + [[T, F]])
    c = CriterionAgreement("C", 50, percent, kappa, prevalence)
    assert kappa < 0.4 and not c.ambiguous


def _v(resp, rater, met):
    return Verdict(resp, rater, "C1", met)


def test_rater_agreement_skips_ties_and_uses_gold_when_given():
    verdicts = [_v("a", "r1", T), _v("a", "r2", T), _v("a", "r3", F), _v("b", "r1", T), _v("b", "r2", F)]
    by = {r.rater: r for r in per_rater(verdicts)}
    # item a: r1 and r2 each face a tie (T vs F) and are skipped; r3 faces (T, T) and disagrees.
    # item b: each rater has a single other rater, too few for a majority.
    assert set(by) == {"r3"} and (by["r3"].compared, by["r3"].agreement) == (1, 0)
    gold = [Verdict("a", "gold", "C1", F), Verdict("b", "gold", "C1", F)]
    by_gold = {r.rater: r for r in per_rater(verdicts, gold)}
    assert by_gold["r1"].agreement == 0 and by_gold["r3"].agreement == 1


def test_outliers_need_enough_raters_and_verdicts():
    few = [RaterAgreement("r1", 100, 0.9, "x"), RaterAgreement("r2", 100, 0.5, "x")]
    assert outlier_raters(few) == []
    many = few + [RaterAgreement("r3", 100, 0.91, "x"), RaterAgreement("r4", 5, 0.1, "x")]
    assert [r.rater for r in outlier_raters(many)] == ["r2"]  # r4 has too few verdicts to be judged
