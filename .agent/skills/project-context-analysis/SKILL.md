---
name: project-context-analysis
description: "Quy trình chuẩn tắc điều tra, định vị và tái tạo ngữ cảnh dự án RV32I/Ghidra. Sử dụng khi bắt đầu chat mới, kiểm tra trạng thái nhiệm vụ, xác minh trạng thái commit/benchmark hoặc tránh làm lại việc đã hoàn thành."
---

# Project Context Analysis & Discovery Runbook

Kỹ năng này cung cấp quy trình 4 giai đoạn giúp Agent nhanh chóng thấu hiểu trạng thái dự án, tái tạo chính xác ngữ cảnh mà không phụ thuộc vào lịch sử chat và triệt tiêu nguy cơ đề xuất làm lại những gì đã hoàn thành.

---

## Giai đoạn 1: Duyệt Cây Ngữ Cảnh Phân Cấp (Context Traversal)

Thực hiện đọc tuần tự có chọn lọc từ rộng đến hẹp (tuyệt đối không đọc tràn lan toàn bộ repo):

1. **Đọc `AGENTS.md` (Root):**
   - Xác định vai trò: Kiến trúc sư repository, kỹ sư nghiên cứu RV32I/Ghidra.
   - Nhận diện 4 miền sở hữu: `project/` (đóng góp cốt lõi), `benchmark/` (đánh giá), `research/` (bằng chứng & báo cáo), `workspace/` (bảo trì/legacy).
   - Nắm vững các bất biến nghiên cứu (Source fact vs Experiment fact vs Hypothesis).

2. **Đọc `CONTEXT.md` (Root):**
   - Đọc bảng **Active work index** để tìm Task ID đang chạy và đường dẫn `TASK.md` có thẩm quyền.
   - Đọc bảng **Directory context map** để biết phạm vi chịu trách nhiệm của từng thư mục.

3. **Đọc `TASK.md` Có Thẩm Quyền (Authoritative Task Context):**
   - Xác định `Status`: `IN_PROGRESS`, `PAUSED`, hay `DONE`.
   - Đọc mục **Current working point** (điểm dừng chính xác của phiên trước).
   - Đọc mục **Exact next actions** (hành động kế tiếp cần thực hiện ngay).
   - Đọc mục **Do not redo** (các việc ĐÃ XONG hoặc bị cấm làm lại để tránh lãng phí token và thời gian).

4. **Đọc Scoped `CONTEXT.md` theo Miền Nhiệm Vụ:**
   - Nếu tác vụ liên quan đến báo cáo LaTeX: đọc `research/docs/DoAn_Report/CONTEXT.md`.
   - Nếu tác vụ liên quan đến đánh giá: đọc `benchmark/CONTEXT.md`.
   - Nếu tác vụ liên quan đến thuật toán: đọc `project/CONTEXT.md`.

---

## Giai đoạn 2: Xác Minh Chân Lý Kỹ Thuật Bằng Lệnh Tất Định (Deterministic Verification)

Trước khi khẳng định điều gì có hoặc chưa có trong repo, BẮT BUỘC chạy các lệnh sau:

### 1. Kiểm tra trạng thái Git & Commit:
```powershell
# Kiểm tra working tree có sạch không
git status

# Xem 5 commit gần nhất để biết các milestone đã được lưu
git log --oneline -n 5

# Kiểm tra nội dung commit của một miền cụ thể (ví dụ benchmark, project, docs)
git show --stat <commit_hash>
```

### 2. Kiểm tra bộ kiểm chuẩn tự động (Regression Tests):
```powershell
# Kiểm tra thuật toán evaluator của project (phải đạt 2/2 tests)
python -m unittest discover project/tests

# Kiểm tra toàn bộ hạ tầng benchmark (phải đạt 35/35 tests)
python -m unittest discover benchmark/tests
```

### 3. Kiểm tra tài liệu và bằng chứng đã có sẵn:
- **Audit Ghidra Decompiler:** Đã có tại `research/analysis/evidence/input_2.txt` (433 đoạn mã C++ decompiler). KHÔNG audit lại.
- **Mẫu vi kiểm chuẩn:** Đã có 6 fixture tại `benchmark/testcases/` và mẫu assembly thực `S3_nested_assembled`. KHÔNG tự ý tạo lại nếu chưa có yêu cầu đặc thù.
- **Báo cáo LaTeX:** Biên dịch thử nghiệm qua `latexmk -pdf -interaction=nonstopmode DoAn.tex` trong `research/docs/DoAn_Report/`.

---

## Giai đoạn 3: Bộ Lọc "Do Not Redo" & Bảo Toàn Ranh Giới

Khi nhận yêu cầu từ người dùng, đối chiếu với danh sách sau trước khi bắt tay thực hiện:

| Yêu cầu có thể phát sinh | Kiểm tra trước khi làm | Quyết định chuẩn |
|---|---|---|
| "Hãy viết code C testcase để kiểm chứng gap" | Kiểm tra `benchmark/testcases/` và `S3_nested_assembled` | Đã có sẵn nhị phân ELF và assembly chuẩn, tái sử dụng trực tiếp |
| "Phân tích xem Ghidra jumptable bị lỗi gì" | Kiểm tra `input_2.txt` và Mục 2.3 `2_Khao_sat.tex` | Đã audit chi tiết nút thắt `JumpBasic2` tại `numInput() == 2`, tái sử dụng kết luận |
| "Thêm VSA mới vào Ghidra" | Kiểm tra `AGENTS.md` | Ghidra ĐÃ CÓ VSA (`ValueSetSolver`, `CircleRange`). Vấn đề là jump table pipeline không kích hoạt nó hiệu quả |
| "Thay đổi ground truth của benchmark" | Kiểm tra `AGENTS.md` | BẤT BIẾN NGHIÊM NGẶT: Không bao giờ sửa ground truth của 6 microbenchmark fixtures |

---

## Giai đoạn 4: Giao Thức Cập Nhật & Bàn Giao Ngữ Cảnh

Sau khi hoàn thành một phần việc, áp dụng quy tắc phân tách 3 trách nhiệm:

```text
Chân lý bền vững sau khi task kết thúc?      --> Ghi vào CONTEXT.md
Điểm dừng hiện tại & Việc cần làm kế tiếp?   --> Ghi vào TASK.md
Diễn biến lịch sử mốc thời gian vừa làm?     --> Ghi vào WORKLOG.md (append-only)
```

1. **Cập nhật `TASK.md`:** Cập nhật `Current working point`, đánh dấu `Acceptance criteria`, và cập nhật `Exact next actions`.
2. **Cập nhật `WORKLOG.md`:** Thêm mục mới dạng `## YYYY-MM-DD — T-YYYYMMDD-NN — <tiêu đề>` kèm kết quả validation.
3. **Commit Git:** Phân nhóm commit theo miền (`feat(project)`, `feat(benchmark)`, `docs(research)`, `docs(context)`), làm việc trên working tree sạch sẽ.
