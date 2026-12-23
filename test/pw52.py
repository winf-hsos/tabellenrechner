# Sicherung: Rückgängig-Punkt, Datei speichern/einlesen, Erinnerung
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
def state(pg):
    pg.wait_for_timeout(1000)
    return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 1400, "height": 1000}, accept_downloads=True); pg = ctx.new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    ok(pg.locator("#backup-hint").count() == 0 and pg.locator("#undo-open").count() == 0, "frischer Stand: keine Erinnerung, kein Rückgängig-Knopf")
    pg.get_by_role("button", name="Spieltag simulieren").first.click(); pg.wait_for_timeout(500)
    d0 = state(pg); n0 = len(d0["active"]["bl1"]["results"])
    pg.locator("#everything-open").click(); pg.wait_for_selector("#everything-go"); pg.locator("#everything-go").click(); pg.wait_for_timeout(3000)
    d1 = state(pg)
    ok(d1["active"]["bl1"]["label"] == "2027/28" and len(d1["history"]) > 20, "Alles durchspielen gelaufen (2027/28)")
    ok(pg.locator("#undo-open").count() == 1 and "Alles durchspielen" in pg.locator("#undo-open").inner_text(), "Knopf „Rückgängig: Alles durchspielen“ erscheint")
    ok(pg.locator("#backup-hint").count() == 1 and "noch nie" in pg.locator("#backup-hint").inner_text(), "Erinnerung: noch nie gesichert")
    pg.locator("#undo-open").click(); pg.wait_for_selector("#undo-go"); pg.locator("#undo-go").click(); pg.wait_for_timeout(1500)
    d2 = state(pg)
    ok(d2["active"]["bl1"]["label"] == "2026/27" and len(d2["active"]["bl1"]["results"]) == n0 and len(d2["history"]) == 0, f"Rückgängig stellt den Stand vor dem Durchspielen her ({len(d2['active']['bl1']['results'])} Ergebnisse, Historie {len(d2['history'])})")
    ok(pg.locator("#undo-open").count() == 0, "Rückgängig-Knopf verschwindet danach")
    # Sicherung als Datei
    pg.locator("#everything-open").click(); pg.wait_for_selector("#everything-go"); pg.locator("#everything-go").click(); pg.wait_for_timeout(3000)
    ok(pg.locator("#backup-hint").count() == 1, "Erinnerung wieder da")
    pg.locator("#backup-hint-later").click(); ok(pg.locator("#backup-hint").count() == 0, "„Später“ blendet die Erinnerung aus")
    pg.get_by_role("button", name="Historie").first.click(); pg.wait_for_selector("#backup-open"); pg.locator("#backup-open").click(); pg.wait_for_selector("#backup-file")
    with pg.expect_download() as dl:
        pg.locator("#backup-file").click()
    f = dl.value; path = f.path()
    txt = open(path, encoding="utf8").read()
    ok(f.suggested_filename.startswith("tabellenrechner-sicherung-") and json.loads(txt)["active"]["bl1"]["label"] == "2027/28", f"Datei {f.suggested_filename} gespeichert")
    ok(pg.evaluate("() => localStorage.getItem('ligarechner:v2:sicherung')") is not None, "Zeitpunkt der Sicherung gemerkt")
    pg.reload(); pg.wait_for_selector(".lr-tab")
    ok(pg.locator("#backup-hint").count() == 0, "nach der Sicherung keine Erinnerung mehr")
    # Datei einlesen: zuerst Stand ändern, dann aus Datei wiederherstellen
    pg.locator("#reset-open").click(); pg.locator("#reset-go").click(); pg.wait_for_timeout(1200)
    ok(state(pg)["active"]["bl1"]["label"] == "2026/27" and len(state(pg)["history"]) == 0, "Stand zurückgesetzt")
    pg.get_by_role("button", name="Historie").first.click(); pg.locator("#backup-open").click(); pg.wait_for_selector("#backup-filein")
    pg.locator("#backup-filein").set_input_files(path); pg.wait_for_timeout(600)
    pg.locator("#backup-restore").click(); pg.wait_for_timeout(1500)
    d3 = state(pg)
    ok(d3["active"]["bl1"]["label"] == "2027/28" and len(d3["history"]) > 20, "Wiederherstellung aus der Datei funktioniert")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
