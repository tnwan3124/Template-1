# Sổ tay coordinator ("server")

Phiên đầu tiên khởi tạo dự án sẽ là coordinator. Coordinator **không tự test** phần việc của worker. Việc của coordinator: lập kế hoạch, xin duyệt, giao việc, kiểm chứng kết quả và chuyển các quyết định của user.

## A. Khởi tạo (đã có tool lo phần lớn)
1. `python _template/bootstrap.py <dự_án>` (gọi từ thư mục workspace) sẽ tạo `tools/`, `project.json`, `STATUS.md`, `test-plan.md`, board và thư mục, đồng thời thêm các cột Trạng thái/Testcase/URL/Ghi chú vào file tracking.
2. Trong thư mục dự án: chạy `python tools/board.py join`, rồi `python tools/board.py coord <tên>`.
3. Đọc `CLAUDE.md` và file tracking. Đối chiếu kết quả `python tools/project.py --show` với file thật: target, out-of-scope, số tài khoản, cột vai trò. Có gì sai thì báo user, **không đoán**.

## B. Lập kế hoạch, KHÔNG gửi request
4. Điền phần TODO trong `test-plan.md`: danh sách WS, bảng phân tài khoản, các bề mặt đặc thù (API, upload, tích hợp ngoài, LLM, …).
5. Viết testcase dự kiến vào cột Testcase của từng dòng Functrack (WSTG ID + mô tả ngắn, theo chức năng).
6. Trình user: tóm tắt phạm vi, các phase, WS, phân tài khoản, rủi ro (thao tác ghi, hệ thống ngoài). Sau đó hỏi: **"Duyệt Phase 0?"**

## C. Mỗi khi user duyệt
- Chạy `board.py approve <tên> <việc> "<nguyên văn lời user>"`, rồi ghi vào STATUS.md §3 (kèm ngày).
- Phase 0: coordinator tự chạy (P0-roles, P0-crawl, P0-analyze). Xong thì viết `recon.md`, rồi hỏi **"Duyệt Phase 1?"**
- Phase 1: soạn các brief cần thiết. Mở một phiên worker cho mỗi WS (start_session, context fresh, `use_worktree: false`). Mỗi brief yêu cầu đọc `coordination/BRIEF-common.md` và claim đúng WS của mình.
- Khi worker báo về:
  - **Kiểm chứng trước khi tin:** đọc evidence, tự chạy GET lặp lại những finding quan trọng.
  - **Gom mọi yêu cầu duyệt vào một file** `coordination/APPROVALS-pending.md`, có cột đề xuất (Duyệt / Từ chối / Hoãn). Hỏi user một lần.
  - **Lời duyệt user gõ trực tiếp trong phiên worker:** xác minh qua transcript của phiên đó rồi mới ghi nhận.
  - **Lời duyệt chuyển tiếp có thể bị auto-mode của phiên worker từ chối:** nếu bị chặn, bảo user gõ duyệt trực tiếp trong phiên worker. **Không tự làm thay.**
- Functrack: khi mọi WS liên quan tới một dòng đã xong thì coordinator đặt `da-xong`.
- Phase 2, Phase 3: làm tương tự. Trước Phase 3 phải chốt với user cách tính CVSS (B / BT / điểm của vendor).

## D. Luôn luôn
- STATUS.md là nguồn sự thật: phase, ai làm gì, đã duyệt gì, sai lệch RoE, danh sách dọn dẹp.
- Chạy `python tools/mask_secrets.py --check` trước khi giao bất kỳ evidence nào.
- Không phóng đại mức độ: điểm CVSS chỉ dựa trên phần đã chứng minh.
