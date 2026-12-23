import pandas as pd, streamlit as st
from core import metrics as m, figures as fig
from dashboard import ui
con = ui.con(); NIGHT = ['Night 00-04']

def drill(f):
    if st.session_state.get('drill_for') != f: st.session_state.drill_for, st.session_state.path = f, []   # a new filter starts the drill-down again
    st.subheader('Drill down to single orders'); path = st.session_state.path; crumbs = st.container(horizontal=True, gap='small')
    for i, name in enumerate(['All cities']+path):
        if crumbs.button(str(name), key=f'crumb{i}', type='tertiary', disabled=i == len(path)): st.session_state.path = path[:i]; st.rerun()
    lv = len(path); g = {**f, 'cities': [path[0]] if lv else f['cities'], 'store': path[1] if lv > 1 else None, 'night': path[2] if lv > 2 else None}; N = st.column_config.NumberColumn
    if lv == 3:
        w, p = m.where(**g); names = {'order_id': 'Order', 'ts': 'Ordered (IST)', 'customer_id': 'Customer', 'gmv': 'GMV (₹)', 'discount': 'Discount (₹)', 'fee': 'Fee (₹)', 'refund': 'Refund (₹)', 'promised': 'Promised min', 'delivered': 'Took min', 'margin': 'Margin (₹)'}
        st.dataframe(con.execute(f'select order_id, ts, customer_id, gmv, discount, fee, refund, promised, delivered, round(cm_var-store_alloc,2) margin from orders where {w} order by ts', p).df().rename(columns=names), hide_index=True, height=360, column_config={'Ordered (IST)': st.column_config.DatetimeColumn(format='D MMM, HH:mm')}); return
    d = m.by(con, ['city', 'store_id', 'dt'][lv], **g)
    if lv < 2: d = d.sort_values('cm', ignore_index=True)   # worst margin first
    if lv == 2: d['k'] = pd.to_datetime(d.k).dt.date
    head = ['City', 'Store', 'Date'][lv]; names = {'k': head, 'orders': 'Orders', 'gmv': 'GMV (₹)', 'aov': 'AOV (₹)', 'cm': 'Margin per order (₹)', 'repeat_rate': 'Repeat rate', 'on_time': 'On-time', 'refund_rate': 'Refund rate'}; t = d[list(names)].rename(columns=names)
    e = st.dataframe(t, hide_index=True, on_select='rerun', selection_mode='single-row', key=f'drill{lv}-{path}', height='auto' if len(t) < 12 else 420,
        column_config={'Orders': N(format='%,.0f'), 'GMV (₹)': N(format='%,.0f'), 'AOV (₹)': N(format='%.2f'), 'Margin per order (₹)': N(format='%.2f'), 'Repeat rate': N(format='%.1f%%'), 'On-time': N(format='%.1f%%'), 'Refund rate': N(format='%.2f%%')})
    a, b = st.columns([5, 1]); a.caption(f'Tick a row to open that {head.lower()}: city, then store, then date, then every order.'); b.download_button('Download CSV', t.to_csv(index=False), 'zippto_view.csv', 'text/csv')
    if e.selection.rows: st.session_state.path = path+[d.k.iloc[e.selection.rows[0]]]; st.rerun()

# verdict: fixed, always for the 8 weeks since launch
n = m.kpis(con, bands=NIGHT); ctl = m.kpis(con, bands=NIGHT, group='Control'); fee = {r['city']: r for r in m.simulate(ui.arms(), 'all')}; plans = list(m.PLANS.values()); today = m.total(m.simulate(ui.arms(), **plans[0]))[0]; v, lo, hi = m.total(m.simulate(ui.arms(), **plans[3])); g = m.gain(ui.arms(), m.EIGHT, 1)
call = {'Bengaluru': ('Keep', fig.GOOD), 'Mumbai': ('Prove it in 4 weeks', '#8A5A00'), 'Gurugram': ('Stop', fig.BAD), 'Hyderabad': ('Stop', fig.BAD)}
rows = ''.join(f"<tr><td><b>{c}</b></td><td style='color:{call[c][1]}'><b>{call[c][0]}</b></td><td class='n'>{fee[c]['per_store_night']:.0f}</td><td class='n'>{fee[c]['breakeven']:.0f}</td></tr>" for c in m.CITIES)
st.title(f"Nights lose {fig.inr(-n['cm'], 2)} an order. Fixing that is worth ₹{g[0]/1e5:.0f} lakh every 8 weeks.")
st.html(f"""<div class="hero"><div><p class="lead">Charge everyone the ₹25 fee and run nights only where stores are busy enough. That takes 8 weeks of nights from <span class="nw">{fig.lakh(today)}</span> to about break-even <span class="nw">({fig.lakh(v)}, 95% range {lo/1e5:.2f} to {hi/1e5:.2f}).</span></p>
<table class="plan"><caption>Orders per store each night, if everyone pays the fee</caption><tr><th></th><th></th><th class="n">Gets</th><th class="n">Needs</th></tr>{rows}</table></div>
<div class="bills">{ui.bill('A night order', m.bill(con, bands=NIGHT), fig.NIGHT)}{ui.bill('A day order', m.bill(con, bands=m.BANDS[1:]), '#8A5A00')}</div></div>""")

st.subheader('Explore the numbers'); f = ui.filters(); k = m.kpis(con, **f)
if not k: st.info('No orders match these filters. Nights only exist from week 9.'); st.stop()
night_only = f['bands'] == NIGHT; other = m.kpis(con, **{**f, 'bands': m.BANDS[1:] if night_only else NIGHT})
for c, (name, key, show) in zip(st.columns(6), ui.CARDS): ui.metric(c, name, show(k[key]), f"{'Day' if night_only else 'Night'} {show(other[key])}" if other else None, help=ui.HELP.get(key))
if f['group'] != 'All': st.caption('These orders share each store’s cost with the other group, so their margin looks better than it would alone. To see what happens if everyone pays the fee, use the Decision page.')
l, r = st.columns([1.9, 1], gap='large')
with l:
    st.subheader('Are stores busy enough at night?'); c = m.by(con, 'city', **{**f, 'bands': NIGHT}); nights = 7*(f['weeks'][1]-max(f['weeks'][0], 9)+1)
    if len(c): c = c.set_index('k').reindex([x for x in m.CITIES if not f['cities'] or x in f['cities']]).dropna(); st.plotly_chart(fig.breakeven(c.index.tolist(), (c.orders/(4*nights)).tolist(), 2300/n['cm_before_store'], 2300/ctl['cm_before_store']), config=ui.CFG, key='be')
    st.caption('One experiment group is about half the orders, so compare with break-even only under “All”.' if f['group'] != 'All' else 'Each night store costs ₹2,300 a night, however many orders it gets. City and week filters apply here; the hour band is always night.')
with r: st.subheader('One order in this view'); st.html(ui.bill('Your filters', m.bill(con, **f), fig.INK))
st.subheader('Week by week'); pick = st.segmented_control('Metric', [c[0] for c in ui.CARDS], default='Margin per order', required=True, key='metric', bind='query-params', label_visibility='collapsed', wrap=True); key = dict((a, b) for a, b, _ in ui.CARDS)[pick]
s = pd.concat([m.by(con, 'wk', **{**f, 'bands': b}).assign(series=x) for x, b in (('Night', NIGHT), ('Day', m.BANDS[1:]))])
st.plotly_chart(fig.weekly(s, key, ',.0f' if key in ('orders', 'gmv') else ',.2f', '₹' if key in ('gmv', 'aov', 'cm') else '', '%' if key in ('repeat_rate', 'on_time') else ''), config=ui.CFG, key='wkc')
if key == 'repeat_rate': st.caption('Counted inside each single week, so it is far below the rate for the whole period.')
drill(f)
