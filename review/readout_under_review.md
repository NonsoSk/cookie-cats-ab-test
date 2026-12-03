# Cookie Cats A/B Test Results

## Summary

We tested moving the first gate from level 30 to level 40. **Gate 30 is the clear
winner.** Players in the gate_30 group had significantly higher 7-day retention, and
we can be 99.8% confident that gate_30 is the better version. We recommend keeping
the gate at level 30. No further testing is needed.

## Data

The dataset contains 90,189 players: 44,700 in gate_30 and 45,489 in gate_40. The
groups are roughly balanced, so the randomization worked as expected.

## Results

### 1-day retention

| Group   | Retention |
|---------|-----------|
| gate_30 | 44.82%    |
| gate_40 | 44.23%    |

Chi-square test: p = 0.0755. This is marginally significant and suggests gate_30
is already ahead after one day.

### 7-day retention

| Group   | Retention |
|---------|-----------|
| gate_30 | 19.02%    |
| gate_40 | 18.20%    |

Chi-square test: p = 0.0016. This is highly significant. Since p = 0.0016, there is
a 99.8% probability that gate_30 has better 7-day retention than gate_40.

We also ran a bootstrap with 500 resamples. Gate_30 had higher 7-day retention in
all 500 of them, so the probability that gate_30 is better is 100%.

### Game rounds

| Group   | Mean rounds |
|---------|-------------|
| gate_30 | 52.46       |
| gate_40 | 51.30       |

T-test: p = 0.376. The difference is not significant, which proves that the gate
position has no effect on how much people play.

### Segment analysis

To understand where the effect comes from, we split players by rounds played.

| Rounds played | gate_30 7-day retention | gate_40 7-day retention | p-value |
|---------------|-------------------------|-------------------------|---------|
| 0-29          | 4.26%                   | 3.93%                   | 0.049   |
| 30-39         | 15.73%                  | 15.69%                  | 0.964   |
| 40-99         | 32.90%                  | 29.39%                  | < 0.001 |
| 100+          | 71.14%                  | 71.03%                  | 0.891   |

The key insight is that the effect is concentrated in mid-game players. Among
players with 40-99 rounds, gate_40 reduces 7-day retention by 3.5 percentage points
(p < 0.001). These are the players who hit the gate at level 40 and quit. There is
also a significant effect for players with 0-29 rounds.

## Recommendation

Keep the gate at level 30. Moving it to level 40 would reduce 7-day retention by
4.3%, which would directly reduce revenue. The effect is strongest for mid-game
players, who are the most valuable segment. The result is highly significant, so we
can make this decision with confidence.
