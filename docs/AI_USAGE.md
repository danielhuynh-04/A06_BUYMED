# Báo cáo Sử dụng AI (AI Usage Disclosure)

Tài liệu này trình bày trung thực vai trò của công cụ AI hỗ trợ và các bước kiểm chứng thực tế đã được thực hiện trong bài làm A06.

## 1. Phạm vi sử dụng AI

AI được sử dụng như trợ lý kỹ thuật trong các công đoạn sau:

1. **Phân tích yêu cầu & rà soát trường hợp biên**:
   - Hệ thống hóa các quy tắc nghiệp vụ từ `DE_BAI.md` và `DE_BAI.docx`, đối chiếu với `starter.py` và `report.txt`.
   - Xác định thứ tự ưu tiên loại bản ghi trong Bài 1, các ngưỡng biên (`520,000`, `1,080,000`, trần `95,000`) và các trường hợp chưa đặc tả rõ (ví dụ: `amount` không phải số nguyên nhưng không rỗng, cấu trúc `id` không hợp lệ trong batch JSON).
2. **Đề xuất cấu trúc module & sinh mã nguồn**:
   - Tổ chức mã nguồn theo kiến trúc tách biệt nghiệp vụ thuần túy và I/O (`src/clean_orders.py`, `src/pricing_core.py`, `src/discount_v1.py`, `src/discount_v2.py`).
   - Áp dụng phép toán số nguyên (`(base * 9) // 100`, `amount * 24600`) và kiểm tra kiểu số nguyên nghiêm ngặt loại trừ `bool`.
3. **Thiết kế bộ kiểm thử tự động & kịch bản đối soát**:
   - Xây dựng 87 test cases trong `tests/test_clean_orders.py`, `tests/test_discount_v1.py`, `tests/test_discount_v2.py` bằng `pytest` (bao gồm cả các regression tests sau kiểm toán QA độc lập).
   - Thiết kế kiểm thử hồi quy V2 so với V1 (`eligible == subtotal`) bằng danh sách điểm biên và 200 giao dịch giả lập với random seed cố định (`202606`), đối chiếu độc lập với công thức tham chiếu không import hàm production.
4. **Soạn thảo tài liệu kỹ thuật**:
   - Tổng hợp `README.md`, `docs/DESIGN_NOTES.md`, `docs/RUN_RESULTS.md`, `docs/QA_REPORT.md`.

## 2. Những kiểm tra và xác minh đã thực sự thực hiện

Trong môi trường làm việc thực tế tại workspace, toàn bộ các hạng mục sau đã được chạy và kiểm chứng bằng lệnh thực:

- **Kiểm tra dữ liệu đầu vào**: Kiểm tra trực tiếp 51 dòng của `orders.csv`, đối chiếu nội dung `DE_BAI.md` với XML bên trong `DE_BAI.docx`, tính toán lại tổng thô `21,830,152 VND` của `report.txt` và lập cầu nối đối soát chi tiết tới từng đồng về `9,849,600 VND`.
- **Thực thi chương trình thực tế**:
  - Chạy `python src/clean_orders.py` tạo `outputs/clean.csv`, `outputs/excluded.csv`, `outputs/summary.json`.
  - Chạy `python src/discount_v1.py` và `python src/discount_v2.py` ở cả chế độ đọc file và đọc `stdin` (kể cả luồng bytes có UTF-8 BOM).
- **Chạy bộ kiểm thử tự động**: Chạy `python -m pytest -v` với kết quả **87/87 test cases PASSED**.
- **Đối soát độc lập và kiểm tra tính toàn vẹn file gốc**:
  - So sánh SHA-256 của 7 file đầu vào gốc (`DE_BAI.docx`, `DE_BAI.md`, `orders.csv`, `report.txt`, `sample_v1.json`, `sample_v2.json`, `starter.py`) trước và sau khi thực hiện để xác nhận không chỉnh sửa dữ liệu gốc.
  - Kiểm tra độc lập tổng số dòng (`20 clean + 30 excluded = 50`), không có `order_id` trùng trong `clean.csv`, tổng doanh thu và doanh thu từng khách hàng tính trực tiếp từ `clean.csv` khớp với `summary.json`.

## 3. Trách nhiệm rà soát trước khi nộp bài

Toàn bộ mã nguồn, kết quả đối soát và tài liệu được sinh ra trong quá trình hỗ trợ đã được kiểm chứng tự động bằng các lệnh thực tế ghi lại trong `docs/RUN_RESULTS.md`. Trước buổi trao đổi kỹ thuật, ứng viên cần trực tiếp đọc lại toàn bộ mã nguồn trong `src/`, các bảng phân tích trong `docs/DESIGN_NOTES.md` và tự chạy lại các lệnh trong `README.md` để nắm vững mọi chi tiết thiết kế khi trình bày độc lập.

