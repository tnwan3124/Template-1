"""Cấu hình dùng chung của một dự án pentest, sinh từ CLAUDE.md + func_tracking.xlsx.

  python tools/project.py            # đọc lại CLAUDE.md và func_tracking.xlsx, ghi project.json, in tóm tắt
  python tools/project.py --show     # chỉ in project.json hiện tại

Mọi tool khác (set_status, mask_secrets, crawl, ...) gọi load() thay vì gắn cứng URL / cột / tài khoản.
project.json KHÔNG chứa mật khẩu hay token, chỉ ghi tên cột chứa chúng; giá trị đọc trực tiếp từ CLAUDE.md khi cần.
"""
import os, re, sys, json

ENG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = os.path.join(ENG, "project.json")
CLAUDE = os.path.join(ENG, "CLAUDE.md")
XLSX_NAMES = ("func_tracking.xlsx", "Func_tracking.xlsx", "functrack.xlsx", "Functrack.xlsx")

# Tên cột có thể gặp (so khớp không phân biệt hoa/thường, bỏ dấu cách thừa)
H_USER = r"t[eê]n đăng nhập|username|user name|tài khoản|tai khoan|account|login|email"
H_PASS = r"mật khẩu|mat khau|password|pass|pwd"
H_ROLE = r"vai trò|vai tro|role|quyền"
H_SCOPE = r"phạm vi|pham vi|scope|ghi chú|note"
H_SECRET = r"token|api ?key|secret|giá trị|gia tri|value|cookie|bearer"
SECRET_SECTION = r"token|api key|secret|credential|bí mật"

T_FUNC = r"chức năng|chuc nang|function|func\b|tính năng|màn hình|menu"
T_URL = r"\burl\b|endpoint|đường dẫn|duong dan|path|link"
T_METHOD = r"method|phương thức"
T_STATUS = r"trạng thái|trang thai|status"
T_TESTCASE = r"testcase|test case|kịch bản|chi tiết danh sách testcase"
T_NOTE = r"ghi chú|ghi chu|notes?|kết quả|ket qua"
ROLE_VALUES = {"có", "co", "không", "khong", "x", "✓", "✔", "yes", "no", "y", "n", "-", "o", "v"}


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _match(pattern, text):
    return re.search(pattern, (text or "").strip().lower()) is not None


def parse_claude(path=CLAUDE):
    """Trả về dict: name, targets, in_scope, out_of_scope, accounts[{role,username,scope}], secret_cols."""
    text = open(path, encoding="utf-8").read()
    out = {"name": "", "targets": [], "in_scope": [], "out_of_scope": [], "accounts": [],
           "account_cols": {}, "secret_tables": []}
    m = re.search(r"^#\s*(?:Engagement|Dự án|Project)\s*:\s*(.+)$", text, re.M | re.I)
    out["name"] = m[1].strip() if m else os.path.basename(ENG)
    urls = lambda s: re.findall(r"https?://[^\s,;|)>\]]+|(?<![\w/.-])(?:\*\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)*\.[a-z]{2,}(?![\w.-])", s, re.I)
    for line in text.splitlines():
        l = line.lower()
        if re.match(r"\s*[-*]\s*(target|mục tiêu|muc tieu|url)\s*:", l):
            out["targets"] += urls(line.split(":", 1)[1])
        elif re.match(r"\s*[-*]\s*(in-scope|in scope|trong phạm vi|subdomain)", l):
            out["in_scope"] += urls(line.split(":", 1)[1]) if ":" in line else []
        elif re.match(r"\s*[-*]\s*(oob|out-of-band)\s*:", l):
            out["oob"] = (urls(line.split(":", 1)[1]) or [""])[0]
        elif re.match(r"\s*[-*]\s*(out of scope|out-of-scope|ngoài phạm vi|ngoai pham vi|không được test)", l):
            out["out_of_scope"] += urls(line.split(":", 1)[1]) if ":" in line else []
    out["targets"] = [u.rstrip("/") for u in dict.fromkeys(out["targets"])]

    # Bảng markdown: bảng tài khoản (có cột user + password) và bảng token/secret
    lines = text.splitlines(); i = 0; section = ""
    while i < len(lines):
        if lines[i].startswith("#"):
            section = lines[i].lower()
        if lines[i].strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            hdr = _cells(lines[i]); rows = []
            j = i + 2
            while j < len(lines) and lines[j].strip().startswith("|"):
                rows.append(_cells(lines[j])); j += 1
            ci = lambda pat: next((k for k, h in enumerate(hdr) if _match(pat, h)), None)
            cu, cp, cr, cs = ci(H_USER), ci(H_PASS), ci(H_ROLE), ci(H_SCOPE)
            if cu is not None and cp is not None:
                out["account_cols"] = {"user": hdr[cu], "password": hdr[cp], "role": hdr[cr] if cr is not None else None}
                for r in rows:
                    if len(r) > max(cu, cp) and r[cu]:
                        out["accounts"].append({"username": r[cu].strip("` "), "role": r[cr] if cr is not None and cr < len(r) else "",
                                                "scope": r[cs] if cs is not None and cs < len(r) else ""})
            elif any(_match(H_SECRET, h) for h in hdr) or re.search(SECRET_SECTION, section):
                out["secret_tables"].append({"section": section.strip("# ").strip(), "header": hdr, "rows": len(rows)})
            i = j; continue
        i += 1
    return out


def secrets(path=CLAUDE):
    """Mọi giá trị bí mật trong CLAUDE.md: cột mật khẩu của bảng tài khoản, cột token/secret, dòng 'Token: xxx'."""
    text = open(path, encoding="utf-8").read(); vals = []
    lines = text.splitlines(); i = 0; section = ""
    while i < len(lines):
        if lines[i].startswith("#"):
            section = lines[i].lower()
        if lines[i].strip().startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            hdr = _cells(lines[i]); j = i + 2
            secret_cols = [k for k, h in enumerate(hdr) if _match(H_PASS, h) or _match(H_SECRET, h)]
            if not secret_cols and re.search(SECRET_SECTION, section):
                secret_cols = [len(hdr) - 1]
            while j < len(lines) and lines[j].strip().startswith("|"):
                r = _cells(lines[j])
                vals += [r[k].strip("` ") for k in secret_cols if k < len(r)]
                j += 1
            i = j; continue
        m = re.match(r"\s*[-*]?\s*(?:token|api[ _-]?key|secret|bearer|cookie|client[_ ]secret|mật khẩu|password)\s*[:=]\s*`?([^`\s]+)`?", lines[i], re.I)
        if m: vals.append(m[1])
        i += 1
    return sorted({v for v in vals if len(v) >= 6 and not re.fullmatch(r"[-–—*. ]+|n/?a|none|không|trống", v, re.I)},
                  key=len, reverse=True)


def password(username, path=CLAUDE):
    """Mật khẩu của 1 tài khoản (đọc trực tiếp CLAUDE.md, không lưu ở đâu khác)."""
    text = open(path, encoding="utf-8").read(); lines = text.splitlines()
    for i in range(len(lines) - 1):
        if lines[i].strip().startswith("|") and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            hdr = _cells(lines[i])
            cu = next((k for k, h in enumerate(hdr) if _match(H_USER, h)), None)
            cp = next((k for k, h in enumerate(hdr) if _match(H_PASS, h)), None)
            if cu is None or cp is None: continue
            for l in lines[i + 2:]:
                if not l.strip().startswith("|"): break
                r = _cells(l)
                if len(r) > max(cu, cp) and r[cu].strip("` ") == username:
                    return r[cp].strip("` ")
    raise SystemExit(f"Không thấy tài khoản {username} trong CLAUDE.md")


def find_tracking():
    for n in XLSX_NAMES:
        p = os.path.join(ENG, n)
        if os.path.exists(p): return p
    for n in os.listdir(ENG):
        if n.lower().endswith(".xlsx") and re.search(r"func|track", n, re.I) and not n.startswith("~$"):
            return os.path.join(ENG, n)
    return None


def parse_tracking(path):
    """Tìm hàng tiêu đề và vai trò của từng cột trong sheet đầu tiên."""
    import openpyxl
    wb = openpyxl.load_workbook(path); ws = wb.worksheets[0]
    best = None
    for r in range(1, min(ws.max_row, 30) + 1):
        vals = [str(ws.cell(r, c).value or "") for c in range(1, ws.max_column + 1)]
        score = sum(bool(_match(p, v)) for v in vals for p in (T_FUNC, T_URL, T_STATUS, T_METHOD))
        if score and (best is None or score > best[1]): best = (r, score)
    if not best:
        raise SystemExit(f"{os.path.basename(path)}: không tìm thấy hàng tiêu đề (cần ít nhất cột 'Chức năng' hoặc 'URL').")
    hr = best[0]
    # tiêu đề có thể gộp 2 hàng (vd hàng trên là "Vai trò", hàng dưới là tên vai trò)
    def header(c):
        h = str(ws.cell(hr, c).value or "").strip()
        sub = str(ws.cell(hr + 1, c).value or "").strip()
        return h, sub
    cols = {"header_row": hr, "func": [], "url": None, "method": None, "status": None, "testcase": None,
            "note": None, "roles": {}, "sheet": ws.title}
    first_data = hr + 1
    # hàng con của tiêu đề (tên vai trò) => dữ liệu bắt đầu sau đó
    if any(header(c)[1] and not ws.cell(hr, c).value for c in range(1, ws.max_column + 1)):
        first_data = hr + 2
    for c in range(1, ws.max_column + 1):
        h, sub = header(c); name = sub if (first_data == hr + 2 and sub) else h
        if not name: continue
        if re.fullmatch(r"\s*(stt|#|no\.?|tt|số thứ tự)\s*", name.lower()): cols["stt"] = c
        elif _match(T_STATUS, name): cols["status"] = c
        elif _match(T_TESTCASE, name): cols["testcase"] = c
        elif _match(T_URL, name) and cols["url"] is None: cols["url"] = c
        elif _match(T_METHOD, name): cols["method"] = c
        elif _match(T_NOTE, name) and cols["note"] is None: cols["note"] = c
        elif _match(T_FUNC, name) or _match(r"nhóm|group|module", name):
            cols["func"].append(c)
        else:
            data = [str(ws.cell(r, c).value or "").strip().lower() for r in range(first_data, min(ws.max_row, first_data + 60) + 1)]
            filled = [d for d in data if d]
            if filled and sum(d in ROLE_VALUES for d in filled) >= 0.7 * len(filled):
                cols["roles"][name] = c
    cols["first_data_row"] = first_data
    cols["max_row"] = ws.max_row
    cols["functions"] = sum(1 for r in range(first_data, ws.max_row + 1)
                            if any(ws.cell(r, c).value for c in cols["func"] + [cols["url"] or 0] if c))
    return cols


def build():
    cfg = load(silent=True) or {}
    c = parse_claude()
    trk = find_tracking()
    cfg.update({"name": c["name"], "targets": c["targets"], "in_scope": c["in_scope"], "out_of_scope": c["out_of_scope"],
                "base": cfg.get("base") or (c["targets"][0] if c["targets"] else ""),
                "accounts": c["accounts"], "account_cols": c["account_cols"], "secret_tables": c["secret_tables"],
                "tracking_file": os.path.basename(trk) if trk else None,
                "tracking": parse_tracking(trk) if trk else None})
    # cấu hình crawler: coordinator chỉnh tay sau Phase 0 nếu form login khác mặc định
    cfg.setdefault("crawl", {"login_path": "/login",
                             "user_selector": "form input:not([type=hidden]):not([type=password]):not([type=checkbox])",
                             "pass_selector": "input[type=password]",
                             "submit_selector": "form button[type=submit], form input[type=submit]",
                             "public_paths": ["/", "/login"], "allow_paths": [], "max_pages": 120})
    cfg.setdefault("user_agent", "HPTTest")
    cfg["oob"] = c.get("oob") or cfg.get("oob") or "https://mgrhersm39.rbmock.dev/"  # "- OOB: ..." trong CLAUDE.md dự án ghi đè
    json.dump(cfg, open(CFG, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return cfg


def load(silent=False):
    if not os.path.exists(CFG):
        if silent: return None
        raise SystemExit("Chưa có project.json. Chạy: python tools/project.py")
    return json.load(open(CFG, encoding="utf-8"))


def summary(cfg):
    t = cfg.get("tracking") or {}
    print(f"Dự án       : {cfg['name']}")
    print("Target      : " + (", ".join(cfg["targets"]) or "(CHƯA CÓ: thêm dòng '- Target: https://...' vào CLAUDE.md)"))
    print(f"In-scope    : {', '.join(cfg['in_scope']) or '-'}")
    print(f"Out-of-scope: {', '.join(cfg['out_of_scope']) or '-'}")
    print(f"Tài khoản   : {len(cfg['accounts'])} — " + ", ".join(f"{a['username']} ({a['role']})" for a in cfg['accounts'][:30]))
    print(f"Bảng secret : {len(cfg['secret_tables'])} · Số giá trị cần che: {len(secrets())}")
    if t:
        print(f"Functrack   : {cfg['tracking_file']} sheet '{t['sheet']}', tiêu đề hàng {t['header_row']}, dữ liệu từ hàng {t['first_data_row']}, "
              f"~{t['functions']} chức năng")
        print(f"  cột: chức năng={t['func']} url={t['url']} method={t['method']} trạng thái={t['status']} "
              f"testcase={t['testcase']} ghi chú={t['note']}")
        print(f"  vai trò: {t['roles'] or '(không nhận ra cột vai trò — ma trận role sẽ dựng ở Phase 0)'}")
    else:
        print("Functrack   : (KHÔNG THẤY func_tracking.xlsx)")


if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    summary(load() if "--show" in sys.argv else build())
