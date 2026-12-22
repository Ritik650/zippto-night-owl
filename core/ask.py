"""Question in, answer out, always with the SQL and a label saying how far to trust it.
1. One of the 12 checked questions -> the checked answer. 2. "metric by something, with filters" -> SQL built from metrics.py. 3. Anything else -> an LLM writes SQL, if a key is set."""
import json, re, threading, urllib.request, duckdb
from core import metrics as m
METRICS = [('cm', r'margin|profit|\bloss|\blos(e|es|ing)\b|contribution|earn|make money', 'Margin per order', '₹{:,.2f}'), ('on_time', r'on.?time|\blate\b|delay|punctual', 'On-time rate', '{:.1f}%'), ('repeat_rate', r'repeat|come back|loyal|retention', 'Repeat rate', '{:.1f}%'), ('refund_rate', r'refund', 'Refund rate', '{:.2f}%'),
           ('aov', r'\baov\b|average order|basket|order value', 'Average order value', '₹{:,.2f}'), ('net_gmv', r'net gmv', 'Net GMV', '₹{:,.0f}'), ('gmv', r'\bgmv\b|sales|revenue', 'GMV', '₹{:,.0f}'), ('orders', r'orders?\b|volume|demand|busy|busiest', 'Orders', '{:,.0f}')]
DIMS = [('store_id', r'stores?\b', 'store'), ('wk', r'weeks?\b|weekly|trend|over time', 'week'), ('hr', r'\bhours?\b|hourly|what time', 'hour'), ('grp', r'\bgroups?\b|free delivery (vs|versus|or|and)|versus control|vs control|experiment', 'group'), ('city', r'\bcit(y|ies)\b|where', 'city'), ('band', r'time of day|\bbands?\b', 'hour band')]
ND = ("if(is_night, 'Night', 'Day')", '', 'time')
CHECKED = {'Q1': r'how many.*deliver|after clean', 'Q2': r'net gmv', 'Q3': r'(share|percent|proportion|%).*night|night.*(share|percent)', 'Q4': r'aov|average order value', 'Q5': r'on.?time', 'Q6': r'(margin|profit|los).*(night|day|order)', 'Q7': r'(which|what|worst).*city.*(margin|los|negative|worst)|worst city', 'Q8': r'repeat', 'Q9': r'refund', 'Q10': r'duplicate', 'Q11': r'\butc\b', 'Q12': r'lift|per (assigned )?(user|customer)|free delivery (work|help|increase)'}

def run_safe(con, sql, seconds=10):
    """Read-only by construction: one SELECT, no file or network access (switched off on this connection), 200 rows, 10 seconds."""
    s = duckdb.extract_statements(sql)
    if len(s) != 1 or s[0].type != duckdb.StatementType.SELECT: raise ValueError('Only a single SELECT is allowed')
    t = threading.Timer(seconds, con.interrupt); t.start()
    try: return con.execute(f"select * from ({sql.strip().rstrip(';')}) limit 200").df()
    finally: t.cancel()

def parse(q):
    """Metric, breakdown and filters found in the question, or None if there is no metric."""
    q = q.lower(); hit = next((x for x in METRICS if re.search(x[1], q)), None)
    if not hit: return None
    f, said = {}, []; cities = [c for c in m.CITIES if c.lower() in q or {'Bengaluru': 'bangalore', 'Mumbai': 'bombay', 'Gurugram': 'gurgaon', 'Hyderabad': 'hyd '}[c] in q+' ']
    if cities: f['cities'] = cities; said.append(' and '.join(cities))
    w = re.search(r'weeks? (\d+)(?:\s*(?:to|-|–)\s*(\d+))?', q); f['weeks'] = (int(w[1]), int(w[2] or w[1])) if w else (1, 8) if 'before' in q else (1, 16) if 'all 16' in q or 'overall' in q else (9, 16)
    if re.search(r'control group|\bcontrol\b(?! *(vs|versus|and|or))', q) and 'free' not in q: f['group'] = 'Control'; said.append('control group')
    elif re.search(r'free.?delivery', q) and not re.search(r'control|vs|versus', q): f['group'] = 'Free delivery'; said.append('free-delivery group')
    ok = lambda d: not (d[0] == 'wk' and w) and not (d[0] == 'city' and len(cities) == 1) and not (d[0] == 'grp' and 'group' in f)
    dim = next((d for d in DIMS if ok(d) and re.search(rf'(by|per|each|which|what|across) (the )?({d[1]})', q)), None) or next((d for d in DIMS if ok(d) and re.search(d[1], q)), None) or (next(d for d in DIMS if d[0] == 'city') if len(cities) > 1 else None)
    night, day = re.search(r'night|midnight|4 ?am', q), re.search(r'\bday\b|daytime', q)
    if night and day and not dim: dim = ND
    elif night and not day: f['bands'] = m.BANDS[:1]; said.append('night')
    elif day and not night: f['bands'] = m.BANDS[1:]; said.append('day')
    said.append('since launch' if f['weeks'] == (9, 16) else 'before launch' if f['weeks'] == (1, 8) else 'all 16 weeks' if f['weeks'] == (1, 16) else 'week '+' to '.join(map(str, sorted(set(f['weeks'])))))
    return hit, dim, f, said

def build(hit, dim, f):
    w, p = m.where(**f)
    for v in p: w = w.replace('?', f"'{v}'" if isinstance(v, str) else str(v), 1)       # every value comes from a fixed list, never from the question
    d = dim[0] if dim else "'all'"
    if hit[0] == 'repeat_rate': return f"select k, 100*avg((n>=2)::int) as repeat_rate\nfrom (select {d} k, customer_id, count(*) n from orders where {w} group by 1, 2)\ngroup by 1 order by 1"
    return f"select {d} k, {m.SQL[hit[0]]} as {hit[0]}\nfrom orders\nwhere {w}\ngroup by 1 order by 1"

def llm(q, key, model, schema):
    prompt = f"""Write one DuckDB SELECT that answers the question. Reply with SQL only.\nTable orders, one row per delivered order: {schema}\nDefinitions: night means is_night. Since launch means post. {json.dumps(m.SQL)}\nRepeat rate: customers with 2 or more orders / customers with at least 1.\nQuestion: {q}"""
    r = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent', json.dumps({'contents': [{'parts': [{'text': prompt}]}]}).encode(), {'Content-Type': 'application/json', 'x-goog-api-key': key})
    return re.sub(r'^```\w*|```$', '', json.load(urllib.request.urlopen(r, timeout=20))['candidates'][0]['content']['parts'][0]['text'].strip(), flags=re.M).strip()

def answer(q, con, saved, key=None, model=None):
    # Only a command is refused: "did orders drop?" is a question
    if re.match(r'\W*(please |can you |could you )*(drop|delete|insert|update|alter|create|truncate|attach|copy)\b', q.lower()): return dict(label='Not answered', text='This chat can only read the data, not change it.', rows=[], sql=None)
    p = parse(q); narrow = p and (p[1] or p[2].get('cities') or p[2].get('group') or p[2]['weeks'] != (9, 16)); c = next((k for k, r in CHECKED.items() if re.search(r, q.lower())), None)
    if c and (not narrow or c in ('Q2', 'Q7', 'Q10', 'Q11', 'Q12') and not (p and (p[2].get('cities') or p[2]['weeks'] != (9, 16) or p[1] and p[1][0] != 'city' and c != 'Q12'))) and not ('day' not in q.lower() and 'night' not in q.lower() and c in ('Q6',)):
        s = next(x for x in saved if x['q'] == c); return dict(label='Checked answer', text=f"{s['title']}.", rows=s['rows'], sql=s['sql'], ref=c)
    if p:
        hit, dim, f, said = p; d = run_safe(con, build(hit, dim, f)); show = lambda v: ('−' if v < 0 else '')+hit[3].format(abs(v)); scope = ', '.join(said); val = d.columns[-1]
        if not len(d) or d[val].isna().all(): return dict(label='No data', text=f'No orders match that ({scope}). Nights only exist from week 9.', rows=[], sql=build(hit, dim, f))
        nm = lambda v: {'free_delivery': 'Free delivery', 'control': 'Control'}.get(v, f'Week {v}' if dim[0] == 'wk' else f'{int(v):02d}:00' if dim[0] == 'hr' else str(v))
        if not dim: return dict(label='Built from the metric definitions', text=f'{hit[2]}, {scope}: **{show(d[val][0])}**.', rows=[], sql=build(hit, dim, f))
        s = d.sort_values(val); return dict(label='Built from the metric definitions', text=f'{hit[2]} by {dim[2]}, {scope}. '+' '.join([f'Lowest: **{nm(s.k.iloc[0])}** ({show(s[val].iloc[0])}).', f'Highest: **{nm(s.k.iloc[-1])}** ({show(s[val].iloc[-1])}).'][::1 if re.search(r'los|worst|lowest|least|slow|fewest', q.lower()) else -1]), rows=[{dim[2].capitalize(): nm(a), hit[2]: show(b)} for a, b in zip(d.k, d[val])], chart=(d.k.map(nm).tolist(), d[val].tolist(), hit[2]), sql=build(hit, dim, f))
    if key and model:
        try: sql = llm(q, key, model, ', '.join(f'{a} {b}' for a, b, *_ in con.execute('describe orders').fetchall())); return dict(label='Written by AI, not checked', text='Read the SQL before you rely on this.', rows=run_safe(con, sql).to_dict('records'), sql=sql)
        except Exception: pass
    return dict(label='Not answered', text='I can answer questions about orders, GMV, average order value, margin, repeat rate, on-time and refunds, by city, store, week, hour or experiment group. Try “Which store loses the most per night order?”', rows=[], sql=None)
