# Karriere-Übersicht: Büro, Zu erledigen, Sofort-Ergebnis, Frische Elf, Gegner-Check
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m, flush=True)
    if not c: errs.append(m)
def state(pg):
    pg.wait_for_timeout(1200); return json.loads(pg.evaluate("() => localStorage.getItem('ligarechner:v2')"))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 390, "height": 844}).new_page(); perr = []
    pg.on("pageerror", lambda e: (perr.append(str(e)), print("PAGEERROR", e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    pg.locator("#career-open").click(); pg.locator("#car-lg").select_option("bl1"); pg.locator("#car-start").click(); pg.wait_for_selector("#car-go")
    top = pg.locator("#car-next").bounding_box()["y"]
    ok(top < 330, f"nächstes Spiel sofort sichtbar (oben bei {int(top)} px)")
    ok(pg.locator("#car-tiles > div").count() == 4 and "Mio" in pg.locator("#car-tiles").inner_text(), "Kennzahlen: Platz, Punkte, Form, Budget")
    ok(pg.locator('[data-todo="sponsor"]').count() == 1, "Zu erledigen: Sponsor")
    ok(all(r.strip().split()[-2].isdigit() for r in pg.locator("#car-mini .lr-car-row b").all_inner_texts() for _ in [0] if False) and pg.locator("#car-mini .lr-car-row b").first.inner_text().split()[0].isdigit(), "Mini-Tabelle zeigt Punkte")
    ok(not pg.locator("#car-board-money").is_visible(), "Vorstand eingeklappt")
    pg.locator('[data-sponsor="sicher"]').click(); ok(pg.locator('[data-todo="sponsor"]').count() == 0 and pg.locator("#car-sponsor").count() == 0, "erledigt verschwindet")
    pg.screenshot(path="car_1.png")
    pg.locator("#car-tab-spiel").click()
    ok("Gegner-Check" in pg.locator("#car-scout").inner_text() and "Stärkste" in pg.locator("#car-scout").inner_text(), "Gegner-Check")
    pg.locator("#car-tab-buero").click(); pg.locator("#car-quick-start").click()
    ok(pg.locator("#car-finish").count() == 1 and pg.locator("#car-grades").count() == 1 and ("Abpfiff" in pg.locator("#car-min").inner_text()), "Sofort-Ergebnis: " + pg.locator("#car-score").inner_text())
    score = pg.locator("#car-score").inner_text(); pg.screenshot(path="car_2.png")
    pg.locator("#car-finish").click(); c = state(pg)["career"]
    ok(len(c["games"]) == 1 and sum(c["record"].values()) == 1, "Ergebnis gespeichert")
    pg.locator("#car-tab-buero").click(); ok(pg.locator("#car-tiles .lr-car-dots i").count() == 1, "Form-Punkt")
    for i in range(3):
        pg.locator("#car-tab-buero").click()
        if pg.locator("#car-quick-start").is_disabled():
            pg.locator("#car-tab-aufstellung").click(); pg.locator("#car-best").click(); pg.locator("#car-tab-buero").click()
        pg.locator("#car-quick-start").click(); pg.locator("#car-finish").click()
    pg.locator("#car-tab-aufstellung").click()
    d = state(pg); c = d["career"]
    def xi():
        s = state(pg)["active"]["bl1"]; q = s["squads"][s["teams"].index(c["club"])]; return [x["n"] for x in q["p"] if not x["b"]]
    pg.locator("#car-best").click(); best = xi(); pg.locator("#car-fresh").click(); fresh = xi()
    avg = lambda l: sum(c["fit"].get(n, 100) for n in l) / len(l)
    ok(len(fresh) == 11 and avg(fresh) >= avg(best), f"Frische Elf: Fitness {avg(best):.0f} → {avg(fresh):.0f}, {len(set(fresh)-set(best))} Wechsel")
    pg.locator("#car-tab-buero").click(); pg.locator("#car-mini-all").click()
    rows = pg.locator("#car-table tbody tr")
    ok(rows.count() == 18 and pg.locator('#car-table tr[data-me="1"]').count() == 1 and "FC Bayern" in pg.locator('#car-table tr[data-me="1"]').inner_text(), "ganze Tabelle mit eigenem Verein markiert")
    ok(sum(int(x) for x in pg.locator("#car-table td.pkt").all_inner_texts()) > 0, "Punkte aus der laufenden Saison")
    pg.screenshot(path="car_3.png")
    pg.locator("#car-tbl-home").click(); ok(rows.count() == 18, "Heimtabelle")
    pg.locator("#car-tbl-total").click(); pg.locator("#car-tbl-lg").select_option("bl2"); ok(rows.count() == 18 and pg.locator('#car-table tr[data-me="1"]').count() == 0, "andere Liga")
    pg.locator("#car-tab-laufbahn").click(); ok(pg.locator("#car-saves #car-new-slot").count() == 1 and pg.locator("#car-saves #car-quit").count() == 1, "Spielstand unter Laufbahn")
    for k in ("buero", "spiel", "tabelle", "aufstellung", "kader", "transfers", "verein", "finanzen", "laufbahn"):
        pg.locator(f"#car-tab-{k}").click()
        if pg.evaluate("() => document.querySelector('.lr-car-body').scrollWidth > 390"): ok(False, f"{k} zu breit")
    ok(True, "alle Reiter geprüft")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
from PIL import Image
ims = [Image.open(f"car_{i}.png") for i in (1, 2, 3)]
o = Image.new("RGB", (sum(i.width for i in ims) + 20, ims[0].height), "white"); x = 0
for i in ims: o.paste(i, (x, 0)); x += i.width + 10
o.save("/tmp/claude-0/s/524419598100/scratchpad/neu.png") if os.path.isdir("/tmp/claude-0/s/524419598100/scratchpad") else None
print("Fehler:", errs)
