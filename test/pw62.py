# Neue Länder, Ligalogos, Flaggen, Torjubel im Liveticker
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_context(viewport={"width": 1300, "height": 900}).new_page(); perr = []
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tab")
    ok(pg.locator(".lr-tab img.lr-llogo").count() == 3, "Ligalogos an den drei deutschen Reitern")
    ok(pg.locator("#sec-de .lr-flag img").count() == 1, "Flagge als Bild")
    for k in ("us", "ksa", "br", "ar", "mx", "jp", "gr", "se", "au", "co", "chl", "cn", "nor", "rus", "rsa", "uru", "par", "per", "ecu", "bol", "crc", "gua", "pol", "cze", "cro", "srb", "ukr", "rou", "hun", "kor", "isr", "bul"):
        pg.locator("#sec-more").select_option(k); pg.wait_for_timeout(200)
        n = pg.locator(".lr-tbl tbody tr").count()
        ok(pg.locator(".lr-tab img.lr-llogo").count() == 1 and pg.locator("#sec-more-flag img").count() == 1 and pg.locator(".lr-tbl tbody tr img.lr-logo").count() == n >= 10
           and pg.locator(f"#tab-{k}euro").count() == 0, f"{k}: {n} Klubs mit Logo, Ligalogo, Flagge, ohne Europa-Reiter")
    pg.locator("#sec-nt").click(); pg.locator("#tab-nations").click(); pg.wait_for_timeout(300)
    ok(pg.locator(".lr-flag img").count() >= 68, "Länderspiele: alle Nationen mit Flaggenbild")
    pg.locator("#sec-de").click(); pg.wait_for_timeout(200); pg.locator(".lr-tab", has_text="Bundesliga").first.click()
    pg.locator(".lr-dot").nth(20).click(); pg.locator("#ticker-open").click(); pg.wait_for_selector("#ticker-start")
    ok(pg.locator("#ticker-sound").inner_text().endswith("Ton an"), "Ton ist an")
    pg.locator("#ticker-start").click()
    pg.locator('#ticker [data-act="hp"]').first.click(); pg.wait_for_selector("#ticker-jubel")
    t = pg.locator("#ticker-jubel").inner_text(); print(t.replace("\n", " | "))
    ok("TOOOR" in t and "1:0" in t and "Minute" in t and pg.locator("#ticker-jubel img.lr-logo").count() == 1, "Torjubel mit Logo, Stand, Schütze")
    pg.locator('#ticker [data-act="ap"]').first.click(); pg.wait_for_timeout(100)
    ok("1:1" in pg.locator("#ticker-jubel").inner_text(), "zweites Tor ist trotz Jubel sofort eintragbar")
    pg.wait_for_timeout(2900); ok(pg.locator("#ticker-jubel").count() == 0, "Jubel verschwindet von selbst")
    pg.locator("#ticker-sound").click(); ok("aus" in pg.locator("#ticker-sound").inner_text(), "Ton abschaltbar")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
