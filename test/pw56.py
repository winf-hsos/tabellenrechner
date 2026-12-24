# Ausfälle: Sperren und Verletzungen
import os, re, json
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
    pg.evaluate("""async () => { const w = () => new Promise(r => setTimeout(r, 0));
      for (let i = 0; i < 15; i++) { document.querySelectorAll('.lr-dot')[i].click(); await w();
        [...document.querySelectorAll('button')].find(b => b.textContent.trim() === 'Spieltag simulieren').click(); await w(); }
      document.querySelectorAll('.lr-dot')[15].click(); }"""); pg.wait_for_timeout(500)
    # Vereinsseiten: gibt es Ausfälle?
    names = [t.inner_text() for t in pg.locator(".lr-tbl .lr-tl").all()][:18]
    found = 0; marked = 0
    for nm in names:
        pg.locator(".lr-tbl .lr-tl", has_text=nm).first.click(); pg.wait_for_selector("#club-modal")
        if pg.locator("#club-absent").count():
            found += 1
            pg.locator(".lr-k-tab", has_text="Kader").click()
            if pg.locator(".lr-abs").count(): marked += 1
        pg.keyboard.press("Escape"); pg.wait_for_timeout(120)
    ok(found >= 3, f"{found} von 18 Vereinen haben nach 15 Spieltagen Ausfälle (Reiter Übersicht)")
    ok(marked == found, "im Kader sind die Ausfälle markiert (🩹/🟥)")
    # Berichte: Ausfälle stehen im Bericht, und fehlende Spieler schießen keine Tore und sehen keine Karten
    viol = 0; mentions = 0; checked = 0
    for mdx in range(14, 4, -1):
        pg.locator(".lr-nav").first.click() if False else None
    # zum 15. Spieltag springen und rückwärts
    pg.locator("select.lr-jump").first.select_option(index=14); pg.wait_for_timeout(300)
    for step in range(8):
        for gi in range(9):
            pg.locator(".lr-game").nth(gi).get_by_role("button", name="Bericht").click(); pg.wait_for_selector("#mr-report-view")
            txt = pg.locator("#mr-report-view article").inner_text()
            checked += 1
            m = re.search(r"Bei (.+?) fehlten (.+?)\.", txt)
            if m:
                mentions += 1
                # Namen der Fehlenden
                missing = [re.sub(r" \((verletzt|gesperrt)\)", "", x).strip() for x in re.split(r", | und ", m.group(2))]
                body = txt.replace(m.group(0), "")
                if any(nm in body for nm in missing): viol += 1
            pg.keyboard.press("Escape"); pg.wait_for_timeout(100)
        pg.locator(".lr-nav").first.click(); pg.wait_for_timeout(250)
    ok(mentions >= 3, f"{mentions} von {checked} Berichten nennen Ausfälle")
    ok(viol == 0, f"keine Fehlenden als Torschützen oder mit Karten ({viol} Verstöße)")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
