# Tabelle: Große Ansicht, Handy ohne abgeschnittene Spalten
import os, json
from playwright.sync_api import sync_playwright
D = "file://" + os.path.dirname(os.path.abspath(__file__)) + "/"
errs = []
def ok(c, m):
    print(("OK   " if c else "FEHLER ") + m)
    if not c: errs.append(m)
with sync_playwright() as p:
    b = p.chromium.launch(); perr = []
    pg = b.new_context(viewport={"width": 1300, "height": 900}).new_page()
    pg.on("pageerror", lambda e: perr.append(str(e)))
    pg.goto(D + "index.html#liga"); pg.wait_for_selector(".lr-tbl")
    pg.get_by_role("button", name="Spieltag simulieren").first.click(); pg.wait_for_timeout(400)
    pg.locator("#tbl-big-open").click(); pg.wait_for_selector("#tbl-big")
    ok(pg.locator("#tbl-big .lr-tbl-big tbody tr").count() == 18, "große Tabelle zeigt alle 18 Mannschaften")
    ok(pg.locator("#tbl-big .lr-form").count() >= 18 and pg.locator("#tbl-big th", has_text="Tore").is_visible() and pg.locator("#tbl-big th", has_text="Stk").is_visible(), "mit Form, Stärke und Toren")
    f_small = pg.evaluate("() => parseFloat(getComputedStyle(document.querySelector('.lr-grid .lr-tbl td.name')).fontSize)")
    f_big = pg.evaluate("() => parseFloat(getComputedStyle(document.querySelector('#tbl-big td.name')).fontSize)")
    ok(f_big >= 18 and f_small >= 14, f"Schrift in der großen Ansicht {f_big:.0f} px (normal {f_small:.0f} px)")
    pg.locator("#tbl-big .lr-k-chip", has_text="Heim").click(); pg.wait_for_timeout(200)
    ok(pg.locator("#tbl-big .lr-tbl-big tbody tr").count() == 18, "Heimtabelle in der großen Ansicht")
    pg.keyboard.press("Escape"); pg.wait_for_timeout(200)
    ok(pg.locator("#tbl-big").count() == 0, "Escape schließt")
    # Handy
    m = b.new_context(viewport={"width": 390, "height": 800}).new_page()
    m.on("pageerror", lambda e: perr.append(str(e)))
    m.goto(D + "index.html#liga"); m.wait_for_selector(".lr-tbl")
    sw = m.evaluate("() => [document.documentElement.scrollWidth, innerWidth]")
    ok(sw[0] <= sw[1] + 1, f"Handy: Seite läuft nicht seitlich über ({sw[0]} von {sw[1]} px)")
    r = m.evaluate("() => { const h = document.querySelector('.lr-grid .lr-tbl th.c-pkt').getBoundingClientRect(); return [Math.round(h.right), innerWidth]; }")
    ok(r[0] <= r[1], f"Handy: Spalte „Pkt“ ist sichtbar (rechter Rand {r[0]} von {r[1]} px)")
    m.locator("#tbl-big-open").click(); m.wait_for_selector("#tbl-big")
    ok(m.locator("#tbl-big .lr-tblbig-wrap").evaluate("e => e.scrollWidth >= e.clientWidth"), "Handy: große Tabelle lässt sich seitlich wischen")
    ok(not perr, f"keine JS-Fehler {perr[:2]}")
    b.close()
print("Fehler:", errs)
