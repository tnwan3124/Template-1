# STATUS: {NAME}

> **Mọi phiên mới đọc file này trước.** Trạng thái dự án nằm trên đĩa, không nằm trong cuộc trò chuyện.
> 1. Chạy `python tools/board.py join`, nhận tên phiên.
> 2. Chạy `python tools/board.py next <tên>`, nhận một việc đã duyệt. Nếu không có việc nào thì **không gửi request nào tới target**, báo user rồi dừng.
> 3. Trong lúc làm: chạy `board.py note` mỗi 30 phút. Cần user duyệt thì chạy `board.py block`. Xong thì `board.py done`. Bỏ dở thì `board.py release`.
> 4. Chỉ **coordinator** (tên ghi trên board) được duyệt việc, thêm việc và sửa file này. Coordinator không tự hết hạn; muốn thay phải có user yêu cầu: `board.py coord <tên> "<nguyên văn lời user>"`.
> 5. Functrack: worker đặt `dang-lam`/`loi` và ghi chú `[WSx] xong`. **Chỉ coordinator đặt `da-xong`.**

## 1. Đang ở đâu
- **Phase hiện tại:** Khởi tạo xong ({DATE}). Coordinator đang lập kế hoạch, **chưa gửi request nào tới target**.
- **Bước tiếp theo:** coordinator viết `test-plan.md` và cột Testcase trong `{TRACKING}`, rồi trình user duyệt Phase 0.

## 2. Đã làm xong
- {DATE}: bootstrap. Đã tạo `tools/`, `project.json`, board và các thư mục. Bản gốc của file tracking được lưu ở `logs/{TRACKING}.original`.

## 3. Được phép / Cấm
**Đã duyệt** (chỉ ghi kèm nguyên văn lời user và ngày):
- (chưa có)

**Chưa duyệt, phải hỏi user trước:** mọi gửi request tới target cho đến khi Phase 0 được duyệt.

**KHÔNG BAO GIỜ làm khi chưa có duyệt riêng:**
- tạo, xoá hoặc sửa user/role/quyền/đối tác; đổi mật khẩu; gửi thông báo, email hay SMS; duyệt/từ chối nghiệp vụ;
- import vào dữ liệu thật; xoá (kể cả xoá hàng loạt với id không tồn tại); thay đổi cài đặt hệ thống;
- kích hoạt đồng bộ hoặc tích hợp ra hệ thống ngoài;
- test lockout/brute-force (chỉ làm ở Phase 3);
- tải file thực thi/zip;
- gửi traffic tới host out-of-scope: {OUT_OF_SCOPE}.

**Luôn luôn:**
- UA `HPTTest`; mọi ô nhập tự do phải chứa `HPTTest`;
- log mọi request (Burp nếu có, nếu không thì HAR/text trong `logs/<WS>/`);
- OOB chỉ dùng {OOB};
- payload an toàn;
- không chép mật khẩu/token vào bất kỳ file nào, chạy `python tools/mask_secrets.py` sau khi ghi HAR;
- cập nhật Functrack và board.

## 4. Bản đồ file
| File | Nội dung |
|---|---|
| `CLAUDE.md` | Scope, tài khoản, token (do user cấp). **Không sao chép bí mật ra ngoài file này.** |
| `{TRACKING}` | Chức năng/endpoint × vai trò, cùng các cột Trạng thái / Testcase / URL / Ghi chú |
| `project.json` | Cấu hình tool (target, cột tracking, cấu hình crawler). Không chứa bí mật |
| `test-plan.md` | Kế hoạch đã trình user |
| `coordination/` | `board.json`, `BOARD.md`, `log.md`, brief cho worker, danh sách chờ duyệt |
| `entrypoints/` | `Function \| URL \| HTTP method \| parameters` (ALL.md và từng WS) |
| `findings/` | Finding theo 8 trường, `*-unconfirmed.md`, yêu cầu duyệt |
| `evidence/`, `logs/` | Bằng chứng đã che dữ liệu nhạy cảm, traffic log |
| `report/` | Báo cáo cuối |

## 5. Quyết định và ghi chú
- "Lỗi" trên Functrack nghĩa là chức năng hỏng hoặc không test được, không có nghĩa là có lỗ hổng.
- Mọi sai lệch RoE (request ngoài scope, thao tác ghi ngoài ý muốn, …) phải ghi ở đây để đưa vào mục RoE của báo cáo.
- Danh sách dọn dẹp Phase 3: ghi id mọi đối tượng do pentest tạo mà chưa xoá.
