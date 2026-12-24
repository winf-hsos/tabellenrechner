# Manager-Karriere: Vereinswahl, Aufstellung, zwei Halbzeiten, Vertrauen, Saisonende, Entlassung
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
def state(pg):
    pg.wait_for_timeout(900); return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
def play(pg):
    pg.locator("#car-tab-spiel").click(); pg.locator("#car-kickoff").click(); pg.locator("#car-skip").click(); pg.locator("#car-second").click(); pg.locator("#car-skip").click(); pg.locator("#car-finish").click(); pg.wait_for_timeout(60)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1200, "height": 900}).new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    pg.locator("#career-open").click(); pg.wait_for_selector("#car-start")
    ok(pg.locator("#car-sec option").count() >= 20, "alle Länder wählbar")
    pg.locator("#car-club").select_option(index=3); club = pg.locator("#car-club").input_value()
    pg.locator("#car-start").click(); pg.wait_for_selector("#car-go")
    d = state(pg)
    ok(d["career"]["club"] == club and d["career"]["trust"] == 60 and d["career"]["goal"]["text"] in pg.locator("#car-goal").inner_text(), f"Vertrag bei {club}: {d['career']['goal']['text']}")
    for k in ("kader", "transfers", "finanzen", "laufbahn", "buero", "aufstellung"):
        pg.locator(f"#car-tab-{k}").click()
        ok(pg.locator(f"#car-tab-{k}").get_attribute("aria-selected") == "true", f"Bereich {k} öffnet")
    pg.locator("#car-best").click()
    first = pg.locator('.lr-car-pl[data-on="1"]').first; name = first.get_attribute("data-player"); first.click()
    pg.locator("#car-tab-spiel").click()
    ok(pg.locator("#car-kickoff").is_disabled() and pg.locator("#car-problem").count() == 1, "10 Spieler: kein Anpfiff")
    pg.locator("#car-tab-aufstellung").click()
    pg.locator(f'.lr-car-pl[data-player="{name}"]').click(); pg.locator("#car-tab-spiel").click(); ok(pg.locator("#car-kickoff").is_enabled(), "wieder 11")
    pg.locator("#car-tac-off").click(); ok(state(pg)["career"]["tactic"] == "off", "Taktik gemerkt")
    before = state(pg)["active"]["bl3"]["results"]
    pg.locator("#car-kickoff").click(); pg.wait_for_timeout(1200)
    ok("Minute" in pg.locator("#car-min").inner_text(), "Uhr läuft"); pg.locator("#car-skip").click()
    ok("Halbzeit" in pg.locator("#car-min").inner_text(), "Halbzeit")
    pg.locator("#car-close").click(); pg.locator("#career-open").click()
    ok(pg.locator("#car-second").count() == 1, "Halbzeit bleibt nach Schließen erhalten")
    out = pg.locator('.lr-car-pl[data-on="1"]:not([disabled])').last.get_attribute("data-player")
    pg.locator(f'.lr-car-pl[data-player="{out}"]').click()
    inn = [n for n in (e.get_attribute("data-player") for e in pg.locator('.lr-car-pl[data-on="0"]:not([disabled])').all()) if n != out][-1]; pg.locator(f'.lr-car-pl[data-player="{inn}"]').click()
    ok("WECHSEL 1/5" in pg.locator("#car-lineup").inner_text().upper(), "Wechsel in der Pause wird gezählt")
    pg.locator("#car-second").click(); pg.locator("#car-skip").click()
    score = pg.locator("#car-score").inner_text(); pg.locator("#car-finish").click()
    d = state(pg); r = d["active"]["bl3"]["results"]; g = d["career"]["games"][0]
    s = d["active"]["bl3"]
    ok(len([k for k in r if k.startswith("0:")]) == 10, "ganzer Spieltag gespielt (10 Spiele)")
    ok(f"{g['mg']}:{g['og']}" in (score, score[::-1]) and d["career"]["trust"] == 60 + g["delta"], f"Ergebnis {score}, Vertrauen {d['career']['trust']}")
    q = s["squads"][s["teams"].index(club)]
    ok(not [x for x in q["p"] if x["n"] == out][0]["b"], "Aufstellung nach dem Spiel wiederhergestellt")
    ok("2. SPIELTAG" in pg.locator("#car-match").inner_text().upper(), "weiter zum 2. Spieltag")
    pg.screenshot(path="car.png")
    pg.locator("#car-tab-spiel").click(); print(pg.locator("#car-match").inner_text().replace("\n"," | ")[:400])
    for i in range(60):
        if pg.locator("#car-over").count() or pg.locator("#car-fired").count(): break
        pg.locator("#car-tab-aufstellung").click(); pg.locator("#car-best").click(); pg.locator("#car-tab-spiel").click()
        if pg.locator("#car-kickoff").is_disabled(): ok(False, "Beste Elf ist nicht spielbereit: " + pg.locator("#car-problem").inner_text()); break
        play(pg)
    d = state(pg); c = d["career"]
    ok(c["fired"] or (len(c["done"]) == 1 and c["rated"] == "2026/27"), f"Saisonende bewertet: {c['done'][:1]} Vertrauen {c['trust']}")
    # Entlassung
    pg.locator("#car-close").click(); pg.wait_for_timeout(2500); d = state(pg)
    d["career"]["trust"] = 0; d["career"]["fired"] = True
    pg.evaluate("s => localStorage.setItem('ligarechner:v2', s)", json.dumps(d)); pg.reload(); pg.wait_for_selector(".lr-tab")
    print("nach Reload:", state(pg)["career"]["fired"], state(pg)["career"]["trust"])
    pg.locator("#career-open").click(); ok(pg.locator("#car-fired").count() == 1 and pg.locator("#car-start").count() == 1, "Entlassung: neuen Verein suchen")
    pg.locator("#car-sec").select_option("us"); pg.locator("#car-start").click(); pg.wait_for_selector("#car-go")
    ok(state(pg)["career"]["trust"] == 60 and "MLS" in pg.locator(".lr-car-head").inner_text(), "neuer Job in der MLS")
    pg.set_viewport_size({"width": 390, "height": 800}); pg.wait_for_timeout(200)
    ok(pg.evaluate("() => document.querySelector('.lr-car-body').scrollWidth <= 390"), "passt aufs Handy")
    pg.screenshot(path="car_h.png")
    pg.locator("#car-quit").click(); pg.locator("#car-quit-yes").click(); ok(state(pg)["career"] is None, "Karriere beenden")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
