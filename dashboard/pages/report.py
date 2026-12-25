"""The written half of the brief, on the live link: the CFO memo, the 12 answers with their queries, and AI judgment. The text comes from the report's own files, so the page and the PDF can't differ."""
import streamlit as st
from pathlib import Path
from dashboard import ui
REPO = 'https://github.com/Ritik650/zippto-night-owl'; read = lambda n: Path(f'report/{n}.md').read_text(encoding='utf8')

with st.container(width=860):
    st.markdown(f'**On this page:** [CFO memo](#memo) · [The 12 answers and their queries](#answers) · [AI judgment](#ai)<br>**Elsewhere:** [Full report, PDF]({REPO}/blob/main/report/report.pdf) · [Code]({REPO}) · [AI log]({REPO}/blob/main/docs/AI_LOG.md)', unsafe_allow_html=True)
    st.subheader('CFO memo', anchor='memo'); st.markdown(read('1_cfo_memo'), unsafe_allow_html=True)
    head, table = read('2_answers').split('\n\n', 1); st.header(head.strip('# '), anchor='answers'); st.markdown(table.replace('(at the end of this report)', '(below)'))
    st.subheader('The query behind each answer'); st.caption('They run on the cleaned tables. The cleaning steps are in sql/night_owl.sql.')
    for a in ui.load('answers'):
        with st.expander(f"{a['q']}. {a['title']}"): st.code(a['sql'], language='sql', wrap_lines=True)
    head, text = read('7_ai_judgment').split('\n\n', 1); st.header(head.strip('# '), anchor='ai'); st.markdown(text)
