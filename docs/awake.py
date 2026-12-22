"""Open the live dashboard like a visitor. Wake it if it is asleep. Fail if it doesn't load, so GitHub emails you."""
import os, sys, time
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(**({'executable_path': os.environ['CHROME']} if 'CHROME' in os.environ else {})); g = b.new_page(); g.goto(os.environ['DASHBOARD_URL'], timeout=90_000)
    # up to 5 minutes, because a cold start reinstalls packages
    for _ in range(int(os.environ.get('TRIES', 60))):
        wake = g.get_by_role('button', name='get this app back up')
        if wake.count(): print('asleep, waking it'); wake.first.click()
        # look for the KPI cards, because the empty frame also shows while an app hangs
        elif any(f.locator('[data-testid="stMetric"]').count() for f in g.frames): time.sleep(5); print('awake'); sys.exit()
        time.sleep(5)
sys.exit('The dashboard did not load. Open it and read its logs.')
