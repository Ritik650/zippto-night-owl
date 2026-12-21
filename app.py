"""streamlit run app.py. Pages live in dashboard/pages/, one file each; tests/check.py opens every one of them."""
import streamlit as st
st.set_page_config(page_title='Zippto Night Owl', page_icon='🌙', layout='wide')
st.html('<style>.block-container{padding-top:3.2rem;max-width:1240px} [data-testid="stMetricValue"]{font-size:1.65rem;font-weight:600} h1{font-size:2rem!important;letter-spacing:-.02em} h3{font-size:1.1rem!important}</style>')
PAGES = {'dashboard/pages/overview.py': 'Overview', 'dashboard/pages/what_if.py': 'What if'}   # add Experiment, Data quality and Ask the data here
st.navigation([st.Page(p, title=t, url_path=t.lower().replace(' ', '-'), default=i == 0) for i, (p, t) in enumerate(PAGES.items())], position='top').run()
