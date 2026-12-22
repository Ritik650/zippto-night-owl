![Should Zippto keep delivering from midnight to 4 AM? Only where stores are busy, and never for free.](docs/banner.png)

# Zippto Night Owl

[![number checks](https://github.com/Ritik650/zippto-night-owl/actions/workflows/check.yml/badge.svg)](https://github.com/Ritik650/zippto-night-owl/actions/workflows/check.yml)

Zippto, a 10-minute grocery app, launched midnight to 4 AM delivery in four cities and gave a random half of its customers free night delivery. The CFO says nights burn cash. Growth says they build a habit. This project settles it with 16 weeks of orders.

**[Open the dashboard](https://zippto-night-owl-ritik650.streamlit.app)**. The report's sections are in [`report/`](report), starting with the [CFO memo](report/1_cfo_memo.md).

## The decision

Charge everyone the ₹25 night fee, and run nights only where stores are busy enough. That is worth **₹7.01 lakh every 8 weeks** (95% range 6.65 to 7.36) and takes nights from −₹6.32 lakh to about break-even.

| City | Decision | Orders per store each night, with the fee | Needed to break even |
|---|---|---:|---:|
| Bengaluru | **Keep** | 43 | 37 |
| Mumbai | **Prove it in 4 weeks** | 37 | 37 |
| Gurugram | **Stop** | 21 | 38 |
| Hyderabad | **Stop** | 21 | 36 |

- **The CFO is right that nights lose money:** ₹21.52 an order.
- **Growth is right that customers come back:** about a third of launch-week night customers order at night again in each later week. But random ordering would give almost the same, so it isn't proof of a habit, and nights don't lift day orders.
- **Free delivery is the wrong tool:** it lifted night orders 14.9% and needed 66% to pay for itself. The lift also shrank, from 22.4% in the first four weeks to 7.5% in the last four.

![The What if page: where the improvement comes from, and the plan tested under eight costings](docs/what-if.png)

## Why you can trust the numbers

- Every answer is calculated twice, in SQL and in pandas, and the two must match.
- `tests/check.py` runs over 200 checks across the SQL, pandas, the metrics, every dashboard page and the chat. It runs on every push.
- On the Data quality page you can skip any cleaning step and see which answers go wrong.
- The plan is tested under eight costings. It stays at least ₹4.8 lakh ahead of today in all of them.

## What it can't tell you

- **Nights reach break-even, not profit.** A ₹5 rise in rider cost puts the plan slightly below zero.
- **Night orders may not all be extra.** Every city launched on the same day, so there is no group without nights to compare with.
- **The forecast is lightly tested.** It was 2% off over two weeks.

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
| [`dashboard/pages/`](dashboard/pages) | The five dashboard pages. [`app.py`](app.py) starts them |
| [`tests/`](tests) | `check.py` and the locked numbers it compares against |
| [`report/`](report) | One file per section, and the PDF |
| [`docs/AI_LOG.md`](docs/AI_LOG.md) | What AI did, how it was checked and where it was wrong |

`CLAUDE.md` holds the definitions from the brief and the rules the AI assistant worked under.

Fonts: Anek Latin by Ek Type and IBM Plex Mono by IBM, both under the SIL Open Font License.
