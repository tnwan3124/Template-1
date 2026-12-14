# Template dự án pentest

## Cách dùng
1. Tạo thư mục `<ten_du_an>/` ngay trong workspace, cùng cấp với `_template/`. Thư mục chỉ cần có 2 file:
   - `CLAUDE.md`, gồm:
     - dòng `- Target: https://...` và dòng `- Out of scope: ...`;
     - bảng tài khoản có cột **Tên đăng nhập** và **Mật khẩu** (thêm Vai trò, Phạm vi nếu có);
     - bảng Token/API key nếu có.

     Xem mẫu `sample/CLAUDE.md`.
   - `func_tracking.xlsx`: một hàng tiêu đề có cột **Chức năng** và/hoặc **URL**, cùng các cột vai trò ghi Có/Không nếu có. Xem mẫu `sample/func_tracking.xlsx`.
2. Mở Claude Code tại thư mục workspace rồi gõ `bắt đầu` hoặc `/pentest <ten_du_an>`.
3. Phiên đầu tiên làm coordinator ("server"):
   - chạy `bootstrap.py` và đọc đầu vào;
   - viết `test-plan.md` cùng testcase;
   - **hỏi duyệt Phase 0**.

   Chưa được duyệt thì không có request nào được gửi tới target.
4. Từ đó trở đi, mỗi phase đều cần duyệt. Phase 1 có 6 WS chạy song song, mỗi WS là một phiên worker. Trạng thái được lưu ở `STATUS.md` và `coordination/`.

## Bootstrap làm gì
- Chép `tools/` vào dự án và sinh `project.json` (target, cột tracking, cấu hình crawler; không chứa bí mật).
- Thêm các cột Trạng thái / Testcase / URL / Ghi chú vào file tracking. Bản gốc được lưu ở `logs/`.
- Tạo `STATUS.md`, `test-plan.md`, `coordination/`, `findings/`, `evidence/`, `entrypoints/`, `report/`. Board có sẵn P0, WS1–6, P2, P3, tất cả ở trạng thái **chưa duyệt**.
- `python _template/bootstrap.py <du_an> --check` chỉ kiểm tra cách đọc đầu vào, không ghi gì.
