---
name: session-handoff
description: "Use when wrapping up a session, pausing or finishing a task, before compacting a long conversation, or after commits that change project state so persistent context files stay synchronized."
---

# Session Handoff & Context Write-Back Protocol

Quy trình 4 bước giúp đóng gói và đồng bộ trạng thái bền vững ra đĩa cứng trước khi kết thúc phiên làm việc, tránh thất thoát ngữ cảnh hoặc lệch pha giữa `CONTEXT.md`, `TASK.md`, `WORKLOG.md` và mã nguồn thực tế.

---

## Phase 1: Xác Minh Thực Tế Trên Đĩa & Git (Reality Check First)

Tuyệt đối không viết handoff chỉ dựa vào trí nhớ hội thoại. Chạy kiểm tra thực tế trước:

```powershell
git status -sb
git log --oneline -n 5
git diff --stat
```

Nếu phiên có sửa code, test hoặc cấu hình, chạy lại các bộ kiểm thử liên quan (`project/tests`, `benchmark/tests`, `python -m benchmark.cli doctor`) và chỉ ghi nhận đúng những kết quả đã trực tiếp quan sát.

---

## Phase 2: Phân Tuyến Tri Thức (4-Way Knowledge Split)

Đưa đúng thông tin về đúng tệp theo mẫu chuẩn tại [context-templates.md](../project-context-analysis/references/context-templates.md):

1. **`CONTEXT.md` (Scoped & Root):**
   - Chỉ ghi trạng thái bền vững, kiến trúc, bất biến và đường dẫn bằng chứng còn đúng sau khi task kết thúc.
   - Đồng bộ ngược lên `CONTEXT.md` cha chỉ khi thay đổi ảnh hưởng đến mức trừu tượng của scope cha.
2. **`TASK.md` (Một file có thẩm quyền cho mỗi task, `<= 150` dòng):**
   - Ghi rõ `Status`, `Current working point` (file/hàm/lệnh/kết quả cụ thể), `Exact next actions`, `Do not redo` và `Handoff note`.
   - Nếu `TASK.md` vượt quá 150 dòng, rút gọn diễn biến chi tiết sang `WORKLOG.md` và giữ `TASK.md` súc tích.
3. **`WORKLOG.md` (Append-only):**
   - Nối tiếp mục mới `## YYYY-MM-DD — T-YYYYMMDD-NN — <tiêu đề>` kèm bằng chứng, lệnh validation đã chạy và kết quả thực tế.
   - Không sửa hoặc xóa lịch sử các mốc trước đó.
4. **`DEAD_ENDS.md` (`<= 150` dòng):**
   - Ghi nhận mọi thử nghiệm thất bại, hướng thiết kế bị bác bỏ hoặc bẫy hạ tầng mới phát hiện để các phiên sau không lặp lại.

---

## Phase 3: Kiểm Soát Đồng Bộ Liên Scope (Cross-Scope Sync Guardrails)

Trước khi chạy linter, kiểm tra thủ công các điểm dễ lệch:

- Mọi file `CONTEXT.md`, `TASK.md` và `DEAD_ENDS.md` vừa sửa đều có `Last updated: YYYY-MM-DD`.
- Nếu `TASK.md` đã chuyển sang `DONE` hoặc `CANCELLED`:
  - Cập nhật bảng `## Active work index` trong `CONTEXT.md` gốc khớp đúng `Task ID` và `Status`.
  - Cập nhật `## Active work` trong các `CONTEXT.md` scope liên quan (chuyển về `none` hoặc trỏ sang task mới; không để sót `IN_PROGRESS` hoặc Task ID ảo).
- Giữ nguyên phân loại chân lý nghiên cứu (`Source fact`, `Experiment fact`, `Inference`, `Hypothesis`); không tự ý nâng giả thuyết thành sự thật.

---

## Phase 4: Chạy Linter Tự Động & Xuất Cold-Start Prompt

1. Chạy script kiểm tra tự động (bắt buộc Exit Code `0`):

```powershell
python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py
```

*(Không đọc mã nguồn `check_context_md.py` vào context trừ khi đang debug chính script này.)*

2. Lưu ý: `.codex/skills/` trên repo này là các junction tới `.agents/skills/`, nên sửa `.agents/skills/` sẽ tự đồng bộ sang `.codex/skills/` (không chạy `Remove-Item`/`Copy-Item` đè qua lại).
3. Kết thúc bằng một gợi ý khởi động lại (cold-start prompt) ngắn 3 dòng cho phiên sau, ví dụ:

```text
Đọc AGENTS.md, .agents/memory/CONTEXT.md và .agents/memory/DEAD_ENDS.md, sau đó đọc <scoped CONTEXT.md> và <authoritative TASK.md>.
Chạy git status -sb và các test liên quan để xác minh nền hiện tại.
Tiếp tục từ Exact next actions mục 1 trong <authoritative TASK.md>.
```

Khi commit, phân nhóm gọn gàng theo miền (ví dụ `docs(context): synchronize handoff for T-YYYYMMDD-NN`).
