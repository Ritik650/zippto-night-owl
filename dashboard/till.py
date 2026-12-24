"""The till: what an average night store still owes, minute by minute, from midnight to 4 AM. till.html draws it, and every number comes from core/metrics.py."""
import json
from pathlib import Path
import streamlit as st
from core import metrics as m
from dashboard import ui

@st.cache_data
def data(_con, arms):
    """Per city: orders per store-night and margin before store cost, today and if everyone pays, plus the share of a night's orders that is in by each 5 minutes."""
    out = []
    for x in m.simulate(arms, 'all'):
        c = x['city']; k = m.kpis(_con, bands=m.BANDS[:1], cities=[c]); mins = _con.execute('select hour(ts)*60+minute(ts) t from orders where is_night and post and city = ?', [c]).df().t
        out.append(dict(name=c, keep=m.KEEP[c] > 0, now=[k['orders']/(m.NIGHTS*m.STORES), k['cm_before_store']], fee=[x['per_store_night'], 2300/x['breakeven']], se=x['se'], cum=[float((mins < t).mean()) for t in range(0, 241, 5)]))
    return dict(cost=2300, nights=m.NIGHTS, move=m.MOVE, stores=list(m.TEN.values()), cities=out)

def show():
    # st.html strips the chart, so this needs st.iframe. An iframe can't use the page's fonts, so they go in with it
    page = Path('dashboard/till.html').read_text(encoding='utf8').replace('/*FONTS*/', ui.fonts()).replace('/*DATA*/null/*END*/', json.dumps(data(ui.con(), ui.arms())))
    st.iframe(page, height='content', alt='What each night store still owes, from midnight to 4 AM')
