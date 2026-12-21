import pandas as pd, streamlit as st
from core import metrics as m, figures as fig
from dashboard import ui

st.title('What would make nights pay?'); st.markdown('Orders and margins come from the experiment: the control group already pays ₹25, so scaling it up shows a world where everyone does.')
l, r = st.columns([1, 2.1], gap='large')
with l:
    fee = st.radio('Night delivery fee', ['Today: half free, half ₹25', '₹25 for everyone', 'Free for everyone'], index=1, key='fee', bind='query-params'); st.markdown('**Stores open at night**'); a, b = st.columns(2)
    opens = {c: (a if i % 2 == 0 else b).number_input(c, 0, 4, 4 if i < 2 else 0, key=c.lower(), bind='query-params') for i, c in enumerate(m.CITIES)}
    kept = st.slider('Orders kept when some of a city’s stores close (assumption)', 50, 100, 85, format='%d%%', key='kept', bind='query-params', disabled=all(v in (0, 4) for v in opens.values()))/100
    cost = st.slider('Store cost per night', 1500, 3000, 2300, 100, format='₹%d', key='cost', bind='query-params'); wo = st.toggle('Write refunds off in full', key='refunds', bind='query-params', help='The brief’s margin formula ignores refunds. This is the harsher view.')
code = {'Today: half free, half ₹25': 'test', '₹25 for everyone': 'all', 'Free for everyone': 'none'}[fee]; s = m.simulate(ui.arms(), code, opens, kept, cost, wo); now = m.total(m.simulate(ui.arms(), store_cost=cost, refunds_written_off=wo))[0]; t, lo, hi = m.total(s)
with r:
    a, b, c = st.columns(3); a.metric('8-week night result', fig.lakh(t), f'95% CI {lo/1e5:+.2f} to {hi/1e5:+.2f}', delta_color='off', delta_arrow='off', border=True)
    b.metric('Change from today', fig.lakh(t-now), f'Today {fig.lakh(now)}', delta_color='off', delta_arrow='off', border=True); c.metric('Night orders', f"{sum(x['orders'] for x in s):,.0f}", 'Today 29,343', delta_color='off', delta_arrow='off', border=True)
    st.plotly_chart(fig.pnl(s), config=ui.CFG, key='pnl')
    st.dataframe(pd.DataFrame([{'City': x['city'], 'Stores': x['stores'], 'Orders per store per night': f"{x['per_store_night']:.1f}" if x['stores'] else 'Closed', 'Needed to break even': f"{x['breakeven']:.1f}" if x['stores'] else '', 'Verdict': '' if not x['stores'] else 'Makes money' if x['pnl'] > 1.96*x['se'] else 'Loses money' if x['pnl'] < -1.96*x['se'] else 'Too close to call'} for x in s]), hide_index=True)
st.subheader('Five plans side by side'); rows = []
for name, k in m.PLANS.items():
    z = m.simulate(ui.arms(), store_cost=cost, refunds_written_off=wo, **k); v, lo, hi = m.total(z); rows.append({'Plan': name, '8-week result': fig.lakh(v), '95% CI (₹ lakh)': f'{lo/1e5:+.2f} to {hi/1e5:+.2f}', 'Night orders': f"{sum(x['orders'] for x in z):,.0f}"})
st.dataframe(pd.DataFrame(rows), hide_index=True); st.caption('Uses the store cost and refund settings chosen here. The 85% in the last plan is an assumption to be tested in a pilot, not a measured number.')
