![Should Zippto keep delivering from midnight to 4 AM? Yes, from fewer stores and never for free.](docs/banner.png)

# Zippto Night Owl

[![number checks](https://github.com/Ritik650/zippto-night-owl/actions/workflows/check.yml/badge.svg)](https://github.com/Ritik650/zippto-night-owl/actions/workflows/check.yml)

Zippto, a 10-minute grocery app, launched midnight to 4 AM delivery in four cities and gave a random half of its customers free night delivery. The CFO says nights burn cash. Growth says they build a habit. This project settles it with 16 weeks of orders.

**[Open the dashboard](https://zippto-night-owl-ritik650.streamlit.app)**. **[Read the report](report/report.pdf)**. Page 1 is the CFO memo.

## The decision

![The first screen: what each night store still owes from midnight to 4 AM, and a receipt for 8 weeks of nights](docs/overview.png)

**Charge everyone the ₹25 night fee, keep 6 of the 16 night stores, and try 4 more for four weeks.** Nights lost ₹6.32 lakh in 8 weeks. The 6 stores would make **+₹2.72 lakh** (95% range 2.29 to 3.15) if 80% of a closed store's orders move to the next one, and +₹0.52 lakh (0.18 to 0.86) if none do.

| City | Night stores | Orders per store each night, if 80% move | Needed to break even |
|---|---|---:|---:|
| Bengaluru | **Keep 3 of 4** | 54.0 | 37.2 |
| Mumbai | **Keep 3 of 4** | 46.5 | 37.1 |
| Gurugram | **Try 2 of 4** | 38.0 | 37.7 |
| Hyderabad | **Try 2 of 4** | 38.6 | 36.3 |

- **The CFO is right that nights lose money:** ₹21.52 an order.
- **Growth is right that customers come back:** about a third of launch-week night customers order at night again in each later week. But random ordering would give almost the same, so it isn't proof of a habit, and nights don't lift day orders.
- **Free delivery is the wrong tool:** it lifted night orders 14.9% and needed 66% to pay for itself. The lift also shrank, from 22.4% in the first four weeks to 7.5% in the last four.

## The one number nobody knows

No store has closed yet, so nobody knows how many of its orders would move to the next one. The dashboard's Decision page lets you change that number and see the result. Customers don't belong to a store: their next night order comes from the same one 25.1% of the time, and chance gives 25.0%. The trial measures the rest.

![The Decision page: a slider for the share of orders that moves, and what 6, 8 and 10 stores make at each share](docs/what-if.png)

## Why you can trust the numbers

- Every answer is calculated twice, in SQL and in pandas, and the two must match.
- `tests/check.py` runs over 400 checks across the SQL, pandas, the metrics, every dashboard page and the chat. It runs on every push.
- The chat is scored on 156 questions: the brief's 12, word for word and shortened, 20 it should refuse, and 100 ordinary ones written by a separate Claude session. It got 137 right, declined 19 and gave no wrong number. It answers only when it has used every word that could change the number.
- AI got the 12 answers right in [three runs out of three](docs/ai_benchmark.md) with no help. Where it went wrong was what they mean, and [the log](docs/AI_LOG.md) lists every case.
- On the Data quality page you can skip any cleaning step and see which answers go wrong.
- The plan is tested under eight costings. The 6 stores stay at least ₹5.1 lakh ahead of today in all of them, however many orders move.

## What it can't tell you

- **How many orders will move.** No store has closed yet, so 80% is an assumption. If none move, the trial costs ₹1.09 lakh and the first 8 weeks end at −₹0.57 lakh.
- **Whether a closed store's ₹2,300 a night really stops.** The plan counts all of it as saved. If 80% of orders move, the 6 stores need 79% of it to stop to break even, and 50% to beat keeping all 16 open at ₹25.
- **The plan can still lose money.** With refunds, all discounts and dearer stores together, the 6 stores make −₹1.78 lakh.
- **Night orders may not all be extra.** Every city launched on the same day, so there is no group without nights to compare with.
- **The forecast is lightly tested.** It was 2% off over two weeks.

## Where to find each part of the brief

| The brief asks for | Report | Dashboard | Code |
|---|---|---|---|
| M1. Data quality | Pages 3 and 4 | Data quality | `sql/night_owl.sql`, `pipeline/dq.py` |
| M2. Unit economics by hour band and city | Pages 5 to 7 | Overview, Decision | `core/metrics.py` |
| M3. The 12 questions | Page 2, queries on page 11 | Memo and 12 answers | `sql/night_owl.sql`, `pipeline/verify.py` |
| M4. The experiment | Page 8 | Experiment | `pipeline/analysis.py` |
| M5. Dashboard | | [All six pages](https://zippto-night-owl-ritik650.streamlit.app) | `app.py`, `dashboard/` |
| M6. CFO memo | Page 1 | Memo and 12 answers | `report/1_cfo_memo.md` |
| M7. AI judgment | Pages 9 and 10 | Memo and 12 answers | `docs/AI_LOG.md` |
| Bonus: day orders, forecast, chat | Page 9 | Experiment, Decision, Ask the data | `pipeline/analysis.py`, `core/ask.py` |

## How it fits together

```mermaid
flowchart LR
  raw[340,249 raw rows] --> sql[sql/night_owl.sql<br>clean, margin, 12 queries]
  raw --> pandas[pipeline/verify.py<br>the same answers in pandas]
  sql --> metrics[core/metrics.py<br>every KPI, in one place]
  metrics --> app[Dashboard]
  metrics --> chat[Ask the data]
  metrics --> pdf[Report]
  sql & pandas & app & chat & pdf --> check{tests/check.py}
```

## Run it

Python 3.13, from this folder. The dataset is in `data/`.

```bash
pip install -r requirements-dev.txt
python -m pipeline.build        # unpack and clean the data
python -m pipeline.dq           # data-quality log
python -m pipeline.analysis     # answers, experiment, forecast
python -m pipeline.store_tests  # could fewer stores carry the orders?
python -m pipeline.verify       # the same answers in pandas, skipping one fix at a time
python -m tests.check           # everything must agree
streamlit run app.py
```

To build the report PDF, run `python -m playwright install chromium` once, then `python report/make_pdf.py`.

## What's where

| Path | What it holds |
|---|---|
| [`sql/night_owl.sql`](sql/night_owl.sql) | Cleaning, the margin table and the 12 queries |
| [`outputs/answer_table.md`](outputs/answer_table.md) | Each answer next to the query that produced it |
| [`pipeline/`](pipeline) | `build.py` makes the tables, `dq.py` the data-quality log, `analysis.py` the experiment and forecast, `store_tests.py` tests whether fewer stores could carry the orders, `verify.py` the pandas rebuild |
| [`core/`](core) | `metrics.py` and `figures.py`: every KPI and every chart, shared by the dashboard and the report. `ask.py` answers the chat |
| [`dashboard/pages/`](dashboard/pages) | The six dashboard pages. [`app.py`](app.py) starts them |
| [`tests/`](tests) | `check.py` and the locked numbers it compares against |
| [`report/`](report) | One file per section, and the PDF |
| [`docs/AI_LOG.md`](docs/AI_LOG.md) | What AI did, how it was checked and where it was wrong |

`CLAUDE.md` holds the definitions from the brief and the rules the AI assistant worked under.

Fonts: Anek Latin by Ek Type and IBM Plex Mono by IBM, both under the SIL Open Font License.
