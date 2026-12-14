# Engagement: TEN_DU_AN

## Authorized Scope
- Target: https://app.example-target.vn/
- In-scope subdomains: https://api.example-target.vn
- Out of scope: https://sso.example-third-party.vn, example-target.vn
- Loại: Greybox (có tài khoản)
- Thời gian: 2026-12-14 → 2026-12-25

## Ghi chú từ khách hàng
- (tuỳ chọn) chức năng nhạy cảm, giờ được phép test, đầu mối liên hệ...

## Test Accounts
| STT | Vai trò | Tên đăng nhập | Mật khẩu | Phạm vi dữ liệu |
|---|---|---|---|---|
| 1 | Quản trị (ADMIN) | admin_test | DoiMatKhauNay1 | Toàn hệ thống |
| 2 | Người dùng (USER) | user_a | DoiMatKhauNay2 | Đơn vị A |
| 3 | Người dùng (USER) | user_b | DoiMatKhauNay3 | Đơn vị B (cùng vai trò, khác đơn vị: dùng cho IDOR) |

## Tokens / API keys
| Tên | Giá trị | Ghi chú |
|---|---|---|
| API key đối tác test | xxxxxxxxxxxxxxxx | Header X-Api-Key |
