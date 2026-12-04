# Tài liệu Thiết kế Kỹ thuật (Design Notes)

## 1. Ma trận truy vết yêu cầu (Requirement Traceability Matrix)

| Mã yêu cầu | Mô tả nghiệp vụ | Thành phần triển khai | Kiểm thử xác minh | Kết quả / Đầu ra |
| --- | --- | --- | --- | --- |
| `REQ-1.1` | Đọc `orders.csv` theo đúng thứ tự dòng; header là dòng 1, bản ghi đầu là dòng 2 | `src/clean_orders.py::read_orders_csv` | `test_exclusion_reasons_and_csv_line_numbers`, `test_independent_reconciliation_on_actual_dataset` | Đọc đủ 50 bản ghi từ dòng 2 đến dòng 51 |
| `REQ-1.2` | Ưu tiên 1 `DUPLICATE`: giữ lần xuất hiện đầu tiên, đánh dấu đã gặp ngay cả khi bản ghi đầu bị loại | `src/clean_orders.py::clean_order_rows` | `test_duplicate_marks_seen_even_when_first_row_excluded`, `test_priority_order_strict` | 5 bản ghi trùng bị loại (`O006`, `O030`, `O012`, `O002`, `O001`) |
| `REQ-1.3` | Ưu tiên 2 `STATUS`: chỉ giữ `status == "COMPLETED"` | `src/clean_orders.py::clean_order_rows` | `test_exclusion_reasons_and_csv_line_numbers`, `test_priority_order_strict` | 22 bản ghi bị loại (`PENDING`, `REFUNDED`, `CANCELLED`) |
| `REQ-1.4` | Ưu tiên 3 `MISSING_AMOUNT`: rỗng bị loại, không chuyển thành 0 | `src/clean_orders.py::clean_order_rows` | `test_exclusion_reasons_and_csv_line_numbers`, `test_priority_order_strict` | 1 bản ghi (`O012` dòng 31) bị loại vì thiếu `amount` |
| `REQ-1.5` | Ưu tiên 4 `NEGATIVE_AMOUNT`: `amount` phải là số nguyên `>= 0`; giữ giá trị `0` | `src/clean_orders.py::parse_strict_integer`, `clean_order_rows` | `test_valid_vnd_usd_and_zero_amount_preserved`, `test_exclusion_reasons_and_csv_line_numbers` | `O018` (`-100`) bị loại; `O030` (`0`) được giữ |
| `REQ-1.6` | Ưu tiên 5 `CURRENCY`: chỉ hỗ trợ `VND`, `USD` (`1 USD = 24,600 VND` bằng phép toán nguyên) | `src/clean_orders.py::convert_to_vnd` | `test_valid_vnd_usd_and_zero_amount_preserved`, `test_exclusion_reasons_and_csv_line_numbers` | `O024` (`EUR`) bị loại; `O006` (`26 USD`) -> `639,600 VND` |
| `REQ-1.7` | Xuất `clean.csv`, `excluded.csv`, `summary.json` đúng schema | `src/clean_orders.py::write_cleaning_outputs` | `test_independent_reconciliation_on_actual_dataset`, `test_clean_orders_cli_execution` | 20 đơn hợp lệ, tổng `9,849,600 VND`, 7 khách hàng |
| `REQ-2.1` | V1 giảm giá tự động: `subtotal > 520,000` -> `min((subtotal * 9) // 100, 95,000)` | `src/pricing_core.py::compute_automatic_discount`, `src/discount_v1.py` | `test_v1_exact_calculations` | Đúng tại biên `520000`, `520001`, `1055555`, `1055556` |
| `REQ-2.2` | V1 miễn phí ship khi `subtotal >= 1,080,000` (trước giảm giá) | `src/pricing_core.py::compute_shipping_fee` | `test_v1_exact_calculations` | `1079999` giữ ship, `1080000` ship = `0` |
| `REQ-2.3` | V1 `voucher_discount = 0`; `total = subtotal - automatic_discount - voucher_discount + shipping` | `src/pricing_core.py::calculate_payment` | `test_v1_exact_calculations` | Mọi đơn hợp lệ trả về đúng 5 trường |
| `REQ-2.4` | V1 kiểm tra kiểu số nguyên nghiêm ngặt `[0, 1,000,000,000]`, cô lập lỗi từng phần tử | `src/pricing_core.py::is_valid_money_int`, `process_batch` | `test_v1_rejects_invalid_inputs`, `test_v1_batch_isolation_preserves_valid_items` | Từ chối `bool`, `float`, `str`, `None`, âm, vượt ngưỡng |
| `REQ-2.5` | V1 đọc mảng JSON từ file hoặc `stdin`, chỉ xuất JSON ra `stdout` | `src/pricing_core.py::run_cli`, `src/discount_v1.py::main` | `test_v1_cli_file_and_stdin_and_errors` | Chạy file/stdin thành công; lỗi ghi ra `stderr` |
| `REQ-3.1` | V2 thêm `eligible` (số nguyên nghiêm ngặt `0 <= eligible <= subtotal`) | `src/discount_v2.py::solve_item_v2` | `test_v2_rejects_invalid_eligible_and_inputs` | Từ chối `eligible > subtotal`, âm, `bool`, `float`, thiếu |
| `REQ-3.2` | V2 dùng `eligible` tính giảm giá tự động; vẫn dùng `subtotal` đầy đủ tính miễn phí ship & `total` | `src/discount_v2.py::solve_item_v2`, `src/pricing_core.py::calculate_payment` | `test_v2_exact_calculations` | Đúng ở mọi biên `eligible`, không thêm `eligible` vào output |
| `REQ-3.3` | Kiểm thử hồi quy: khi `eligible == subtotal`, V2 cho kết quả giống hệt V1 | `src/discount_v1.py`, `src/discount_v2.py` | `test_regression_v2_matches_v1_when_eligible_equals_subtotal`, `test_v2_cli_file_and_stdin_and_sample_equivalence` | Khớp 100% trên các điểm biên và 200 mẫu ngẫu nhiên seed cố định |

---

## 2. Tại sao sử dụng phép toán số nguyên

1. **Loại bỏ sai số biểu diễn dấu phẩy động (IEEE-754)**: Trong Python, số thực `float` dùng biểu diễn nhị phân 64-bit, có thể gây sai lệch nhỏ khi nhân với `0.09` (ví dụ sai lệch dạng `x.9999999999999` khiến `int(...)` làm tròn sai `1 VND` ở các giá trị lớn).
2. **Đúng ngữ nghĩa làm tròn xuống (floor) trên tiền tệ VND**: Với `discount_base_vnd >= 0`, phép chia nguyên `(discount_base_vnd * 9) // 100` tương đương chính xác về mặt toán học với $\lfloor \text{base} \times 0.09 \rfloor$ mà không qua bước chuyển đổi trung gian sang số thực.
3. **Quy đổi tỷ giá chính xác**: Tỷ giá `1 USD = 24,600 VND` là số nguyên, do đó `amount * 24600` bảo toàn độ chính xác tuyệt đối với mọi giá trị nguyên dương.

---

## 3. Tại sao phải kiểm tra kiểu dữ liệu nghiêm ngặt

Trong Python, `bool` là lớp con của `int` (`issubclass(bool, int) is True`), nên:

- `isinstance(True, int)` trả về `True` (và `True == 1`).
- `isinstance(False, int)` trả về `True` (và `False == 0`).

Nếu chỉ kiểm tra `isinstance(value, int)` và `0 <= value <= 1_000_000_000`, các giá trị JSON như `{"subtotal": true, "shipping": false}` sẽ bị nhận nhầm là `subtotal = 1`, `shipping = 0` và tính tiền sai. Vì vậy `pricing_core.is_strict_int` kiểm tra:

```python
isinstance(value, int) and not isinstance(value, bool)
```

Cách kiểm tra này từ chối dứt khoát `bool`, `float` (`100.0`, `NaN`), `str` (`"100"`), `None` (`null`), `list`, `dict`, chỉ chấp nhận số nguyên JSON thực sự.

---

## 4. Tại sao phải kiểm tra trùng (`DUPLICATE`) trước các điều kiện khác

1. **Tính toàn vẹn khóa chính (`order_id`)**: Trong dữ liệu giao dịch, mỗi `order_id` đại diện cho một đơn hàng duy nhất. Nếu một `order_id` xuất hiện nhiều lần trong file nguồn, các dòng lặp lại đều là dữ liệu dư thừa cần gắn nhãn `DUPLICATE`.
2. **Vì sao đánh dấu `order_id` đã xuất hiện ngay cả khi bản ghi đầu bị loại vì lý do khác**:
   - Xét `O012` trong `orders.csv`: dòng 31 là `(O012, C06, COMPLETED, "", VND)` bị loại do `MISSING_AMOUNT`; dòng 37 là `(O012, C06, COMPLETED, "", VND)` cũng thiếu `amount`. Nếu không đánh dấu `O012` ngay tại dòng 31, dòng 37 sẽ tiếp tục bị ghi nhận thành `MISSING_AMOUNT` thay vì `DUPLICATE`.
   - Tổng quát hơn, nếu một đơn `O999` xuất hiện lần đầu ở dòng 2 với trạng thái `CANCELLED` và xuất hiện lại ở dòng 10 với trạng thái `COMPLETED`, việc đánh dấu `O999` đã xuất hiện ở dòng 2 ngăn bản sao phía sau vô tình được tính là hợp lệ nếu người dùng giả định bản ghi đầu là bản gốc trong luồng đọc tuần tự.
3. **Thứ tự ưu tiên nhất quán**: `DUPLICATE -> STATUS -> MISSING_AMOUNT -> NEGATIVE_AMOUNT -> CURRENCY` giúp mỗi dòng bị loại có đúng một nguyên nhân xác định (deterministic), tách biệt rõ lỗi trùng lặp dữ liệu, lỗi trạng thái nghiệp vụ, lỗi thiếu giá trị, lỗi miền giá trị và lỗi đơn vị tiền tệ.

---

## 5. Tại sao giao dịch giá trị 0 vẫn được giữ

1. Trong `orders.csv`, dòng 11 (`O030`, `C03`, `COMPLETED`, `0`, `VND`) là một đơn hàng đã hoàn tất có giá trị bằng `0`. Về mặt nghiệp vụ, đơn hàng `0 VND` hoàn toàn có thể phát sinh hợp pháp (đơn hàng tặng kèm, đổi trả bảo hành 0 đồng, hoặc đơn được tài trợ 100% chi phí).
2. Trong lập trình Python, lỗi phổ biến là kiểm tra kiểu `if amount:` hoặc `if not row["amount"]:` sau khi ép kiểu sang `int`, khiến `0` bị xem là falsy và bị loại nhầm như giá trị thiếu. Mã nguồn sử dụng kiểm tra chuỗi rỗng trước khi ép kiểu (`raw_amount.strip() == ""`) và kiểm tra `amount < 0`, bảo đảm `0` được giữ lại.
3. Về tổng hợp khách hàng: khách hàng có đơn hợp lệ bằng `0` vẫn là khách hàng có giao dịch hoàn tất hợp lệ, do đó phải xuất hiện trong `revenue_by_customer` (với giá trị đóng góp `0` từ đơn đó). Ngược lại, khách hàng không có bất kỳ đơn hợp lệ nào không được đưa vào `revenue_by_customer`.

---

## 6. Tại sao V2 phải tách `eligible` và `subtotal`

Trong bài toán bán lẻ / phân phối dược phẩm thực tế (như mô hình của Buymed):

- Một giỏ hàng có tổng giá trị hàng hóa là `subtotal`, nhưng không phải mọi sản phẩm đều được áp dụng khuyến mãi tự động (ví dụ: thuốc kê đơn theo quy định, sản phẩm thuộc danh mục giá net hoặc sản phẩm loại trừ khỏi chương trình ưu đãi).
- `eligible` biểu diễn phần giá trị hàng hóa đủ điều kiện hưởng ưu đãi (`0 <= eligible <= subtotal`).
- **Quy tắc tách bạch rõ trách nhiệm của hai biến**:
  - `eligible`: quyết định ngưỡng kích hoạt giảm giá (`eligible > 520,000`), cơ sở tính 9% (`(eligible * 9) // 100`), và áp trần tối đa `95,000 VND`.
  - `subtotal`: vẫn phản ánh quy mô thực tế toàn đơn hàng để xét ngưỡng miễn phí vận chuyển (`subtotal >= 1,080,000`) và làm gốc tính tổng tiền phải thanh toán (`subtotal - automatic_discount - voucher_discount + shipping`).
- Khi toàn bộ giỏ hàng đều đủ điều kiện (`eligible == subtotal`), V2 thu gọn chính xác về hành vi của V1 — đây là bất biến hồi quy quan trọng để đảm bảo nâng cấp nghiệp vụ không phá vỡ logic cũ.

---

## 7. Tại sao doanh thu không đồng nghĩa với lợi nhuận và các trường dữ liệu cần bổ sung

### 7.1. Vì sao báo cáo nháp (`report.txt`) sai lệch nghiêm trọng

`report.txt` ghi: *"số dòng = 50; doanh thu = 21,830,152 VND (cộng trực tiếp cột amount). Kết luận: khách hàng có doanh thu cao nhất là khách hàng có lợi nhuận cao nhất; nên cấp toàn bộ ngân sách ưu đãi cho khách hàng đó."*

Các sai sót cụ thể khi đối chiếu với `orders.csv`:

1. **Nhầm lẫn khái niệm số dòng**: `orders.csv` có 51 dòng vật lý (dòng 1 là header, dòng 2–51 là 50 bản ghi dữ liệu). Con số `50` không phải số đơn duy nhất (45 `order_id` duy nhất) và càng không phải số đơn hợp lệ (chỉ có 20 đơn hợp lệ).
2. **Cộng gộp đơn chưa hoàn tất**: Đã cộng 22 dòng có trạng thái `PENDING` (8), `REFUNDED` (7), `CANCELLED` (7), làm đội doanh thu thêm `11,380,000 VND`.
3. **Tính trùng bản ghi lặp (`DUPLICATE`)**: Đã cộng thêm 5 bản ghi trùng (tổng `1,240,026 VND`, gồm `O006` 26, `O030` 0, `O012` rỗng, `O002` 720,000, `O001` 520,000).
4. **Cộng trực tiếp khác đơn vị tiền tệ và bỏ qua tỷ giá**:
   - Cộng thẳng `200` của `O024` (`EUR` — không được hỗ trợ).
   - Cộng thẳng `26` của `O006` (`USD`) như `26 VND` thay vì quy đổi `26 * 24,600 = 639,600 VND` (tạo ra phần lẻ `...152 = +200 + 26 + 26 - 100` trong `21,830,152`).
5. **Cộng cả giá trị âm**: Tính cả `-100 VND` của `O018`.
6. **Xác định sai luôn cả khách hàng dẫn đầu doanh thu**: Nếu cộng thô chưa làm sạch, `C02` dẫn đầu (`4,490,000`), `C03` đứng thứ hai (`4,250,000`), `C07` đứng thứ ba (`3,260,052`). Sau khi làm sạch và quy đổi USD đúng chuẩn, **`C07` mới là khách hàng có doanh thu hợp lệ cao nhất (`2,529,600 VND`)**, vượt `C02` (`2,160,000 VND`) và `C03` (`1,790,000 VND`).

### 7.2. Doanh thu không phải lợi nhuận & rủi ro khi dồn 100% ngân sách ưu đãi

- **Không thể xác định lợi nhuận từ `orders.csv`**: Bảng dữ liệu hiện tại chỉ có tổng tiền đơn (`amount`) và tiền tệ (`currency`), hoàn toàn thiếu dữ liệu chi phí. Một khách hàng có doanh thu cao vẫn có thể tạo lợi nhuận ròng thấp hoặc âm nếu mua chủ yếu hàng biên lợi nhuận thấp, nhận chiết khấu cao, phí vận chuyển lớn hoặc tỷ lệ hoàn/hủy cao (chú ý trong dữ liệu thô, `C07` cũng có 1 đơn `CANCELLED` và 1 đơn `REFUNDED`).
- **Không đủ cơ sở cấp toàn bộ ngân sách ưu đãi cho một khách hàng**:
  - Rủi ro tập trung quá mức vào một tài khoản (single-customer concentration risk).
  - Thiếu bằng chứng về hiệu quả gia tăng (incrementality / promotion elasticity): khách hàng đứng đầu có thể đã mua tự nhiên mà không cần toàn bộ ngân sách ưu đãi, trong khi các khách hàng nhóm giữa (`C02`, `C03`, `C04`, `C05`) có dư địa tăng trưởng hoặc nguy cơ rời bỏ cao hơn.

### 7.3. Các trường dữ liệu cần bổ sung

Để phân tích lợi nhuận thực và phân bổ ngân sách ưu đãi có cơ sở, cần bổ sung:

1. **Nhóm giá vốn & biên lợi nhuận**: `cogs_vnd` / `unit_cost`, `sku_id`, `product_category`, `quantity`, `gross_margin`.
2. **Nhóm chi phí bán hàng & vận hành**: `discount_amount`, `voucher_cost`, `shipping_fee_charged`, `actual_shipping_cost`, `payment_gateway_fee`, `tax_amount` / `vat`.
3. **Nhóm hành vi & vòng đời khách hàng**: `order_timestamp`, `customer_segment` / `tier`, `acquisition_channel`, `refund_reason`, `is_promo_order` (để đánh giá độ nhạy khuyến mãi và giá trị vòng đời LTV).

---

## 8. Các trường hợp chưa được đặc tả rõ và cách xử lý

1. **Giá trị `amount` không rỗng nhưng không phải số nguyên trong CSV** (ví dụ `"12.5"`, `"abc"`, `"1,000"`):
   - Bộ mã lý do chuẩn của đề chỉ gồm 5 giá trị: `DUPLICATE`, `STATUS`, `MISSING_AMOUNT`, `NEGATIVE_AMOUNT`, `CURRENCY`. Không có mã cho lỗi định dạng số.
   - Do không được phép tự ý tạo mã lý do mới hoặc âm thầm làm tròn `"12.5"` thành `12`, `clean_orders.py` chủ động kiểm tra chặt định dạng số nguyên ASCII và ném ngoại lệ `ValueError` kèm số dòng CSV nếu gặp trường hợp này (trong `orders.csv` thực tế không có trường hợp nào như vậy).
2. **`order_id` hoặc `customer_id` bị rỗng trong CSV**:
   - Không có mã lý do riêng trong đặc tả; `clean_orders.py` ném `ValueError` rõ ràng để tránh tạo bản ghi trùng rỗng hoặc khách hàng rỗng.
3. **Phần tử không phải JSON object hoặc `id` không hợp lệ trong mảng đầu vào V1/V2**:
   - Nếu phần tử không phải `dict`, trả về `{"id": null, "error": "INVALID_INPUT"}`.
   - Nếu thiếu `"id"` hoặc `"id"` là `None`, số, boolean, chuỗi rỗng/khoảng trắng, giữ nguyên giá trị `item.get("id")` (hoặc `None` nếu thiếu) và trả về `{"id": ..., "error": "INVALID_INPUT"}` để tiếp tục xử lý phần còn lại của batch.
4. **Trùng lặp `id` giữa các phần tử trong mảng JSON của V1/V2**:
   - Khác với Bài 1, đặc tả Bài 2 và Bài 3 yêu cầu xử lý từng phần tử độc lập ("không dừng cả mảng khi một đơn sai") và không quy định lỗi cho `id` trùng trong batch. Vì vậy V1/V2 giữ tính stateless trên từng phần tử (không từ chối chéo giữa các phần tử).
5. **Lỗi cấu trúc JSON cấp cao nhất trong V1/V2** (JSON hỏng cú pháp hoặc không phải mảng JSON):
   - Không thể tạo mảng kết quả theo từng phần tử; chương trình ghi thông báo chẩn đoán ra `stderr`, giữ `stdout` trống và thoát với mã lỗi `1`.

