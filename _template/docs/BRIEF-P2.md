# Brief Phase 2 (P2-chain): kiểm chứng, triage, nối chuỗi tấn công

> Coordinator điền các chỗ `TODO` khi trình duyệt Phase 2, rồi ghi nguyên văn lời duyệt của user vào đây.

Duyệt: TODO "<nguyên văn lời user>" (ngày). Phạm vi duyệt giống Phase 1: chỉ đọc, cộng thêm probe không phá huỷ trên đối tượng test.
**Chưa duyệt:** TODO (liệt kê các thao tác ghi còn treo trong `coordination/APPROVALS-pending.md`). Gặp các mục này thì ghi vào `findings/P2-approval-requests.md`, chạy `board.py block`, rồi làm tiếp phần khác.

**Đọc trước:** `CLAUDE.md` của workspace và của dự án, `STATUS.md`, `coordination/BRIEF-common.md`, `test-plan.md` §Phase 2, và toàn bộ `findings/*.md`.

## 1. Kiểm chứng lại mọi finding (agent gợi ý: poc-validator)
- Tái hiện mỗi finding **1 lần độc lập**: dùng script riêng, phiên đăng nhập mới, UA HPTTest. Thao tác ghi chỉ được lặp lại đúng thao tác đã duyệt; ưu tiên dùng id không tồn tại hoặc đối tượng test.
- Kiểm tra từng file có:
  - đủ 8 trường theo `CLAUDE.md` gốc;
  - evidence đánh số khớp với Affected location;
  - tên finding đúng công thức;
  - vector CVSS 4.0 chỉ dựa trên phần **đã chứng minh**. Tính lại bằng `python tools/cvss4.py "<vector>"`.
- Ghi kết quả vào `findings/P2-validation.md` theo cột: ID | tái hiện được? | ghi chú | đã sửa gì.

## 2. Triage các mục chưa xác nhận
Đọc mọi file `findings/*-unconfirmed.md`. Mỗi mục phải kết luận thành **finding**, **âm tính**, **hạn chế** hoặc **cần duyệt**. Các lỗi 500, lộ stack hoặc route, thiếu validate có thể gộp thành 1 finding Low/Informational nếu đủ bằng chứng.

## 3. Nối chuỗi tấn công (attack-planner / exploit-chainer)
Chỉ nối những finding **đã kiểm chứng**. Mỗi chuỗi cần có:
- các bước;
- điều kiện tiên quyết;
- tác động gộp;
- CVSS của chuỗi (chỉ nâng điểm khi chứng minh được trọn vẹn);
- tham chiếu tới evidence của từng bước.

Ghi vào `findings/P2-chains.md`.

## 4. Đầu ra
- Finding mới đặt ở `findings/P2-NN.md`, evidence ở `evidence/P2/`, traffic ở `logs/P2/`.
- Sau khi ghi HAR phải chạy `python tools/mask_secrets.py`.
- Chạy `board.py note` mỗi 30 phút.
- Xong thì chạy `board.py done P2-chain` và báo cáo theo bảng: đã kiểm chứng | bị sửa hoặc bác | mới | chuỗi | cần duyệt.
- **Không** đặt `da-xong` trên Functrack; chỉ ghi chú `[P2] ...`.
