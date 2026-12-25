## AI judgment

### What AI did

Claude wrote the first version of the SQL, the pandas cross-check, the experiment analysis, the dashboard and the drafts of this report.

It is good at the sums. I gave three fresh Claude sessions only the raw files and the brief's 12 questions, with no help. They got 48 of 48 values right. It went wrong on what the numbers mean, and on saying more than they show.

### How it was checked

- **Two routes.** Every answer is calculated twice, in SQL and in pandas.
- **One gate.** `tests/check.py` compares those, every dashboard page and the chat with one set of locked numbers. It runs on every push. It was tested by breaking things on purpose: starting the night at 11 PM, leaving out one store’s cost and a wrong lift. It caught all three.
- **By eye.** I found two problems that every automatic check had passed: GitHub was skipping most of the visits that keep the dashboard awake, and a chart cut off its markers on a phone.

### Where it was wrong

| What AI said or did | How it was caught | What changed |
|---|---|---|
| Said the free-delivery lift was “gone by week 8”. | Adding several weeks together. One week is too noisy. | The report says it shrank by two thirds, from 22.4% to 7.5%. |
| Told Growth that night customers come back, without saying what chance would give. | Putting the same orders in random weeks gave almost the same rate. | The report says it isn’t proof of a habit. |
| Kept all four Mumbai stores in its plan. | Working out the plan with one store fewer. | The plan keeps three. |
| Compared the plan with refunds written off against today without them. The gain read ₹4.59 lakh instead of ₹8.38 lakh. | Testing the page’s links. | Both sides use the same costing. |
| Wrote a check that passed while a dashboard page was broken, because it only opened the first page. | The page failed to load in a browser. | The check opens every page. |
| Built a chat, tested it on questions it chose itself, and scored 32 of 32. | A separate Claude session asked 100 ordinary questions. The chat gave a wrong number for 51. “How many customers placed night orders?” got the number of orders. | It gives a number only when it has used every word that could change it: 81 right, 19 declined, none wrong. |

The full list, with dates, is in `docs/AI_LOG.md`.

### Where I didn’t use it

- **The decision.** AI laid out six stores and ten. I chose to keep six and put four on trial, and I ruled out any line saying the plan can’t lose.
- **The numbers people see.** Every figure on the dashboard comes from fixed SQL and Python. So does the chat: it doesn’t send questions to an AI model.
