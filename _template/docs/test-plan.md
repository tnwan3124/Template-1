# Test plan: {NAME}

> Bản khung do bootstrap sinh ra. **Coordinator** điền các chỗ `TODO`, rồi trình user duyệt **từng phase**. Chưa được duyệt thì không gửi request nào tới target.
> Chuẩn: OWASP Top 10 **2021** cho phần phân loại, OWASP WSTG (latest) cho testcase. Chấm điểm bằng CVSS 4.0-B; lỗ hổng thư viện có CVE/advisory thì dùng điểm của nhà phát hành.

## 0. Đầu vào
- Target: {TARGETS}
- Out-of-scope: {OUT_OF_SCOPE}
- Tài khoản: {ACCOUNT_COUNT}, gồm các vai trò {ROLES}
- Functrack: `{TRACKING}`, ~{FUNC_COUNT} chức năng. Cột vai trò đọc được: {ROLE_COLS}

## 1. Quy tắc chung
1. RoE lấy theo `CLAUDE.md` của workspace: UA `HPTTest`, `HPTTest` trong free text, OOB {OOB}, log mọi request, không ghi mật khẩu.
2. Ưu tiên luồng UI bằng Playwright; chỉ replay raw request khi cần sửa tham số.
3. Tốc độ ≤ 3 req/s; lockout và brute-force để Phase 3.
4. Thao tác nhạy cảm phải được user duyệt riêng, theo `coordination/BRIEF-common.md`.
5. Phân tài khoản cho từng WS (bảng §3) để các phiên không đá nhau; Phase 0 kiểm tra xem tài khoản có chạy được nhiều phiên đồng thời không.

## 2. Các phase
### Phase 0: Recon và kiểm chứng đầu vào (chỉ đọc)
- **P0-roles:** đăng nhập từng tài khoản, chụp menu, so sánh với các cột vai trò trong Functrack. Ô lệch thì tô màu và thêm comment. Điền URL cho từng chức năng (định dạng `Menu › Chức năng → URL`), thêm dòng cho chức năng có trên web nhưng thiếu trong file.
- **P0-crawl:** `python tools/crawl.py <user> ...` cho một tài khoản mỗi vai trò, cộng thêm `guest`. Crawl chỉ đọc; link có từ khoá nguy hiểm chỉ được ghi lại, không mở. Trước đó chỉnh `project.json → crawl` (form login, public_paths, allow_paths).
- **P0-analyze:** `python tools/analyze_crawl.py` → `entrypoints/ALL.md`, `role-matrix.md`. Fingerprint stack, header, CSP, cookie. Viết `recon.md` (bề mặt tấn công mới, ưu tiên, câu hỏi cho user). Ghi testcase theo URL vào cột Testcase của Functrack.

### Phase 1: Test theo OWASP Top 10 2021 (các WS chạy song song, mỗi WS một phiên)
| WS | Hạng mục | WSTG chính | Agent gợi ý (`.claude/agents`) |
|---|---|---|---|
| WS1 | A01 BFLA / phân quyền dọc theo ma trận role (forced browsing mọi role × endpoint, mass assignment, CSRF) | ATHZ-02/03, SESS-05, INPV-20 | bizlogic-hunter |
| WS2 | A01 IDOR/BOLA ngang, phạm vi dữ liệu theo đơn vị, path traversal | ATHZ-01/04 | bizlogic-hunter, api-security |
| WS3 | A03 Injection: SQLi, XSS (reflected/stored/DOM), SSTI, CSV/formula, command | INPV-01..19, CLNT-01..03 | web-hunter, database-attacker |
| WS4 | A07 xác thực/phiên + A02 mật mã: login, quên mật khẩu, 2FA, cookie, TLS, lộ dữ liệu, Host header | ATHN-*, SESS-*, CRYP-* | api-security, crypto-analyzer |
| WS5 | A05 cấu hình sai + A06 thành phần lỗi thời: lộ file, debug, header, CORS, phiên bản và CVE, recon thụ động | CONF-*, INFO-* | vuln-scanner, supply-chain-auditor, osint-collector |
| WS6 | A04 logic, A08 toàn vẹn, A09 logging, A10 SSRF: upload, XXE, luồng duyệt, race, rate limit, audit log | BUSL-*, INPV-11, ATHZ | bizlogic-hunter, api-security |

TODO (coordinator): chỉnh danh sách WS theo đặc thù ứng dụng, ví dụ có API riêng hay LLM thì thêm WS7 với `ai-recon`/`llm-redteam`.

### Phase 2: Kiểm chứng, triage, nối chuỗi
Tái hiện độc lập mọi finding (poc-validator), soát định dạng và CVSS (risk-scorer), kết luận các mục `*-unconfirmed`, nối chuỗi tấn công (attack-planner). Thao tác ghi thêm phải xin duyệt riêng.

### Phase 3: Kết thúc
- **P3-final:** test lockout/brute-force/OTP/rate limit trên 1–2 tài khoản test với giới hạn cứng; dọn dẹp mọi đối tượng do pentest tạo; đăng nhập kiểm tra lại toàn bộ tài khoản.
- **P3-report:** viết `report/<NAME>-report.md` theo Report format, có thể dùng agent `report-generator`.

## 3. Phân tài khoản
TODO (coordinator): mỗi WS dùng tài khoản nào, tài khoản nào được phép đổi mật khẩu hoặc 2FA, tài khoản nào dùng cho lockout.

| WS | Tài khoản |
|---|---|
| WS1 | toàn bộ (chỉ đọc), ghi chỉ trên đối tượng test |
| WS2 | các cặp cùng vai trò, khác đơn vị |
| WS3 | TODO |
| WS4 | TODO (chỉ tài khoản `pt_*`/test) |
| WS5 | 1 tài khoản quyền cao + guest |
| WS6 | TODO |

## 4. Đầu ra
`findings/`, `evidence/`, `entrypoints/`, `role-matrix.md`, `recon.md`, Functrack cập nhật, `report/`.
