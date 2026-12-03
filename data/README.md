# Data

## Source

`cookie_cats.csv`, an A/B test dataset from the mobile game Cookie Cats, released
by Tactile Entertainment and distributed through DataCamp ("Mobile Games A/B
Testing with Cookie Cats") and Kaggle.

The file is not committed. Fetch it with:

```bash
uv run python scripts/download_data.py
```

The script verifies the SHA-256 digest:

```
5ab54d761fbddcd50de7b88e4eaf7837cba4569474f50c043a4d17ee342c46bd
```

## Dictionary

One row per player. 90,189 rows.

| Column | Type | Description |
|---|---|---|
| `userid` | integer | Player identifier. Unique. |
| `version` | text | Assigned arm: `gate_30` (control) or `gate_40` (treatment). |
| `sum_gamerounds` | integer | Game rounds played in the 14 days after install. |
| `retention_1` | boolean | Player opened the game 1 day after install. |
| `retention_7` | boolean | Player opened the game 7 days after install. |

## Known quirks

- **Arm sizes differ.** 44,700 control and 45,489 treatment. The intended
  allocation is not documented. Against an even split, p = 0.0086.
- **One implausible value.** A control-arm record has 49,854 rounds. The next
  highest is 2,961.
- **Players who never played.** 3,994 players (4.4%) have zero rounds.
- **Retention flags are day-specific.** 3,599 players are flagged at day 7 but not
  at day 1. The flags record activity on those particular days, not cumulatively.
- **Retention without rounds.** 111 players have a retention flag and zero rounds,
  consistent with opening the game without starting a round.
- **No dates, no player attributes, no purchases.**
