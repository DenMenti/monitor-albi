"""Apre gli albi indicati come il robot e salva pagina, riquadri, link e schermata (solo diagnosi)."""
import json, os, re, sys, threading
sys.path.insert(0, ".")
from playwright.sync_api import sync_playwright
import motore
OUT = "_sonda"; os.makedirs(OUT, exist_ok=True)
nomi = [x.strip() for x in os.environ["NOMI"].split(";") if x.strip()]
comuni = {c["nome"]: c for c in json.load(open("docs/dati/comuni.json", encoding="utf-8"))}
m = motore.Motore(print, lambda *a: None, threading.Event())
def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
with sync_playwright() as p:
    b = m._avvia(p)
    for n in nomi:
        c = comuni.get(n)
        if not c: print("manca", n); continue
        urls = [c.get("albo_lista") or c["albo"]] + [u for u in c.get("altri", [])[:1]]
        for i, u in enumerate(dict.fromkeys(urls)):
            ctx = m._contesto(b); pg = ctx.new_page(); base = f"{OUT}/{slug(n)}_{i}"
            info = {"comune": n, "url": u}
            try:
                r = pg.goto(u, timeout=45000, wait_until="domcontentloaded")
                info["stato"] = r.status if r else None
                pg.wait_for_timeout(7000)
                m._chiudi_cookie(pg); pg.wait_for_timeout(1500)
                info["finale"] = pg.url
                info["frames"] = [f.url for f in pg.frames]
                info["link"] = pg.evaluate("""() => [...document.querySelectorAll('a')].slice(0,400).map(a => [(a.innerText||'').trim().slice(0,80), a.getAttribute('href')||'', (a.getAttribute('onclick')||'').slice(0,150)])""")
                open(base + ".html", "w", encoding="utf-8").write(pg.content())
                for j, f in enumerate(pg.frames[1:6]):
                    try: open(f"{base}_frame{j}.html", "w", encoding="utf-8").write(f.url + "\n" + f.content())
                    except Exception: pass
                pg.screenshot(path=base + ".jpg", full_page=False, quality=55, type="jpeg")
            except Exception as e:
                info["errore"] = str(e).splitlines()[0][:300]
            json.dump(info, open(base + ".json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print(n, i, info.get("stato"), info.get("errore", "")[:100]); ctx.close()
