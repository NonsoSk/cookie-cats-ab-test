"""Statistical routines for a two-arm experiment.

Conventions used throughout:

* Arm 1 is control and arm 2 is treatment.
* Differences are treatment minus control.
* ``x`` is a count of successes and ``n`` a count of units.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import optimize, stats


@dataclass(frozen=True)
class Interval:
    lower: float
    upper: float

    def contains(self, value: float) -> bool:
        return self.lower <= value <= self.upper


@dataclass(frozen=True)
class ZTestResult:
    p1: float
    p2: float
    diff: float
    se_pooled: float
    z: float
    p_value: float


def _z(conf: float) -> float:
    return float(stats.norm.ppf(1 - (1 - conf) / 2))


# ---------------------------------------------------------------------------
# Design checks
# ---------------------------------------------------------------------------


def srm_test(n1: int, n2: int, expected_share_1: float = 0.5) -> tuple[float, float]:
    """Chi-square goodness-of-fit test for sample ratio mismatch.

    Returns the statistic and p-value for the hypothesis that units were assigned
    to arm 1 with probability ``expected_share_1``.
    """
    total = n1 + n2
    expected = np.array([total * expected_share_1, total * (1 - expected_share_1)])
    observed = np.array([n1, n2])
    chi2 = float(((observed - expected) ** 2 / expected).sum())
    return chi2, float(stats.chi2.sf(chi2, df=1))


# ---------------------------------------------------------------------------
# Proportions
# ---------------------------------------------------------------------------


def wilson_interval(x: int, n: int, conf: float = 0.95) -> Interval:
    """Wilson score interval for a single proportion."""
    z = _z(conf)
    p = x / n
    centre = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    half = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return Interval(float(centre - half), float(centre + half))


def two_proportion_ztest(x1: int, n1: int, x2: int, n2: int) -> ZTestResult:
    """Two-sided z-test for equality of two proportions, pooled variance."""
    p1, p2 = x1 / n1, x2 / n2
    pooled = (x1 + x2) / (n1 + n2)
    se = float(np.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2)))
    z = (p2 - p1) / se
    return ZTestResult(p1, p2, p2 - p1, se, float(z), float(2 * stats.norm.sf(abs(z))))


def wald_interval(x1: int, n1: int, x2: int, n2: int, conf: float = 0.95) -> Interval:
    """Wald interval for p2 - p1, unpooled variance."""
    p1, p2 = x1 / n1, x2 / n2
    half = _z(conf) * np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    return Interval(float(p2 - p1 - half), float(p2 - p1 + half))


def newcombe_interval(x1: int, n1: int, x2: int, n2: int, conf: float = 0.95) -> Interval:
    """Newcombe hybrid score interval for p2 - p1 (Newcombe 1998, method 10).

    Built from the Wilson limits of each proportion. It keeps close to nominal
    coverage where the Wald interval does not, and never leaves [-1, 1].
    """
    p1, p2 = x1 / n1, x2 / n2
    w1 = wilson_interval(x1, n1, conf)
    w2 = wilson_interval(x2, n2, conf)
    diff = p2 - p1
    lower = diff - np.sqrt((p2 - w2.lower) ** 2 + (w1.upper - p1) ** 2)
    upper = diff + np.sqrt((w2.upper - p2) ** 2 + (p1 - w1.lower) ** 2)
    return Interval(float(lower), float(upper))


def relative_risk_interval(
    x1: int, n1: int, x2: int, n2: int, conf: float = 0.95
) -> tuple[float, Interval]:
    """Ratio p2 / p1 with the Katz log-scale interval."""
    p1, p2 = x1 / n1, x2 / n2
    ratio = p2 / p1
    se_log = np.sqrt((1 - p1) / x1 + (1 - p2) / x2)
    z = _z(conf)
    return float(ratio), Interval(
        float(ratio * np.exp(-z * se_log)), float(ratio * np.exp(z * se_log))
    )


def bootstrap_diff_proportions(
    x1: int,
    n1: int,
    x2: int,
    n2: int,
    n_boot: int,
    rng: np.random.Generator,
) -> np.ndarray:
    """Bootstrap distribution of p2 - p1.

    Resampling ``n`` binary outcomes with replacement and counting successes is a
    Binomial(n, x/n) draw, so the nonparametric bootstrap can be taken directly
    from the binomial without materialising the resamples.
    """
    b1 = rng.binomial(n1, x1 / n1, size=n_boot) / n1
    b2 = rng.binomial(n2, x2 / n2, size=n_boot) / n2
    return b2 - b1


def percentile_interval(draws: np.ndarray, conf: float = 0.95) -> Interval:
    alpha = 1 - conf
    lower, upper = np.quantile(draws, [alpha / 2, 1 - alpha / 2])
    return Interval(float(lower), float(upper))


def stratified_diff(
    strata: list[tuple[int, int, int, int]], conf: float = 0.95
) -> tuple[float, float, Interval, float]:
    """Post-stratified estimate of p2 - p1.

    ``strata`` holds one ``(x1, n1, x2, n2)`` tuple per stratum. Stratum
    differences are combined with weights equal to each stratum's share of all
    units, pooled over arms, so both arms are standardised to the same mix.

    Returns the estimate, its standard error, a normal-theory interval and the
    two-sided p-value. The stratifying variable must not be affected by treatment.
    """
    total = sum(n1 + n2 for _, n1, _, n2 in strata)
    estimate = 0.0
    variance = 0.0
    for x1, n1, x2, n2 in strata:
        weight = (n1 + n2) / total
        p1, p2 = x1 / n1, x2 / n2
        estimate += weight * (p2 - p1)
        variance += weight**2 * (p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    se = float(np.sqrt(variance))
    half = _z(conf) * se
    p_value = float(2 * stats.norm.sf(abs(estimate / se)))
    return float(estimate), se, Interval(float(estimate - half), float(estimate + half)), p_value


# ---------------------------------------------------------------------------
# Power
# ---------------------------------------------------------------------------


def power_two_proportions(p1: float, p2: float, n1: int, n2: int, alpha: float = 0.05) -> float:
    """Power of the two-sided pooled z-test under the alternative (p1, p2).

    Normal approximation: the statistic is standardised with the pooled standard
    error under the null and has the unpooled standard error under the alternative.
    """
    pooled = (n1 * p1 + n2 * p2) / (n1 + n2)
    se0 = np.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    se1 = np.sqrt(p1 * (1 - p1) / n1 + p2 * (1 - p2) / n2)
    crit = stats.norm.ppf(1 - alpha / 2)
    delta = p2 - p1
    upper = stats.norm.sf((crit * se0 - delta) / se1)
    lower = stats.norm.cdf((-crit * se0 - delta) / se1)
    return float(upper + lower)


def mde_two_proportions(
    p1: float, n1: int, n2: int, alpha: float = 0.05, power: float = 0.80
) -> float:
    """Smallest absolute decrease from ``p1`` detectable with the given power.

    Solved for a decrease. The variance under the alternative depends on the
    direction, so the detectable increase differs slightly; at the sample sizes
    and rates used here the two agree to about 0.01 percentage points.
    """

    def gap(delta: float) -> float:
        return power_two_proportions(p1, p1 - delta, n1, n2, alpha) - power

    return float(optimize.brentq(gap, 1e-9, p1 - 1e-9))


# ---------------------------------------------------------------------------
# Multiplicity
# ---------------------------------------------------------------------------


def holm_adjust(p_values: list[float] | np.ndarray) -> np.ndarray:
    """Holm step-down adjusted p-values, returned in the input order."""
    p = np.asarray(p_values, dtype=float)
    m = p.size
    order = np.argsort(p)
    scaled = (m - np.arange(m)) * p[order]
    adjusted_sorted = np.minimum(np.maximum.accumulate(scaled), 1.0)
    adjusted = np.empty(m)
    adjusted[order] = adjusted_sorted
    return adjusted


# ---------------------------------------------------------------------------
# Bayesian summary
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class BetaBinomialSummary:
    prob_treatment_better: float
    expected_loss_choose_treatment: float
    expected_loss_choose_control: float
    credible_interval: Interval


def beta_binomial_summary(
    x1: int,
    n1: int,
    x2: int,
    n2: int,
    rng: np.random.Generator,
    draws: int = 1_000_000,
    prior: tuple[float, float] = (1.0, 1.0),
    conf: float = 0.95,
) -> BetaBinomialSummary:
    """Posterior summary for p2 - p1 under independent Beta priors.

    Expected loss of a choice is the posterior mean of the retention given up if
    that choice turns out to be the worse arm.
    """
    a, b = prior
    post1 = rng.beta(a + x1, b + n1 - x1, size=draws)
    post2 = rng.beta(a + x2, b + n2 - x2, size=draws)
    diff = post2 - post1
    return BetaBinomialSummary(
        prob_treatment_better=float((diff > 0).mean()),
        expected_loss_choose_treatment=float(np.maximum(-diff, 0).mean()),
        expected_loss_choose_control=float(np.maximum(diff, 0).mean()),
        credible_interval=percentile_interval(diff, conf),
    )


# ---------------------------------------------------------------------------
# Count outcomes
# ---------------------------------------------------------------------------


class FrequencyBootstrap:
    """Bootstrap for statistics of a discrete sample, via its frequency table.

    A resample of size ``n`` from a sample with distinct values ``v_1..v_k`` and
    counts ``c_1..c_k`` is a Multinomial(n, c/n) draw over the values. Working on
    the table gives the same bootstrap distribution as resampling rows, at a small
    fraction of the memory when ``k`` is much smaller than ``n``.
    """

    def __init__(self, sample: np.ndarray, n_boot: int, rng: np.random.Generator):
        values, counts = np.unique(np.asarray(sample), return_counts=True)
        self.values = values.astype(float)
        self.n = int(counts.sum())
        self.counts = rng.multinomial(self.n, counts / self.n, size=n_boot)

    def mean(self) -> np.ndarray:
        return self.counts @ self.values / self.n

    def quantile(self, q: float) -> np.ndarray:
        """Bootstrap draws of the ``q`` quantile (inverse-CDF definition)."""
        cdf = np.cumsum(self.counts, axis=1) / self.n
        idx = (cdf >= q).argmax(axis=1)
        return self.values[idx]

    def share_at_least(self, thresholds: np.ndarray) -> np.ndarray:
        """Bootstrap draws of P(X >= t) for each threshold; shape (n_boot, len(t))."""
        below = np.searchsorted(self.values, thresholds, side="left")
        cum = np.concatenate(
            [np.zeros((self.counts.shape[0], 1)), np.cumsum(self.counts, axis=1)], axis=1
        )
        return 1 - cum[:, below] / self.n


def probability_of_superiority(u_statistic: float, n1: int, n2: int) -> float:
    """P(X2 > X1) + 0.5 P(X2 = X1), from the Mann-Whitney U statistic of sample 2."""
    return float(u_statistic / (n1 * n2))
