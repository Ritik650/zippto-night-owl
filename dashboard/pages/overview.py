import pandas as pd, streamlit as st
from core import metrics as m, figures as fig
from dashboard import ui
con = ui.con()

def drill(f):
    if st.session_state.get('drill_for') != f: st.session_state.drill_for, st.session_state.path = f, []   # a new filter starts the drill-down again
    st.subheader('Drill down: city → store → date → orders'); path = st.session_state.path
    crumbs = st.container(horizontal=True, gap='small')
    for i, name in enumerate(['All cities']+path):
        if crumbs.button(str(name), key=f'crumb{i}', type='tertiary', disabled=i == len(path)): st.session_state.path = path[:i]; st.rerun()
    lv = len(path); g = {**f, 'cities': [path[0]] if lv else f['cities'], 'store': path[1] if lv > 1 else None, 'night': path[2] if lv > 2 else None}
    if lv == 3:
        w, p = m.where(**g); st.dataframe(con.execute(f'select order_id, ts, customer_id, gmv, discount, fee, refund, promised, delivered, round(cm_var-store_alloc,2) margin from orders where {w} order by ts', p).df(), hide_index=True, height=360); return
    d = m.by(con, ['city', 'store_id', 'dt'][lv], **g)
    if lv < 2: d = d.sort_values('cm', ignore_index=True)   # worst margin first
    if lv == 2: d['k'] = pd.to_datetime(d.k).dt.date
    head = ['City', 'Store', 'Date'][lv]; names = {'k': head, 'orders': 'Orders', 'gmv': 'GMV (₹)', 'aov': 'AOV (₹)', 'cm': 'Margin per order (₹)', 'repeat_rate': 'Repeat rate', 'on_time': 'On-time', 'refund_rate': 'Refund rate'}; t = d[list(names)].rename(columns=names)
    N = st.column_config.NumberColumn; e = st.dataframe(t, hide_index=True, on_select='rerun', selection_mode='single-row', key=f'drill{lv}-{len(path)}-{path}', height='auto' if len(t) < 12 else 420,
        column_config={'Orders': N(format='%,.0f'), 'GMV (₹)': N(format='%,.0f'), 'AOV (₹)': N(format='%.2f'), 'Margin per order (₹)': N(format='%.2f'), 'Repeat rate': N(format='%.1f%%'), 'On-time': N(format='%.1f%%'), 'Refund rate': N(format='%.2f%%')})
    a, b = st.columns([4, 1]); a.caption(f'Tick a row to open that {head.lower()}.'); b.download_button('Download CSV', t.to_csv(index=False), 'zippto_view.csv', 'text/csv')
    if e.selection.rows: st.session_state.path = path+[d.k.iloc[e.selection.rows[0]]]; st.rerun()

n = m.kpis(con, bands=['Night 00-04']); plans = list(m.PLANS.values()); today = m.total(m.simulate(ui.arms(), **plans[0]))[0]; v, lo, hi = m.total(m.simulate(ui.arms(), **plans[3]))
st.title(f"Nights lose {fig.inr(-n['cm'], 2)} an order: too few orders, plus free delivery")
st.markdown(f'Charge everyone the ₹25 fee and run nights only in Bengaluru and Mumbai, and 8 weeks go from **{fig.lakh(today)}** to about **{fig.lakh(v)}** (95% CI ₹{lo/1e5:.2f}–{hi/1e5:.2f} lakh).')
f = ui.filters(); k = m.kpis(con, **f)
if not k: st.info('No orders match these filters. Nights only exist from week 9.'); st.stop()
night_only = f['bands'] == ['Night 00-04']; other = m.kpis(con, **{**f, 'bands': m.BANDS[1:] if night_only else ['Night 00-04']})
for c, (name, key, show) in zip(st.columns(6), ui.CARDS):
    c.metric(name, show(k[key]), f"{'Day' if night_only else 'Night'} {show(other[key])}" if other else None, delta_color='off', delta_arrow='off', border=True, help=ui.HELP.get(key))
st.caption('Night store cost (₹2,300 per store per night) is spread over that store-night’s orders, so margins add up under any filter.')
l, r = st.columns(2, gap='large')
with l:
    st.subheader('Orders per store per night, against break-even'); base = {**f, 'bands': ['Night 00-04']}; c = m.by(con, 'city', **base).set_index('k').reindex([x for x in m.CITIES if not f['cities'] or x in f['cities']]).dropna()
    nights = 7*(f['weeks'][1]-max(f['weeks'][0], 9)+1); ctl = m.kpis(con, bands=['Night 00-04'], group='Control')
    st.plotly_chart(fig.breakeven(c.index.tolist(), (c.orders/(4*nights)).tolist(), 2300/n['cm_before_store'], 2300/ctl['cm_before_store']), config=ui.CFG, key='be')
    if f['group'] != 'All': st.caption('One experiment group is about half the orders, so compare bars with break-even only under “All”.')
with r:
    st.subheader('Where the money goes on one order'); w, p = m.where(**f)
    x = con.execute(f'select avg(0.22*(gmv-discount)) goods_margin, avg(fee) fee, avg(rider_cost) rider, avg(packaging) packaging, avg(store_alloc) store from orders where {w}', p).df().iloc[0].to_dict()
    st.plotly_chart(fig.waterfall(x), config=ui.CFG, key='wf')
st.subheader('Week by week'); pick = st.segmented_control('Metric', [c[0] for c in ui.CARDS], default='Margin per order', required=True, key='metric', bind='query-params', label_visibility='collapsed'); key = dict((a, b) for a, b, _ in ui.CARDS)[pick]
s = pd.concat([m.by(con, 'wk', **{**f, 'bands': b}).assign(series=n) for n, b in (('Night', ['Night 00-04']), ('Day', m.BANDS[1:]))])
st.plotly_chart(fig.weekly(s, key, ',.0f' if key in ('orders', 'gmv') else ',.2f', '₹' if key in ('gmv', 'aov', 'cm') else '', '%' if key in ('repeat_rate', 'on_time') else ''), config=ui.CFG, key='wkc')
if key == 'repeat_rate': st.caption('Counted inside each single week, so it is far below the rate for the whole period shown above.')
drill(f)
