# Prompt Engineering & AI Agent Workflow Playbook — Buymed A06

Thư mục này đóng gói **toàn văn nguyên gốc (raw, không chỉnh sửa hay lược bỏ)** 2 bản Master Prompt cùng kiến trúc điều phối **2-Phase Maker–Checker AI Agent Workflow** được thiết kế riêng cho bài thực hành **Applied AI Engineer (Intern) — Đề A06**.

## 1. Tại sao thiết kế theo mô hình 2-Phase Maker–Checker?

Khi sử dụng AI Agent để phát triển phần mềm kỹ thuật, một phiên hội thoại đơn lẻ thường mắc **Confirmation Bias** (tác nhân vừa sinh code vừa viết test dễ bỏ sót các biên dị thường hoặc tự khớp test với giả định sai của chính nó).

Giải pháp kiến trúc được áp dụng ở đây là **tách biệt trách nhiệm thành 2 Agent độc lập với Prompt đối nghịch**:

| Pha | Tập tin Prompt | Vai trò Agent | Nhiệm vụ & Ràng buộc cốt lõi |
| --- | --- | --- | --- |
| **Phase 1 — Build** | [01_master_builder_prompt.md](01_master_builder_prompt.md) | **Multi-Role Builder & Architect** *(Python, Data, Data Quality, Architect, QA)* | Phân tích đề gốc trước khi code, lập *Requirement Traceability Matrix*, tách biệt nghiệp vụ và I/O, bắt buộc số nguyên xác định, cấm đưa AI/ML vào logic tính tiền, xuất code + test + docs + ZIP. |
| **Phase 2 — Audit** | [02_independent_qa_prompt.md](02_independent_qa_prompt.md) | **Independent Adversarial QA & Reviewer** *(Zero-Trust Critic)* | Không tin code/README/test của Phase 1; tự tính đối soát Bài 1 từ raw CSV không import `src/`; tấn công biên phá hoại V1/V2; tìm *weak assertions* / *oracle coupling*; sửa tối thiểu + thêm regression test; xuất `docs/QA_REPORT.md` phân cấp `CRITICAL/HIGH/MEDIUM/LOW/PASS`. |

## 2. Kết quả định lượng chứng minh hiệu quả của Prompt Design

- **Phase 1 (Builder Agent)**: Hoàn thiện toàn bộ kiến trúc `src/`, `tests/`, `outputs/`, `docs/` với **74/74 tests PASS**.
- **Phase 2 (Independent QA Agent)**: Nhờ cơ chế *Zero-Trust & Destructive Probing*, Agent kiểm toán độc lập đã phát hiện thêm:
  - **2 lỗi `MEDIUM`**:
    1. `json.loads` sập toàn bộ batch (`ValueError` vượt giới hạn `4,300` chữ số của Python 3.10+) khi gặp phần tử chứa số nguyên khổng lồ (`src/pricing_core.py`).
    2. `json.dumps` mặc định (`allow_nan=True`) xuất ra token `NaN`/`Infinity` vi phạm chuẩn RFC 8259 khi `id` chứa giá trị phi hữu hạn (`src/pricing_core.py`).
  - **4 điểm yếu `LOW`** trong bộ kiểm thử (import hằng số sản xuất trong test đối soát độc lập, assertion yếu chỉ kiểm tra `.exists()` ở test CLI Bài 1, thiếu test giao thoa biên & cô lập lỗi batch V2, đồng bộ số liệu tài liệu).
- **Sau vòng sửa lỗi tối thiểu & hồi quy**: Đạt **87/87 tests PASS** (cả tại workspace và khi giải nén độc lập từ `A06_BUYMED_SUBMISSION.zip`).

## 3. Các kỹ thuật Prompt Engineering nổi bật trong 2 bản Prompt

1. **Multi-Role Persona Decomposition + Adversarial Separation**: Kết hợp 5 góc nhìn kỹ thuật bổ trợ ở Pha 1, sau đó đối trọng bằng persona kiểm toán thù địch ở Pha 2.
2. **Source-of-Truth Grounding & Zero-Trust Input Policy**: Chỉ định rõ `DE_BAI.md`/`DE_BAI.docx` là nguồn chuẩn, cảnh báo `report.txt` và `starter.py` cố tình sai, cấm chỉnh sửa file đầu vào gốc.
3. **Stage-Gated Execution & Requirement Traceability Matrix (RTM)**: Buộc phân tích cấu trúc dữ liệu, encoding, trường hợp biên và điểm chưa đặc tả trước khi được phép viết dòng code đầu tiên.
4. **Anti-Hallucination & Truthfulness Guardrails**: Cấm tự tạo mã lý do ngoài danh sách chuẩn, cấm tạo expected result từ hàm production, cấm báo test PASS nếu chưa thực thi thật, buộc phân biệt giữa dữ liệu đã xác minh và giả định.
5. **Deterministic Domain Guardrail**: Chỉ rõ ranh giới kỹ thuật — không lạm dụng AI/ML vào phép tính thanh toán đòi hỏi độ chính xác tuyệt đối, dùng phép toán số nguyên thay thế số thực.
6. **Context-Guided Design & Boundary Control**: Prompt 1 đưa trực tiếp bối cảnh định hướng kỹ thuật nhưng tách rõ ranh giới để mã nguồn (`src/`), đầu ra (`outputs/`) và tài liệu sản phẩm không phụ thuộc hay rò rỉ thông tin cá nhân vào logic tính toán.

