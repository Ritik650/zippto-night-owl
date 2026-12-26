# Zippto Night Owl

Settles whether Zippto should keep midnight to 4 AM delivery. Three deliverables: this repo, a live Streamlit dashboard, and a PDF report that opens with a one-page CFO memo.

## Commands

Run everything from the repo root.

| Command | What it does |
|---|---|
| `python -m pipeline.build` | Unpacks the dataset zip in `data/` and writes the files the dashboard reads |
| `python -m pipeline.dq` | Writes the data-quality log, `outputs/dq.json` |
| `python -m pipeline.analysis` | Writes `outputs/answer_table.md`; prints the experiment, break-even and forecast |
| `python -m pipeline.store_tests` | Writes `outputs/store_tests.json`: whether customers belong to a store, whether fewer stores could carry the orders, and the pooled lift. Run it after `pipeline.analysis` |
| `python -m pipeline.verify` | Rebuilds the answers in pandas; saves what changes if a cleaning step is skipped |
| `python -m tests.check` | Compares SQL, pandas, metrics and every dashboard page with `tests/locked.json` |
| `python -m tests.check --final` | Also checks the report's numbers, leftover TODOs and the README's links |
| `python -m tests.eval_chat` | Scores the chat on `tests/chat_questions.json` and saves it for the Ask the data page. Run it after changing `core/ask.py` |
| `python -m tests.ai_benchmark 3 opus` | Scores fresh Claude sessions on the 12 questions, with no help. Uses your own Claude limit |
| `streamlit run app.py` | Runs the dashboard |
| `python report/make_pdf.py` | Builds `report/report.pdf` from the numbered section files in `report/` |
| `python docs/make_images.py` | Retakes the README banner and screenshots, and stops if the till's totals differ from `simulate()`. Run it after any visual change |

## Where things go

| Folder | Contents |
|---|---|
| `sql/` | `night_owl.sql`: cleaning, the margin view and the 12 queries |
| `pipeline/` | Scripts that read the data and write `outputs/`. A new one, `pipeline/x.py`, runs as `python -m pipeline.x` |
| `core/` | Code shared by the dashboard, report and chat: `metrics.py`, `figures.py`, and the chat's `ask.py` |
| `dashboard/` | `ui.py`, the till at the top of the Overview (`till.py` and `till.html`), plus one file per page in `dashboard/pages/`, registered in `app.py` |
| `tests/` | `check.py`, `locked.json`, and the chat's scoring script |
| `data/`, `outputs/` | The dataset and the tables the dashboard reads; generated results |
| `report/` | The report, one numbered file per section, and `make_pdf.py` |
| `docs/` | The AI log, the README images, `make_images.py`, and `awake.py`, which opens the live dashboard and fails if it doesn't load |
| `.github/` | Two GitHub jobs: the checks on every push, and an hourly visit that keeps the dashboard awake |
| `static/` | Fonts and logo the dashboard serves |

## Definitions from the brief (never change these)

- **Night:** ordered 00:00 to 03:59:59 IST. Everything else is day.
- **Since launch:** ordered on or after 28 September 2026, 00:00 IST (week 9 of 16).
- **Net revenue:** 22% of (GMV − discount) + delivery fee.
- **Contribution margin:** net revenue − rider cost for that hour − ₹7 packaging − night store cost.
- **Night store cost:** ₹2,300 for each of the 16 night stores on each of the 56 nights since launch, spread over that store-night's orders. It counts even if a store-night has no orders (none do).
- **Orders:** delivered, not test, one row per `order_id`.

## Data traps

- 3,702 rows are duplicates, but only 1,133 match on every column. The rest differ in city spelling or were logged by both systems. Match on `order_id`.
- Timestamps ending in `Z` are UTC. Add 330 minutes.
- Refund rows are `<order_id>-R`, stamped exactly 6 hours after the order. Join on the ID and use the order's own time.
- Repeat rate depends on the length of the window: 85.7% over 8 weeks, about 18% inside one week. Recount it from customers under every filter. Never average it.
- Night on-time looks better only because night promises 15 minutes and day promises 10.
- For a cost comparison between experiment groups, use margin before store cost. Both groups share the same stores.

## Rules

1. `python -m tests.check` must print PASS before every commit. Never edit `tests/locked.json` to make it pass. Only add to it. A PASS with fewer checks than last time means something got switched off.
2. Every KPI comes from `core/metrics.py`, every chart from `core/figures.py`. Pages and the report don't calculate their own.
3. The experiment is read per assigned customer, including customers who never ordered at night. Always show the 95% range.
4. Look: Anek Latin for text and IBM Plex Mono only on receipts, both from `static/`. Night indigo, day amber, free delivery magenta, control grey, gain green, loss red. Two pictures carry the look: the till, which shows a night, and the receipt, which shows one order. Keep everything around them plain. No chart has two y-axes. Take a screenshot after any visual change and look at it.
5. Write for a CFO: short sentences, ₹ and lakh, no jargon without an explanation.
6. Use the shortest code that stays readable. New comments go on their own line, never at the end of an existing one. Ask before adding a dependency.
7. When a check fails or something you said turns out wrong, add a row to `docs/AI_LOG.md`.
8. Commits are small, made on the day of the work, with Ritik650 as the only author. No co-author or session lines. Never change commit dates.

## Claims we don't make

- "Nights will be profitable" or "the plan can't lose." As the brief costs it, six stores make +₹2.72 lakh if 80% of a closed store's orders move and +₹0.52 lakh if none do. But the trial costs up to ₹1.09 lakh, so if no order moves the first 8 weeks end at −₹0.57 lakh. Refunds, all discounts and dearer stores together take the six stores to −₹1.78 lakh at 80%. What holds up is the lead over today: at least ₹5.1 lakh for the six stores in all eight costings, whatever share moves.
- "Six stores make +₹2.72 lakh," without the condition. A closed store's ₹2,300 a night has to really stop. At 80%, 79% of it must stop to break even, and 50% to beat keeping all 16 open at ₹25.
- "Gurugram and Hyderabad work with two stores each." At 80% they add about ₹0.2 lakh, which can't be told apart from zero. They are a trial.
- "80% of orders will move." No store has closed. It is an assumption, and the trial measures it.
- "The control group shows what each city would earn." Its orders share store cost with free-delivery orders. Use `simulate()` instead.
- "Night orders are proven to be extra." No group went without nights, so this rests on before-and-after data.
- "Free delivery builds a habit." It brought in no measurable new night customers, and its lift shrank by two thirds.
- "The lift was gone by week 8." One week is too noisy. Use weeks 5 to 8 (+7.5%) and weeks 7 and 8 (+3.7%, which can't be told apart from zero).
- "86% repeat, so nights build a habit." Random ordering gives almost the same rate.
- "Orders will move to the next store." No store has closed. Say that customers don't belong to a store and that distance leaves no trace, never that it is proven.
- "The 2 AM rule is right 93% of the time." No store in Gurugram or Hyderabad ever reached the target. Quote 87% against 75%, for Bengaluru and Mumbai.
- "The forecast is accurate." It was tested on two weeks.
- "Stopping NIGHT15 saves ₹0.70 lakh." That is what the code cost. Nobody has tested how many orders would go with it.
