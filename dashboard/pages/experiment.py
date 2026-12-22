import pandas as pd, streamlit as st
from core import figures as fig
from dashboard import ui
E, S = ui.load('experiment'), ui.load('store_tests'); L, C, M, A = E['night_orders_lift_pct'], E['conversion_pct'], E['night_margin_per_user'], E['night_aov']

st.title(f"Free delivery lifted night orders {L[0]:.1f}%. It needed {E['breakeven_lift_pct']:.0f}%.")
st.html(f'<p class="lead wide">Half of 42,000 customers were picked at random to get free night delivery. They ordered more, but less so as the weeks went by. No measurable number of new people tried nights, and every free order gave up ₹25.</p>')
for c, x in zip(st.columns(4), [('Night orders per customer', f'{L[0]:+.1f}%', f'95% range {L[1]:.1f} to {L[2]:.1f}'), ('Customers who tried nights', f'{C[2]:+.2f} points', 'Not significant (p = 0.38)'), ('Average order value', f'+{fig.inr(A[2], 2)}', 'Not significant (p = 0.71)'), ('Night margin per customer', fig.inr(M[2], 2), f'95% range {M[3]:.2f} to {M[4]:.2f}'.replace('-', '−'))]): ui.metric(c, *x)
st.subheader('The lift shrank by two thirds'); st.plotly_chart(fig.fade(E['weekly_lift_pct'], E['weekly_lift_lo'], E['weekly_lift_hi'], E['breakeven_lift_pct']), config=ui.CFG, key='fade')
st.caption('Shaded area: 95% range. The best single week still fell well short of the dotted line. One week alone is too noisy to judge, so these add several together:')
for c, (name, k) in zip(st.columns(3), {'Weeks 1 to 4': 'weeks 1-4', 'Weeks 5 to 8': 'weeks 5-8', 'Weeks 7 and 8': 'weeks 7-8'}.items()): x = S['lift'][k]; ui.metric(c, name, f"{x['lift_pct']:+.1f}%", f"95% range {x['low']:.1f} to {x['high']:.1f}".replace('-', '−'))
l, r = st.columns([1.25, 1], gap='large')
with l:
    st.subheader('What free delivery changed'); f = lambda k: E[k]; st.plotly_chart(fig.forest([('Customers who tried nights', *f('conversion_change_pct'), 'no clear change'), ('Night orders', *L, 'more orders'), ('Day orders', *f('day_orders_change_pct'), 'no clear change'), ('Night margin before store cost', *f('night_margin_change_pct'), 'less money')]), config=ui.CFG, key='forest')
    st.caption('Bars show the 95% range. Per assigned customer, including those who never ordered at night. Average order value compares only people who ordered, so it is not a clean randomised comparison and is left out here.')
with r:
    st.subheader('Were the two groups alike?'); b = E['balance_smd']
    st.html(f"""<table class="plan"><tr><td>Customers in each group</td><td><b>{E['users_free']:,}</b> free, <b>{E['users_control']:,}</b> control</td></tr><tr><td>Is that a fair 50/50 split?</td><td>Yes (p = 0.34)</td></tr><tr><td>Orders before launch</td><td>{b['pre']:+.3f}</td></tr><tr><td>Days since sign-up</td><td>{b['tenure']:+.3f}</td></tr><tr><td>Had no earlier orders</td><td>{b['no_pre']:+.3f}</td></tr></table>""".replace('-0.', '−0.'))
    a = E['adjusted_night_orders_effect']; st.caption(f"The last three are standardised gaps between the groups. Below 0.1 is usually treated as small. Adjusting for them, and for city, moves the effect from {E['night_orders_per_user'][2]:.4f} to {a[0]:.4f} orders per customer.")

st.subheader('Could this result be wrong?')
ui.say([('The size could be.', f"{L[0]:.1f}% is an average over 8 weeks. The lift was {S['lift']['weeks 1-4']['lift_pct']:.1f}% in the first four and {S['lift']['weeks 5-8']['lift_pct']:.1f}% in the last four, so the average overstates what free delivery would do from here."),
        ('The groups differ slightly.', 'Free-delivery customers signed up about 3 days later on average, and fewer had no earlier orders. Adjusting for both changes almost nothing.'),
        ('Both groups share riders and stores.', 'Extra free orders could slow deliveries for everyone. On-time rates match (80.4% and 80.3%), but a slowdown that hit both groups equally would not show up here.'),
        ('The decision is safer than the number.', f"Free delivery needed {E['breakeven_lift_pct']:.0f}% more orders. Even the top of the range is {L[2]:.1f}%.")])

st.subheader('Do night customers come back?'); D = E['day_orders_before_after']; d = E['day_order_change_night_vs_others']; W, R = E['weekly_retention_pct'], S['weekly_return']['by_chance_pct']; l, r = st.columns(2, gap='large')
l.markdown(f"**At night, yes, but no more than chance.** Of the customers who ordered at night in launch week, {min(W):.0f}% to {max(W):.0f}% ordered at night again in each of the next 7 weeks. If the same orders had fallen in random weeks, {min(R):.0f}% to {max(R):.0f}% would have. So this isn’t proof of a habit.")
r.markdown(f"**Nights didn’t change their day orders.** Night customers placed {D['night customers'][0]} day orders before launch and {D['night customers'][1]} after. Everyone else went from {D['everyone else'][0]:.2f} to {D['everyone else'][1]}. The gap ({d[0]:+.2f}, 95% range {d[1]:.2f} to {d[2]:+.2f}) is not significant.".replace('-', '−'))
