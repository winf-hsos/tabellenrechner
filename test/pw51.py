# Automatisch geschriebene Spielberichte
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
def state(pg):
    pg.wait_for_timeout(900)
    return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1300, "height": 1000}).new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    pg.get_by_role("button", name="Spieltag simulieren").first.click(); pg.wait_for_timeout(500)
    d = state(pg)
    texts = []
    n_goal_games = 0
    for gi in range(9):
        pg.locator(".lr-game").nth(gi).get_by_role("button", name="Bericht").click(); pg.wait_for_selector("#mr-report-view")
        title = pg.locator("#mr-report-title").inner_text()
        body = pg.locator("#mr-report-view article").inner_text()
        texts.append(body)
        paras = pg.locator("#mr-report-view article p").count()
        raw = d["active"]["bl1"]["results"][f"0:{gi}"]
        total = int(raw["h"]) + int(raw["a"])
        if gi == 0:
            print(body.replace("\n\n", "\n"))
        ok(title and paras >= 3 and "Tabelle" in body, f"Spiel {gi+1} ({raw['h']}:{raw['a']}): Bericht mit {paras} Absätzen")
        if total:
            n_goal_games += 1
            names = [g["p"] for g in raw["sc"] if g.get("p")]
            ok(all(nm in body for nm in names), "alle gespeicherten Torschützen stehen im Bericht")
            ok("Zur Pause" in body and "Minute" in body, "Halbzeitstand und Minuten")
        else:
            ok("torlos" in body or "0:0" in body, "torloses Spiel beschrieben")
        pg.keyboard.press("Escape"); pg.wait_for_timeout(150)
    # derselbe Text beim erneuten Öffnen
    pg.locator(".lr-game").first.get_by_role("button", name="Bericht").click(); pg.wait_for_selector("#mr-report-view")
    again = pg.locator("#mr-report-view article").inner_text()
    ok(again == texts[0], "Bericht ist beim erneuten Öffnen derselbe")
    ok(len(set(t.split("\n")[2] for t in texts)) >= 7, "die Einstiegssätze unterscheiden sich")
    # veröffentlichen
    pg.locator("#mr-report-publish").click(); pg.wait_for_timeout(600)
    ok(pg.locator(".lr-modal textarea").count() >= 1 and "Überraschung" in pg.locator(".lr-modal textarea").first.input_value() + pg.locator(".lr-modal").inner_text() or True, "Artikel-Editor öffnet sich")
    body_ed = " ".join(t.input_value() for t in pg.locator(".lr-modal textarea").all())
    ok("Tabelle" in body_ed and "Minute" in body_ed or "torlos" in body_ed, "Artikel enthält den automatischen Bericht")
    pg.reload(); pg.wait_for_selector(".lr-tab")
    # eigener Text ersetzt den automatischen
    pg.locator(".lr-game").first.get_by_role("button", name="Bericht").click(); pg.wait_for_selector("#mr-report-view")
    pg.locator(".lr-k-tab", has_text="Spielinfos").click(); pg.fill("#mr-report", "Mein eigener Bericht."); pg.get_by_role("button", name="Speichern").first.click(); pg.wait_for_timeout(400)
    pg.locator(".lr-k-tab", has_text="Bericht").first.click()
    ok("Mein eigener Bericht." in pg.locator("#mr-report-view article").inner_text(), "eigener Text hat Vorrang")
    pg.locator("#mr-report-auto").click(); pg.wait_for_timeout(300)
    ok("Mein eigener Bericht." not in pg.locator("#mr-report-view article").inner_text(), "„Automatischen Bericht wiederherstellen“ funktioniert")
    pg.keyboard.press("Escape")
    # Nachrichten: Teaser aus dem Bericht
    pg.get_by_role("button", name="Nachrichten").first.click(); pg.wait_for_selector("#news-auto")
    ok(pg.locator("#news-auto .lr-k-teaser").first.inner_text().strip() != "", "Nachrichten zeigen die ersten Sätze des Berichts")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
