"""Khởi tạo một dự án pentest từ template. KHÔNG gửi request nào tới target.

  python _template/bootstrap.py <thư_mục_dự_án>          # gọi từ thư mục workspace
  python _template/bootstrap.py <thư_mục_dự_án> --check  # chỉ kiểm tra đầu vào, không ghi gì

Đầu vào bắt buộc trong <thư_mục_dự_án>:
  CLAUDE.md          scope (dòng "- Target: ..."), bảng tài khoản (có cột tên đăng nhập + mật khẩu), token nếu có
  func_tracking.xlsx danh sách chức năng / endpoint (có cột "Chức năng" và/hoặc "URL"; cột vai trò Có/Không nếu có)

Kết quả: tools/, project.json, STATUS.md, test-plan.md, coordination/ (board + brief), các thư mục làm việc,
thêm cột Trạng thái / Testcase / URL / Ghi chú vào file tracking (bản gốc lưu ở logs/). Board có sẵn các việc
P0..P3 ở trạng thái CHƯA DUYỆT, coordinator là phiên gọi `board.py coord` đầu tiên.
"""
import os, sys, json, shutil, subprocess, time

TPL = os.path.dirname(os.path.abspath(__file__))
WORK_DIRS = ["coordination", "findings", "evidence", "logs", "entrypoints", "report"]
NEW_COLS = [("Trạng thái", "status"), ("Testcase", "testcase"), ("URL", "url"), ("Ghi chú", "note")]
START_LINE = ("> **Bắt đầu mọi phiên (kể cả khi user chỉ nói \"bắt đầu\"):** đọc `STATUS.md`, chạy "
              "`python tools/board.py join` để lấy tên phiên, rồi `python tools/board.py next <tên>` để nhận việc. "
              "Không có việc được giao thì không gửi request nào, báo user và dừng. Chỉ coordinator được duyệt, thêm việc "
              "và sửa STATUS.md.")


def die(msg):
    print("LỖI:", msg); sys.exit(1)


def run_py(proj, *args):
    r = subprocess.run([sys.executable, *args], cwd=proj, capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if r.returncode: die(f"{' '.join(args)}\n{r.stdout}\n{r.stderr}")
    return r.stdout


def add_columns(proj, cfg):
    """Thêm cột còn thiếu vào hàng tiêu đề + chú thích màu; trả về True nếu đã sửa file."""
    import openpyxl
    from openpyxl.styles import PatternFill, Font
    t = cfg["tracking"]; xlsx = os.path.join(proj, cfg["tracking_file"])
    missing = [(h, k) for h, k in NEW_COLS if not t.get(k)]
    wb = openpyxl.load_workbook(xlsx); ws = wb[t["sheet"]]
    col = ws.max_column
    for h, _ in missing:
        col += 1
        c = ws.cell(t["header_row"], col, h); c.font = Font(bold=True)
    # chú thích màu ở bên phải bảng
    lc = col + 2
    for i, (label, color) in enumerate([("Đã xong", "FF92D050"), ("Lỗi", "FFC00000"), ("Đang làm", "FFFFFF00")]):
        c = ws.cell(t["header_row"] + i, lc, label); c.fill = PatternFill("solid", fgColor=color)
    try:
        wb.save(xlsx)
    except PermissionError:
        die(f"{cfg['tracking_file']} đang mở trong Excel. Đóng file rồi chạy lại.")
    return bool(missing)


def fill(text, cfg):
    t = cfg.get("tracking") or {}
    roles = sorted({a.get("role") or "?" for a in cfg["accounts"]})
    rep = {"{NAME}": cfg["name"], "{DATE}": time.strftime("%Y-%m-%d"), "{TRACKING}": cfg.get("tracking_file") or "func_tracking.xlsx",
           "{TARGETS}": ", ".join(cfg["targets"] + cfg["in_scope"]) or "TODO", "{OUT_OF_SCOPE}": ", ".join(cfg["out_of_scope"]) or "(không ghi)",
           "{OOB}": cfg.get("oob", ""), "{ACCOUNT_COUNT}": str(len(cfg["accounts"])), "{ROLES}": ", ".join(roles) or "-",
           "{FUNC_COUNT}": str(t.get("functions", "?")), "{ROLE_COLS}": ", ".join(t.get("roles", {})) or "(không có, dựng ở Phase 0)"}
    for k, v in rep.items(): text = text.replace(k, v)
    return text


def initial_board(proj):
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    W = lambda desc, deps=(): {"state": "queued", "approved": False, "deps": list(deps), "desc": desc, "updated": now}
    ws = ["WS1", "WS2", "WS3", "WS4", "WS5", "WS6"]
    work = {
        "P0-roles": W("Phase 0: đăng nhập từng tài khoản, đối chiếu vai trò với Functrack, điền URL (chỉ đọc)"),
        "P0-crawl": W("Phase 0: crawl chỉ đọc mỗi vai trò + guest (tools/crawl.py)", ["P0-roles"]),
        "P0-analyze": W("Phase 0: entrypoints/ALL.md, role-matrix.md, recon.md, testcase theo URL", ["P0-crawl"]),
        "WS1": W("A01 BFLA / phân quyền dọc (test-plan.md §2)", ["P0-analyze"]),
        "WS2": W("A01 IDOR/BOLA ngang, phạm vi dữ liệu", ["P0-analyze"]),
        "WS3": W("A03 Injection: SQLi, XSS, SSTI, CSV", ["P0-analyze"]),
        "WS4": W("A07 Auth/session + A02 Crypto", ["P0-analyze"]),
        "WS5": W("A05 Misconfig + A06 Components", ["P0-analyze"]),
        "WS6": W("A04/A08/A09/A10: upload, logic, logging, SSRF", ["P0-analyze"]),
        "P2-chain": W("Phase 2: kiểm chứng, triage, nối chuỗi", ws),
        "P3-final": W("Phase 3: lockout, dọn dẹp", ["P2-chain"]),
        "P3-report": W("Phase 3: báo cáo", ["P2-chain"]),
    }
    json.dump({"coord": None, "sessions": {}, "work": work}, open(os.path.join(proj, "coordination", "board.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    open(os.path.join(proj, "coordination", "log.md"), "a", encoding="utf-8").write(
        f"# Nhật ký điều phối (chỉ ghi thêm)\n\n- {now} | - | bootstrap | khởi tạo board, mọi việc CHƯA DUYỆT\n")


def main():
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    if len(sys.argv) < 2: die(__doc__)
    proj = os.path.abspath(sys.argv[1]); check = "--check" in sys.argv
    if not os.path.isdir(proj): die(f"không có thư mục {proj}")
    if not os.path.exists(os.path.join(proj, "CLAUDE.md")): die("thiếu CLAUDE.md trong thư mục dự án")
    if os.path.exists(os.path.join(proj, "STATUS.md")) and not check:
        print(f"ĐÃ KHỞI TẠO: {proj} có STATUS.md. Không làm lại. Theo quy trình: board.py join → next."); sys.exit(2)

    # 1. tools
    os.makedirs(os.path.join(proj, "tools"), exist_ok=True)
    for f in os.listdir(os.path.join(TPL, "tools")):
        if f.endswith(".py") and not os.path.exists(os.path.join(proj, "tools", f)) and not check:
            shutil.copy2(os.path.join(TPL, "tools", f), os.path.join(proj, "tools", f))
    if check:
        sys.path.insert(0, os.path.join(TPL, "tools")); import project as P
        P.ENG = proj; cm = os.path.join(proj, "CLAUDE.md")
        c = P.parse_claude(cm); trk = P.find_tracking()
        print("targets:", c["targets"], "| out:", c["out_of_scope"], "| accounts:", len(c["accounts"]), "| secrets:", len(P.secrets(cm)))
        print("tracking:", trk, P.parse_tracking(trk) if trk else "KHÔNG CÓ"); return

    # 2. thư mục + cấu hình
    for d in WORK_DIRS: os.makedirs(os.path.join(proj, d), exist_ok=True)
    out = run_py(proj, "tools/project.py")
    cfg = json.load(open(os.path.join(proj, "project.json"), encoding="utf-8"))
    problems = []
    if not cfg["targets"]: problems.append("CLAUDE.md không có dòng '- Target: https://...'")
    if not cfg["accounts"]: problems.append("CLAUDE.md không có bảng tài khoản (cần cột 'Tên đăng nhập' + 'Mật khẩu')")
    if not cfg.get("tracking"): problems.append("không thấy func_tracking.xlsx")

    # 3. file tracking: lưu bản gốc, thêm cột
    if cfg.get("tracking"):
        src = os.path.join(proj, cfg["tracking_file"])
        shutil.copy2(src, os.path.join(proj, "logs", cfg["tracking_file"] + ".original"))
        if add_columns(proj, cfg):
            out = run_py(proj, "tools/project.py")
            cfg = json.load(open(os.path.join(proj, "project.json"), encoding="utf-8"))

    # 4. tài liệu từ mẫu
    for src, dst in [("STATUS.md", "STATUS.md"), ("test-plan.md", "test-plan.md"),
                     ("BRIEF-common.md", "coordination/BRIEF-common.md"), ("COORDINATOR.md", "coordination/COORDINATOR.md"),
                     ("BRIEF-P2.md", "coordination/BRIEF-P2.md"), ("BRIEF-P3.md", "coordination/BRIEF-P3.md"),
                     ("BUGFORM.md", "coordination/BUGFORM.md")]:
        p = os.path.join(proj, dst)
        if not os.path.exists(p):
            open(p, "w", encoding="utf-8").write(fill(open(os.path.join(TPL, "docs", src), encoding="utf-8").read(), cfg))
    if problems:
        open(os.path.join(proj, "STATUS.md"), "a", encoding="utf-8").write(
            "\n## ⚠ Vấn đề đầu vào (bootstrap)\n" + "".join(f"- {p}\n" for p in problems))

    # 5. board + dòng hướng dẫn đầu CLAUDE.md
    initial_board(proj)
    cm = os.path.join(proj, "CLAUDE.md"); text = open(cm, encoding="utf-8").read()
    if "board.py join" not in text:
        lines = text.split("\n", 1)
        open(cm, "w", encoding="utf-8").write(lines[0] + "\n\n" + START_LINE + "\n" + (lines[1] if len(lines) > 1 else ""))
    run_py(proj, "tools/board.py", "show")

    print(out)
    print("Đã khởi tạo:", proj)
    if problems: print("CẦN USER BỔ SUNG:\n  - " + "\n  - ".join(problems))
    print("Bước tiếp theo (coordinator): cd vào dự án → python tools/board.py join → python tools/board.py coord <tên> "
          "→ đọc coordination/COORDINATOR.md → lập kế hoạch → hỏi user duyệt Phase 0.")


if __name__ == "__main__":
    main()
