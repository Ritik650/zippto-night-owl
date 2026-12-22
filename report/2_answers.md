## Answers to the 12 questions

Night means midnight to 4 AM IST. Since launch means from 28 September 2026. Every answer comes from its own SQL query (at the end of this report) and was rebuilt separately in pandas.

| # | Question | Answer |
|---|---|---|
| 1 | Delivered orders after cleaning, all 16 weeks | **316,981** |
| 2 | Net GMV by city since launch, ranked | **Bengaluru** ₹3,21,23,772, **Mumbai** ₹2,91,64,027, **Gurugram** ₹1,70,17,373, **Hyderabad** ₹1,68,15,853 |
| 3 | Night share of orders since launch | **16.89%** |
| 4 | Average order value (GMV) | Night **₹475.08**, day **₹575.30** |
| 5 | Delivered on time | Night **80.31%**, day **66.58%**. Night promises 15 minutes and day 10. Held to 10 minutes, night would be 28.35%. |
| 6 | Contribution margin per order | Night **−₹21.52**, day **₹97.17** |
| 7 | City with the most negative margin per night order | **Hyderabad**, −₹52.14. Gurugram is close at −₹50.65. |
| 8 | Night customers who placed 2 or more night orders | **85.72%** of 8,968 |
| 9 | Refund rate, % of GMV | Night **2.72%**, day **1.81%** |
| 10 | Duplicate order rows removed | **3,702** (3,685 if test orders are removed first) |
| 11 | Raw rows stamped in UTC | **102,224** |
| 12 | Night orders per assigned customer | Free delivery **0.7467**, control **0.6501**, lift **14.85%** |
