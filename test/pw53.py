# Berichte: Tabelle zum Spieltag, Spieltagsbericht, Rückblick in den Nachrichten
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1300, "height": 1000}).new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    ok(pg.locator("#mdreport-open").is_disabled(), "ohne Ergebnisse ist der Spieltagsbericht gesperrt")
    pg.get_by_role("button", name="Spieltag simulieren").first.click(); pg.wait_for_timeout(300)
    pg.locator("#mdreport-open").dispatch_event("click"); pg.wait_for_selector("#mdreport-title")
    t1 = pg.locator("#mdreport").inner_text(); print(t1)
    ok("1. Spieltag" in pg.locator("#mdreport-title").inner_text() and pg.locator("#mdreport p").count() >= 3, "Spieltagsbericht mit Überschrift und mindestens 3 Absätzen")
    ok("Tore in 9 Spielen" in t1 or "Tor in" in t1, "nennt Tore und Spiele")
    ok("Tabellenspitze" in t1 or "Tabelle" in t1, "nennt die Tabellenspitze")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    # 2. Spieltag: Bericht mit Veränderung
    pg.locator(".lr-nav").nth(1).click(); pg.wait_for_timeout(200)
    pg.get_by_role("button", name="Spieltag simulieren").first.click(); pg.wait_for_timeout(300)
    texts = []
    for gi in range(9):
        pg.locator(".lr-game").nth(gi).get_by_role("button", name="Bericht").click(); pg.wait_for_selector("#mr-report-view")
        texts.append(pg.locator("#mr-report-view article").inner_text()); pg.keyboard.press("Escape"); pg.wait_for_timeout(120)
    ok(all("Nach dem 2. Spieltag" in t or "In der Tabelle steht" in t for t in texts), "Spielberichte nennen den Tabellenstand nach dem Spieltag")
    ok(any("zuvor Platz" in t for t in texts), "und die Veränderung („zuvor Platz …“)")
    print(texts[0])
    # Tabellenstand im Bericht des 1. Spieltags unverändert, auch nachdem der 2. gespielt ist
    pg.locator(".lr-nav").first.click(); pg.wait_for_timeout(200)
    pg.locator(".lr-game").first.get_by_role("button", name="Bericht").click(); pg.wait_for_selector("#mr-report-view")
    t = pg.locator("#mr-report-view article").inner_text()
    ok("Nach dem 1. Spieltag" in t and "1 Spiel" not in t.replace("1 Spiele", "") or "nach 1 Spiel" in t or "Nach dem 1. Spieltag" in t, "Bericht des 1. Spieltags zeigt den Stand nach dem 1. Spieltag")
    pg.keyboard.press("Escape")
    # Nachrichten
    pg.get_by_role("button", name="Nachrichten").first.click(); pg.wait_for_selector("#news-reviews")
    ok(pg.locator("#news-reviews .lr-k-rev").count() >= 1, "Rückblick auf den Spieltag in den Nachrichten")
    n0 = pg.locator("#news-reviews .lr-k-rev").first.locator("span").count()
    pg.locator("#news-reviews .lr-k-rev").first.click(); pg.wait_for_timeout(200)
    ok(pg.locator("#news-reviews .lr-k-rev").first.locator("span").count() > n0 - 1 and pg.locator("#news-reviews .lr-k-rev[data-open='1']").count() == 1, "Rückblick lässt sich aufklappen")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
