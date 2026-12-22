# Transfers & Entwicklung
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
def state(pg):
    pg.wait_for_timeout(1800)
    return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1300, "height": 1000}).new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html"); pg.wait_for_selector(".lr-tab")
    pg.get_by_role("button", name="Spieltag simulieren").first.click(); d0 = state(pg)
    names0 = sorted(p["n"] for id in ("bl1", "bl2", "bl3") for q in d0["active"][id]["squads"] for p in q["p"])
    sizes0 = [len(q["p"]) for q in d0["active"]["bl1"]["squads"]]
    pg.locator("#newstr-open").click(); pg.wait_for_selector("#transfer-go")
    pg.locator("#transfer-go").click(); pg.wait_for_selector("#transfer-result")
    txt = pg.locator("#transfer-result").inner_text(); print(txt)
    ok("Wechsel" in txt and "stärker" in txt, "Dialog meldet Wechsel und Entwicklung")
    pg.keyboard.press("Escape")
    d1 = state(pg)
    names1 = sorted(p["n"] for id in ("bl1", "bl2", "bl3") for q in d1["active"][id]["squads"] for p in q["p"])
    ok(names0 == names1, "dieselben Spieler (Namen bleiben eindeutig, niemand geht verloren oder doppelt)")
    sizes1 = [len(q["p"]) for q in d1["active"]["bl1"]["squads"]]
    ok(sizes0 != sizes1 and all(15 <= x <= 25 for x in sizes1), f"Kadergrößen verändert, alle 15–25 ({min(sizes1)}–{max(sizes1)})")
    st0 = d0["active"]["bl1"]["strengths"]; st1 = d1["active"]["bl1"]["strengths"]
    ok(st0 != st1 and max(abs(a - b) for a, b in zip(st0, st1)) <= 8, f"Teamstärken geändert (max. Abweichung {max(abs(a-b) for a,b in zip(st0,st1))})")
    ok(all(isinstance(s, int) and s == s for s in st1), "Stärken gültig")
    ok(len(d1["news"]) >= len(d0.get("news", [])), "Nachrichten ergänzt oder unverändert")
    ok(pg.locator("#undo-open").count() == 1, "Rückgängig-Punkt angelegt")
    pg.locator("#undo-open").click(); pg.wait_for_selector("#undo-go"); pg.locator("#undo-go").click()
    d2 = state(pg)
    ok(d2["active"]["bl1"]["strengths"] == st0, "Rückgängig stellt die alten Stärken wieder her")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
