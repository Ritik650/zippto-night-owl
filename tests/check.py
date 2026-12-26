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
# 3. dashboard numbers under filters, the plan, and the plans it replaced
db = m.connect(); arms = json.load(open('outputs/arm_city.json'))
for v in L['views']:
    k = m.kpis(db, **{a: tuple(b) if a == 'weeks' else b for a, b in v['filters'].items()})
    for a, b in v['expect'].items(): same(f"dashboard {v['filters']}", a, round(float(k[a]), 2), b)
OLD = {'Today: half the users get free delivery': dict(fee='test'), 'Free delivery for everyone': dict(fee='none'), '₹25 fee for everyone, all 16 stores': dict(fee='all'), 'Version 2: ₹25 fee, only Bengaluru and Mumbai': dict(fee='all', stores=m.EIGHT),
       'Pilot: ₹25 fee, Gurugram and Hyderabad on 2 stores each, 85% of orders kept': dict(fee='all', stores={'Gurugram': 2, 'Hyderabad': 2}, move=.7)}
for name, want in L['plans'].items(): same('plan', name, round(sum(x['pnl'] for x in m.simulate(arms, **OLD[name]))), want)
for i, x in enumerate(m.gain(arms, m.EIGHT, 1)): same('version 2', f'gain {i}', round(x), L['gain'][i])
for name, k in m.STRESS.items():
    for i, x in enumerate(m.stress(db, arms, m.EIGHT, 1, **k)): same('version 2 stress test', f'{name} {i}', round(x), L['stress'][name][i])
    for i, x in enumerate(m.stress(db, arms, **k)): same('stress test', f'{name} {i}', round(x), L['decision']['stress'][name][i])
for d in L['decision']['totals']:
    p = getattr(m, d['stores']), d['move']
    for i, x in enumerate((*m.total(m.simulate(arms, 'all', *p)), *m.gain(arms, *p))): same('decision', f'{p} {i}', round(x), d['result_then_gain'][i])
for x in m.simulate(arms, 'all', m.TEN, m.MOVE): same('decision', x['city'], round(x['pnl']), L['decision']['cities'][x['city']][0]); same('decision', f"{x['city']} orders per store", round(x['per_store_night'], 1), L['decision']['cities'][x['city']][1])
for name, *p in (('ten break even', m.TEN), ('ten overtake six', m.TRY)): same('decision', name, round(100*m.move_needed(arms, *p), 2), L['decision']['share_needed_pct'][name])
for move, even, beat in L['must_stop']:
    for name, want, x in (('to break even', even, 0), ('to beat the fee alone', beat, m.total(m.simulate(arms, 'all'))[0])): same('decision', f'closed-store cost that must stop {name}, if {move} move', round(100*m.must_stop(arms, move=move, against=x), 1), want)
if Path('core/ask.py').exists():
    from core import ask; saved = json.load(open('outputs/answers.json', encoding='utf8'))
    for q, label, text in L['ask']: r = ask.answer(q, db, saved); same('chat', q, 'right' if r['label'].startswith(label) and text in r['text']+json.dumps(r['rows']) else f"{r['label']}: {r['text'][:80]}", 'right')
    from tests import eval_chat; same('chat', 'the score on the Ask page is current', eval_chat.score(db) == eval_chat.load('outputs/chat_score.json'), True)
# 4. things that must hold for margins to add up
same('integrity', 'store cost spread over orders', round(db.execute('select sum(store_alloc) from orders').fetchone()[0]), 2060800); same('integrity', 'store-nights with no orders', db.execute('select count(*) from store_nights where n=0').fetchone()[0], 0)
# the discount code: what it cost, and how many of its orders a paying customer base could lose before stopping it costs money
code = "coalesce(promo_code = 'NIGHT15', false)"; got = db.execute(f"select sum(({code})::int), 100*avg(({code})::int), sum(discount), .22*sum(discount), avg(gmv) filter ({code}), avg(gmv) filter (not {code}), 100*avg(.22*discount) filter ({code} and grp='control')/avg(cm_var+.22*discount) filter ({code} and grp='control') from orders where post and is_night").fetchone()
for (name, want), x in zip(L['night15'].items(), got): same('NIGHT15', name, round(float(x), 2 if isinstance(want, float) else 0), want)
# 5. what the page really shows
logging.disable(logging.WARNING)
from streamlit.testing.v1 import AppTest
for p in sorted(Path('dashboard/pages').glob('*.py')):          # every page must open without an error. Full path: AppTest reads relative paths from this file's folder
    t = AppTest.from_file(str(p.resolve()), default_timeout=90).run(); same('screen', f'errors on {p.name}: {[e.value for e in t.exception]}', len(t.exception), 0)
    for i, want in enumerate(L['screen'].get(p.stem, [])): same('screen', f'{p.stem} card {i+1}', t.metric[i].value if i < len(t.metric) else 'missing', want)
# the 12 answers and their queries must be on the live link, not only in the PDF
t = AppTest.from_file(str(Path('dashboard/pages/report.py').resolve()), default_timeout=90).run(); words = ' '.join(x.value for x in t.markdown); same('screen', 'queries on the Memo and 12 answers page', len(t.code), 12)
for x in L['memo_page']: same('screen', f'Memo and 12 answers page: {x}', 'present' if x in words else 'missing', 'present')
# the plan's biggest condition must be on the live Decision page, not only in the PDF
t = AppTest.from_file(str(Path('dashboard/pages/what_if.py').resolve()), default_timeout=90).run(); same('screen', 'Decision page says how much store cost must stop', 'need 79% of that cost to stop to break even, and 50%' in ' '.join(x.proto.body for x in t.get('html')), True)
# a question longer than the chat box allows can't be sent, and nothing says so
if Path('core/ask.py').exists():
    box = AppTest.from_file(str(Path('dashboard/pages/ask_the_data.py').resolve()), default_timeout=90).run().chat_input[0].proto.max_chars
    same('chat', f'test questions too long for the {box}-character box', ', '.join(q for part in eval_chat.load('tests/chat_questions.json').values() for q, _ in part if box and len(q) > box) or 'none', 'none')
# the Overview under awkward filters, then a new filter in the middle of a drill-down, which must start the drill-down again
def overview(**state):
    t = AppTest.from_file(str(Path('dashboard/pages/overview.py').resolve()), default_timeout=90)
    for k, v in state.items(): t.session_state[k] = v
    return t.run()
for s in (dict(city=m.CITIES), dict(group='Control', weeks=(12, 12), metric='Repeat rate'), dict(band=[], weeks=(1, 1))): t = overview(**s); same('screen', f'overview {s}: errors or missing cards', (len(t.exception), len(t.metric)) == (0, 6), True)
t = overview(weeks=(1, 8)); same('screen', 'nights before launch: says there are none', (len(t.exception), len(t.metric), len(t.info)) == (0, 0, 1), True)
t = overview(); t.session_state['path'] = ['Mumbai']; t.run(); inside = [b.label for b in t.button]; t.session_state['city'] = ['Bengaluru']; t.run(); same('screen', 'a new filter restarts the drill-down', 'Mumbai' in inside and not t.exception and t.session_state['path'] == [], True)
# 6. experiment readout, store tests and forecast, written by pipeline/analysis.py and pipeline/store_tests.py
def flat(x, k=''): return [(k, x)] if not isinstance(x, (dict, list)) else [y for i, v in (x.items() if isinstance(x, dict) else enumerate(x)) for y in flat(v, f'{k}.{i}'.strip('.'))]
for part in ('experiment', 'store_tests', 'forecast'):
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
