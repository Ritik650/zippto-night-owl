"""Shared by every page: data connection, filter row, KPI card definitions."""
import json, streamlit as st
from core import metrics as m, figures as fig
CFG = {'displayModeBar': False}
@st.cache_resource
def _db(): return m.connect()
def con(): return _db().cursor()          # one cursor per run keeps sessions apart
@st.cache_data
def arms(): return json.load(open('outputs/arm_city.json'))

def filters():
    """One filter row, bound to the URL: any view can be linked to from the memo."""
    a, d = st.columns([1.6, 1], gap='large'); b, c = st.columns([1.6, 1], gap='large')
    city = a.pills('City', m.CITIES, selection_mode='multi', key='city', bind='query-params', wrap=True)
    band = b.pills('Hour band (IST)', m.BANDS, selection_mode='multi', default=['Night 00-04'], key='band', bind='query-params', wrap=True)
    wk = c.select_slider('Weeks (night launch = week 9)', list(range(1, 17)), value=(9, 16), key='weeks', bind='query-params')
    grp = d.segmented_control('Experiment group', list(m.GROUPS), default='All', required=True, key='group', bind='query-params', wrap=True)
    return dict(cities=city, bands=band, weeks=wk, group=grp)

CARDS = [('Orders', 'orders', lambda v: f'{v:,.0f}'), ('GMV', 'gmv', lambda v: f'₹{v/1e7:.2f} cr'), ('AOV', 'aov', lambda v: fig.inr(v, 2)), ('Margin per order', 'cm', lambda v: fig.inr(v, 2)),
         ('Repeat rate', 'repeat_rate', lambda v: f'{v:.1f}%'), ('On-time', 'on_time', lambda v: f'{v:.1f}%')]
HELP = {'cm': '22% of (GMV − discount) + delivery fee − rider − ₹7 packaging − night store cost', 'repeat_rate': 'Customers with 2 or more orders inside the current filters. Shorter date ranges always give lower rates.',
        'on_time': 'Delivered within the promised minutes. Night promises 15 minutes and day promises 10, so the two are not like for like.', 'aov': 'GMV per delivered order, before discounts and refunds.'}
