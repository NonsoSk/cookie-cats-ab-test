"""Tests for the statistical routines.

Where a published or independently computed reference value exists it is used.
Otherwise the test checks a property the routine must satisfy.
"""

import numpy as np
import pytest
from scipy import stats as sps
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportion_confint, proportions_ztest

from abtest import stats


def test_srm_matches_scipy_chisquare():
    chi2, p = stats.srm_test(4_950, 5_050)
    ref = sps.chisquare([4_950, 5_050])
    assert chi2 == pytest.approx(ref.statistic)
    assert p == pytest.approx(ref.pvalue)


def test_srm_with_unequal_design():
    chi2, p = stats.srm_test(900, 100, expected_share_1=0.9)
    assert chi2 == pytest.approx(0.0)
    assert p == pytest.approx(1.0)


def test_wilson_interval_newcombe_example():
    # Newcombe (1998), Statistics in Medicine 17:857-872, worked example 81/263.
    ci = stats.wilson_interval(81, 263)
    assert ci.lower == pytest.approx(0.2553, abs=5e-5)
    assert ci.upper == pytest.approx(0.3662, abs=5e-5)


def test_wilson_interval_matches_statsmodels():
    ci = stats.wilson_interval(8_502, 44_700, conf=0.9)
    ref = proportion_confint(8_502, 44_700, alpha=0.1, method="wilson")
    assert (ci.lower, ci.upper) == pytest.approx(ref)


def test_newcombe_interval_published_example():
    # Newcombe (1998), Statistics in Medicine 17:873-890, Table II, contrast (a):
    # 56/70 - 48/80, method 10 gives (0.0524, 0.3339).
    ci = stats.newcombe_interval(48, 80, 56, 70)
    assert ci.lower == pytest.approx(0.0524, abs=5e-5)
    assert ci.upper == pytest.approx(0.3339, abs=5e-5)


def test_newcombe_interval_is_antisymmetric():
    a = stats.newcombe_interval(48, 80, 56, 70)
    b = stats.newcombe_interval(56, 70, 48, 80)
    assert a.lower == pytest.approx(-b.upper)
    assert a.upper == pytest.approx(-b.lower)


def test_ztest_matches_statsmodels():
    res = stats.two_proportion_ztest(120, 1_000, 150, 1_000)
    z_ref, p_ref = proportions_ztest([150, 120], [1_000, 1_000])
    assert res.z == pytest.approx(z_ref)
    assert res.p_value == pytest.approx(p_ref)
    assert res.diff == pytest.approx(0.03)


def test_wald_interval_by_hand():
    ci = stats.wald_interval(50, 100, 60, 100)
    half = 1.959963984540054 * np.sqrt(0.5 * 0.5 / 100 + 0.6 * 0.4 / 100)
    assert ci.lower == pytest.approx(0.1 - half)
    assert ci.upper == pytest.approx(0.1 + half)


def test_relative_risk_interval_by_hand():
    ratio, ci = stats.relative_risk_interval(20, 100, 30, 100)
    se = np.sqrt(0.8 / 20 + 0.7 / 30)
    assert ratio == pytest.approx(1.5)
    assert ci.lower == pytest.approx(1.5 * np.exp(-1.959963984540054 * se))
    assert ci.upper == pytest.approx(1.5 * np.exp(1.959963984540054 * se))


def test_bootstrap_proportions_agrees_with_wald_at_large_n():
    rng = np.random.default_rng(0)
    draws = stats.bootstrap_diff_proportions(9_000, 45_000, 8_600, 45_000, 200_000, rng)
    boot = stats.percentile_interval(draws)
    wald = stats.wald_interval(9_000, 45_000, 8_600, 45_000)
    assert boot.lower == pytest.approx(wald.lower, abs=1e-4)
    assert boot.upper == pytest.approx(wald.upper, abs=1e-4)


def test_power_equals_alpha_under_null():
    assert stats.power_two_proportions(0.2, 0.2, 10_000, 10_000) == pytest.approx(0.05)


def test_power_matches_simulation():
    rng = np.random.default_rng(1)
    p1, p2, n = 0.19, 0.18, 20_000
    analytic = stats.power_two_proportions(p1, p2, n, n)
    x1 = rng.binomial(n, p1, size=40_000)
    x2 = rng.binomial(n, p2, size=40_000)
    pooled = (x1 + x2) / (2 * n)
    z = (x2 / n - x1 / n) / np.sqrt(pooled * (1 - pooled) * 2 / n)
    simulated = (np.abs(z) > 1.959963984540054).mean()
    assert analytic == pytest.approx(simulated, abs=0.01)


def test_mde_inverts_power():
    mde = stats.mde_two_proportions(0.19, 44_700, 45_489, power=0.8)
    assert stats.power_two_proportions(0.19, 0.19 - mde, 44_700, 45_489) == pytest.approx(0.8)


def test_mde_shrinks_with_sample_size():
    small = stats.mde_two_proportions(0.19, 5_000, 5_000)
    large = stats.mde_two_proportions(0.19, 50_000, 50_000)
    assert large < small
    assert small / large == pytest.approx(np.sqrt(10), rel=0.03)


def test_holm_matches_statsmodels():
    p = [0.01, 0.04, 0.03, 0.20]
    ref = multipletests(p, method="holm")[1]
    assert stats.holm_adjust(p) == pytest.approx(ref)


def test_holm_single_value_unchanged():
    assert stats.holm_adjust([0.03]) == pytest.approx([0.03])


def test_beta_binomial_probability_matches_normal_approximation():
    rng = np.random.default_rng(2)
    summary = stats.beta_binomial_summary(9_000, 45_000, 8_700, 45_000, rng, draws=400_000)
    se = np.sqrt(0.2 * 0.8 / 45_000 + (8_700 / 45_000) * (1 - 8_700 / 45_000) / 45_000)
    approx = sps.norm.cdf((8_700 - 9_000) / 45_000 / se)
    assert summary.prob_treatment_better == pytest.approx(approx, abs=0.003)
    assert summary.expected_loss_choose_treatment > summary.expected_loss_choose_control


def test_frequency_bootstrap_mean_matches_row_bootstrap():
    rng = np.random.default_rng(3)
    sample = rng.negative_binomial(1, 0.05, size=2_000)
    fb = stats.FrequencyBootstrap(sample, 4_000, np.random.default_rng(4))
    rows = np.random.default_rng(5).choice(sample, size=(4_000, sample.size)).mean(axis=1)
    assert fb.mean().mean() == pytest.approx(sample.mean(), rel=0.005)
    assert fb.mean().std() == pytest.approx(rows.std(), rel=0.05)


def test_frequency_bootstrap_quantile_and_share():
    sample = np.repeat([0, 1, 2, 3, 10], [10, 20, 30, 30, 10])
    fb = stats.FrequencyBootstrap(sample, 5_000, np.random.default_rng(6))
    assert np.median(fb.quantile(0.5)) == 2
    share = fb.share_at_least(np.array([0, 3, 11]))
    assert share[:, 0] == pytest.approx(1.0)
    assert share[:, 1].mean() == pytest.approx(0.4, abs=0.01)
    assert share[:, 2] == pytest.approx(0.0)


def test_probability_of_superiority_bounds():
    a = np.arange(10)
    b = np.arange(10) + 100
    u = sps.mannwhitneyu(b, a).statistic
    assert stats.probability_of_superiority(u, a.size, b.size) == pytest.approx(1.0)


def test_stratified_diff_single_stratum_equals_wald():
    est, se, ci, p = stats.stratified_diff([(50, 100, 60, 100)])
    wald = stats.wald_interval(50, 100, 60, 100)
    assert est == pytest.approx(0.1)
    assert (ci.lower, ci.upper) == pytest.approx((wald.lower, wald.upper))
    assert p == pytest.approx(2 * sps.norm.sf(0.1 / se))


def test_stratified_diff_removes_composition_imbalance():
    # Same rates in both arms within each stratum, but arm 2 has more units in the
    # low-rate stratum. The crude difference is negative; the stratified one is zero.
    strata = [(100, 1_000, 200, 2_000), (500, 1_000, 250, 500)]
    crude = (200 + 250) / 2_500 - (100 + 500) / 2_000
    est, _, ci, _ = stats.stratified_diff(strata)
    assert crude < -0.1
    assert est == pytest.approx(0.0)
    assert ci.contains(0.0)
