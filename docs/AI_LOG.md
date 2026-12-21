# AI log

What AI did on this project, how it was checked, and where it was wrong. The AI judgment section of the report is written from this file.

| Date | What happened | How it was checked or caught | Outcome |
|---|---|---|---|
| 21 Dec 2026 | Claude wrote the first version of the cleaning SQL, the 12 queries, the experiment analysis and two dashboard pages. | The answers were rebuilt separately in pandas (`verify.py`). The UTC fix was tested on 1,547 orders logged by both systems. | All answers matched. |
| 21 Dec 2026 | Claude said the experiment's random split "looks off", because 13.2% of the free group and 14.2% of the control group had no earlier orders. | The standardised difference is only 0.03. Adjusting for it moved the effect from 0.0966 to 0.0969 orders per customer. | **AI was wrong.** A false alarm. |
| 21 Dec 2026 | Claude's first dashboard draft put small trend lines in the KPI cards. Their scale didn't start at zero, so margin moving between −₹19 and −₹24 looked like a crash. | Seen when looking at a screenshot of the page. | **AI was wrong.** Trend lines removed. |
| 21 Dec 2026 | Claude's number check passed while the What if page was broken, because the check only opened the first page. | The page failed to load in a browser test. | **AI was wrong.** The check now opens every page. |
