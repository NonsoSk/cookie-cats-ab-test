# Cookie Cats gate experiment: should the first gate move from level 30 to level 40?

An independent analysis of a public A/B test dataset from the mobile game Cookie
Cats, written up as an experiment readout for a product decision.

- **Report:** [`reports/report.pdf`](reports/report.pdf)
- **Review of a flawed readout of the same data:** [`review/review_memo.pdf`](review/review_memo.pdf)
- **Analysis plan, fixed before outcomes were examined:** [`docs/analysis_plan.md`](docs/analysis_plan.md)
- **Decision log:** [`DECISIONS.md`](DECISIONS.md)

## The question

Cookie Cats makes players wait, or pay, when they reach a gate in the level
sequence. The first gate has been at level 30. In this experiment 90,189 new
players were randomly given a version with the gate at level 30 (control) or at
level 40 (treatment). The decision is whether to move the gate.

## The answer

Keep the gate at level 30.

| Metric | Gate 30 | Gate 40 | Difference | 95% interval | p |
|---|---|---|---|---|---|
| 7-day retention (primary) | 19.02% | 18.20% | -0.82 pp | -1.33 to -0.31 | 0.0016 |
| 1-day retention | 44.82% | 44.23% | -0.59 pp | -1.24 to +0.06 | 0.074 |
| Mean rounds played (guardrail) | 51.34 | 51.30 | -0.04 | -1.37 to +1.31 | |

The interval for the primary metric lies entirely below zero, which under the
decision rule set in advance means the change should not ship.

## What a quick analysis of this dataset misses

The headline result is easy to reproduce. The more useful finding is that the arms
were not quite equivalent before the gate could have had any effect.

A player needs at least 30 rounds to reach level 30, and up to that point both
versions of the game are identical. The share of players reaching any number of
rounds below 30 should therefore be the same in both arms. It is not: the
treatment arm is behind by 0.6 to 1.0 percentage points from about five rounds
onward.

![Difference between arms in the share of players reaching k rounds](reports/figures/fig_progression.png)

Together with a borderline sample ratio check (p = 0.0086 against an even split),
this means the headline figure probably overstates the effect of the gate.
Standardising for the imbalance gives -0.53 pp (-0.97 to -0.09). The pessimistic
bound on the arm imbalance gives -0.50 pp (-1.01 to +0.01). No analysis favours
level 40, so the recommendation holds, but the size of the loss is better quoted
as a range of roughly half a point to eight tenths of a point.

The same figure shows why a segment analysis by rounds played, which is a common
next step with this dataset, is invalid above 30 rounds: the gates change how many
rounds players go on to play, so the arms sort different players into each band.
The review memo works through this.

## Repository layout

```
docs/analysis_plan.md     Metrics, tests and decision rule, written first
src/abtest/
  data.py                 Loading, checksum and structural validation
  stats.py                Statistical routines
  analysis.py             The analyses in the plan, plus post hoc additions
  plots.py                Figures
  export.py               JSON, LaTeX numbers and tables
scripts/
  download_data.py        Fetches the raw file and verifies its checksum
  run_analysis.py         Runs everything and writes all outputs
tests/                    Unit tests for the statistics and validation code
reports/
  report.tex              Report source; reads numbers from generated/
  report.pdf              Built report
  generated/              Numbers, tables and results.json written by the pipeline
  figures/                Figures written by the pipeline
review/
  readout_under_review.md A flawed readout of the same data
  review_memo.pdf         Review of that readout, issues ranked by severity
DECISIONS.md              What was decided, what changed, and why
```

## Reproducing the analysis

Requires [uv](https://docs.astral.sh/uv/) and, for the PDFs,
[Tectonic](https://tectonic-typesetting.github.io/).

```bash
uv sync
uv run python scripts/download_data.py
uv run pytest
uv run python scripts/run_analysis.py
tectonic reports/report.tex
tectonic review/review_memo.tex
```

Or `make all`. The pipeline is seeded, so the bootstrap intervals reproduce
exactly. Dependency versions are pinned in `uv.lock`.

No number in the report is typed by hand. `run_analysis.py` writes each one to
`reports/generated/numbers.tex` as a LaTeX macro, and the report reads them at
build time.

## Methods in brief

- Two-proportion z-test with a Newcombe hybrid score interval for retention,
  cross-checked with a bootstrap interval and Fisher's exact test.
- Bootstrap interval for the difference in mean rounds, which is too skewed for
  normal theory, and a Mann-Whitney test.
- Sample ratio test, and placebo checks on players who cannot have reached a gate.
- Holm adjustment for secondary and subgroup tests.
- Post-stratified estimate to allow for the pre-gate imbalance.
- Minimum detectable effect at 80% power for the realised sample.

The statistical routines are tested against published worked examples (Newcombe
1998), against statsmodels and SciPy, and by simulation.

## Data

The dataset was released by Tactile Entertainment and distributed through
DataCamp and Kaggle. It is not stored in this repository; `download_data.py`
fetches it and checks its SHA-256 digest. See [`data/README.md`](data/README.md)
for the data dictionary and known quirks.

## Limitations

There is no revenue data, so the recommendation rests on retention alone. There
are no player attributes or install dates, so segment and novelty effects cannot
be examined. Retention is recorded only at day 1 and day 7. These are discussed in
section 7 of the report.

## Licence

Code is released under the MIT licence. See [`LICENSE`](LICENSE).
