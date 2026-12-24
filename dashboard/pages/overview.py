import pandas as pd, streamlit as st
from core import metrics as m, figures as fig
from dashboard import till, ui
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

till.show()

st.subheader('Explore the numbers'); f = ui.filters(); k = m.kpis(con, **f)
if not k: st.info('No orders match these filters. Nights only exist from week 9.'); st.stop()
night_only = f['bands'] == NIGHT; other = m.kpis(con, **{**f, 'bands': m.BANDS[1:] if night_only else NIGHT})
for c, (name, key, show) in zip(st.columns(6), ui.CARDS): ui.metric(c, name, show(k[key]), f"{'Day' if night_only else 'Night'} {show(other[key])}" if other else None, help=ui.HELP.get(key))
if f['group'] != 'All': st.caption('These orders share each store’s cost with the other group, so their margin looks better than it would alone. To see what happens if everyone pays the fee, use the Decision page.')
l, r = st.columns([1, 1.12], gap='medium')
with l:
    st.subheader('Margin per order, by hour band and city'); d = pd.concat([m.by(con, 'city', **{**f, 'bands': [b]}).assign(band=b) for b in m.BANDS]).pivot(index='band', columns='k', values='cm')
    st.plotly_chart(fig.heat(d.reindex(index=[b for b in m.BANDS if b in d.index], columns=[c for c in m.CITIES if c in d.columns])), config=ui.CFG, key='heat')
    st.caption('The city, week and group filters apply here. The hour band filter doesn’t.')
with r:
    st.subheader('Where the money goes'); st.html('<div class="bills pair">'+ui.bill('A night order', m.bill(con, **{**f, 'bands': NIGHT}), fig.NIGHT)+ui.bill('A day order', m.bill(con, **{**f, 'bands': m.BANDS[1:]}), '#8A5A00')+'</div>')
st.subheader('Week by week'); pick = st.segmented_control('Metric', [c[0] for c in ui.CARDS], default='Margin per order', required=True, key='metric', bind='query-params', label_visibility='collapsed', wrap=True); key = dict((a, b) for a, b, _ in ui.CARDS)[pick]
s = pd.concat([m.by(con, 'wk', **{**f, 'bands': b}).assign(series=x) for x, b in (('Night', NIGHT), ('Day', m.BANDS[1:]))])
st.plotly_chart(fig.weekly(s, key, ',.0f' if key in ('orders', 'gmv') else ',.2f', '₹' if key in ('gmv', 'aov', 'cm') else '', '%' if key in ('repeat_rate', 'on_time') else ''), config=ui.CFG, key='wkc')
if key == 'repeat_rate': st.caption('Counted inside each single week, so it is far below the rate for the whole period.')
drill(f)
