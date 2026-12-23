# Deutscher Unterbau: 5 Regionalligen + Oberligen, Auswahl, Zonen, Migration alter Stände, Saisonwechsel
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
RL = ["rl_n", "rl_no", "rl_w", "rl_sw", "rl_by"]
OL = []
def state(pg): return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
SIM_REST = """async () => { const w = () => new Promise(r => setTimeout(r, 0));
  for (const d of [...document.querySelectorAll('.lr-dot')]) { d.click(); await w();
    if (![...document.querySelectorAll('.lr-game input')].some(i => i.value === '')) continue;
    [...document.querySelectorAll('button')].find(b => b.textContent.trim() === 'Spieltag simulieren').click(); await w(); } }"""

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1300, "height": 900})
    pg = ctx.new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    tabs = pg.locator(".lr-tabs .lr-tab").all_inner_texts()
    ok(not any(t.strip() in ("4. Liga", "5. Liga") for t in tabs), "keine 4./5. Liga")
    ok(pg.locator("#tab-rl").count() == 0 and pg.locator("#tab-ol").count() == 0, "Regionalligen und Oberligen nicht sichtbar")
    pg.get_by_role("button", name="Spieltag simulieren").first.click(); pg.wait_for_timeout(700)
    d = state(pg)
    for i in RL:
        ok(len(d["active"][i]["teams"]) == 18, f"{i}: 18 Klubs")
    alle = [t for i in ["bl1", "bl2", "bl3"] + RL + OL for t in d["active"][i]["teams"]]
    ok(len(alle) == len(set(alle)), f"{len(alle)} Klubs, keine doppelt")
    ok(not any(t.endswith(" II") and t in d["active"][i]["teams"] for i in RL + OL for t in alle), "keine Reservemannschaften im Unterbau")
    # Kader: echte Kader für Regionalliga-Klubs
    ok(all(len(q["p"]) >= 16 for i in RL + OL for q in d["active"][i]["squads"]), "alle Unterbau-Kader mit mind. 16 Spielern")
    ok(len({x["n"] for i in RL + OL for q in d["active"][i]["squads"] for x in q["p"]}) == sum(len(q["p"]) for i in RL + OL for q in d["active"][i]["squads"]), "Spielernamen im Unterbau eindeutig")
    # Historie/Kalender/Torjäger/Vereine rendern
    for t in ["Torjäger", "Kalender", "Vereine", "Nachrichten"]:
        pg.locator(".lr-tabs .lr-tab", has_text=t).first.click(); pg.wait_for_timeout(200)
        ok(len(pg.locator("body").inner_text()) > 400, f"{t} rendert")
    ok("Regionalliga" not in pg.locator("body").inner_text(), "Vereine/Seite nennen keine Regionalliga")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    # Zwei Saisonwechsel über den Knopf
    sizes = [len(d["active"][i]["teams"]) for i in ["bl1", "bl2", "bl3"] + RL + OL]
    for k in range(2):
        pg.locator("#playall-open").click(); pg.locator("#playall-go").click(); pg.wait_for_timeout(5000)
        d2 = state(pg)
        s2 = [len(d2["active"][i]["teams"]) for i in ["bl1", "bl2", "bl3"] + RL + OL]
        a2 = [t for i in ["bl1", "bl2", "bl3"] + RL + OL for t in d2["active"][i]["teams"]]
        ok(s2 == sizes and len(set(a2)) == len(a2), f"Saisonwechsel {k+1}: Größen gleich, keine Doppelten (Label {d2['active']['rl_n']['label']})")
    ok(len([h for h in d2["history"] if h["type"] == "league"]) == 6, "Historie: 6 Ligatabellen (nur Bundesliga bis 3. Liga) aus zwei Saisonen")
    b.close()

    # Migration: alter Stand mit 4./5. Liga und Regionalliga-Topf
    b = p.chromium.launch()
    old = open(os.path.dirname(os.path.abspath(__file__)) + "/v12-state.json").read()
    ctx = b.new_context(viewport={"width": 1300, "height": 900})
    ctx.add_init_script("localStorage.getItem('ligarechner:v2')||localStorage.setItem('ligarechner:v2'," + json.dumps(old) + ")")
    pg = ctx.new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab"); pg.wait_for_timeout(500)
    pg.get_by_role("button", name="Spieltag simulieren").first.click(); pg.wait_for_timeout(900)
    m = state(pg)
    ok(all(i in m["active"] for i in ["bl1", "bl2", "bl3"] + RL + OL), "alter Stand: alle neuen Ligen angelegt")
    am = [t for i in ["bl1", "bl2", "bl3"] + RL + OL for t in m["active"][i]["teams"]]
    ok(len(am) == len(set(am)), f"alter Stand: keine Doppelten ({len(am)} Klubs)")
    ok(m.get("legacyLower") and m["legacyLower"].get("bl4") and m["legacyLower"].get("bl5"), "alter Stand: frühere 4./5. Liga bleibt aufbewahrt")
    ok(m["active"]["bl1"]["teams"] == json.loads(old)["active"]["bl1"]["teams"], "alter Stand: Bundesliga unverändert")
    ok(not perr, f"alter Stand: keine JS-Fehler {perr[:2]}")
    b.close()
    # Aufsteiger selbst wählen
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1300, "height": 900}).new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    pg.get_by_role("button", name="Spieltag simulieren").first.click(); pg.wait_for_timeout(700)
    for t in ["Bundesliga", "2. Bundesliga", "3. Liga"]:
        pg.locator(".lr-tabs .lr-tab", has_text=t).first.click(); pg.evaluate(SIM_REST); pg.wait_for_timeout(200)
    pg.locator(".lr-tabs .lr-tab", has_text="Historie").click()
    pg.get_by_role("button", name="Alle Ligen abschließen").click(); pg.wait_for_selector("select[aria-label='Aufsteiger 1']")
    ok(pg.locator("select[aria-label^='Aufsteiger']").count() == 4, "Dialog: vier Aufsteiger-Auswahlen")
    opts = pg.locator("select[aria-label='Aufsteiger 1'] option").all_inner_texts()
    ok(len(opts) == 90, f"alle 90 Regionalligisten wählbar ({len(opts)})")
    vorher = pg.locator("select[aria-label='Aufsteiger 1']").input_value()
    wahl = pg.locator("select[aria-label='Aufsteiger 1'] option").nth(1).get_attribute("value")  # Platz 2 der ersten Regionalliga
    pg.select_option("select[aria-label='Aufsteiger 1']", wahl)
    pg.select_option("select[aria-label='Aufsteiger 2']", wahl)
    ok(pg.get_by_role("button", name="Abschließen und neu besetzen").is_disabled(), "doppelte Auswahl sperrt den Knopf")
    pg.select_option("select[aria-label='Aufsteiger 2']", pg.locator("select[aria-label='Aufsteiger 2'] option").nth(19).get_attribute("value"))
    gew = [pg.locator(f"select[aria-label='Aufsteiger {i}']").input_value() for i in (1, 2, 3, 4)]
    pg.get_by_role("button", name="Abschließen und neu besetzen").click(); pg.wait_for_timeout(1200)
    n = state(pg)
    ok(all(t in n["active"]["bl3"]["teams"] for t in gew), f"gewählte Aufsteiger spielen in der 3. Liga: {gew}")
    ok([len(n["active"][i]["teams"]) for i in ["bl3"] + RL] == [20, 18, 18, 18, 18, 18], "Ligagrößen bleiben gleich")
    al = [t for i in ["bl1", "bl2", "bl3"] + RL for t in n["active"][i]["teams"]]
    ok(len(al) == len(set(al)), "keine Doppelten")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
