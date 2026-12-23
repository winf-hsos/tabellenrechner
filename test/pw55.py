# Mein Verein
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1300, "height": 1000}).new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    pg.locator("#tab-home").click(); pg.wait_for_selector("#home-tab")
    ok(pg.locator("#home-empty").count() == 1, "ohne Favoriten: Hinweis")
    pg.fill("#home-q", "Bayern"); pg.wait_for_selector("#home-found")
    pg.locator("#home-found button", has_text="FC Bayern München").first.click(); pg.wait_for_selector(".lr-home-card")
    ok(pg.locator(".lr-home-card[data-club='FC Bayern München']").count() == 1, "Bayern als Lieblingsverein hinzugefügt")
    ok(pg.locator("#home-next").count() == 1 and pg.locator("#home-last").count() == 0, "nächstes Spiel da, noch kein letztes")
    pg.fill("#home-q", "Arsenal"); pg.wait_for_selector("#home-found"); pg.locator("#home-found button", has_text="Arsenal").first.click(); pg.wait_for_timeout(300)
    ok(pg.locator(".lr-home-card").count() == 2, "zweiter Verein aus England")
    pg.get_by_role("button", name="Bundesliga").first.click(); pg.get_by_role("button", name="Spieltag simulieren").first.click(); pg.wait_for_timeout(400)
    pg.locator("#tab-home").click(); pg.wait_for_selector("#home-tab")
    card = pg.locator(".lr-home-card[data-club='FC Bayern München']")
    ok(card.locator("#home-last").count() == 1 and card.locator("#home-report").count() == 1, "letztes Spiel mit Berichtsanfang")
    ok("Bayern" in card.locator("#home-report").inner_text() or "München" in card.locator("#home-report").inner_text(), "Bericht handelt vom Verein")
    ok(card.locator("#home-around tbody tr").count() == 5 and card.locator("#home-around tr[data-me='1']").count() == 1, "Tabelle im Umfeld: 5 Zeilen, eigener Verein markiert")
    card.locator("#home-next").click(); pg.wait_for_selector("#match-modal")
    ok("FC Bayern München" in pg.locator("#match-modal").inner_text(), "nächstes Spiel öffnet den Spielbericht")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    pg.reload(); pg.wait_for_selector(".lr-tab"); pg.locator("#tab-home").click(); pg.wait_for_selector("#home-tab")
    ok(pg.locator(".lr-home-card").count() == 2, "Favoriten bleiben nach dem Neuladen")
    # Titel nach Alles durchspielen
    pg.locator("#everything-open").click(); pg.wait_for_selector("#everything-go"); pg.locator("#everything-go").click(); pg.wait_for_timeout(3500)
    pg.locator("#tab-home").click(); pg.wait_for_selector("#home-tab")
    ok(pg.locator(".lr-home-card").count() == 2, "nach dem Saisonwechsel noch beide Vereine")
    pg.locator(".lr-home-card").first.get_by_role("button", name="entfernen").click(); pg.wait_for_timeout(300)
    ok(pg.locator(".lr-home-card").count() == 1, "Verein entfernt")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
