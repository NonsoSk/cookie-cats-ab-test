# Analysis plan

Status: fixed before any outcome was tabulated by arm. Later changes are recorded
in `DECISIONS.md`, not edited in here.

This is a retrospective analysis of a public dataset, so it cannot be a true
pre-registration: the experiment has already run and the data have been widely
discussed. The plan still serves its purpose, which is to stop the choice of metric,
test and decision rule from being made after seeing which choice gives the cleaner
answer.

## 1. Decision to be made

Cookie Cats places a gate in the level progression. A player who reaches a gate
must wait or make an in-app purchase before continuing. The gate has been at
level 30. The experiment moved it to level 40 for a random half of new installs.

The decision is whether to move the gate to level 40 for all players.

- Control: `gate_30` (current behaviour)
- Treatment: `gate_40`
- Unit of randomisation and analysis: player (`userid`)

## 2. Metrics

| Role | Metric | Definition |
|---|---|---|
| Primary | 7-day retention | Player opened the game 7 days after install (`retention_7`) |
| Secondary | 1-day retention | Player opened the game 1 day after install (`retention_1`) |
| Guardrail | Game rounds | Rounds played in the first 14 days (`sum_gamerounds`) |

7-day retention is primary because the gates sit at levels 30 and 40. Few players
reach level 30 on the day they install, so 1-day retention is measured largely
before the two arms differ. It is kept as a secondary metric and as a check that
nothing unexpected happens before the gate.

Game rounds is a guardrail rather than a goal. A gate change that keeps retention
flat but cuts play would still be a loss.

## 3. Hypotheses and decision rule

All tests are two-sided at alpha = 0.05. The treatment effect is defined as
treatment minus control, in percentage points for retention.

The decision rule for the primary metric uses the 95% confidence interval for the
difference in 7-day retention:

1. Interval entirely above zero, and no guardrail harm: move the gate to level 40.
2. Interval entirely below zero: keep the gate at level 30.
3. Interval contains zero: no evidence either way. Keep the gate at level 30, since
   it is the incumbent, and report the smallest effect the experiment could have
   detected.

Guardrail harm means the 95% interval for the difference in mean rounds lies
entirely below zero.

There is one primary test, so its p-value is not adjusted. The secondary and
guardrail p-values are adjusted together by the Holm method.

## 4. Checks before any outcome is read

1. File integrity: SHA-256 of the raw file matches the recorded value.
2. Schema: five columns, expected types, no missing values.
3. One row per player: no duplicated `userid`.
4. Arm labels: only `gate_30` and `gate_40`.
5. Sample ratio mismatch: chi-square goodness-of-fit against a 50/50 split. The
   threshold is p < 0.001, the convention in the experimentation literature
   (Kohavi, Tang and Xu, 2020). The intended split is not documented with the
   dataset, so 50/50 is an assumption. A p-value between 0.001 and 0.05 is
   reported and discussed but does not stop the analysis.
6. Outliers in `sum_gamerounds`: inspected on the pooled data, without reference
   to arm. Retention analyses use all players. The rounds analysis is reported
   both with and without any value that is implausible for a human player.

## 5. Methods

### Retention (primary and secondary)

- Point estimate: difference in sample proportions.
- Test: two-proportion z-test with pooled variance.
- Interval: Newcombe hybrid score interval (Newcombe, 1998, method 10). The Wald
  interval is reported alongside for comparison.
- Cross-check: bootstrap percentile interval, 10,000 resamples, fixed seed.
- Relative effect: ratio of proportions with a log-scale (Katz) interval.
- Supplementary: Beta-Binomial posterior with a uniform prior, reported as the
  probability that treatment retention exceeds control and the expected loss of
  each choice. This does not enter the decision rule.

### Game rounds (guardrail)

The distribution is heavily right-skewed, so:

- Difference in means with a bootstrap percentile interval.
- Mann-Whitney U test as a distribution-level check, with the probability of
  superiority as its effect size.
- Difference in medians and in the 75th and 90th percentiles, with bootstrap
  intervals, reported descriptively.

### Sensitivity of the experiment

Minimum detectable effect at 80% power and alpha = 0.05 for each retention metric,
given the realised sample sizes and the control-arm rate.

## 6. Triggered analysis

A player who never reaches level 30 has the same experience in both arms. Passing a
level takes at least one round, so a player with fewer than 30 rounds in 14 days
cannot have reached either gate. Because the arms are identical up to that point,
the set of players with fewer than 30 rounds is the same set under either
assignment, and conditioning on it does not break randomisation.

Two analyses follow from this.

- Placebo check: among players with fewer than 30 rounds, retention should not
  differ by arm. A difference here would indicate a problem with randomisation or
  logging, not an effect of the gate.
- Triggered effect: among players with 30 or more rounds, estimate the difference
  in 7-day retention. This is the effect on players who could have been affected.

No finer split by rounds played is made above 30. Rounds played beyond the first
gate is itself affected by the treatment, so a comparison within, say, the 30 to 39
band would compare different kinds of player in each arm.

The triggered analysis is secondary. Its two tests on 7-day retention are
Holm-adjusted as a pair.

## 7. Sensitivity analyses

The primary result is re-estimated under each of the following, to see whether the
conclusion depends on a choice made here:

1. Excluding players with zero rounds (installed but never played).
2. Excluding any implausible `sum_gamerounds` value identified in check 6.
3. Using the Wald interval and the bootstrap interval in place of the Newcombe
   interval.
4. Using Fisher's exact test in place of the z-test.

## 8. What the data cannot support

Recorded now so it is not forgotten when the results are in.

- No revenue or purchase data. The gate is a monetisation device, and retention is
  only one side of that trade-off.
- No player attributes (platform, country, acquisition channel), so no segment
  analysis beyond the triggered split.
- No install dates, so no check for novelty effects or day-of-week imbalance.
- Retention is recorded at two fixed days only. Nothing is known beyond day 7.

## References

- Kohavi, R., Tang, D. and Xu, Y. (2020). *Trustworthy Online Controlled
  Experiments*. Cambridge University Press.
- Newcombe, R. G. (1998). Interval estimation for the difference between
  independent proportions: comparison of eleven methods. *Statistics in Medicine*,
  17, 873-890.
- Holm, S. (1979). A simple sequentially rejective multiple test procedure.
  *Scandinavian Journal of Statistics*, 6, 65-70.
