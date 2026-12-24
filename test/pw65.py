# Karriere: Budget, Transfers, Finanzen
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
def state(pg):
    pg.wait_for_timeout(900); return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
def squad(d, lg, club):
    s = d["active"][lg]; return s["squads"][s["teams"].index(club)]
def play(pg):
    pg.locator("#car-tab-aufstellung").click(); pg.locator("#car-best").click()
    pg.locator("#car-tab-spiel").click(); pg.locator("#car-kickoff").click(); pg.locator("#car-skip").click()
    if pg.locator("#car-second").is_disabled(): return False
    pg.locator("#car-second").click(); pg.locator("#car-skip").click(); pg.locator("#car-finish").click(); pg.wait_for_timeout(60); return True
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 390, "height": 850}).new_page(); perr = []
    pg.on("pageerror", lambda e: (perr.append(str(e)), print("PAGEERROR", e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    pg.locator("#career-open").click(); pg.locator("#car-sec").select_option("de"); pg.locator("#car-lg").select_option("bl1")
    club = pg.locator("#car-club").input_value(); pg.locator("#car-start").click(); pg.wait_for_selector("#car-go")
    m0 = state(pg)["career"]["money"]; ok(m0 > 10, f"Startbudget {club}: {m0} Mio")
    for _ in range(3):
        if play(pg): break
    d = state(pg); c = d["career"]
    ok(len(c["finance"]) >= 2 and any("Gehälter" in f["text"] for f in c["finance"]) and abs(c["money"] - m0 - sum(f["amount"] for f in c["finance"])) < 0.05, f"Buchungen: {[(f['text'], f['amount']) for f in c['finance']]}")
    pg.locator("#car-tab-finanzen").click()
    ok("Budget" in pg.locator("#car-finance").inner_text() and pg.locator("#car-bookings .lr-car-row").count() == len(c["finance"]), "Finanzen zeigen Budget und Buchungen")
    # Kaufen: aus der 2. Bundesliga
    pg.locator("#car-tab-transfers").click(); pg.locator("#car-m-liga").select_option("bl2"); pg.locator("#car-m-only").check()
    ok(pg.locator(".lr-car-deal").count() > 5, "Markt zeigt Spieler")
    ok(pg.evaluate("() => document.querySelector('.lr-car-body').scrollWidth <= 390"), "Transfermarkt passt aufs Handy")
    pg.screenshot(path="car_t.png")
    card = pg.locator(".lr-car-deal").first; name = card.get_attribute("data-player")
    before = state(pg); seller = [t for t, q in zip(before["active"]["bl2"]["teams"], before["active"]["bl2"]["squads"]) if any(x["n"] == name for x in q["p"])][0]
    xi0 = sorted(x["n"] for x in squad(before, "bl1", club)["p"] if not x["b"])
    hist = lambda d: {lg: {k: (r.get("cards"), r.get("inj")) for k, r in d["active"][lg]["results"].items()} for lg in ("bl1", "bl2")}
    card.locator("[data-buy]").click(); ok(card.locator("[data-buy]").inner_text().strip() == "Sicher?", "Rückfrage vor dem Kauf"); card.locator("[data-buy]").click()
    d = state(pg)
    q = squad(d, "bl1", club); ok(any(x["n"] == name and x["b"] for x in q["p"]) and not any(x["n"] == name for x in squad(d, "bl2", seller)["p"]), f"{name} von {seller} gekauft, sitzt auf der Bank")
    ok(sorted(x["n"] for x in q["p"] if not x["b"]) == xi0, "eigene Aufstellung bleibt")
    ok(d["career"]["money"] < before["career"]["money"] and d["career"]["finance"][0]["text"].startswith("Ablöse"), f"Ablöse bezahlt, Rest {d['career']['money']}")
    frozen = [r for r in d["active"]["bl2"]["results"].values() if "cards" in r]
    sidx = d["active"]["bl2"]["teams"].index(seller)
    ok(all(isinstance(r.get("inj"), list) for r in frozen), f"alte Spiele festgeschrieben ({len(frozen)} beim Verkäufer)")
    def own_hist(d):
        # nur das eigene Spiel (das aus dem Ticker: enthält die eigene Elf-Seite und den eigenen Gegner)
        import itertools
        g = d["career"]["games"][0]; se = d["active"]["bl1"]
        side = "h" if g["home"] else "a"; mine = g["mg"], g["og"]
        hg, ag = mine if g["home"] else mine[::-1]
        names = {x["n"] for x in squad(d, "bl1", club)["p"]} | {name}
        return [r for r in se["results"].values() if r["h"] == str(hg) and r["a"] == str(ag) and len(set(r.get("xi", {}).get(side, [])) & names) >= 9]
    h1 = own_hist(d); ok(len(h1) == 1 and isinstance(h1[0]["inj"], list), "eigenes altes Spiel mit Karten und Verletzten festgeschrieben")
    # Verkaufen
    pg.locator("#car-market-verkaufen").click()
    row = pg.locator(f'.lr-car-deal[data-player="{name}"]'); btn = row.locator("[data-sell]")
    money = state(pg)["career"]["money"]
    ok(btn.is_enabled(), "Verkaufen möglich: " + btn.inner_text()); btn.click(); btn.click()
    d = state(pg)
    ok(not any(x["n"] == name for x in squad(d, "bl1", club)["p"]) and d["career"]["money"] > money, f"verkauft, Budget {money} → {d['career']['money']}")
    ok([(r["cards"], r["inj"]) for r in own_hist(d)] == [(r["cards"], r["inj"]) for r in h1], "Verkauf ändert das alte Spiel nicht")
    # Stammspieler verkaufen: Elf bleibt vollständig
    starter = [x for x in squad(d, "bl1", club)["p"] if not x["b"] and x["p"] != "TW"][0]["n"]
    btn = pg.locator(f'.lr-car-deal[data-player="{starter}"] [data-sell]')
    if btn.is_enabled():
        btn.click(); btn.click(); d = state(pg)
        ok(len([x for x in squad(d, "bl1", club)["p"] if not x["b"]]) == 11, f"Stammspieler {starter} verkauft, Elf rückt nach")
    # Angebot annehmen
    pl = [x for x in squad(d, "bl1", club)["p"] if x["b"] and x["p"] != "TW"][0]["n"]
    d["career"]["offer"] = {"p": pl, "club": d["active"]["bl1"]["teams"][-1] if d["active"]["bl1"]["teams"][-1] != club else d["active"]["bl1"]["teams"][0], "sum": 12.5}
    pg.locator("#car-close").click(); pg.wait_for_timeout(1500)
    pg.add_init_script("if (!sessionStorage.getItem('x')) { sessionStorage.setItem('x', '1'); localStorage.setItem('ligarechner:v2', " + json.dumps(json.dumps(d)) + "); }"); pg.reload(); pg.wait_for_selector(".lr-tab")
    pg.locator("#career-open").click(); pg.locator("#car-tab-transfers").click()
    ok(pl in pg.locator("#car-offer").inner_text(), "Angebot wird angezeigt")
    money = d["career"]["money"]; pg.locator("#car-offer-yes").click(); d2 = state(pg)
    ok(abs(d2["career"]["money"] - money - 12.5) < 0.01 and d2["career"]["offer"] is None, "Angebot angenommen")
    # alte Karriere ohne Budget
    for k in ("money", "base", "finance", "offer"): d2["career"].pop(k, None)
    pg.locator("#car-close").click(); pg.wait_for_timeout(1500)
    pg2 = b.new_context().new_page(); pg2.on("pageerror", lambda e: perr.append(str(e)))
    pg2.add_init_script("if (!sessionStorage.getItem('x')) { sessionStorage.setItem('x', '1'); localStorage.setItem('ligarechner:v2', " + json.dumps(json.dumps(d2)) + "); }")
    pg2.goto(D + "index.html#liga"); pg2.wait_for_selector(".lr-tab"); pg2.locator("#career-open").click(); pg2.locator("#car-tab-finanzen").click()
    ok(state(pg2)["career"]["money"] > 0 and pg2.locator("#car-finance").count() == 1, "alte Karriere bekommt ein Budget")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
