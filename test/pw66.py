# Karriere: Büro (Presse, Vorstand) und Jobangebote
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
def state(pg):
    pg.wait_for_timeout(900); return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
def open_with(b, d, perr):
    pg = b.new_context(viewport={"width": 390, "height": 850}).new_page(); pg.on("pageerror", lambda e: (perr.append(str(e)), print("PAGEERROR", e)))
    if d: pg.add_init_script("if (!sessionStorage.getItem('x')) { sessionStorage.setItem('x', '1'); localStorage.setItem('ligarechner:v2', " + json.dumps(json.dumps(d)) + "); }")
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab"); pg.locator("#career-open").click(); return pg
with sync_playwright() as p:
    b = p.chromium.launch(); perr = []
    pg = open_with(b, None, perr)
    pg.locator("#car-sec").select_option("de"); pg.locator("#car-lg").select_option("bl3"); pg.locator("#car-start").click(); pg.wait_for_selector("#car-go")
    c = state(pg)["career"]; club = c["club"]; ok(5 <= c["rep"] <= 70 and c["jobs"] == [], f"Start bei {club}, Ruf {c['rep']}")
    pg.locator("#car-press summary").click(); pg.locator('[data-press="mutig"]').click()
    ok("Wir spielen auf Sieg" in pg.locator("#car-press").inner_text() and state(pg)["career"]["press"]["key"] == "mutig", "Pressekonferenz")
    before = state(pg)["career"]
    pg.locator("#car-board summary").click(); pg.locator("#car-board-money").click(); c = state(pg)["career"]
    ok(c["talk"] == "2026/27" and c["trust"] == before["trust"] - 5 and pg.locator("#car-board-money").count() == 0, f"Vorstand: {c['inbox'][0]}")
    for _ in range(4):
        pg.locator("#car-tab-aufstellung").click(); pg.locator("#car-best").click()
        pg.locator("#car-tab-spiel").click(); pg.locator("#car-kickoff").click(); pg.locator("#car-skip").click()
        if not pg.locator("#car-second").is_disabled(): break
    pg.locator("#car-second").click(); pg.locator("#car-skip").click(); pg.locator("#car-finish").click()
    c = state(pg)["career"]; g = c["games"][0]
    base = max(-12, min(12, g["delta"]))
    ok(c["press"] is None and c["trust"] == before["trust"] - 5 + g["delta"], f"nach dem Spiel: {g['mg']}:{g['og']}, Vertrauen {c['trust']}, Ruf {c['rep']}")
    pg.locator("#car-tab-buero").click(); ok(pg.locator("[data-press]").count() == 3, "neue Pressekonferenz zum nächsten Spieltag")
    ok(pg.evaluate("() => document.querySelector('.lr-car-body').scrollWidth <= 390"), "Büro passt aufs Handy")
    # Jobangebote nach erfüllter Saison
    d = state(pg); cr = d["career"]; cr["rep"] = 60
    cr["rated"] = "2026/27"; cr["offersFor"] = None
    cr["done"] = [{"season": "2026/27", "club": club, "leagueId": "bl3", "pos": 1, "goal": "x", "ok": True}]
    pg.close(); pg = open_with(b, d, perr); pg.locator("#car-tab-buero").click(); pg.wait_for_selector("#car-jobs")
    jobs = state(pg)["career"]["jobs"]
    ok(len(jobs) == 3 and all(j["str"] <= 55 + 60 * .45 and j["club"] != club for j in jobs), "Angebote: " + ", ".join(f"{j['club']} ({j['str']})" for j in jobs))
    pg.screenshot(path="car_j.png", full_page=True)
    pg.locator("[data-job]").first.click(); c = state(pg)["career"]
    ok(c["club"] == jobs[0]["club"] and c["rep"] == 60 and c["jobs"] == [] and len(c["done"]) == 1 and c["trust"] == 60, f"Wechsel zu {c['club']}, Werdegang bleibt")
    ok(jobs[0]["club"] in pg.locator(".lr-car-head").inner_text(), "neuer Verein im Kopf")
    # ältere Karriere ohne Ruf
    d = state(pg)
    for k in ("rep", "jobs", "talk", "press", "offersFor"): d["career"].pop(k, None)
    pg.close(); pg = open_with(b, d, perr)
    ok(state(pg)["career"]["rep"] >= 5 and pg.locator("#car-board").count() == 1, "alte Karriere bekommt einen Ruf")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
