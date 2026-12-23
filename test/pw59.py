# Live-Tabellen, eigene Startstärken, keine Knöpfe für mehrere Saisons
import os, json
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
D = "file://" + HERE + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
def state(pg):
    pg.wait_for_timeout(1800)
    return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
with sync_playwright() as p:
    b = p.chromium.launch(); ctx = b.new_context(viewport={"width": 1300, "height": 1000}); perr = []
    mode = {"fail": False}
    def serve(route):
        if mode["fail"]: return route.abort()
        lg = route.request.url.split("/getbltable/")[1].split("/")[0]
        route.fulfill(status=200, content_type="application/json", headers={"access-control-allow-origin": "*"}, body=open(f"{HERE}/liga/{lg}.json", encoding="utf8").read())
    ctx.route("https://api.openligadb.de/**", serve)
    pg = ctx.new_page(); pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    pg.locator("#tab-live").click(); pg.wait_for_selector("#live-bl3")
    ok(pg.locator("#live-bl1 tbody tr").count() == 18 and pg.locator("#live-bl2 tbody tr").count() == 18 and pg.locator("#live-bl3 tbody tr").count() == 20, "drei echte Tabellen (18/18/20)")
    first = json.load(open(f"{HERE}/liga/bl1.json", encoding="utf8"))[0]
    row = pg.locator("#live-bl1 tbody tr").first
    ok(row.locator(".pkt").inner_text() == str(first["points"]), "Punkte wie in der Quelle")
    ok(pg.locator("#live-tables .lr-live-tbl img").count() >= 50, f"Logos zugeordnet ({pg.locator('#live-tables .lr-live-tbl img').count()} von 56)")
    ok("Stand" in pg.locator("#live-stand").inner_text(), "Zeitpunkt des Stands")
    mode["fail"] = True; pg.locator("#live-reload").click(); pg.wait_for_selector("#live-error")
    ok(pg.locator("#live-bl1 tbody tr").count() == 18, "bei Netzfehler Hinweis, alte Tabelle bleibt")
    # Saison-Knöpfe weg
    pg.locator("#everything-open").click(); pg.wait_for_selector("#everything-go")
    ok(pg.locator("#seasons-5").count() == 0 and pg.locator("#seasons-bar").count() == 0 and "Mehrere Saisons" not in pg.locator(".lr-modal").inner_text(), "keine Knöpfe für mehrere Saisons")
    pg.locator("#everything-go").click(); pg.wait_for_timeout(3000)
    ok(state(pg)["active"]["bl1"]["label"] == "2027/28", "Alles durchspielen geht weiter")
    # Startstärken
    pg.locator("#newstr-open").click(); pg.wait_for_selector("#startstr-save")
    pg.locator("#startstr-save").click(); pg.wait_for_timeout(300)
    ok("Gemerkt am" in pg.locator("#startstr-state").inner_text(), "Startstärken gemerkt")
    pg.keyboard.press("Escape")
    d = state(pg)
    def strengths(d): return {t: s for k, a in d["active"].items() if not k.startswith("cu_") for t, s in zip(a["teams"], a["strengths"])}
    mine = d["startStr"]["str"]
    for _ in range(2):
        pg.locator("#newstr-open").click(); pg.wait_for_selector("#newstr-go"); pg.locator("#newstr-go").click(); pg.wait_for_timeout(300)
    changed = strengths(state(pg))
    ok(sum(1 for t in mine if changed.get(t) != mine[t]) > 10, "Neue Stärken ändern die Werte")
    pg.get_by_role("button", name="Historie").first.click(); pg.get_by_role("button", name="Neu beginnen").first.click(); pg.wait_for_timeout(400)
    if pg.locator(".lr-modal").count(): pg.locator(".lr-modal .lr-btn-p").first.click()
    d = state(pg); now = strengths(d)
    off = [t for t in mine if t in now and abs(now[t] - mine[t]) > 0]
    ok(d["active"]["bl1"]["label"] == "2026/27" and not off, f"Neu beginnen startet mit den gemerkten Stärken ({len(off)} Abweichungen)")
    pg.get_by_role("button", name="Historie").first.click(); pg.get_by_role("button", name="Alles zurücksetzen").first.click(); pg.wait_for_selector("#reset-go"); pg.locator("#reset-go").click()
    d = state(pg); now = strengths(d)
    off = [t for t in mine if t in now and abs(now[t] - mine[t]) > 0]
    ok(d["startStr"] and not off and len(d["history"]) == 0, f"Alles zurücksetzen behält die gemerkten Stärken ({len(off)} Abweichungen)")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
