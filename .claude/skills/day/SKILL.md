---
name: day
description: Work through one day of PLAN.md, for example /day 1
argument-hint: "[1-5]"
disable-model-invocation: true
---
Read PLAN.md and do only the section "Day $ARGUMENTS". For that day's pages, also read the matching part of "Specs".

1. Run `python check.py`. If it fails, fix that before anything else. (On Day 1, do the set-up step first.)
2. Compare the day's commits with `git log --oneline` and skip steps that are already done. List what is left in a few lines and wait for my OK.
3. Do one step at a time. After each step: run `python check.py`, show me what changed in 3 lines or fewer, then commit with the message in the plan.
4. If a check fails, or something you told me turns out wrong, add a row to docs/AI_LOG.md: the date, what happened, how it was caught. Never invent an entry.
5. If a number in the plan doesn't match what the code gives, stop and show me both. Don't adjust either one to fit.
6. When every "Done when" item is true, push. Then ask me the "Explain it" questions one at a time and correct my answers.
