# Bài Thực Hành Kỹ Thuật Buymed — Đề A06

> **Điểm nhấn kỹ thuật (Applied AI Engineering & Agentic Workflow)**: Dự án được phát triển theo kiến trúc **2-Phase Maker–Checker AI Agent Workflow** (Builder Agent + Independent Adversarial QA Agent). Toàn văn cả 2 bản Master Prompt (đã ẩn danh thông tin cá nhân theo quy định đề bài) cùng phân tích kỹ thuật Prompt Engineering được đóng gói công khai tại [prompts/](prompts/README.md):
> - **Prompt 1 (Master Builder Prompt)**: [prompts/01_master_builder_prompt.md](prompts/01_master_builder_prompt.md)
> - **Prompt 2 (Independent Adversarial QA Prompt)**: [prompts/02_independent_qa_prompt.md](prompts/02_independent_qa_prompt.md)

## 1. Giới thiệu dự án

Dự án giải quyết trọn vẹn 3 bài toán trong đề thực hành **A06** bằng Python chuẩn (standard library cho runtime, `pytest` cho kiểm thử tự động), ưu tiên tính **xác định (deterministic)**, **khả năng tái lập (reproducible)**, **kiểm tra đầu vào nghiêm ngặt** và **tách biệt nghiệp vụ thuần túy khỏi I/O**:

- **Bài 1 (`src/clean_orders.py`)**: Làm sạch, chuẩn hóa tiền tệ (`VND`, `USD`), loại bản ghi lỗi theo đúng thứ tự ưu tiên từ `inputs/orders.csv`, xuất `outputs/clean.csv`, `outputs/excluded.csv`, `outputs/summary.json`, đồng thời đối soát và chỉ ra sai sót trong báo cáo nháp `inputs/report.txt`.
- **Bài 2 (`src/discount_v1.py`)**: Chương trình tính thanh toán **V1** theo mảng JSON (đọc từ file hoặc `stdin`), sử dụng hoàn toàn phép toán số nguyên, kiểm tra kiểu dữ liệu nghiêm ngặt và cô lập lỗi từng phần tử.
- **Bài 3 (`src/discount_v2.py`)**: Chương trình tính thanh toán **V2** mở rộng thêm trường `eligible` cho logic giảm giá, vẫn giữ nguyên logic miễn phí vận chuyển và tổng thanh toán theo `subtotal`, kèm bộ kiểm thử hồi quy bảo đảm tương thích 100% với V1 khi `eligible == subtotal`.
- **AI Agent Workflow & Kiểm toán QA ([docs/AI_USAGE.md](docs/AI_USAGE.md), [docs/QA_REPORT.md](docs/QA_REPORT.md))**: Áp dụng kiến trúc **2-Phase Maker–Checker AI Agent Workflow** (Builder Agent + Independent Adversarial QA Agent) cùng kỹ thuật Prompt Engineering có ràng buộc chống ảo giác và kiểm thử phá hoại độc lập (chi tiết tại Mục 15).

---

## 2. Phân tích yêu cầu

| Hạng mục | Yêu cầu cốt lõi | Điểm kiểm soát chất lượng |
| --- | --- | --- |
| Bài 1 — Làm sạch dữ liệu | Đọc `orders.csv` theo thứ tự dòng; chỉ giữ lần xuất hiện đầu của `order_id`, `status == COMPLETED`, `amount` là số nguyên `>= 0` (giữ giá trị `0`), chỉ hỗ trợ `VND`/`USD` (`1 USD = 24,600 VND`). | Thứ tự ưu tiên loại: `DUPLICATE -> STATUS -> MISSING_AMOUNT -> NEGATIVE_AMOUNT -> CURRENCY`; đánh số dòng vật lý CSV (`header = 1`). |
| Bài 2 — Thanh toán V1 | `subtotal > 520,000`: giảm `min(floor(subtotal * 0.09), 95,000)`; `subtotal >= 1,080,000`: miễn phí ship (trên `subtotal` gốc); `voucher_discount = 0`. | Từ chối `bool`, `float`, chuỗi, `null`, số âm, số `> 1,000,000,000`; `stdout` chỉ chứa JSON; lỗi một phần tử không làm dừng batch. |
| Bài 3 — Thanh toán V2 | Thêm `eligible` là số nguyên trong `[0, subtotal]`. Mọi điều kiện/mức/trần giảm giá dùng `eligible`; miễn phí ship & `total` dùng `subtotal`. | Đầu ra không thêm `eligible`; kiểm thử hồi quy chứng minh khi `eligible == subtotal`, V2 cho kết quả giống hệt V1. |

Chi tiết Ma trận truy vết yêu cầu (RTM) xem tại [docs/DESIGN_NOTES.md](docs/DESIGN_NOTES.md).

---

## 3. Kiến trúc và cấu trúc thư mục

```text
A06_BUYMED/
|-- README.md
|-- requirements-dev.txt
|-- inputs/
|   |-- orders.csv
|   |-- report.txt
|   |-- sample_v1.json
|   |-- sample_v2.json
|-- src/
|   |-- __init__.py
|   |-- clean_orders.py
|   |-- pricing_core.py
|   |-- discount_v1.py
|   |-- discount_v2.py
|-- tests/
|   |-- conftest.py
|   |-- test_clean_orders.py
|   |-- test_discount_v1.py
|   |-- test_discount_v2.py
|-- outputs/
|   |-- clean.csv
|   |-- excluded.csv
|   |-- summary.json
|   |-- v1_result.json
|   |-- v2_result.json
|-- docs/
|   |-- DESIGN_NOTES.md
|   |-- AI_USAGE.md
|   |-- RUN_RESULTS.md
|   |-- QA_REPORT.md
|-- prompts/
|   |-- README.md
|   |-- 01_master_builder_prompt.md
|   |-- 02_independent_qa_prompt.md
```

**Nguyên tắc kiến trúc**:
- **Không dùng thư viện ngoài ở runtime**: toàn bộ `src/` chỉ dùng thư viện chuẩn Python (`csv`, `json`, `re`, `argparse`, `dataclasses`, `pathlib`, `sys`).
- **Tách biệt nghiệp vụ và I/O**:
  - `src/clean_orders.py`: hàm thuần `clean_order_rows()` tách khỏi `read_orders_csv()` và `write_cleaning_outputs()`.
  - `src/pricing_core.py`: tập trung hằng số nghiệp vụ, hàm kiểm tra kiểu nghiêm ngặt (`is_strict_int`, `is_valid_money_int`), công thức tính toán nguyên (`compute_automatic_discount`, `compute_shipping_fee`, `calculate_payment`) và khung chạy CLI dùng chung (`run_cli`).
  - `src/discount_v1.py` và `src/discount_v2.py`: hai chương trình độc lập với validator riêng cho schema đầu vào V1 và V2.

---

## 4. Cài đặt môi trường Python

Yêu cầu Python `>= 3.10`. Các script chạy trực tiếp không cần cài đặt thêm gói nào; để chạy bộ kiểm thử tự động cần `pytest`:

```bash
python --version
pip install -r requirements-dev.txt
```

*(Tùy chọn khuyến nghị)* Tạo môi trường ảo:

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate
pip install -r requirements-dev.txt
```

---

## 5. Cách chạy Bài 1

Từ thư mục gốc `A06_BUYMED/`:

```bash
python src/clean_orders.py
```

Hoặc chỉ định đường dẫn tường minh:

```bash
python src/clean_orders.py --input inputs/orders.csv --output-dir outputs
```

Đầu ra tạo tại:
- `outputs/clean.csv` (`order_id,customer_id,revenue_vnd`)
- `outputs/excluded.csv` (`row,order_id,reason`)
- `outputs/summary.json` (`valid_orders`, `revenue_vnd`, `revenue_by_customer`)

---

## 6. Cách chạy V1

Đọc từ file JSON và xuất JSON ra `stdout`:

```bash
python src/discount_v1.py inputs/sample_v1.json
```

Lưu trực tiếp kết quả UTF-8 ra file bằng cờ `-o` (khuyên dùng trên Windows PowerShell để tránh BOM UTF-16 từ toán tử `>`):

```bash
python src/discount_v1.py inputs/sample_v1.json -o outputs/v1_result.json
```

Đọc từ `stdin`:

```bash
# Windows PowerShell:
Get-Content -Raw inputs/sample_v1.json | python src/discount_v1.py

# Linux / macOS / Git Bash:
python src/discount_v1.py < inputs/sample_v1.json
```

---

## 7. Cách chạy V2

Đọc từ file JSON và xuất JSON ra `stdout`:

```bash
python src/discount_v2.py inputs/sample_v2.json
```

Lưu trực tiếp kết quả UTF-8 ra file:

```bash
python src/discount_v2.py inputs/sample_v2.json -o outputs/v2_result.json
```

Đọc từ `stdin`:

```bash
# Windows PowerShell:
Get-Content -Raw inputs/sample_v2.json | python src/discount_v2.py

# Linux / macOS / Git Bash:
python src/discount_v2.py < inputs/sample_v2.json
```

---

## 8. Cách chạy bộ kiểm thử

Từ thư mục gốc `A06_BUYMED/`:

```bash
python -m pytest -v
```

---

## 9. Giải thích quy tắc nghiệp vụ

### 9.1. Bài 1 — Làm sạch dữ liệu & phân tích báo cáo `report.txt`

- **Thứ tự ưu tiên loại bản ghi**:
  1. `DUPLICATE`: Trùng `order_id` với một dòng xuất hiện trước đó (đánh dấu đã gặp ngay từ lần đầu dù bản ghi đầu bị loại vì lý do khác).
  2. `STATUS`: `status != "COMPLETED"`.
  3. `MISSING_AMOUNT`: Cột `amount` rỗng (không tự điền `0`).
  4. `NEGATIVE_AMOUNT`: `amount < 0` (giá trị `0` là hợp lệ và được giữ).
  5. `CURRENCY`: Đơn vị tiền tệ không thuộc `{VND, USD}`.
- **Quy đổi tiền tệ**: `1 USD = 24,600 VND` bằng phép nhân số nguyên.
- **Giải thích sai sót trong `inputs/report.txt`**:
  - `report.txt` ghi *"số dòng = 50; doanh thu = 21,830,152 VND"*.
  - Con số `50` chỉ đếm 50 bản ghi dữ liệu (không tính dòng 1 là header trong file 51 dòng), không phản ánh số đơn duy nhất (`45`) hay số đơn hợp lệ (`20`).
  - Doanh thu `21,830,152 VND` sai vì cộng thô trực tiếp cột `amount` trên toàn bộ bản ghi không rỗng: cộng cả `22` đơn chưa `COMPLETED` (`11,380,000`), cộng trùng `5` dòng `DUPLICATE` (`1,240,026`), cộng `200 EUR` (`O024`), cộng `-100 VND` (`O018`), và cộng `26 USD` (`O006`, 2 lần) như `26 VND` thay vì quy đổi sang `639,600 VND`.
  - Doanh thu hợp lệ chính xác là **`9,849,600 VND`** trên **`20`** đơn hợp lệ.
  - Khách hàng có doanh thu hợp lệ cao nhất là **`C07` (`2,529,600 VND`)** (trong khi cộng thô chưa làm sạch từng xếp nhầm `C02` cao nhất).
  - **Không thể xác định lợi nhuận** từ dữ liệu hiện có vì thiếu giá vốn (COGS), chiết khấu, phí vận chuyển thực tế, phí thanh toán và thuế; doanh thu cao không đồng nghĩa với lợi nhuận cao.
  - **Không đủ cơ sở cấp toàn bộ ngân sách ưu đãi cho một khách hàng** vì rủi ro phụ thuộc một khách hàng và thiếu dữ liệu độ nhạy khuyến mãi / hiệu quả gia tăng (incrementality). Các trường cần bổ sung gồm giá vốn/biên lợi nhuận, chi phí chiết khấu/vận chuyển/thanh toán, SKU/danh mục, thời gian đặt hàng và lịch sử tương tác ưu đãi (chi tiết tại [docs/DESIGN_NOTES.md](docs/DESIGN_NOTES.md)).

### 9.2. Bài 2 — Thanh toán V1 (đơn vị VND)

- Giảm giá tự động: nếu `subtotal > 520,000` (lớn hơn hẳn) thì `automatic_discount = min((subtotal * 9) // 100, 95,000)`, ngược lại `0`. Không giảm trên phí vận chuyển.
- Miễn phí vận chuyển: nếu `subtotal >= 1,080,000` (trên `subtotal` ban đầu trước giảm giá) thì `shipping = 0`, ngược lại giữ nguyên `shipping`.
- `voucher_discount = 0`.
- `total = subtotal - automatic_discount - voucher_discount + shipping`.

### 9.3. Bài 3 — Thanh toán V2

- Bổ sung đầu vào `eligible` (số nguyên trong `[0, subtotal]`).
- Ngưỡng kích hoạt (`> 520,000`), mức giảm `9%` làm tròn xuống và mức trần `95,000 VND` đều áp dụng trên `eligible`.
- Điều kiện miễn phí vận chuyển (`subtotal >= 1,080,000`) và công thức `total = subtotal - automatic_discount - voucher_discount + shipping` vẫn giữ nguyên theo `subtotal` đầy đủ.
- Cấu trúc JSON đầu ra giữ nguyên như V1 (không thêm `eligible`).

---

## 10. Kiểm tra dữ liệu và xử lý lỗi

- **Kiểm tra kiểu dữ liệu nghiêm ngặt trong V1/V2**: Dùng `isinstance(value, int) and not isinstance(value, bool)` để loại bỏ `bool` (`True`/`False` là lớp con của `int` trong Python), `float`, `str`, `None`, `list`, `dict`.
- **Kiểm tra miền giá trị**: `subtotal` và `shipping` thuộc `[0, 1,000,000,000]`; `eligible` thuộc `[0, subtotal]`; `id` là chuỗi không rỗng.
- **Cô lập lỗi theo từng phần tử**: Phần tử lỗi trả về `{"id": <id hoặc null>, "error": "INVALID_INPUT"}` và không làm gián đoạn các phần tử khác trong mảng.
- **Tách bạch luồng xuất CLI**: `stdout` chỉ chứa chuỗi JSON kết quả; lỗi đọc file, JSON hỏng hoặc không phải mảng JSON được ghi ra `stderr` với mã thoát `1`.

---

## 11. Phương pháp kiểm thử hồi quy

Trong `tests/test_discount_v2.py`, bài kiểm thử `test_regression_v2_matches_v1_when_eligible_equals_subtotal` kiểm chứng bất biến tương thích ngược (`eligible == subtotal`):
1. Quét toàn bộ tổ hợp giá trị biên của `subtotal` (`0`, `1`, `519999`, `520000`, `520001`, `600000`, `999999`, `1055555`, `1055556`, `1055567`, `1079999`, `1080000`, `1080001`, `1000000000`) với nhiều mức `shipping`.
2. Sinh thêm `200` đơn hợp lệ bằng `random.Random(202606)` với seed cố định.
3. Đối chiếu trực tiếp output của `solve_batch_v2` với `solve_batch_v1` **và** với công thức tham chiếu độc lập (không import `src.pricing_core`).
4. Đối chiếu qua CLI giữa `sample_v1.json` (chạy V1) và `sample_v2.json` (chạy V2).

---

## 12. Phương pháp đối soát dữ liệu

Trong `tests/test_clean_orders.py::test_independent_reconciliation_on_actual_dataset`, kết quả Bài 1 được kiểm tra chéo độc lập (không dùng hàm sản xuất trong `src/clean_orders.py`):
- Kiểm tra tổng số dòng: `len(clean.csv) + len(excluded.csv) == 50` (đúng số bản ghi nguồn).
- Kiểm tra khóa chính trong `clean.csv`: không tồn tại `order_id` trùng (`20` đơn duy nhất).
- Tự đọc trực tiếp `clean.csv` để cộng lại tổng doanh thu (`9,849,600 VND`) và tổng từng `customer_id`, đối chiếu khớp với `outputs/summary.json`.
- Kiểm tra cầu nối toán học từ tổng thô `21,830,152` về `9,849,600 VND` (chi tiết tại [docs/RUN_RESULTS.md](docs/RUN_RESULTS.md)).

---

## 13. Các giả định và giới hạn

- **Dữ liệu `amount` không rỗng nhưng không phải số nguyên trong CSV** (ví dụ `"12.5"`, `"abc"`): Không thuộc 5 mã lý do được đề cho phép; chương trình ném `ValueError` tường minh thay vì tự ý tạo mã lý do mới hay âm thầm ép kiểu.
- **Trùng `id` trong mảng JSON đầu vào của V1/V2**: Do đặc tả yêu cầu xử lý từng phần tử độc lập và không định nghĩa lỗi trùng `id` trong JSON batch, V1/V2 xử lý không trạng thái (stateless) cho từng phần tử.
- **Cấu trúc đầu vào CSV/JSON**: Các file văn bản giả định mã hóa UTF-8 (có hỗ trợ đọc UTF-8 có BOM).
- Các phân tích chi tiết xem tại [docs/DESIGN_NOTES.md](docs/DESIGN_NOTES.md) và [docs/AI_USAGE.md](docs/AI_USAGE.md).

---

## 14. Kết quả thực thi thực tế

- **Bài 1 (`inputs/orders.csv`)**: `20` đơn hợp lệ, `30` đơn bị loại (`STATUS: 22`, `DUPLICATE: 5`, `CURRENCY: 1`, `NEGATIVE_AMOUNT: 1`, `MISSING_AMOUNT: 1`), tổng doanh thu `9,849,600 VND`, khách hàng cao nhất `C07` (`2,529,600 VND`).
- **Bài 2 (`inputs/sample_v1.json`) & Bài 3 (`inputs/sample_v2.json`)**:
  - `S1` (`subtotal=0, shipping=30000`): `automatic_discount=0, voucher_discount=0, shipping=30000, total=30000`
  - `S2` (`subtotal=1, shipping=30000`): `automatic_discount=0, voucher_discount=0, shipping=30000, total=30001`
  - `S3` (`subtotal=519999, shipping=30000`): `automatic_discount=0, voucher_discount=0, shipping=30000, total=549999`
- **Kiểm thử tự động (`python -m pytest -v`)**: **87 passed** (`0 failed`, `0 skipped`).

Xem log đối chiếu đầy đủ tại [docs/RUN_RESULTS.md](docs/RUN_RESULTS.md) và báo cáo kiểm toán QA độc lập tại [docs/QA_REPORT.md](docs/QA_REPORT.md).

---

## 15. Điểm nhấn Kỹ thuật: Prompt Engineering & AI Agent Workflow Design

Ngoài mã nguồn Python xác định (deterministic) và bộ kiểm thử tự động, dự án này áp dụng có chủ đích quy trình **2-Phase Maker–Checker AI Agent Workflow** cho bài toán kỹ thuật:

- **Phase 1 — Builder & Architect Agent (Master Prompt)**:
  - Áp dụng **Multi-Role Persona Decomposition** (Python Engineer, Data Engineer, Data Quality Engineer, Software Architect, QA Engineer) kết hợp **Stage-Gated Execution** (kiểm kê dữ liệu -> lập *Requirement Traceability Matrix* -> cài đặt -> kiểm thử -> tài liệu).
  - Ràng buộc cứng **Source-of-Truth Grounding** (đối chiếu `DE_BAI.md` và `DE_BAI.docx`, không tin mặc định `report.txt`/`starter.py`), **Deterministic Domain Boundary** (không đưa AI/ML vào logic tính tiền, dùng số nguyên thay số thực) và **PII Sanitization** (không đưa thông tin cá nhân/CV vào repo nộp bài).
- **Phase 2 — Independent Adversarial QA Agent (Audit Prompt)**:
  - Tách riêng tác nhân kiểm toán độc lập theo nguyên tắc **Zero-Trust** (không tin mặc định code, README hay bộ test của Pha 1).
  - Bắt buộc đối soát lại Bài 1 từ raw CSV không import code sản xuất, tấn công biên phá hoại V1/V2, và đánh giá ngược chất lượng bộ test (tìm *weak assertions* và *oracle coupling*).
- **Hiệu quả kiểm chứng thực tế**: Nhờ vòng kiểm toán Pha 2, workflow đã tự phát hiện và sửa **2 lỗi `MEDIUM`** (`ValueError` sập batch khi JSON chứa số nguyên `> 4,300` chữ số và lỗi phát sinh `NaN`/`Infinity` vi phạm RFC 8259) cùng **4 điểm yếu `LOW`** trong bộ test, nâng độ phủ kiểm thử lên **87/87 tests PASS**.

Chi tiết kiến trúc workflow, toàn văn 2 bản Master Prompt và báo cáo kiểm toán xem tại:
- [prompts/README.md](prompts/README.md) — Kiến trúc Prompt Engineering & Agentic Workflow
- [prompts/01_master_builder_prompt.md](prompts/01_master_builder_prompt.md) — Toàn văn Prompt 1 (Master Builder)
- [prompts/02_independent_qa_prompt.md](prompts/02_independent_qa_prompt.md) — Toàn văn Prompt 2 (Independent QA Audit)
- [docs/AI_USAGE.md](docs/AI_USAGE.md) & [docs/QA_REPORT.md](docs/QA_REPORT.md) — Phân tích chi tiết và kết quả kiểm toán

