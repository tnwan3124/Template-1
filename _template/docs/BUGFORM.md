# Chuẩn viết một bug (form "New Vulnerability" trên bug tracker)

Dùng khi user yêu cầu "viết bug hoàn chỉnh" hoặc khi xuất finding sang bug tracker. Lưu file `findings/<ID>-form.md`.

## Quy tắc nội dung
- Phân loại theo **OWASP Top 10 2021**, có thêm tag và reference.
- **Kiểm tra false positive trước khi viết.** Ghi kết luận ở đầu file, có tối thiểu 1 đối chứng bằng role hoặc tài khoản không được phép.
- **CVSS 4.0 phản ánh đúng hiện trạng** và chỉ tính phần đã chứng minh, không phóng đại. Giải thích từng metric. Tính bằng `python tools/cvss4.py "<vector>"`.
- **Văn phong:**
  - không dùng các từ "nghiêm trọng" hay "rất nghiêm trọng";
  - không dùng đại từ "tôi", "bạn";
  - không lấy ví dụ so sánh với đời sống thường ngày;
  - súc tích, trang trọng, dùng đúng thuật ngữ pentest.
- **Mô tả:** gồm 2 đoạn, mỗi đoạn 2–3 dòng.
  - Đoạn 1: lỗ hổng là gì, khai thác thế nào.
  - Đoạn 2: ảnh hưởng và tác động.
- **Khuyến nghị:** 3–4 dòng, đánh số `1.`, `2.`. Với lỗi dạng validation có nhiều cách khắc phục thì liệt kê 2–3 cách, mỗi cách khoảng 2 dòng. Nếu có PoC sửa lỗi thì tách thành mục riêng.
- **Steps to Reproduce:** viết dạng `Bước 1: Truy cập website ... qua Burp Suite`, `Bước 2: ...`, `Bước N: Quan sát ...`. Ngắn gọn, ghi rõ tài khoản và vai trò đang dùng, **không ghi mật khẩu**.
- **Evidence:** dùng banner, đánh số tăng dần:
  - `Request/Response 1: <mô tả>` rồi tới request và response (đã bỏ header không liên quan, che cookie/CSRF/token/PII);
  - `Hình ảnh khai thác 1: <mô tả>` rồi tới ảnh (PII làm mờ, khung đỏ chỉ vào điểm lỗi).

## Khung file
```
# <ID>: nội dung điền form "New Vulnerability"
**Kiểm tra false positive:** <thật / false positive + lý do, đối chứng>

## Basic Information
**Title (English):** ...
**Title (Vietnamese):** ...
**Description (English)** (2 đoạn)
**Description (Vietnamese)** (2 đoạn)
**Category:** ...

## Target
Asset | HTTP Endpoint | URL | Method | Parameter | Function

## CVSS 4.0: <điểm> (<mức>)
Vector + giải thích từng metric + "Thiết lập trên form": các nút cần đổi so với mặc định

## Identifiers
CWE | CVE (nếu có) | OWASP Top 10 2021 | Tags

## Remediation
**Remediation (Vietnamese)** 1. 2. 3.
**Remediation (English)** 1. 2. 3.

## References
OWASP WSTG / Cheat Sheet / PortSwigger / advisory hoặc bản vá của vendor

## Steps to Reproduce
**Tiếng Việt** Bước 1..N
**English** Step 1..N

## Evidence
Danh sách banner, rồi tới ### Evidence 1..N

**Ghi chú cho pentester (không đưa vào form):** nguồn log thô, cách dựng lại request, sai lệch RoE nếu có.
```
