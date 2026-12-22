"""python -m tests.check [--final]  -> the one gate before every commit. tests/locked.json = SQL = pandas = dashboard, or it fails. --final also checks the report."""
import json, logging, re, subprocess, sys, duckdb
from core import metrics as m
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8'); L = json.load(open('tests/locked.json', encoding='utf8')); n, bad = 0, []
def same(where, name, got, want):
    global n; n += 1
    if (got != want) if isinstance(want, str) else (got is None or abs(got-want) > max(.0051 if abs(want) >= 1 else .00006, abs(want)*1e-7)): bad.append(f'{where}: {name} is {got}, expected {want}')

# 1. SQL answers
sql = open('sql/night_owl.sql', encoding='utf8').read().replace('${DATA}', 'data/raw'); clean, qs = sql.split('-- ========== THE 12 QUESTIONS =========='); con = duckdb.connect(); con.execute(clean); A = {}
for q, body in re.findall(r'-- (Q\d+): .*\n([\s\S]*?;)', qs):
    r = con.execute(body).df()
    for row in r.itertuples(index=False): A |= {f'{q} {c}': float(v) for c, v in zip(r.columns, row)} if len(r) == 1 else {f'{q} {row[0]}': float(row[1])}
for k, v in L['answers'].items(): same('SQL', k, A.get(k), v)
# 2. the same answers rebuilt in pandas
from pipeline import verify; P = verify.answers()
for k, p in L['pandas'].items(): same('pandas', k, P[p] if isinstance(P[p], str) else round(float(P[p]), 4 if 'Q12' in k and 'lift' not in k else 2), L['answers'].get(k, 'hyderabad'))
# 3. dashboard numbers under filters, and the five plans
db = m.connect(); arms = json.load(open('outputs/arm_city.json'))
for v in L['views']:
    k = m.kpis(db, **{a: tuple(b) if a == 'weeks' else b for a, b in v['filters'].items()})
    for a, b in v['expect'].items(): same(f"dashboard {v['filters']}", a, round(float(k[a]), 2), b)
for name, want in L['plans'].items(): same('plan', name, round(sum(x['pnl'] for x in m.simulate(arms, **m.PLANS[name]))), want)
for i, x in enumerate(m.gain(arms)): same('plan', f'gain {i}', round(x), L['gain'][i])
for name, k in m.STRESS.items():
    for i, x in enumerate(m.stress(db, arms, **k)): same('stress test', f'{name} {i}', round(x), L['stress'][name][i])
if Path('core/ask.py').exists():
    from core import ask; saved = json.load(open('outputs/answers.json', encoding='utf8'))
    for q, label, text in L['ask']: r = ask.answer(q, db, saved); same('chat', q, 'right' if r['label'].startswith(label) and text in r['text']+json.dumps(r['rows']) else f"{r['label']}: {r['text'][:80]}", 'right')
# 4. things that must hold for margins to add up
same('integrity', 'store cost spread over orders', round(db.execute('select sum(store_alloc) from orders').fetchone()[0]), 2060800); same('integrity', 'store-nights with no orders', db.execute('select count(*) from store_nights where n=0').fetchone()[0], 0)
# 5. what the page really shows
logging.disable(logging.WARNING)
from streamlit.testing.v1 import AppTest
for p in sorted(Path('dashboard/pages').glob('*.py')):          # every page must open without an error. Full path: AppTest reads relative paths from this file's folder
    t = AppTest.from_file(str(p.resolve()), default_timeout=90).run(); same('screen', f'errors on {p.name}: {[e.value for e in t.exception]}', len(t.exception), 0)
    for i, want in enumerate(L['screen'].get(p.stem, [])): same('screen', f'{p.stem} card {i+1}', t.metric[i].value if i < len(t.metric) else 'missing', want)
# 6. experiment readout and store tests, written by pipeline/analysis.py and pipeline/store_tests.py
def flat(x, k=''): return [(k, x)] if not isinstance(x, (dict, list)) else [y for i, v in (x.items() if isinstance(x, dict) else enumerate(x)) for y in flat(v, f'{k}.{i}'.strip('.'))]
for part in ('experiment', 'store_tests'):
    X = dict(flat(json.load(open(f'outputs/{part}.json', encoding='utf8'))))
    for k, v in flat(L[part]): same(part, k, X.get(k), v)
# 7. report and git
if '--final' in sys.argv:
    s = '\n'.join(x.read_text(encoding='utf8') for x in sorted(Path('report').glob('[1-9]_*.md')))
    for x in L['report']: same('report', x, 'present' if x in s else 'missing', 'present')
    same('report', 'placeholders left', len(re.findall(r'TODO|TBD|XX', s)), 0); readme = Path('README.md').read_text(encoding='utf8'); same('README', 'dashboard link still missing', readme.count('DASHBOARD_URL'), 0)
    # The README's PDF link was taken out until the PDF exists. This makes sure both arrive
    same('README', 'the report PDF and a link to it', 'there' if Path('report/report.pdf').exists() and '(report/report.pdf)' in readme else 'missing', 'there')
if Path('.git').exists(): same('git', 'commits with a co-author or session line', len(re.findall(r'(?im)^(co-authored-by|claude-session):', subprocess.run(['git', 'log', '--format=%B'], capture_output=True, text=True, encoding='utf8').stdout)), 0)
print('\n'.join(bad)); print(f'{"FAIL" if bad else "PASS"}: {n-len(bad)} of {n} checks'); sys.exit(bool(bad))
