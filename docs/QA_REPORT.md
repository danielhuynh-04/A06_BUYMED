# Báo cáo Kiểm toán Độc lập & Kiểm thử Phá hoại (QA Report) — Buymed A06

## 1. Phạm vi kiểm toán

Báo cáo này ghi nhận kết quả kiểm toán kỹ thuật độc lập và kiểm thử phá hoại (adversarial/destructive testing) đối với toàn bộ sản phẩm **A06** tại `A06_BUYMED/`, đối chiếu trực tiếp với đặc tả chính thức trong `DE_BAI.md`, `DE_BAI.docx`, cùng các file nguồn gốc `orders.csv`, `report.txt`, `sample_v1.json`, `sample_v2.json`.

Phạm vi bao gồm:
- Đọc toàn bộ mã nguồn (`src/clean_orders.py`, `src/pricing_core.py`, `src/discount_v1.py`, `src/discount_v2.py`), bộ kiểm thử (`tests/*.py`), đầu ra (`outputs/*`) và tài liệu (`README.md`, `docs/*.md`).
- Đối soát độc lập dữ liệu Bài 1 từ dữ liệu thô (không import hàm xử lý của chương trình chính).
- Kiểm thử phá hoại V1 và V2 (kiểu dữ liệu, ngưỡng biên, làm tròn, số nguyên khổng lồ, giá trị phi chuẩn RFC 8259 `NaN`/`Infinity`, cô lập lỗi batch, luồng `stdin`/file/`stdout`/`stderr`).
- Đánh giá chất lượng bộ test (tính độc lập của oracle, độ mạnh assertion, khoảng trống biên/tích hợp/hồi quy).
- Sửa các lỗi phát hiện bằng thay đổi tối thiểu, bổ sung regression tests và chạy lại toàn bộ kiểm thử.

---

## 2. Bảng đối chiếu yêu cầu và đánh giá theo cấp độ

Quy ước mức độ đánh giá: `CRITICAL` (sai nghiệp vụ/mất dữ liệu nghiêm trọng), `HIGH` (sai logic biên/dừng batch với đầu vào thông dụng), `MEDIUM` (sập chương trình hoặc xuất dữ liệu sai chuẩn với đầu vào biên dị thường), `LOW` (hạn chế test/tài liệu không làm sai kết quả runtime chuẩn), `PASS` (đạt chuẩn sau kiểm toán & khắc phục).

| Hạng mục kiểm toán | Đánh giá ban đầu | Trạng thái hiện tại | Ghi chú kiểm chứng |
| --- | --- | --- | --- |
| Bài 1 — Quy tắc làm sạch, thứ tự ưu tiên loại, giữ giá trị `0`, quy đổi `USD`, đánh số dòng CSV | `PASS` | `PASS` | Khớp 100% khi đối soát độc lập 50 bản ghi (`20` clean, `30` excluded, `9,849,600 VND`). |
| Bài 1 — Phân tích sai sót `report.txt`, lợi nhuận và ngân sách ưu đãi | `PASS` | `PASS` | Đã chứng minh cầu nối `21,830,152 -> 9,849,600 VND`, chỉ ra đổi hạng `C02 -> C07` và lý do không thể kết luận lợi nhuận/dồn 100% ngân sách. |
| Bài 2 (V1) — Công thức nghiệp vụ, ngưỡng `520000`/`520001`/`1080000`, trần `95000`, voucher `0`, chặn `bool`/kiểu sai | `PASS` | `PASS` | Không dùng float; không có sai lệch làm tròn trong toàn dải; không giảm giá lên shipping. |
| Bài 2 & Bài 3 — Xử lý số nguyên khổng lồ (`> 4300` chữ số) trong batch JSON | `MEDIUM` (lỗi) | `PASS` (đã sửa) | Trước sửa: `json.loads` ném `ValueError` không bắt làm sập cả batch. Sau sửa: cô lập thành `INVALID_INPUT`. |
| Bài 2 & Bài 3 — Chuẩn RFC 8259 JSON đầu ra khi gặp `NaN` / `Infinity` | `MEDIUM` (lỗi) | `PASS` (đã sửa) | Trước sửa: xuất `{"id": NaN, "error": "INVALID_INPUT"}` (JSON không hợp lệ). Sau sửa: làm sạch về `null` và bật `allow_nan=False`. |
| Bài 3 (V2) — Kiểm tra `eligible`, tách `eligible` (giảm giá) và `subtotal` (miễn ship & `total`), hồi quy `eligible == subtotal` | `PASS` | `PASS` | Đã kiểm chứng cả khi `subtotal >= 1,080,000` mà `eligible <= 520,000` và hồi quy toàn biên + 200 đơn seed `202606`. |
| Chất lượng bộ test & độ độc lập test | `LOW` (4 điểm yếu) | `PASS` (đã bổ sung) | Đã gỡ bỏ phụ thuộc constant sản xuất trong test đối soát, tăng assertion CLI Bài 1, thêm test biên/batch V2 và regression test cho 2 lỗi `MEDIUM`. |

---

## 3. Các lỗi nghiêm trọng (`CRITICAL` / `HIGH` / `MEDIUM`)

Không phát hiện lỗi mức `CRITICAL` hay `HIGH` trong logic tính tiền, quy tắc làm sạch hay xử lý kiểu dữ liệu lõi (`bool` đã được chặn từ đầu). Tuy nhiên, kiểm thử phá hoại đã phát hiện **2 lỗi mức `MEDIUM`** trong tầng xử lý JSON đầu vào/đầu ra:

### Lỗi M1 (`MEDIUM`) — Sập toàn bộ chương trình kèm traceback khi JSON chứa số nguyên vượt 4,300 chữ số
- **Vị trí**: `src/pricing_core.py`, hàm `run_cli()` (trước đây tại dòng 145: `payload = json.loads(raw_text)`).
- **Cách tái hiện trước khi sửa**: Gửi `[{"id":"HUGE","subtotal":<5000 chữ số 9>,"shipping":0},{"id":"OK","subtotal":100,"shipping":0}]` vào `discount_v1.py` hoặc `discount_v2.py`.
- **Ảnh hưởng**: Python 3.10+ áp giới hạn `sys.get_int_max_str_digits()` (4,300 chữ số), khiến `json.loads` ném `ValueError` không được bắt trong `except json.JSONDecodeError`, làm sập toàn bộ tiến trình với raw traceback ra `stderr` và làm mất kết quả của phần tử hợp lệ `"OK"` trong cùng batch.
- **Khắc phục**: Bổ sung `_safe_parse_json_int()` truyền qua `parse_int=_safe_parse_json_int` (chuyển token nguyên dài hơn 100 chữ số thành `None` thay vì phân bổ số nguyên vượt giới hạn) và mở rộng khối bắt lỗi thành `except (json.JSONDecodeError, ValueError)`. Kết quả: `"HUGE"` trả về `{"id": "HUGE", "error": "INVALID_INPUT"}` và `"OK"` vẫn được xử lý bình thường.

### Lỗi M2 (`MEDIUM`) — Xuất JSON không hợp lệ theo chuẩn RFC 8259 khi `id` chứa `NaN` hoặc `Infinity`
- **Vị trí**: `src/pricing_core.py`, hàm `make_error_result()` (dòng 44–49 cũ) và `run_cli()` (dòng 155 cũ: `json.dumps(results, ensure_ascii=False, indent=2)`).
- **Cách tái hiện trước khi sửa**: Gửi `[{"id": NaN, "subtotal": 100, "shipping": 0}]` vào `discount_v1.py`. Chương trình trả `exit code = 0` và in ra `[{"id": NaN, "error": "INVALID_INPUT"}]`.
- **Ảnh hưởng**: `NaN` và `Infinity` không phải JSON hợp lệ theo RFC 8259; mọi parser JSON chặt chẽ (`JSON.parse`, `jq`, Go/Rust, hoặc Python `json.loads` kèm `parse_constant`) sẽ từ chối output của chương trình.
- **Khắc phục**: Bổ sung `_sanitize_json_value()` trong `make_error_result()` để chuyển đệ quy các `float` không hữu hạn thành `None`, đồng thời ép `allow_nan=False` trong `json.dumps(...)` tại `run_cli()`.

---

## 4. Các lỗi nhỏ (`LOW`)

1. **Tính độc lập chưa tuyệt đối trong test đối soát (`tests/test_clean_orders.py`, dòng 14 & 195 cũ)**: Test đối soát `test_independent_reconciliation_on_actual_dataset` trước đó import `USD_TO_VND_RATE` từ `src.clean_orders` thay vì tự định nghĩa giá trị tham chiếu `24600`. Đã sửa bằng hằng số độc lập `24600` ngay trong test và bổ sung kiểm tra ràng buộc `sum(revenue_by_customer.values()) == revenue_vnd` cùng tính duy nhất chỉ số dòng `2..51` trong `excluded.csv`.
2. **Assertion yếu ở test CLI Bài 1 (`tests/test_clean_orders.py`, dòng 262–265 cũ)**: `test_clean_orders_cli_execution` trước đó chỉ kiểm tra `.exists()` của 3 file output thay vì đối chiếu nội dung/header/JSON thực tế. Đã sửa để so sánh chính xác nội dung 3 file sinh ra bởi CLI.
3. **Khoảng trống kiểm thử biên & batch isolation của V2 (`tests/test_discount_v2.py`)**: Trước đó thiếu test cho:
   - `subtotal = 1,080,000` (đúng ngưỡng miễn ship) khi `eligible = 520,000` (không giảm giá) và `eligible = 520,001` (có giảm giá).
   - `subtotal` sai kiểu (`"500000"`, `True`, `500000.0`, `None`) đi kèm `eligible` là số nguyên hợp lệ (để chặn lỗi `TypeError` nếu validator so sánh `eligible <= subtotal` trước khi kiểm tra kiểu của `subtotal`).
   - Kiểm thử cô lập lỗi batch (`solve_batch_v2`) kết hợp `NaN` và số nguyên > 4,300 chữ số cho V2.
   - Kiểm thử cờ `-o / --output` và parser RFC 8259 chặt chẽ (`parse_constant`) trong `test_discount_v1.py`.
   Tất cả các test trên đã được bổ sung.
4. **Đồng bộ tài liệu**: Sau khi bổ sung các test hồi quy mới (tăng từ 74 lên 87 test cases), đã cập nhật lại số lượng test thực tế trong `README.md`, `docs/RUN_RESULTS.md`, và `docs/AI_USAGE.md` để không còn sai lệch tài liệu.

---

## 5. Những sửa đổi đã thực hiện

- [src/pricing_core.py](file:///e:/A06/A06_BUYMED/src/pricing_core.py):
  - Thêm `_MAX_JSON_INT_DIGITS = 100`, `_safe_parse_json_int()`, `_sanitize_json_value()`.
  - Cập nhật `make_error_result()` để làm sạch giá trị `float` không hữu hạn.
  - Cập nhật `run_cli()` dùng `parse_int=_safe_parse_json_int`, bắt `(json.JSONDecodeError, ValueError)`, bật `allow_nan=False` khi serialize JSON, và bọc an toàn `sys.stdout.reconfigure`.
- [tests/test_clean_orders.py](file:///e:/A06/A06_BUYMED/tests/test_clean_orders.py): Gỡ import `USD_TO_VND_RATE`, tăng kiểm tra bất biến đối soát và nội dung CLI Bài 1.
- [tests/test_discount_v1.py](file:///e:/A06/A06_BUYMED/tests/test_discount_v1.py): Bổ sung test `inf`/`-inf`/container, regression test số nguyên 5000 chữ số, `NaN`/`Infinity` ở `id`, cờ `-o`, và `_strict_json_loads`.
- [tests/test_discount_v2.py](file:///e:/A06/A06_BUYMED/tests/test_discount_v2.py): Bổ sung test giao thoa ngưỡng `1,080,000` & `520,000`/`520,001`, `subtotal` sai kiểu kèm `eligible` nguyên, `solve_batch_v2`, `NaN` và số nguyên 5000 chữ số.
- Không thay đổi kiến trúc tổng thể; không chạm vào 7 file đầu vào gốc tại `e:/A06`.

---

## 6. Kết quả đối soát dữ liệu độc lập (Bài 1)

Kiểm tra độc lập bằng script đọc thẳng `e:/A06/orders.csv` (không import `src.clean_orders`):

- Tổng số dòng vật lý CSV: **51** (header dòng `1`, dữ liệu dòng `2..51` = **50** bản ghi).
- **7 bất biến bắt buộc đều đạt `PASS`**:
  1. Phân hoạch 1-1: `20` dòng trong `clean.csv` + `30` dòng trong `excluded.csv` = `50` bản ghi nguồn; chỉ số dòng `row` trong `excluded.csv` là tập duy nhất thuộc `[2, 51]`.
  2. Khóa chính sạch: `20` `order_id` trong `clean.csv` là duy nhất (không trùng).
  3. Lần xuất hiện đầu của mỗi `order_id` (45 `order_id` duy nhất) được quyết định dựa trên chính bản ghi đầu đó (`20` giữ, `25` loại theo lý do đầu tiên).
  4. Cả `5` lần xuất hiện lặp lại (`O006` dòng 19, `O030` dòng 27, `O012` dòng 37, `O002` dòng 40, `O001` dòng 48) đều bị loại với lý do `DUPLICATE`.
  5. Tổng `clean.csv.revenue_vnd` tự cộng = `9,849,600 VND` == `summary.json.revenue_vnd`.
  6. Tổng `summary.json.revenue_by_customer` (`530000 + 2160000 + 1790000 + 1180000 + 1030000 + 630000 + 2529600`) = `9,849,600 VND` == `summary.json.revenue_vnd`.
  7. Thứ tự ưu tiên `DUPLICATE -> STATUS (22) -> MISSING_AMOUNT (1) -> NEGATIVE_AMOUNT (1) -> CURRENCY (1)` tuân thủ chính xác.
- **Đối chiếu `report.txt`**: Báo cáo nháp sai cả về số dòng hợp lệ (`50` thực chất là số bản ghi dữ liệu), doanh thu (`21,830,152` vs `9,849,600 VND`), lẫn kết luận kinh doanh (đồng nhất doanh thu với lợi nhuận và đề xuất dồn 100% ngân sách ưu đãi khi thiếu dữ liệu giá vốn, chi phí và độ nhạy khuyến mãi).

---

## 7. Phạm vi kiểm thử & bằng chứng chạy test thực tế

Sau khi hoàn tất mọi sửa đổi cuối cùng, đã chạy lại toàn bộ lệnh kiểm chứng từ `A06_BUYMED/`:

```text
python -m pytest -v
============================= 87 passed in 2.44s ==============================
```

Đồng thời đã xác minh thực tế qua CLI `stdin` với payload phá hoại:
- Số nguyên 5,000 chữ số kèm đơn hợp lệ -> `returncode = 0`, `stderr = ''`, đơn lỗi trả `INVALID_INPUT`, đơn hợp lệ tính đúng.
- `{"id": NaN, "subtotal": 100, "shipping": 0}` -> `returncode = 0`, `stderr = ''`, stdout trả `[{"id": null, "error": "INVALID_INPUT"}]` hợp chuẩn RFC 8259.
- Xác minh toàn bộ 7 file gốc tại `e:/A06` còn nguyên vẹn bằng SHA-256.

---

## 8. Những giới hạn còn tồn tại

1. **Dữ liệu CSV có `amount` không rỗng nhưng không phải số nguyên** (ví dụ `"12.5"`, `"abc"`): Do bộ mã lý do của đề không có mã cho sai định dạng số, chương trình ném `ValueError` dừng quá trình thay vì âm thầm ép kiểu hay tự tạo mã mới. Đây là lựa chọn bảo vệ dữ liệu hợp lý khi dữ liệu đầu vào thực tế không có trường hợp này.
2. **Trùng `id` giữa các phần tử trong cùng batch JSON của V1/V2**: Do đặc tả yêu cầu xử lý độc lập từng phần tử và không quy định lỗi cho `id` trùng trong V1/V2, chương trình xử lý không trạng thái theo từng phần tử (đã ghi nhận rõ giả định trong `DESIGN_NOTES.md`).
3. **Đọc luồng lớn trong bộ nhớ**: Cả V1/V2 đều đọc toàn bộ mảng JSON vào bộ nhớ trước khi xử lý; phù hợp với quy mô dữ liệu kiểm tra theo đề bài nhưng nếu mở rộng sang file hàng trăm MB sẽ cần streaming parser.

---

## 9. Kết luận kiểm toán

**KẾT LUẬN: PASS (Đạt chuẩn chấp nhận nộp bài).**

Sau khi phát hiện và khắc phục triệt để 2 lỗi `MEDIUM` (sập chương trình với số nguyên > 4,300 chữ số và phát sinh JSON `NaN`/`Infinity` sai chuẩn RFC 8259) cùng 4 điểm yếu nhỏ ở bộ test, toàn bộ sản phẩm đạt tính đúng đắn nghiệp vụ, tính xác định số nguyên, tính cô lập lỗi batch, đầy đủ tài liệu và **87/87 kiểm thử tự động PASS**.

