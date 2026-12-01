# Context — benchmark/

Last updated: 2026-12-01
Parent context: [../../CONTEXT.md](../../CONTEXT.md)

## Scope responsibility

Sở hữu hạ tầng đánh giá artifact: testcase registry, generator/oracle, compiler và Ghidra adapter, runner dùng chung, CLI/GUI, run storage, reference replay, metrics và tích hợp NEAT/SUNBench25.

## Out of scope

- Thuật toán đóng góp của đồ án thuộc `project/`.
- Thesis, nguồn nghiên cứu và diễn giải kết quả thuộc `research/`.
- Ghidra distribution, tiện ích bảo trì và legacy product audit thuộc `.local/`, `scripts/` hoặc `archive/legacy-workspace/`.

## Current durable state

- `BenchmarkRunner.run(RunConfig) -> RunResult` là execution core chung cho CLI, Streamlit, matrix jobs và wrapper tương thích.
- Bộ kiểm chuẩn vi mô đạt **12 valid manifests** (`python -m benchmark.cli doctor`) cho các ca kiểm soát; đồng thời đã hoàn tất đường ống khảo sát corpus C thực tế `benchmark/corpus_survey/` cùng `ghidra_scripts/CorpusSurveyScan.java` qua `pilot-b1` (`126` ELF) và `full-v1` (`324` ELF, `9,896` site corpus, `0` rò rỉ newlib):
  - **6 edgecase pinned fixtures** trong `rv32i-edgecases/` (`T0_table`, `T1_phi2`, `T2_phi3`, `T3_nested`, `T4_phi3_affine`, `T7_unknown`) có binary SHA-256, site và ground truth cố định (`T7_unknown` là `UNKNOWN`, không chấm như tập rỗng).
  - **5 extended fixtures** sinh bởi `generators/rv32i_extended.py` (`T5_phi_table`, `T6_dual_table`, `T8_unsafe_mem`, `T9_set_limit`, `C1_nested_switch`) kèm dữ liệu xuất tham chiếu tại `reference/extended-12.1.4/`; riêng `C1_nested_switch` cũng tồn tại dưới dạng `kind: "source"` manifest (`source.s` + `source.c`) trong `testcases/C1_nested_switch/`.
  - **1 assembled source testcase** (`S3_nested_assembled`, `kind: "source"`).
- `core/compiler.py` và `core/testcase.py` đã hỗ trợ cờ ELF `EF_RISCV_RVC = 0x0001` và kiểm tra căn chỉnh động 2-byte/4-byte cho RV32C (`e0a9acf`, `WARN-01`).
- Mỗi run có thư mục riêng trong `benchmark/runs/`, lưu config, command, source/binary, ground truth, raw artifacts, logs và structured status.
- Replay chỉ áp dụng cho fixture/reference đã khóa; source case cần fresh analysis.
- Native và WSL compiler backend được hỗ trợ. Cấu hình repository mặc định vẫn là native; cấu hình máy hiện chọn WSL (`kali-linux` với GCC 15.2.0, Clang 21.1.8).
- Streamlit UI là frontend của cùng runner, không có pipeline phân tích riêng.
- **78/78 benchmark tests** trong `benchmark/tests/` pass hoàn toàn (**35** legacy benchmark tests + **38** tests trong `test_corpus_survey.py` + **5** tests trong `test_ablation_eval.py`).
- Đã hoàn tất đường ống đo bóc tách 2 tầng Hướng A (`benchmark/corpus_survey/ablation_eval.py`, CLI `ablate`) đối chứng `Baseline` vs `Tier 1: --mode=infra-only` vs `Tier 2: --mode=full` kèm hậu kiểm DWARF `.symtab` độc lập và kiểm toán `--audit-clean-tables` tách riêng, xác minh 0 lỗi runner trên `pilot-b1` (`126/126 OK`) và `full-v1` (`324/324 OK`).

## Architecture / important concepts

```text
CLI / Streamlit / matrix / compatibility wrapper
                    |
          BenchmarkRunner.run(RunConfig)
                    |
 config -> testcase -> preflight -> snapshot -> build/fixture
        -> Ghidra/replay -> evaluator -> metrics -> storage
```

`core/` sở hữu orchestration và typed models. `harness/` giữ byte oracle độc lập, parser và CFR tooling. `generators/` cùng `rv32i-edgecases/` giữ suite fixture xác định. `reference/` giữ raw export có hash (gồm `12.0.4`, `12.1.4` và `extended-12.1.4`). `testcases/` là registry data-driven cho 12 testcase.

## Key decisions / invariants

- Không nhân đôi compile/Ghidra/parse/evaluate logic giữa CLI và GUI.
- Adding/editing một source testcase thông thường không yêu cầu sửa orchestration Python.
- Ground truth không được tự cập nhật trong run; sửa ground truth cần hành động riêng có xác nhận.
- `PASS`, `PARTIAL`, `FAIL` và failure category phải phản ánh đúng pipeline/model state.
- `ANALYSIS_REJECTED` giữ status/reason và metrics `null`; không biến thành success với target set rỗng.
- Pinned fixture là read-only trong manager. Testcase source mới dùng ID riêng.
- Không xem symbol/file mapping là bằng chứng reachability độc lập.

## Research-sensitive facts / hypotheses

- **Experiment fact:** fresh Ghidra 12.1.4 trước/sau migration khớp cả sáu binary hash, baseline/project targets, evaluator statuses và refusal reasons.
- **Experiment fact:** Ghidra 12.1.4 baseline trên toàn bộ 12 ca chỉ đạt 25.0% Goal Achievement (3/12) và 26.9% Decompiler Target Recall (7/26), trong khi prototype Python đạt 100% Goal Achievement (12/12) và 100% Target Recall (26/26).
- **Experiment fact:** `S3_nested_assembled` đã đi qua WSL GCC 15.2.0 và Clang 21.1.8 đến Ghidra 12.1.4; byte oracle độc lập vượt qua cho hai binary.
- **Inference:** execution core hiện giảm manual coordination và đủ để mở rộng source testcase có kiểm soát.
- **Experiment fact:** trên `corpus-survey-full-v1` (`9` repo x `12` cấu hình = `324/324` ELF hợp lệ, `mbedtls` chuyển fallback `mongoose`), cấu hình nền `rv32imac_gcc_O2` cho `812` site corpus (`189` nội hàm); trên toàn ma trận có `2,282` site nội hàm (`640` Ghidra chưa sạch, trong đó `204/640 = 31.87%` micro thuộc Lớp `0+1` và `0/640` phục hồi hoàn chỉnh bởi `finite_set.py`).
- **Inference:** `corpus_survey` tách sạch nhiễu `auipc+jr` (`7,396`), `6b_tailcall` (`218`) và `lua_jumptable` `-fPIC`, xác định `168/204` ca lỗi Lớp `0+1` thiếu High P-code là rào cản kỹ thuật chính cho mọi mở rộng chỉ dựa trên `HighFunction`.

## Important files / evidence / entry points

- [README.md](../../../../benchmark/README.md)
- [cli.py](../../../../benchmark/cli.py)
- [core/runner.py](../../../../benchmark/core/runner.py)
- [core/models.py](../../../../benchmark/core/models.py)
- [testcases/](../../../../benchmark/testcases/)
- [generators/rv32i_extended.py](../../../../benchmark/generators/rv32i_extended.py)
- [rv32i-edgecases/manifest.json](../../../../benchmark/rv32i-edgecases/manifest.json)
- [reference/manifest.json](../../../../benchmark/reference/manifest.json)
- [reference/extended-12.1.4/](../../../../benchmark/reference/extended-12.1.4/)
- [integrations/neat/README.md](../../../../benchmark/integrations/neat/README.md)
- [research/archive/validation-snapshots/benchmark-manager-v1.1/validation.json](../../../../research/archive/validation-snapshots/benchmark-manager-v1.1/validation.json)
- [research/evidence/evaluations/wsl-toolchain/validation.json](../../../../research/evidence/evaluations/wsl-toolchain/validation.json)
- [corpus_survey/](../../../../benchmark/corpus_survey/) & [ghidra_scripts/CorpusSurveyScan.java](../../../../benchmark/ghidra_scripts/CorpusSurveyScan.java)
- [research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md](../../../../research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md)
- [research/evidence/evaluations/direction-a-ablation-full-v1/ABLATION_REPORT.md](../../../../research/evidence/evaluations/direction-a-ablation-full-v1/ABLATION_REPORT.md)

## Active work

- Task ID: T-20261128-01
- Status: IN_PROGRESS
- Authoritative task context: [../../TASK.md](../../TASK.md) (**M4 hoàn tất**; đã xuất báo cáo bóc tách 2 tầng `full-v1` sang `research/evidence/evaluations/direction-a-ablation-full-v1/`)

## Child scopes

| Path | Responsibility | Context file | State |
|---|---|---|---|
| `testcases/` | Data-driven testcase registry (12 ca) | none | Đạt 12/12 valid manifests; README benchmark và manifests hiện đủ. |
| `integrations/neat/` | CFR/SUNBench25 adapter documentation | none | Validator đã chạy cho fixture CFR; full upstream container chưa chạy. |

## Related scopes

- [../../DEAD_ENDS.md](../../DEAD_ENDS.md): bẫy WSL Clang `--ld-path` và giới hạn ground truth (`DE-06`).
- [../project/CONTEXT.md](../project/CONTEXT.md): evaluator được benchmark gọi.
- [../research/CONTEXT.md](../research/CONTEXT.md): validation artifacts và diễn giải.
