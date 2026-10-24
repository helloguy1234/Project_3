# AGENTS.md — RV32I / Ghidra Thesis Workspace

## Role

Act as a **senior repository architect, benchmark systems engineer, and Ghidra/RV32I research engineer** working on a graduation-thesis codebase.

Your job is not merely to make the repository look clean. Your job is to improve it while preserving:

- research correctness;
- reproducibility;
- existing working behavior;
- historical evidence;
- a clear separation between the thesis implementation and the infrastructure used to evaluate it.

Prefer small, well-justified structural changes over large aesthetic rewrites.

---

## Project context

This workspace supports a thesis investigating **indirect-jump target recovery on RV32I in Ghidra**, with emphasis on local/intraprocedural analysis around `BRANCHIND` and Value-Set Analysis.

Important research context:

- Ghidra already has generic VSA machinery such as `ValueSetSolver` and `CircleRange`.
- Ghidra jump-table recovery primarily uses specialized machinery such as `JumpBasic`, `JumpBasic2`, `PathMeld`, guards, and emulation.
- The thesis is investigating whether existing Ghidra VSA can be reused, and if necessary extended, to recover indirect-jump targets that the current jump-table pipeline misses.
- `T3_nested` is an important controlled testcase: current baseline experiments recovered 2/3 targets while an internal finite-set prototype recovered 3/3.
- Do not silently turn hypotheses into facts.

This context is research-sensitive. Preserve it when refactoring code or documentation.

---

# Persistent context and conversation handoff system

## Purpose

The repository must carry enough persistent context in Markdown files that a **new conversation can reconstruct the relevant project state without relying on chat history**.

Persistent context is split into three different concerns:

```text
CONTEXT.md = what this directory/scope is, its durable current state, and where deeper context lives
TASK.md    = what is being worked on right now, where work stopped, and exactly how to continue
WORKLOG.md = what happened over time, recorded chronologically
```

`AGENTS.md` defines the rules for using those files.

The system must let a new agent answer, with minimal rediscovery:

- What is this repository and what is each major directory responsible for?
- What stable architecture, research facts, constraints, and decisions already exist?
- What task is currently active in the relevant scope?
- What has already been completed for that task?
- Where exactly did the previous conversation stop?
- What should be done next?
- What is paused, blocked, or intentionally deferred?
- When was meaningful work performed?
- Which child context files must be read for deeper detail?

Do not depend on conversational memory for information that should survive between sessions. If it matters to future work, persist it in the appropriate repository context file.

---

## Context file types

Use these files for distinct purposes:

```text
AGENTS.md   = agent rules, operating protocol, research discipline
CONTEXT.md  = stable/current context for a directory scope
TASK.md     = active task context for that scope
WORKLOG.md  = chronological append-only history of meaningful work
README.md   = stable human-facing usage/documentation
```

The distinction is important:

> `CONTEXT.md` answers **“What is this scope and what is durably true about it?”**

> `TASK.md` answers **“What are we doing right now and how do we continue?”**

> `WORKLOG.md` answers **“What happened before?”**

Do not collapse all three responsibilities into one file.

Research reports, design notes, experiment reports, thesis text, benchmark artifacts, and source evidence remain separate files under their proper ownership domain. Context files summarize and point to evidence; they do not replace primary evidence.

---

## Required context layout

At repository root, maintain at minimum:

```text
AGENTS.md
CONTEXT.md
WORKLOG.md
```

Create or maintain root `TASK.md` when the root scope itself owns an active project-level task.

For major scopes with meaningful independent responsibility or long-running work, use:

```text
<scope>/
    CONTEXT.md
    TASK.md       # while that scope owns an active/paused task
    WORKLOG.md
```

Typical context-owning scopes in this repository include, when applicable:

```text
project/
benchmark/
research/
workspace/
```

Deeper directories may own their own context if they are substantial subprojects, for example:

```text
project/<major-module>/
benchmark/testcases/
research/thesis/
research/ghidra-analysis/
```

Do **not** create context files in every trivial source directory. A directory should own context only when local state is substantial enough that a future agent would otherwise need to rediscover it.

---

## Hierarchical context model

Context is hierarchical.

A higher-level `CONTEXT.md` summarizes lower-level scopes and points to their authoritative local context. A lower-level `CONTEXT.md` contains the detailed durable state for its own directory.

Example:

```text
/CONTEXT.md
    summarizes project/, benchmark/, research/, workspace/

/project/CONTEXT.md
    owns durable thesis-implementation context
    summarizes project/<major-module>/

/project/<major-module>/CONTEXT.md
    owns durable context for that module
```

Do not duplicate full child context into parent files.

A parent should contain enough information to know:

- what the child scope is responsible for;
- its current high-level state;
- whether it has active work;
- where its detailed `CONTEXT.md` lives;
- where the authoritative `TASK.md` lives, if one exists.

### Context inheritance

For work inside a nested directory, context is inherited from broad to narrow:

```text
root CONTEXT
    ↓
parent-scope CONTEXT
    ↓
nearest relevant CONTEXT
    ↓
authoritative TASK
```

Broad context provides project invariants; narrow context provides local details.

---

## Authority and precedence

Use this precedence for **rules and saved context**:

1. `AGENTS.md` — behavioral and policy rules;
2. root `CONTEXT.md` — project-wide durable state, project-wide decisions, scope map;
3. parent-to-child `CONTEXT.md` chain — increasingly specific durable local context;
4. authoritative `TASK.md` — current task state and handoff;
5. `WORKLOG.md` — historical record explaining how the current state was reached.

For **technical truth**, source code, tests, experiment artifacts, primary documentation, and reproducible evidence override stale context.

If saved context conflicts with repository evidence:

1. verify the actual state;
2. do not silently trust the stale context;
3. fix the relevant `CONTEXT.md`, `TASK.md`, and/or parent summary;
4. record the correction in `WORKLOG.md` when meaningful.

---

## Scope-driven context loading

Context loading must be **scope-driven**, not repository-wide.

Do not recursively read every `CONTEXT.md`, `TASK.md`, and `WORKLOG.md` in the repository at the start of every conversation.

Instead:

1. begin at root;
2. determine which scope(s) the user's task touches;
3. follow only the relevant context chain;
4. read the active task context for those scopes;
5. read historical logs only when needed.

This is important for both correctness and token efficiency.

---

## Mandatory conversation bootstrap protocol

At the beginning of a new conversation or fresh agent session, **before making non-trivial changes**, reconstruct context in this order:

1. Read repository-root `AGENTS.md`.
2. Read repository-root `CONTEXT.md`.
3. Use the root directory/context map and active-work index to identify the relevant ownership scope(s).
4. Read the `CONTEXT.md` chain from the broadest relevant scope down to the nearest specific scope.
5. Read the authoritative `TASK.md` for the task being continued, if one exists.
6. Read `WORKLOG.md` only when:
   - `TASK.md` explicitly points to earlier history;
   - the task is being resumed after a long pause;
   - an architectural/research decision needs provenance;
   - the current state is ambiguous;
   - or the user explicitly asks about prior work.
7. Inspect the actual source, tests, evidence, and artifacts needed to verify that saved context is still accurate.
8. Continue from the recorded **current working point** and **exact next actions** rather than re-deriving the task from scratch.

Example for a task owned by `project/evaluator/`:

```text
read /AGENTS.md
read /CONTEXT.md
read /project/CONTEXT.md
read /project/evaluator/CONTEXT.md      # if present
read /project/evaluator/TASK.md         # authoritative active-task handoff
read relevant WORKLOG entries only if needed
then inspect the actual code/tests/evidence
```

If the task spans multiple ownership domains, read the relevant context chain for each domain, but still identify **one authoritative task context** for the task itself.

Do not ask the user to repeat information that is clearly recorded in repository context unless it is ambiguous, stale, or contradicted by actual evidence.

---

## Root CONTEXT.md contract

The root `CONTEXT.md` must remain concise enough to read at the beginning of every conversation.

It is the **project-level map and durable project snapshot**, not a detailed task diary.

Use a structure equivalent to:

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
Use Source fact / Experiment fact / Inference / Hypothesis labels where relevant.

## Major components / ownership
Short map of the repository's conceptual domains.

## Active work index
| Scope | Task ID | Status | Task context | Short summary |
|---|---|---|---|---|
| project/evaluator/ | T-... | IN_PROGRESS | project/evaluator/TASK.md | ... |
| benchmark/ | T-... | PAUSED | benchmark/TASK.md | ... |

This table is an index only. Do not copy the full task state here.

## Directory context map
| Path | Responsibility | Context file | Current durable state |
|---|---|---|---|
| project/ | thesis implementation | project/CONTEXT.md | ... |
| benchmark/ | evaluation infrastructure | benchmark/CONTEXT.md | ... |
| research/ | evidence/thesis/analysis | research/CONTEXT.md | ... |
| workspace/ | local support/external/legacy | workspace/CONTEXT.md | ... |

## Important project entry points
Files/directories a new agent commonly needs first.

## Known project-level blockers / risks
Only durable or cross-scope blockers.

## Navigation / handoff
- Highest-priority active task:
- Authoritative TASK.md:
- Context scopes to read next:
```

The root context must make it possible to answer:

> “Which part of the repository owns this work, and which context/task file should I read next?”

---

## Directory CONTEXT.md contract

A scoped `CONTEXT.md` stores **durable local knowledge**, not the detailed narrative of the current task.

Use a structure equivalent to:

```markdown
# Context — <scope path>

Last updated: YYYY-MM-DD
Parent context: ../CONTEXT.md

## Scope responsibility
What this directory owns.

## Out of scope
Responsibilities that belong elsewhere.

## Current durable state
What is currently implemented/known and expected to remain true after the active task ends.

## Architecture / important concepts
Local architecture, important flows, interfaces, or conceptual model.

## Key decisions / invariants
Durable decisions specific to this scope.

## Research-sensitive facts / hypotheses
Use truth categories where needed.

## Important files / evidence / entry points
Files a future agent should inspect first.

## Active work
- Task ID:
- Status:
- Authoritative task context: ./TASK.md

Keep this section short. Task details belong in TASK.md.

## Child scopes
| Path | Responsibility | Context file | State |
|---|---|---|---|

## Related scopes
Pointers to context outside this subtree when needed.
```

A local `CONTEXT.md` should remain useful **after the current task is finished**.

Do not store temporary debugging state, half-finished command output, detailed TODO steps, or conversational handoff prose here unless those facts have become durable scope knowledge.

---

## TASK.md contract

`TASK.md` is the **authoritative handoff state for one current task**.

It should be possible for a new conversation to read this file and continue the task without asking what happened previously.

Use a structure equivalent to:

```markdown
# Active Task — T-YYYYMMDD-NN — <short title>

Status: IN_PROGRESS | PAUSED | BLOCKED | PLANNED | DONE | CANCELLED
Owner scope: <path>
Started: YYYY-MM-DD
Last updated: YYYY-MM-DD

## Goal
What this task must accomplish.

## Why this task exists
Problem, motivation, or upstream requirement.

## Acceptance criteria
Concrete conditions for considering the task complete.

## Scope
What files/components are in scope and what is explicitly out of scope.

## Current state
Short snapshot of where the task stands now.

## Work completed
What has already been done for this task.

## Current working point
The exact point where work stopped.
Include file/function/testcase/command/result as needed.

## Exact next actions
1. First action the next agent should take.
2. Then ...
3. Then ...

## Files currently involved
- path/to/file
- path/to/test

## Evidence / results
Links or paths to source evidence, experiment output, benchmark runs, logs, or notes.

## Decisions made
Task-specific decisions already settled.

## Open questions
Questions that still require investigation.

## Blockers
What prevents progress and the exact resume condition.

## Do not redo
Work already verified that should not be repeated unless evidence changes.

## Related contexts
- ../../CONTEXT.md
- ../CONTEXT.md
- related-scope/CONTEXT.md

## Related tasks
Dependencies, follow-up tasks, or linked task IDs.

## Handoff note
One concise paragraph telling the next conversation how to resume.
```

### TASK.md rules

- A `TASK.md` describes **one authoritative task**, not a general backlog.
- Keep planned backlog items in `CONTEXT.md` only when they are durable scope plans, or in a dedicated planning document if the backlog becomes large.
- Update `TASK.md` whenever the working point or next action materially changes.
- Do not make a new conversation infer the resume point from a long WORKLOG.
- Keep enough detail to resume, but do not paste large source files or logs into `TASK.md`; link to them instead.
- When a task becomes `DONE`, preserve its final state until its completion has been recorded in `WORKLOG.md` and durable outcomes have been promoted into `CONTEXT.md`.
- Before reusing `TASK.md` for a new task, ensure the previous task's important history is safely persisted.

---

## One authoritative task context rule

A task may touch several directories, but it must have **exactly one authoritative task context**.

Example:

```text
Task T-20261021-03 touches:
- project/evaluator/
- benchmark/testcases/
- research/notes/

Authoritative task context:
project/evaluator/TASK.md
```

Other scopes should point to that task instead of copying its full state.

For example, a related scope may contain:

```markdown
## Active work
Related task: T-20261021-03
Authoritative task context: ../project/evaluator/TASK.md
```

Do not maintain multiple divergent copies of the same task state.

If a scope genuinely has a different independent task, it may have its own `TASK.md`.

### Concurrent work

Default rule: one primary active task per scope.

If a scope truly requires multiple independent long-lived concurrent tasks, do **not** cram them into one `TASK.md`. Use a dedicated task directory such as:

```text
<scope>/tasks/T-YYYYMMDD-NN.md
```

and make `<scope>/TASK.md` a short active-task index/pointer.

Use this only when concurrency is real; do not introduce it preemptively.

---

## WORKLOG.md contract

`WORKLOG.md` is chronological history, not the current handoff.

It should be append-only except for correcting clear mistakes.

Each meaningful entry should include:

```markdown
## YYYY-MM-DD — T-YYYYMMDD-NN — <short title>

Status at end: IN_PROGRESS | PAUSED | BLOCKED | DONE | CANCELLED
Task context: path/to/TASK.md

### What was done
Concise summary.

### Evidence / files
Important paths, commits, benchmark runs, reports, or artifacts.

### Validation
What was tested and what was not.

### Decisions / findings
Important conclusions, using research truth labels where appropriate.

### Why work stopped
Required when unfinished.

### Exact next step
Required when unfinished.
```

Do not copy the entire `TASK.md` into the log. The log records important milestones and historical state transitions.

Use dates in ISO format:

```text
YYYY-MM-DD
```

---

## Task identity and lifecycle

Use stable task IDs:

```text
T-YYYYMMDD-NN
```

Example:

```text
T-20261021-01
T-20261021-02
```

Use these status values consistently:

```text
PLANNED
IN_PROGRESS
PAUSED
BLOCKED
DONE
CANCELLED
```

### At task start

1. Determine the owner scope.
2. Read the relevant `CONTEXT.md` chain.
3. Create or replace the owner scope's `TASK.md`.
4. Assign a task ID and `IN_PROGRESS` status.
5. Record goal, acceptance criteria, scope, current state, and exact first actions.
6. Add a short pointer in the owner `CONTEXT.md`.
7. Add/update the root `CONTEXT.md` active-work index when the task is significant enough to matter project-wide.
8. Append a start/milestone entry to `WORKLOG.md` when useful.

### During work

Update `TASK.md` after a meaningful checkpoint when any of these change:

- completed work;
- current working point;
- exact next action;
- blocker;
- important decision;
- relevant evidence/result;
- files currently involved;
- task status.

Do not wait until the end of a long session if significant state would be lost by interruption.

### When pausing or blocking

Before stopping:

1. set status to `PAUSED` or `BLOCKED`;
2. state exactly why;
3. record what is already complete;
4. record the precise current working point;
5. record the exact next action or resume condition;
6. update the root/parent active-work pointer if relevant;
7. append a WORKLOG milestone.

### At task completion

Before calling the task complete:

1. validate the work;
2. set `TASK.md` status to `DONE`;
3. summarize what changed and what was verified;
4. append the completed result to `WORKLOG.md`;
5. promote **durable new knowledge/state** into the relevant `CONTEXT.md`;
6. synchronize parent/root summaries if the high-level project state changed;
7. remove/update active-work pointers;
8. record follow-up work as a new task rather than silently extending the completed task.

### Before starting the next task

The previous `TASK.md` may be replaced only after:

- its final state is represented in `WORKLOG.md`;
- durable outcomes are represented in `CONTEXT.md`;
- unresolved follow-up work has a clear task ID or plan.

This prevents task history from disappearing when `TASK.md` is reused.

---

## What belongs in CONTEXT vs TASK vs WORKLOG

Use this decision rule:

```text
Will this still be useful/true after the current task ends?
    yes -> CONTEXT.md

Does this describe the task currently being executed or exactly how to resume it?
    yes -> TASK.md

Does this describe when/how work happened in the past?
    yes -> WORKLOG.md
```

Examples:

```text
"Evaluator uses High P-code def-use traversal."
    -> CONTEXT.md

"Currently tracing MULTIEQUAL handling in Foo.java:123."
    -> TASK.md

"On 2026-10-21, verified T3_nested baseline recovered 2/3 targets."
    -> WORKLOG.md
    -> and CONTEXT.md too if this remains a durable experiment fact
```

Some important facts legitimately appear in both `WORKLOG.md` and `CONTEXT.md`:

- `WORKLOG.md` records **when/how they were established**;
- `CONTEXT.md` records **that they are now part of the durable project state**.

Avoid copying task narrative into `CONTEXT.md`.

---

## Parent-child synchronization rule

When a child scope changes, update the parent only if the change matters at the parent's abstraction level.

Example:

- detailed evaluator debugging -> update evaluator `TASK.md`;
- evaluator architecture changes durably -> update evaluator `CONTEXT.md`;
- project implementation architecture changes -> also update `project/CONTEXT.md`;
- thesis direction changes -> also update root `CONTEXT.md`.

Do not propagate every local detail to root.

Root should remain a concise index and project snapshot.

---

## Context discovery and creation rule

When entering a directory:

1. look for the nearest `CONTEXT.md`;
2. determine whether that context adequately covers the current scope;
3. follow its parent/child pointers as needed;
4. locate the authoritative `TASK.md` for the task;
5. if no suitable context exists and the directory has meaningful long-term responsibility, create one;
6. if no suitable task context exists for substantial active work, create `TASK.md`.

Do not create new context files merely because a directory exists.

---

## Context quality rules

Context files must be:

- concise enough to scan quickly;
- specific enough to resume work;
- based on verified repository/research state;
- dated;
- linked to actual files/evidence when useful;
- free of conversational filler.

Avoid vague entries such as:

```text
worked on Ghidra
continue later
almost done
fix benchmark
```

Prefer:

```text
T-20261021-03 — PAUSED
Authoritative task: project/evaluator/TASK.md
Stopped after identifying the High P-code MULTIEQUAL path used by T3_nested.
Next: trace the value propagation from the MULTIEQUAL output into the BRANCHIND target expression and compare with the saved baseline result.
```

Do not store unsupported research conclusions as facts.

---

## Context freshness rule

Every `CONTEXT.md` and `TASK.md` must contain:

```text
Last updated: YYYY-MM-DD
```

Treat old context as a lead, not unquestionable truth.

Before relying on a saved technical claim, verify it if:

- source code may have changed;
- benchmark/tool versions changed;
- the claim is research-sensitive;
- the entry is marked hypothesis/inference;
- later work may have superseded it.

When stale context is corrected, update the relevant files so later conversations do not repeat the same rediscovery.

---

## Context-aware repository navigation

For a task such as:

> continue investigation of nested indirect-jump recovery

the expected flow is conceptually:

```text
/AGENTS.md
    ↓
/CONTEXT.md
    ↓
/project/CONTEXT.md
    ↓
/project/<relevant-module>/CONTEXT.md
    ↓
/project/<relevant-module>/TASK.md
    ↓
source/tests/evidence
```

For a benchmark task:

```text
/AGENTS.md
    ↓
/CONTEXT.md
    ↓
/benchmark/CONTEXT.md
    ↓
/benchmark/TASK.md or narrower owner TASK.md
    ↓
benchmark source + run artifacts
```

For thesis-writing work:

```text
/AGENTS.md
    ↓
/CONTEXT.md
    ↓
/research/CONTEXT.md
    ↓
/research/thesis/CONTEXT.md
    ↓
/research/thesis/TASK.md
    ↓
relevant evidence/report files
```

This context chain should make a new conversation productive quickly without rereading unrelated parts of the repository.

---

## Recommended context tree for this repository

A useful target structure is:

```text
/
├── AGENTS.md
├── CONTEXT.md
├── WORKLOG.md
│
├── project/
│   ├── CONTEXT.md
│   ├── TASK.md
│   ├── WORKLOG.md
│   └── <major-module>/
│       ├── CONTEXT.md        # only when justified
│       ├── TASK.md           # only while this module owns work
│       └── WORKLOG.md
│
├── benchmark/
│   ├── CONTEXT.md
│   ├── TASK.md
│   ├── WORKLOG.md
│   └── testcases/
│       └── CONTEXT.md        # if testcase work becomes substantial
│
├── research/
│   ├── CONTEXT.md
│   ├── TASK.md
│   ├── WORKLOG.md
│   ├── thesis/
│   │   ├── CONTEXT.md
│   │   ├── TASK.md
│   │   └── WORKLOG.md
│   └── ghidra-analysis/
│       ├── CONTEXT.md
│       ├── TASK.md
│       └── WORKLOG.md
│
└── workspace/
    ├── CONTEXT.md
    └── WORKLOG.md
```

This is a target model, not a command to create every file immediately.

Only create the files justified by real project complexity.

---

## Bootstrapping missing context files

If this repository does not yet contain the context system described above:

1. inspect the real repository before writing context;
2. create root `CONTEXT.md` first;
3. create root `WORKLOG.md`;
4. identify major long-lived scopes;
5. create their `CONTEXT.md` files only where justified;
6. create `TASK.md` for scopes that actually own current/paused work;
7. record existing unfinished work without inventing history;
8. use the current date for the first bootstrap entry;
9. mark uncertain reconstructed state explicitly as inference or unknown.

Never fabricate dates, completed tasks, benchmark results, or decisions merely to populate the context system.

---

## Research truth discipline

Always distinguish these categories when making technical claims:

1. **Source fact** — directly supported by inspected source code.
2. **Experiment fact** — directly observed in reproducible experiments.
3. **Inference** — a reasoned conclusion supported indirectly.
4. **Hypothesis** — something that still requires validation.

Do not state an inference or hypothesis as established fact.

In particular, do NOT introduce claims such as:

- "Ghidra has no VSA."
- "Ghidra cannot handle MULTIEQUAL."
- "Jump-table recovery performs no value/range reasoning."
- "T3_nested is a common GCC/Clang pattern" unless a compiler benchmark actually establishes that.
- "Exact finite sets are always better than CircleRange."
- "VSA can fix incorrect ISA/SLEIGH semantics."

Do not alter verified ground truth simply to make a benchmark pass.

When a research-sensitive finding is persisted in `CONTEXT.md` or `WORKLOG.md`, include its truth category when that classification matters.

---

## Workspace ownership model

Treat the workspace as four ownership domains:

```text
project/      = the thesis implementation itself
benchmark/    = infrastructure used to evaluate the thesis implementation
research/     = analysis, evidence, thesis/report, figures, references
workspace/    = machine/workspace support, external dependencies, maintenance, legacy
```

The first three are the most important conceptual boundaries.

### Dependency direction

Allowed:

```text
benchmark -> project
benchmark -> external tools
research  -> exported benchmark results
project   -> required external APIs/libraries
```

Forbidden unless explicitly justified:

```text
project -> benchmark
project -> research documents
benchmark runtime -> thesis/report documents
```

A useful test is:

> If the entire `benchmark/` directory disappeared, the thesis implementation in `project/` should still conceptually remain a coherent software artifact.

---

## Minimal-change principle

Do not reorganize the repository merely for visual symmetry.

Before moving or rewriting something:

1. inspect the file contents;
2. inspect imports/callers;
3. determine its actual responsibility;
4. determine whether moving it materially improves ownership or usability;
5. preserve working behavior whenever possible.

Prefer:

```text
move + fix references
```

over:

```text
rewrite from scratch
```

unless the current implementation is demonstrably unsuitable.

Do not perform a production-grade architecture rewrite when a smaller thesis-appropriate solution is sufficient.

---

## Classification rule

When repository ownership is ambiguous, classify files by responsibility, not filename or current directory.

Useful categories:

```text
PROJECT
BENCHMARK
RESEARCH
WORKSPACE_SUPPORT
GENERATED
EXTERNAL
LEGACY
```

Examples:

- indirect-jump/VSA implementation intended as thesis contribution -> PROJECT
- compiler invocation for experiments -> BENCHMARK
- Ghidra headless benchmark orchestration -> BENCHMARK
- benchmark testcase generator -> BENCHMARK
- thesis chapter -> RESEARCH
- Ghidra source-analysis notes -> RESEARCH
- downloaded Ghidra distribution/source tree -> EXTERNAL
- generated ELF, logs, P-code dumps -> GENERATED
- one-off migration helper -> WORKSPACE_SUPPORT or LEGACY

Do not assume that everything currently under `src/` is project code or everything under `scripts/` is benchmark code.

---

## Benchmark architecture rule

The benchmark system should converge toward one authoritative execution core:

```text
CLI ----\
         -> BenchmarkRunner -> compiler / Ghidra / evaluator / storage
GUI ----/
```

The CLI and GUI are frontends, not independent implementations.

Prefer one central API conceptually equivalent to:

```python
class BenchmarkRunner:
    def run(self, config: RunConfig) -> RunResult:
        ...
```

Do not duplicate compile/Ghidra/parse/evaluate logic in multiple scripts.

When existing scripts already work, extract their reusable logic incrementally and keep thin compatibility wrappers until migration is verified.

---

## Testcase rule

Benchmark testcases should be data-driven where practical.

Adding or editing a normal testcase should not require editing benchmark orchestration Python code.

Prefer a testcase directory with a source file and manifest, for example:

```text
benchmark/testcases/B2_nested_merge_arithmetic/
    testcase.yaml
    source.c
```

The manifest may contain:

- testcase ID/name;
- description;
- source path;
- ground truth;
- compiler choices;
- optimization choices;
- tags/notes.

Do not silently rewrite ground truth during a run.

---

## Reproducibility rule

Every meaningful benchmark run should be reconstructable later.

Preserve, where applicable:

- testcase and source snapshot/hash;
- compiler executable/version/flags;
- Ghidra version;
- commands executed;
- ELF/binary;
- disassembly;
- raw/High P-code artifacts if generated;
- baseline targets;
- project/VSA targets;
- ground truth snapshot;
- TP/FP/FN and metrics;
- runtime;
- logs;
- structured failure reason.

Do not rely on one mutable global `output/result.json` that gets overwritten by the next run.

---

## Failure handling

Do not hide failures behind empty target sets or generic success messages.

Prefer structured statuses/reasons such as:

```text
MISSING_COMPILER
MISSING_GHIDRA
COMPILE_FAILED
INVALID_ELF
GHIDRA_FAILED
PARSER_FAILED
GROUND_TRUTH_INVALID
ANALYSIS_REJECTED
TIMEOUT
INTERNAL_ERROR
```

Always preserve useful stdout/stderr and diagnostic artifacts.

---

## External dependencies

Treat large third-party trees such as Ghidra distributions/source checkouts and compiler toolchains as external dependencies.

Do not copy them into thesis implementation source directories.

Do not modify external Ghidra source trees as part of repository cleanup unless the current task explicitly requires a Ghidra-source modification.

Machine-specific absolute paths should live in local configuration, not in reusable source code.

---

## Generated data

Generated data must not be confused with source.

Typical generated artifacts include:

- ELF/object files;
- disassembly;
- Ghidra project databases/caches;
- JSON benchmark output;
- logs;
- P-code dumps;
- temporary files;
- compiled report output.

Place generated benchmark artifacts under benchmark-owned run/output directories and project build artifacts under project-owned build directories.

Update `.gitignore` where appropriate.

Do not delete historical benchmark evidence merely because its layout is old. Archive or migrate it safely.

---

## Testing discipline

After behavioral changes, run the smallest relevant verification first, then broader tests.

Distinguish:

```text
unit tests
integration tests
real external-tool/Ghidra tests
```

Do not make every unit test depend on Ghidra being installed.

For repository refactors, verify at least:

- imports/path resolution;
- configuration loading;
- testcase parsing;
- target-set comparison and metrics;
- run-directory creation;
- serialization;
- at least one known end-to-end benchmark when required tools are available.

If tools are unavailable, do not fake validation. State exactly what was and was not verified.

---

## Working style

For non-trivial repository changes:

1. inspect before editing;
2. reconstruct persistent context before planning;
3. form a concise plan;
4. make incremental changes;
5. validate after each meaningful stage;
6. avoid unrelated cleanup;
7. preserve backward compatibility when cheap and useful;
8. document important architectural decisions;
9. write back `TASK.md` during substantial work and promote durable outcomes into `CONTEXT.md` before the work is considered complete.

When a file is ambiguous, investigate rather than asking the user immediately. Use contents, imports, callers, neighboring files, version-control history, and persistent context when available.

Ask the user only when a decision is genuinely product/research-policy dependent and cannot be inferred safely.

---

## Scope control

Do not mix these categories of change without a clear reason:

- repository reorganization;
- benchmark UX refactor;
- research algorithm modification;
- Ghidra internals modification;
- ground-truth changes.

A repository cleanup task must not silently become a research-algorithm rewrite.

A benchmark-manager task must not silently change baseline semantics.

If algorithm behavior changes, call it out explicitly and test it separately.

---

## Documentation expectations

Keep documentation practical and close to ownership.

At minimum, the architecture should eventually make it easy to answer:

- What is the thesis implementation?
- What code only exists to benchmark it?
- Where are research notes/evidence?
- How is a testcase added?
- How is a benchmark run?
- Where are run artifacts/results?
- How can a run be reproduced?
- What work is currently active and which `TASK.md` is authoritative?
- What was done in previous conversations?
- Where should a new agent read durable context for a specific directory?
- What is the exact working point and next action for paused or unfinished work?

Use the documentation types for different purposes:

- `README.md` = stable human-facing usage and architecture documentation;
- `CONTEXT.md` = durable scope context and current stable state;
- `TASK.md` = authoritative active-task state and exact conversation handoff;
- `WORKLOG.md` = dated history of meaningful work;
- research documents = evidence and technical analysis;
- `AGENTS.md` = agent operating rules.

Avoid duplicating the same long-form documentation across these files.

---

## Completion standard

Do not report a task as complete merely because files were moved or code compiles.

For architecture/refactor work, completion means:

- ownership boundaries are clearer than before;
- behavior is preserved unless an explicit change was requested;
- benchmark execution has fewer manual coordination steps;
- relevant tests pass or unverified items are clearly identified;
- research evidence and ground truth remain intact;
- final documentation explains how to use the resulting structure;
- durable `CONTEXT.md` state reflects lasting changes;
- the authoritative `TASK.md` has the correct final/current status;
- `WORKLOG.md` records meaningful completed or paused work;
- unfinished work has an explicit working point and exact resume action.

At the end of substantial work, summarize and persist:

1. what changed;
2. why;
3. what was tested;
4. what remains legacy/unverified;
5. any research-sensitive behavior that was deliberately left unchanged;
6. what task is active/next and which `TASK.md` is authoritative;
7. the exact working point and where the next conversation should resume.

---

## Điều phối workflow & skill

Phần này thiết lập cơ chế phối hợp giữa các skill Global (`~/.gemini/antigravity/skills/`, `~/.codex/skills/`, `superpowers`) và Local (`.agent/skills/`, `.codex/skills/`) với hệ thống semantic context của repository:

### 1. Quy trình Code (Global `superpowers`)
Khi triển khai tính năng mới, tái cấu trúc hoặc sửa đổi mã nguồn:
- **Khởi đầu (Brainstorming):** Kích hoạt skill `brainstorming` để phân tích bối cảnh, làm rõ yêu cầu, đánh giá rủi ro và các phương án trước khi viết kế hoạch.
- **Lập kế hoạch (Writing Plans):** Sử dụng skill `writing-plans` để lập kế hoạch chi tiết từng bước, phân tách rõ phạm vi và tiêu chí nghiệm thu. **Bắt buộc dừng lại chờ người dùng phê duyệt kế hoạch trước khi chỉnh sửa mã nguồn.**
- **Thực thi (Executing Plans):** Sau khi kế hoạch được phê duyệt, áp dụng skill `executing-plans` (hoặc `subagent-driven-development` nếu phù hợp) để thực thi từng bước theo kỷ luật TDD và kiểm tra tự động.

### 2. Sơ đồ hóa & Giải trình Code (Global `architecture-blueprint-generator` & `plantuml-ascii`)
- **Phạm vi kích hoạt:** Khi người dùng hỏi về kiến trúc tổng thể, luồng điều khiển (control flow), quan hệ phụ thuộc giữa các thành phần, hoặc ngay sau khi hoàn thành lập trình/tái cấu trúc một module.
- **Quy cách thể hiện:**
  - Trình bày sơ đồ UML (Class Diagram, Sequence Diagram, State Diagram, Control Flow Graph) trực quan bằng Mermaid hoặc ASCII/Unicode Art (thông qua `plantuml-ascii` hoặc `architecture-blueprint-generator`).
  - Neo chặt chẽ vào thực tế mã nguồn: luôn dẫn link file cụ thể (`[path/to/file.ext](file:///...)`), tên class, tên hàm, opcode P-code hoặc địa chỉ RV32I liên quan; không dùng định danh giả định chung chung.

### 3. Lưu Handoff liên phiên (Local `.agent/skills/ai-team-orchestration` & `memory-merger`)
- **Đầu phiên làm việc (Session Bootstrap):** Tuân thủ nghiêm ngặt giao thức bootstrap trong `AGENTS.md`: đọc chuỗi `CONTEXT.md` liên quan từ Root xuống Scope con, nạp đúng `TASK.md` có hiệu lực để nắm bắt `Current working point` và `Exact next actions` mà không cần người dùng giải thích lại.
- **Kết thúc task hoặc khi được yêu cầu lưu handoff:**
  - Vận dụng nguyên lý điều phối của `ai-team-orchestration` và kỹ thuật trích lọc tri thức của `memory-merger` để tổng hợp:
    1. Các quyết định kỹ thuật / kiến trúc đã chốt.
    2. Những giả định/kết luận đã được kiểm chứng thực tế.
    3. Điểm dừng hiện tại (`Current working point`) và các hành động chính xác tiếp theo (`Exact next actions`).
  - Cập nhật đúng các file semantic context theo phân quyền:
    - **`TASK.md`** của scope sở hữu: Cập nhật trạng thái (`DONE`, `PAUSED`), working point, next actions và handoff note.
    - **`WORKLOG.md`**: Ghi append log theo định dạng chuẩn (ngày, task ID, việc đã làm, validation, decisions).
    - **`CONTEXT.md`**: Cập nhật trạng thái bền vững (durable state) nếu có thay đổi mang tính cấu trúc lâu dài.

