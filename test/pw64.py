# Spielbericht: Verletzungen selbst einstellen
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
def res(pg):
    pg.wait_for_timeout(900); return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))["active"]["bl1"]["results"]
def open_report(pg):
    pg.locator(".lr-game").first.get_by_role("button", name="Bericht").click(); pg.wait_for_selector("#mr-inj")
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1200, "height": 900}).new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    pg.get_by_role("button", name="Spieltag simulieren").first.click(); pg.wait_for_timeout(300); open_report(pg)
    ok(pg.locator("#mr-inj-mode").input_value() == "auto", "Voreinstellung: automatisch")
    pg.locator("#mr-inj-mode").select_option("none")
    ok(res(pg)["0:0"]["inj"] == [] and "verletzte sich" not in pg.locator("#mr-report-view article").inner_text(), "keine Verletzungen")
    pg.locator("#mr-inj-mode").select_option("own")
    pg.locator("#mr-inj-p").select_option(index=1); name = pg.locator("#mr-inj-p").input_value()
    pg.locator("#mr-inj-dur").select_option("4"); pg.locator("#mr-inj-add").click()
    ok(res(pg)["0:0"]["inj"] == [{"t": "h", "p": name, "dur": 4}], f"eingetragen: {name}, 4 Spieltage")
    ok(f"{name} verletzte sich und fällt 4 Spieltage aus" in pg.locator("#mr-report-view article").inner_text(), "steht im Spielbericht")
    home = pg.locator("#mr-hud .lr-m3-t.r").inner_text().strip()
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    pg.locator(".lr-tbl .lr-tl", has_text=home).first.click(); pg.wait_for_selector("#club-modal")
    ok(pg.locator("#club-absent").count() == 1 and name in pg.locator("#club-absent").inner_text(), "Spieler fällt in der Liga aus")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200); open_report(pg)
    pg.locator(f'#mr-inj [data-inj="{name}"] button').click()
    ok(res(pg)["0:0"]["inj"] == [] and pg.locator(f'#mr-inj [data-inj="{name}"]').count() == 0, "wieder entfernt")
    pg.locator("#mr-inj-mode").select_option("auto"); ok("inj" not in res(pg)["0:0"], "zurück auf automatisch")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
