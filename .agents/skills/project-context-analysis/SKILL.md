---
name: project-context-analysis
description: "Use when starting a new session, resuming a task, checking project/commit/benchmark state, or verifying what is already complete in the RV32I/Ghidra workspace."
---

# Project Context Analysis & Discovery Runbook

Quy trình 4 giai đoạn giúp Agent khôi phục nhanh và chính xác ngữ cảnh dự án mà không phụ thuộc lịch sử chat, tránh đề xuất làm lại các phần đã hoàn thành hoặc vấp phải bẫy đã biết.

---

## Giai đoạn 1: Duyệt Cây Ngữ Cảnh Phân Cấp (Scope-Driven Traversal)

Đọc tuần tự có chọn lọc từ rộng đến hẹp (không đọc tràn lan mọi scope không liên quan):

1. **Đọc `AGENTS.md` (Root):** Quy tắc vận hành, ranh giới các miền (`project/`, `benchmark/`, `docs/`, `research/`, `.agents/`, `scripts/`, `archive/`) và kỷ luật chân lý nghiên cứu (`Source fact`, `Experiment fact`, `Inference`, `Hypothesis`).
2. **Đọc `.agents/memory/CONTEXT.md` & `.agents/memory/DEAD_ENDS.md`:**
   - Xem bảng **Active work index** để xác định Task ID và file `TASK.md` có thẩm quyền.
   - Xem bảng **Directory context map** để định vị phạm vi chịu trách nhiệm.
   - Đọc `.agents/memory/DEAD_ENDS.md` để nắm ngay các hướng bị bác bỏ và bẫy hạ tầng (`DE-01`..`DE-11`).
3. **Đọc Scoped `CONTEXT.md` theo miền nhiệm vụ:**
   - Thuật toán / Ghidra plugin: `.agents/memory/domains/project/CONTEXT.md`
   - Hạ tầng đánh giá / testcase: `.agents/memory/domains/benchmark/CONTEXT.md`
   - Bằng chứng / phản biện: `.agents/memory/domains/research/CONTEXT.md`
   - Báo cáo LaTeX: `.agents/memory/domains/research/reports/CONTEXT.md`
4. **Đọc `TASK.md` có thẩm quyền (nếu có task đang chạy/mới xong):**
   - Kiểm tra `Status`, `Current working point`, `Exact next actions` và `Do not redo`.
   - Chỉ đọc `WORKLOG.md` khi `TASK.md` dẫn chiếu lịch sử cũ, cần truy nguyên quyết định, hoặc phát hiện trạng thái mâu thuẫn.

---

## Giai đoạn 2: Xác Minh Thực Tế Bằng Lệnh Tất Định

Trước khi khẳng định trạng thái code, test hay tài liệu, chạy các lệnh xác minh thực tế:

```powershell
# 1. Trạng thái Git & milestone gần nhất
git status -sb
git log --oneline -n 5

# 2. Kiểm chuẩn ngữ cảnh Markdown (báo cáo lỗi link, kích thước, lệch trạng thái)
python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py

# 3. Bộ kiểm chuẩn tự động (10 project tests + 73 benchmark tests + 12 manifests)
python -m unittest discover -s project/tests -v
python -m unittest discover -s benchmark/tests
python -m benchmark.cli doctor
```

> **Lưu ý hiệu năng context:** Không đọc mã nguồn của `check_context_md.py` vào context trừ khi bạn đang debug chính script linter này. Không dùng `scripts/verify_workspace.py` làm điều kiện pass/fail hiện tại (xem `DE-05` trong `.agents/memory/DEAD_ENDS.md`).

### Kiểm tra tài liệu và bằng chứng đã có sẵn
- **Audit Ghidra Decompiler:** `research/evidence/source-audits/input_2.txt` (433 đoạn C++ decompiler) — không audit lại.
- **Bộ kiểm chuẩn:** 12 ca kiểm chuẩn (`benchmark/testcases/`, gồm 6 pinned fixtures bất biến + 5 extended + `S3_nested_assembled`).
- **Báo cáo LaTeX:** `research/reports/DoAn_Report/DoAn.pdf` (biên dịch qua `latexmk -pdf -interaction=nonstopmode DoAn.tex`).

---

## Giai đoạn 3: Bộ Lọc "Do Not Redo" & Bảo Toàn Ranh Giới

Đối chiếu mọi yêu cầu phát sinh với các bất biến sau trước khi thực thi:

| Yêu cầu có thể phát sinh | Kiểm tra trước khi làm | Quyết định chuẩn |
|---|---|---|
| "Viết testcase C kiểm chứng gap" | `benchmark/testcases/` & `S3_nested_assembled` | Tái sử dụng 12 ca sẵn có; chỉ thêm mới khi thực sự mở rộng corpus |
| "Phân tích lỗi jumptable Ghidra" | `input_2.txt` & `2_Khao_sat.tex` | Đã audit nút thắt `JumpBasic2` tại `numInput() == 2` (`jumptable.cc:1617`) |
| "Thêm VSA mới vào Ghidra" | `AGENTS.md` & `DEAD_ENDS.md` (`DE-02`) | Ghidra đã có `ValueSetSolver`, `CircleRange`; BPA-Lite là fallback pass ($K \le 8$) |
| "Sửa ground truth benchmark" | `AGENTS.md` | Nghiêm cấm sửa ground truth của 6 pinned fixtures để làm test pass |
| "Chuyển plugin sang AutoAnalysisManager" | `DEAD_ENDS.md` (`DE-03`) | Tách thành task nghiên cứu riêng có kiểm thử đa luồng `ProgramDB` |

---

## Giai đoạn 4: Cập Nhật & Bàn Giao Cuối Phiên

Khi kết thúc task, tạm dừng hoặc trước khi nén hội thoại, chuyển sang quy trình ghi trong [session-handoff](../session-handoff/SKILL.md) và dùng cấu trúc chuẩn tại [context-templates.md](./references/context-templates.md).
