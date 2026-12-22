# Neue Stärken: Spannen der deutschen Profiligen
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
B = {"bl1": (70, 95), "bl2": (60, 75), "bl3": (60, 70)}
def rng(pg):
    pg.wait_for_timeout(2000)
    d = json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
    return {k: (min(d["active"][k]["strengths"]), max(d["active"][k]["strengths"])) for k in B}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1300, "height": 1000}).new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html"); pg.wait_for_selector(".lr-tab")
    for i in range(6):
        pg.locator("#newstr-open").click(); pg.wait_for_selector("#newstr-go")
        if i == 0: ok("70–95" in pg.locator(".lr-modal").inner_text(), "Dialog nennt die Spannen")
        pg.locator("#newstr-go").click(); pg.wait_for_timeout(300)
    r = rng(pg); print(r)
    ok(all(B[k][0] <= r[k][0] and r[k][1] <= B[k][1] for k in B), "nach 6× Neue Stärken liegen alle Ligen in ihrer Spanne")
    pg.locator("#everything-open").click(); pg.wait_for_selector("#seasons-10"); pg.locator("#seasons-10").click()
    pg.wait_for_function("() => !document.querySelector('#everything-go')", timeout=200000)
    r = rng(pg); print(r)
    ok(all(B[k][0] <= r[k][0] and r[k][1] <= B[k][1] for k in B), "auch nach 10 Saisons mit Auf-/Abstieg")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
