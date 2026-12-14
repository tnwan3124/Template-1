"""Phase 0 – crawl có xác thực, CHỈ ĐỌC.
- Chỉ điều hướng GET tới link cùng host; không bấm nút, không submit form (trừ form login).
- Link có từ khoá nguy hiểm/tốn tài nguyên chỉ được GHI NHẬN, không mở.
- UA HPTTest; HAR mỗi tài khoản trong logs/phase0/.
Usage: python tools/crawl.py <user|guest> [...]
"""
import sys, os, re, json, time
from urllib.parse import urlsplit, urlunsplit, parse_qsl
from playwright.sync_api import sync_playwright
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import project
CFG = project.load(); CC = CFG["crawl"]

ENG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = CFG["base"].rstrip("/")
if not BASE: raise SystemExit("project.json chưa có base (Target trong CLAUDE.md)")
OUT = os.path.join(ENG, "logs", "phase0"); os.makedirs(OUT, exist_ok=True)
MAX_PAGES = int(os.environ.get("MAX_PAGES", CC.get("max_pages", 120)))
PER_PATTERN = 2
SKIP = re.compile(r"logout|delete|destroy|remove|xoa|export|download|print|/in/|pdf|xlsx|csv|approve|reject|duyet|"
                  r"sync|send|resend|toggle|impersonat|xem-nhu|login-as|switch|lock|unlock|reset|revoke|"
                  r"regenerate|restore|force|run|trigger|retry|cancel|huy|template|workbook|attachment|file/|\.(mp4|png|jpe?g|svg|geojson|js|css|woff2?)$", re.I)

# trang menu (GET an toàn) dù tên có từ khoá trong SKIP
ALLOW = set(CC.get("allow_paths", []))  # coordinator thêm các trang menu an toàn có từ khoá trong SKIP

def acct(user):
    return None, project.password(user)

def norm(u):
    s = urlsplit(u)
    q = "&".join(sorted(k for k, _ in parse_qsl(s.query, keep_blank_values=True)))
    path = re.sub(r"/\d+(?=/|$)", "/{id}", s.path)
    path = re.sub(r"/[0-9a-f]{8}-[0-9a-f-]{27,}(?=/|$)", "/{uuid}", path, flags=re.I)
    return path + ("?" + q if q else "")

PAGE_JS = r"""
() => {
  const txt = e => (e.innerText || e.value || e.getAttribute('aria-label') || e.title || '').trim().replace(/\s+/g,' ').slice(0,80);
  const forms = [...document.querySelectorAll('form')].map(f => ({
     action: f.getAttribute('action'), method: (f.getAttribute('method')||'GET').toUpperCase(),
     wire_submit: [...f.attributes].filter(a=>a.name.startsWith('wire:submit')).map(a=>a.value).join(','),
     fields: [...f.querySelectorAll('input,select,textarea')].map(i => ({name: i.name, type: i.type || i.tagName.toLowerCase(),
       wire: [...i.attributes].filter(a=>a.name.startsWith('wire:model')).map(a=>a.value).join(',')}))}));
  const wire = [];
  for (const e of document.querySelectorAll('*')) {
    for (const a of e.attributes) {
      if (/^(wire:(click|submit|change|model|init|poll|confirm|navigate)|x-on:click|@click)/.test(a.name) && a.value)
        wire.push({attr: a.name, value: a.value.slice(0,160), tag: e.tagName.toLowerCase(), text: txt(e),
                   type: e.type || ''});
    }
  }
  const comps = [...document.querySelectorAll('[wire\\:snapshot]')].map(e => {
     try { const s = JSON.parse(e.getAttribute('wire:snapshot'));
           return {name: s.memo && s.memo.name, path: s.memo && s.memo.path, props: Object.keys(s.data||{}),
                   id: e.getAttribute('wire:id')}; } catch(x) { return {err: String(x)}; } });
  const files = [...document.querySelectorAll('input[type=file]')].map(i => ({name: i.name, accept: i.accept,
       wire: [...i.attributes].filter(a=>a.name.startsWith('wire:model')).map(a=>a.value).join(',')}));
  const links = [...document.querySelectorAll('a[href]')].map(a => ({href: a.href, text: txt(a)}));
  const h1 = (document.querySelector('h1')||{}).innerText || '';
  return {title: document.title, h1: h1.trim(), forms, wire, comps, files, links};
}
"""

def crawl(user):
    guest = user == "guest"
    har = os.path.join(OUT, f"{user}{os.environ.get('OUT_TAG', '')}.har")
    reqs = []
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        ctx = b.new_context(accept_downloads=False, user_agent=CFG.get("user_agent", "HPTTest"), ignore_https_errors=True, viewport={"width": 1440, "height": 1000},
                            record_har_path=har)
        pg = ctx.new_page()
        def on_req(r):
            if r.url.startswith(BASE) and not re.search(r"\.(js|css|png|svg|woff2?|jpe?g|ico|mp4|geojson)(\?|$)", r.url):
                body = r.post_data or ""
                keys = []
                if body:
                    try:
                        j = json.loads(body)
                        if "components" in j:  # livewire
                            for c in j["components"]:
                                snap = json.loads(c.get("snapshot", "{}"))
                                keys.append({"component": snap.get("memo", {}).get("name"),
                                             "calls": [x.get("method") for x in c.get("calls", [])],
                                             "updates": list(c.get("updates", {}).keys())})
                        else:
                            keys = list(j.keys()) if isinstance(j, dict) else []
                    except Exception:
                        keys = [k for k, _ in parse_qsl(body)]
                reqs.append({"m": r.method, "u": r.url, "body_keys": keys, "page": pg.url, "rtype": r.resource_type})
        pg.on("request", on_req)
        start = [BASE + p for p in CC.get("public_paths", ["/"])]
        if not guest:
            _, pw = acct(user)
            pg.goto(BASE + CC["login_path"], wait_until="load")
            pg.locator(CC["user_selector"]).first.fill(user)
            pg.locator(CC["pass_selector"]).first.fill(pw)
            pg.locator(CC["submit_selector"]).first.click()
            pg.wait_for_load_state("load"); pg.wait_for_timeout(1500)
            if CC["login_path"] in pg.url:
                raise SystemExit(f"[{user}] login failed")
            start = [pg.url]
            if os.environ.get("START_FILE"):
                start = [l.strip() for l in open(os.environ["START_FILE"], encoding="utf-8") if l.strip()]
        queue, seen_url, pat_count, pages, skipped = list(start), set(), {}, [], {}
        while queue and len(pages) < MAX_PAGES:
            u = queue.pop(0).split("#")[0]
            if u in seen_url:
                continue
            seen_url.add(u)
            pat = norm(u)
            if pat_count.get(pat, 0) >= PER_PATTERN:
                continue
            pat_count[pat] = pat_count.get(pat, 0) + 1
            try:
                resp = pg.goto(u, wait_until="load", timeout=30000)
                pg.wait_for_timeout(1200)
                status = resp.status if resp else None
            except Exception as e:
                pages.append({"url": u, "error": str(e)[:200]}); continue
            if CC["login_path"] in pg.url and not guest:
                raise SystemExit(f"[{user}] session lost at {u}")
            info = pg.evaluate(PAGE_JS)
            info.update(url=u, final=pg.url, status=status, pattern=pat)
            pages.append(info)
            for l in info["links"]:
                h = l["href"].split("#")[0]
                if not h.startswith(BASE) or h in seen_url:
                    continue
                if urlsplit(h).path.rstrip("/") not in ALLOW and SKIP.search(urlsplit(h).path + "?" + urlsplit(h).query):
                    skipped[norm(h)] = l["text"]; continue
                if guest and not any(urlsplit(h).path.startswith(p) for p in CC.get("public_paths", ["/"]) if p != "/"):
                    skipped[norm(h)] = l["text"]; continue
                queue.append(h)
            time.sleep(0.3)
        ctx.close(); b.close()
    res = {"user": user, "pages": pages, "skipped": skipped, "requests": reqs}
    tag = os.environ.get("OUT_TAG", "")
    json.dump(res, open(os.path.join(OUT, f"{user}{tag}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"[{user}] pages={len(pages)} skipped={len(skipped)} reqs={len(reqs)} left_in_queue={len(queue)}")

for u in sys.argv[1:]:
    crawl(u)
