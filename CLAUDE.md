# Zippto Night Owl

Settles whether Zippto should keep midnight to 4 AM delivery. Three deliverables: this repo, a live Streamlit dashboard, and a PDF report that opens with a one-page CFO memo.

## Commands

| Command | What it does |
|---|---|
| `python build.py` | Unpacks the dataset zip in `data/` and writes the files the dashboard reads |
| `python analysis.py` | Writes `answer_table.md`; prints the experiment, break-even and forecast |
| `python verify.py` | Rebuilds the answers in pandas; shows what changes if a cleaning step is skipped |
| `python check.py` | Compares SQL, pandas, metrics and every dashboard page with `locked.json` |
| `python check.py --final` | Also checks that the report contains the right numbers |
| `streamlit run app.py` | Runs the dashboard |
| `python report/make_pdf.py` | Builds `report/report.pdf` from `report/report.md` |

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

1. `python check.py` must print PASS before every commit. Never edit `locked.json` to make it pass. Only add to it.
2. Every KPI comes from `metrics.py`, every chart from `figures.py`. Pages and the report don't calculate their own.
3. The experiment is read per assigned customer, including customers who never ordered at night. Always show the 95% range.
4. Colours: night blue, day grey, free delivery violet, control grey, gain green, loss red. No chart has two y-axes.
5. Write for a CFO: short sentences, ₹ and lakh, no jargon without an explanation.
6. Use the shortest code that stays readable. Ask before adding a dependency.
7. When a check fails or something you said turns out wrong, add a row to `docs/AI_LOG.md`.
8. Commits are small, made on the day of the work, with Ritik650 as the only author. No co-author or session lines. Never change commit dates.

## Claims we don't make

- "Nights are profitable." The plan is close to break-even: +₹0.69 lakh, or −₹1.73 lakh if refunds are written off in full.
- "Night orders are proven to be extra." No group went without nights, so this rests on before-and-after data.
- "Free delivery builds a habit." It brought in no measurable new night customers, and its effect was gone by week 8.
- "The forecast is accurate." It was tested on two weeks.
