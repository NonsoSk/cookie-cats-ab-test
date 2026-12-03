"""Write analysis results to JSON and to LaTeX fragments read by the report."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------------------
# Formatting
# ---------------------------------------------------------------------------


def integer(value: float) -> str:
    return f"{int(round(value)):,}".replace(",", "{,}")


def percent(value: float, digits: int = 2) -> str:
    return f"{100 * value:.{digits}f}"


def signed(value: float, digits: int = 2, scale: float = 100) -> str:
    """Signed number in math mode, so the minus sign is typeset correctly.

    A non-zero value that would print as zero is given more decimals, so an
    interval bound never appears to sit exactly on zero when it does not.
    """
    scaled = scale * value
    if scaled == 0:
        return "\\ensuremath{0}"
    while scaled != 0 and round(scaled, digits) == 0 and digits < 4:
        digits += 1
    return f"\\ensuremath{{{scaled:+.{digits}f}}}"


def p_value(value: float) -> str:
    if value < 0.0001:
        return "\\ensuremath{<}0.0001"
    if value < 0.01:
        return f"{value:.4f}"
    return f"{value:.3f}"


def interval(ci: dict, digits: int = 2, scale: float = 100) -> str:
    return f"({signed(ci['lower'], digits, scale)}, {signed(ci['upper'], digits, scale)})"


# ---------------------------------------------------------------------------
# JSON
# ---------------------------------------------------------------------------


def _jsonable(obj):
    if isinstance(obj, dict):
        return {k: _jsonable(v) for k, v in obj.items() if not k.startswith("_")}
    if isinstance(obj, list | tuple):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, np.generic):
        return obj.item()
    return obj


def write_json(results: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(_jsonable(results), indent=2) + "\n")


# ---------------------------------------------------------------------------
# LaTeX macros
# ---------------------------------------------------------------------------


def _retention_macros(prefix: str, res: dict) -> dict[str, str]:
    per_100k = {k: 1000 * v for k, v in res["ci_newcombe"].items()}
    out = {
        f"{prefix}NControl": integer(res["n_control"]),
        f"{prefix}NTreatment": integer(res["n_treatment"]),
        f"{prefix}XControl": integer(res["x_control"]),
        f"{prefix}XTreatment": integer(res["x_treatment"]),
        f"{prefix}RateControl": percent(res["rate_control"]),
        f"{prefix}RateTreatment": percent(res["rate_treatment"]),
        f"{prefix}Diff": signed(res["diff"]),
        f"{prefix}AbsDiff": percent(abs(res["diff"])),
        f"{prefix}Lower": signed(res["ci_newcombe"]["lower"]),
        f"{prefix}Upper": signed(res["ci_newcombe"]["upper"]),
        f"{prefix}AbsLower": percent(abs(res["ci_newcombe"]["lower"])),
        f"{prefix}AbsUpper": percent(abs(res["ci_newcombe"]["upper"])),
        f"{prefix}Z": signed(res["z"], 2, 1),
        f"{prefix}P": p_value(res["p_value"]),
        f"{prefix}PFisher": p_value(res["p_fisher"]),
        f"{prefix}Relative": signed(res["ratio"] - 1, 1),
        f"{prefix}RelativeLower": signed(res["ratio_ci"]["lower"] - 1, 1),
        f"{prefix}RelativeUpper": signed(res["ratio_ci"]["upper"] - 1, 1),
        f"{prefix}Mde": percent(res["mde_80"]),
        f"{prefix}BayesProb": percent(res["bayes_prob_treatment_better"], 1),
        f"{prefix}BayesProbControl": percent(1 - res["bayes_prob_treatment_better"], 1),
        f"{prefix}BayesLossTreatment": percent(res["bayes_loss_treatment"]),
        f"{prefix}BayesLossControl": percent(res["bayes_loss_control"], 4),
        f"{prefix}PerHundredK": integer(abs(1000 * 100 * res["diff"])),
        f"{prefix}PerHundredKLow": integer(min(abs(v) for v in per_100k.values()) * 100),
        f"{prefix}PerHundredKHigh": integer(max(abs(v) for v in per_100k.values()) * 100),
    }
    if "p_holm" in res:
        out[f"{prefix}PHolm"] = p_value(res["p_holm"])
    return out


def build_macros(results: dict, validation: dict, environment: dict) -> dict[str, str]:
    srm = results["sample_ratio"]
    d7, d1 = results["retention_7"], results["retention_1"]
    r_all, r_trim = results["rounds_all"], results["rounds_trimmed"]
    trig, trig25 = results["triggered"], results["triggered_cutoff_25"]
    adj, adj25 = results["adjusted"], results["adjusted_cutoff_25"]
    curve = results["progression"]

    def at(k: int, key: str) -> float:
        return curve[key][curve["k"].index(k)]

    macros = {
        "Seed": str(results["seed"]),
        "NBoot": integer(results["n_boot"]),
        "NTotal": integer(validation["n_rows"]),
        "NControl": integer(srm["n_control"]),
        "NTreatment": integer(srm["n_treatment"]),
        "ShareControl": percent(srm["share_control"]),
        "ShareTreatment": percent(1 - srm["share_control"]),
        "SrmImbalance": integer(srm["imbalance"]),
        "SrmChi": f"{srm['chi2']:.2f}",
        "SrmP": p_value(srm["p_value"]),
        "NZeroRounds": integer(validation["n_zero_rounds"]),
        "PctZeroRounds": percent(validation["n_zero_rounds"] / validation["n_rows"], 1),
        "MaxRounds": integer(validation["max_rounds"]),
        "SecondMaxRounds": integer(validation["second_max_rounds"]),
        "NSevenNotOne": integer(validation["n_retained_d7_not_d1"]),
        "NRetainedZeroRounds": integer(validation["n_retained_zero_rounds"]),
        # Rounds
        "RoundsMeanControlAll": f"{r_all['mean_control']:.2f}",
        "RoundsMeanTreatmentAll": f"{r_all['mean_treatment']:.2f}",
        "RoundsDiffAll": signed(r_all["diff_mean"], 2, 1),
        "RoundsLowerAll": signed(r_all["ci_mean"]["lower"], 2, 1),
        "RoundsUpperAll": signed(r_all["ci_mean"]["upper"], 2, 1),
        "RoundsSdControlAll": f"{r_all['sd_control']:.0f}",
        "RoundsSdControl": f"{r_trim['sd_control']:.0f}",
        "RoundsSdTreatment": f"{r_trim['sd_treatment']:.0f}",
        "RoundsMeanControl": f"{r_trim['mean_control']:.2f}",
        "RoundsMeanTreatment": f"{r_trim['mean_treatment']:.2f}",
        "RoundsDiff": signed(r_trim["diff_mean"], 2, 1),
        "RoundsLower": signed(r_trim["ci_mean"]["lower"], 2, 1),
        "RoundsUpper": signed(r_trim["ci_mean"]["upper"], 2, 1),
        "RoundsPMw": p_value(r_trim["p_mannwhitney"]),
        "RoundsPHolm": p_value(r_trim["p_holm"]),
        "RoundsPs": f"{r_trim['prob_superiority']:.3f}",
        "RoundsMedianControl": f"{r_trim['quantiles']['p50']['control']:.0f}",
        "RoundsMedianTreatment": f"{r_trim['quantiles']['p50']['treatment']:.0f}",
        # Reaching the cutoff
        "ReachControl": percent(trig["share_reached_control"]),
        "ReachTreatment": percent(trig["share_reached_treatment"]),
        "ReachDiff": signed(trig["share_reached_diff"]),
        "ReachLower": signed(trig["share_reached_ci"]["lower"]),
        "ReachUpper": signed(trig["share_reached_ci"]["upper"]),
        "ReachP": p_value(trig["share_reached_p"]),
        "ReachTwentyFiveDiff": signed(trig25["share_reached_diff"]),
        "ReachTwentyFiveP": p_value(trig25["share_reached_p"]),
        "CurveTwentyDiff": signed(at(20, "diff")),
        "CurveTwentyLower": signed(at(20, "lower")),
        "CurveTwentyUpper": signed(at(20, "upper")),
        "CurveTenDiff": signed(at(10, "diff")),
        "CurveFiftyDiff": signed(at(50, "diff")),
        "CurveFiftyLower": signed(at(50, "lower")),
        "CurveFiftyUpper": signed(at(50, "upper")),
        "CurveHundredDiff": signed(at(100, "diff")),
        # Standardised estimate
        "AdjDiff": signed(adj["estimate"]),
        "AdjAbsDiff": percent(abs(adj["estimate"])),
        "AdjLower": signed(adj["ci"]["lower"]),
        "AdjUpper": signed(adj["ci"]["upper"]),
        "AdjP": p_value(adj["p_value"]),
        "AdjPerHundredK": integer(abs(1000 * 100 * adj["estimate"])),
        "PartBelow": signed(adj["part_within_below"]),
        "PartReached": signed(adj["part_within_reached"]),
        "PartComposition": signed(adj["part_composition"]),
        "PartReachedShare": f"{100 * adj['part_within_reached'] / adj['crude']:.0f}",
        "PartPreGateShare": (
            f"{100 * (adj['part_within_below'] + adj['part_composition']) / adj['crude']:.0f}"
        ),
        "AdjTwentyFiveDiff": signed(adj25["estimate"]),
        "AdjTwentyFiveLower": signed(adj25["ci"]["lower"]),
        "AdjTwentyFiveUpper": signed(adj25["ci"]["upper"]),
        "AdjTwentyFiveP": p_value(adj25["p_value"]),
        # Bound under the arm imbalance
        "BoundSurplus": integer(results["srm_bound"]["surplus"]),
        "BoundRateTreatment": percent(results["srm_bound"]["rate_treatment"]),
        "BoundDiff": signed(results["srm_bound"]["diff"]),
        "BoundLower": signed(results["srm_bound"]["ci"]["lower"]),
        "BoundUpper": signed(results["srm_bound"]["ci"]["upper"]),
        "BoundP": p_value(results["srm_bound"]["p_value"]),
        # Environment
        "PythonVersion": environment["python"],
        "NumpyVersion": environment["numpy"],
        "ScipyVersion": environment["scipy"],
        "PandasVersion": environment["pandas"],
        "MatplotlibVersion": environment["matplotlib"],
        "DataSha": environment["sha256"][:16],
    }
    macros |= _retention_macros("Seven", d7)
    macros |= _retention_macros("One", d1)
    macros |= _retention_macros("PlaceboSeven", trig["placebo_d7"])
    macros |= _retention_macros("PlaceboOne", trig["placebo_d1"])
    macros |= _retention_macros("TrigSeven", trig["triggered_d7"])
    macros |= _retention_macros("TrigOne", trig["triggered_d1"])
    macros |= _retention_macros("PlaceboSevenAlt", trig25["placebo_d7"])
    macros |= _retention_macros("TrigSevenAlt", trig25["triggered_d7"])
    return macros


def write_macros(macros: dict[str, str], path: Path) -> None:
    lines = ["% Generated by scripts/run_analysis.py. Do not edit."]
    lines += [f"\\newcommand{{\\{name}}}{{{value}}}" for name, value in sorted(macros.items())]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
# LaTeX tables
# ---------------------------------------------------------------------------


def _tabular(spec: str, header: list[str], rows: list[list[str]]) -> str:
    body = [" & ".join(row) + r" \\" if row else r"\addlinespace" for row in rows]
    return "\n".join(
        [
            f"\\begin{{tabular}}{{{spec}}}",
            r"\toprule",
            *header,
            r"\midrule",
            *body,
            r"\bottomrule",
            r"\end{tabular}",
            "",
        ]
    )


def table_retention(results: dict) -> str:
    rows = []
    for label, key, holm in [
        ("7-day retention (primary)", "retention_7", False),
        ("1-day retention (secondary)", "retention_1", True),
    ]:
        res = results[key]
        rows.append(
            [
                label,
                percent(res["rate_control"]),
                percent(res["rate_treatment"]),
                signed(res["diff"]),
                interval(res["ci_newcombe"]),
                p_value(res["p_value"]),
                p_value(res["p_holm"]) if holm else "--",
            ]
        )
    header = [
        r" & \multicolumn{2}{c}{Retention (\%)} & & & & \\",
        r"\cmidrule(lr){2-3}",
        r"Metric & Gate 30 & Gate 40 & Difference (pp) & 95\% interval & $p$ & Holm $p$ \\",
    ]
    return _tabular("lrrrcrr", header, rows)


def table_rounds(results: dict) -> str:
    r_all, r_trim = results["rounds_all"], results["rounds_trimmed"]
    rows = [
        [
            "Mean, all players",
            f"{r_all['mean_control']:.2f}",
            f"{r_all['mean_treatment']:.2f}",
            signed(r_all["diff_mean"], 2, 1),
            interval(r_all["ci_mean"], 2, 1),
        ],
        [
            "Mean, excluding one implausible value",
            f"{r_trim['mean_control']:.2f}",
            f"{r_trim['mean_treatment']:.2f}",
            signed(r_trim["diff_mean"], 2, 1),
            interval(r_trim["ci_mean"], 2, 1),
        ],
    ]
    for label, key in [("Median", "p50"), ("75th percentile", "p75"), ("90th percentile", "p90")]:
        q = r_trim["quantiles"][key]
        rows.append(
            [
                label,
                f"{q['control']:.0f}",
                f"{q['treatment']:.0f}",
                signed(q["treatment"] - q["control"], 0, 1),
                interval(q["ci"], 0, 1),
            ]
        )
    header = [r"Statistic & Gate 30 & Gate 40 & Difference & 95\% interval \\"]
    return _tabular("lrrrc", header, rows)


def table_triggered(results: dict) -> str:
    trig, adj = results["triggered"], results["adjusted"]
    rows = []
    for label, key in [
        ("Under 30 (placebo)", "placebo_d7"),
        ("30 or more (triggered)", "triggered_d7"),
    ]:
        res = trig[key]
        rows.append(
            [
                label,
                integer(res["n_control"]),
                integer(res["n_treatment"]),
                percent(res["rate_control"]),
                percent(res["rate_treatment"]),
                signed(res["diff"]),
                interval(res["ci_newcombe"]),
                p_value(res["p_value"]),
                p_value(res["p_holm"]),
            ]
        )
    rows.append([])
    rows.append(
        [
            "Standardised",
            "",
            "",
            "",
            "",
            signed(adj["estimate"]),
            interval(adj["ci"]),
            p_value(adj["p_value"]),
            "--",
        ]
    )
    header = [
        r" & \multicolumn{2}{c}{Players} & \multicolumn{2}{c}{7-day retention (\%)} & & & & \\",
        r"\cmidrule(lr){2-3}\cmidrule(lr){4-5}",
        r"Rounds played & Gate 30 & Gate 40 & Gate 30 & Gate 40 & Diff. (pp) & 95\% interval "
        r"& $p$ & Holm $p$ \\",
    ]
    return _tabular("lrrrrrcrr", header, rows)


def table_sensitivity(results: dict) -> str:
    rows = [
        [
            row["label"],
            integer(row["n"]),
            signed(row["diff"]),
            interval({"lower": row["lower"], "upper": row["upper"]}),
            p_value(row["p_value"]),
        ]
        for row in results["sensitivity"]
    ]
    adj, adj25 = results["adjusted"], results["adjusted_cutoff_25"]
    n_total = results["sample_ratio"]["n_control"] + results["sample_ratio"]["n_treatment"]
    rows.append([])
    for label, res in [
        ("Standardised, cutoff at 30 rounds", adj),
        ("Standardised, cutoff at 25 rounds", adj25),
    ]:
        rows.append(
            [
                label,
                integer(n_total),
                signed(res["estimate"]),
                interval(res["ci"]),
                p_value(res["p_value"]),
            ]
        )
    bound = results["srm_bound"]
    rows.append(
        [
            "Arm-imbalance bound",
            integer(n_total - bound["surplus"]),
            signed(bound["diff"]),
            interval(bound["ci"]),
            p_value(bound["p_value"]),
        ]
    )
    header = [r"Analysis & Players & Difference (pp) & 95\% interval & $p$ \\"]
    return _tabular("lrrcr", header, rows)


def table_intervals(results: dict) -> str:
    rows = []
    for label, key in [("7-day retention", "retention_7"), ("1-day retention", "retention_1")]:
        res = results[key]
        for method, ci_key in [
            ("Newcombe hybrid score", "ci_newcombe"),
            ("Wald", "ci_wald"),
            ("Bootstrap percentile", "ci_bootstrap"),
            ("Beta-Binomial posterior (credible)", "bayes_ci"),
        ]:
            ci = res[ci_key]
            rows.append(
                [
                    label if method.startswith("Newcombe") else "",
                    method,
                    signed(ci["lower"], 3),
                    signed(ci["upper"], 3),
                    f"{100 * (ci['upper'] - ci['lower']):.3f}",
                ]
            )
        rows.append([])
    header = [r"Metric & Method & Lower (pp) & Upper (pp) & Width (pp) \\"]
    return _tabular("llrrr", header, rows[:-1])


def table_progression(results: dict) -> str:
    curve = results["progression"]
    rows = []
    for k in (1, 5, 10, 20, 25, 30, 35, 40, 45, 50, 60, 80, 100):
        i = curve["k"].index(k)
        rows.append(
            [
                str(k),
                percent(curve["share_control"][i]),
                percent(curve["share_treatment"][i]),
                signed(curve["diff"][i]),
                interval({"lower": curve["lower"][i], "upper": curve["upper"][i]}),
            ]
        )
    header = [
        r" & \multicolumn{2}{c}{Share (\%)} & & \\",
        r"\cmidrule(lr){2-3}",
        r"$k$ & Gate 30 & Gate 40 & Difference (pp) & 95\% interval \\",
    ]
    return _tabular("rrrrc", header, rows)


def write_tables(results: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    tables = {
        "tab_retention": table_retention,
        "tab_rounds": table_rounds,
        "tab_triggered": table_triggered,
        "tab_sensitivity": table_sensitivity,
        "tab_intervals": table_intervals,
        "tab_progression": table_progression,
    }
    for name, build in tables.items():
        (out_dir / f"{name}.tex").write_text(build(results))
