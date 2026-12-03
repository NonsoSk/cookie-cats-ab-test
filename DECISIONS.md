# Decision log

Choices made during the analysis, in the order they were made. The analysis plan
in `docs/analysis_plan.md` was fixed first and has not been edited since. Anything
that departs from it is recorded here.

## Before looking at outcomes

**1. 7-day retention is the primary metric, not 1-day.**
The gates are at levels 30 and 40. Few players get that far on install day, so
1-day retention is measured mostly before the arms differ. Making it primary would
test for an effect at a point where there is little reason to expect one.

**2. Newcombe interval instead of Wald.**
At these sample sizes the two agree to three decimal places, so this makes no
practical difference here. Newcombe was chosen because it is the better default:
it behaves well in the small subgroups used later, and using one method throughout
avoids choosing the interval after seeing the result.

**3. Sample ratio threshold of p < 0.001.**
The conventional threshold for sample ratio checks, stricter than 0.05 because the
check is run on every experiment. A band from 0.001 to 0.05 was defined as
"report and discuss". The result, p = 0.0086, fell in that band.

**4. Bootstrap from the frequency table.**
Rounds played takes fewer than a thousand distinct values across 90,000 players. A
multinomial draw over the distinct values gives the same bootstrap distribution as
resampling rows, in a fraction of the memory. A unit test checks the two agree.

**5. The implausible rounds value stays in the retention analyses.**
One record shows 49,854 rounds in 14 days. It was identified on pooled data
without reference to arm. Removing a player from a retention analysis because of a
variable measured after assignment is a habit worth not acquiring, and one record
in 90,189 cannot move a proportion. It is excluded only from the rounds analysis,
which is reported both ways.

**6. No segment analysis by rounds played above 30.**
Rounds played after the first gate is affected by the treatment. Bands such as
30-39 or 40-99 would hold differently selected players in each arm. Only the split
at 30 rounds is used, because that is determined before the versions differ.

**7. Share of players reaching 30 rounds added as a placebo check.**
The plan lists a placebo check on retention among players under 30 rounds. The
same reasoning implies that the share reaching 30 rounds should not differ by arm.
This was added to the code before any results were viewed, but it is not in the
plan, so it is recorded here.

## After the results were in

**8. Standardised estimate added (post hoc).**
Both placebo checks came back borderline (p = 0.021 and p = 0.049), in the same
direction as the sample ratio imbalance. The headline difference was split into a
part arising among players who reached 30 rounds, a part among those who did not,
and a part due to the arms having different shares in each group. Only 39% comes
from players the gate could have affected. A post-stratified estimate removes the
composition part: -0.53 pp (-0.97 to -0.09). This is reported as a sensitivity
analysis. The primary result remains the pre-specified one.

**9. Arm-imbalance bound added (post hoc).**
To see how far the imbalance could matter, the surplus of 789 treatment players
was assumed to be spurious and entirely non-retained. This is the reading least
favourable to the primary result. The estimate becomes -0.50 pp (-1.01 to +0.01).
The interval now includes zero, which under the decision rule still means keeping
the gate at level 30.

**10. Cutoff of 25 rounds as a robustness check.**
The argument that 30 rounds are needed to reach level 30 is an assumption about
how rounds are recorded. Repeating the stratified analysis at 25 rounds gives
-0.48 pp (-0.93 to -0.03). The conclusion does not depend on the exact cutoff.

**11. Three explanations reported, none chosen.**
The pre-gate difference could be chance, a fault in assignment or logging, or a
failure of the rounds-to-level assumption. The data cannot separate these. The
report says so and recommends an engineering check, instead of presenting the
adjusted figure as the corrected answer.

**12. Bayesian summary kept in the appendix.**
The posterior probability that level 40 is better (about 0.1%) is a natural number
to lead with, but it conditions on the data being clean, and item 8 gives reason
to doubt that. It is reported in the appendix with that caveat.

## Not done, and why

- **CUPED or regression adjustment.** There are no pre-experiment covariates.
- **Sequential testing correction.** The dataset is a single final snapshot.
  Whether the experiment was monitored and stopped early is not known.
- **Winsorising rounds.** Reporting with and without the single implausible record
  is more transparent than choosing a cap.
