"""Run the full analysis and write every number, table and figure the report uses.

Usage:
    uv run python scripts/run_analysis.py
"""

from __future__ import annotations

import platform
from pathlib import Path

import matplotlib
import numpy
import pandas
import scipy

from abtest import analysis, data, export, plots

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "cookie_cats.csv"
GENERATED = ROOT / "reports" / "generated"
FIGURES = ROOT / "reports" / "figures"

# Fixed so that bootstrap and posterior draws are reproducible.
SEED = 20260417


def main() -> None:
    df = data.load_raw(RAW)
    validation = data.validate(df).to_dict()
    results = analysis.run_all(df, SEED)
    results["validation"] = validation

    environment = {
        "python": platform.python_version(),
        "numpy": numpy.__version__,
        "scipy": scipy.__version__,
        "pandas": pandas.__version__,
        "matplotlib": matplotlib.__version__,
        "sha256": data.RAW_SHA256,
    }

    export.write_json(results, GENERATED / "results.json")
    export.write_macros(
        export.build_macros(results, validation, environment), GENERATED / "numbers.tex"
    )
    export.write_tables(results, GENERATED)

    plots.set_style()
    plots.effects(results, FIGURES)
    plots.progression(results, FIGURES)
    plots.bootstrap(results, FIGURES)
    plots.rounds_distribution(df[df["sum_gamerounds"] < analysis.IMPLAUSIBLE_ROUNDS], FIGURES)

    d7 = results["retention_7"]
    print(f"Players: {validation['n_rows']:,}")
    print(
        f"7-day retention difference: {100 * d7['diff']:+.2f} pp "
        f"(95% CI {100 * d7['ci_newcombe']['lower']:+.2f} to "
        f"{100 * d7['ci_newcombe']['upper']:+.2f}), p = {d7['p_value']:.4f}"
    )
    print(f"Outputs written to {GENERATED.relative_to(ROOT)} and {FIGURES.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
