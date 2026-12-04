# Báo cáo Sử dụng AI, Kỹ thuật Prompt Engineering & Thiết kế AI Agent Workflow

Tài liệu này trình bày trung thực cách ứng viên thiết kế **quy trình làm việc đa tác nhân (AI Agent Workflow Design)**, áp dụng các kỹ thuật **Prompt Engineering** có kiểm soát và thực hiện kiểm chứng thực tế trong bài thực hành **A06**.

> **Lưu ý về cấu trúc tài liệu**: Thư mục `prompts/` lưu giữ **toàn văn nguyên bản (raw, không chỉnh sửa hay xóa)** cả 2 bản Master Prompt theo yêu cầu minh bạch quy trình sử dụng AI của ứng viên; trong khi toàn bộ mã nguồn (`src/`), bộ test (`tests/`), dữ liệu đầu ra (`outputs/`) và tài liệu kỹ thuật (`README.md`, `docs/`) hoàn toàn chỉ xử lý dữ liệu giả lập của đề bài.

---

## 1. Kiến trúc AI Agent Workflow Design (Mô hình 2 Pha Maker–Checker)

Thay vì dùng một prompt đơn lẻ kiểu *"giải giúp tôi bài này"*, bài làm được thiết kế theo **Agentic Workflow 2 pha tách biệt vai trò (Separation of Duties / Adversarial Maker–Checker)**:

```text
+-----------------------------------------------------------------------+
|  PHASE 1: BUILDER & ARCHITECT AGENT (Master Engineering Prompt)       |
|  - Multi-Role: Senior Python, Data Eng, Data Quality, Architect, QA   |
|  - Stage-Gated Flow: Inventory -> RTM & Edge Cases -> Code -> Tests   |
|  - Output ban đầu: src/, tests/ (74 passed), outputs/, docs/          |
+-----------------------------------+-----------------------------------+
                                    |
                                    v
+-----------------------------------------------------------------------+
|  PHASE 2: INDEPENDENT ADVERSARIAL QA AGENT (Critic / Audit Prompt)    |
|  - Zero-Trust Context: Không tin mặc định code/README/test của Pha 1  |
|  - Independent Oracle: Tự tính lại Bài 1 từ raw CSV không import src/ |
|  - Destructive Probing: >4300-digit ints, NaN/Inf JSON, type coercion |
|  - Test Quality Audit: Tìm weak assertions & oracle coupling          |
+-----------------------------------+-----------------------------------+
                                    |
                                    v
+-----------------------------------------------------------------------+
|  MINIMAL-DIFF FIXES + REGRESSION LOOP + HUMAN REVIEW & DELIVERY       |
|  - Sửa 2 lỗi MEDIUM + 4 điểm yếu LOW -> 87/87 tests PASS              |
|  - Đối chiếu SHA-256 file gốc, đóng gói ZIP sạch & đẩy GitHub repo    |
+-----------------------------------------------------------------------+
```

### Tại sao thiết kế Workflow 2 pha này mang lại giá trị kỹ thuật cao?

Một lỗi phổ biến khi dùng LLM sinh code là **confirmation bias** (tác nhân vừa viết code vừa viết test thường kiểm tra đúng những gì mình giả định và bỏ sót các trường hợp biên dị thường). Việc tách **Phase 2 (Independent Adversarial QA Agent)** ép hệ thống chuyển sang trạng thái *Zero-Trust*, chủ động phá hoại sản phẩm của chính Phase 1 và đo lường chất lượng bộ test thay vì chỉ đếm số lượng test pass.

---

## 2. Các kỹ thuật Prompt Engineering cấp độ cao đã áp dụng

| Kỹ thuật Prompt Engineering | Cách áp dụng trong A06 | Tác dụng thực tế |
| --- | --- | --- |
| **Multi-Role Persona Decomposition** | Pha 1 gán tổ hợp 5 vai trò kỹ thuật bổ trợ; Pha 2 tách riêng vai trò *Independent QA Engineer & Code Reviewer* đối lập. | Ngăn tư duy cục bộ, bao phủ cả kiến trúc module, chất lượng dữ liệu, đối soát nghiệp vụ và kiểm thử phá hoại. |
| **Source-of-Truth Grounding & Zero-Trust Inputs** | Khẳng định `DE_BAI.md` / `DE_BAI.docx` là nguồn chuẩn duy nhất; cảnh báo `report.txt` và `starter.py` có lỗi; cấm sửa file đầu vào gốc. | Ngăn LLM sao chép logic sai từ `starter.py` (`>= 500000`, `float * 0.9`) hoặc tin số liệu thô `21,830,152` từ `report.txt`. |
| **Anti-Hallucination & Truthfulness Guardrails** | Cấm tự bịa mã lý do ngoài 5 giá trị quy định; cấm tạo expected result bằng hàm production; cấm tuyên bố test PASS nếu chưa chạy thực tế; yêu cầu phân biệt rõ kết quả đã xác minh và giả định. | Ép AI xử lý tường minh các trường hợp chưa đặc tả (`ValueError` thay vì im lặng ép kiểu) và báo cáo trung thực mọi kết quả kiểm thử. |
| **Domain-Appropriate AI Boundary** | Quy định rõ: *"Không tự ý đưa mô hình AI/ML vào chương trình tính tiền; phép tính nghiệp vụ phải xác định (deterministic)"*. | Thể hiện tư duy **Applied AI Engineering** thực tế: biết khi nào **không** nên dùng AI/ML và dùng phép toán số nguyên xác định thay cho logic xác suất. |
| **Stage-Gated Execution & RTM** | Ép thực hiện tuần tự 4 giai đoạn: phân tích & lập *Requirement Traceability Matrix* -> Bài 1 -> V1 -> V2 -> kiểm thử & đối soát -> tài liệu. | Giúp kiến trúc code tách bạch (`clean_orders.py`, `pricing_core.py`, `discount_v1.py`, `discount_v2.py`) và dễ giải thích khi phỏng vấn. |
| **Adversarial & Invariant-Driven Auditing (Pha 2)** | Yêu cầu viết lại đối soát Bài 1 từ raw CSV không import code chính, kiểm chứng 7 bất biến toán học, tấn công biên kiểu dữ liệu/JSON chuẩn RFC 8259, và đánh giá ngược độ mạnh của test. | Phát hiện được lỗi thực sự mà Phase 1 đã bỏ qua (chi tiết ở Mục 3). |
| **Minimal-Diff Fix & Regression Discipline** | Bắt buộc mô tả lỗi, chỉ rõ file/dòng, sửa tối thiểu, thêm regression test riêng và chạy lại toàn bộ suite trước khi kết luận `PASS`. | Đảm bảo sửa lỗi có kiểm soát, không làm hỏng hành vi cũ của V1/V2. |

---

## 3. Hiệu quả định lượng thực tế từ Workflow 2 Pha

Nhờ chạy **Phase 2 (Independent Adversarial QA Agent)** sau khi Phase 1 hoàn thành (`74/74` tests pass), quy trình đã phát hiện và khắc phục triệt để trước khi bàn giao:

- **2 lỗi mức `MEDIUM`** trong `src/pricing_core.py`:
  1. **Sập batch khi gặp số nguyên khổng lồ (`> 4,300` chữ số)**: `json.loads` mặc định trên Python 3.10+ ném `ValueError` vượt giới hạn `sys.get_int_max_str_digits()`, làm dừng toàn bộ batch thay vì cô lập thành `INVALID_INPUT`. Đã khắc phục bằng `_safe_parse_json_int` (`parse_int`) và bắt `(json.JSONDecodeError, ValueError)`.
  2. **Xuất JSON sai chuẩn RFC 8259 (`NaN` / `Infinity`)**: Khi `id` chứa giá trị phi hữu hạn, `json.dumps` mặc định (`allow_nan=True`) sinh ra `{"id": NaN, ...}`. Đã khắc phục bằng `_sanitize_json_value` và ép `allow_nan=False`.
- **4 điểm yếu mức `LOW`** trong bộ test & tài liệu:
  1. Gỡ import hằng số sản xuất `USD_TO_VND_RATE` khỏi test đối soát độc lập `tests/test_clean_orders.py` (thay bằng hằng số tham chiếu độc lập `24600`).
  2. Nâng cấp assertion của `test_clean_orders_cli_execution` từ chỉ kiểm tra tồn tại file sang đối chiếu chính xác nội dung 3 file output.
  3. Bổ sung test giao thoa biên V2 (`subtotal = 1,080,000` với `eligible = 520,000 / 520,001`), test `subtotal` sai kiểu đi kèm `eligible` nguyên, và test cô lập lỗi batch cho V2.
  4. Đồng bộ số liệu test từ `74` lên **87/87 test cases PASS** trên toàn bộ tài liệu.

Chi tiết đầy đủ xem tại [QA_REPORT.md](QA_REPORT.md).

---

## 4. Toàn văn & cấu trúc hai bản Prompt đã thiết kế

Toàn văn nguyên bản đầy đủ (**raw**) của cả hai bản Prompt được đóng gói công khai trong thư mục `prompts/` để người đánh giá kỹ thuật trực tiếp xem xét:

1. **Bản 1 — Master Prompt ([../prompts/01_master_builder_prompt.md](../prompts/01_master_builder_prompt.md))**:
   - Thiết lập vai trò đa chuyên gia (Python/Data/Data Quality/Architect/QA), bối cảnh định hướng kỹ thuật + nguyên tắc thiết kế (determinism, tách biệt nghiệp vụ & I/O, truy vết dữ liệu, kiểm thử tự động, không đưa AI/ML vào tính tiền).
   - Chỉ định kiểm kê file nguồn và đối chiếu `DE_BAI.md` với `DE_BAI.docx` trước khi lập trình.
   - Đặc tả chi tiết quy trình theo giai đoạn cho Bài 1 (ưu tiên loại 5 cấp, giữ `0`, đánh số dòng vật lý CSV, đối soát `report.txt`), Bài 2 (V1 phép toán nguyên, strict int loại trừ `bool`, batch isolation), Bài 3 (V2 tách `eligible` và `subtotal`, hồi quy `eligible = subtotal`).
   - Yêu cầu bộ kiểm thử độc lập, đối soát chéo không dùng hàm production, tài liệu kỹ thuật đầy đủ và đóng gói ZIP.
2. **Bản 2 — Prompt kiểm toán độc lập & kiểm thử phá hoại ([../prompts/02_independent_qa_prompt.md](../prompts/02_independent_qa_prompt.md))**:
   - Tách riêng vai trò *QA Engineer & Senior Python Code Reviewer độc lập* với giả định Zero-Trust đối với toàn bộ code, test và README có sẵn.
   - Kiểm chứng 7 bất biến dữ liệu Bài 1 từ đầu bằng phương pháp độc lập.
   - Danh mục kiểm thử phá hoại có hệ thống cho V1 & V2 (ngưỡng, làm tròn, boolean, float, `NaN`, schema, batch isolation, hồi quy).
   - Checklist đánh giá ngược chất lượng bộ test (tìm weak assertions, thiếu biên, oracle coupling).
   - Quy trình sửa lỗi tối thiểu, bổ sung regression test, chạy lại toàn bộ test và xuất báo cáo phân cấp (`CRITICAL / HIGH / MEDIUM / LOW / PASS`) tại `docs/QA_REPORT.md`.

Xem tổng hợp phân tích Prompt Playbook tại [../prompts/README.md](../prompts/README.md).

---

## 5. Các bước thực thi & xác minh thực tế trong workspace

Toàn bộ các hạng mục sau đã được chạy và xác nhận bằng kết quả thực thi trực tiếp (chi tiết tại [RUN_RESULTS.md](RUN_RESULTS.md)):

- **Kiểm tra dữ liệu nguồn**: Kiểm tra đủ 51 dòng vật lý của `orders.csv`, đối chiếu `DE_BAI.md` với XML trong `DE_BAI.docx`, lập cầu nối toán học từ `21,830,152` về `9,849,600 VND`.
- **Thực thi chương trình thực tế**: Chạy `src/clean_orders.py`, `src/discount_v1.py`, `src/discount_v2.py` (cả chế độ file, `stdin` và `-o`) tạo đủ các file trong `outputs/`.
- **Kiểm thử tự động & phá hoại**: Chạy `python -m pytest -v` đạt **87/87 test cases PASSED** (`0 failed`, `0 skipped`), kiểm chứng lại trong thư mục giải nén độc lập từ `A06_BUYMED_SUBMISSION.zip`.
- **Bảo toàn file đầu vào gốc**: Đối chiếu SHA-256 của 7 file gốc tại thư mục ngoài xác nhận không bị thay đổi.

---

## 6. Trách nhiệm rà soát độc lập

Mọi mã nguồn, kết quả đối soát và tài liệu được hỗ trợ bởi AI Agent đều đi kèm bằng chứng chạy lệnh thực tế. Trước buổi trao đổi phỏng vấn kỹ thuật tại Buymed, ứng viên cần trực tiếp đọc lại toàn bộ `src/`, `tests/`, `docs/DESIGN_NOTES.md`, `docs/QA_REPORT.md` và tự chạy lại các lệnh trong `README.md` để nắm vững mọi quyết định thiết kế và giải thích độc lập.
