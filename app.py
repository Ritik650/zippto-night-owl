"""streamlit run app.py. Pages live in dashboard/pages/, one file each; tests/check.py opens every one of them."""
import sys
from pathlib import Path
import streamlit as st

# After a push, the live server gets the new files but can keep the old shared code and saved results in memory. This runs once for each new set of files, and makes it load them again
@st.cache_resource(show_spinner=False)
def reload_shared_code(changed_at):
    for name in [n for n in sys.modules if n.split('.')[0] in ('core', 'dashboard')]: del sys.modules[name]
    st.cache_data.clear()
reload_shared_code(max(f.stat().st_mtime for d in ('core', 'dashboard', 'outputs') for f in Path(d).rglob('*') if f.suffix in ('.py', '.json')))
from dashboard import ui
st.set_page_config(page_title='Zippto Night Owl', page_icon='static/logo.svg', layout='wide')
st.html(ui.CSS); st.logo('static/logo.svg', size='large')
# The Decision page keeps its first address, /what-if, so links to it still work
PAGES = {'overview': 'Overview', 'what_if': 'Decision', 'experiment': 'Experiment', 'data_quality': 'Data quality', 'report': 'Memo and 12 answers', 'ask_the_data': 'Ask the data'}
st.navigation([st.Page(f'dashboard/pages/{p}.py', title=t, url_path=p.replace('_', '-'), default=i == 0) for i, (p, t) in enumerate(PAGES.items()) if Path(f'dashboard/pages/{p}.py').exists()], position='top').run()
