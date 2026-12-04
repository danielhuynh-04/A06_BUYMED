# Báo cáo Sử dụng AI & Kiến trúc Prompt Engineering (AI Usage & Agent Workflow)

Tài liệu này trình bày trung thực cách ứng viên điều phối **AI Agent** và áp dụng các kỹ thuật **Prompt Engineering** có hệ thống để thiết kế, xây dựng, kiểm toán và xác minh bài thực hành A06 — đồng thời giữ nguyên ranh giới giữa tự động hóa bằng AI và kiểm chứng thực tế.

---

## 1. Kiến trúc điều phối AI Agent theo mô hình Hai Pha (Maker–Checker / Builder–Auditor)

Thay vì dùng AI theo kiểu hỏi–đáp một lần (one-shot code generation) dễ sinh lỗi ngầm hoặc test thiên vị, bài làm được điều khiển theo **pipeline 2 vai trò đối lập (Adversarial Two-Agent Workflow)**:

```text
[Nguồn đề bài: DE_BAI.md / DE_BAI.docx / dữ liệu thô]
                        │
                        ▼
  ┌──────────────────────────────────────────────┐
  │ PHA 1 — BUILDER AGENT (Master Prompt)        │
  │ • Phân tích đa nguồn & lập Ma trận RTM       │
  │ • Triển khai module hóa & tách I/O           │
  │ • Tự sinh test biên, test hồi quy V1 vs V2   │
  │ • Tạo tài liệu & gói nộp ban đầu (74 tests)  │
  └──────────────────────┬───────────────────────┘
                         │  (Artifact handoff)
                         ▼
  ┌──────────────────────────────────────────────┐
  │ PHA 2 — ADVERSARIAL QA AUDITOR AGENT         │
  │ • Zero-Trust Review (không tin code/README)  │
  │ • Đối soát độc lập không import code chính   │
  │ • Kiểm thử phá hoại (fuzzing biên dị thường) │
  │ • Phân loại lỗi: CRITICAL/HIGH/MEDIUM/LOW    │
  └──────────────────────┬───────────────────────┘
                         │  (Phát hiện 2 MEDIUM + 4 LOW)
                         ▼
  ┌──────────────────────────────────────────────┐
  │ VÒNG SỬA LỖI TỐI THIỂU & XÁC MINH LẠI        │
  │ • Vá surgical tại pricing_core.py            │
  │ • Thêm regression tests (74 -> 87 PASSED)    │
  │ • Xuất docs/QA_REPORT.md & đóng gói lại ZIP  │
  └──────────────────────────────────────────────┘
```

---

## 2. Chi tiết các kỹ thuật Prompt Engineering đã áp dụng

### 2.1. Multi-Role Framing & Separation of Concerns
- **Pha 1 (Builder)** được gán đồng thời nhiều góc nhìn chuyên môn (*Python Engineer, Data Engineer, Data Quality Engineer, Software Architect, QA Engineer*), ép AI cân bằng giữa cấu trúc module sạch (`pricing_core.py` tách khỏi `clean_orders.py`, `discount_v1.py`, `discount_v2.py`), tính tái lập và kiểm soát chất lượng dữ liệu.
- **Pha 2 (Auditor)** được tách vai trò hoàn toàn thành *Independent QA Engineer & Senior Code Reviewer* với chỉ thị rõ: *"Bạn không phải người viết phiên bản code ban đầu. Không tin tưởng mặc định vào code, README, kết quả test hoặc lời giải thích của người phát triển."* Kỹ thuật **Persona Isolation** này triệt tiêu thiên kiến tự xác nhận (confirmation bias) thường gặp khi cùng một prompt vừa viết code vừa viết test.

### 2.2. Staged Execution Gating & Requirement Traceability (Chain-of-Workflow)
- **Khóa trình tự thực thi**: Prompt Pha 1 bắt buộc Agent đi qua các cổng tuần tự (*Kiểm kê file & đối chiếu `.md` với `.docx` -> Lập bảng truy vết yêu cầu RTM -> Bài 1 -> V1 -> V2 -> Kiểm thử -> Tài liệu*) và gắn điều kiện chặn: *"Không bắt đầu lập trình trước khi hiểu các quy tắc nghiệp vụ"*.
- **Định hướng kỹ thuật qua bối cảnh năng lực (Context Conditioning) kèm lọc bảo mật**: Cung cấp nguyên tắc thiết kế chuẩn công nghiệp (determinism, idempotency, separation of business logic & I/O, no over-engineering), đồng thời đặt ràng buộc cứng **tuyệt đối không rò rỉ thông tin cá nhân, CV hay thông tin đăng nhập** vào mã nguồn hoặc tài liệu nộp bài.

### 2.3. Specification Disambiguation & Edge-Case Pinning
Thay vì mô tả yêu cầu mơ hồ, các prompt khóa chặt các bẫy kỹ thuật đặc thù:
- **Bẫy kiểu dữ liệu Python**: Chỉ rõ `bool` là lớp con của `int` (`isinstance(True, int) == True`), ép dùng kiểm tra nghiêm ngặt và từ chối `float`, chuỗi, `null`.
- **Bẫy làm tròn số thực & tiền tệ**: Cấm dùng số thực gây sai số biểu diễn, ép phép toán nguyên `(base * 9) // 100` và `amount * 24600`.
- **Bẫy truthiness với giá trị `0`**: Ràng buộc giữ đơn hàng `amount = 0` và khách hàng có doanh thu hợp lệ `0` trong `revenue_by_customer`.
- **Bẫy thứ tự ưu tiên & trạng thái trùng**: Khóa chặt 5 mã lý do theo đúng thứ tự `DUPLICATE -> STATUS -> MISSING_AMOUNT -> NEGATIVE_AMOUNT -> CURRENCY`, đánh dấu `order_id` đã gặp ngay cả khi dòng đầu bị loại (như trường hợp `O012` ở dòng 31 và 37).
- **Xử lý điểm chưa đặc tả (Unspecified Behavior Guardrail)**: Cấm tự ý chế mã lý do mới hoặc âm thầm ép kiểu dữ liệu bất thường; yêu cầu ném lỗi tường minh và ghi nhận vào `DESIGN_NOTES.md`.

### 2.4. Negative Constraints & Anti-Hallucination Guardrails
Các luật phủ định được dùng làm hàng rào chống ảo giác (hallucination) và lối tắt sai:
- *"Không tự ý đưa mô hình AI/ML vào chương trình tính tiền."* (Tránh over-engineering bằng LLM cho nghiệp vụ xác định).
- *"Không mặc định rằng `report.txt` hoặc `starter.py` đã đúng."* (Chống neo nhận thức theo dữ liệu/code mẫu cố tình sai).
- *"Không được tạo expected result bằng cách gọi chính hàm production đang kiểm thử."* (Anti-Tautology Testing).
- *"Không được tuyên bố test thành công nếu chưa thực sự chạy; phải phân biệt rõ kết quả đã xác minh và giả định chưa xác minh."* (Evidence-based Reporting).
- *"Không sửa trực tiếp các file đầu vào gốc."* (Data Immutability).

### 2.5. Adversarial / Destructive Prompting & Severity Triage
Prompt Pha 2 liệt kê có chủ đích danh mục tấn công biên (*số nguyên quá lớn, JSON đầu ra sai chuẩn, `NaN`, `bool`, `eligible` vs `subtotal` tại ngưỡng `1,080,000`, assertion yếu, test phụ thuộc production code*) và yêu cầu chấm điểm theo thang **`CRITICAL / HIGH / MEDIUM / LOW / PASS`**.

**Hiệu quả thực tế đo được của vòng kiểm toán Pha 2**:
- Phát hiện **2 lỗi `MEDIUM`** mà Pha 1 đã bỏ sót:
  1. `json.loads()` trong `src/pricing_core.py` chưa giới hạn/xử lý token số nguyên > 4,300 chữ số (giới hạn `sys.get_int_max_str_digits` của Python 3.10+), gây sập cả batch kèm raw traceback khi một phần tử chứa số quá dài.
  2. `json.dumps()` chưa bật `allow_nan=False` và `make_error_result()` chưa lọc `float('nan')`/`float('inf')` trong `id`, dẫn đến đầu ra `{"id": NaN, ...}` vi phạm chuẩn JSON RFC 8259.
- Phát hiện **4 lỗi `LOW`** ở bộ kiểm thử: test đối soát còn import hằng số `USD_TO_VND_RATE` từ module sản xuất; test CLI Bài 1 chỉ kiểm tra `.exists()` thay vì kiểm tra nội dung; thiếu test giao thoa `subtotal = 1,080,000` với `eligible = 520,000 / 520,001` và thiếu test `subtotal` sai kiểu đi kèm `eligible` nguyên trong V2.
- Sau khi vá tối thiểu và bổ sung regression tests, số test tự động tăng từ **74 lên 87 test cases (87/87 PASSED)**.

---

## 3. Phạm vi sử dụng AI trong từng sản phẩm

1. **Phân tích yêu cầu & rà soát trường hợp biên**:
   - Hệ thống hóa các quy tắc nghiệp vụ từ `DE_BAI.md` và `DE_BAI.docx`, đối chiếu với `starter.py` và `report.txt`.
   - Xác định thứ tự ưu tiên loại bản ghi trong Bài 1, các ngưỡng biên (`520,000`, `1,080,000`, trần `95,000`) và các trường hợp chưa đặc tả rõ.
2. **Đề xuất cấu trúc module & sinh mã nguồn**:
   - Tổ chức mã nguồn tách biệt nghiệp vụ thuần túy và I/O (`src/clean_orders.py`, `src/pricing_core.py`, `src/discount_v1.py`, `src/discount_v2.py`).
   - Áp dụng phép toán số nguyên và kiểm tra kiểu nghiêm ngặt loại trừ `bool`.
3. **Thiết kế bộ kiểm thử tự động & kiểm toán độc lập**:
   - Xây dựng 87 test cases bằng `pytest` (`tests/test_clean_orders.py`, `tests/test_discount_v1.py`, `tests/test_discount_v2.py`).
   - Kiểm thử hồi quy V2 vs V1 (`eligible == subtotal`) trên toàn bộ điểm biên và 200 giao dịch ngẫu nhiên seed cố định (`202606`), đối chiếu độc lập không import hàm production.
4. **Soạn thảo tài liệu kỹ thuật**:
   - Tổng hợp `README.md`, `docs/DESIGN_NOTES.md`, `docs/RUN_RESULTS.md`, `docs/QA_REPORT.md` và tài liệu này.

---

## 4. Những kiểm tra và xác minh thực tế đã thực hiện

Trong môi trường thực thi tại workspace, toàn bộ các hạng mục sau đã được chạy trực tiếp bằng lệnh thực:

- **Kiểm tra dữ liệu đầu vào**: Kiểm tra trực tiếp 51 dòng của `orders.csv`, đối chiếu nội dung `DE_BAI.md` với XML bên trong `DE_BAI.docx`, tính toán lại tổng thô `21,830,152 VND` của `report.txt` và lập cầu nối đối soát chi tiết tới từng đồng về `9,849,600 VND`.
- **Thực thi chương trình thực tế**:
  - Chạy `python src/clean_orders.py` tạo `outputs/clean.csv`, `outputs/excluded.csv`, `outputs/summary.json`.
  - Chạy `python src/discount_v1.py` và `python src/discount_v2.py` ở cả chế độ đọc file, đọc `stdin` (kể cả UTF-8 BOM) và payload phá hoại (`NaN`, số nguyên 5,000 chữ số).
- **Chạy bộ kiểm thử tự động**: Chạy `python -m pytest -v` với kết quả **87/87 test cases PASSED** và xác minh chạy lại trực tiếp trên gói `A06_BUYMED_SUBMISSION.zip` sau khi giải nén vào thư mục tạm.
- **Đối soát độc lập và toàn vẹn file gốc**:
  - Đối chiếu SHA-256 của cả 7 file đầu vào gốc (`DE_BAI.docx`, `DE_BAI.md`, `orders.csv`, `report.txt`, `sample_v1.json`, `sample_v2.json`, `starter.py`) để xác nhận không chỉnh sửa dữ liệu gốc.
  - Kiểm tra độc lập 7 bất biến dữ liệu Bài 1 (`20 clean + 30 excluded = 50`, không trùng `order_id` trong `clean.csv`, tổng `clean.csv` và `revenue_by_customer` cùng khớp `9,849,600 VND`).

---

## 5. Trách nhiệm rà soát trước khi nộp bài

Toàn bộ mã nguồn, kết quả đối soát và tài liệu được sinh ra với sự hỗ trợ của AI Agent đã được kiểm chứng thực thi tự động ghi lại trong `docs/RUN_RESULTS.md` và `docs/QA_REPORT.md`. Trước buổi trao đổi kỹ thuật, ứng viên chịu trách nhiệm trực tiếp đọc lại toàn bộ mã nguồn trong `src/`, các phân tích trong `docs/DESIGN_NOTES.md`, và tự thực thi lại các lệnh trong `README.md` để giải thích độc lập mọi quyết định thiết kế.
