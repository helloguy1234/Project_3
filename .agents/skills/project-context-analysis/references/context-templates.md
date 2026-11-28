# Context & Handoff Markdown Templates

Tài liệu tham chiếu chuẩn cho hệ thống lưu ngữ cảnh phân cấp trong workspace RV32I / Ghidra.
Các mẫu này được tách khỏi root `AGENTS.md` nhằm giữ `AGENTS.md` gọn nhẹ dưới ngưỡng cắt xén (~24 KB).

---

## 1. Root `CONTEXT.md` Template

```markdown
# Project Context — RV32I / Ghidra Thesis Workspace

Last updated: YYYY-MM-DD

## Project objective
Short description of the thesis/repository goal.

## Current overall state
Concise durable snapshot of the project.

## Project-wide decisions and invariants
Stable decisions that every child scope must respect.

## Research-sensitive facts / open hypotheses
Use **Source fact** / **Experiment fact** / **Inference** / **Hypothesis** labels where relevant.

## Major components / ownership
| Scope | Responsibility | Detailed context |
|---|---|---|

## Active work index
| Scope | Task ID | Status | Task context | Short summary |
|---|---|---|---|---|

This table is an index only. Do not copy full task state here.

## Directory context map
| Path | Responsibility | Context file | Current durable state |
|---|---|---|---|

## Important project entry points
Files/directories a new agent commonly needs first.

## Known project-level blockers / risks
Only durable or cross-scope blockers.

## Navigation / handoff
- Highest-priority active task:
- Authoritative TASK.md:
- Context scopes to read next:
```

---

## 2. Scoped `CONTEXT.md` Template

```markdown
# Context — <scope path>

Last updated: YYYY-MM-DD
Parent context: [../CONTEXT.md](../CONTEXT.md)

## Scope responsibility
What this directory owns.

## Out of scope
Responsibilities that belong elsewhere.

## Current durable state
What is currently implemented/known and expected to remain true after the active task ends.

## Architecture / important concepts
Local architecture, interfaces, or conceptual model.

## Key decisions / invariants
Durable decisions specific to this scope.

## Research-sensitive facts / hypotheses
Use truth categories where needed.

## Important files / evidence / entry points
Files a future agent should inspect first.

## Active work
- Task ID: none
- Status: none
- Authoritative task context: none

## Child scopes
| Path | Responsibility | Context file | State |
|---|---|---|---|

## Related scopes
Pointers to context outside this subtree when needed.
```

---

## 3. `TASK.md` Template (Strict Ceiling: `<= 150` lines)

Giữ `TASK.md` ngắn gọn (`<= 150` dòng) để phiên mới nạp ngay được điểm dừng mà không bị phình context. Mọi diễn biến chi tiết theo từng giai đoạn chuyển sang `WORKLOG.md`.

```markdown
# Active Task — T-YYYYMMDD-NN — <short title>

Status: PLANNED | IN_PROGRESS | PAUSED | BLOCKED | DONE | CANCELLED
Owner scope: <path>
Started: YYYY-MM-DD
Last updated: YYYY-MM-DD

## Goal
What this task must accomplish.

## Why this task exists
Problem, motivation, or upstream requirement.

## Acceptance criteria
- [ ] Concrete verification condition 1
- [ ] Concrete verification condition 2

## Scope
- **In scope:** ...
- **Out of scope:** ...

## Current state
Short snapshot of where the task stands now.

## Current working point
Exact file/function/testcase/command/result where work stopped.

## Exact next actions
1. First action the next agent should take.
2. Then ...

## Files currently involved
- `path/to/file`

## Evidence / results
- `path/to/log-or-report`

## Decisions made
- Task-specific decisions already settled.

## Open questions / Blockers
- None (or exact blocker + resume condition).

## Do not redo
- Already verified work that must not be repeated unless evidence changes.

## Related contexts & tasks
- Related contexts: `CONTEXT.md`, `DEAD_ENDS.md`
- Related tasks: `T-...`

## Handoff note
One concise paragraph telling the next conversation how to resume.
```

---

## 4. `WORKLOG.md` Entry Template (Append-Only)

```markdown
## YYYY-MM-DD — T-YYYYMMDD-NN — <short title>

Status at end: IN_PROGRESS | PAUSED | BLOCKED | DONE | CANCELLED
Task context: [TASK.md](TASK.md)

### What was done
Concise summary.

### Evidence / files
Important paths, commits, benchmark runs, reports, or artifacts.

### Validation
Exact commands run and observed results (or what was intentionally not run).

### Decisions / findings
Important conclusions, using research truth labels where appropriate.

### Why work stopped
Required when unfinished.

### Exact next step
Required when unfinished.
```

---

## 5. `DEAD_ENDS.md` Entry Template (Strict Ceiling: `<= 150` lines)

Chỉ ghi nhận hướng tiếp cận đã bị bác bỏ, bẫy hạ tầng đã xác minh, hoặc bất biến cấm lặp lại sai lầm cũ.

```markdown
# Institutional Traps & Rejected Approaches (`DEAD_ENDS.md`)

Last updated: YYYY-MM-DD

| ID | Scope | Trap / Rejected Approach | Evidence / Root Cause | Correct Path / Rule |
|---|---|---|---|---|
| DE-01 | `...` | ... | ... | ... |
```

---

## 6. Recommended Repository Context Tree

```text
/
├── AGENTS.md                                      # Operating rules & invariants (<= 20 KB)
└── .agents/
    ├── skills/                                    # Shared agent skills
    ├── plugins/                                   # Agent plugins
    └── memory/
        ├── CONTEXT.md                             # Root project snapshot & scope map
        ├── CHAT_CONTEXT.md                        # Historical handoff snapshot
        ├── TASK.md                                # Root active/recent task handoff (<= 150 lines)
        ├── WORKLOG.md                             # Chronological append-only log
        ├── DEAD_ENDS.md                           # Verified traps & rejected approaches (<= 150 lines)
        └── domains/
            ├── project/
            │   ├── CONTEXT.md
            │   └── WORKLOG.md
            ├── benchmark/
            │   ├── CONTEXT.md
            │   └── WORKLOG.md
            └── research/
                ├── CONTEXT.md
                ├── WORKLOG.md
                └── reports/
                    ├── CONTEXT.md
                    └── WORKLOG.md
```

Chỉ tạo thêm `CONTEXT.md` hoặc `TASK.md` con khi một thư mục thực sự có công việc dài hạn độc lập; không tạo tràn lan ở mọi thư mục nhỏ hay bên trong thư mục code.
