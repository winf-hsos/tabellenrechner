# Spielerfotos: Wikimedia-Bild oder Initialen
import os, base64
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg==")
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); perr = []; asked = []
    def run(serve):
        pg = b.new_context(viewport={"width": 390, "height": 850}).new_page(); pg.on("pageerror", lambda e: perr.append(str(e)))
        def route(r):
            asked.append(r.request.url)
            r.fulfill(body=PNG, content_type="image/png") if serve else r.abort()
        pg.route("https://upload.wikimedia.org/**", route); pg.route("https://ratings-images-prod.pulse.ea.com/**", route)
        pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab"); pg.locator("#career-open").click()
        pg.locator("#car-sec").select_option("de"); pg.locator("#car-lg").select_option("bl1"); pg.locator("#car-club").select_option("FC Bayern München")
        pg.locator("#car-start").click(); pg.wait_for_selector("#car-go"); pg.locator("#car-tab-aufstellung").click(); pg.wait_for_timeout(800)
        return pg
    pg = run(True)
    ok(pg.locator("#car-pitch img.lr-pic").count() >= 6 and pg.locator("#car-pitch .lr-pic").count() == 11, f"Fotos auf dem Spielfeld: {pg.locator('#car-pitch img.lr-pic').count()} von 11")
    ok(asked and all(("/wikipedia/commons/thumb/" in u and "/120px-" in u) or "/player-portraits/p" in u for u in asked) and any("ea.com" in u for u in asked), "Adressen bei Wikimedia und EA")
    pg.screenshot(path="car_f.png")
    pg.locator("#car-tab-kader").click(); ok(pg.locator("#car-squad .lr-pic").count() >= 18, "Fotos im Kader")
    pg.locator("#car-tab-transfers").click(); ok(pg.locator(".lr-car-deal .lr-pic").count() > 5 and pg.evaluate("() => document.querySelector('.lr-car-body').scrollWidth <= 390"), "Fotos im Transfermarkt, passt aufs Handy")
    pg.locator("#car-close").click()
    pg.locator(".lr-tbl .lr-tl", has_text="FC Bayern").first.click(); pg.wait_for_selector("#club-modal")
    pg.locator(".lr-k-tab", has_text="Kader").click(); ok(pg.locator("#club-modal .lr-pic").count() >= 18, "Fotos auf der Vereinsseite")
    pg.locator("#club-modal .lr-tl", has_text="Harry Kane").first.click(); pg.wait_for_selector("#player-modal")
    ok(pg.locator("#player-modal img.lr-pic").count() == 1 and "commons.wikimedia.org/wiki/File:" in pg.locator("#pi-foto").get_attribute("href"), "Spielerseite mit Foto und Quelle")
    pg = run(False)
    ok(pg.locator("#car-pitch img.lr-pic").count() == 0 and pg.locator("#car-pitch span.lr-pic").count() == 11, "ohne Netz: Initialen")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
