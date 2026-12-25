import pandas as pd, plotly.graph_objects as go, streamlit as st, duckdb
from core import ask, figures as fig
from dashboard import ui

@st.cache_resource
def reader():
    """Its own connection with file and network access switched off for good."""
    c = duckdb.connect(); c.execute("create table orders as select * from 'data/orders.parquet'"); c.execute('set enable_external_access=false; set lock_configuration=true'); return c
try: key, model = st.secrets['LLM_API_KEY'], st.secrets['LLM_MODEL']
except Exception: key = model = None

st.title('Ask the data')
st.html('<p class="lead wide">Ask in plain words. Every answer shows its SQL and says how far to trust it.</p>')
TRY = ['Which store loses the most per night order?', 'Night margin by week', 'On-time rate by hour', 'Did free delivery work?', 'Repeat rate at night by city', 'Refund rate, day vs night']
# Inside a container the box sits here instead of pinned to the bottom, so the page doesn't scroll past the title
typed = st.container().chat_input('For example: average order value at night in Mumbai', max_chars=500)
pick = st.pills('Or try one', TRY, key='try', wrap=True)
log = st.session_state.setdefault('chat', []); q = typed or (pick if pick != st.session_state.get('last_pick') else None); st.session_state.last_pick = pick
if q: used = sum(x['label'].startswith('Written by AI') for _, x in log); log.append((q, ask.answer(q, reader().cursor(), ui.load('answers'), key if used < 10 else None, model)))
if not log: log.append((TRY[0], ask.answer(TRY[0], reader().cursor(), ui.load('answers'))))
for i, (q, a) in enumerate(reversed(log[-8:])):
    st.subheader(q); st.markdown(a['text'])
    if a.get('chart') and len(a['chart'][0]) > 1:
        x, y, n = a['chart']; f = fig.base(go.Figure(go.Bar(x=x, y=y, marker_color=fig.NIGHT, hovertemplate='%{x}: %{y:,.2f}<extra></extra>')), 240); f.update_xaxes(type='category', tickfont=dict(color=fig.INK)); f.update_yaxes(title=n, zeroline=True); st.plotly_chart(f, config=ui.CFG, key=f'c{len(log)-i}')
    elif a['rows']: st.dataframe(pd.DataFrame(a['rows']), hide_index=True)
    st.caption(a['label'])
    if a['sql']:
        with st.expander('Show the SQL'): st.code(a['sql'], language='sql')

s = ui.load('chat_score'); asked, right, declined, wrong = (sum(g[k] for g in s['groups']) for k in ('asked', 'right', 'declined', 'wrong')); st.subheader(f"How often is it right? {right} of {asked}, with {wrong or 'no'} wrong number{'' if wrong == 1 else 's'}")
st.dataframe(pd.DataFrame([{'Test': g['group'], 'Asked': g['asked'], 'Right': g['right'], 'Declined': g['declined'], 'Wrong number': g['wrong']} for g in s['groups']]), hide_index=True, width='content')
st.caption(f'Declined means the data could answer it, but the chat said it couldn’t. It did that {declined} times. The version before this one gave a wrong number for 51 of the 100 ordinary questions, because it skipped words it didn’t know. Now it gives a number only when it has used every word that could change it. Every answer comes from fixed rules and SQL, not from AI.')
if s['misses']: st.markdown('**Where it gave a wrong number**'); st.dataframe(pd.DataFrame(s['misses']).rename(columns={'question': 'Question', 'expected': 'Expected', 'got': 'What it said'}), hide_index=True)
