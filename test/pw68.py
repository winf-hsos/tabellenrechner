# Karriere-Ausbau: Unterbrechen, Pokal/Europapokal, Saisonwechsel, mehrere Trainer, Verein, Verträge, Leihen
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m, flush=True)
    if not c: errs.append(m)
def state(pg):
    pg.wait_for_timeout(900); return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
def has(pg, s): return pg.locator(s).count() > 0
def lineup(pg):
    pg.locator("#car-tab-aufstellung").click(); pg.locator("#car-best").click(); pg.locator("#car-tab-spiel").click()
def fix(pg):
    # Verletzte auswechseln, wenn nötig
    if not has(pg, "#car-problem"): return
    names = pg.locator("#car-problem").inner_text().split(": ", 1)[1].split(". Unter")[0].split(", ")
    for n in names:
        dot = pg.locator(f'.lr-car-pl[data-player="{n}"]')
        keeper = dot.get_attribute("title").split(" · ")[1] == "Torwart"
        bank = pg.locator('.lr-car-bank[data-out="0"]:not([disabled])').filter(has_not_text="🩹").filter(has_not_text="🟥")
        small = pg.locator("small", has_text="TW")
        bank = bank.filter(has=small) if keeper else bank.filter(has_not=small)
        dot.click(); bank.first.click()
def rest(pg):
    for sel in ("#car-second", "#car-et"):
        if has(pg, sel):
            fix(pg); pg.locator(sel).click(); pg.locator("#car-skip").click()
    pg.locator("#car-finish").click()
def play(pg):
    lineup(pg)
    kind = pg.locator("#car-match").get_attribute("data-kind")
    title = pg.locator("#car-match small").first.inner_text()
    pg.locator("#car-kickoff").click(); pg.locator("#car-skip").click(); rest(pg)
    return kind, title
def keep(pg):
    # Vertrauen hochhalten, damit der Test nicht an einer Entlassung endet
    pg.wait_for_timeout(1500)
    d = state(pg); d["career"]["trust"] = 100; d["career"]["fired"] = False
    pg.evaluate("(v) => { window.name = 'inject:' + v; }", json.dumps(d))
    pg.reload(); pg.wait_for_selector(".lr-tab"); pg.wait_for_timeout(500); pg.locator("#career-open").click(); pg.wait_for_selector("#career", timeout=5000)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 390, "height": 850}).new_page(); perr = []
    pg.on("pageerror", lambda e: (perr.append(str(e)), print("PAGEERROR", e)))
    pg.add_init_script("if (window.name.startsWith('inject:')) { localStorage.setItem('ligarechner:v2', window.name.slice(7)); window.name = ''; }")
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    pg.locator("#career-open").click(); pg.locator("#car-name").fill("Nico")
    pg.locator("#car-sec").select_option("de"); pg.locator("#car-lg").select_option("bl1")
    club = pg.locator("#car-club").input_value(); pg.locator("#car-start").click(); pg.wait_for_selector("#car-go")
    d = state(pg)
    ok(d["career"]["name"] == "Nico" and d["cup"] and d["euro"]["runs"]["cl"], f"{club}: Pokal und Champions League angelegt")
    ok(len(d["career"]["academy"]["list"]) == 3 and any("Sommerfenster" in x for x in d["career"]["inbox"]) and any(x.startswith("📰") for x in d["career"]["inbox"]), "Nachwuchs da, Sommerfenster offen, andere Vereine handeln")
    # Sponsor, Training, Stadion, Jugend
    pg.locator('#car-sponsor [data-sponsor="erfolg"]').click()
    pg.locator("#car-tab-verein").click(); pg.locator("#car-train-jugend").click()
    ok("Sportmarke" in pg.locator("#car-sponsor").inner_text(), "Sponsor gewählt")
    m0 = state(pg)["career"]["money"]; pg.locator("#car-build").click(); c = state(pg)["career"]
    ok(c["stadium"] == 1 and c["money"] < m0 and c["train"] == "jugend", f"Stadion Stufe 1, Training Nachwuchs, Rest {c['money']}")
    youth = pg.locator("#car-youth [data-youth]").first.get_attribute("data-youth")
    pg.locator("#car-youth [data-promote]").first.click()
    d = state(pg); s = d["active"]["bl1"]; q = s["squads"][s["teams"].index(club)]
    ok(any(x["n"] == youth for x in q["p"]), f"{youth} hochgezogen")
    ok(pg.evaluate("() => document.querySelector('.lr-car-body').scrollWidth <= 390"), "Verein passt aufs Handy")
    pg.screenshot(path="car_v.png")
    # Verträge und Leihe
    pg.locator("#car-tab-kader").click()
    ok(pg.locator("#car-squad [data-contract]").count() >= 18, "Verträge im Kader")
    if has(pg, "#car-squad [data-extend]:not([disabled])"):
        man = pg.locator("#car-squad .lr-car-man").filter(has=pg.locator("[data-extend]:not([disabled])")).first
        n = man.get_attribute("data-player"); man.locator("[data-extend]").click()
        ok(state(pg)["career"]["contracts"][n] == 2028, f"{n} bis 2029 verlängert")
    if has(pg, "#car-squad [data-loanout]"):
        man = pg.locator("#car-squad .lr-car-man").filter(has=pg.locator("[data-loanout]")).first
        lent = man.get_attribute("data-player"); man.locator("[data-loanout]").click()
        c = state(pg)["career"]; ok(any(l["p"] == lent and l["kind"] == "out" for l in c["loans"]), f"{lent} verliehen")
    else: lent = None; print("     (kein Leihkandidat)")
    pg.locator("#car-tab-transfers").click(); pg.locator("#car-m-liga").select_option("bl2"); pg.locator("#car-m-only").check()
    loan = pg.locator(".lr-car-deal [data-loan]:not([disabled])").first
    borrowed = pg.locator(".lr-car-deal").filter(has=pg.locator("[data-loan]:not([disabled])")).first.get_attribute("data-player")
    loan.click(); loan.click() if False else pg.locator(f'.lr-car-deal[data-player="{borrowed}"] [data-loan]').click()
    c = state(pg)["career"]; ok(any(l["p"] == borrowed and l["kind"] == "in" for l in c["loans"]), f"{borrowed} ausgeliehen")
    pg.screenshot(path="car_t.png")
    # Unterbrechen und wechseln
    lineup(pg); pg.locator("#car-kickoff").click(); pg.wait_for_timeout(2600); pg.locator("#car-pause").click()
    m = state(pg)["career"]["live"]["upto"]
    ok(3 <= m <= 40 and "Unterbrochen" in pg.locator("#car-min").inner_text(), f"Unterbrochen in Minute {m}")
    ok(all(e["m"] <= m for e in state(pg)["career"]["live"]["events"]), "nichts aus der Zukunft")
    out = pg.locator('#car-pitch .lr-car-pl[data-out="0"]:not([disabled])').nth(2).get_attribute("data-player")
    inn = pg.locator('.lr-car-bank[data-out="0"]:not([disabled])').last.get_attribute("data-player")
    pg.locator(f'.lr-car-pl[data-player="{out}"]').click(); pg.locator(f'.lr-car-pl[data-player="{inn}"]').click()
    ok("WECHSEL 1/5" in pg.locator("#car-lineup").inner_text().upper(), "Wechsel während des Spiels")
    pg.locator("#car-tac-def").click(); fix(pg)
    pg.locator("#car-resume").click(); pg.locator("#car-skip").click()
    ok(pg.locator("#car-second").count() == 1 and pg.locator(f'.lr-car-pl[data-player="{out}"]').is_disabled(), "weiter bis zur Halbzeit; Ausgewechselter bleibt draußen")
    ok(pg.evaluate("() => document.querySelector('.lr-car-body').scrollWidth <= 390"), "Spiel passt aufs Handy")
    pg.screenshot(path="car_s.png")
    rest(pg)
    # ganze Saison
    kinds, titles = {"liga": 1}, []
    for step in range(30):
        for i in range(3):
            pg.locator("#car-tab-spiel").click()
            if has(pg, "#car-over"): break
            k, t = play(pg); kinds[k] = kinds.get(k, 0) + 1; titles.append(t)
        if has(pg, "#car-over"): break
        keep(pg)
    ok(has(pg, "#car-over"), f"Saison durchgespielt: {kinds}")
    ok(kinds.get("liga") == 34 and kinds.get("pokal", 0) >= 1 and kinds.get("euro", 0) >= 8, "34 Ligaspiele, Pokal und Europapokal selbst gespielt")
    d = state(pg); c = d["career"]
    ok(c["rated"] == "2026/27" and c["record"]["s"] + c["record"]["u"] + c["record"]["n"] == sum(kinds.values()), f"Saison bewertet, Bilanz {c['record']}")
    ok(any("Sportmarke (Sieg)" in f["text"] or "Sportmarke" in f["text"] for f in c["finance"]) or c["record"]["s"] == 0, "Sponsorgeld gebucht")
    pg.locator("#car-tab-buero").click(); print("    ", pg.locator("#car-over").inner_text().replace("\n", " | "))
    keep(pg)
    pg.locator("#car-newseason").click(); pg.locator("#car-newseason-yes").click(); pg.wait_for_timeout(3000)
    d = state(pg); c = d["career"]
    ok(c["season"] == "2027/28" and d["active"]["bl1"]["label"] == "2027/28", f"neue Saison, Ziel: {c['goal']['text']}")
    ok(c["review"]["season"] == "2026/27" and has(pg, "#car-review"), f"Rückblick: {c['review']}")
    ok(c["record"] == {"s": 0, "u": 0, "n": 0} and not c["loans"] and c["academy"]["season"] == "2027/28" and len(c["done"]) == 1, "Saisonwerte zurückgesetzt")
    at = [k for k, s in d["active"].items() if club in s["teams"]][0]; s = d["active"][at]; names = [x["n"] for x in s["squads"][s["teams"].index(club)]["p"]]
    ok(borrowed not in names and (lent is None or lent in names) and len(names) >= 15, f"Leihen beendet, Kader {len(names)}")
    ok(len(names) == len(set(names)), "keine doppelten Spieler")
    print("    ", "\n     ".join(c["inbox"][:6]))
    pg.locator("#car-review-ok").click(); ok(not has(pg, "#car-review"), "Rückblick geschlossen")
    for i in range(3): play(pg)
    ok(state(pg)["cup"]["label"] == "2027/28", "neuer Pokal in Saison 2")
    # zweiter Trainer
    pg.locator("#car-tab-laufbahn").click(); pg.locator("#car-new-slot").click(); pg.locator("#car-name").fill("Papa")
    pg.locator("#car-sec").select_option("de"); pg.locator("#car-lg").select_option(at)
    ok(club not in pg.locator("#car-club").inner_text(), "Verein von Nico ist vergeben")
    club2 = pg.locator("#car-club").input_value(); pg.locator("#car-start").click(); pg.wait_for_selector("#car-go")
    d = state(pg)
    ok(d["career"]["name"] == "Papa" and d["careers"][0]["name"] == "Nico", f"zwei Spielstände: {club2} und {club}")
    for i in range(5): play(pg)
    d = state(pg); s = d["active"][at]
    ni = s["teams"].index(club); 
    pg.locator("#car-slot").select_option("0"); d2 = state(pg)
    ok(d2["career"]["name"] == "Nico" and d2["career"]["club"] == club and len(d2["career"]["games"]) >= 3, "zurück zu Nico")
    pg.locator("#car-tab-spiel").click(); ok(has(pg, "#car-kickoff"), "Nico hat seine offenen Spiele noch selbst")
    pg.locator("#car-tab-laufbahn").click()
    t = pg.locator("#car-fame").inner_text(); ok("Nico" in t and "Papa" in t, "Ruhmeshalle zeigt beide")
    ok(pg.evaluate("() => document.querySelector('.lr-car-body').scrollWidth <= 390"), "Ruhmeshalle passt aufs Handy")
    pg.screenshot(path="car_f.png")
    pg.locator("#car-tab-laufbahn").click(); pg.locator("#car-quit").click(); pg.locator("#car-quit-yes").click(); d = state(pg)
    ok(d["career"]["name"] == "Papa" and not d["careers"] and d["careerFame"][0]["name"] == "Nico", "Nico beendet, kommt in die Ruhmeshalle")
    # England und MLS: Saisonwechsel
    for sec, lgid in (("en", "ch"), ("us", "usa1")):
        pg.locator("#car-tab-laufbahn").click(); pg.locator("#car-quit").click(); pg.locator("#car-quit-yes").click()
        pg.locator("#car-sec").select_option(sec); pg.locator("#car-lg").select_option(lgid); cl = pg.locator("#car-club").input_value()
        pg.locator("#car-start").click(); pg.wait_for_selector("#car-go")
        label = state(pg)["active"][lgid]["label"]
        kinds, titles = {}, []
        for step in range(24):
            for i in range(3):
                pg.locator("#car-tab-spiel").click()
                if has(pg, "#car-over"): break
                k, t = play(pg); kinds[k] = kinds.get(k, 0) + 1
            if has(pg, "#car-over"): break
            keep(pg)
        keep(pg)
        pg.locator("#car-newseason").click(); pg.locator("#car-newseason-yes").click(); pg.wait_for_timeout(2500)
        d = state(pg); c = d["career"]
        ok(c["season"] != label and c["review"]["club"] == cl, f"{sec}: {kinds} → {c['season']}, {c['review']}")
    ok(not perr, f"keine JS-Fehler {perr[:3]}")
    b.close()
print("Fehler:", errs)
