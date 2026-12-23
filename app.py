"""streamlit run app.py. Pages live in dashboard/pages/, one file each; tests/check.py opens every one of them."""
from pathlib import Path
import streamlit as st
from dashboard import ui
st.set_page_config(page_title='Zippto Night Owl', page_icon='static/logo.svg', layout='wide')
st.html(ui.CSS); st.logo('static/logo.svg', size='large')
# The Decision page keeps its first address, /what-if, so links to it still work
PAGES = {'overview': 'Overview', 'what_if': 'Decision', 'experiment': 'Experiment', 'data_quality': 'Data quality', 'ask_the_data': 'Ask the data'}
st.navigation([st.Page(f'dashboard/pages/{p}.py', title=t, url_path=p.replace('_', '-'), default=i == 0) for i, (p, t) in enumerate(PAGES.items()) if Path(f'dashboard/pages/{p}.py').exists()], position='top').run()
