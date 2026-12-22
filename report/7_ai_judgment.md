## AI judgment

### What AI did

Claude wrote the first version of the SQL, the pandas cross-check, the experiment analysis, the dashboard and a draft of this report.

### How it was checked

Every answer is calculated twice, in SQL and in pandas. `tests/check.py` compares those, the dashboard and this report with one set of locked numbers and fails on any mismatch. It was tested by breaking things on purpose: starting the night at 11 PM, leaving out one store’s cost and a wrong lift. It caught all three.

TODO: in one or two sentences, say what you checked yourself.

TODO: add the chat’s score on the brief’s 12 questions, asked with and without the definitions (from `docs/chat_eval.md`).

### Where it was wrong

| What AI said or did | How it was caught | What changed |
|---|---|---|
| Said the experiment’s random split “looks off”, because 13.2% of the free group and 14.2% of control had no earlier orders. | The standardised gap is only 0.03, and adjusting for it barely moves the result. | Nothing. It was a false alarm. |
| Compared the plan with refunds written off against today without them. The gain read ₹4.59 lakh instead of ₹8.38 lakh. | Testing the page’s links. | Both sides now use the same costing. |
| Wrote a number check that passed while a dashboard page was broken, because it only opened the first page. | The page failed to load in a browser test. | The check now opens every page. |
| Said the check had caught a longer night window. Ending night at 5 AM instead of 4 AM changes no order: none are placed between 4 and 6 AM. | Breaking things on purpose a second time. | The test now starts the night at 11 PM. |
| Printed a day receipt whose lines added up to ₹97.18 under a total of ₹97.17. | Adding it up by hand. | Lines are now rounded to add up to the total. |
| Put small trend lines in the KPI cards. Their scale didn’t start at zero, so margin moving between −₹19 and −₹24 looked like a crash. | Looking at a screenshot. | Trend lines removed. |

The full list, with dates, is in `docs/AI_LOG.md`.
