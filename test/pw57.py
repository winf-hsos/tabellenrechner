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
ALL = ("bl1", "bl2", "bl3", "pl", "ll", "sa", "fl1", "nl1")
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1300, "height": 1000}).new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    pg.get_by_role("button", name="Spieltag simulieren").first.click(); d0 = state(pg)
    names0 = sorted(p["n"] for id in ALL for q in d0["active"][id]["squads"] for p in q["p"])
    sizes0 = [len(q["p"]) for q in d0["active"]["bl1"]["squads"]]
    pg.locator("#newstr-open").click(); pg.wait_for_selector("#transfer-go")
    pg.locator("#transfer-go").click(); pg.wait_for_selector("#transfer-result")
    txt = pg.locator("#transfer-result").inner_text(); print(txt)
    ok("Wechsel" in txt and "Nachwuchs" in txt, "Dialog meldet Wechsel und Nachwuchs")
    ok(pg.locator("#transfer-log .lr-k-row").count() >= 20, f"Liste zeigt {pg.locator('#transfer-log .lr-k-row').count()} Wechsel/Nachwuchsspieler")
    ok("→" in pg.locator("#transfer-log").inner_text(), "Liste nennt Abgabe- und Zielverein")
    ok(pg.locator("#transfer-intl .lr-k-row").count() >= 10, f"{pg.locator('#transfer-intl .lr-k-row').count()} internationale Wechsel in der Liste")
    pg.keyboard.press("Escape")
    d1 = state(pg)
    all0 = {p["n"]: p for id in ALL for q in d0["active"][id]["squads"] for p in q["p"]}
    all1 = [p for id in ALL for q in d1["active"][id]["squads"] for p in q["p"]]
    n1 = [p["n"] for p in all1]
    ok(len(n1) == len(set(n1)), "Spielernamen bleiben eindeutig")
    gone = [n for n in all0 if n not in set(n1)]
    ok(len(gone) <= 150, f"nur wenige Abgänge ({len(gone)})")
    diffs = [p["s"] - all0[p["n"]]["s"] for p in all1 if p["n"] in all0]
    ok(max(diffs) <= 2 and min(diffs) >= -3, f"Entwicklung langsam: {min(diffs)} bis +{max(diffs)}")
    ok(sum(1 for x in diffs if x >= 2) < len(diffs) * 0.2, "nur wenige Spieler legen +2 zu")
    zug = {m["name"] for m in d1["transferLog"][0]["moves"]}
    young = [p for p in all1 if p["n"] not in all0 and p["n"] not in zug and p.get("a", 99) <= 19]
    ok(len(young) >= 100 and all(p["a"] <= 19 and p["s"] <= 70 for p in young), f"{len(young)} neue Nachwuchsspieler (Alter ≤ 19)")
    ok(all(15 <= len(q["p"]) <= 25 for id in ALL for q in d1["active"][id]["squads"]), "Kader 15–25")
    lg = d1["transferLog"][0]; cs = {}
    for id in ALL:
        for q in d1["active"][id]["squads"]:
            for pl in q["p"]: cs[pl["n"]] = id
    mv = [m for m in lg["moves"] if m.get("intl")]
    ok(len(mv) >= 10 and all(m["fromId"] != m["id"] for m in mv), f"{len(mv)} internationale Wechsel, Quell- und Ziel-Liga verschieden")
    ok(all(cs.get(m["name"]) == m["id"] for m in mv if m["id"] in ALL), "Spieler stehen tatsächlich im Kader der Ziel-Liga")
    ok(len(d1["transferLog"]) == 1 and d1["transferLog"][0]["counts"]["moves"] > 10, "Transferfenster im Stand gespeichert")
    st0 = d0["active"]["bl1"]["strengths"]; st1 = d1["active"]["bl1"]["strengths"]
    ok(max(abs(a - b) for a, b in zip(st0, st1)) <= 8, "Teamstärken ändern sich nur leicht")
    # Kader zeigt Alter und Nachwuchs
    pg.locator(".lr-tbl .lr-tl").first.click(); pg.wait_for_selector("#club-modal")
    pg.locator(".lr-k-tab", has_text="Kader").click(); pg.wait_for_selector("#club-squad")
    ok(pg.locator("#club-youth .lr-k-row").count() >= 1 and pg.locator(".lr-age").count() >= 15, "Vereinsseite: Alter und Nachwuchs-Kasten")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    # erneut öffnen: Liste bleibt sichtbar
    pg.locator("#newstr-open").click(); pg.wait_for_selector("#transfer-log")
    ok("Letztes Transferfenster" in pg.locator("#transfer-result").inner_text(), "Liste auch beim erneuten Öffnen")
    pg.keyboard.press("Escape")
    ok(pg.locator("#undo-open").count() == 1, "Rückgängig-Punkt angelegt")
    pg.locator("#undo-open").click(); pg.wait_for_selector("#undo-go"); pg.locator("#undo-go").click()
    d2 = state(pg)
    ok(d2["active"]["bl1"]["strengths"] == st0, "Rückgängig stellt die alten Stärken wieder her")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
