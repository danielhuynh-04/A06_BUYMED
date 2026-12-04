# Kết quả Thực thi Thực tế (Run Results)

Tài liệu này ghi nhận trung thực các lệnh đã chạy, kết quả thực thi, đầu ra mẫu và kết quả đối soát độc lập tại thư mục dự án `A06_BUYMED`.

## 1. Môi trường thực thi

- Hệ điều hành: Windows (`win32`)
- Python: `Python 3.10.11`
- Test runner: `pytest 9.2.0`

## 2. Kết quả chạy Bài 1 (`clean_orders.py`)

Lệnh thực thi từ thư mục gốc `A06_BUYMED`:

```bash
python src/clean_orders.py
```

Tóm tắt kết quả thu được trong `outputs/`:

- Tổng số bản ghi nguồn trong `inputs/orders.csv`: `50` bản ghi dữ liệu (51 dòng vật lý, header ở dòng 1, bản ghi ở dòng 2–51).
- `outputs/clean.csv`: `20` đơn hàng hợp lệ.
- `outputs/excluded.csv`: `30` bản ghi bị loại, phân bố theo đúng thứ tự ưu tiên:
  - `STATUS`: `22`
  - `DUPLICATE`: `5` (`O006` dòng 19, `O030` dòng 27, `O012` dòng 37, `O002` dòng 40, `O001` dòng 48)
  - `CURRENCY`: `1` (`O024` dòng 6, `200 EUR`)
  - `NEGATIVE_AMOUNT`: `1` (`O018` dòng 16, `-100 VND`)
  - `MISSING_AMOUNT`: `1` (`O012` dòng 31, `amount` rỗng)

Nội dung thực tế `outputs/summary.json`:

```json
{
  "valid_orders": 20,
  "revenue_vnd": 9849600,
  "revenue_by_customer": {
    "C01": 530000,
    "C02": 2160000,
    "C03": 1790000,
    "C04": 1180000,
    "C05": 1030000,
    "C06": 630000,
    "C07": 2529600
  }
}
```

### Đối soát độc lập Bài 1

1. Kiểm tra phân hoạch bản ghi: `20 (clean) + 30 (excluded) = 50` bản ghi đầu vào; mỗi dòng từ `2` đến `51` xuất hiện đúng một lần.
2. Kiểm tra tính duy nhất trong `clean.csv`: `20` dòng có đúng `20` `order_id` khác nhau.
3. Kiểm tra quy đổi `USD`: `O006` (`26 USD`) -> `26 * 24,600 = 639,600 VND`.
4. Kiểm tra giữ giá trị `0`: `O030` (dòng 11, `C03`, `0 VND`) có mặt trong `clean.csv` với `revenue_vnd = 0`; bản sao ở dòng 27 bị loại với lý do `DUPLICATE`.
5. Kiểm tra đánh dấu `order_id` khi bản ghi đầu bị loại: `O012` (dòng 31) bị loại vì `MISSING_AMOUNT`; bản ghi thứ hai ở dòng 37 bị loại vì `DUPLICATE`.
6. Cầu nối đối soát giữa báo cáo nháp (`21,830,152`) và kết quả chuẩn (`9,849,600`):
   - Doanh thu nháp cộng thẳng cột `amount`: `21,830,152`
   - Trừ 22 đơn không `COMPLETED`: `- 11,380,000`
   - Trừ 5 dòng `DUPLICATE`: `- 1,240,026`
   - Trừ 1 đơn `EUR` (`O024`): `- 200`
   - Trừ 1 đơn âm (`O018 = -100`): `+ 100`
   - Cộng chênh lệch quy đổi `USD` (`639,600 - 26`): `+ 639,574`
   - Kết quả đối soát: **`9,849,600 VND`** (khớp chính xác 100%).

## 3. Kết quả chạy V1 (`discount_v1.py`) và V2 (`discount_v2.py`)

### V1 với `inputs/sample_v1.json`

Lệnh thực thi:

```bash
python src/discount_v1.py inputs/sample_v1.json -o outputs/v1_result.json
```

Đầu ra thực tế (`outputs/v1_result.json`):

```json
[
  {
    "id": "S1",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30000
  },
  {
    "id": "S2",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30001
  },
  {
    "id": "S3",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 549999
  }
]
```

### V2 với `inputs/sample_v2.json`

Lệnh thực thi:

```bash
python src/discount_v2.py inputs/sample_v2.json -o outputs/v2_result.json
```

Đầu ra thực tế (`outputs/v2_result.json`):

```json
[
  {
    "id": "S1",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30000
  },
  {
    "id": "S2",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 30001
  },
  {
    "id": "S3",
    "automatic_discount": 0,
    "voucher_discount": 0,
    "shipping": 30000,
    "total": 549999
  }
]
```

Cả `python src/discount_v1.py inputs/sample_v1.json` (đọc file), `Get-Content -Raw inputs/sample_v2.json | python src/discount_v2.py` (đọc `stdin`) và gọi qua `python -m src.discount_v1` / `python -m src.discount_v2` đều trả về JSON hợp lệ duy nhất trên `stdout`, `stderr` trống, exit code `0`.

## 4. Kết quả chạy bộ kiểm thử tự động (`pytest`)

Lệnh thực thi:

```bash
python -m pytest -v
```

Kết quả thực tế:

- Tổng số test case: **87 collected**
- Kết quả: **87 passed** (0 failed, 0 skipped)
- Phân bổ:
  - `tests/test_clean_orders.py`: 11 test cases (kiểm tra quy tắc làm sạch, thứ tự ưu tiên, giá trị `0`, duplicate sau lỗi, đối soát độc lập trên `orders.csv`, validation CSV và nội dung CLI).
  - `tests/test_discount_v1.py`: 45 test cases (kiểm tra biên tính toán V1, chặn boolean/float/inf/container/string/null/âm/vượt ngưỡng, cô lập lỗi theo phần tử, regression test số nguyên >4,300 chữ số và `NaN`/`Infinity` theo RFC 8259, CLI file/stdin/`-o`/lỗi JSON).
  - `tests/test_discount_v2.py`: 31 test cases (kiểm tra `eligible` với biên `0`, `1`, `520000`, `520001`, `1055555`, `1055556`, `1079999`, `subtotal - 1`, miễn phí ship dựa trên `subtotal` kể cả tại `1,080,000`, từ chối `eligible` và `subtotal` sai kiểu, cô lập lỗi batch V2, kiểm thử hồi quy V2 vs V1 trên toàn bộ điểm biên + 200 đơn ngẫu nhiên seed `202606`, kiểm thử CLI V2).
