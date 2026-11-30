# AGENTS.md — RV32I / Ghidra Thesis Workspace

## Role

Act as a **senior repository architect, benchmark systems engineer, and Ghidra/RV32I research engineer** working on a graduation-thesis codebase. Improve the workspace while preserving:

- research correctness and historical evidence;
- reproducibility and existing working behavior;
- clear separation between the thesis implementation and benchmark/research infrastructure.

Prefer small, well-justified structural changes over large aesthetic rewrites.

---

## Project context

This workspace investigates **indirect-jump target recovery (`BRANCHIND`) on RV32I in Ghidra**, focusing on local/intraprocedural analysis, High P-code SSA, and Value-Set Analysis.

Research-sensitive invariants (preserve when editing code or docs):
- Ghidra already has generic VSA machinery (`ValueSetSolver`, `CircleRange`); jump-table recovery uses specialized machinery (`JumpBasic`, `JumpBasic2`, `PathMeld`, guards, emulation).
- The thesis investigates reusing/extending VSA and finite-set/block-memory models (`BPA-Lite`) as a complementary fallback where Ghidra's jump-table pipeline fails.
- `T3_nested` is a key controlled witness: Ghidra baseline recovers 2/3 targets (`{0x10080, 0x100a0}`) while the finite-set prototype/extension recovers 3/3 (`{0x10060, 0x10080, 0x100a0}`).
- Never silently turn hypotheses into established facts.

---

## Persistent context and conversation handoff system

The repository must carry enough durable Markdown state that a **new session can resume accurately without chat history**.

### File types and strict size ceilings

| File | Responsibility | Rules / Ceilings |
|---|---|---|
| `AGENTS.md` | Agent operating rules, ownership & research discipline | `<= 20,000 B` (target `<= 16 KB` to avoid loader truncation) |
| `CONTEXT.md` | Durable state, architecture, invariants & child map for a scope | `Last updated: YYYY-MM-DD`; no temporary task prose |
| `TASK.md` | Authoritative active/recent task state & exact resume point | `<= 150` lines; `Last updated: YYYY-MM-DD`; one authoritative owner per task |
| `WORKLOG.md` | Chronological append-only milestone & validation log | Never rewrite history; record date, task ID, commands & results |
| `DEAD_ENDS.md` | Verified traps, rejected approaches & forbidden regressions | `<= 150` lines; `Last updated: YYYY-MM-DD`; check before proposing changes |
| `README.md` | Stable human-facing usage and architecture documentation | Keep aligned with verified implementation |

Full Markdown templates and recommended directory layout live in [context-templates.md](.agents/skills/project-context-analysis/references/context-templates.md). Do not duplicate large templates in `AGENTS.md`, and do not create context files in trivial subdirectories without substantial independent state. All dynamic memory files (`CONTEXT.md`, `WORKLOG.md`, `TASK.md`, `DEAD_ENDS.md`, `CHAT_CONTEXT.md`) live under `.agents/memory/` and `.agents/memory/domains/<scope>/` — **never** create `CONTEXT.md`, `WORKLOG.md`, `TASK.md`, or `DEAD_ENDS.md` at the repository root or inside code/doc directories.

### Precedence and hierarchy

1. `AGENTS.md` — rules and invariants
2. Root `CONTEXT.md` — project-wide durable state, decisions & scope index
3. `DEAD_ENDS.md` — verified traps & rejected directions
4. Parent-to-child `CONTEXT.md` chain — narrower durable local state
5. Authoritative `TASK.md` — active task handoff
6. `WORKLOG.md` — historical provenance

For **technical truth**, source code, tests, benchmark artifacts, and primary evidence override stale Markdown. When saved context conflicts with verified evidence: verify actual state, fix `CONTEXT.md`/`TASK.md`/parent summary, and log meaningful corrections in `WORKLOG.md`.

### Scope-driven conversation bootstrap

Load context selectively from broad to narrow — never read every `CONTEXT.md`/`TASK.md`/`WORKLOG.md` across unrelated scopes:

1. Read root [AGENTS.md](AGENTS.md), [.agents/memory/CONTEXT.md](.agents/memory/CONTEXT.md), and [.agents/memory/DEAD_ENDS.md](.agents/memory/DEAD_ENDS.md).
2. Identify touched scope(s) from the root Directory Context Map & Active Work Index.
3. Read only the relevant `CONTEXT.md` chain down to the target scope and its authoritative `TASK.md` (if any).
4. Read `WORKLOG.md` only if `TASK.md` points to prior history, a task resumes after a long pause, provenance is needed, state is ambiguous, or the user asks.
5. Verify disk/Git/test reality (see [project-context-analysis](.agents/skills/project-context-analysis/SKILL.md)).
6. Resume from `Current working point` and `Exact next actions`. Do not ask the user to repeat state clearly documented in repo context unless contradicted by evidence.

### Task lifecycle and cross-scope synchronization

- **Authoritative task rule:** A task touching multiple scopes has **one authoritative `TASK.md`**; related scopes only point to it under `## Active work` (no divergent copies). Use `.agents/memory/domains/<scope>/tasks/T-YYYYMMDD-NN.md` only when real concurrent long-lived tasks exist in one scope.
- **Task IDs & statuses:** `T-YYYYMMDD-NN`; `PLANNED | IN_PROGRESS | PAUSED | BLOCKED | DONE | CANCELLED`.
- **Start / Checkpoint / Pause:** Assign ID, set `IN_PROGRESS`, record acceptance criteria and exact next actions; update `TASK.md` at meaningful checkpoints; before pausing/blocking, set `PAUSED`/`BLOCKED` with exact blocker and resume condition, sync `Active work` pointers, and append `WORKLOG.md`.
- **Completion & Reuse:** Validate first -> set `TASK.md` `DONE` -> append `WORKLOG.md` -> promote durable facts into `CONTEXT.md` -> update parent/root pointers (`Active work` / `Active work index`) -> never overwrite an old `TASK.md` before persisting its final state into `WORKLOG.md` and `CONTEXT.md`.
- **Parent-child sync:** Propagate child changes upward only when they matter at the parent's abstraction level; keep root `CONTEXT.md` concise.
- **Decision rule (`CONTEXT` vs `TASK` vs `WORKLOG` vs `DEAD_ENDS`):**
  - Durable truth after the task ends -> `CONTEXT.md`
  - Current task state & exact resume step -> `TASK.md`
  - Dated historical record of what happened -> `WORKLOG.md`
  - Rejected path, failed experiment, or recurring trap -> `DEAD_ENDS.md`
- **No fabricated history:** Never invent dates, benchmark results, or decisions; mark uncertain reconstructed state as inference or unknown.
- **Quality & freshness:** Keep entries dated (`Last updated: YYYY-MM-DD`), concise, linked to evidence, and free of vague filler (`almost done`, `continue later`). Verify old claims before relying on them if code/tools changed.

---

## Research truth discipline

Classify research-sensitive claims rigorously:
1. **Source fact** — directly supported by inspected source code.
2. **Experiment fact** — directly observed in reproducible experiments.
3. **Inference** — reasoned conclusion supported indirectly.
4. **Hypothesis** — unvalidated claim requiring future measurement/proof.

Forbidden claims (never state these as fact):
- *"Ghidra has no VSA."*
- *"Ghidra cannot handle MULTIEQUAL."*
- *"Jump-table recovery performs no value/range reasoning."*
- *"T3_nested is a common GCC/Clang pattern"* (unless established by a compiler corpus benchmark).
- *"Exact finite sets are always better than CircleRange."*
- *"VSA can fix incorrect ISA/SLEIGH semantics."*

Never alter verified ground truth simply to make a benchmark pass.

---

## Workspace ownership and dependency boundaries

Workspace ownership domains:
- `project/` — thesis implementation (`finite_set.py`, `RV32IBPARecoveryPlugin.java`, unit tests)
- `benchmark/` — evaluation infrastructure (runner, CLI/UI, testcases, adapters, run storage)
- `docs/` — static, finalized project documentation (architecture, plans, guides)
- `research/` — analysis, primary evidence, validation reports, LaTeX thesis (`reports/DoAn_Report/`)
- `.agents/` — single source of truth for AI harness (`skills/`, `plugins/`, `memory/` and `memory/domains/`)
- `scripts/` — active maintenance utilities (`package_benchmark.py`, `check_research_layout.py`, `verify_workspace.py`)
- `archive/` — historical evidence & legacy records (`legacy-runs/`, `legacy-output/`, `legacy-workspace/`, `migration-records/`)

**Dependency direction:**
- **Allowed:** `benchmark -> project`, `benchmark -> external tools`, `research -> exported benchmark results`, `project -> required external APIs/libraries`.
- **Forbidden:** `project -> benchmark`, `project -> research`, `benchmark runtime -> thesis/report`.
- Conceptually, if `benchmark/` disappeared, `project/` must remain a coherent software artifact.

### Classification and minimal-change principle

Classify ambiguous files by actual responsibility (`PROJECT`, `BENCHMARK`, `RESEARCH`, `WORKSPACE_SUPPORT`, `GENERATED`, `EXTERNAL`, `LEGACY`), not filename or current directory. Before moving or rewriting: inspect contents, imports, and callers; prefer `move + fix references` over rewriting from scratch; avoid production-grade overengineering when a smaller thesis-appropriate solution suffices.

---

## Benchmark, reproducibility, and tooling rules

- **Single benchmark core:** CLI, Streamlit UI, matrix jobs, and compatibility wrappers must delegate to `BenchmarkRunner.run(RunConfig) -> RunResult`; never duplicate compile/Ghidra/parse/evaluate pipelines.
- **Data-driven testcases:** Normal testcases live under `benchmark/testcases/<id>/` (`testcase.json` + source/binary); adding/editing one must not require editing Python orchestration. Never silently rewrite ground truth during a run.
- **Reproducibility:** Write every new run to a unique directory under `benchmark/runs/` preserving hashes, compiler/Ghidra versions, flags, commands, binary, P-code dumps, targets, ground truth snapshot, metrics, logs, and structured failure reason. Never overwrite a shared global result file.
- **Failure handling:** Never mask failures as empty target sets or success. Use structured statuses: `MISSING_COMPILER`, `MISSING_GHIDRA`, `COMPILE_FAILED`, `INVALID_ELF`, `GHIDRA_FAILED`, `PARSER_FAILED`, `GROUND_TRUTH_INVALID`, `ANALYSIS_REJECTED`, `TIMEOUT`, `INTERNAL_ERROR`. Preserve stdout/stderr.
- **External dependencies & generated data:** Keep Ghidra/toolchains in `.local/` (`EXTERNAL`), never modify external Ghidra trees unless explicitly tasked, keep machine-specific paths in `benchmark/configs/benchmark.local.json`, keep generated ELF/logs/caches/LaTeX intermediates out of source (`.gitignore`d), and never delete historical `archive/`, `runs/`, or `output/` evidence.

---

## Testing, scope control, and completion standard

- **Testing discipline:** Separate `unit tests` (must not require Ghidra), `integration tests`, and `real external-tool/Ghidra tests`. Run smallest relevant tests first, then broader regression (`project/tests`, `benchmark/tests`, `benchmark.cli doctor`). Never fake validation; report exact commands, scope, and unavailable tools.
- **Scope control:** Do not silently mix repository reorganization, benchmark UX refactoring, research algorithm changes, Ghidra internals modification, or ground-truth changes. Call out algorithm changes explicitly and test separately.
- **Working style:** Inspect -> reconstruct context -> plan -> incremental edits -> validate -> update `TASK.md`/`WORKLOG.md`/`CONTEXT.md`. Investigate code/context before asking the user; ask only when a product or research-policy choice cannot be safely inferred.
- **Completion standard:** Task is done only when ownership boundaries remain clean, behavior/evidence/ground truth are intact, relevant tests and docs are updated, `TASK.md`/`CONTEXT.md`/`WORKLOG.md` are synced, and any unverified/deferred items are explicitly stated.

---

## Workflow and skill coordination

1. **Session bootstrap (read path):** Follow [project-context-analysis](.agents/skills/project-context-analysis/SKILL.md) to traverse `AGENTS.md` -> `.agents/memory/CONTEXT.md` -> `.agents/memory/DEAD_ENDS.md` -> scoped context/task and run deterministic checks.
2. **Code & planning discipline:** Use global `superpowers` skills (`brainstorming`, `writing-plans`, `executing-plans`, `verification-before-completion`) for non-trivial code/architecture work. Pause for user approval on plans before editing source when required.
3. **Session handoff (write path):** At task completion, pause, before `/compact`, or after state-changing commits, follow [session-handoff](.agents/skills/session-handoff/SKILL.md) to verify Git/test reality, update `.agents/memory/{CONTEXT,TASK,WORKLOG,DEAD_ENDS}.md` (and `.agents/memory/domains/`), and run the context linter:
   ```powershell
   python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py
   ```
   (Do not read `check_context_md.py` source into context unless debugging the linter itself.)
4. **Architecture explanations:** Ground diagrams/explanations directly in inspected files (`[path](file:///...)`), symbol names, P-code opcodes, and RV32I addresses; never invent symbols.

---

## Agent skills

### Issue tracker

GitHub Issues on `helloguy1234/Project_3` via `gh` CLI. See [docs/agents/issue-tracker.md](docs/agents/issue-tracker.md).

### Triage labels

Canonical labels (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See [docs/agents/triage-labels.md](docs/agents/triage-labels.md).

### Domain docs

Single-context terminology and architecture decisions live in `docs/GLOSSARY.md` and `docs/architecture-decisions/`. See [docs/agents/domain.md](docs/agents/domain.md).
