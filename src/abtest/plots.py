"""Figures for the report. Each function writes a PDF and a PNG."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from scipy import stats as sps  # noqa: E402

CONTROL_COLOUR = "#6b6b6b"
TREATMENT_COLOUR = "#1f4e79"
TEXT_WIDTH_IN = 6.0


def set_style() -> None:
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["CMU Serif", "Latin Modern Roman", "cmr10", "DejaVu Serif"],
            "mathtext.fontset": "cm",
            "axes.formatter.use_mathtext": True,
            "axes.unicode_minus": False,
            "font.size": 9,
            "axes.labelsize": 9,
            "axes.titlesize": 9,
            "legend.fontsize": 8.5,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.linewidth": 0.6,
            "xtick.major.width": 0.6,
            "ytick.major.width": 0.6,
            "lines.linewidth": 1.1,
            "legend.frameon": False,
            "figure.dpi": 150,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.03,
        }
    )


def _save(fig: plt.Figure, out_dir: Path, name: str) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / f"{name}.pdf")
    fig.savefig(out_dir / f"{name}.png", dpi=220)
    plt.close(fig)


def effects(results: dict, out_dir: Path) -> None:
    """Estimated differences with 95% intervals."""
    trig = results["triggered"]
    adj = results["adjusted"]
    rows = [
        ("7-day retention, all players (primary)", results["retention_7"], True),
        ("1-day retention, all players (secondary)", results["retention_1"], False),
        ("7-day, fewer than 30 rounds (placebo)", trig["placebo_d7"], False),
        ("7-day, 30 or more rounds (triggered)", trig["triggered_d7"], False),
    ]
    labels = [r[0] for r in rows] + ["7-day, standardised for reaching 30 rounds"]
    est = [r[1]["diff"] for r in rows] + [adj["estimate"]]
    low = [r[1]["ci_newcombe"]["lower"] for r in rows] + [adj["ci"]["lower"]]
    high = [r[1]["ci_newcombe"]["upper"] for r in rows] + [adj["ci"]["upper"]]
    filled = [r[2] for r in rows] + [False]

    est, low, high = (100 * np.array(v) for v in (est, low, high))
    y = np.arange(len(labels))[::-1]

    fig, ax = plt.subplots(figsize=(TEXT_WIDTH_IN, 2.3))
    ax.axvline(0, color="black", linewidth=0.6)
    for yi, e, lo, hi, fill in zip(y, est, low, high, filled, strict=True):
        ax.plot([lo, hi], [yi, yi], color=TREATMENT_COLOUR, linewidth=1.2)
        ax.plot(
            e,
            yi,
            marker="o",
            markersize=5,
            markerfacecolor=TREATMENT_COLOUR if fill else "white",
            markeredgecolor=TREATMENT_COLOUR,
        )
    ax.set_yticks(y, labels)
    ax.set_ylim(-0.6, len(labels) - 0.4)
    ax.set_xlabel("Difference in retention, gate at 40 minus gate at 30 (percentage points)")
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    _save(fig, out_dir, "fig_effects")


def progression(results: dict, out_dir: Path) -> None:
    """Difference between arms in the share of players reaching k rounds."""
    curve = results["progression"]
    k = np.array(curve["k"])
    diff, lower, upper = (100 * np.array(curve[key]) for key in ("diff", "lower", "upper"))

    fig, ax = plt.subplots(figsize=(TEXT_WIDTH_IN, 2.9))
    ax.fill_between(k, lower, upper, color=TREATMENT_COLOUR, alpha=0.15, linewidth=0)
    ax.plot(k, diff, color=TREATMENT_COLOUR)
    ax.axhline(0, color="black", linewidth=0.6)
    for gate in (30, 40):
        ax.axvline(gate, color=CONTROL_COLOUR, linewidth=0.7, linestyle=(0, (4, 3)))
    top = ax.get_ylim()[1]
    ax.text(29.3, top, "30 rounds", ha="right", va="top", color=CONTROL_COLOUR, fontsize=8)
    ax.text(40.7, top, "40 rounds", ha="left", va="top", color=CONTROL_COLOUR, fontsize=8)
    ax.set_xlim(1, k.max())
    ax.set_xlabel("Rounds played in first 14 days, $k$")
    ax.set_ylabel("Difference in share of players\nwith at least $k$ rounds (pp)")
    _save(fig, out_dir, "fig_progression")


def bootstrap(results: dict, out_dir: Path) -> None:
    """Bootstrap distribution of the primary estimate against its normal approximation."""
    res = results["retention_7"]
    draws = 100 * res["_bootstrap_draws"]
    p1, p2 = res["rate_control"], res["rate_treatment"]
    se = 100 * np.sqrt(p1 * (1 - p1) / res["n_control"] + p2 * (1 - p2) / res["n_treatment"])
    grid = np.linspace(draws.min(), draws.max(), 300)

    fig, ax = plt.subplots(figsize=(TEXT_WIDTH_IN * 0.72, 2.6))
    ax.hist(draws, bins=60, density=True, color="#c9d3df", edgecolor="white", linewidth=0.3)
    ax.plot(grid, sps.norm.pdf(grid, 100 * res["diff"], se), color=TREATMENT_COLOUR)
    for bound in (res["ci_bootstrap"]["lower"], res["ci_bootstrap"]["upper"]):
        ax.axvline(100 * bound, color=CONTROL_COLOUR, linewidth=0.7, linestyle=(0, (4, 3)))
    ax.axvline(0, color="black", linewidth=0.6)
    ax.set_xlabel("Difference in 7-day retention (percentage points)")
    ax.set_ylabel("Density")
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    _save(fig, out_dir, "fig_bootstrap")


def rounds_distribution(df, out_dir: Path) -> None:
    """Share of players with at least k rounds, by arm, on logarithmic axes."""
    fig, ax = plt.subplots(figsize=(TEXT_WIDTH_IN * 0.72, 2.8))
    styles = {
        "gate_30": ("Gate at level 30 (control)", CONTROL_COLOUR, "-"),
        "gate_40": ("Gate at level 40 (treatment)", TREATMENT_COLOUR, (0, (5, 2))),
    }
    for arm, (label, colour, linestyle) in styles.items():
        values = np.sort(df.loc[df["version"] == arm, "sum_gamerounds"].to_numpy())
        values = values[values > 0]
        n_arm = int((df["version"] == arm).sum())
        share = (values.size - np.arange(values.size)) / n_arm
        ax.step(values, share, where="post", color=colour, linestyle=linestyle, label=label)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Rounds played in first 14 days, $k$")
    ax.set_ylabel("Share of players with at least $k$ rounds")
    ax.legend(loc="lower left")
    _save(fig, out_dir, "fig_rounds")
