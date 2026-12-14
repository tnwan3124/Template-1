# Brief Phase 3: kết thúc engagement

> Coordinator điền các chỗ `TODO` khi trình duyệt Phase 3. Trước Phase 3, user phải chốt cách hiển thị CVSS: B, BT hay điểm của vendor cho lỗ hổng thư viện.

Duyệt: TODO "<nguyên văn lời user>" (ngày). Trên board có hai việc:
- **P3-final:** làm §1 và §2, có gửi request tới target.
- **P3-report:** làm §3, chỉ đọc file, không gửi request.

## §1. Lockout / brute-force / OTP / rate limit (P3-final), A07, WSTG-ATHN-03
Giới hạn cứng (coordinator chỉnh nếu user yêu cầu):
- Chỉ dùng các tài khoản TODO (1–2 tài khoản test không quan trọng). **Không** dùng tài khoản admin hay tài khoản dùng chung.
- Mỗi tài khoản **tối đa 10 lần mật khẩu sai**, cách nhau ≥ 1 giây, chạy tuần tự. Không dùng wordlist; mật khẩu sai có dạng `HPTTest-wrong-N`.
- Dừng ngay khi thấy một trong các dấu hiệu: thông báo khoá, 429, `Retry-After`, captcha, hoặc nhập đúng mật khẩu vẫn bị từ chối.
- Không giả mạo IP qua `X-Forwarded-For`, trừ khi user duyệt riêng.

Các testcase:
1. Gửi sai liên tiếp tới khi bị khoá hoặc đủ 10 lần. Sau các mốc 5 và 10 lần, đăng nhập bằng mật khẩu đúng. Ghi lại:
   - số lần thì bị khoá, thời gian khoá;
   - khoá theo tài khoản hay theo IP;
   - thông báo có khác nhau giữa username tồn tại và không tồn tại (thử với username giả `hpttest-nouser-p3`).
2. Chỉ chạy nếu testcase 1 không khoá theo tài khoản: thử bypass bằng cách đổi hoa/thường hoặc thêm khoảng trắng vào username.
3. OTP / 2FA (nếu có): nhập OTP sai tối đa 6 lần, rồi nhập OTP đúng. Secret chỉ giữ trong bộ nhớ. Test xong tắt 2FA để trả lại trạng thái ban đầu.
4. Endpoint token / OTP / quên mật khẩu: tối đa 20 request với credential sai, cách nhau 0,5 giây. Ghi lại có rate limit hay không.
5. Nếu tài khoản bị khoá mà không tự mở: dừng, chạy `board.py block`, để coordinator xin user mở khoá.

Kết quả ghi vào `findings/P3-NN.md` (nếu là lỗ hổng) hoặc `findings/P3-results.md`.

## §2. Dọn dẹp (P3-final)
Chỉ dọn đối tượng **do engagement này tạo**, đối chiếu với danh sách dọn dẹp trong `STATUS.md` và log của từng WS. Mỗi lần xoá ghi lại id cùng trạng thái trước và sau. Thao tác xoá phải được user duyệt; user nên **gõ duyệt trực tiếp trong phiên P3-final**, vì lời duyệt chuyển tiếp có thể bị auto-mode chặn.

| Đối tượng | Ai tạo | Việc |
|---|---|---|
| TODO | | |

**KHÔNG** xoá dữ liệu có từ trước engagement, kể cả khi chứa chữ `HPTTest`. Chỉ liệt kê để báo khách hàng.
Kết quả ghi vào `findings/P3-cleanup.md`, gồm 2 bảng: **đã xoá** và **khách hàng cần xử lý**.

Kết thúc: đăng nhập lại toàn bộ tài khoản để kiểm tra trạng thái, chạy `python tools/mask_secrets.py --check` (phải báo 0), rồi `board.py done P3-final`.

## §3. Báo cáo (P3-report), chỉ đọc file
- Viết `report/<dự_án>-report.md` theo **Report format** trong `CLAUDE.md` của workspace. Có thể dùng agent `report-generator`.
- Mỗi finding trình bày theo 8 trường. Nếu khách hàng dùng form bug tracker thì xuất thêm theo `coordination/BUGFORM.md`.
- CVSS theo cách user đã chốt.
- Tên đăng nhập của tài khoản thì được ghi, **mật khẩu thì không**.
- Mục §4 Hạn chế: liệt kê mọi mục bị từ chối, bị hoãn, chưa có credential, tool offline, cùng khuyến nghị.
- Mục RoE deviations: lấy từ STATUS.md §5.
- Mục §5 Coverage: lấy từ `entrypoints/ALL.md` và cột Testcase/Trạng thái của Functrack.
- Đóng báo cáo bằng `python tools/mask_secrets.py --check`, rồi `board.py done P3-report`.
