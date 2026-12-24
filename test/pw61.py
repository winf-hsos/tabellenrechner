# Startseite und Knöpfe am Spieltag
import os, json
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
D = "file://" + HERE + "/index.html"
SHOT = os.environ.get("SHOT", "")
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
def state(pg):
    pg.wait_for_timeout(1800)
    return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
SIM_REST = """async () => { const w = () => new Promise(r => setTimeout(r, 0));
  for (const d of [...document.querySelectorAll('.lr-dot')]) { d.click(); await w();
    if (![...document.querySelectorAll('.lr-game input')].some(i => i.value === '')) continue;
    [...document.querySelectorAll('button')].find(b => b.textContent.trim() === 'Spieltag simulieren').click(); await w(); } }"""

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1200, "height": 850}).new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D); pg.wait_for_selector("#start-page")
    ok(pg.locator(".lr-start-btn").count() == 8, "Startseite beim Öffnen: 3 Liveticker, 3 Tabellen, Mein Verein, Karriere")
    if SHOT: pg.screenshot(path=SHOT + "/start.png")
    pg.locator("#start-ticker-bl2").click(); pg.wait_for_selector("#ticker")
    ok("2. Bundesliga · 1. Spieltag" in pg.locator("#ticker h2").inner_text(), "Liveticker der 2. Bundesliga direkt")
    pg.locator("#ticker-close").click()
    pg.locator("#tab-start").click(); pg.locator("#start-table-bl3").click()
    ok(pg.locator(".lr-tbl tbody tr").count() == 20, "Tabelle 3. Liga")
    pg.locator("#tab-start").click(); pg.locator("#start-home").click(); pg.wait_for_selector("#home-tab")
    ok(True, "Mein Verein")
    pg.locator("#tab-start").click(); pg.locator("#start-table-bl1").click()
    body = pg.locator("body").inner_text()
    ok(all(x in body for x in ("Spieltag simulieren", "Liveticker", "Ticker simulieren", "Alle Torschützen auslosen", "Leeren")), "die gewünschten Knöpfe sind da")
    ok(all(x not in body for x in ("Spieltagsbericht", "5 Spieltage", "Rest der Saison", "EA FC 27")), "die anderen Knöpfe sind weg")
    for i in range(5):
        pg.locator(".lr-dot").nth(i).click(); pg.get_by_role("button", name="Spieltag simulieren").click(); pg.wait_for_timeout(100)
    pg.locator("#tab-start").click(); pg.locator("#start-ticker-bl1").click(); pg.wait_for_selector("#ticker")
    ok("6. Spieltag" in pg.locator("#ticker h2").inner_text(), "Liveticker öffnet den nächsten offenen Spieltag")
    pg.locator("#ticker-discard").click(); pg.locator("#ticker-yes").click()
    pg.locator("#real-open").click(); pg.locator("#real-full").click()
    r = state(pg)["active"]["bl1"]["results"]
    ok(all(len(x["sc"]) == int(x["h"]) + int(x["a"]) for x in r.values()), "echte Ergebnisse kommen mit Torschützen")
    pg.reload(); pg.wait_for_selector("#start-page"); ok(True, "nach Neuladen wieder Startseite")
    pg.set_viewport_size({"width": 390, "height": 800})
    ok(pg.evaluate("() => document.documentElement.scrollWidth") <= 391, "am Handy kein seitliches Scrollen")
    if SHOT: pg.screenshot(path=SHOT + "/start_mob.png")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
