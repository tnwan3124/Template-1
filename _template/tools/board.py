"""Bảng điều phối chung cho mọi phiên Claude / agent trong một dự án pentest (thư mục chứa tools/).

Mọi phiên (cuộc trò chuyện) và agent PHẢI đi qua script này. Mọi lệnh đều chạy dưới một khoá
file, nên dù nhiều phiên gọi cùng lúc thì mỗi việc cũng chỉ giao cho đúng MỘT phiên.

Bắt đầu một phiên mới:
  python tools/board.py join                  # cấp tên phiên duy nhất (vd s-1105-k3f9) + cho biết vai trò
  python tools/board.py next <tên-phiên>      # nhận việc tiếp theo: đã duyệt, chưa ai giữ, phụ thuộc đã xong

Trong khi làm:
  python tools/board.py show
  python tools/board.py note    <WS> <tên> "<tiến độ / chỗ dừng>"   # cũng là heartbeat
  python tools/board.py block   <WS> <tên> "<đang chờ user duyệt gì>"
  python tools/board.py done    <WS> <tên> "<tóm tắt kết quả>"
  python tools/board.py release <WS> <tên> "<lý do bỏ dở, làm tới đâu>"
  python tools/board.py takeover <WS> <tên> "<lý do>"       # chỉ khi người giữ im lặng > STALE phút
  python tools/board.py claim   <WS> <tên> "<phạm vi>"      # nhận đích danh 1 việc (phải đã duyệt)

Chỉ COORDINATOR (phiên đang giữ vai trò COORD):
  python tools/board.py coord   <tên> ["<lời user>"]  # nhận vai trò coordinator (trống, hoặc user yêu cầu thay)
  python tools/board.py queue   <tên> <WS> "<mô tả>" [phụ-thuộc,...]
  python tools/board.py approve <tên> <WS> "<trích lời user duyệt>"

Dữ liệu: coordination/board.json, coordination/log.md (chỉ ghi thêm), coordination/BOARD.md (đọc).
"""
import sys, os, json, time, random, string

ENG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIR = os.path.join(ENG, "coordination"); os.makedirs(DIR, exist_ok=True)
DB, LOG, MD, LOCK = (os.path.join(DIR, n) for n in ("board.json", "log.md", "BOARD.md", ".board.lock"))
STALE = 30  # phút


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def age(ts):
    return (time.time() - time.mktime(time.strptime(ts, "%Y-%m-%d %H:%M:%S"))) / 60


def acquire():
    for _ in range(150):
        try:
            os.close(os.open(LOCK, os.O_CREAT | os.O_EXCL)); return
        except FileExistsError:
            # khoá mồ côi (process chết giữa chừng) > 60s thì gỡ
            try:
                if time.time() - os.path.getmtime(LOCK) > 60: os.remove(LOCK)
            except FileNotFoundError:
                pass
            time.sleep(0.2)
    raise SystemExit("board lock bận: " + LOCK)


def load():
    db = json.load(open(DB, encoding="utf-8")) if os.path.exists(DB) else {}
    db.setdefault("coord", None); db.setdefault("sessions", {}); db.setdefault("work", {})
    # tương thích bản cũ (WS ở cấp gốc)
    for k in [k for k in db if k not in ("coord", "sessions", "work")]:
        w = db.pop(k); w.setdefault("approved", True); w.setdefault("deps", []); w.setdefault("desc", w.get("scope", ""))
        db["work"][k] = w
    return db


def alive(holder_ts):
    return holder_ts and age(holder_ts) <= STALE


def is_coord(db, name):
    c = db["coord"]
    return c and c["name"] == name


def render(db):
    c = db["coord"]
    cs = "TRỐNG" if not c else f"{c['name']} (hoạt động cuối {c['updated']}; chỉ thay khi user yêu cầu)"
    L = [f"# Bảng điều phối {os.path.basename(ENG)} (cập nhật {now()})", "", "Do `tools/board.py` sinh ra. Đừng sửa tay.", "",
         f"**Coordinator:** {cs}", "",
         "WS | Duyệt | Trạng thái | Phiên giữ | Phụ thuộc | Mô tả | Cập nhật | Ghi chú cuối", "---|---|---|---|---|---|---|---"]
    for ws, w in db["work"].items():
        st = w.get("state", "queued")
        if st == "running" and not alive(w["updated"]):
            st = f"running (im lặng {int(age(w['updated']))}′ → takeover được)"
        L.append(f"{ws} | {'✔' if w.get('approved') else '✘ chờ user'} | {st} | {w.get('agent','')} | "
                 f"{','.join(w.get('deps', []))} | {w.get('desc','')} | {w.get('updated','')} | {w.get('last','')}")
    L += ["", "Phiên đã join: " + ", ".join(f"{n} ({s['joined']})" for n, s in db["sessions"].items()),
          "", "Nhật ký: coordination/log.md"]
    open(MD, "w", encoding="utf-8").write("\n".join(L) + "\n")


def log(ws, who, cmd, msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"- {now()} | {ws} | {who} | {cmd} | {msg}\n")


def deps_done(db, w):
    return all(db["work"].get(d, {}).get("state") == "done" for d in w.get("deps", []))


def main():
    a = sys.argv[1:]
    if not a:
        raise SystemExit(__doc__)
    cmd = a[0]
    acquire()
    try:
        db = load()
        out = ""
        if cmd == "show":
            render(db); out = open(MD, encoding="utf-8").read()
            if os.path.exists(LOG):
                out += "\n--- 15 dòng nhật ký cuối ---\n" + "".join(open(LOG, encoding="utf-8").readlines()[-15:])
            print(out); return
        if cmd == "join":
            name = "s-" + time.strftime("%H%M") + "-" + "".join(random.choices(string.ascii_lowercase + string.digits, k=4))
            db["sessions"][name] = {"joined": now()}
            c = db["coord"]
            role = "WORKER"
            if not c:
                role = "COORD còn trống: nếu user giao phiên này điều phối thì chạy `board.py coord " + name + "`; nếu không thì làm WORKER"
            log("-", name, "join", role)
            out = f"Tên phiên: {name}\nVai trò: {role}\nCoordinator hiện tại: {c['name'] if c else 'TRỐNG'}\n" \
                  f"Tiếp theo: python tools/board.py next {name}"
        elif cmd == "coord":
            name = a[1]; c = db["coord"]
            said = " ".join(a[2:])
            # Coordinator KHÔNG tự hết hạn (nó chỉ chạy khi có sự kiện nên hay im lặng).
            # Chỉ thay khi user nói rõ, kèm nguyên văn: board.py coord <tên> "<lời user>"
            if c and c["name"] != name and not said:
                raise SystemExit(f"Coordinator đang là {c['name']}. Phiên này là WORKER. "
                                 f"Chỉ thay coordinator khi USER yêu cầu: board.py coord {name} \"<nguyên văn lời user>\"")
            db["coord"] = {"name": name, "updated": now()}
            log("COORD", name, "coord", "nhận vai trò coordinator" + (f" (thay {c['name']}, user: {said})" if c and c["name"] != name else ""))
            out = f"{name} là coordinator."
        elif cmd in ("queue", "approve"):
            name, ws, msg = a[1], a[2], a[3] if len(a) > 3 else ""
            if not is_coord(db, name):
                raise SystemExit(f"Chỉ coordinator mới được {cmd}. Coordinator hiện tại: {db['coord']['name'] if db['coord'] else 'TRỐNG'}")
            db["coord"]["updated"] = now()
            if cmd == "queue":
                deps = a[4].split(",") if len(a) > 4 and a[4] else []
                w = db["work"].setdefault(ws, {"state": "queued", "approved": False})
                w.update(desc=msg, deps=deps, updated=now())
            else:
                if ws not in db["work"]:
                    raise SystemExit(f"{ws} chưa có trong hàng đợi")
                db["work"][ws].update(approved=True, approval=f"{now()}: {msg}", updated=now())
            log(ws, name, cmd, msg)
            out = f"OK {cmd} {ws}"
        elif cmd == "next":
            name = a[1]
            if is_coord(db, name):
                db["coord"]["updated"] = now()
            mine = [k for k, w in db["work"].items() if w.get("agent") == name and w.get("state") in ("running", "blocked")]
            if mine:
                out = f"Phiên {name} đang giữ {', '.join(mine)}. Làm xong (done) hoặc release trước khi lấy việc mới."
            else:
                pick = None
                for ws, w in db["work"].items():
                    st = w.get("state", "queued")
                    free = st in ("queued", "released") or (st == "running" and not alive(w["updated"]))
                    if free and w.get("approved") and deps_done(db, w):
                        pick = ws; break
                if not pick:
                    waiting = [f"{k} ({'chưa duyệt' if not w.get('approved') else 'chờ ' + ','.join(d for d in w.get('deps', []) if db['work'].get(d, {}).get('state') != 'done')})"
                               for k, w in db["work"].items() if w.get("state", "queued") in ("queued", "released")]
                    out = ("KHÔNG CÓ VIỆC NÀO ĐƯỢC NHẬN. Không gửi request tới target.\n"
                           f"Đang chờ: {'; '.join(waiting) or '-'}\n"
                           "→ Báo user, hoặc hỏi coordinator, rồi dừng.")
                else:
                    w = db["work"][pick]; prev = w.get("agent")
                    w.update(state="running", agent=name, updated=now(),
                             last="nhận qua next" + (f" (tiếp quản từ {prev})" if prev and prev != name else ""))
                    log(pick, name, "next", w["last"])
                    out = f"GIAO VIỆC: {pick}\nMô tả: {w.get('desc','')}\nDuyệt: {w.get('approval','')}\n" \
                          f"Đọc test-plan.md mục {pick} và coordination/log.md (dòng có {pick}) để biết chỗ dừng trước đó."
        elif cmd in ("claim", "takeover", "note", "block", "done", "release"):
            ws, name, msg = a[1], a[2], " ".join(a[3:])
            w = db["work"].get(ws)
            if cmd == "claim":
                if not w:
                    raise SystemExit(f"{ws} không có trong hàng đợi. Nhờ coordinator `queue` trước.")
                if not w.get("approved"):
                    raise SystemExit(f"{ws} CHƯA ĐƯỢC USER DUYỆT. Không làm.")
                if w.get("state") in ("running", "blocked") and w.get("agent") != name and alive(w["updated"]):
                    raise SystemExit(f"{ws} đang do {w['agent']} giữ ({w['state']}, {w['updated']}).")
                if not deps_done(db, w):
                    raise SystemExit(f"{ws} chờ phụ thuộc: {w.get('deps')}")
                w.update(state="running", agent=name, updated=now(), last=msg or "claim")
            elif cmd == "takeover":
                if not w or w.get("state") not in ("running", "blocked", "released"):
                    raise SystemExit(f"{ws} không ở trạng thái có thể tiếp quản")
                if w.get("state") != "released" and alive(w["updated"]) and w.get("agent") != name:
                    raise SystemExit(f"{ws} vẫn đang hoạt động ({w['agent']}, {w['updated']}).")
                w.update(state="running", agent=name, updated=now(), last=f"tiếp quản từ {w.get('agent')}: {msg}")
            else:
                if not w or w.get("agent") != name:
                    raise SystemExit(f"{ws} không do {name} giữ ({w.get('agent') if w else 'chưa ai'}).")
                w.update(updated=now(), last=msg,
                         state={"note": "running", "block": "blocked", "done": "done", "release": "released"}[cmd])
            if is_coord(db, name):
                db["coord"]["updated"] = now()
            log(ws, name, cmd, msg)
            out = f"OK {cmd} {ws} ({name})"
        else:
            raise SystemExit(__doc__)
        json.dump(db, open(DB, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        render(db)
        print(out)
    finally:
        try: os.remove(LOCK)
        except FileNotFoundError: pass


if __name__ == "__main__":
    main()
