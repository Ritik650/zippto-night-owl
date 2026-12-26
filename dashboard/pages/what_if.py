import pandas as pd, streamlit as st
from core import metrics as m, figures as fig
from dashboard import ui
arms = ui.arms(); con = ui.con(); S = ui.load('store_tests'); T = lambda stores, move: m.total(m.simulate(arms, 'all', stores, move)); L = lambda *v: ' to '.join(f'{x/1e5:+.2f}' for x in v).replace('-', '−')
now = m.total(m.simulate(arms))[0]; none, worst = T(m.KEEP, 0), T(m.TRY, 0)[0]/2; ten0, beats = m.move_needed(arms, m.TEN), m.move_needed(arms, m.TRY)
# Both results are straight lines in the share that moves, so the smallest lead sits at one of the two ends
lead = min(b-a for k in m.STRESS.values() for x in (0, 1) for a, b in [m.stress(con, arms, move=x, **k)])

st.title('Charge everyone ₹25, keep 6 night stores, and try 4 more for four weeks')
st.html(f'<p class="lead wide">The 6 stores make <span class="nw">{fig.lakh(T(m.KEEP, m.MOVE)[0])}</span> in 8 weeks if 80% of a closed store’s orders move to the next one, and <span class="nw">{fig.lakh(none[0])}</span> if none do. Today nights make <span class="nw">{fig.lakh(now)}</span>. The trial is the risk: if no orders move, it costs ₹{-worst/1e5:.2f} lakh and the first 8 weeks end at <span class="nw">{fig.lakh(none[0]+worst)}.</span></p>')

st.subheader('How many orders have to move?'); l, r = st.columns([2.3, 1], gap='large')
with l:
    move = st.slider('Orders that move when a store closes', 0, 100, 80, 5, format='%d%%', key='move', bind='query-params', help='Nobody knows this number yet, because no store has closed. The trial measures it. It drives every result on this page.')/100
    ends = lambda p: (T(p, 0)[0], T(p, 1)[0]); band = list(zip(*(T(m.KEEP, i/10)[1:] for i in range(11))))
    st.plotly_chart(fig.moves({'6 stores': ends(m.KEEP), '10 stores': ends(m.TEN), '8 stores': ends(m.EIGHT)}, band, 100*move, [(100*ten0, 0, f'10 stores break<br>even at {100*ten0:.0f}%'), (100*beats, T(m.KEEP, beats)[0], f'10 beat 6<br>from {100*beats:.0f}%')]), config=ui.CFG, key='moves')
    st.caption('Everyone pays ₹25 on every line. 6 stores: three each in Bengaluru and Mumbai. 10 stores: those plus the four on trial. 8 stores: all of Bengaluru and Mumbai, so nothing has to move. The shaded band is the 95% range for 6 stores.')
six, g = T(m.KEEP, move), m.gain(arms, m.KEEP, move); trial = T(m.TRY, move)[0]/2
with r:
    ui.metric(st, '6 stores, 8 weeks', fig.lakh(six[0]), f'95% range {L(*six[1:])}'); ui.metric(st, 'Better than today by', fig.lakh(g[0]), f'95% range {L(*g[1:])}')
    ui.metric(st, 'First 8 weeks, trial included', fig.lakh(six[0]+trial), f'The 4-week trial: {fig.lakh(trial)}')

st.subheader(f'City by city, if {move:.0%} of orders move'); rows = m.simulate(arms, 'all', m.TEN, move)
st.dataframe(pd.DataFrame([{'City': x['city'], 'Stores': f"{'Keep' if m.KEEP[x['city']] else 'Try'} {x['stores']} of 4", '8-week result': fig.lakh(x['pnl']), '95% range (₹ lakh)': L(x['pnl']-1.96*x['se'], x['pnl']+1.96*x['se']), 'Orders per store a night': f"{x['per_store_night']:.1f}", 'Needed to break even': f"{x['breakeven']:.1f}"} for x in rows]), hide_index=True)
st.caption('The other six stores close at night. The data can’t say which ones: stores in the same city differ no more than chance would make them. Choose by rent, staff and rider access.')

l, r = st.columns([1.35, 1], gap='large')
with l:
    st.subheader('Eight ways to cost it'); st.plotly_chart(fig.stress([(n, *m.stress(con, arms, move=move, **k)) for n, k in m.STRESS.items()]), config=ui.CFG, key='stress')
    st.caption(f'Red circles: today. Blue diamonds: the 6 stores, if {move:.0%} of orders move. Harsher costing can put them below zero. But whatever share moves, they stay at least ₹{int(lead/1e4)/10:.1f} lakh ahead of today in all eight.')
with r:
    st.subheader('Why orders should move'); a, b = S['loyalty_night'], S['load_by_hour']
    ui.say([('Customers don’t belong to a store.', f"Their next night order comes from the same store {a['next_order_same_store_pct']:.1f}% of the time. With four stores, chance alone gives {a['by_chance_pct']:.1f}%."),
            ('Distance leaves no trace.', 'If some stores were nearer to a customer, deliveries from the same store would take more similar times. They don’t. The test does notice a planted gap of half a minute.'),
            ('Busy stores aren’t slower.', f"In the quietest fifth of store-hours, {b[0]['on_time_pct']:.1f}% of orders arrived on time. In the busiest fifth, {b[-1]['on_time_pct']:.1f}% did."),
            ('But no store has closed yet.', 'These tests support the plan. They don’t prove it, so four stores go on trial first.')])

need = {x['city']: x['breakeven'] for x in rows}; st.subheader('The 4-week trial')
fee_only = m.total(m.simulate(arms, 'all'))[0]
ui.say([('Before any store closes:', f"check that its ₹2,300 a night really stops. If {move:.0%} of orders move, the 6 stores need {m.must_stop(arms, move=move):.0%} of that cost to stop to break even, and {m.must_stop(arms, move=move, against=fee_only):.0%} to beat keeping all 16 open at ₹25."),
        ('What:', 'two stores in Gurugram and two in Hyderabad stay open at night. Everyone pays ₹25.'),
        ('Keep them if', f"they average about 37 paid orders per store a night: {need['Gurugram']:.1f} in Gurugram and {need['Hyderabad']:.1f} in Hyderabad. That needs about {beats:.0%} of orders to move. Four weeks shows the average to within about 1.6 orders."),
        ('Close them if', 'they fall short. If a city is too close to call, run four more weeks, once.'), ('Cost at worst:', f'₹{-worst/1e5:.2f} lakh, if no orders move.')])

F = ui.load('forecast'); st.subheader('The next 4 weeks'); W = F['lines']; e = F['backtest_error_pct']; st.plotly_chart(fig.forecast(F['actual'], {n: (x['weeks'], x['low'], x['high']) for n, x in W.items()}), config=ui.CFG, key='fc')
st.dataframe(pd.DataFrame([{'If': n, '4-week result': fig.lakh(x['result_lakh']*1e5), '80% range (₹ lakh)': L(x['result_low']*1e5, x['result_high']*1e5), 'Night orders': f"{x['total']:,}", '80% range (orders)': f"{x['total_low']:,} to {x['total_high']:,}"} for n, x in W.items()]), hide_index=True)
st.caption(f"The last 4 weeks made {fig.lakh(F['last_4_weeks_lakh']*1e5)}. The 6 stores assume 80% of orders move and leave the trial out. The ranges cover how many orders come in, not how many move. The recent dip is the free-delivery effect wearing off: the paying group is flat. Tested on the last two weeks, this forecast was {e['This model']}% off, against {e['Same as last week']}% for “same as last week” and {e['Straight line']}% for a straight line. Two weeks is a short test.")

st.subheader('Build your own plan'); l, r = st.columns([1, 2.1], gap='large')
with l:
    fee = st.radio('Night delivery fee', ['Today: half free, half ₹25', '₹25 for everyone', 'Free for everyone'], index=1, key='fee', bind='query-params'); st.markdown('**Stores open at night**'); a, b = st.columns(2)
    opens = {c: (a if i % 2 == 0 else b).number_input(c, 0, 4, m.KEEP[c], key=c.lower(), bind='query-params') for i, c in enumerate(m.CITIES)}
    cost = st.slider('Store cost per night', 1500, 3000, 2300, 100, format='₹%d', key='cost', bind='query-params'); wo = st.toggle('Write refunds off in full', key='refunds', bind='query-params', help='The brief’s margin formula ignores refunds. This is the harsher view.')
    st.caption(f'Uses the {move:.0%} chosen at the top of the page.')
code = {'Today: half free, half ₹25': 'test', '₹25 for everyone': 'all', 'Free for everyone': 'none'}[fee]; s = m.simulate(arms, code, opens, move, cost, wo); base = m.total(m.simulate(arms, store_cost=cost, refunds_written_off=wo))[0]; t, a1, b1 = m.total(s)
with r:
    a, b, c = st.columns(3); ui.metric(a, '8-week night result', fig.lakh(t), f'95% range {L(a1, b1)}'); ui.metric(b, 'Change from today', fig.lakh(t-base), f'Today {fig.lakh(base)}'); ui.metric(c, 'Night orders', f"{sum(x['orders'] for x in s):,.0f}", 'Today 29,343')
    st.plotly_chart(fig.pnl(s), config=ui.CFG, key='pnl')
