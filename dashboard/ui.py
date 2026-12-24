"""Shared by every page: data connection, styles, the receipt, the filter row and KPI definitions."""
import base64, json, math, streamlit as st
from pathlib import Path
from core import metrics as m, figures as fig
CFG = {'displayModeBar': False}
@st.cache_resource
def _db(): return m.connect()
def con(): return _db().cursor()          # one cursor per run keeps sessions apart
@st.cache_data
def load(name): return json.load(open(f'outputs/{name}.json', encoding='utf8'))
def arms(): return load('arm_city')

def fonts():
    """The fonts from static/, written into the CSS, for pages that can't load files: the till's iframe and the PDF."""
    font = lambda fam, f, w, r: f"@font-face{{font-family:'{fam}';font-weight:{w};src:url(data:font/woff2;base64,{base64.b64encode(Path('static', f).read_bytes()).decode()}) format('woff2');unicode-range:{r}}}"
    LATIN, EXT = 'U+0000-00FF,U+2000-206F,U+2190-2193,U+2212', 'U+0100-02AF,U+20A0-20CF'
    return font('Anek Latin', 'anek-latin.woff2', '100 800', LATIN)+font('Anek Latin', 'anek-latin-ext.woff2', '100 800', EXT)+''.join(font('IBM Plex Mono', f'plex-mono{x}-{w}.woff2', w, r) for w in (400, 600) for x, r in (('', LATIN), ('-ext', EXT)))

CSS = """<style>
.block-container{padding-top:3.6rem;padding-bottom:4rem;max-width:1180px}
h1{font-size:2.55rem!important;line-height:1.08!important;font-weight:650!important;letter-spacing:-.015em;color:#2E299F!important;font-stretch:92%;text-wrap:balance;padding-bottom:.35rem!important}
h2,h3{font-weight:620!important;color:#23233A!important} h3{font-size:1.32rem!important;padding-top:.9rem!important}
p,li{font-size:1.06rem;line-height:1.5} .lead{font-size:1.2rem;line-height:1.5;max-width:36rem;margin:.35rem 0 1.2rem} .lead.wide{max-width:46rem} .nw{white-space:nowrap}
[data-testid="stMetric"]{border-left:2px solid #C9CBDC;padding:.1rem 0 .1rem .8rem} [data-testid="stMetricValue"]{font-size:1.8rem;font-weight:620;font-variant-numeric:tabular-nums} [data-testid="stMetricLabel"] p{font-size:1rem} [data-testid="stMetricDelta"]{background:none!important;padding:0!important;color:#5F6178!important;font-size:.98rem}
.hero{display:flex;gap:2.6rem;align-items:flex-start;flex-wrap:wrap} .hero>div:first-child{flex:1 1 25rem} .hero .plan td:nth-child(2){white-space:nowrap} .bills{display:flex;gap:1.1rem;flex-wrap:wrap}
.bill{--z:conic-gradient(from 135deg at top,#0000,#000 1deg 89deg,#0000 90deg) top/12px 51% repeat-x,conic-gradient(from -45deg at bottom,#0000,#000 1deg 89deg,#0000 90deg) bottom/12px 51% repeat-x;-webkit-mask:var(--z);mask:var(--z);
 background:#fff;width:17.2rem;padding:1.5rem 1.15rem 1.35rem;font:400 .86rem/1.75 'IBM Plex Mono',monospace;color:#23233A;font-variant-numeric:tabular-nums}
.bill b{font-weight:600} .bill .t{font:620 1.3rem/1.2 'Anek Latin',sans-serif;display:block} .bill .s{color:#5F6178;display:block;padding-bottom:.55rem;border-bottom:1px dashed #A9ACBF;margin-bottom:.5rem}
.bill div{display:flex;justify-content:space-between} .bill .sum{border-top:1px dashed #A9ACBF;margin-top:.5rem;padding-top:.55rem;font-weight:600;font-size:1.02rem}
table.plan{border-collapse:collapse;width:100%;max-width:34rem;font-size:1.06rem} .plan td{border:0;border-top:1px solid #C9CBDC;padding:.5rem .7rem .5rem 0;vertical-align:top} .plan tr:last-child td{border-bottom:1px solid #C9CBDC} .plan caption{caption-side:top;text-align:left;color:#5F6178;padding-bottom:.1rem;font-size:1.02rem} .plan b{font-weight:640} .plan th{text-align:left;font-weight:450;color:#5F6178;padding:0 .7rem .35rem 0;border:0} .plan .n{text-align:right;font-variant-numeric:tabular-nums} table.plan.full{max-width:none;font-size:1rem}
.bills.pair .bill{flex:1 1 13rem;width:auto}
.say{max-width:46rem} .say p{margin:0 0 .75rem}
@media(max-width:640px){h1{font-size:2rem!important}.bill{width:100%}}
</style>"""

def bill(title, b, colour, verb=None):
    """The signature element: an order's margin as a till receipt. Lines are rounded so they add up to the printed total."""
    if not b: return ''
    # Round down to paise, then give the missing paise to the lines rounded down the most
    L = [x for x in b['lines'] if abs(x[1]) > .004]; p = [math.floor(v*100) for _, v in L]
    for i in sorted(range(len(p)), key=lambda i: p[i]-L[i][1]*100)[:max(round(b['total']*100)-sum(p), 0)]: p[i] += 1
    row = lambda n, v, c='': f'<div class="{c}"><span>{n}</span><span>{fig.inr(v, 2)}</span></div>'
    return f'<div class="bill"><b class="t" style="color:{colour}">{title}</b><span class="s">average of {b["n"]:,}</span>' + ''.join(row(n, v/100) for (n, _), v in zip(L, p)) + row(verb or ('Zippto makes' if b['total'] >= 0 else 'Zippto loses'), abs(b['total']) if not verb else b['total'], 'sum') + '</div>'

def say(pairs):
    """Short paragraphs that each open with their point in bold."""
    st.html('<div class="say">'+''.join(f'<p><b>{a}</b> {b}</p>' for a, b in pairs)+'</div>')

def filters():
    """One filter block, bound to the URL: any view can be linked to from the memo."""
    a, d = st.columns([1.7, 1], gap='large'); b, c = st.columns([1.7, 1], gap='large')
    city = a.pills('City', m.CITIES, selection_mode='multi', key='city', bind='query-params', wrap=True)
    band = b.pills('Hour band (IST)', m.BANDS, selection_mode='multi', default=['Night 00-04'], key='band', bind='query-params', wrap=True)
    wk = c.select_slider('Weeks (nights launched in week 9)', list(range(1, 17)), value=(9, 16), key='weeks', bind='query-params')
    grp = d.segmented_control('Experiment group', list(m.GROUPS), default='All', required=True, key='group', bind='query-params', wrap=True)
    return dict(cities=city, bands=band, weeks=wk, group=grp)

CARDS = [('Orders', 'orders', lambda v: f'{v:,.0f}'), ('GMV', 'gmv', lambda v: f'₹{v/1e7:.2f} cr'), ('AOV', 'aov', lambda v: fig.inr(v, 2)), ('Margin per order', 'cm', lambda v: fig.inr(v, 2)),
         ('Repeat rate', 'repeat_rate', lambda v: f'{v:.1f}%'), ('On-time', 'on_time', lambda v: f'{v:.1f}%')]
HELP = {'cm': '22% of (GMV − discount) + delivery fee − rider − ₹7 packaging − night store cost', 'repeat_rate': 'Customers with 2 or more orders inside the current filters. Shorter date ranges always give lower rates.',
        'on_time': 'Delivered within the promised minutes. Night promises 15 minutes and day promises 10, so the two are not like for like.', 'aov': 'GMV per delivered order, before discounts and refunds.'}
def metric(c, label, value, sub=None, **k): c.metric(label, value, sub, delta_color='off', delta_arrow='off', **k)
