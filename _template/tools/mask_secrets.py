"""Che mật khẩu / token (lấy từ CLAUDE.md) trong mọi file log, evidence, finding, báo cáo của dự án.

  python tools/mask_secrets.py           # che tại chỗ
  python tools/mask_secrets.py --check   # chỉ liệt kê; exit 1 nếu còn file chứa bí mật

Chạy sau MỖI lần ghi HAR/log có request đăng nhập hoặc header Authorization. Trước khi giao evidence, --check phải báo 0.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import project

SKIP_EXT = ('.xlsx', '.xlsm', '.png', '.jpg', '.jpeg', '.gif', '.zip', '.pdf', '.docx')
MASK = "***MASKED***"


def main():
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    check = "--check" in sys.argv
    vals = project.secrets(); total = 0
    for root, dirs, files in os.walk(project.ENG):
        dirs[:] = [d for d in dirs if d not in (".git", "node_modules", "__pycache__")]
        for f in files:
            p = os.path.join(root, f)
            if (f == "CLAUDE.md" and root == project.ENG) or f.endswith(SKIP_EXT): continue
            try: raw = open(p, "rb").read()
            except OSError: continue
            d = raw.decode("utf-8", "surrogateescape")
            n = sum(d.count(v) for v in vals)
            if not n: continue
            total += 1
            print(("CÓ BÍ MẬT " if check else "đã che ") + f"{n:3} {os.path.relpath(p, project.ENG)}")
            if not check:
                for v in vals: d = d.replace(v, MASK)
                open(p, "wb").write(d.encode("utf-8", "surrogateescape"))
    print(f"{'Phát hiện' if check else 'Đã che'}: {total} file ({len(vals)} giá trị bí mật từ CLAUDE.md)")
    return 1 if (check and total) else 0


if __name__ == "__main__":
    sys.exit(main())
