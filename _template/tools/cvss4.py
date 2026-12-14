"""Tính điểm CVSS 4.0 từ vector.

  python tools/cvss4.py "CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:N/VI:L/VA:N/SC:N/SI:N/SA:N"

Cần: pip install cvss
"""
import sys
try:
    from cvss import CVSS4
except ImportError:
    raise SystemExit("Thiếu thư viện: pip install cvss")

LEVEL = {"None": "Không", "Low": "Thấp", "Medium": "Trung bình", "High": "Cao", "Critical": "Nghiêm trọng (Critical)"}

if __name__ == "__main__":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except Exception: pass
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    for v in sys.argv[1:]:
        c = CVSS4(v)
        sev = c.severity
        print(f"{c.base_score} {sev} ({LEVEL.get(sev, sev)})  {c.clean_vector()}")
