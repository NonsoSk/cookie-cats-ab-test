# Cookie Cats Gate Experiment

I created this project to decide whether the first gate in the mobile game Cookie Cats should move from level 30 to level 40. A gate makes players wait, or pay, before they can continue, and moving it changes how long new players spend in the game before they meet it. I wanted to give a clear ship or don't-ship answer, and to check whether the experiment itself could be trusted before relying on that answer.

**This is an independent analysis of a public dataset.** The data come from an A/B test run by Tactile Entertainment and published through DataCamp and Kaggle. I had no access to the company, its revenue data or its decision; the recommendation is mine, based only on the released records.

## What I set out to understand

In the experiment, 90,189 new players were randomly given either the original game (gate at level 30) or a version with the gate at level 40. The dataset records how many rounds each player played in their first 14 days and whether they came back one day and seven days after installing.

My main questions were whether moving the gate changed 7-day retention, whether it changed 1-day retention or the amount people played, and whether the two groups were comparable enough for the difference to be read as an effect of the gate. I wrote the [analysis plan](docs/analysis_plan.md) before looking at any outcome, so the primary metric, the tests and the decision rule were fixed in advance.

## How I approached the work

I first checked the raw file: its checksum, its structure, duplicate players, impossible values and an extreme record of 49,854 rounds. I then ran the planned comparisons and, because the first integrity check came back borderline, a set of follow-up checks that I label clearly as added after the plan.

| Tool | How I used it |
|---|---|
| Python (pandas, NumPy, SciPy) | Load and validate the data, and run every test and interval |
| matplotlib | Produce the figures in the report |
| pytest | Test the statistical routines against published worked examples, statsmodels and simulation |
| LaTeX (Tectonic) | Typeset the report and review memo; every number is read from the pipeline's output |
| uv, Git and GitHub Actions | Pin dependencies, keep the history of the work and run the tests on every push |

One important decision was what to do with players who never reached either gate. A player needs 30 rounds to reach level 30, and before that point both versions of the game are identical. That makes those players a natural placebo: the groups should look the same among them. They did not, which shaped how I report the size of the effect.

## Main findings

| Question | Result | What I take from it |
|---|---|---|
| Did 7-day retention change? | **19.02%** with the gate at 30, **18.20%** at 40: a fall of **0.82 points** (95% interval −1.33 to −0.31, p = 0.0016) | The interval is entirely below zero, so under the rule set in advance the change should not ship |
| Did 1-day retention change? | −0.59 points (−1.24 to +0.06) | Same direction, but not distinguishable from no change |
| Did players play less? | Mean rounds 51.34 against 51.30 once one 49,854-round record is set aside; difference −0.04 (−1.37 to +1.31) | The guardrail metric did not move |
| Were the groups balanced? | 44,700 against 45,489 players; p = 0.0086 against an even split | Borderline. Not enough to discard the test, but enough to check further |
| Were the groups comparable before the gate? | Among players who could not have reached a gate, the level-40 group was already slightly less engaged | The headline figure probably overstates the effect |
| How large is the effect after allowing for that? | −0.53 points (−0.97 to −0.09) when standardised; −0.50 points (−1.01 to +0.01) under the least favourable bound | No analysis favours level 40. The loss is best quoted as about half a point to eight tenths of a point |

![Difference between the groups in the share of players reaching each number of rounds](reports/figures/fig_progression.png)

*The groups should match until round 30, where the versions first differ. The level-40 group falls behind from about five rounds onward.*

## My recommendation

Keep the gate at level 30. Treat the retention loss from moving it as somewhere between half a point and eight tenths of a point, rather than the headline 0.82, and have the assignment and logging for this experiment checked before the figure is used for planning. The dataset has no purchase data, so I make no claim about revenue.

## Reviewing a flawed readout

I also wrote a readout of the same data that makes common mistakes, and then [reviewed it](review/review_memo.pdf) as I would a colleague's work. It reaches the right decision for the wrong reasons: it reads a p-value as the probability that one version is better, treats a non-significant test as proof of no effect, and splits players by rounds played above 30, which compares differently selected groups because the gate itself changes how many rounds people play. The [review folder](review/README.md) explains how the readout was built.

## How I checked the work

Every figure in the report and the review memo is written by the pipeline into a LaTeX file and read at build time, so no number is typed by hand. The statistical routines are tested against Newcombe's 1998 worked examples, against statsmodels and SciPy, and by simulation (29 tests). The bootstrap is seeded, dependencies are pinned in `uv.lock`, and a clean rerun reproduces every result. Changes to the plan are recorded with reasons in [DECISIONS.md](DECISIONS.md).

## Open or reproduce the project

| Resource | Purpose |
|---|---|
| [Report (PDF)](reports/report.pdf) | Full readout: design, integrity checks, results, sensitivity and limitations |
| [Review memo (PDF)](review/review_memo.pdf) | Critique of a flawed readout, with issues ranked by severity |
| [Analysis plan](docs/analysis_plan.md) | Metrics, tests and decision rule, written before outcomes were examined |
| [Decision log](DECISIONS.md) | What I decided after the plan, and why |
| [Data notes](data/README.md) | Source, checksum, data dictionary and known quirks |

The analysis needs [uv](https://docs.astral.sh/uv/); the PDFs also need [Tectonic](https://tectonic-typesetting.github.io/).

```sh
uv sync
uv run python scripts/download_data.py
uv run pytest
uv run python scripts/run_analysis.py
tectonic reports/report.tex
tectonic review/review_memo.tex
```

Run from the repository root, or use `make all`. The raw file is not stored in the repository; the download script fetches it and checks its SHA-256 digest.

## Methods in brief

- Two-proportion z-test with a Newcombe hybrid score interval for retention, cross-checked with a bootstrap and Fisher's exact test.
- Bootstrap interval for the difference in mean rounds, which is too skewed for normal theory, with a Mann–Whitney test alongside.
- Sample ratio test, and placebo checks on players who could not have reached a gate.
- Holm adjustment for the secondary and subgroup tests.
- Post-stratified estimate and a worst-case bound to allow for the imbalance between the groups.
- Minimum detectable effect at 80% power for the sample achieved (0.73 points).

## Scope and limitations

There are no revenue data, so the recommendation rests on retention alone. There are no player attributes or install dates, so I could not examine segments or novelty effects, and retention is recorded only at day 1 and day 7. The integrity checks point to a problem with assignment or logging, but the data cannot say which. Section 7 of the report discusses each of these.

Code is released under the [MIT licence](LICENSE).
