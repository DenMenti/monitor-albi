"""Esplora l'indice Urbi: clic sulla voce Determinazioni e cosa compare dopo (solo diagnosi)."""
import json, os, re, threading
from playwright.sync_api import sync_playwright
import motore
OUT = "_sonda"; os.makedirs(OUT, exist_ok=True)
m = motore.Motore(print, lambda *a: None, threading.Event())
U = {"sedico": "https://cloud.urbi.it/urbi/progs/urp/ur1ME001.sto?DB_NAME=n1201705&w3cbt=S",
     "gardone": "https://servizi.comune.gardonevaltrompia.bs.it/urbi/progs/urp/ur1ME002.sto?DB_NAME=n120037"}
with sync_playwright() as p:
    b = m._avvia(p)
    for n, u in U.items():
        ctx = m._contesto(b); pg = ctx.new_page(); log = []
        pg.on("framenavigated", lambda f: log.append("NAV " + f.url))
        pg.on("request", lambda r: log.append("REQ " + r.method + " " + r.url[:160]) if r.resource_type in ("document", "xhr", "fetch") else None)
        pg.goto(u, wait_until="domcontentloaded", timeout=45000); pg.wait_for_timeout(6000); m._chiudi_cookie(pg)
        a = pg.locator("li[data-w3cbt-treeview-item-type='0'] a", has_text=re.compile(r"determin", re.I)).first
        log.append("TROVATO " + str(a.count()) + " " + (a.inner_text() if a.count() else ""))
        try:
            a.click(timeout=8000)
        except Exception as e:
            log.append("CLIC ERR " + str(e)[:200])
        pg.wait_for_timeout(5000)
        f0 = "|".join(r["text"][:60] for r in m._righe_pagina(pg)[:2])
        idx = pg.evaluate(motore.JS_SUCCESSIVA, "a, button, [role=button]")
        log.append(f"SUCC idx={idx}")
        if idx >= 0:
            log.append("SUCC html=" + pg.evaluate("([s,i]) => document.querySelectorAll(s)[i].outerHTML.slice(0,400)", ["a, button, [role=button]", idx]))
        ok = m._successiva(pg)
        for t in (2, 6, 15):
            pg.wait_for_timeout(t * 1000)
            f1 = "|".join(r["text"][:60] for r in m._righe_pagina(pg)[:2])
            log.append(f"dopo {t}s ok={ok} cambiato={f1 != f0} url={pg.url} prima={f0[:70]} ora={f1[:70]}")
        pg.screenshot(path=f"{OUT}/urbi_{n}_succ.jpg", quality=50, type="jpeg", full_page=True)
        json.dump(log, open(f"{OUT}/urbi_{n}.json", "w"), indent=1); ctx.close()
