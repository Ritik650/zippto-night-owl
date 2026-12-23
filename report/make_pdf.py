"""python report/make_pdf.py  -> report/report.pdf from the numbered section files in report/, in the dashboard's fonts, colours and charts.
<!-- chart:NAME -->, <!-- bills --> and <!-- queries --> are filled in from the same code the dashboard uses. Once: python -m playwright install chromium"""
import base64, html, json, re, sys
from pathlib import Path
import markdown
from plotly.offline import get_plotlyjs
from playwright.sync_api import sync_playwright
sys.path.insert(0, '.'); sys.stdout.reconfigure(encoding='utf-8')
from core import metrics as m, figures as fig
from dashboard import ui
load = lambda n: json.load(open(f'outputs/{n}.json', encoding='utf8')); con = m.connect(); N = ['Night 00-04']; arms, E, F = load('arm_city'), load('experiment'), load('forecast')
k = m.kpis(con, bands=N); ctl = m.kpis(con, bands=N, group='Control'); c = m.by(con, 'city', bands=N).set_index('k').reindex(m.CITIES); T = lambda **a: m.total(m.simulate(arms, **a))[0]; now, fee, plan = T(), T(fee='all'), T(fee='all', stores=m.KEEP, move=m.MOVE)
CHARTS = {'breakeven': lambda: fig.breakeven(m.CITIES, (c.orders/224).tolist(), 2300/k['cm_before_store'], 2300/ctl['cm_before_store']), 'bridge': lambda: fig.bridge(now, fee-now, plan-fee, plan), 'stress': lambda: fig.stress([(n, *m.stress(con, arms, **a)) for n, a in m.STRESS.items()]),
          'fade': lambda: fig.fade(E['weekly_lift_pct'], E['weekly_lift_lo'], E['weekly_lift_hi'], E['breakeven_lift_pct']), 'forecast': lambda: fig.forecast(F['actual'], {n: (x['weeks'], x['low'], x['high']) for n, x in F['lines'].items()})}
HEIGHT = dict(breakeven=203, bridge=200, stress=240, fade=205, forecast=205)
font = lambda fam, f, w, r: f"@font-face{{font-family:'{fam}';font-weight:{w};src:url(data:font/woff2;base64,{base64.b64encode(Path('static', f).read_bytes()).decode()}) format('woff2');unicode-range:{r}}}"
LATIN, EXT = 'U+0000-00FF,U+2000-206F,U+2190-2193,U+2212', 'U+0100-02AF,U+20A0-20CF'
CSS = font('Anek Latin', 'anek-latin.woff2', '100 800', LATIN)+font('Anek Latin', 'anek-latin-ext.woff2', '100 800', EXT)+''.join(font('IBM Plex Mono', f'plex-mono{x}-{w}.woff2', w, r) for w in (400, 600) for x, r in (('', LATIN), ('-ext', EXT)))+re.sub(r'</?style>', '', ui.CSS)+"""
@page{size:A4;margin:15mm 17mm 16mm} html{font-size:10.6pt} body{font:400 11pt/1.4 'Anek Latin',sans-serif;color:#23233A;margin:0} p,li{font-size:11pt;line-height:1.4;margin:0 0 6pt} ul,ol{margin:0 0 6pt;padding-left:15pt} li{margin-bottom:3.5pt}
h1{font-size:21pt!important;line-height:1.1!important;margin:0 0 7pt} h2{font-size:17pt;color:#2E299F!important;margin:0 0 7pt;break-before:page;break-after:avoid} h2.flow{break-before:auto;margin-top:20pt} h3{font-size:12.5pt!important;margin:11pt 0 3pt;padding:0!important;break-after:avoid} b,strong{font-weight:640}
table{border-collapse:collapse;width:100%;font-size:9.2pt;line-height:1.35;margin:4pt 0 9pt;font-variant-numeric:tabular-nums} th,td{border-bottom:.7pt solid #C9CBDC;padding:3.6pt 9pt 3.6pt 0;text-align:left;vertical-align:top} th{color:#5F6178;font-weight:450} table,.chart,.bill,pre{break-inside:avoid}
code{font:400 .86em 'IBM Plex Mono',monospace} pre{font:400 7.2pt/1.4 'IBM Plex Mono',monospace;white-space:pre-wrap;background:#EEEFF5;padding:4pt 7pt;margin:1pt 0 6pt} pre code{font-size:7.2pt} .bills{margin:5pt 0 7pt} .bills .bill{padding:1.2rem 1.05rem 1.1rem;line-height:1.6} .bill{background:#EEEFF5;width:15.5rem} .q{font-weight:640;margin:0 0 1pt;break-after:avoid} a{color:#2E299F}"""
body = markdown.markdown('\n\n'.join(x.read_text(encoding='utf8') for x in sorted(Path('report').glob('[1-9]_*.md'))), extensions=['tables', 'fenced_code'])
body = re.sub(r'<!-- chart:(\w+) -->', lambda x: '<div class="chart">'+CHARTS[x[1]]().update_layout(width=664, height=HEIGHT[x[1]]).to_html(full_html=False, include_plotlyjs=False, config={'staticPlot': True})+'</div>', body)
body = re.sub('<h2>(Bonus analysis|AI judgment)', r'<h2 class="flow">\1', body)      # short sections follow on, long ones start a page
body = body.replace('<!-- bills -->', '<div class="bills">'+ui.bill('A night order', m.bill(con, bands=N), fig.NIGHT)+ui.bill('A day order', m.bill(con, bands=m.BANDS[1:]), '#8A5A00')+'</div>').replace('<!-- queries -->', ''.join(f"<p class='q'>{q['q']}. {html.escape(q['title'])}</p><pre>{html.escape(q['sql'])}</pre>" for q in load('answers')))
page = f'<!doctype html><meta charset="utf-8"><title>Zippto Night Owl report</title><style>{CSS}</style><script>{get_plotlyjs()}</script>{body}'
if __name__ == '__main__':
    with sync_playwright() as p:
        b = p.chromium.launch(**({'executable_path': sys.argv[1]} if len(sys.argv) > 1 else {})); g = b.new_page(); g.set_content(page, wait_until='load'); g.evaluate('document.fonts.ready'); g.wait_for_timeout(2000)
        g.pdf(path='report/report.pdf', prefer_css_page_size=True, print_background=True, display_header_footer=True, header_template='<span></span>', footer_template='<div style="font:8px sans-serif;color:#5F6178;width:100%;padding:0 17mm;display:flex;justify-content:space-between"><span>Zippto Night Owl, Ritik Yadav</span><span class="pageNumber"></span></div>'); b.close()
    from pypdf import PdfReader
    P = [' '.join((x.extract_text() or '').split()) for x in PdfReader('report/report.pdf').pages]
    for i, t in enumerate(P, 1): print(i, t[:80])
    if 'Answers to the 12 questions' not in P[1][:60]: sys.exit('The CFO memo no longer fits on page 1. Cut some words.')
