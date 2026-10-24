# Project Context — RV32I / Ghidra Thesis Workspace

Last updated: 2026-10-24

## Project objective

Nghiên cứu khả năng phục hồi đích nhảy gián tiếp nội hàm trên RV32I trong Ghidra, tập trung vào `BRANCHIND`, High P-code và phân tích tập giá trị. Workspace đồng thời chứa artifact thử nghiệm, hạ tầng benchmark, hồ sơ nghiên cứu và công cụ hỗ trợ máy làm việc.

## Current overall state

- Artifact hiện tại là evaluator tập hữu hạn độc lập trên graph def-use High P-code; chưa phải extension Ghidra hoàn chỉnh.
- Benchmark Manager v1.1 đã hợp nhất CLI, Streamlit UI, matrix jobs và wrapper tương thích qua `BenchmarkRunner.run(RunConfig) -> RunResult`.
- Sáu fixture RV32I đã khóa bytes và ground truth; raw export Ghidra 12.0.4/12.1.4 đã khóa hash.
- Testcase `T3_nested` vẫn là khoảng trống được kiểm soát quan trọng: baseline Ghidra phục hồi 2/3 đích, prototype phục hồi 3/3.
- Hỗ trợ compiler backend native/WSL đã có. Một testcase assembly riêng đã chạy thực với GCC/Clang trong WSL qua Ghidra Windows; đây chưa phải corpus C optimizer.
- Chương 1 của báo cáo đã được viết và từng biên dịch thành công. Các chương sau chưa được xem là hoàn thiện cho đề tài hiện tại.
- Validation ngày 2026-10-21 đạt 2/2 project tests, 35/35 benchmark tests và kiểm tra bảo toàn 191 file.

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
| `/` | T-20261024-01 | IN_PROGRESS | [TASK.md](TASK.md) | Khảo sát thực trạng/giá trị gap Ghidra, cập nhật lý thuyết BPA/Block Model và mở rộng phục hồi nhảy gián tiếp RV32I. |

## Directory context map

| Path | Responsibility | Context file | Current durable state |
|---|---|---|---|
| `project/` | Thesis implementation | [project/CONTEXT.md](project/CONTEXT.md) | Evaluator độc lập, thuật toán giữ nguyên qua migration. |
| `benchmark/` | Evaluation infrastructure | [benchmark/CONTEXT.md](benchmark/CONTEXT.md) | Manager v1.1 hoạt động; fixture/reference và source-case flow đã tách rõ. |
| `research/` | Evidence, thesis and validation | [research/CONTEXT.md](research/CONTEXT.md) | Evidence cũ được giữ; Chương 1 và 2 đã hoàn thiện; khung Chương 3–6 đã khóa theo đề cương nghiên cứu. |
| `workspace/` | Maintenance, external and legacy support | [workspace/CONTEXT.md](workspace/CONTEXT.md) | Có migration manifest, preservation checker, packager và legacy audit. |

## Important project entry points

- [AGENTS.md](AGENTS.md): quy tắc làm việc và protocol context.
- [README.md](README.md): quickstart toàn workspace.
- [benchmark/README.md](benchmark/README.md): CLI, GUI, testcase schema, run artifacts và lỗi.
- [project/README.md](project/README.md): phạm vi artifact finite-set.
- [research/README.md](research/README.md): bản đồ bằng chứng và báo cáo.
- [migration-plan.md](migration-plan.md): phân loại và mapping của migration Benchmark Manager v1.1.
- [research/validation/benchmark-manager-v1.1/README.md](research/validation/benchmark-manager-v1.1/README.md): biên bản nghiệm thu chính.
- [CHAT_CONTEXT.md](CHAT_CONTEXT.md): snapshot bàn giao trước hệ thống context; chỉ dùng để truy nguyên, không phải context có thẩm quyền.

## Known project-level blockers / risks

- Chưa có extension/plugin ghi kết quả phục hồi vào Ghidra.
- Chưa có corpus C từ GCC/Clang để đo prevalence, precision/recall và runtime ở quy mô thực tế.
- Chưa chạy toàn bộ adapter/container chính thức của SUNBench25 cho suite RV32I.
- Benchmark reference dùng Ghidra 12.x, trong khi Dockerfile upstream đã kiểm tra dùng Ghidra 11.2; cần tách ảnh hưởng phiên bản.
- Git repository hiện chưa có commit gốc; lịch sử công việc chủ yếu nằm trong validation artifacts và các snapshot.
- Thư mục `docs/` cũ và các shims tương thích ngược ở root đã được dọn dẹp sạch vào ngày 2026-10-22 (bản lưu an toàn tại `archive/`); toàn bộ tài liệu chính thức thuộc sở hữu của `research/docs/`.

## Navigation / handoff

- Highest-priority active task: T-20261024-01 (IN_PROGRESS)
- Authoritative TASK.md: [TASK.md](TASK.md)
- Context scopes to read next: `research/docs/DoAn_Report/CONTEXT.md`, `project/CONTEXT.md`

