## Bonus analysis

### Do night users order more in the day?

No. Night customers placed 3.45 day orders in the 8 weeks before launch and 3.44 in the 8 weeks after. Everyone else went from 3.40 to 3.44. The gap between those changes is −0.05 orders (95% range −0.11 to +0.01), which isn’t significant. Night orders don’t eat into the day, and they don’t lift it either.

### Night demand for the next 4 weeks

<!-- chart:forecast -->

| If | Night orders, 4 weeks | 80% range | 4-week result | 80% range |
|---|---|---|---|---|
| Nothing changes | 13,817 | 13,606 to 14,048 | −₹3.48 lakh | −3.57 to −3.38 |
| Everyone pays ₹25 | 13,653 | 13,444 to 13,866 | −₹1.84 lakh | −1.97 to −1.71 |
| We keep the 6 stores | 8,442 | 8,202 to 8,683 | **+₹1.36 lakh** | +1.21 to +1.51 |

The last 4 weeks lost ₹3.26 lakh. The 6 stores assume 80% of orders move and leave the trial out. The ranges cover how many orders come in, not how many move.

The forecast treats the control group as steady and lets the free-delivery lift keep fading. Trained on the first six weeks, it was 2.0% off on the last two. “Same as last week” was 2.4% off and a straight line 3.6%. Two weeks is a short test.

### Ask the data

The dashboard has a chat that answers questions such as “Which store loses the most per night order?” It uses the same metric definitions as every other page and always shows its SQL. It can only read. It scored 32 of 32 on a test of the brief’s 12 questions and 20 that the data can’t answer, where the right reply is to say so. On its first run it had wrongly given a number for 7 of the first 10 of those 20.
