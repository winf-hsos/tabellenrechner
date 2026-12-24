# Eigener Liveticker im Vollbild
import os, json
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
D = "file://" + HERE + "/"
SHOT = os.environ.get("SHOT", "")
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
def state(pg):
    pg.wait_for_timeout(1800)
    return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1300, "height": 900}).new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    pg.locator("#ticker-open").click(); pg.wait_for_selector("#ticker")
    box = pg.locator("#ticker").bounding_box()
    ok(box["x"] == 0 and box["y"] == 0 and box["width"] >= 1290 and box["height"] >= 890, "Vollbild")
    games = pg.locator(".lr-full-game"); n = games.count()
    ok(n == 9 and pg.locator("#ticker-table tbody tr").count() == 18, "9 Spiele links, 18 Klubs in der Tabelle")
    ok(pg.locator(".lr-full-games").bounding_box()["x"] < pg.locator(".lr-full-table").bounding_box()["x"], "Spiele links, Tabelle an der Seite")
    pg.locator("#ticker-start").click()
    ok(pg.locator("#ticker-phase").inner_text() == "1. Halbzeit", "Anpfiff")
    g = games.first
    home = g.locator(".lr-full-team.r").inner_text().strip()
    g.locator("[data-act=hp]").click(); g.locator("[data-act=hp]").click(); g.locator("[data-act=ap]").click()
    ok(g.locator(".lr-full-score").inner_text() == "2:1", "Tore eintragen")
    g.locator("[data-act=am]").click(); ok(g.locator(".lr-full-score").inner_text() == "2:0", "Tor zurücknehmen")
    row = pg.locator("#ticker-table tbody tr", has_text=home).locator("td")
    ok(row.nth(6).inner_text() == "3" and row.nth(4).inner_text() == "2:0", f"Tabelle läuft live mit ({home}: {row.nth(6).inner_text()} Punkte)")
    ok(pg.locator("#ticker select, #ticker input").count() == 0, "weder Uhr noch Torschützen oder Minute einstellbar")
    goals = [x.inner_text() for x in g.locator(".lr-full-goal").all()]
    ok(len(goals) == 2 and all("' " in x for x in goals), f"Torschützen automatisch ({goals})")
    who = [x.split("' ", 1)[1] for x in goals]
    pg.locator("#ticker-half").click()
    ok(pg.locator("#ticker-min").inner_text() == "Halbzeit" and "Halbzeit 2:0" in g.inner_text(), "Halbzeit mit Halbzeitstand")
    if SHOT: pg.screenshot(path=SHOT + "/ticker.png")
    pg.locator("#ticker-second").click()
    ok(pg.locator("#ticker-min").inner_text().startswith("46"), "2. Halbzeit ab Minute 46")
    g.locator("[data-act=ap]").click()
    d = state(pg)
    ok(not d["active"]["bl1"]["results"].get("0:0", {}).get("h"), "vor dem Abpfiff steht noch nichts in der Saison")
    pg.locator("#ticker-close").click(); ok(pg.locator("#ticker").count() == 0, "Schließen")
    pg.reload(); pg.wait_for_selector("#ticker-open"); pg.locator("#ticker-open").click(); pg.wait_for_selector("#ticker")
    ok(pg.locator(".lr-full-score").first.inner_text() == "2:1" and pg.locator("#ticker-phase").inner_text() == "2. Halbzeit", "Stand nach Neuladen noch da")
    pg.locator("#ticker-end").click(); pg.locator("#ticker-yes").click()
    d = state(pg); r = d["active"]["bl1"]["results"]
    ok(r["0:0"]["h"] == "2" and r["0:0"]["a"] == "1" and len(r) == 9, "Abpfiff speichert alle 9 Ergebnisse")
    names = [x["p"] for x in r["0:0"]["sc"]]
    ok(len(names) == 3 and all(names) and all(w in names for w in who) and not d["tickers"], f"Torschützen gespeichert {names}, Ticker aufgeräumt")
    pg.locator("#ticker-open").click(); pg.wait_for_selector("#ticker")
    ok(pg.locator(".lr-full-score").first.inner_text() == "2:1", "gespielter Spieltag lässt sich wieder öffnen")
    pg.locator("#ticker-discard").click(); pg.locator("#ticker-yes").click()
    ok(state(pg)["active"]["bl1"]["results"]["0:0"]["h"] == "2", "Verwerfen lässt die Saison unverändert")
    pg.set_viewport_size({"width": 390, "height": 800}); pg.locator("#ticker-open").click(); pg.wait_for_selector("#ticker")
    w = pg.evaluate("() => document.querySelector('#ticker').scrollWidth")
    ok(w <= 391, f"am Handy kein seitliches Scrollen ({w})")
    if SHOT: pg.screenshot(path=SHOT + "/ticker_mob.png")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
