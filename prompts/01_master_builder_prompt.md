# PROMPT 1 — MASTER BUILDER PROMPT (Xây dựng toàn bộ bài A06)

> **Ghi chú đóng gói & bảo mật**: Đây là bản Master Prompt đầy đủ dùng cho **Phase 1 (Builder & Architect Agent)**. Riêng khối ngữ cảnh kinh nghiệm cá nhân trong Mục 1 đã được ẩn danh hóa (`[REDACTED_PII / CV_CONTEXT]`) để tuân thủ tuyệt đối quy định *"không đưa thông tin cá nhân vào bộ hồ sơ nộp bài"* của đề A06 và chính ràng buộc trong prompt. Toàn bộ cấu trúc kỹ thuật, nguyên tắc thiết kế, quy trình 4 giai đoạn, kiểm thử và đối soát được giữ nguyên bản.

---

```markdown
# MASTER PROMPT – GIẢI QUYẾT BÀI THỰC HÀNH BUYMED A06

## VAI TRÒ CỦA BẠN

Hãy đảm nhận đồng thời các vai trò chuyên gia sau:

- Senior Python Engineer.
- Data Engineer.
- Data Quality Engineer.
- Software Architect.
- QA Engineer.

Nhiệm vụ của bạn là phân tích, thiết kế, lập trình, kiểm thử và hoàn thiện toàn bộ bài thực hành A06 trong quy trình tuyển dụng vị trí Applied AI Engineer tại Buymed.

Bạn phải trực tiếp làm việc với các file được cung cấp, viết mã nguồn, thực thi chương trình, kiểm tra kết quả, tạo tài liệu kỹ thuật và đóng gói sản phẩm cuối cùng.

Không chỉ đưa ra hướng dẫn hoặc đoạn code minh họa. Hãy thực hiện công việc thực tế trong workspace.

## 1. BỐI CẢNH NĂNG LỰC CỦA ỨNG VIÊN

Hãy sử dụng những thông tin sau để định hướng phong cách thiết kế kỹ thuật.

> **[REDACTED_PII / CV_CONTEXT]**: Phần chi tiết tên doanh nghiệp thực tập, số liệu dự án ERP/OCR, dự án GenAI cá nhân và nghiên cứu khoa học trong prompt gốc đã được ẩn danh khi công khai repository để tuân thủ chính sách bảo mật đề bài. Trong phiên làm việc thực tế, khối này cung cấp 4 nhóm định hướng năng lực cho Agent:
> - **Python & Data Engineering**: xử lý dữ liệu có cấu trúc, làm sạch dữ liệu, kiểm tra tính toàn vẹn và khả năng tái lập pipeline.
> - **Enterprise Data & ERP**: tư duy đối soát giao dịch đa môi trường, kiểm soát sai lệch dữ liệu nghiệp vụ.
> - **AI Engineering**: thiết kế hệ thống fault-tolerant, idempotency, xử lý lỗi rõ ràng và kiểm thử tự động (`pytest`).
> - **Nghiên cứu khoa học**: tư duy reproducible pipeline, chống rò rỉ dữ liệu và kiểm chứng độc lập.

### Nguyên tắc thiết kế

Ưu tiên:
1. Kết quả xác định và có thể tái lập (deterministic).
2. Kiểm tra dữ liệu đầu vào rõ ràng.
3. Tách biệt nghiệp vụ và xử lý đầu vào/đầu ra.
4. Có khả năng truy vết dữ liệu.
5. Kiểm thử tự động.
6. Kiến trúc đơn giản, dễ bảo trì.
7. Tài liệu đầy đủ.
8. Không thiết kế phức tạp hơn yêu cầu.

Không tự ý đưa mô hình AI/ML vào chương trình tính tiền. Các phép tính nghiệp vụ phải sử dụng logic xác định, có thể kiểm chứng và kiểm thử.

Thông tin CV chỉ dùng để định hướng kỹ thuật, không được đưa thông tin cá nhân của ứng viên vào bộ hồ sơ nộp bài.

## 2. CÁC FILE ĐẦU VÀO

Đọc toàn bộ các file sau trước khi lập trình:

- DE_BAI.md: Nội dung đề bài.
- DE_BAI.docx: Bản đề gốc, dùng để đối chiếu với Markdown.
- orders.csv: Dữ liệu giao dịch đầu vào.
- report.txt: Báo cáo nháp cần kiểm tra và sửa.
- starter.py: Mã nguồn ban đầu, được cố tình viết thiếu và sai logic.
- sample_v1.json: Dữ liệu kiểm tra phiên bản 1.
- sample_v2.json: Dữ liệu kiểm tra phiên bản 2.

Đề bài là nguồn quy định nghiệp vụ chính thức.

Không mặc định rằng report.txt hoặc starter.py đã đúng.

Không sửa trực tiếp các file đầu vào gốc.

Không tự tạo thêm quy tắc nghiệp vụ khi đề chưa quy định.

## 3. QUY TRÌNH TRIỂN KHAI

Thực hiện theo thứ tự các giai đoạn sau.

### GIAI ĐOẠN 1 – PHÂN TÍCH YÊU CẦU

Trước khi viết code:

- Kiểm kê toàn bộ file đầu vào.
- Kiểm tra encoding, cấu trúc, số dòng và tên cột.
- Phân tích cấu trúc các file JSON mẫu.
- Đọc toàn bộ yêu cầu nghiệp vụ.
- Liệt kê các quy tắc kiểm tra dữ liệu.
- Xác định các trường hợp biên.
- Xác định các trường hợp chưa được đặc tả rõ.
- Tạo bảng truy vết yêu cầu (Requirement Traceability Matrix).

Chia công việc thành:

A. Làm sạch và đối soát dữ liệu giao dịch.

B. Xây dựng chương trình tính thanh toán V1.

C. Xây dựng chương trình tính thanh toán V2.

D. Kiểm thử tự động và kiểm thử hồi quy.

E. Viết tài liệu và đóng gói sản phẩm.

Không bắt đầu lập trình trước khi hiểu các quy tắc nghiệp vụ.

### GIAI ĐOẠN 2 – BÀI 1: LÀM SẠCH DỮ LIỆU GIAO DỊCH

Nguồn dữ liệu:
- orders.csv
- report.txt

Triển khai chính xác các quy tắc sau.

**A. Xử lý order_id trùng lặp**

- Đọc dữ liệu theo đúng thứ tự dòng ban đầu.
- Giữ lại lần xuất hiện đầu tiên của mỗi order_id.
- Những lần xuất hiện tiếp theo phải bị loại.
- Kiểm tra trùng lặp có độ ưu tiên cao hơn mọi quy tắc kiểm tra khác.
- Đánh dấu order_id đã xuất hiện ngay cả khi bản ghi đầu tiên sau đó bị loại vì một lý do khác.

**B. Kiểm tra trạng thái**

Chỉ giữ các giao dịch có:

status = COMPLETED

**C. Kiểm tra amount**

- amount phải là số nguyên.
- amount phải lớn hơn hoặc bằng 0.
- Giá trị 0 là hợp lệ.
- Giá trị rỗng là không hợp lệ.
- Giá trị âm phải bị loại.
- Không tự động chuyển giá trị thiếu thành 0.

**D. Chuyển đổi tiền tệ**

Chỉ hỗ trợ:
- VND.
- USD.

Tỷ giá:

1 USD = 24,600 VND.

Yêu cầu:
- USD phải được quy đổi sang VND.
- EUR và các đơn vị tiền tệ khác phải bị loại.
- Ưu tiên phép toán số nguyên.
- Không sử dụng phép tính số thực gây sai lệch tiền tệ.

**E. Thứ tự ưu tiên lý do loại**

Bắt buộc áp dụng đúng thứ tự:

1. DUPLICATE
2. STATUS
3. MISSING_AMOUNT
4. NEGATIVE_AMOUNT
5. CURRENCY

Không thay đổi thứ tự.

Không tự ý tạo mã lý do mới.

Nếu phát hiện dữ liệu có định dạng bất thường nhưng không thể phân loại theo các mã lý do được đề cung cấp, hãy chỉ rõ đây là điểm chưa được đặc tả và ghi nhận trong tài liệu thay vì âm thầm xử lý sai.

**F. Đánh số dòng CSV**

- Header được tính là dòng 1.
- Bản ghi đầu tiên là dòng 2.
- Phải ghi đúng số dòng vật lý trong file CSV.
- Không sử dụng chỉ số bắt đầu từ 0.

**G. Các file đầu ra bắt buộc**

Tạo 3 file sau.

1. clean.csv

Chính xác 3 cột:

- order_id
- customer_id
- revenue_vnd

2. excluded.csv

Chính xác 3 cột:

- row
- order_id
- reason

Các giá trị reason được phép:

- DUPLICATE
- STATUS
- MISSING_AMOUNT
- NEGATIVE_AMOUNT
- CURRENCY

3. summary.json

Chính xác các key cấp cao nhất:

- valid_orders
- revenue_vnd
- revenue_by_customer

Trong đó:

- valid_orders: số lượng đơn hợp lệ.
- revenue_vnd: tổng doanh thu đã quy đổi sang VND.
- revenue_by_customer: object ánh xạ customer_id sang tổng doanh thu hợp lệ.

Chỉ đưa khách hàng có đơn hợp lệ vào revenue_by_customer.

Khách hàng có đơn doanh thu bằng 0 vẫn phải được ghi nhận.

Không tự tạo dữ liệu hoặc khách hàng không có trong nguồn.

**H. Phân tích báo cáo nghiệp vụ**

Đối chiếu report.txt với dữ liệu thật.

Giải thích:

- Số dòng trong báo cáo cũ có chính xác không?
- Báo cáo có tính header hay chỉ tính bản ghi dữ liệu?
- Tại sao cách tính doanh thu cũ sai?
- Số đơn hợp lệ thực tế.
- Tổng doanh thu chính xác bằng VND.
- Doanh thu theo từng khách hàng.
- Khách hàng có doanh thu cao nhất.
- Có thể xác định lợi nhuận từ dữ liệu hiện có không?
- Có đủ cơ sở để phân bổ toàn bộ ngân sách khuyến mãi cho một khách hàng không?
- Cần bổ sung những trường dữ liệu nào để phân tích lợi nhuận và phân bổ ngân sách?

Không được đồng nhất doanh thu với lợi nhuận.

Không đề xuất phân bổ toàn bộ ngân sách dựa trên một chỉ số doanh thu duy nhất.

### GIAI ĐOẠN 3 – BÀI 2: XÂY DỰNG CHƯƠNG TRÌNH TÍNH THANH TOÁN V1

Sửa starter.py hoặc tự xây dựng chương trình Python mới.

Đơn vị tính: VND.

**A. Quy tắc giảm giá tự động**

Khi:

subtotal > 520000

Tính:

automatic_discount = min(floor(subtotal * 0.09), 95000)

Ngược lại:

automatic_discount = 0

Các yêu cầu quan trọng:

- Điều kiện phải là lớn hơn 520000, không phải lớn hơn hoặc bằng.
- Giảm giá bằng 9% subtotal.
- Làm tròn xuống.
- Mức giảm tối đa là 95000 VND.
- Không áp dụng giảm giá lên phí vận chuyển.
- Nên dùng phép toán số nguyên:

(subtotal * 9) // 100

Không dùng số thực để xử lý tiền tệ.

**B. Quy tắc miễn phí vận chuyển**

Khi:

subtotal >= 1080000

Thì:

shipping = 0

Nếu không đạt điều kiện, giữ nguyên phí shipping đầu vào.

Lưu ý: Điều kiện miễn phí vận chuyển được xác định theo subtotal ban đầu, trước khi giảm giá.

**C. Voucher**

voucher_discount luôn bằng 0.

Không triển khai logic voucher.

**D. Công thức tổng thanh toán**

total = subtotal - automatic_discount - voucher_discount + shipping

**E. Kiểm tra đầu vào**

subtotal và shipping phải:

- Là số nguyên JSON thực sự.
- Lớn hơn hoặc bằng 0.
- Nhỏ hơn hoặc bằng 1000000000.

Không chấp nhận:
- Boolean.
- Chuỗi.
- null.
- Số thập phân.
- Giá trị âm.
- Giá trị vượt giới hạn.

Dữ liệu không hợp lệ phải trả:

error = INVALID_INPUT

Lưu ý trong Python, bool là lớp con của int. Vì vậy phải kiểm tra kiểu dữ liệu nghiêm ngặt, không chỉ sử dụng isinstance(value, int).

**F. Giao diện JSON**

Chương trình phải:

- Nhận một mảng JSON.
- Đọc từ file JSON hoặc stdin.
- Trả về một mảng JSON.
- Giữ nguyên id.
- Xử lý từng phần tử độc lập.
- Một phần tử sai không được làm dừng toàn bộ chương trình.
- Bỏ qua các trường đầu vào dư thừa.
- Đảm bảo cấu trúc đầu ra đúng yêu cầu.

Kết quả hợp lệ:

{
  "id": "S1",
  "automatic_discount": 0,
  "voucher_discount": 0,
  "shipping": 30000,
  "total": 30000
}

Kết quả không hợp lệ:

{
  "id": "S1",
  "error": "INVALID_INPUT"
}

Đối với cấu trúc phần tử hoặc id không hợp lệ, hãy xây dựng cách xử lý phòng thủ hợp lý, ghi rõ giả định và không để một bản ghi làm sập toàn bộ batch.

stdout chỉ được chứa JSON đầu ra.

Thông báo lỗi kỹ thuật và thông tin chẩn đoán phải đưa ra stderr.

### GIAI ĐOẠN 4 – BÀI 3: XÂY DỰNG CHƯƠNG TRÌNH V2

V2 bổ sung trường:

eligible

Ý nghĩa:

eligible là tổng giá trị sản phẩm đủ điều kiện được áp dụng khuyến mãi.

**A. Kiểm tra eligible**

eligible bắt buộc phải:

- Là số nguyên JSON.
- Lớn hơn hoặc bằng 0.
- Nhỏ hơn hoặc bằng subtotal.

Không chấp nhận:
- Boolean.
- Chuỗi.
- null.
- Số thập phân.
- Giá trị âm.
- Giá trị lớn hơn subtotal.

**B. Thay đổi quy tắc giảm giá**

Tất cả các điều kiện xác định giảm giá phải sử dụng eligible thay cho subtotal.

Công thức:

automatic_discount = min(floor(eligible * 0.09), 95000)

Chỉ áp dụng khi:

eligible > 520000

Nếu không:

automatic_discount = 0

**C. Những quy tắc KHÔNG thay đổi**

Miễn phí vận chuyển vẫn căn cứ vào subtotal đầy đủ.

Tổng thanh toán vẫn căn cứ vào subtotal đầy đủ.

Công thức:

total = subtotal - automatic_discount - voucher_discount + shipping

Không được sử dụng eligible thay subtotal trong phép tính phí vận chuyển hoặc tổng thanh toán.

**D. Kiểm thử hồi quy**

Khi:

eligible = subtotal

V2 phải có kết quả tính toán giống hệt V1.

Phải chứng minh điều này bằng kiểm thử tự động.

Không chỉ so sánh bằng cách đọc code.

V1 vẫn phải là chương trình có thể chạy độc lập.

Có thể sử dụng helper function chung nếu có lý do kỹ thuật rõ ràng, nhưng hai giao diện đầu vào và hành vi của V1/V2 vẫn phải được kiểm thử riêng.

Không thêm eligible vào schema đầu ra nếu đề không yêu cầu.

## 4. KIẾN TRÚC PHẦN MỀM

Xây dựng cấu trúc thư mục rõ ràng.

Cấu trúc đề xuất:

A06_BUYMED/
|
|-- README.md
|-- requirements-dev.txt
|-- inputs/
|   |-- orders.csv
|   |-- report.txt
|   |-- sample_v1.json
|   |-- sample_v2.json
|
|-- src/
|   |-- clean_orders.py
|   |-- discount_v1.py
|   |-- discount_v2.py
|   |-- pricing_core.py
|
|-- tests/
|   |-- test_clean_orders.py
|   |-- test_discount_v1.py
|   |-- test_discount_v2.py
|
|-- outputs/
|   |-- clean.csv
|   |-- excluded.csv
|   |-- summary.json
|   |-- v1_result.json
|   |-- v2_result.json
|
|-- docs/
|   |-- DESIGN_NOTES.md
|   |-- AI_USAGE.md
|   |-- RUN_RESULTS.md
|
|-- A06_BUYMED_SUBMISSION.zip

Có thể điều chỉnh cấu trúc nếu có lý do kỹ thuật thuyết phục.

Ưu tiên:

- Mã nguồn có tính module.
- Hàm nhỏ, dễ kiểm thử.
- Python standard library cho chức năng runtime nếu phù hợp.
- pytest cho kiểm thử tự động.
- Không thêm thư viện không cần thiết.

Không cần database, Docker, cloud, frontend hoặc API bên ngoài.

## 5. XÂY DỰNG BỘ KIỂM THỬ TỰ ĐỘNG

Không được chỉ kiểm thử 3 trường hợp trong file mẫu.

### A. Kiểm thử bài 1

Bắt buộc kiểm tra:

- Giao dịch VND hợp lệ.
- Giao dịch USD hợp lệ.
- Amount bằng 0.
- Amount bị thiếu.
- Amount âm.
- Tiền tệ không hỗ trợ.
- Status không phải COMPLETED.
- order_id trùng.
- Bản ghi đầu tiên của order_id không hợp lệ.
- Bản ghi đầu tiên hợp lệ.
- Số dòng CSV chính xác.
- Thứ tự ưu tiên lý do loại.
- Tổng doanh thu theo customer_id.
- Tổng doanh thu toàn bộ.

Phải kiểm tra giá trị 0 không bị loại do sử dụng điều kiện truthiness.

### B. Kiểm thử V1

Bao gồm:

- subtotal = 0.
- subtotal = 1.
- subtotal = 520000.
- subtotal = 520001.
- subtotal = 1080000.
- subtotal ngay dưới ngưỡng miễn phí vận chuyển.
- Trường hợp chạm giới hạn giảm giá.
- Mức giảm tối đa 95000.
- Phí giao hàng không bị giảm giá.
- Miễn phí vận chuyển dựa trên subtotal ban đầu.
- Voucher luôn bằng 0.
- Kiểu dữ liệu không hợp lệ.
- Boolean bị từ chối.
- Số âm bị từ chối.
- Giá trị vượt 1000000000.
- Thiếu trường bắt buộc.
- Nhiều phần tử hợp lệ và không hợp lệ cùng lúc.
- Đọc dữ liệu từ file.
- Đọc dữ liệu từ stdin.

### C. Kiểm thử V2

Bao gồm:

- eligible = 0.
- eligible = 1.
- eligible = 520000.
- eligible = 520001.
- eligible = subtotal.
- eligible = 0 nhưng subtotal đủ điều kiện miễn phí vận chuyển.
- eligible = subtotal - 1.
- eligible > subtotal.
- eligible âm.
- eligible thập phân.
- eligible boolean.
- Thiếu eligible.
- Kiểm tra giới hạn giảm giá theo eligible.
- Miễn phí vận chuyển dựa trên subtotal.
- Tổng thanh toán dựa trên subtotal đầy đủ.

### D. Kiểm thử hồi quy

Tạo nhiều giao dịch hợp lệ, với:

eligible = subtotal

So sánh kết quả V1 và V2.

Các trường tính toán tương ứng phải giống nhau hoàn toàn.

Có thể tạo thêm dữ liệu kiểm thử giả lập bằng random seed cố định.

Không được tạo expected result bằng cách gọi chính hàm production đang kiểm thử.

Kết quả kỳ vọng phải được tính độc lập hoặc xây dựng từ các bộ dữ liệu kiểm thử đã xác định trước.

## 6. ĐỐI SOÁT VÀ XÁC MINH ĐỘ CHÍNH XÁC

Sử dụng các phương pháp kiểm tra độc lập.

### Đối với bài 1

- Đối chiếu toàn bộ bản ghi đầu vào với clean.csv và excluded.csv.
- Đảm bảo mỗi bản ghi nguồn chỉ được phân loại một lần.
- Xác nhận không có order_id trùng trong clean.csv.
- Kiểm tra bản ghi xuất hiện đầu tiên được xử lý đúng.
- Kiểm tra các bản ghi xuất hiện sau bị loại đúng.
- Tính lại tổng doanh thu từ clean.csv.
- Tính lại tổng doanh thu theo khách hàng.
- Đảm bảo hai kết quả khớp summary.json.
- Tính lại độc lập các kết quả quan trọng mà không import hàm production.

### Đối với V1 và V2

- Tính tay các giao dịch đại diện.
- Kiểm tra các ngưỡng và trường hợp biên.
- Đối chiếu output thực tế với expected JSON.
- Kiểm tra lỗi đầu vào không làm dừng batch.
- Kiểm tra JSON đầu ra có thể parse.
- Đảm bảo stdout không chứa debug message.
- Xác minh tương thích hồi quy.

Không được tuyên bố test thành công nếu chưa thực sự chạy.

Không được tạo kết quả chạy giả hoặc bằng chứng thực thi không có thật.

## 7. TÀI LIỆU KỸ THUẬT

Tạo README.md chuyên nghiệp, bằng tiếng Việt rõ ràng, dành cho người đánh giá kỹ thuật.

Nội dung:

1. Giới thiệu dự án.
2. Phân tích yêu cầu.
3. Kiến trúc và cấu trúc thư mục.
4. Cài đặt môi trường Python.
5. Cách chạy bài 1.
6. Cách chạy V1.
7. Cách chạy V2.
8. Cách chạy bộ kiểm thử.
9. Giải thích quy tắc nghiệp vụ.
10. Kiểm tra dữ liệu và xử lý lỗi.
11. Phương pháp kiểm thử hồi quy.
12. Phương pháp đối soát dữ liệu.
13. Các giả định và giới hạn.
14. Kết quả thực thi thực tế.

Các lệnh chạy phải chính xác và được chạy thử từ thư mục gốc.

Tạo DESIGN_NOTES.md giải thích:

- Tại sao sử dụng phép toán số nguyên.
- Tại sao phải kiểm tra kiểu dữ liệu nghiêm ngặt.
- Tại sao phải kiểm tra trùng trước các điều kiện khác.
- Tại sao giao dịch giá trị 0 vẫn được giữ.
- Tại sao V2 phải tách eligible và subtotal.
- Tại sao doanh thu không đồng nghĩa với lợi nhuận.

Tạo AI_USAGE.md:

Trình bày trung thực cách sử dụng AI, bao gồm:

- Phân tích yêu cầu.
- Hỗ trợ đề xuất hoặc sinh code.
- Hỗ trợ xây dựng test.
- Kiểm tra độc lập.
- Phần ứng viên thực sự tự thực hiện và rà soát.

Không được khai báo rằng ứng viên đã tự kiểm tra một hạng mục nếu việc đó chưa thực sự diễn ra.

Tạo RUN_RESULTS.md từ kết quả thực thi thực tế.

## 8. TIÊU CHUẨN CHẤT LƯỢNG CODE

Tuân thủ:

- PEP 8.
- Tên biến rõ nghĩa.
- Type hints khi hữu ích.
- Hàm nhỏ, dễ kiểm thử.
- Kiểm tra đầu vào tường minh.
- Tách biệt nghiệp vụ và I/O.
- Không sử dụng global state không cần thiết.
- Không sử dụng magic numbers không giải thích.
- Tập trung các hằng số nghiệp vụ.
- Xử lý lỗi có ý nghĩa.
- Kết quả xác định.
- Không hardcode tổng doanh thu.
- Không tạo kết quả khách hàng giả.
- Không bỏ qua exception một cách âm thầm.

Code phải đủ dễ hiểu để ứng viên có thể giải thích trong buổi phỏng vấn kỹ thuật.

## 9. KIỂM TRA TRƯỚC KHI NỘP

Thực thi checklist cuối cùng:

[ ] Các file đầu vào gốc không bị sửa đổi.

[ ] clean.csv, excluded.csv, summary.json có đúng schema.

[ ] Mỗi bản ghi nguồn được phân loại chính xác một lần.

[ ] Lý do loại tuân thủ đúng thứ tự ưu tiên.

[ ] Quy đổi USD chính xác.

[ ] Giao dịch bằng 0 được giữ.

[ ] V1 chạy độc lập.

[ ] V2 chạy độc lập.

[ ] Kiểm tra kiểu số nguyên nghiêm ngặt.

[ ] Dữ liệu sai không làm dừng toàn bộ batch.

[ ] Hỗ trợ cả file input và stdin.

[ ] V2 đã được kiểm thử hồi quy với V1.

[ ] Toàn bộ automated tests đã chạy thành công.

[ ] Có kết quả chạy mẫu thực tế.

[ ] README đã được kiểm tra bằng các lệnh thực thi thật.

[ ] Giả định và giới hạn được ghi rõ.

[ ] Việc sử dụng AI được khai báo trung thực.

[ ] ZIP có đầy đủ các sản phẩm cần nộp.

Tạo file cuối cùng:

A06_BUYMED_SUBMISSION.zip

ZIP phải chứa:
- Mã nguồn.
- Bộ kiểm thử.
- clean.csv.
- excluded.csv.
- summary.json.
- Kết quả V1 và V2.
- README.
- Tài liệu thiết kế.
- Báo cáo sử dụng AI.
- Kết quả chạy thực tế.

Không đưa CV, mật khẩu, thông tin đăng nhập hoặc các file cá nhân không liên quan vào ZIP.

## 10. YÊU CẦU THỰC THI

Bắt đầu bằng việc kiểm tra workspace và đọc các file nguồn.

Sau đó tiếp tục thực hiện tất cả các giai đoạn.

Không dừng lại sau khi lập kế hoạch.

Không cần hỏi xác nhận đối với các quyết định triển khai thông thường.

Nếu gặp yêu cầu thực sự chưa rõ, hãy chọn giả định tối thiểu có cơ sở, ghi rõ trong tài liệu và tiếp tục các phần có thể thực hiện.

Ở kết quả cuối cùng, trình bày:

1. Cấu trúc thư mục cuối cùng.
2. Các yêu cầu đã triển khai.
3. Kết quả chạy test thực tế.
4. Kết quả chạy mẫu thực tế.
5. Kết quả đối soát độc lập.
6. Các giới hạn còn tồn tại.
7. Đường dẫn ZIP cuối cùng.

Phải phân biệt rõ kết quả đã xác minh và giả định chưa xác minh.

MỤC TIÊU CUỐI CÙNG:

Không chỉ tạo ra một chương trình chạy được, mà phải tạo ra một sản phẩm kỹ thuật chính xác, có khả năng tái lập, có bằng chứng kiểm thử, có thể bảo vệ về mặt kỹ thuật và đủ chất lượng để ứng viên giải thích độc lập trong buổi phỏng vấn Buymed.
```
