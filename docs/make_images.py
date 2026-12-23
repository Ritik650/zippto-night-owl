"""python docs/make_images.py  -> README banner and screenshots, taken from the running dashboard so they can never go stale. Run it after any visual change."""
import subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, '.')
from core import metrics as m, figures as fig
from dashboard import ui
con = m.connect(); N = ['Night 00-04']; URL = 'http://localhost:8765/'
BANNER = f"""{ui.CSS}<body style="margin:0;background:#EEEFF5"><div style="display:flex;gap:3.2rem;align-items:center;padding:3rem 3.6rem;font-family:'Anek Latin',sans-serif;color:#23233A"><div style="flex:1"><h1 style="font-size:3.1rem!important;margin:0 0 .8rem">Should Zippto keep delivering from midnight to 4 AM?</h1>
<p style="font-size:1.42rem;margin:0;line-height:1.45">Only where stores are busy, and never for free. Fixing nights is worth ₹{m.gain(ui.arms(), m.EIGHT, 1)[0]/1e5:.0f} lakh every 8 weeks.</p></div><div class="bills" style="flex-wrap:nowrap">{ui.bill('A night order', m.bill(con, bands=N), fig.NIGHT)}{ui.bill('A day order', m.bill(con, bands=m.BANDS[1:]), '#8A5A00')}</div></div></body>"""
app = subprocess.Popen([sys.executable, '-m', 'streamlit', 'run', 'app.py', '--server.headless', 'true', '--server.port', '8765', '--browser.gatherUsageStats', 'false'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    time.sleep(7)
    with sync_playwright() as p:
        b = p.chromium.launch(**({'executable_path': sys.argv[1]} if len(sys.argv) > 1 else {})); g = b.new_page(viewport={'width': 1280, 'height': 880}, device_scale_factor=2)
        for page, out in (('', 'overview'), ('what-if', 'what-if'), ('experiment', 'experiment')):
            g.goto(URL+page); g.wait_for_selector('[data-testid="stMetric"]', timeout=60000); g.wait_for_timeout(4000); g.screenshot(path=f'docs/{out}.png')
        g.evaluate("h => { document.body.innerHTML = h }", BANNER); g.set_viewport_size({'width': 1280, 'height': 400}); g.wait_for_timeout(800); g.screenshot(path='docs/banner.png')
        g.set_viewport_size({'width': 1280, 'height': 640}); g.evaluate("document.body.firstElementChild.nextElementSibling.style.minHeight='544px'"); g.wait_for_timeout(400); g.screenshot(path='docs/social.png'); b.close()
finally: app.terminate()
print('saved', *sorted(x.name for x in Path('docs').glob('*.png')))
