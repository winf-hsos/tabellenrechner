# Manager-Karriere: Vereinswahl, Aufstellung, zwei Halbzeiten, Vertrauen, Saisonende, Entlassung
import os, json, re
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
def state(pg):
    pg.wait_for_timeout(900); return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
def swap_hurt(pg):
    # Verletzte aus der ersten Halbzeit von Hand auswechseln
    if not pg.locator("#car-problem").count(): return 0
    names = pg.locator("#car-problem").inner_text().split(": ", 1)[1].split(". Unter")[0].split(", ")
    pg.locator("#car-tab-aufstellung").click()
    for n in names:
        dot = pg.locator(f'.lr-car-pl[data-player="{n}"]')
        bank = pg.locator('.lr-car-bank[data-out="0"]').filter(has_not_text="🩹").filter(has_not_text="🟥")
        keeper = dot.get_attribute("title").split(" · ")[1] == "Torwart"
        small = pg.locator("small", has_text=re.compile("^TW$"))
        bank = bank.filter(has=small) if keeper else bank.filter(has_not=small)
        dot.click(); bank.first.click()
    pg.locator("#car-tab-spiel").click()
    return len(names)
def overtime(pg):
    if pg.locator("#car-et").count():
        swap_hurt(pg)
        if pg.locator("#car-tab-spiel").count(): pg.locator("#car-tab-spiel").click()
        pg.locator("#car-et").click(); pg.locator("#car-skip").click()
def play(pg):
    pg.locator("#car-tab-spiel").click(); pg.locator("#car-kickoff").click(); pg.locator("#car-skip").click(); swap_hurt(pg); pg.locator("#car-second").click(); pg.locator("#car-skip").click(); overtime(pg); pg.locator("#car-finish").click(); pg.wait_for_timeout(60)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1200, "height": 900}).new_page(); perr = []
    pg.on("pageerror", lambda e: (perr.append(str(e)), print("PAGEERROR", e)))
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
    on = lambda n: pg.locator(f'.lr-car-pl[data-player="{n}"]').get_attribute("data-on")
    def tap(n): pg.locator(f'.lr-car-pl[data-player="{n}"]').click()
    ok(pg.locator("#car-pitch .lr-car-pl").count() == 11 and pg.locator(".lr-car-bank").count() >= 4, "11 auf dem Feld, Rest auf der Bank")
    dot = pg.locator('#car-pitch .lr-car-pl').first.get_attribute("data-player")   # Sturm
    bank = pg.locator('.lr-car-bank[data-out="0"]').filter(has=pg.locator("small", has_text=re.compile("^MF$"))).first.get_attribute("data-player")
    tap(dot); tap(bank)
    ok(on(dot) == "0" and on(bank) == "1", f"Tausch: {bank} für {dot}")
    ok("falscher Position" in pg.locator("#car-str").inner_text() and pg.locator('#car-pitch [data-wrong="1"]').count() >= 1, "falsche Position kostet Stärke: " + pg.locator("#car-str").inner_text())
    tap(bank); tap(dot); ok(on(dot) == "1" and "falscher" not in pg.locator("#car-str").inner_text(), "zurückgetauscht")
    pg.locator("#car-formation").select_option("3-5-2"); ok([pg.locator("#car-pitch .lr-car-line").nth(i).locator("button").count() for i in range(4)] == [2, 5, 3, 1], "Formation 3-5-2 auf dem Feld")
    pg.locator("#car-tab-spiel").click(); ok(pg.locator("#car-kickoff").is_enabled(), "spielbereit")
    pg.locator("#car-tab-aufstellung").click()
    pg.locator("#car-tac-off").click(); ok(state(pg)["career"]["tactic"] == "off", "Taktik gemerkt")
    before = state(pg)["active"]["bl3"]["results"]
    pg.locator("#car-tab-spiel").click(); pg.locator("#car-kickoff").click(); pg.wait_for_timeout(1200)
    ok("Minute" in pg.locator("#car-min").inner_text(), "Uhr läuft"); pg.locator("#car-skip").click()
    ok("Halbzeit" in pg.locator("#car-min").inner_text(), "Halbzeit")
    pg.locator("#car-close").click(); pg.locator("#career-open").click()
    ok(pg.locator("#car-second").count() == 1, "Halbzeit bleibt nach Schließen erhalten")
    out = pg.locator('#car-pitch .lr-car-pl[data-out="0"]:not([disabled])').first.get_attribute("data-player")
    inn = pg.locator('.lr-car-bank[data-out="0"]').filter(has=pg.locator("small", has_text=re.compile("^ST$"))).first.get_attribute("data-player")
    pg.locator(f'.lr-car-pl[data-player="{out}"]').click(); pg.locator(f'.lr-car-pl[data-player="{inn}"]').click()
    ok("WECHSEL 1/5" in pg.locator("#car-lineup").inner_text().upper(), "Wechsel in der Pause wird gezählt")
    pg.locator("#car-tab-spiel").click(); swap_hurt(pg)
    pg.locator("#car-second").click(); pg.locator("#car-skip").click()
    score = pg.locator("#car-score").inner_text()
    feed = pg.locator("#car-ticker > div").count()
    ok(feed >= 1 and "Torschüsse" in pg.locator("#car-stats").inner_text(), f"Ticker mit {feed} Ereignissen, {pg.locator('#car-stats').inner_text()}")
    ok(pg.locator("#car-grades .lr-car-row").count() >= 11, "Noten für alle Eingesetzten")
    live = state(pg)["career"]["live"]
    pg.locator("#car-finish").click()
    d0 = state(pg); mine0 = [v for k, v in d0["active"]["bl3"]["results"].items() if "cards" in v]
    ok(len(mine0) == 1 and len(mine0[0]["cards"]) == len([e for e in live["events"] if e["k"] in ("gelb", "gelbrot", "rot")]) and len(mine0[0]["inj"]) == len([e for e in live["events"] if e["k"] == "verl"]), "Karten und Verletzte aus dem Ticker stehen im Ergebnis")
    d = state(pg); r = d["active"]["bl3"]["results"]; g = d["career"]["games"][0]
    s = d["active"]["bl3"]
    ok(len([k for k in r if k.startswith("0:")]) == 10, "ganzer Spieltag gespielt (10 Spiele)")
    ok(f"{g['mg']}:{g['og']}" in (score, score[::-1]) and d["career"]["trust"] == 60 + g["delta"], f"Ergebnis {score}, Vertrauen {d['career']['trust']}")
    q = s["squads"][s["teams"].index(club)]
    ok(not [x for x in q["p"] if x["n"] == out][0]["b"], "Aufstellung nach dem Spiel wiederhergestellt")
    pg.locator("#car-tab-aufstellung").click(); ok(pg.locator('#car-pitch i[data-f="↑"], #car-pitch i[data-f="↓"]').count() >= 0 and pg.locator("#car-pitch i").count() == 11, "Form wird angezeigt: " + pg.locator("#car-str").inner_text()); pg.screenshot(path="car.png"); pg.locator("#car-tab-spiel").click()
    ok("2. SPIELTAG" in pg.locator("#car-match").inner_text().upper(), "weiter zum 2. Spieltag")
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
    pg.add_init_script("if (!sessionStorage.getItem('x')) { sessionStorage.setItem('x', '1'); localStorage.setItem('ligarechner:v2', " + json.dumps(json.dumps(d)) + "); }"); pg.reload(); pg.wait_for_selector(".lr-tab")
    pg.locator("#career-open").click(); ok(pg.locator("#car-fired").count() == 1 and pg.locator("#car-start").count() == 1, "Entlassung: neuen Verein suchen")
    pg.locator("#car-sec").select_option("us"); pg.locator("#car-start").click(); pg.wait_for_selector("#car-go")
    ok(state(pg)["career"]["trust"] == 60 and "MLS" in pg.locator(".lr-car-head").inner_text(), "neuer Job in der MLS")
    pg.set_viewport_size({"width": 390, "height": 800}); pg.wait_for_timeout(200)
    ok(pg.evaluate("() => document.querySelector('.lr-car-body').scrollWidth <= 390"), "passt aufs Handy")
    pg.locator("#car-tab-aufstellung").click(); pg.screenshot(path="car_h.png")
    pg.locator("#car-tab-laufbahn").click(); pg.locator("#car-quit").click(); pg.locator("#car-quit-yes").click(); ok(state(pg)["career"] is None, "Karriere beenden")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
