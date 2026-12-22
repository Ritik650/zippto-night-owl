import pandas as pd, streamlit as st
from core import metrics as m, figures as fig
from dashboard import ui
arms = ui.arms(); con = ui.con(); g, lo, hi = m.gain(arms); T = lambda **k: m.total(m.simulate(arms, **k))[0]; now, fee_all, plan = T(), T(fee='all'), T(fee='all', open_stores=m.STOP)

st.title('In all eight costings tested, the plan beats today')
st.html(f'<p class="lead wide">Charging everyone the fee and stopping two cities is worth ₹{g/1e5:.2f} lakh every 8 weeks (95% range {lo/1e5:.2f} to {hi/1e5:.2f}). The plan itself lands close to zero, so tougher costing can push it below break-even. But in none of the eight tests below does it come out worse than today.</p>')
l, r = st.columns([1, 1.25], gap='large')
with l: st.subheader('Where the improvement comes from'); st.plotly_chart(fig.bridge(now, fee_all-now, plan-fee_all, plan), config=ui.CFG, key='bridge'); st.caption('The control group already pays ₹25 and was picked at random, so scaling it up shows what happens if everyone does.')
with r: st.subheader('Eight ways to cost it'); st.plotly_chart(fig.stress([(n, *m.stress(con, arms, **k)) for n, k in m.STRESS.items()]), config=ui.CFG, key='stress'); st.caption('Red circles: today. Blue diamonds: the plan. Each row costs both the same way.')

st.subheader('Build your own plan'); l, r = st.columns([1, 2.1], gap='large')
with l:
    fee = st.radio('Night delivery fee', ['Today: half free, half ₹25', '₹25 for everyone', 'Free for everyone'], index=1, key='fee', bind='query-params'); st.markdown('**Stores open at night**'); a, b = st.columns(2)
    opens = {c: (a if i % 2 == 0 else b).number_input(c, 0, 4, 4 if i < 2 else 0, key=c.lower(), bind='query-params') for i, c in enumerate(m.CITIES)}
    kept = st.slider('Orders kept when some of a city’s stores close (assumption)', 50, 100, 85, format='%d%%', key='kept', bind='query-params', disabled=all(v in (0, 4) for v in opens.values()))/100
    cost = st.slider('Store cost per night', 1500, 3000, 2300, 100, format='₹%d', key='cost', bind='query-params'); wo = st.toggle('Write refunds off in full', key='refunds', bind='query-params', help='The brief’s margin formula ignores refunds. This is the harsher view.')
code = {'Today: half free, half ₹25': 'test', '₹25 for everyone': 'all', 'Free for everyone': 'none'}[fee]; s = m.simulate(arms, code, opens, kept, cost, wo); base = m.total(m.simulate(arms, store_cost=cost, refunds_written_off=wo))[0]; t, a1, b1 = m.total(s)
with r:
    a, b, c = st.columns(3); ui.metric(a, '8-week night result', fig.lakh(t), f'95% range {a1/1e5:+.2f} to {b1/1e5:+.2f}'); ui.metric(b, 'Change from today', fig.lakh(t-base), f'Today {fig.lakh(base)}'); ui.metric(c, 'Night orders', f"{sum(x['orders'] for x in s):,.0f}", 'Today 29,343')
    st.plotly_chart(fig.pnl(s), config=ui.CFG, key='pnl')
    st.dataframe(pd.DataFrame([{'City': x['city'], 'Stores': x['stores'], 'Orders per store per night': f"{x['per_store_night']:.1f}" if x['stores'] else 'Closed', 'Needed to break even': f"{x['breakeven']:.1f}" if x['stores'] else '', 'Verdict': '' if not x['stores'] else 'Makes money' if x['pnl'] > 1.96*x['se'] else 'Loses money' if x['pnl'] < -1.96*x['se'] else 'Too close to call'} for x in s]), hide_index=True)

st.subheader('Five plans side by side'); rows = []
for name, k in m.PLANS.items():
    z = m.simulate(arms, store_cost=cost, refunds_written_off=wo, **k); v, a1, b1 = m.total(z); rows.append({'Plan': name, '8-week result': fig.lakh(v), '95% range (₹ lakh)': f'{a1/1e5:+.2f} to {b1/1e5:+.2f}', 'Night orders': f"{sum(x['orders'] for x in z):,.0f}"})
st.dataframe(pd.DataFrame(rows), hide_index=True); st.caption('Uses the store cost and refund settings chosen above. The 85% in the last plan is an assumption to test in a pilot, not a measured number.')

F = ui.load('forecast'); st.subheader('Night orders over the next 4 weeks'); L = F['lines']; st.plotly_chart(fig.forecast(F['actual'], {n: (x['weeks'], x['low'], x['high']) for n, x in L.items()}), config=ui.CFG, key='fc'); e = F['backtest_error_pct']
st.markdown(' '.join(f"**{n}:** {x['total']:,} orders (80% range {x['total_low']:,} to {x['total_high']:,})." for n, x in L.items())+f" The small recent dip is the free-delivery effect wearing off, not demand falling: the paying group is flat. Tested on the last two weeks, this forecast was {e['This model']}% off, against {e['Same as last week']}% for “same as last week” and {e['Straight line']}% for a straight line. Two weeks is a short test.")
