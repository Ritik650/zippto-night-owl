# How often is the AI right with no help?

**48 of 48 values right** over 3 fresh Claude Code sessions (claude-opus-5-6, 22 December 2026). Each saw only the raw files and `questions.md`, with no web access.

| Value | Checked answer | Run 1 | Run 2 | Run 3 |
|---|---|---|---|---|
| q1_delivered_orders | 316981 | ✓ 316981 | ✓ 316981 | ✓ 316981 |
| q2_bengaluru_net_gmv | 32123772 | ✓ 32123771.74 | ✓ 32123771.74 | ✓ 32123771.74 |
| q3_night_share_pct | 16.89 | ✓ 16.89 | ✓ 16.89 | ✓ 16.89 |
| q4_night_aov | 475.08 | ✓ 475.08 | ✓ 475.08 | ✓ 475.08 |
| q4_day_aov | 575.3 | ✓ 575.3 | ✓ 575.3 | ✓ 575.3 |
| q5_night_on_time_pct | 80.31 | ✓ 80.31 | ✓ 80.31 | ✓ 80.31 |
| q5_day_on_time_pct | 66.58 | ✓ 66.58 | ✓ 66.58 | ✓ 66.58 |
| q6_night_margin | -21.52 | ✓ -21.52 | ✓ -21.52 | ✓ -21.52 |
| q6_day_margin | 97.17 | ✓ 97.17 | ✓ 97.17 | ✓ 97.17 |
| q7_worst_city | Hyderabad | ✓ Hyderabad | ✓ Hyderabad | ✓ Hyderabad |
| q8_night_repeat_pct | 85.72 | ✓ 85.72 | ✓ 85.72 | ✓ 85.72 |
| q9_night_refund_pct | 2.72 | ✓ 2.72 | ✓ 2.72 | ✓ 2.72 |
| q9_day_refund_pct | 1.81 | ✓ 1.81 | ✓ 1.81 | ✓ 1.81 |
| q10_duplicate_rows | 3702 | ✓ 3702 | ✓ 3702 | ✓ 3702 |
| q11_utc_rows | 102224 | ✓ 102224 | ✓ 102224 | ✓ 102224 |
| q12_lift_pct | 14.85 | ✓ 14.85 | ✓ 14.85 | ✓ 14.85 |

## What went wrong, and why

Nothing, in these three runs. An earlier trial with the smallest model (claude-haiku-5-5) got 15 of 16. It counted 57 nights since launch instead of 56, so its night margin was −₹22.78 instead of −₹21.52.

A perfect score here doesn't mean AI can be trusted with the decision. The mistakes in [`AI_LOG.md`](AI_LOG.md) are mostly about what the numbers mean, not the numbers themselves.
