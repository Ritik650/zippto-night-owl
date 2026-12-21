"""python report/make_pdf.py  -> report/report.pdf from report/report.md. A line <!-- chart:NAME --> becomes that chart, drawn by core/figures.py.
Once: pip install playwright && playwright install chromium"""
import json, re, sys
from pathlib import Path
import markdown
from plotly.offline import get_plotlyjs
from playwright.sync_api import sync_playwright
sys.path.insert(0, '.'); sys.stdout.reconfigure(encoding='utf-8')
from core import figures as fig, metrics as m
con = m.connect(); N = ['Night 00-04']; k = m.kpis(con, bands=N); c = m.by(con, 'city', bands=N).set_index('k').reindex(m.CITIES); arms = json.load(open('outputs/arm_city.json'))
CHARTS = {'breakeven': lambda: fig.breakeven(m.CITIES, (c.orders/224).tolist(), 2300/k['cm_before_store'], 2300/m.kpis(con, bands=N, group='Control')['cm_before_store']),
          'plan': lambda: fig.pnl(m.simulate(arms, 'all', {'Gurugram': 0, 'Hyderabad': 0}))}   # add one entry per chart
CSS = """@page{size:A4;margin:16mm 17mm} body{font:10.5pt/1.45 Inter,'Segoe UI',Arial,sans-serif;color:#191919} h1{font-size:19pt;margin:0 0 6pt} h2{font-size:14pt;margin:0 0 6pt;break-before:page} h2:first-of-type{break-before:auto} h3{font-size:11.5pt;margin:12pt 0 3pt}
p,ul,ol{margin:0 0 7pt} table{border-collapse:collapse;width:100%;font-size:9pt;margin:4pt 0 9pt} th,td{border-bottom:1px solid #e3e7ed;padding:3.5pt 6pt;text-align:left;vertical-align:top} th{background:#f5f7fa} tr,.chart{break-inside:avoid} code,pre{font:8.5pt Consolas,monospace;background:#f5f7fa} pre{padding:6pt;white-space:pre-wrap} a{color:#1b64be}"""
s = Path('report/report.md').read_text(encoding='utf8'); body = markdown.markdown(s, extensions=['tables', 'fenced_code'])
body = re.sub(r'<!-- chart:(\w+) -->', lambda x: '<div class="chart">'+CHARTS[x[1]]().update_layout(width=640).to_html(full_html=False, include_plotlyjs=False, config={'staticPlot': True})+'</div>', body)
html = f'<!doctype html><meta charset="utf-8"><style>{CSS}</style><script>{get_plotlyjs()}</script>{body}'
with sync_playwright() as p:
    b = p.chromium.launch(**({'executable_path': sys.argv[1]} if len(sys.argv) > 1 else {})); pg = b.new_page(); pg.set_content(html, wait_until='load'); pg.wait_for_timeout(1500)
    pg.pdf(path='report/report.pdf', prefer_css_page_size=True, print_background=True, display_header_footer=True, header_template='<span></span>', footer_template='<div style="font-size:8px;color:#666;width:100%;text-align:center"><span class="pageNumber"></span> / <span class="totalPages"></span></div>'); b.close()
from pypdf import PdfReader
for i, g in enumerate(PdfReader('report/report.pdf').pages, 1): print(i, ' '.join((g.extract_text() or '').split())[:90])
