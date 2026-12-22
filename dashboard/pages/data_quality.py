import pandas as pd, streamlit as st
from core import figures as fig
from dashboard import ui
D, S = ui.load('dq'), ui.load('skip_fix'); F = D['funnel']

st.title(f"{F[0]['rows']:,} raw rows became {F[-1]['rows']:,} delivered orders")
st.html('<p class="lead wide">Six issues were fixed, and the data itself proves each fix. A separate rebuild in pandas, without SQL, gives the same answers.</p>')
st.plotly_chart(fig.funnel(F), config=ui.CFG, key='funnel')
st.subheader('The six issues')
st.html('<table class="plan full"><tr><th>Issue</th><th class="n">Raw rows</th><th style="padding-left:1.4rem">Fix</th><th>How we know it’s right</th></tr>'+''.join(f"<tr><td class='nw'><b>{i['issue']}</b></td><td class='n'>{i['rows']:,}</td><td style='padding-left:1.4rem;min-width:9rem'>{i['fix']}</td><td>{i['proof']}</td></tr>" for i in D['issues'])+'</table>')

st.subheader('What if we had skipped a fix?'); names = {'UTC not fixed': 'Leave UTC times as they are', 'exact-row dedup': 'Remove only identical rows', 'tests kept': 'Keep test orders', 'refund by own time': 'Match refunds by time, not order ID', 'cancelled kept': 'Count cancelled orders'}
pick = st.pills('Skip this fix', list(names), default='UTC not fixed', required=True, format_func=names.get, key='skip', bind='query-params', wrap=True); say = lambda v: v.title() if isinstance(v, str) else (f'{v:,.4f}' if 0 < abs(v) < 1 else f'{v:,.0f}' if v == int(v) else f'{v:,.2f}').replace('-', '−')
label = {'Q1 delivered': 'Delivered orders', 'Q3 night share %': 'Night share of orders (%)', 'Q4 AOV night': 'Average order value, night (₹)', 'Q4 AOV day': 'Average order value, day (₹)', 'Q5 on-time night %': 'On-time, night (%)', 'Q5 on-time day %': 'On-time, day (%)', 'Q6 CM night': 'Margin per order, night (₹)', 'Q6 CM day': 'Margin per order, day (₹)', 'Q7 worst city': 'City losing most per order', 'Q8 repeat %': 'Night repeat rate (%)',
         'Q9 refund night %': 'Refund rate, night (%)', 'Q9 refund day %': 'Refund rate, day (%)', 'Q10 duplicates': 'Duplicate rows', 'Q11 UTC rows': 'UTC rows', 'Q12 free': 'Night orders per customer, free', 'Q12 control': 'Night orders per customer, control', 'Q12 lift %': 'Free-delivery lift (%)'}
t = pd.DataFrame([{'Answer': label[k], 'Correct': say(v), 'With this fix skipped': say(S[pick][k]), 'Changed': 'Wrong' if say(v) != say(S[pick][k]) else ''} for k, v in S['correct'].items()]); bad = (t.Changed == 'Wrong').sum()
st.markdown(f'Skipping this fix makes **{bad} of {len(t)}** numbers wrong.'); st.dataframe(t.style.apply(lambda r: ['color:#C22338;font-weight:600' if r.Changed and c != 'Correct' else '' for c in r.index], axis=1), hide_index=True, height='content')

st.subheader('Checked and found clean'); st.markdown('\n'.join(f"- {c['check']}: **{c['rows'] or 'none'}**." for c in D['clean']))
