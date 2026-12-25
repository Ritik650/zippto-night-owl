"""Question in, answer out, always with the SQL and a label saying how far to trust it.
A question is read in steps: which weeks, what to measure, per what, which orders, split by what. Each step uses up its own words.
A word left over might change the number, so the chat names it and gives no number. If an LLM key is set, those questions go to the LLM instead and the answer is marked as unchecked."""
import json, re, threading, urllib.request, duckdb
from core import metrics as m

# 1. What to measure: words, name, SQL, unit, kind. 'rate' is finished, 'sum' is a total, 'each' is per order unless the question says "total", 'count' can't be divided. The first match wins
MONEY = r'(?:net )?(?:profits?|loss|losses)|loses?|losing|lost|earns?|earned|makes?|making|money'
MEASURES = [(r'repeat rate', 'Repeat rate', 'repeat', '%.1f', 'rate'),
    (r'refund rate(?: as an? (?:share|percent) of gmv)?|(?:share|percent) of gmv (?:was |is |gets? |got )?refunded', 'Refund rate', m.SQL['refund_rate'], '%.2f', 'rate'),
    (r'night share(?: of orders)?', 'Share of orders at night', m.MORE['night_share'], '%.2f', 'rate'), (r'late (?:delivery |orders? )?(?:rate|share|percent)', 'Late rate', m.MORE['late'], '%.2f', 'rate'),
    (r'on time(?: delivery| orders?)?(?: rate| share| percent)|on time|punctuality', 'On-time rate', m.SQL['on_time'], '%.1f', 'rate'), (r'median (?:order value|basket(?: size| value)?|gmv)', 'Median order value', m.MORE['median'], '₹.2f', 'rate'),
    (r'aov|(?:order|basket|ticket) (?:value|size|amount)|basket', 'Average order value', m.SQL['aov'], '₹.2f', 'rate'), (r'how long|delivery (?:time|minutes)', 'Average delivery time in minutes', m.MORE['minutes'], '.1f', 'rate'),
    (r'break ?even', 'Orders a store needs each night to break even', m.MORE['break_even'], '.1f', 'rate'), (r'(?:contribution |profit )?margins?(?: positive| negative)?|contribution|profitable', 'Margin', m.MORE['cm_total'], '₹', 'each'), (MONEY, 'Margin', m.MORE['cm_total'], '₹', 'sum'),
    (r'rider costs?', 'Rider cost', m.MORE['rider'], '₹', 'each'), (r'packaging(?: costs?)?', 'Packaging', m.MORE['packaging'], '₹', 'each'), (r'store costs?', 'Store cost', m.MORE['store_cost'], '₹', 'each'), (r'discounts?', 'Discount', m.MORE['discount'], '₹', 'each'),
    (r'net gmv|gmv minus refunds', 'Net GMV', m.SQL['net_gmv'], '₹', 'sum'), (r'refunds?(?: amounts?| value)?', 'Refunds', m.MORE['refunds'], '₹', 'sum'), (r'gmv|sales|revenue', 'GMV', m.SQL['gmv'], '₹', 'sum'),
    (r'(?:how many|number of) (?:night )?(?:customers|buyers|people)', 'Customers who ordered', m.MORE['customers'], 'n', 'count'), (r'(?:how many|number of) (?:night )?stores', 'Stores with orders', m.MORE['stores'], 'n', 'count'),
    (r'orders?|volume|demand|busy|busiest|quietest', 'Orders', m.SQL['orders'], 'n', 'sum'), (r'customers|buyers', 'Customers who ordered', m.MORE['customers'], 'n', 'count')]

# 2. True or false for each order. "How many orders were late" counts them, "what share of orders were late" divides
NIGHT, DAY = r'(?:between |from )?(?:midnight|12 ?am) (?:to|and) (?:4|four) ?am|night ?time|nights?|overnight', r'day ?time|days?'
GROUP = {'free_delivery': r'(?:had |with |got )?free delivery(?: group| arm| customers?| users?)?', 'control': r'(?:control|paying)(?: group| arm| customers?| users?)?'}
FACTS = [(r'(?<!how )late|delayed', 'that came late', 'delivered>promised'), (r'on time|within the promised (?:minutes|time)', 'that came on time', 'delivered<=promised'), (r'refunded', 'that were refunded', 'refund>0'),
    (r'(?:used|had|with|using) (?:an? )?(?:promo codes?|promos?|coupons?|discounts?)', 'with a promo code', "coalesce(promo_code, '')<>''")]
PLACES = [(GROUP['free_delivery'], 'from the free-delivery group', "grp='free_delivery'"), (GROUP['control'], 'from the control group', "grp='control'"), (NIGHT, 'at night', 'is_night'), (DAY, 'in the day', 'not is_night')]+[(c.lower(), f'from {c}', f"city='{c}'") for c in m.CITIES]

# The brief explains some measures in brackets. Those words repeat our own definition, so they change nothing: when the first part is there, the second is used up
DEFINED = [(r'margins?', r'net revenue after discounts minus rider(?: costs?)? packaging and (?:night )?store costs?(?: including store nights with no orders)?'), (r'refund rate', r'refunded gmv as (?:an? )?(?:share|percent) of gmv'), (r'on time', r'delivered within the promised (?:minutes|time)'),
    (r'net gmv', r'gmv minus refunds'), (r'order value', r'(?<=order value )gmv'), (r'repeat rate', r'of customers with (?:at least one|a) night order(?: since launch)? what percent placed (?:2|two) or more')]

# "What percent of Mumbai night customers reordered" is the repeat rate too. The words between "of" and "customers" stay behind, because they are filters
AGAIN = r'(?:with (?:at least one|an?) (?:night )?order )?(?:who |that )?(?:reordered|ordered again|came back|come back|returned|(?:placed|made) (?:2|two) or more(?: night)?(?: orders)?)'
CAME_BACK = rf"(?:share|percent) of (?:(?:{NIGHT}|{DAY}|{'|'.join(c.lower() for c in m.CITIES)}) )*customers {AGAIN}"

# 3. Per what, and split by what
PER = [('store per night', r'(?:per|each|every|a) stores? (?:per|each|every|a) night', 'count(distinct store_id||dt)'), ('order', rf'(?:per|each|every|an?) (?:(?:{NIGHT}|{DAY}) )?orders?', 'count(*)'),
    ('customer', r'(?:per|each|every|a) (?:night )?(?:customer|buyer|user)', 'count(distinct customer_id)'), ('night', r'(?:per|each|every|a) night', 'count(distinct dt)'), ('day', r'(?:per|each|every|a) day', 'count(distinct dt)')]
SPLIT = [('day of the week', r'days? of the week', 'dayname(dt)'), ('part of the week', r'(?:weekdays?|weekends?)(?: nights?)? (?:and|vs|versus|or|to|than|with) (?:weekdays?|weekends?)', "if(isodow(dt)>5, 'Weekend', 'Weekday')"),
    ('store', r'stores?', 'store_id'), ('week', r'weeks?|weekly|trend|over time', 'wk'), ('hour band', r'time of day|(?:hour )?bands?', 'band'), ('hour', r'hours?|hourly|what time', 'hr'), ('group', r'(?:test |experiment )?(?:groups?|arms?)', 'grp'), ('city', r'city|cities|where', 'city')]

# 4. The checked answers with words of their own: what must be there, and what else may be. SAME finds the others once a question is read
CHECKED = {'Q1': (r'after cleaning', r'how many|orders?|(?:all )?16 weeks'), 'Q10': (r'duplicates?', r'how many|orders?|rows?|removed?'), 'Q11': (r'utc', r'how many|raw|orders?|rows?|timestamps?|stamped'),
    'Q12': (r'free delivery(?: experiment| test| offer)? (?:work|help|increase)|free delivery (?:customers?|users?) order more|per assigned (?:user|customer)|lift', r'how many|how much|orders?|night|lift|percent|free delivery(?: group)?|control(?: groups?)?|experiment|since launch')}
SAME = {('Share of orders at night', None, ()): 'Q3', ('Repeat rate', None, ('night',)): 'Q8', ('Net GMV', 'city', ()): 'Q2', ('Average order value', 'time', ()): 'Q4', ('On-time rate', 'time', ()): 'Q5', ('Margin per order', 'time', ()): 'Q6'}

# 5. Words that never change the number. Words that compare are fine only when the answer shows what is compared
PLAIN = set('a all am an and any are arrived as at be been by came come comes could data delivered delivery did do does during for from get gets give given got had has have how i in is it its just list made me my of on only or ordered our place placed please s show since take takes tell that the their them then there these they those to us was we were what which with would you your zippto'.split())
COMPARE = r'compared?|difference|differ|between|among|across|each|every|versus|vs|than|most|least|more|less|fewer|fewest|highest|lowest|higher|lower|best|worst|better|worse|biggest|smallest|negative|positive|rank|ranked|changed?|drop|dropped|fall|fell|rise|rose|grow|grew|increased?|decreased?'
AHEAD = r'\b(next|will|tomorrow|future|predict\w*|forecast\w*|expect\w*|going to be)\b'
ELSEWHERE = [(r'cancel\w*|test orders?|missing|spell\w*', 'The Data quality page covers that.'), (r'conver\w*|significan\w*|confidence|novelty|frequency|experiment|worth|randomi\w*|habits?|users?|also|too', 'The Experiment page covers that.'),
    (r'clos(?:e|es|ed|ing)|save|should|plan|trial|recommend\w*|decision', 'The Decision page covers that.'), (r'ai|memo', 'The Memo and 12 answers page covers that.'), (r'(?:hour )?bands? and cit(?:y|ies)|cit(?:y|ies) and (?:hour )?bands?', 'The Overview page shows margin by hour band and city.')]

def run_safe(con, sql, seconds=10):
    """Read-only by construction: one SELECT, no file or network access (switched off on this connection), 200 rows, 10 seconds."""
    s = duckdb.extract_statements(sql)
    if len(s) != 1 or s[0].type != duckdb.StatementType.SELECT: raise ValueError('Only a single SELECT is allowed')
    t = threading.Timer(seconds, con.interrupt); t.start()
    try: return con.execute(f"select * from ({sql.strip().rstrip(';')}) limit 200").df()
    finally: t.cancel()

class Words:
    """The question in plain lower-case words. take() finds a phrase and uses up its words, so what remains is what nobody understood."""
    def __init__(self, q):
        q = re.sub(r'(\d)\s*[-–]\s*(\d)', r'\1 to \2', q.lower().replace('%', ' percent '))
        for old, new in (('late[ -]nights?|night owl', 'night'), ('bangalore|blr', 'bengaluru'), ('bombay', 'mumbai'), ('gurgaon', 'gurugram'), ('hyd', 'hyderabad'), ('avg|mean', 'average'), ('proportion|fraction|percentage', 'percent'), ('deliveries', 'orders'), ('orders (?:did|do) we make', 'orders did we get')): q = re.sub(rf'\b(?:{old})\b', new, q)
        self.s = ' '.join(re.findall(r'[^\W_]+|₹', q))
    def has(self, phrase): return re.search(rf'(?<!\w)(?:{phrase})(?!\w)', self.s)
    def take(self, phrase, once=False):
        first = hit = self.has(phrase)
        while hit: self.s = f'{self.s[:hit.start()]}|{self.s[hit.end():]}'; hit = None if once else self.has(phrase)
        return first
    def left(self): return [w for w in re.findall(r'[^\W_]+|₹', self.s) if w not in PLAIN]

def parse(q):
    """What a question asks for, words that say which orders were used, and the words left over. None if there is nothing here the chat can measure."""
    x = Words(q); f, said = {}, []
    for measure, meaning in DEFINED:
        if x.has(measure): x.take(meaning)
    w = x.take(r'weeks? (\d+)(?: to (?:week )?(\d+))?', once=True)
    f['weeks'] = (int(w[1]), int(w[2] or w[1])) if w else (16, 16) if x.take('last week') else (1, 8) if x.take('before(?: the)? launch') else (1, 16) if x.take('(?:across |over )?(?:all |the )*16 weeks|overall') else (9, 16)
    if f['weeks'] == (9, 16): x.take('(?:since|after)(?: the)? launch')

    # What to measure. In "what share of night orders were late" the fact comes after the noun, and the words before the noun are filters
    night = bool(x.has(NIGHT)) and not x.has('night share')
    again = x.has(CAME_BACK)
    if again: x.take('(?:share|percent) of'); x.take(AGAIN); hit = MEASURES[0]
    else: hit = next((v for v in MEASURES[:3] if x.take(v[0])), None)
    share = None if hit else re.match(r'(.*)\b(?:share|percent) of (.*?)\b(orders|gmv)\b(.*)', x.s)
    if share:
        tail = Words(share[4]); fact = next((v for v in (FACTS if share[3] == 'orders' else [])+PLACES if tail.take(v[0])), None); x.s = f'{share[1]}|{share[2]}|{tail.s}'; night = bool(x.has(NIGHT))
        if not fact or fact in PLACES and any(tail.has(v[0]) for v in PLACES): return None             # two places after the noun can be read two ways
        hit = ('', f"Share of {'GMV from orders' if share[3] == 'gmv' else 'orders'} {fact[1]}", f'100*sum(gmv*({fact[2]})::int)/sum(gmv)' if share[3] == 'gmv' else f'100*avg(({fact[2]})::int)', '%.2f', 'rate')
    per = day = None
    for p in PER:
        if t := x.take(p[1]): per, day = p, p[0] == 'order' and 'day' in t[0]; break
    if not hit and x.has('orders?') and not x.has('rate|share|percent') and (fact := next((v for v in FACTS if x.take(v[0])), None)): x.take('orders?'); hit = ('', f'Orders {fact[1]}', f'count(*) filter ({fact[2]})', 'n', 'sum')
    hit = hit or next((v for v in MEASURES[3:] if x.take(v[0])), None)
    if not hit: return None
    _, name, sql, unit, kind = hit; even = 'break even' in name

    # Words that belong to one measure and no other
    if name == 'Margin': x.take(MONEY); kind = 'sum' if x.take('in lakhs?|lakhs?') else kind
    if unit == 'n' or even: x.take('how many|number of|count')
    if name != 'Orders': x.take('orders?')
    if name == 'Repeat rate': x.take('customers?')
    if unit[0] == '%': x.take('(?:in )?percent')
    if name == 'Stores with orders': x.take('open')
    if even: x.take('(?:a |per |each )?stores?|needs?|needed'); per = None
    if even or name == 'Store cost': night = True

    # Per what
    if not per and kind in ('sum', 'each') and x.has('average'): per = next(((n, w, f'count(distinct {c})') for n, w, c in SPLIT if n in ('store', 'week', 'city') and x.take(f'(?:per|a) {n}')), None)
    much = kind == 'each' and not per and (x.has('how much') and x.has('did|do|does') or x.has('per (?:store|week|hour|city|group)'))       # "how much discount did we give" asks for a total
    total = kind != 'rate' and bool(x.take('(?:in )?total|altogether|combined')) or bool(much)
    if per and (kind == 'count' or kind == 'rate' and not (per[0] == 'order' and name.startswith('Average'))): return None
    if kind == 'each' and not per and not total: per = PER[1]
    if per and kind != 'rate': name, sql = f'{name} per {per[0]}', f'{sql}::double/{per[2]}'
    if per or kind == 'rate': x.take('average')
    if unit == '₹': x.take('how much')

    # Which orders, and split by what. Only one split at a time
    by = next((v for v in SPLIT[:2] if x.take(v[1])), None); cities = [c for c in m.CITIES if x.take(c.lower())]; groups = [g for g, w in GROUP.items() if x.take(w)]
    x.take(NIGHT); day = bool(x.take(DAY)) or day; night = night or bool(groups) and not day              # the experiment only changed night orders
    top = x.take(r'(?:top|best|worst|bottom) ([1-9]\d?)'); by = by or next((v for v in SPLIT[2:] if x.take(f'(?:per )?(?:{v[1]})')), None) or (SPLIT[-1] if len(cities) > 1 and not total else SPLIT[-2] if len(groups) > 1 else ('time', '', "if(is_night, 'Night', 'Day')") if night and day else None)
    if by == SPLIT[-1] and len(cities) == 1: by = None
    if night and day and (again or kind == 'count' and not x.has('vs|versus|compared?')): return None        # "night customers who ordered in the day" is about both at once, not a comparison
    if len(groups) > 1 and by != SPLIT[-2] or night and day and by[0] != 'time' or top and not by: return None
    if by: x.take(COMPARE)
    if cities: f['cities'] = cities; said.append(' and '.join(cities))
    if len(groups) == 1: f['group'], text = {'free_delivery': ('Free delivery', 'free-delivery group'), 'control': ('Control', 'control group')}[groups[0]]; said.append(text)
    if night != bool(day): f['bands'] = m.BANDS[:1] if night else m.BANDS[1:]; said += [] if per and per[0].endswith('night') or even else ['night' if night else 'day']
    ref = SAME.get((name, by and by[0], tuple(said))) if f['weeks'] == (9, 16) and not top else None; a, b = f['weeks']
    said.append({(9, 16): 'since launch', (1, 8): 'before launch', (1, 16): 'all 16 weeks'}.get((a, b), f'week {a}' if a == b else f'weeks {a} to {b}'))
    return dict(name=name, sql=sql, unit=unit, whole=kind != 'rate' and not per, by=by, f=f, said=', '.join(said), left=x.left(), ref=ref, top=top and (int(top[1]), top[0].split()[0]))

def build(p):
    w, values = m.where(**p['f'])
    for v in values: w = w.replace('?', f"'{v}'" if isinstance(v, str) else str(v), 1)       # every value comes from a fixed list, never from the question
    k = p['by'][2] if p['by'] else "'all'"
    if p['sql'] == 'repeat': return f"select k, 100*avg((n>=2)::int) as value\nfrom (select {k} k, customer_id, count(*) n from orders where {w} group by 1, 2)\ngroup by 1 order by 1"
    return f"select {k} k, {p['sql']} as value\nfrom orders\nwhere {w}\ngroup by 1 order by 1"

def show(v, p):
    """A number as text. A total margin reads better in lakh."""
    sign, v, u = '−' if v < 0 else '', abs(v), p['unit']
    if p['name'] == 'Margin': return f'{sign}₹{v/1e5:,.2f} lakh'
    if u in ('n', '₹'): return f"{sign}{u.strip('n')}{v:,.{0 if p['whole'] else 2}f}"
    return f"{sign}{'₹' if '₹' in u else ''}{v:,{u.strip('₹%')}}{'%' if '%' in u else ''}"

def llm(q, key, model, schema):
    prompt = f"""Write one DuckDB SELECT that answers the question. Reply with SQL only.\nTable orders, one row per delivered order: {schema}\nDefinitions: night means is_night. Since launch means post. {json.dumps(m.SQL)}\nRepeat rate: customers with 2 or more orders / customers with at least 1.\nQuestion: {q}"""
    r = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent', json.dumps({'contents': [{'parts': [{'text': prompt}]}]}).encode(), {'Content-Type': 'application/json', 'x-goog-api-key': key})
    return re.sub(r'^```\w*|```$', '', json.load(urllib.request.urlopen(r, timeout=20))['candidates'][0]['content']['parts'][0]['text'].strip(), flags=re.M).strip()

def answer(q, con, saved, key=None, model=None):
    no = lambda t: dict(label='Not answered', text=t, rows=[], sql=None)
    def checked(ref): s = next(a for a in saved if a['q'] == ref); return dict(label='Checked answer', text=f"{s['title']}.", rows=s['rows'], sql=s['sql'], ref=ref)
    # Only a command is refused: "did orders drop?" is a question
    if re.match(r'\W*(please |can you |could you )*(drop|delete|insert|update|alter|create|truncate|attach|copy|set|change|remove)\b', q.lower()): return no('This chat can only read the data, not change it.')
    if re.search(AHEAD, q.lower()): return no('This chat only knows the 16 weeks in the data. The forecast is on the Decision page.')
    for ref, (must, may) in CHECKED.items():
        x = Words(q)
        if x.take(must) and (x.take(may) or True) and not x.left(): return checked(ref)
    p = parse(q)
    if p and not p['left']:
        if p['ref']: return checked(p['ref'])
        sql = build(p); d = run_safe(con, sql); a = dict(label='Built from the metric definitions', rows=[], sql=sql)
        if not len(d) or d.value.isna().all(): return a | dict(label='No data', text=f"No orders match that ({p['said']}). Nights only exist from week 9.")
        shared = ' Both groups share each store’s cost, so this isn’t what nights would earn if everyone paid. The Decision page works that out.' if p['name'].startswith('Margin') and ('group' in p['f'] or p['by'] and p['by'][0] == 'group') else ''
        if not p['by']: return a | dict(text=f"{p['name']}, {p['said']}: **{show(d.value[0], p)}**.{shared}")
        by, low = p['by'][0], bool(re.search(r'los|worst|lowest|least|fewest|bottom', q.lower()))
        if p['top']: d = d.sort_values('value', ascending=low).head(p['top'][0]).reset_index(drop=True)
        d['k'] = [{'free_delivery': 'Free delivery', 'control': 'Control'}.get(k, f'Week {k}' if by == 'week' else f'{int(k):02d}:00' if by == 'hour' else str(k)) for k in d.k]
        end = lambda v: ' and '.join(f'**{k}**' for k in d.k[d.value == v])+f' ({show(v, p)})'          # both names if two are level
        text = f"{'Lowest' if low else 'Highest'} {len(d)}: "+', '.join(end(v) for v in d.value.unique()) if p['top'] else '. '.join([f'Lowest: {end(d.value.min())}', f'Highest: {end(d.value.max())}'][::1 if low else -1])
        return a | dict(text=f"{p['name']} by {by}, {p['said']}. {text}.{shared}", rows=[{by.capitalize(): k, p['name']: show(v, p)} for k, v in zip(d.k, d.value)], chart=(d.k.tolist(), d.value.tolist(), p['name']))
    if key and model:
        try: sql = llm(q, key, model, ', '.join(f'{a} {b}' for a, b, *_ in con.execute('describe orders').fetchall())); return dict(label='Written by AI, not checked', text='Read the SQL before you rely on this.', rows=run_safe(con, sql).to_dict('records'), sql=sql)
        except Exception: pass
    page = next((t for w, t in ELSEWHERE if Words(q).has(w)), '')
    if p: return no(f"I can’t use “{' '.join(p['left'])}” in this question, so I won’t guess a number. {page or 'I can filter by city, week 1 to 16, day or night, and experiment group, and split by one thing at a time.'}")
    return no(page and f'I can’t answer that here. {page}' or 'I can answer questions about orders, customers, GMV, order value, margin, repeat rate, late orders and refunds, by city, store, week, hour or experiment group. Try “Which store loses the most per night order?”')
