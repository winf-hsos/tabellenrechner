# Startseite, Menü „Mehr“, entfernte Knöpfe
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
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1200, "height": 850}).new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D); pg.wait_for_selector("#start-page")
    ok(pg.locator(".lr-start-btn").count() == 7, "Startseite beim Öffnen: 3 Liveticker, 3 Tabellen, Mein Verein")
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
    ok(all(x not in body for x in ("Ticker simulieren", "Alle Torschützen auslosen", "Leeren", "EA FC 27")), "entfernte Knöpfe sind weg")
    ok(not pg.locator("#sim-rest").is_visible() and not pg.locator("#sim-five").is_visible(), "Menü zu: Knöpfe versteckt")
    pg.locator("#more-menu > summary").click()
    ok(all(pg.locator(f"#{i}").is_visible() for i in ("sim-five", "sim-rest", "mdreport-open")), "Menü „Mehr“ zeigt die drei Knöpfe")
    pg.locator("#sim-five").dispatch_event("click")
    ok(not pg.locator("#sim-five").is_visible() and len(state(pg)["active"]["bl1"]["results"]) == 45, "5 Spieltage, Menü schließt sich")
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
