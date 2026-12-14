# claude-pentest-template

Workspace pentest dùng Claude Code. Repo chứa sẵn "bộ não" gồm RoE, quy trình, agent, lệnh `/pentest` và bộ tool. Với mỗi engagement, chỉ cần thả **một thư mục dự án** vào rồi nhắn **"bắt đầu"**.

```
claude-pentest-template/
├── CLAUDE.md               RoE, chuẩn finding, chuẩn báo cáo, quy trình bắt đầu / tiếp tục
├── QUY_TRINH_PENTEST.md    Quy trình Blackbox / Greybox / Whitebox
├── .claude/
│   ├── agents/             34 subagent (web-hunter, bizlogic-hunter, poc-validator, report-generator, ...)
│   ├── agents-disabled/    agent đã tắt; chuyển sang agents/ nếu cần
│   └── commands/           /pentest, /recommend, /agents-for, /project-memory
├── .mcp.json               Burp MCP + mobile-mcp
├── _template/              bootstrap.py, tools/, docs/ (STATUS, test-plan, brief P1-P3, BUGFORM), sample/
└── <ten_du_an>/            ← BẠN THÊM (không bao giờ bị commit)
```

## Cài đặt (một lần)
```powershell
git clone <repo-url> pentest; cd pentest
pip install -r requirements.txt
python -m playwright install chromium
```

Cài đặt tuỳ chọn:
- **Burp MCP:** sửa đường dẫn `mcp-proxy-all.jar` trong `.mcp.json`, mở Burp và bật extension MCP (SSE `127.0.0.1:9876`). Nếu Burp không chạy, traffic được log bằng HAR/text.
- **mobile-mcp:** cần Node.js (`npx`). Chỉ dùng khi test mobile.
- **OOB:** mặc định dùng endpoint trong `CLAUDE.md`. Để đổi cho một dự án, thêm dòng `- OOB: https://...` vào `CLAUDE.md` của dự án đó.

## Mỗi engagement
1. Tạo thư mục `<ten_du_an>/` ngay trong repo, gồm 2 file:
   - **`CLAUDE.md`:** dòng `- Target: https://...`, `- Out of scope: ...`, bảng tài khoản (cột **Tên đăng nhập**, **Mật khẩu**, Vai trò, Phạm vi), và Token / API key nếu có. Mẫu: [`_template/sample/CLAUDE.md`](_template/sample/CLAUDE.md).
   - **`func_tracking.xlsx`:** hàng tiêu đề có cột **Chức năng** và/hoặc **URL**, thêm các cột vai trò ghi Có/Không nếu có. Mẫu: [`_template/sample/func_tracking.xlsx`](_template/sample/func_tracking.xlsx).
2. Mở Claude Code **tại thư mục gốc của repo**, không mở trong thư mục dự án, rồi nhắn `bắt đầu` hoặc `/pentest <ten_du_an>`.
3. Phiên đầu tiên trở thành **coordinator ("server")**. Nó chạy bootstrap, đọc đầu vào, viết `test-plan.md` và testcase, rồi **hỏi duyệt Phase 0**. Chưa được duyệt thì không có request nào gửi tới target.
4. Các phase sau, mỗi phase đều cần bạn duyệt:
   - **Phase 0:** recon chỉ đọc.
   - **Phase 1:** WS1–WS6 theo OWASP Top 10 2021, mỗi WS chạy trong một phiên worker.
   - **Phase 2:** kiểm chứng và nối chuỗi.
   - **Phase 3:** lockout, dọn dẹp, viết báo cáo.

   Trạng thái được lưu trên đĩa (`STATUS.md`, `coordination/`), nên có thể đóng hoặc mở lại phiên bất kỳ lúc nào. Muốn tiếp tục thì nhắn `bắt đầu <ten_du_an>`.

Muốn kiểm tra cách đọc đầu vào mà không ghi gì: `python _template/bootstrap.py <ten_du_an> --check`.

## An toàn dữ liệu
- `.gitignore` theo kiểu **whitelist**: chỉ các file của template được theo dõi. Thư mục dự án (tài khoản, evidence, log) không bao giờ bị commit. **Đừng dùng `git add -f`** với file trong thư mục dự án.
- Mật khẩu và token chỉ nằm trong `<ten_du_an>/CLAUDE.md`. `tools/mask_secrets.py` sẽ che chúng trong mọi log và evidence.
