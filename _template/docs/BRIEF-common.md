# Brief chung cho mọi worker: {NAME}

## Khởi động
1. Đọc: `CLAUDE.md` của workspace (RoE, Findings format), `CLAUDE.md` của dự án (scope, tài khoản), `STATUS.md`, `test-plan.md` (phần WS của mình) và file này.
2. Chạy `python tools/board.py join`, rồi `python tools/board.py claim <tên> <WS>` (hoặc `next <tên>`). Nếu việc chưa được duyệt thì **không gửi request**.

## Scope và RoE
- Chỉ gửi request tới: {TARGETS}. Out-of-scope: {OUT_OF_SCOPE}. Redirect sang host khác: chỉ phân tích dữ liệu gửi đi, **không test**.
- UA `HPTTest`; free text luôn chứa `HPTTest`; OOB chỉ dùng {OOB}; tốc độ ≤ 3 req/s, không chạy brute-force song song.
- Payload an toàn, đủ biến thể để bao phủ testcase nhưng không phá huỷ dữ liệu.

## Chính sách thao tác ghi
- **Không cần hỏi:** request đọc; probe không phá huỷ trên **đối tượng test** (đơn vị, tài khoản test, hoặc đối tượng tự tạo), có `HPTTest`, và khôi phục ngay sau đó.
- **Gom thành danh sách và `block` chờ duyệt:**
  - tạo/xoá user, role, quyền, đối tác;
  - đổi mật khẩu tài khoản không phải `pt_*`/test;
  - gửi thông báo/email; duyệt/từ chối nghiệp vụ;
  - import thật; xoá hoặc xoá hàng loạt (**kể cả với id không tồn tại**);
  - đổi cài đặt; bật/tắt 2FA hoặc ký số; tải file.

  Ghi vào `findings/<WS>-approval-requests.md` với các cột: hành động | đối tượng | mục đích | rủi ro | cách dọn dẹp.
- **Cấm:** kích hoạt tích hợp hay đồng bộ ra hệ thống ngoài; lockout/brute-force (Phase 3); dùng credential chưa được cấp.

## Bài học đã rút ra (bắt buộc)
- **Trước khi POST một form, xác định nút submit mặc định.** Form có nhiều nút thì phải chọn đúng nút; Enter hay `form.submit()` có thể kích hoạt nút đầu tiên, ví dụ "Tạo lại khoá".
- **Lưu một form có thể làm server gọi ra hệ thống ngoài** (EMR, Bộ/Trung ương, SSO, …). Nếu thấy lỗi cURL hoặc host lạ trong response thì dừng, ghi sai lệch RoE và báo coordinator.
- **Sửa một bản ghi đã đồng bộ hoặc đã gửi có thể tự xếp hàng gửi lại.** Chỉ sửa bản ghi test chưa đồng bộ.
- **HAR của Playwright ghi mật khẩu dạng rõ.** Chạy `python tools/mask_secrets.py` ngay sau khi ghi HAR.
- **Kiểm tra lại mọi khẳng định trước khi ghi finding.** Chứng minh 2 lần, có đối chứng bằng một role hoặc tài khoản không được phép.

## Theo dõi
- Heartbeat: `board.py note <WS> <tên> "<tiến độ>"` mỗi 30 phút.
- Functrack: `MSYS_NO_PATHCONV=1 python tools/set_status.py <dòng|URL|tên> dang-lam|loi ["ghi chú"]`. Khi xong, ghi chú `[WSx] xong: …`. **Không đặt da-xong.**
- Entry point mới ghi vào `entrypoints/<WS>.md` theo dạng `Function | URL | HTTP method | parameters`.

## Finding
- Lưu ở `findings/<WS>-NN.md`, đủ 8 trường theo `CLAUDE.md` của workspace, CVSS 4.0-B (tính bằng thư viện `cvss`), không phóng đại.
- Evidence ở `evidence/<WS>/`, đã che cookie, token, CCCD, số điện thoại, email thật. Đánh số evidence khớp với Affected location.
- Mục chưa kiểm chứng ghi vào `findings/<WS>-unconfirmed.md`.

## Kết thúc lượt
Báo cáo bằng bảng: finding | CVSS | trạng thái; mục cần duyệt; đối tượng đã tạo hoặc chưa dọn; sai lệch RoE.
