"""Cập nhật cột "Trạng thái" trong func_tracking.xlsx (cột lấy từ project.json).

  python tools/set_status.py <dòng | URL/path | tên chức năng> <dang-lam | da-xong | loi> ["ghi chú"]

  Đang làm = vàng · Đã xong = xanh lá · Lỗi = đỏ (chức năng hỏng / không test được, KHÔNG phải "có lỗ hổng").
- Ghi chú (nếu có) được nối vào cột Ghi chú kèm thời điểm.
- File đang mở trong Excel → cập nhật được xếp vào tools/status_pending.json, tự áp dụng ở lần chạy kế tiếp.
- Khoá tools/.status.lock để nhiều agent ghi song song không đè nhau.
- Git Bash: chạy với MSYS_NO_PATHCONV=1 để "/admin/x" không bị đổi thành "C:/Program Files/Git/admin/x".
"""
import sys, os, re, json, time
import openpyxl
from openpyxl.styles import PatternFill
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import project

HERE = os.path.dirname(os.path.abspath(__file__))
PENDING = os.path.join(HERE, "status_pending.json")
LOCK = os.path.join(HERE, ".status.lock")
STATUS = {"da-xong": ("Đã xong", "FF92D050"), "loi": ("Lỗi", "FFC00000"), "dang-lam": ("Đang làm", "FFFFFF00")}


def find_row(ws, t, base, key):
    if key.isdigit():
        return int(key)
    k = key.lower()
    if base: k = k.replace(base.lower(), "")
    k = re.sub(r"^[a-z]:/program files/git", "", k).strip("/")
    hits = []
    for r in range(t["first_data_row"], ws.max_row + 1):
        urls = str(ws.cell(r, t["url"]).value or "").lower() if t.get("url") else ""
        names = [str(ws.cell(r, c).value or "").strip().lower() for c in t["func"]]
        url_hit = any(re.sub(r"^(get|post|put|patch|delete)\s+", "", u.replace(base.lower(), "") if base else u).strip().strip("/") == k
                      for u in re.split(r"[\n;, ]+(?=/|https?:|get |post )", urls) if u.strip())
        if url_hit or k in names or " › ".join(n for n in names if n) == k:
            hits.append(r)
    if len(hits) == 1:
        return hits[0]
    if not hits:
        raise SystemExit(f"Không tìm thấy dòng khớp '{key}'. Dùng số dòng cho chắc.")
    raise SystemExit(f"'{key}' khớp nhiều dòng {hits}. Dùng số dòng.")


def apply(ws, t, base, key, code, note):
    label, color = STATUS[code]
    r = find_row(ws, t, base, key)
    c = ws.cell(r, t["status"]); c.value = label
    c.fill = PatternFill("solid", fgColor=color)
    if note and t.get("note"):
        old = ws.cell(r, t["note"]).value
        ws.cell(r, t["note"]).value = (f"{old}\n" if old else "") + f"[{time.strftime('%m-%d %H:%M')}] {note}"
    return r, label


def lock():
    for _ in range(100):
        try:
            os.close(os.open(LOCK, os.O_CREAT | os.O_EXCL)); return
        except FileExistsError:
            if time.time() - os.path.getmtime(LOCK) > 60: os.remove(LOCK)
            time.sleep(0.2)
    raise SystemExit("status lock bận")


def main():
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    if len(sys.argv) < 3 or sys.argv[2] not in STATUS:
        raise SystemExit(__doc__)
    cfg = project.load(); t = cfg.get("tracking")
    if not t or not t.get("status"):
        raise SystemExit("project.json chưa có cột Trạng thái. Chạy lại bootstrap hoặc python tools/project.py")
    xlsx = os.path.join(project.ENG, cfg["tracking_file"]); base = cfg.get("base", "")
    todo = json.load(open(PENDING, encoding="utf-8")) if os.path.exists(PENDING) else []
    todo.append({"key": sys.argv[1], "code": sys.argv[2], "note": " ".join(sys.argv[3:])})
    lock()
    try:
        try:
            wb = openpyxl.load_workbook(xlsx); ws = wb[t["sheet"]]
            done = [apply(ws, t, base, x["key"], x["code"], x["note"]) for x in todo]
            wb.save(xlsx)
        except PermissionError:
            json.dump(todo, open(PENDING, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            print(f"File đang mở trong Excel, đã xếp hàng {len(todo)} cập nhật vào {PENDING}"); return
        if os.path.exists(PENDING): os.remove(PENDING)
        for r, label in done: print(f"Dòng {r}: {label}")
    finally:
        os.remove(LOCK)


if __name__ == "__main__":
    main()
