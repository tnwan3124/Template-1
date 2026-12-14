"""Gộp kết quả crawl Phase 0 -> entrypoints/ALL.md, role-matrix.md, logs/phase0/summary.json"""
import json, os, re, glob, collections
from urllib.parse import urlsplit, parse_qsl

ENG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import project
CFG = project.load()
BASE = CFG["base"].rstrip("/")
P0 = os.path.join(ENG, "logs", "phase0")
ROLE = {a["username"]: (a.get("role") or a["username"]) for a in CFG["accounts"]}
ROLE["guest"] = "Chưa đăng nhập"

def norm_path(u):
    s = urlsplit(u)
    p = re.sub(r"/\d+(?=/|$)", "/{id}", s.path)
    p = re.sub(r"/[0-9a-f]{8}-[0-9a-f-]{27,}(?=/|$)", "/{uuid}", p, flags=re.I)
    return p or "/"

data = {}
for f in glob.glob(os.path.join(P0, "*.json")):
    if f.endswith("summary.json"):
        continue
    d = json.load(open(f, encoding="utf-8"))
    if d["user"] in data:  # gộp file bổ sung (_topup)
        for k in ("pages", "requests"): data[d["user"]][k] += d[k]
        data[d["user"]]["skipped"].update(d["skipped"])
    else:
        data[d["user"]] = d
users = [u for u in ROLE if u in data]

# entry points: key (method, path) -> {func, params set, users set, source}
EP = collections.OrderedDict()
def add(method, path, params, func, user, src):
    k = (method, path)
    e = EP.setdefault(k, {"func": set(), "params": set(), "users": set(), "src": set()})
    if func: e["func"].add(func[:60])
    e["params"].update(p for p in params if p)
    e["users"].add(user); e["src"].add(src)

matrix = collections.defaultdict(dict)  # path -> user -> status
lw = collections.defaultdict(lambda: {"props": set(), "methods": set(), "pages": set(), "users": set(), "models": set()})
for u in users:
    d = data[u]
    for pg in d["pages"]:
        if "error" in pg:
            continue
        path = norm_path(pg["url"])
        q = [k for k, _ in parse_qsl(urlsplit(pg["url"]).query, keep_blank_values=True)]
        func = pg.get("h1") or pg.get("title", "")
        st = pg.get("status")
        if norm_path(pg["final"]) != path:
            st = f"{st}→{norm_path(pg['final'])}"
        matrix[path][u] = st
        add("GET", path, q, func, u, "page")
        for f in pg["forms"]:
            act = f["action"] or pg["url"]
            if act.startswith("/"): act = BASE + act
            if not act.startswith(BASE): continue
            names = [x["name"] or ("wire:" + x["wire"] if x["wire"] else "") for x in f["fields"]]
            if f["wire_submit"]:
                add("POST", "/livewire/update", names + [f"call:{f['wire_submit']}"], func + " (form Livewire)", u, "form")
            else:
                add(f["method"], norm_path(act), names, func + " (form)", u, "form")
        for c in pg["comps"]:
            if not c.get("name"): continue
            L = lw[c["name"]]; L["props"].update(c["props"]); L["pages"].add(path); L["users"].add(u)
        for w in pg["wire"]:
            if w["attr"].startswith("wire:click") or w["attr"].startswith("wire:submit") or w["attr"].startswith("wire:change"):
                m = re.match(r"\$?[\w.$]+", w["value"].strip())
                if m:
                    lw_key = None
                    for c in pg["comps"]:
                        lw_key = c.get("name")
                    L = lw[f"(trang {path})"] if not lw_key else lw[lw_key]
                    L["methods"].add(w["value"].strip()[:80] + (f"  [{w['text']}]" if w["text"] else ""))
            elif w["attr"].startswith("wire:model"):
                for c in pg["comps"][-1:]:
                    lw[c["name"]]["models"].add(w["value"])
        for fi in pg["files"]:
            add("POST", "/livewire/upload-file", [fi["wire"] or fi["name"], f"accept={fi['accept']}"], func + " (upload)", u, "file")
    for r in d["requests"]:
        if r["rtype"] in ("document",) and r["m"] == "GET":
            continue
        path = norm_path(r["u"])
        q = [k for k, _ in parse_qsl(urlsplit(r["u"]).query, keep_blank_values=True)]
        if path == "/livewire/update":
            for c in r["body_keys"] if isinstance(r["body_keys"], list) else []:
                if isinstance(c, dict) and c.get("component"):
                    L = lw[c["component"]]; L["users"].add(u)
                    L["methods"].update(x for x in c["calls"] if x)
                    L["models"].update(c["updates"])
            add("POST", path, [], "Livewire update (XHR)", u, "xhr")
        else:
            keys = [k for k in r["body_keys"] if isinstance(k, str)]
            add(r["m"], path, q + keys, "XHR/fetch", u, "xhr")
    for pat, text in d["skipped"].items():
        p = pat.split("?")[0]
        q = pat.split("?")[1].split("&") if "?" in pat else []
        add("GET", p, q, (text or "") + " (chưa mở - từ khoá nhạy cảm)", u, "skipped")

os.makedirs(os.path.join(ENG, "entrypoints"), exist_ok=True)
with open(os.path.join(ENG, "entrypoints", "ALL.md"), "w", encoding="utf-8") as f:
    f.write("# Entry points (Phase 0, crawl chỉ đọc)\n\n")
    f.write("Function | URL | HTTP method | parameters | Role thấy (crawl) | Nguồn\n---|---|---|---|---|---\n")
    for (m, p), e in sorted(EP.items(), key=lambda x: (x[0][1], x[0][0])):
        if re.search(r"\.(js|css|png|svg|woff2?|mp4|geojson|ico)$", p): continue
        f.write(f"{'; '.join(sorted(e['func']))} | {BASE}{p} | {m} | {', '.join(sorted(e['params']))} | "
                f"{', '.join(ROLE[x] for x in users if x in e['users'])} | {','.join(sorted(e['src']))}\n")
    f.write("\n## Livewire components\n\nComponent | Trang | Thuộc tính public (snapshot) | wire:model | Method (wire:click/submit/calls) | Role\n---|---|---|---|---|---\n")
    for name, L in sorted(lw.items()):
        f.write(f"{name} | {', '.join(sorted(L['pages']))} | {', '.join(sorted(L['props']))} | {', '.join(sorted(L['models']))} | "
                f"{'<br>'.join(sorted(L['methods']))} | {', '.join(ROLE[x] for x in users if x in L['users'])}\n")

with open(os.path.join(ENG, "role-matrix.md"), "w", encoding="utf-8") as f:
    f.write("# Ma trận role × trang (Phase 0, chỉ các trang crawler đã mở qua link hiển thị)\n\n")
    f.write("Ô = HTTP status khi mở bằng link mà role đó thấy; trống = role không thấy link (chưa thử truy cập trực tiếp, để WS1).\n\n")
    f.write("Trang | " + " | ".join(ROLE[u] for u in users) + "\n" + "---|" * (len(users) + 1) + "\n")
    for p in sorted(matrix):
        f.write(p + " | " + " | ".join(str(matrix[p].get(u, "")) for u in users) + "\n")

json.dump({"users": users, "pages": {u: len(data[u]["pages"]) for u in users},
           "entrypoints": len(EP), "livewire_components": len(lw)},
          open(os.path.join(P0, "summary.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("entrypoints", len(EP), "livewire comps", len(lw), "pages", {u: len(data[u]["pages"]) for u in users})
