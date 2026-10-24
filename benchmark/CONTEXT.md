# Context — benchmark/

Last updated: 2026-10-21
Parent context: [../CONTEXT.md](../CONTEXT.md)

## Scope responsibility

Sở hữu hạ tầng đánh giá artifact: testcase registry, generator/oracle, compiler và Ghidra adapter, runner dùng chung, CLI/GUI, run storage, reference replay, metrics và tích hợp NEAT/SUNBench25.

## Out of scope

- Thuật toán đóng góp của đồ án thuộc `project/`.
- Thesis, nguồn nghiên cứu và diễn giải kết quả thuộc `research/`.
- Ghidra distribution, migration và legacy product audit thuộc `workspace/` hoặc `.local/`.

## Current durable state

- `BenchmarkRunner.run(RunConfig) -> RunResult` là execution core chung cho CLI, Streamlit, matrix jobs và wrapper tương thích.
- Sáu fixture pin có binary SHA-256, site và ground truth cố định; `T7_unknown` không chấm như tập rỗng.
- Testcase source dùng manifest JSON cục bộ, compiler/optimization allowlist và source snapshot.
- Mỗi run có thư mục riêng trong `benchmark/runs/`, lưu config, command, source/binary, ground truth, raw artifacts, logs và structured status.
- Replay chỉ áp dụng cho fixture/reference đã khóa; source case cần fresh analysis.
- Native và WSL compiler backend được hỗ trợ. Cấu hình repository mặc định vẫn là native; cấu hình máy có thể chọn WSL.
- Streamlit UI là frontend của cùng runner, không có pipeline phân tích riêng.

## Architecture / important concepts

```text
CLI / Streamlit / matrix / compatibility wrapper
                    |
          BenchmarkRunner.run(RunConfig)
                    |
 config -> testcase -> preflight -> snapshot -> build/fixture
        -> Ghidra/replay -> evaluator -> metrics -> storage
```

`core/` sở hữu orchestration và typed models. `harness/` giữ byte oracle độc lập, parser và CFR tooling. `generators/` cùng `rv32i-edgecases/` giữ suite fixture xác định. `reference/` giữ raw export có hash. `testcases/` là registry data-driven cho fixture và source case.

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
- **Experiment fact:** replay đã được kiểm tra cho 12.0.4 và 12.1.4.
- **Experiment fact:** `S3_nested_assembled` đã đi qua WSL GCC 15.2.0 và Clang 21.1.8 đến Ghidra 12.1.4; byte oracle độc lập vượt qua cho hai binary.
- **Inference:** execution core hiện giảm manual coordination và đủ để mở rộng source testcase có kiểm soát.
- **Hypothesis:** cùng hạ tầng này sẽ đo được lợi ích trên corpus C compiler thực tế. Chưa có corpus đó.

## Important files / evidence / entry points

- [README.md](README.md)
- [cli.py](cli.py)
- [core/runner.py](core/runner.py)
- [core/models.py](core/models.py)
- [testcases/](testcases/)
- [rv32i-edgecases/manifest.json](rv32i-edgecases/manifest.json)
- [reference/manifest.json](reference/manifest.json)
- [integrations/neat/README.md](integrations/neat/README.md)
- [../research/validation/benchmark-manager-v1.1/validation.json](../research/validation/benchmark-manager-v1.1/validation.json)
- [../research/validation/wsl-toolchain/validation.json](../research/validation/wsl-toolchain/validation.json)

## Active work

- Task ID: none
- Status: none
- Authoritative task context: none

## Child scopes

| Path | Responsibility | Context file | State |
|---|---|---|---|
| `testcases/` | Data-driven testcase registry | none | Chưa cần context riêng; README benchmark và manifests hiện đủ. |
| `integrations/neat/` | CFR/SUNBench25 adapter documentation | none | Validator đã chạy cho fixture CFR; full upstream container chưa chạy. |

## Related scopes

- [../project/CONTEXT.md](../project/CONTEXT.md): evaluator được benchmark gọi.
- [../research/CONTEXT.md](../research/CONTEXT.md): validation artifacts và diễn giải.
- [../workspace/CONTEXT.md](../workspace/CONTEXT.md): dependency/migration/packaging.

