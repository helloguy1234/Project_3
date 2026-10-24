# TASK — Reorganize RV32I/Ghidra Thesis Workspace and Build a Unified Benchmark Manager

## 0. Context

This workspace contains the complete thesis environment, including:

1. **The actual thesis project / implementation**
   - Source code that constitutes the artifact being developed.
   - Examples:
     - indirect-jump recovery logic;
     - Ghidra integration/extension;
     - reusable recovery algorithms;
     - implementation that may eventually be evaluated and discussed as the thesis contribution.

2. **Benchmark infrastructure**
   - Test cases;
   - testcase generators;
   - compiler invocation;
   - Ghidra headless invocation;
   - benchmark-specific Ghidra scripts;
   - ground-truth handling;
   - baseline/project result collection;
   - comparison and metrics;
   - run orchestration;
   - CLI and GUI used to operate the benchmark.

3. **Research / documentation**
   - Analysis notes;
   - evidence;
   - source-code investigation;
   - thesis/report material;
   - figures;
   - references;
   - experiment interpretation.

The current workspace already contains many useful and working components.

The purpose of this task is **NOT to redesign the repository for aesthetic purity**.

The purpose is to:

1. create clear ownership boundaries between the three responsibilities above;
2. make benchmark operation significantly easier and less script-driven;
3. preserve working behavior and existing evidence;
4. establish one authoritative benchmark execution pipeline.

---

# 1. Refactoring philosophy — IMPORTANT

This task does **not** require a full repository rewrite.

The target architecture describes ownership boundaries and desired capabilities, not a requirement to rename, move, or rewrite every file.

Apply the **minimum structural change necessary** to achieve:

1. clear `project / benchmark / research` ownership;
2. one central `BenchmarkRunner`;
3. data-driven testcases;
4. simple CLI and GUI operation;
5. reproducible benchmark runs.

Preserve existing internal structures that are already coherent.

Do not move or rewrite code merely for aesthetic consistency.

Prefer:

```text
inspect
→ classify
→ move/adapt
→ wrap if necessary
→ verify
```

over:

```text
rewrite from scratch
```

When this specification gives a detailed suggested directory structure, treat it as a **preferred design**, not a requirement to recreate the repository exactly, unless that structure is necessary to satisfy an acceptance criterion.

Do not introduce unnecessary abstraction layers, frameworks, packaging complexity, or architectural patterns unless they solve a real problem in the current workspace.

---

# 2. Primary objectives

Complete TWO related tasks.

## Objective A — Separate workspace responsibilities

Create clear physical and conceptual boundaries between:

```text
project/
benchmark/
research/
```

Desired meaning:

```text
project/
    = the thesis artifact itself

benchmark/
    = the experimental instrument used to evaluate the artifact

research/
    = human-facing research record, analysis, evidence, thesis material
```

A developer opening `project/` should not encounter benchmark orchestration code.

A researcher opening `research/` should not encounter runtime benchmark implementation mixed into analysis notes.

A benchmark developer opening `benchmark/` should be able to understand and operate the benchmark system without searching arbitrary scripts throughout the workspace.

## Objective B — Replace script-driven benchmark operation

Currently benchmark operation requires too much manual interaction with individual scripts.

Typical problems include:

- changing parameters by editing scripts;
- manually calling several scripts in the correct order;
- manually adding/editing testcases in several places;
- remembering compiler/Ghidra invocation details;
- manually locating outputs;
- manually comparing results;
- unclear failure reasons.

Refactor benchmark operation around one coherent core:

```text
                Benchmark Core
                     |
        +------------+------------+
        |                         |
       CLI                       GUI
        |                         |
        +------------+------------+
                     |
              BenchmarkRunner
```

There MUST be one authoritative execution pipeline.

CLI, GUI, compatibility scripts, tests, and future automation must reuse the same benchmark core.

---

# 3. Safety rule before modifying the repository

Do NOT immediately move directories based only on their names.

First inspect actual:

- file contents;
- imports;
- call sites;
- subprocess calls;
- path assumptions;
- configuration usage;
- generated outputs;
- known working workflows.

At minimum inspect the current equivalents of:

```text
src/
tests/
scripts/
benchmarks/
config/
tools/
integrations/
analysis/
docs/
results/
runs/
output/
```

For relevant files/directories, classify them as:

```text
PROJECT
BENCHMARK
RESEARCH
WORKSPACE_SUPPORT
GENERATED
EXTERNAL
LEGACY
```

Classification is based on responsibility, NOT current location.

Examples:

```text
algorithm implementation used by the thesis artifact
    -> PROJECT

script compiling benchmark fixtures
    -> BENCHMARK

script launching analyzeHeadless for experiments
    -> BENCHMARK

thesis chapter
    -> RESEARCH

analysis/evidence note
    -> RESEARCH

installed Ghidra distribution or source checkout
    -> EXTERNAL

generated ELF/disassembly/log/Ghidra DB
    -> GENERATED

one-off migration helper
    -> WORKSPACE_SUPPORT or LEGACY
```

Before major moves, create:

```text
migration-plan.md
```

with at least:

```text
old path
new path
classification
reason
known callers/importers
migration action
notes / uncertainty
```

Do not delete anything merely because it appears obsolete.

If something is no longer needed but cannot be proven safe to delete, archive it.

---

# 4. Target top-level ownership architecture

Preferred top-level shape:

```text
workspace/
|
+-- project/
|
+-- benchmark/
|
+-- research/
|
+-- workspace/
|   +-- config/
|   +-- maintenance/
|   +-- external/
|   +-- legacy/
|
+-- README.md
+-- AGENTS.md
+-- .gitignore
```

Minor deviations are acceptable if the existing repository has a better reason.

The mandatory part is the ownership boundary:

```text
project/
benchmark/
research/
```

The `workspace/` support directory is optional if the current `.local`, tools, or archive structure already provides a clean equivalent.

Do not move large external installations only to satisfy this diagram.

---

# 5. Definition of the `project/` boundary

`project/` is the actual thesis software artifact.

Possible contents:

```text
project/
├── src/
├── tests/
├── config/
├── tools/
└── build/
```

Exact internal layout should follow the existing code when reasonable.

`project/` MUST NOT contain benchmark-specific:

- testcase generators;
- benchmark manifests;
- compiler matrix runners;
- benchmark result comparison;
- benchmark metrics;
- benchmark run history;
- benchmark GUI;
- benchmark orchestration;
- benchmark-only Ghidra headless scripts.

Critical dependency rule:

```text
benchmark  ---> project      ALLOWED
project    ---> benchmark    FORBIDDEN
```

The thesis implementation must remain conceptually usable if benchmark infrastructure is removed.

If an existing module mixes thesis logic and benchmark orchestration, split the responsibilities carefully.

Do not move an entire mixed module unchanged simply because it currently lives under `src/`.

---

# 6. Definition of the `benchmark/` boundary

Everything whose primary purpose is to experimentally evaluate the project belongs under benchmark ownership.

A reasonable structure is:

```text
benchmark/
|
+-- core/
|   +-- runner.py
|   +-- models.py
|   +-- testcase.py
|   +-- config.py
|   +-- compiler.py
|   +-- ghidra.py
|   +-- ground_truth.py
|   +-- evaluator.py
|   +-- storage.py
|
+-- cli.py
|
+-- ui/
|   +-- app.py
|   +-- pages/
|
+-- testcases/
|
+-- ghidra_scripts/
|
+-- generators/
|
+-- configs/
|
+-- reference/
|
+-- runs/
|
+-- exports/
|
+-- tests/
|
+-- legacy/
|
+-- README.md
```

This is a suggested structure.

If the current repository already has a coherent `harness/`, `generators/`, or similar structure, preserve it where possible and integrate it rather than rewriting it only to match this tree.

The key requirement is that benchmark ownership is obvious and benchmark logic is centralized.

---

# 7. Central benchmark API

Create one authoritative execution API.

Conceptually:

```python
class BenchmarkRunner:
    def run(self, config: RunConfig) -> RunResult:
        ...
```

All benchmark execution MUST eventually pass through this core.

Do not maintain independent execution pipelines for:

```text
legacy scripts
CLI
GUI
tests
matrix runner
```

They should delegate to the same core.

Recommended data models:

```text
TestCase
ToolchainConfig
RunConfig
RunResult
TargetSet
Metrics
RunArtifact
FailureInfo
```

Example:

```python
RunConfig(
    testcase=...,
    compiler=...,
    optimization=...,
    ghidra_version=...,
    analysis_mode=...,
    extra_flags=...,
)
```

Example result:

```python
RunResult(
    ground_truth=...,
    baseline_targets=...,
    project_targets=...,
    metrics=...,
    runtime=...,
    artifacts=...,
    logs=...,
    status=...,
    failure=...,
)
```

Use typed models/dataclasses where reasonable.

Avoid passing unstructured dictionaries through every layer if a stable model clearly improves correctness.

Do not add heavyweight framework dependencies solely to implement these models.

---

# 8. Testcases must become data, not orchestration code

Adding or modifying a testcase should normally NOT require editing benchmark Python logic.

Each testcase should have a self-contained directory or equivalent representation.

Example:

```text
benchmark/testcases/B2_nested_merge_arithmetic/
├── testcase.yaml
└── source.c
```

Example manifest:

```yaml
id: B2
name: nested_merge_arithmetic

description: >
  Nested data convergence followed by arithmetic before BRANCHIND.

source:
  file: source.c

ground_truth:
  type: labels
  labels:
    - target_0
    - target_1
    - target_2

compilers:
  - gcc
  - clang

optimizations:
  - O1
  - O2
  - O3

tags:
  - rv32i
  - branchind
  - nested-merge
```

The schema may be adapted to current benchmark needs.

The important property is:

```text
new testcase
    =
source
+ manifest
+ optional testcase-local assets
```

NOT:

```text
edit runner
edit compiler script
edit comparison script
edit GUI code
```

The GUI should hide YAML details during normal use.

---

# 9. Benchmark pipeline

The core should expose a clear pipeline approximately like:

```text
load testcase
      |
      v
resolve run configuration
      |
      v
validate environment
      |
      v
compile source
      |
      v
validate ELF / architecture
      |
      v
extract required binary/symbol/disassembly information
      |
      v
run Ghidra baseline analysis
      |
      v
run project / VSA analysis
      |
      v
resolve ground truth
      |
      v
compare target sets
      |
      v
calculate metrics
      |
      v
persist complete run
      |
      v
return RunResult
```

Preserve existing known-good scripts by turning them into adapters when appropriate.

Do not rewrite working Ghidra interaction merely for style.

---

# 10. Run directory format

Each execution should produce ONE self-contained run directory.

Example:

```text
benchmark/runs/
└── 2026-10-18_163012_B2_gcc_O2/
    ├── run.yaml
    ├── source/
    ├── binary/
    ├── disassembly/
    ├── ghidra/
    ├── results/
    └── logs/
```

At minimum preserve enough information to reproduce and inspect the run:

```text
run ID
timestamp

testcase ID
testcase manifest snapshot
source snapshot/hash

compiler executable
compiler version
compiler flags
optimization level

Ghidra version
Ghidra executable
Ghidra command / analysis configuration

ELF binary
disassembly

raw P-code if produced
High P-code if produced

baseline targets
project/VSA targets
ground truth snapshot

TP
FP
FN
precision
recall
F1

runtime

status
failure/reject reason

stdout
stderr

result schema version
```

Do not rely on mutable global outputs such as:

```text
output/result.json
output/log.txt
```

that are overwritten by the next run.

Every historical run should remain independently inspectable.

---

# 11. Ground truth integrity

Ground truth is research evidence.

It must never be silently changed to make a benchmark pass.

The Benchmark Manager may support:

```text
create
view
edit
validate
```

ground-truth definitions.

But editing ground truth must be explicit.

A benchmark run itself MUST NOT mutate ground truth.

Each run should preserve a snapshot or hash of the ground truth used.

---

# 12. Metrics

At minimum support target-level metrics:

```text
TP
FP
FN
Precision
Recall
F1
```

Where meaningful also preserve:

```text
runtime
reject/failure reason
target counts
```

Do not classify tool failure as a valid zero-target analysis result.

Example:

```text
GHIDRA_FAILED
```

is not equivalent to:

```text
analysis succeeded and recovered {}
```

---

# 13. Structured failure handling

BenchmarkRunner must provide structured failure information.

At minimum distinguish categories such as:

```text
MISSING_COMPILER
MISSING_GHIDRA
MISSING_TOOL
INVALID_CONFIG
INVALID_TESTCASE
COMPILE_FAILED
INVALID_ELF
GHIDRA_FAILED
PARSER_FAILED
GROUND_TRUTH_INVALID
ANALYSIS_REJECTED
TIMEOUT
INTERNAL_ERROR
```

Use the exact set that best matches the existing system.

Preserve:

```text
failure category
human-readable message
command
stdout
stderr
relevant artifact paths
```

Do not leave the GUI user with only a raw Python stack trace.

Internal exceptions may still be logged for debugging.

---

# 14. CLI

Create one user-facing CLI entry point.

Conceptually support:

```bash
bench doctor
bench list
bench show B2
bench run B2
bench run B2 --compiler gcc --opt O2
bench run-all
bench results
bench ui
```

Exact command names may follow current packaging conventions.

## `bench doctor`

Validate environment:

```text
workspace paths
Python environment
Ghidra
analyzeHeadless
GCC
Clang
objdump
readelf
required benchmark scripts
testcase manifests
write permissions
```

Provide actionable errors.

Do not wait until halfway through a run to discover that Ghidra or a compiler is missing.

## `bench list`

List testcase IDs, names, tags, and relevant metadata.

## `bench show`

Show one testcase configuration and ground-truth summary.

## `bench run`

Create a `RunConfig` and call `BenchmarkRunner`.

It MUST NOT contain a second implementation of the benchmark pipeline.

## `bench ui`

Launch the GUI.

---

# 15. GUI Benchmark Manager

Use Streamlit unless the repository already contains a substantially implemented alternative that is clearly preferable.

The GUI must be a thin frontend over benchmark core.

Desired workflow:

```text
Open Benchmark Manager
        |
        +--> Setup
        |
        +--> Test Cases
        |
        +--> Configure Run
        |
        +--> Run
        |
        +--> Results
```

The normal user should not need to manually edit scripts.

---

# 16. GUI — Setup / Environment

Display at least:

```text
workspace
Ghidra path
available Ghidra versions
GCC path/version
Clang path/version
objdump
readelf
benchmark run directory
```

Functions:

```text
Auto Detect
Validate
Save
```

Do not hardcode current machine-specific `D:\...` paths in source code.

Machine-specific paths belong in local configuration.

Prefer workspace-relative paths where possible.

---

# 17. GUI — Test Case Manager

Support:

```text
list
search/filter
open
create
edit
clone
validate
delete
```

Testcase editor should expose:

```text
ID
name
description
source code
ground truth
compiler selection
optimization levels
tags
notes
```

The user should not normally need to open YAML manually.

Deleting a testcase requires explicit confirmation.

Deleting a testcase MUST NOT delete historical runs associated with it.

---

# 18. GUI — Run configuration

Allow selection of:

```text
testcase
Ghidra version
compiler
optimization
extra compiler flags
analysis mode
optional run notes
```

Support:

```text
single run
```

and, if it can be implemented cleanly without destabilizing the core:

```text
matrix run
```

Example matrix:

```text
B0...B9
×
GCC / Clang
×
O0 / O1 / O2 / O3 / Os
×
Ghidra 12.0.4 / 12.1.4
```

Matrix execution must be represented as multiple ordinary `RunConfig` jobs.

Do not create a separate benchmark implementation for matrix mode.

---

# 19. GUI — Results

For a selected run clearly show:

```text
Ground Truth
Baseline Ghidra targets
Project/VSA targets

TP
FP
FN

Precision
Recall
F1

Runtime
Status
Failure/reject reason
```

Expose related artifacts:

```text
source snapshot
compiler command
binary
disassembly
raw P-code
High P-code
JSON results
Ghidra logs
stdout
stderr
```

Use tables where appropriate.

The UI should make these questions easy to answer:

```text
What did baseline Ghidra recover?
What did the project recover?
What is the verified ground truth?
What was missed?
What false target was added?
Why did the run fail?
```

---

# 20. GUI — Compare runs

Implement this after the basic run workflow is stable.

If reasonably achievable, support comparison across:

```text
testcase
compiler
optimization
Ghidra version
analysis method
```

Useful summary columns:

```text
testcase
compiler
opt
ghidra
GT count
baseline TP/FP/FN
project TP/FP/FN
baseline recall
project recall
runtime
status
```

Support export to:

```text
CSV
JSON
```

CSV is an export format, not canonical storage.

---

# 21. Research directory

Human-facing research content should belong under:

```text
research/
```

Suggested mapping:

```text
analysis/
    -> research/analysis/

analysis/evidence/
    -> research/evidence/

docs/
    -> research/docs/
    or research/thesis/
```

Preserve existing report structures such as:

```text
DoAn_Report/
Chuong/
Hinhve/
template/
```

where useful.

Research documents must not become runtime dependencies of benchmark execution.

Benchmark output may later be referenced by research documentation, but the benchmark must not require thesis documents in order to execute.

---

# 22. External dependencies

Large third-party installations or source trees such as Ghidra are NOT thesis source code.

Treat them as external dependencies.

Examples:

```text
Ghidra distributions
Ghidra source checkout
compiler toolchains
external benchmark/reference repositories
```

Possible ownership:

```text
workspace/external/
.local/
external/
```

Use the least disruptive option.

Do not copy Ghidra source into `project/src/`.

Do not modify external Ghidra source as part of repository cleanup unless required by a separate research task.

---

# 23. Generated artifacts

Generated data must not be mixed with source.

Examples:

```text
ELF files
object files
Ghidra project databases
Ghidra cache
P-code dumps
logs
temporary files
JSON run output
disassembly
compiled report output
__pycache__
```

Benchmark-generated artifacts belong under benchmark ownership, preferably:

```text
benchmark/runs/
```

Project build artifacts belong under:

```text
project/build/
```

or the project's existing clean build directory.

Update `.gitignore` where appropriate.

Do not delete historical experiment evidence merely because it is generated.

First distinguish:

```text
temporary generated artifact
vs
research evidence / reference result
```

---

# 24. Migration guidance for current root directories

Do NOT mechanically apply these mappings.

They are starting hypotheses.

Inspect actual contents first.

## Current `analysis/`

Likely:

```text
research/analysis/
research/evidence/
```

## Current `docs/`

Likely:

```text
research/thesis/
```

or:

```text
research/docs/
```

## Current `benchmarks/`

Likely split/preserved under:

```text
benchmark/testcases/
benchmark/generators/
benchmark/harness/
benchmark/legacy/
```

depending on contents.

If current subdirectories are already coherent, preserve them.

## Current `results/`

Classify individually:

```text
immutable/reference baseline
    -> benchmark/reference/

individual execution result
    -> benchmark/runs/

aggregate report/export
    -> benchmark/exports/
```

## Current `runs/`

Historical benchmark runs belong to benchmark ownership.

Do not delete them.

If their current format is obsolete, preserve them under:

```text
benchmark/runs/legacy/
```

or equivalent.

## Current `output/`

Determine whether the content is:

```text
temporary
historical result
reference result
research evidence
```

Avoid retaining a generic global `output/` for new runs.

## Current `src/`

This requires careful inspection.

For every module ask:

```text
Is this thesis implementation?
Is this benchmark engine?
Is this a helper?
Is it mixed?
```

Move true thesis implementation under:

```text
project/
```

Move benchmark implementation under:

```text
benchmark/
```

If mixed, split responsibilities carefully.

Do NOT assume everything under current `src/` is PROJECT.

## Current `tests/`

Split based on what is tested:

```text
project tests
benchmark tests
```

## Current `scripts/`

Eliminate the idea of a permanent global script dumping ground.

Classify each script.

Examples:

```text
benchmark runner
    -> benchmark/

benchmark converter
    -> benchmark/

project development/build helper
    -> project/tools/ or existing project-owned location

workspace maintenance
    -> workspace/maintenance/

obsolete one-off script
    -> workspace/legacy/
```

## Current `config/`

Split by owner:

```text
project config
benchmark config
workspace/local config
```

## Current `tools/`

Distinguish:

```text
our helper code
external tool installation
Ghidra benchmark script
one-off maintenance utility
```

Do not infer ownership from the directory name alone.

## Current `integrations/`

Inspect actual functionality before deciding ownership.

---

# 25. Dependency constraints

Enforce logical direction:

```text
research
   |
   | consumes exported evidence/results
   v
benchmark ---------> project
   |
   +---------> external tools

project -----------> external APIs/libraries when required
```

Forbidden:

```text
project -> benchmark
project -> research
benchmark runtime -> thesis documents
```

Research may reference benchmark artifacts but must not be imported by executable benchmark code.

---

# 26. Compatibility with existing scripts

Do not throw away working behavior simply to make the architecture cleaner.

For every current working benchmark script:

1. understand what it does;
2. identify reusable logic;
3. move reusable logic into benchmark core when appropriate;
4. convert the old script into a thin wrapper if still useful;
5. mark it as legacy/deprecated when appropriate;
6. remove it only after proving no required workflow depends on it.

Desired transformation:

```text
OLD

script_a.py
    compile
    invoke Ghidra
    parse
    compare

script_b.py
    compile
    invoke Ghidra
    parse
    compare
```

into:

```text
BenchmarkRunner
    compile
    invoke Ghidra
    parse
    compare

script_a.py -> BenchmarkRunner
script_b.py -> BenchmarkRunner
CLI         -> BenchmarkRunner
GUI         -> BenchmarkRunner
```

Do not duplicate logic during migration if it can be shared safely.

---

# 27. Configuration

Use layered configuration:

```text
repository defaults
        ↓
local machine configuration
        ↓
run profile/testcase defaults
        ↓
CLI/GUI overrides
```

Do not require editing Python source to change:

```text
Ghidra path
compiler path
optimization
Ghidra version
flags
timeout
run output directory
```

Do not commit machine-specific private absolute paths as canonical configuration.

Provide an example local config if needed.

---

# 28. Workspace root discovery

Do not hardcode:

```text
D:\...
```

Implement reliable workspace-root discovery.

A marker such as one of these is acceptable:

```text
AGENTS.md
workspace.yaml
.rv32i-workspace
pyproject.toml
```

Prefer the least disruptive option consistent with the repository.

Resolve paths explicitly.

Avoid depending on the process current working directory.

---

# 29. Reproducibility

Every run should preserve enough information to answer:

```text
Exactly what was executed?
With which testcase?
With which source?
With which compiler?
With which flags?
With which Ghidra version?
With which analysis configuration?
Against which ground truth?
What exact commands were executed?
```

At minimum preserve:

```text
timestamp
run ID
testcase
testcase snapshot
source snapshot/hash
compiler executable
compiler version
compiler flags
Ghidra executable
Ghidra version
analysis configuration
commands
ground truth snapshot/hash
result schema version
```

---

# 30. Tests

Add or preserve tests for at least:

```text
testcase manifest parsing
configuration loading
tool discovery / validation
compiler command construction
Ghidra command construction where practical
run directory creation
target-set comparison
TP/FP/FN
precision/recall/F1
failure handling
serialization/deserialization
```

Do not require real Ghidra for every unit test.

Separate:

```text
unit tests
integration tests
real external-tool benchmark tests
```

Real Ghidra tests may be slow and environment-dependent.

Mark them appropriately.

---

# 31. Known research-specific smoke test

The project currently contains known benchmark evidence around indirect-jump recovery.

Where available, use an existing known testcase as an end-to-end smoke test after migration.

Do NOT change expected ground truth to make the new system match.

The validation goal is:

```text
old pipeline result
vs
new pipeline result
```

They should be equivalent unless a behavioral change is explicitly intended and justified.

If they differ:

```text
investigate
```

Do not silently accept the difference.

---

# 32. Documentation

Create/update:

```text
README.md
project/README.md
benchmark/README.md
research/README.md
migration-plan.md
```

Do not create empty documentation merely to satisfy the filename list.

Root README should clearly answer:

```text
What is project/?
What is benchmark/?
What is research/?
Where are external tools?
How do I run the thesis implementation?
How do I run a benchmark?
How do I open Benchmark Manager?
Where are run results stored?
```

Benchmark README should document:

```text
architecture
BenchmarkRunner
testcase format
configuration
CLI
GUI
run directory format
result format
how to add a testcase
how failures are represented
```

---

# 33. Migration procedure

Perform the work incrementally.

## Phase 1 — Inventory

Inspect repository.

Understand current benchmark flow.

Build responsibility map.

Do not start a large move before understanding dependencies.

## Phase 2 — Migration plan

Create:

```text
migration-plan.md
```

Record ambiguous items and intended moves.

## Phase 3 — Establish ownership boundaries

Create or normalize:

```text
project/
benchmark/
research/
```

Move only clearly classified components first.

Fix imports and paths.

Verify basic operation.

## Phase 4 — Preserve existing benchmark behavior

Identify current working benchmark entrypoints.

Make sure there is still a working path before deeper refactoring.

## Phase 5 — Extract Benchmark Core

Refactor duplicated orchestration into:

```text
BenchmarkRunner
```

Do this incrementally.

Do not perform a big-bang rewrite if wrappers/adapters can preserve behavior.

## Phase 6 — Data-driven testcases

Move testcase configuration out of orchestration code.

Preserve source and ground truth exactly unless an explicit migration transformation is required.

## Phase 7 — CLI

Implement CLI over BenchmarkRunner.

## Phase 8 — GUI

Implement Streamlit Benchmark Manager over BenchmarkRunner.

First ensure:

```text
Setup
Testcases
Run
Results
```

work.

Matrix/compare features come after the core workflow is stable.

## Phase 9 — Validation

Run:

```text
unit tests
relevant integration tests
at least one real benchmark smoke test if tools are available
```

Compare migrated behavior with previous behavior.

## Phase 10 — Cleanup

Only after validation:

- mark obsolete scripts legacy/deprecated;
- move uncertain obsolete material to archive;
- remove proven redundant code;
- update docs;
- update `.gitignore`.

Do not destroy historical evidence.

---

# 34. Acceptance criteria

The task is complete only when the applicable criteria below hold.

## A. Clear ownership

Opening:

```text
project/
```

shows the thesis implementation and its direct development files.

Benchmark orchestration is not mixed into it.

Opening:

```text
benchmark/
```

shows the benchmark system and experimental infrastructure.

Opening:

```text
research/
```

shows human-facing analysis/evidence/thesis material, not benchmark runtime implementation.

## B. Dependency direction

There is no intentional dependency:

```text
project -> benchmark
```

## C. Single benchmark execution pipeline

CLI and GUI use the same benchmark core.

There is one authoritative `BenchmarkRunner` or equivalent central runner.

No parallel reimplementation exists in GUI or CLI.

## D. Data-driven testcases

A normal testcase can be added or edited without modifying benchmark orchestration code.

## E. Parameter management

Changing:

```text
compiler
optimization
Ghidra version
flags
testcase
```

does not require editing Python source.

## F. GUI usability

A user can:

```text
select testcase
select compiler
select optimization
select Ghidra version
run benchmark
inspect result
```

without manually coordinating multiple scripts.

## G. Results clarity

The result interface clearly exposes:

```text
ground truth
baseline targets
project/VSA targets
TP
FP
FN
precision
recall
F1
runtime
status
failure reason
logs/artifacts
```

## H. Reproducibility

Every new run has a self-contained run record with sufficient metadata.

## I. Failure integrity

A failed compile/Ghidra invocation/parser failure is not silently treated as a valid empty analysis result.

## J. Historical preservation

Existing reference results, known benchmark evidence, and ground truth are not silently deleted or rewritten.

## K. Existing behavior validation

At least one known working benchmark is compared before/after migration when the required tools are available.

If real external tools are unavailable, all locally testable work must still be validated and the unverified part reported explicitly.

---

# 35. Non-goals

Do NOT use this task as an excuse to:

- redesign the research algorithm;
- introduce a new VSA algorithm;
- modify verified ground truth;
- claim new research results;
- rewrite Ghidra internals;
- change baseline semantics;
- restructure every file merely for aesthetics;
- migrate all external software;
- replace working components solely because a cleaner architecture is imaginable.

This task is primarily about:

```text
ownership
benchmark architecture
usability
reproducibility
maintainability
```

Research algorithm changes must remain a separate task.

---

# 36. Project-specific conceptual boundary

The thesis investigates indirect-jump target recovery on RV32I/Ghidra.

Maintain this conceptual separation:

```text
THESIS ARTIFACT
    project/

EXPERIMENTAL INSTRUMENT
    benchmark/

RESEARCH RECORD
    research/
```

The final thesis should make it obvious which code is the proposed implementation and which code merely evaluates it.

Do not allow benchmark infrastructure to become indistinguishable from the thesis contribution.

---

# 37. Agent execution behavior

Work autonomously.

Do not stop merely because a file is ambiguous.

When ownership is unclear inspect:

```text
contents
imports
call sites
path references
neighboring modules
git history if useful and available
```

Then make the best justified classification.

However:

- do not delete uncertain data;
- do not silently alter ground truth;
- do not modify external Ghidra source during cleanup;
- do not fake successful tests;
- do not report a benchmark as validated if required external tools were unavailable;
- do not rewrite large working subsystems without a concrete need.

Prefer minimal, reversible changes.

Use compatibility wrappers during migration when they reduce risk.

---

# 38. Required completion report

At the end, report:

1. final relevant directory tree;
2. migration summary;
3. files/directories moved;
4. files/modules split by responsibility;
5. final BenchmarkRunner architecture;
6. testcase storage/schema;
7. CLI commands;
8. GUI startup command;
9. validation/tests performed;
10. before/after smoke-test result;
11. remaining legacy wrappers;
12. archived items;
13. anything that could not be verified;
14. any deviations from this specification and why.

Do not merely say "done".

Provide enough detail for another engineer to continue the project safely.
