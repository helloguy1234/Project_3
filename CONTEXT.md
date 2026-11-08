# Project Context — RV32I / Ghidra Thesis Workspace

Last updated: 2026-11-08

## Project objective

Nghiên cứu khả năng phục hồi đích nhảy gián tiếp nội hàm trên RV32I trong Ghidra, tập trung vào `BRANCHIND`, High P-code và phân tích tập giá trị. Workspace đồng thời chứa artifact thử nghiệm, hạ tầng benchmark, hồ sơ nghiên cứu và công cụ hỗ trợ máy làm việc.

## Current overall state

- Đã hiện thực trọn vẹn cả Evaluator Python (`finite_set.py`) lẫn Ghidra Java Extension bản địa (`RV32IBPARecoveryPlugin.java`) can thiệp in-place vào Ghidra qua `SwitchOverride` và `ReferenceManager`.
- Thuật toán BPA-Lite dưới Mô hình bộ nhớ khối (Block Memory Model) đạt 100% Goal Achievement Rate (12/12 ca) và 100% Target Recall (26/26 đích), khử hoàn toàn cảnh báo *"Too many branches"* của decompiler.
- Benchmark Manager v1.1 đã hợp nhất CLI, Streamlit UI, matrix jobs và wrapper tương thích qua `BenchmarkRunner.run(RunConfig) -> RunResult`.
- Hệ thống kiểm chuẩn gồm 12 ca (7 micro-patterns, 3 safety refusals, 2 compiler/FSM drivers) đạt 12/12 valid manifests.
- Báo cáo đồ án tốt nghiệp (`research/docs/DoAn_Report/DoAn.pdf`) đã hoàn thiện toàn diện 100% cả 6 chương (105 trang, 0 lỗi biên dịch `latexmk`).
- Toàn bộ 43/43 tests của hệ thống (8/8 project unit tests và 35/35 benchmark tests) đạt trạng thái xanh tuyệt đối.

## Project-wide decisions and invariants

- Giữ ranh giới sở hữu: `project/` là đóng góp của đồ án; `benchmark/` đánh giá artifact; `research/` giữ bằng chứng và báo cáo; `workspace/` giữ công cụ bảo trì, dependency ngoài và legacy.
- Hướng phụ thuộc cho phép: `benchmark -> project`, `benchmark -> external tools`, `research -> exported benchmark results`, `project -> required external APIs/libraries`.
- `project` không phụ thuộc benchmark hoặc tài liệu nghiên cứu. Benchmark runtime không đọc thesis/report.
- Không thay ground truth, baseline semantics hoặc thuật toán chỉ để làm test vượt qua.
- Mỗi run mới có thư mục riêng dưới `benchmark/runs/` và lưu provenance; không ghi đè kết quả tham chiếu.
- `T7_unknown` là ground truth `UNKNOWN`, không phải tập rỗng để chấm điểm.
- Thay đổi repository, thuật toán, Ghidra internals và ground truth phải được tách thành nhiệm vụ riêng khi có thể.

## Research-sensitive facts / open hypotheses

- **Source fact:** Ghidra có hạ tầng VSA tổng quát như `ValueSetSolver` và `CircleRange`; jump-table recovery dùng các cơ chế chuyên biệt như `JumpBasic`, `JumpBasic2`, `PathMeld`, guard và emulation.
- **Experiment fact:** trên fixture `T3_nested`, Ghidra 12.0.4 và 12.1.4 phục hồi `{0x10080, 0x100a0}` trong khi ground truth và prototype là `{0x10060, 0x10080, 0x100a0}`.
- **Experiment fact:** migration Benchmark Manager giữ nguyên hash binary, baseline target set, project target set, evaluator status và refusal reason trên fresh Ghidra 12.1.4.
- **Experiment fact:** testcase assembly `S3_nested_assembled` đã chạy qua GCC 15.2.0 và Clang 21.1.8 trong WSL rồi được Ghidra 12.1.4 phân tích.
- **Inference:** có một khoảng trống phục hồi cục bộ cụ thể đủ để tiếp tục prototype tích hợp.
- **Hypothesis:** khoảng trống này xuất hiện đủ thường xuyên trong mã GCC/Clang thực tế để tạo giá trị rộng hơn. Chưa có corpus chứng minh.
- **Hypothesis:** tái sử dụng/mở rộng VSA sẵn có của Ghidra là phương án tích hợp tốt hơn một evaluator riêng. Cần prototype trong Ghidra để quyết định.

## Major components / ownership

| Scope | Responsibility | Detailed context |
|---|---|---|
| `project/` | Artifact/evaluator finite-set của đồ án | [project/CONTEXT.md](project/CONTEXT.md) |
| `benchmark/` | Runner, CLI/UI, testcase, compiler/Ghidra adapter, result storage | [benchmark/CONTEXT.md](benchmark/CONTEXT.md) |
| `research/` | Bằng chứng, validation, tài liệu đầu vào và báo cáo LaTeX | [research/CONTEXT.md](research/CONTEXT.md) |
| `workspace/` | Migration, đóng gói, kiểm tra bảo toàn và legacy audit | [workspace/CONTEXT.md](workspace/CONTEXT.md) |

## Active work index

| Scope | Task ID | Status | Task context | Short summary |
|---|---|---|---|---|
| `/` | T-20261024-01 | DONE | [TASK.md](TASK.md) | Khảo sát thực trạng/giá trị gap Ghidra, hoàn thiện lý thuyết BPA/Block Model, plugin Java Ghidra, bộ kiểm chuẩn 12 ca và báo cáo đồ án (105 trang). |

## Directory context map

| Path | Responsibility | Context file | Current durable state |
|---|---|---|---|
| `project/` | Thesis implementation | [project/CONTEXT.md](project/CONTEXT.md) | Evaluator Python và Plugin Java Ghidra (`RV32IBPARecoveryPlugin.java`) đã kiểm chứng in-place. |
| `benchmark/` | Evaluation infrastructure | [benchmark/CONTEXT.md](benchmark/CONTEXT.md) | Manager v1.1 hoạt động; bộ kiểm chuẩn 12 ca đạt 12/12 valid manifests. |
| `research/` | Evidence, thesis and validation | [research/CONTEXT.md](research/CONTEXT.md) | Đồ án tốt nghiệp hoàn chỉnh cả 6 chương (105 trang, `DoAn.pdf`), bảng điểm đối soát 3 chiều đầy đủ. |
| `workspace/` | Maintenance, external and legacy support | [workspace/CONTEXT.md](workspace/CONTEXT.md) | Có migration manifest, preservation checker, packager và legacy audit. |

## Important project entry points

- [AGENTS.md](AGENTS.md): quy tắc làm việc và protocol context.
- [README.md](README.md): quickstart toàn workspace.
- [benchmark/README.md](benchmark/README.md): CLI, GUI, testcase schema, run artifacts và lỗi.
- [project/README.md](project/README.md): phạm vi artifact finite-set và Ghidra plugin.
- [research/README.md](research/README.md): bản đồ bằng chứng và báo cáo.
- [research/docs/DoAn_Report/DoAn.pdf](research/docs/DoAn_Report/DoAn.pdf): bản in PDF hoàn chỉnh 105 trang của đồ án tốt nghiệp.
- [migration-plan.md](migration-plan.md): phân loại và mapping của migration Benchmark Manager v1.1.
- [research/validation/benchmark-manager-v1.1/README.md](research/validation/benchmark-manager-v1.1/README.md): biên bản nghiệm thu chính.

## Known project-level blockers / risks

- Phân tích hiện tại giới hạn ở mức nội thủ tục (intra-procedural); chưa hỗ trợ con trỏ hàm truyền qua tham số ngoài hoặc cấp phát động trên heap.
- Benchmark hiện gồm 12 ca kiểm thử tập trung vào gap kiến trúc; chưa mở rộng sang corpus lớn (CoreMark, FreeRTOS).
- Đã giải quyết hoàn toàn hạn chế trước đó: Plugin ghi kết quả trực tiếp vào Ghidra (`RV32IBPARecoveryPlugin.java`) đã được xây dựng và kiểm chứng thành công.

## Navigation / handoff

- Highest-priority active task: Không còn task dở dang (T-20261024-01 đã DONE).
- Authoritative TASK.md: [TASK.md](TASK.md)
- Context scopes to read next: `research/docs/DoAn_Report/CONTEXT.md`, `project/CONTEXT.md`

