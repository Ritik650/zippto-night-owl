# Zippto Night Owl

Should Zippto keep midnight to 4 AM delivery? This repo cleans 340,249 raw order rows, answers 12 business questions, reads the free-delivery experiment and shows what would make nights pay.

## What's where

| Folder | What's inside |
|---|---|
| `sql/` | `night_owl.sql`: the cleaning steps, the margin view and the 12 queries |
| `pipeline/` | Scripts that turn the raw data into results: `build.py`, `dq.py`, `analysis.py`, `verify.py` |
| `core/` | The one place KPIs are calculated (`metrics.py`) and charts are drawn (`figures.py`) |
| `dashboard/` | The dashboard pages. `app.py` at the top level starts them |
| `tests/` | `check.py` fails if any number differs from the verified answers in `locked.json` |
| `data/` | The dataset zip and the tables the dashboard reads |
| `outputs/` | Results the scripts write: the answer table, the data-quality log, the "skip this fix" table |
| `report/` | The report and the script that turns it into a PDF |
| `docs/` | `AI_LOG.md`: what AI did, how it was checked, and where it was wrong |

`CLAUDE.md` holds the definitions from the brief and the rules the AI assistant worked under.

## Run it

Python 3.13, from this folder:

```
pip install -r requirements-dev.txt
python -m pipeline.build      # unpack the data, build the dashboard tables
python -m pipeline.dq         # data-quality log
python -m pipeline.analysis   # the 12 answers, experiment readout, forecast
python -m pipeline.verify     # rebuild the answers in pandas, skipping one fix at a time
python -m tests.check         # every number against the verified answers
streamlit run app.py          # the dashboard
```

To build the report PDF, run `python -m playwright install chromium` once, then `python report/make_pdf.py`.
