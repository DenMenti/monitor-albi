"""Diagnosi Darfo: cosa carica l'applicazione dell'albo (solo diagnosi)."""
import json, os, threading
from playwright.sync_api import sync_playwright
import motore
OUT = "_sonda"; os.makedirs(OUT, exist_ok=True)
m = motore.Motore(print, lambda *a: None, threading.Event())
c = [x for x in json.load(open("docs/dati/comuni.json", encoding="utf-8")) if x["nome"].startswith("Darfo")][0]
log = []
with sync_playwright() as p:
    b = m._avvia(p); ctx = m._contesto(b); pg = ctx.new_page()
    pg.on("console", lambda msg: log.append("CONSOLE " + msg.type + " " + msg.text[:300]))
    def risp(r):
        if r.request.resource_type in ("xhr", "fetch", "document"):
            try:
                corpo = r.text()[:600] if "json" in (r.headers.get("content-type") or "") else ""
                if "/api/v1/atti" in r.url:
                    open(f"{OUT}/darfo_atti_{len(log)}.json", "w").write(r.text())
                    log.append("POSTDATA " + str(r.request.post_data)[:800])
            except Exception: corpo = ""
            log.append(f"RISP {r.status} {r.request.method} {r.url[:220]} {corpo}")
    pg.on("response", risp)
    pg.on("requestfailed", lambda r: log.append("FALLITA " + r.url[:200] + " " + str(r.failure)))
    for u in [c.get("albo_lista") or c["albo"]]:
        log.append("=== " + u)
        try:
            pg.goto(u, wait_until="domcontentloaded", timeout=45000); pg.wait_for_timeout(15000); m._chiudi_cookie(pg); pg.wait_for_timeout(5000)
            pg.screenshot(path=f"{OUT}/darfo_{len(log)}.jpg", quality=50, type="jpeg", full_page=True)
            open(f"{OUT}/darfo_{len(log)}.html", "w", encoding="utf-8").write(pg.content())
            log.append("LINK " + json.dumps(pg.evaluate("() => [...document.querySelectorAll('a,button')].map(a => (a.innerText||'').trim().slice(0,50) + ' -> ' + (a.getAttribute('href')||'')).filter(x => /albo|determin|atti|pubblic|cerca|ricerca/i.test(x)).slice(0,40)"), ensure_ascii=False))
        except Exception as e:
            log.append("ERR " + str(e)[:200])
json.dump(log, open(f"{OUT}/darfo.json", "w"), indent=1, ensure_ascii=False)
