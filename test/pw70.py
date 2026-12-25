# Karriere: Stärken entsprechen den gespeicherten Stärken des Tabellenrechners
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m, flush=True)
    if not c: errs.append(m)
def state(pg):
    pg.wait_for_timeout(1200); return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
def strs(d): return {n: s["strengths"][i] for lg, s in d["active"].items() for i, n in enumerate(s["teams"])}
def diff(a, b, skip=()): return {n: (a[n], b[n]) for n in a if n not in skip and n in b and a[n] != b[n]}
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 390, "height": 844}).new_page(); perr = []
    pg.on("pageerror", lambda e: (perr.append(str(e)), print("PAGEERROR", e)))
    pg.add_init_script("if (window.name.startsWith('inject:')) { localStorage.setItem('ligarechner:v2', window.name.slice(7)); window.name = ''; }")
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    club = "FC Bayern München"
    pg.locator("#career-open").click(); pg.locator("#car-start").click(); pg.wait_for_selector("#car-go")
    d = state(pg); d["career"] = None
    # gemerkte Startstärken, die von den aktuellen abweichen
    d["startStr"] = {"date": "2026-12-25", "str": {**strs(d), club: 90, "Borussia Dortmund": 77}}
    pg.evaluate("(v) => { window.name = 'inject:' + v; }", json.dumps(d)); pg.reload(); pg.wait_for_selector(".lr-tab")
    pg.locator("#career-open").click(); pg.locator("#car-lg").select_option("bl1"); pg.locator("#car-club").select_option(club)
    ok(pg.locator("#car-usestr").is_checked(), "Haken: mit gespeicherten Stärken beginnen")
    pg.locator("#car-start").click(); pg.wait_for_selector("#car-go")
    d = state(pg); base = strs(d); print("     nicht in beiden:", sorted(set(d["startStr"]["str"]) ^ set(base))[:6])
    ok(base[club] == 90 and base["Borussia Dortmund"] == 77 and not diff(d["startStr"]["str"], base), "alle Klubs haben die gespeicherten Stärken (auch nach den Transfers der anderen)")
    ok("Stärke 90" in pg.locator(".lr-car-head").inner_text(), "Kopf zeigt 90")
    pg.locator("#car-tab-aufstellung").click(); pg.locator("#car-best").click(); pg.locator("#car-formation").select_option("4-3-3")
    pg.locator("#car-pitch .lr-car-pl").first.click(); pg.locator('.lr-car-bank[data-out="0"]').last.click()
    ok(strs(state(pg))[club] == 90, "Umstellen ändert die Vereinsstärke nicht")
    pg.locator("#car-best").click()
    for i in range(3):
        pg.locator("#car-tab-buero").click()
        if pg.locator("#car-quick-start").is_disabled(): pg.locator("#car-tab-aufstellung").click(); pg.locator("#car-best").click(); pg.locator("#car-tab-buero").click()
        pg.locator("#car-quick-start").click(); pg.locator("#car-finish").click()
    d = state(pg); ok(not diff(base, strs(d)), f"nach 3 Spielen unverändert {list(diff(base, strs(d)).items())[:3]}")
    pg.locator("#car-tab-transfers").click(); pg.locator("#car-m-liga").select_option("bl1"); pg.locator("#car-m-only").check()
    card = pg.locator(".lr-car-deal").first; name = card.get_attribute("data-player"); card.locator("[data-buy]").click(); card.locator("[data-buy]").click()
    a = strs(state(pg)); ok(not diff(base, a, (club,)) and a[club] >= 90, f"Kauf von {name}: nur die eigene Stärke darf steigen ({90} → {a[club]})")
    # später abweichende Stärke: Knopf im Büro
    d = state(pg); s = d["active"]["bl1"]; s["strengths"][s["teams"].index("Borussia Dortmund")] = 70
    pg.evaluate("(v) => { window.name = 'inject:' + v; }", json.dumps(d)); pg.reload(); pg.wait_for_selector(".lr-tab"); pg.locator("#career-open").click(); pg.locator("#car-tab-buero").click()
    pg.locator("#car-startstr-go").click(); a = strs(state(pg))
    ok(a["Borussia Dortmund"] == 77 and pg.locator("#car-startstr").count() == 0, "Gespeicherte Stärken übernommen")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
