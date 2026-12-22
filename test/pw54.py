# Historie: Statistik (Ewige Tabelle, Rekorde, Torjäger)
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
def state(pg):
    pg.wait_for_timeout(2000)
    return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1400, "height": 1000}).new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html"); pg.wait_for_selector(".lr-tab")
    pg.get_by_role("button", name="Historie").first.click(); pg.wait_for_selector("#hist-view-stats"); pg.locator("#hist-view-stats").click()
    ok("Noch keine abgeschlossene" in pg.locator("#hist-stats").inner_text(), "ohne Historie: Hinweis statt Statistik")
    pg.locator("#everything-open").click(); pg.wait_for_selector("#seasons-5"); pg.locator("#seasons-5").click()
    pg.wait_for_function("() => !document.querySelector('#everything-go')", timeout=120000)
    d = state(pg)
    bl1 = [h for h in d["history"] if h["leagueId"] == "bl1"]
    ok(len(bl1) == 5, f"5 Bundesliga-Saisons in der Historie")
    pg.get_by_role("button", name="Historie").first.click(); pg.wait_for_selector("#hist-view-stats"); pg.locator("#hist-view-stats").click(); pg.wait_for_selector("#hist-et")
    ok("5 Saisons in der Historie" in pg.locator("#hist-et-note").inner_text(), "Ewige Tabelle nennt die Zahl der Saisons")
    rows = pg.locator("#hist-et tbody tr")
    ok(rows.count() >= 18, f"Ewige Tabelle mit {rows.count()} Klubs")
    first = rows.first.locator(".name").inner_text().strip()
    exp = sum(r["pkt"] for h in bl1 for r in h["table"] if r["name"] == first)
    got = int(rows.first.locator("td.pkt").inner_text())
    ok(exp == got, f"Punkte von {first} stimmen mit der Summe der Saisons überein ({got} = {exp})")
    pts = [int(r.locator("td.pkt").inner_text()) for r in rows.all()[:10]]
    ok(pts == sorted(pts, reverse=True), "nach Punkten sortiert")
    rec = pg.locator("#hist-records").inner_text()
    ok("Meiste Punkte in einer Saison" in rec and "Beste Tordifferenz" in rec and "Größter Meistervorsprung" in rec, "Rekorde vorhanden")
    mx = max(r["pkt"] for h in bl1 for r in h["table"])
    ok(f"{mx} Punkte" in rec, f"Rekord „Meiste Punkte“ = {mx}")
    ok(pg.locator("#hist-scorers tbody tr").count() >= 5 and pg.locator("#hist-scorers-all tbody tr").count() >= 5, "Ewige Torjäger (Liga und alle Ligen)")
    best = max(((x["name"], sum(y["tore"] for h in bl1 for y in h["scorers"] if y["name"] == x["name"])) for h in bl1 for x in h["scorers"]), key=lambda t: t[1])
    ok(best[0] in pg.locator("#hist-scorers tbody tr").first.inner_text(), f"bester Torjäger: {best[0]} ({best[1]})")
    # verkürzte Einträge
    pg.locator("#everything-open").click(); pg.wait_for_selector("#seasons-20"); pg.locator("#seasons-20").click()
    pg.wait_for_function("() => !document.querySelector('#everything-go')", timeout=200000); pg.wait_for_timeout(1500)
    pg.get_by_role("button", name="Historie").first.click(); pg.wait_for_selector("#hist-view-stats"); pg.locator("#hist-view-stats").click(); pg.wait_for_selector("#hist-et")
    note = pg.locator("#hist-et-note").inner_text()
    ok("25 Saisons" in note and "alle zählen" in note, f"alle 25 Saisons zählen: {note}")
    sp = sum(int(r.locator("td").nth(3).inner_text()) for r in pg.locator("#hist-et tbody tr").all())
    st = json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
    base = st["eternalBase"]["bl1"]
    ok(base["saisons"] >= 15 and sum(c[1] for c in base["clubs"].values()) == base["saisons"] * 18 * 34, f"Basis: {base['saisons']} verkürzte Saisons aufsummiert")
    ok(0.9 * 25 * 612 <= sp <= 25 * 612, f"Spiele der angezeigten 30 Klubs ≈ 25 Saisons × 612 ({sp} von {25*612})")
    tit = sum(int((r.locator("td").nth(10).inner_text() or "0")) for r in pg.locator("#hist-et tbody tr").all())
    ok(tit == 25, f"25 Titel verteilt ({tit})")
    ok(pg.locator("#hist-et tbody tr").count() >= 18, "Ewige Tabelle auch mit verkürzten Einträgen")
    pg.get_by_role("button", name="Saisons", exact=True).click(); pg.wait_for_selector(".lr-hist-row")
    ok(pg.locator(".lr-hist-row").count() > 5, "Umschalten zurück zur Saisonliste")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
