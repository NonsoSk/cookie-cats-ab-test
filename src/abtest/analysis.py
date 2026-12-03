"""The analyses set out in docs/analysis_plan.md.

Each function takes the validated data frame and returns plain dictionaries, so the
results can be written to JSON and read by the report without re-running anything.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats as sps

from abtest import stats
from abtest.data import CONTROL, TREATMENT

ALPHA = 0.05
CONF = 1 - ALPHA
N_BOOT = 10_000
TRIGGER_ROUNDS = 30
IMPLAUSIBLE_ROUNDS = 10_000


def _counts(df: pd.DataFrame, metric: str) -> tuple[int, int, int, int]:
    control = df.loc[df["version"] == CONTROL, metric]
    treatment = df.loc[df["version"] == TREATMENT, metric]
    return int(control.sum()), int(control.size), int(treatment.sum()), int(treatment.size)


def _interval(ci: stats.Interval) -> dict:
    return {"lower": ci.lower, "upper": ci.upper}


def sample_ratio(df: pd.DataFrame) -> dict:
    n1 = int((df["version"] == CONTROL).sum())
    n2 = int((df["version"] == TREATMENT).sum())
    chi2, p = stats.srm_test(n1, n2)
    return {
        "n_control": n1,
        "n_treatment": n2,
        "share_control": n1 / (n1 + n2),
        "chi2": chi2,
        "p_value": p,
        "imbalance": n2 - n1,
    }


def retention(df: pd.DataFrame, metric: str, rng: np.random.Generator) -> dict:
    """Full set of estimates for one retention metric."""
    x1, n1, x2, n2 = _counts(df, metric)
    test = stats.two_proportion_ztest(x1, n1, x2, n2)
    boot = stats.bootstrap_diff_proportions(x1, n1, x2, n2, N_BOOT, rng)
    ratio, ratio_ci = stats.relative_risk_interval(x1, n1, x2, n2, CONF)
    bayes = stats.beta_binomial_summary(x1, n1, x2, n2, rng)
    fisher = sps.fisher_exact([[x2, n2 - x2], [x1, n1 - x1]])
    return {
        "metric": metric,
        "x_control": x1,
        "n_control": n1,
        "x_treatment": x2,
        "n_treatment": n2,
        "rate_control": test.p1,
        "rate_treatment": test.p2,
        "wilson_control": _interval(stats.wilson_interval(x1, n1, CONF)),
        "wilson_treatment": _interval(stats.wilson_interval(x2, n2, CONF)),
        "diff": test.diff,
        "se_pooled": test.se_pooled,
        "z": test.z,
        "p_value": test.p_value,
        "p_fisher": float(fisher.pvalue),
        "ci_newcombe": _interval(stats.newcombe_interval(x1, n1, x2, n2, CONF)),
        "ci_wald": _interval(stats.wald_interval(x1, n1, x2, n2, CONF)),
        "ci_bootstrap": _interval(stats.percentile_interval(boot, CONF)),
        "bootstrap_se": float(boot.std(ddof=1)),
        "ratio": ratio,
        "ratio_ci": _interval(ratio_ci),
        "mde_80": stats.mde_two_proportions(test.p1, n1, n2, ALPHA, 0.80),
        "bayes_prob_treatment_better": bayes.prob_treatment_better,
        "bayes_loss_treatment": bayes.expected_loss_choose_treatment,
        "bayes_loss_control": bayes.expected_loss_choose_control,
        "bayes_ci": _interval(bayes.credible_interval),
        "_bootstrap_draws": boot,
    }


def rounds(df: pd.DataFrame, rng: np.random.Generator) -> dict:
    """Guardrail analysis of rounds played."""
    control = df.loc[df["version"] == CONTROL, "sum_gamerounds"].to_numpy()
    treatment = df.loc[df["version"] == TREATMENT, "sum_gamerounds"].to_numpy()
    boot_c = stats.FrequencyBootstrap(control, N_BOOT, rng)
    boot_t = stats.FrequencyBootstrap(treatment, N_BOOT, rng)

    mean_draws = boot_t.mean() - boot_c.mean()
    mwu = sps.mannwhitneyu(treatment, control, alternative="two-sided")

    quantiles = {}
    for label, q in {"p50": 0.50, "p75": 0.75, "p90": 0.90}.items():
        draws = boot_t.quantile(q) - boot_c.quantile(q)
        quantiles[label] = {
            "control": float(np.quantile(control, q, method="inverted_cdf")),
            "treatment": float(np.quantile(treatment, q, method="inverted_cdf")),
            "ci": _interval(stats.percentile_interval(draws, CONF)),
        }

    return {
        "n_control": int(control.size),
        "n_treatment": int(treatment.size),
        "mean_control": float(control.mean()),
        "mean_treatment": float(treatment.mean()),
        "sd_control": float(control.std(ddof=1)),
        "sd_treatment": float(treatment.std(ddof=1)),
        "max_control": int(control.max()),
        "max_treatment": int(treatment.max()),
        "diff_mean": float(treatment.mean() - control.mean()),
        "ci_mean": _interval(stats.percentile_interval(mean_draws, CONF)),
        "p_mannwhitney": float(mwu.pvalue),
        "prob_superiority": stats.probability_of_superiority(
            float(mwu.statistic), control.size, treatment.size
        ),
        "quantiles": quantiles,
    }


def progression_curve(df: pd.DataFrame, rng: np.random.Generator, max_rounds: int = 100) -> dict:
    """Share of players reaching at least k rounds, by arm, for k = 1..max_rounds."""
    thresholds = np.arange(1, max_rounds + 1)
    control = df.loc[df["version"] == CONTROL, "sum_gamerounds"].to_numpy()
    treatment = df.loc[df["version"] == TREATMENT, "sum_gamerounds"].to_numpy()

    share_c = np.array([(control >= k).mean() for k in thresholds])
    share_t = np.array([(treatment >= k).mean() for k in thresholds])

    draws = stats.FrequencyBootstrap(treatment, N_BOOT, rng).share_at_least(
        thresholds
    ) - stats.FrequencyBootstrap(control, N_BOOT, rng).share_at_least(thresholds)
    lower, upper = np.quantile(draws, [ALPHA / 2, 1 - ALPHA / 2], axis=0)
    return {
        "k": thresholds.tolist(),
        "share_control": share_c.tolist(),
        "share_treatment": share_t.tolist(),
        "diff": (share_t - share_c).tolist(),
        "lower": lower.tolist(),
        "upper": upper.tolist(),
    }


def triggered(df: pd.DataFrame, rng: np.random.Generator, cutoff: int = TRIGGER_ROUNDS) -> dict:
    """Placebo and triggered estimates, split at ``cutoff`` rounds."""
    below = df[df["sum_gamerounds"] < cutoff]
    reached = df[df["sum_gamerounds"] >= cutoff]

    reach_flag = df.assign(reached=df["sum_gamerounds"] >= cutoff)
    x1, n1, x2, n2 = _counts(reach_flag, "reached")
    reach_test = stats.two_proportion_ztest(x1, n1, x2, n2)

    out = {
        "cutoff": cutoff,
        "share_reached_control": reach_test.p1,
        "share_reached_treatment": reach_test.p2,
        "share_reached_diff": reach_test.diff,
        "share_reached_p": reach_test.p_value,
        "share_reached_ci": _interval(stats.newcombe_interval(x1, n1, x2, n2, CONF)),
        "placebo_d1": retention(below, "retention_1", rng),
        "placebo_d7": retention(below, "retention_7", rng),
        "triggered_d1": retention(reached, "retention_1", rng),
        "triggered_d7": retention(reached, "retention_7", rng),
    }
    adjusted = stats.holm_adjust([out["placebo_d7"]["p_value"], out["triggered_d7"]["p_value"]])
    out["placebo_d7"]["p_holm"] = float(adjusted[0])
    out["triggered_d7"]["p_holm"] = float(adjusted[1])
    return out


def adjusted(df: pd.DataFrame, cutoff: int = TRIGGER_ROUNDS) -> dict:
    """7-day retention difference standardised for whether a player reached ``cutoff``.

    Post hoc: added after the placebo checks showed the arms differ in the share of
    players reaching the cutoff. Also returns the split of the crude difference
    into its within-stratum and composition parts.
    """
    below = df[df["sum_gamerounds"] < cutoff]
    reached = df[df["sum_gamerounds"] >= cutoff]
    cells = [_counts(below, "retention_7"), _counts(reached, "retention_7")]
    estimate, se, ci, p_value = stats.stratified_diff(cells, CONF)

    total = len(df)
    w_below, w_reached = len(below) / total, len(reached) / total
    d_below = cells[0][2] / cells[0][3] - cells[0][0] / cells[0][1]
    d_reached = cells[1][2] / cells[1][3] - cells[1][0] / cells[1][1]
    x1, n1, x2, n2 = _counts(df, "retention_7")
    crude = x2 / n2 - x1 / n1
    within_below = w_below * d_below
    within_reached = w_reached * d_reached
    return {
        "cutoff": cutoff,
        "estimate": estimate,
        "se": se,
        "ci": _interval(ci),
        "p_value": p_value,
        "crude": crude,
        "part_within_below": within_below,
        "part_within_reached": within_reached,
        "part_composition": crude - within_below - within_reached,
    }


def srm_bound(df: pd.DataFrame) -> dict:
    """Primary estimate under the least favourable reading of the arm imbalance.

    Supposes the larger arm's surplus over an even split consists entirely of
    records that should not be there and that none of them was retained. Removing
    them raises that arm's retention rate as far as the imbalance allows.
    """
    x1, n1, x2, n2 = _counts(df, "retention_7")
    surplus = n2 - n1
    if surplus < 0:
        raise ValueError("Bound is written for a surplus in the treatment arm.")
    n2_bound = n2 - surplus
    test = stats.two_proportion_ztest(x1, n1, x2, n2_bound)
    return {
        "surplus": surplus,
        "rate_treatment": test.p2,
        "diff": test.diff,
        "p_value": test.p_value,
        "ci": _interval(stats.newcombe_interval(x1, n1, x2, n2_bound, CONF)),
    }


def sensitivity(df: pd.DataFrame, rng: np.random.Generator) -> list[dict]:
    """Primary estimate re-computed under the alternatives listed in the plan."""
    primary = retention(df, "retention_7", rng)
    no_zero = retention(df[df["sum_gamerounds"] > 0], "retention_7", rng)
    no_outlier = retention(df[df["sum_gamerounds"] < IMPLAUSIBLE_ROUNDS], "retention_7", rng)

    def row(label: str, res: dict, ci_key: str, p_key: str = "p_value") -> dict:
        return {
            "label": label,
            "n": res["n_control"] + res["n_treatment"],
            "diff": res["diff"],
            "lower": res[ci_key]["lower"],
            "upper": res[ci_key]["upper"],
            "p_value": res[p_key],
        }

    return [
        row("Primary ($z$-test, Newcombe interval)", primary, "ci_newcombe"),
        row("Wald interval", primary, "ci_wald"),
        row("Bootstrap percentile interval", primary, "ci_bootstrap"),
        row("Fisher's exact test", primary, "ci_newcombe", "p_fisher"),
        row("Excluding players with zero rounds", no_zero, "ci_newcombe"),
        row("Excluding the implausible rounds value", no_outlier, "ci_newcombe"),
    ]


def run_all(df: pd.DataFrame, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    d7 = retention(df, "retention_7", rng)
    d1 = retention(df, "retention_1", rng)
    rounds_all = rounds(df, rng)
    rounds_trimmed = rounds(df[df["sum_gamerounds"] < IMPLAUSIBLE_ROUNDS], rng)

    secondary = stats.holm_adjust([d1["p_value"], rounds_trimmed["p_mannwhitney"]])
    d1["p_holm"] = float(secondary[0])
    rounds_trimmed["p_holm"] = float(secondary[1])

    return {
        "seed": seed,
        "n_boot": N_BOOT,
        "alpha": ALPHA,
        "sample_ratio": sample_ratio(df),
        "retention_7": d7,
        "retention_1": d1,
        "rounds_all": rounds_all,
        "rounds_trimmed": rounds_trimmed,
        "progression": progression_curve(df[df["sum_gamerounds"] < IMPLAUSIBLE_ROUNDS], rng),
        "triggered": triggered(df, rng),
        "triggered_cutoff_25": triggered(df, rng, cutoff=25),
        "srm_bound": srm_bound(df),
        "adjusted": adjusted(df),
        "adjusted_cutoff_25": adjusted(df, cutoff=25),
        "sensitivity": sensitivity(df, rng),
    }
