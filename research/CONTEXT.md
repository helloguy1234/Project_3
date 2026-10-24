# Context — research/

Last updated: 2026-10-21
Parent context: [../CONTEXT.md](../CONTEXT.md)

## Scope responsibility

Sở hữu hồ sơ nghiên cứu dành cho con người: bằng chứng đã kiểm tra, validation records, tài liệu đầu vào, template và project báo cáo LaTeX.

## Out of scope

- Không phải dependency runtime của `project/` hoặc `benchmark/`.
- Không sở hữu runner, fixture đang dùng hoặc evaluator source.
- Không dùng báo cáo cũ làm ground truth thay cho manifest/oracle có phiên bản.

## Current durable state

- `analysis/evidence/` giữ source notes, experiment evidence và input manifests từ giai đoạn khảo sát.
- `validation/` giữ nghiệm thu migration, fresh/replay comparison, WSL toolchain smoke và NEAT CFR validation.
- `docs/inputs/` giữ tài liệu đầu vào; `docs/template/` giữ template LaTeX; `docs/DoAn_Report/` là report project hiện hành.
- Chương 1 đã được viết cho đề tài và từng biên dịch thành công. Các chương sau chưa được coi là hoàn thiện cho nội dung đề tài.
- Một số `docs/` cũ còn ở root do Windows lock trong migration; bản research-owned đầy đủ đã được kiểm tra hash dưới `research/docs/`.

## Architecture / important concepts

Evidence gốc và validation artifact là nguồn truy nguyên. `CONTEXT.md` chỉ tóm tắt mức khẳng định và chỉ đến evidence; nó không thay thế JSON, log, source note hoặc report.

Khi viết báo cáo, phân biệt `Source fact`, `Experiment fact`, `Inference` và `Hypothesis`. Số liệu mới chỉ được đưa vào thesis sau khi có run mode, tool version/revision, hash, log và điều kiện đo rõ ràng.

## Key decisions / invariants

- Không nâng giả thuyết thành kết luận để làm văn bản mạnh hơn.
- Không tuyên bố `T3_nested` phổ biến trong GCC/Clang khi chưa có compiler corpus.
- Không tuyên bố finite set luôn tốt hơn `CircleRange` hoặc Ghidra không có VSA.
- Template gốc được giữ riêng với report project.
- Quy trình viết LaTeX đã thống nhất trong cuộc trao đổi: Gemini phụ trách bản thảo văn chương/chỉnh sửa project; Codex chỉ đạo, kiểm tra khẳng định, nguồn, số liệu và biên dịch. Nếu công cụ hoặc yêu cầu thay đổi, phải ghi rõ trong task tương ứng.

## Research-sensitive facts / hypotheses

- **Source fact:** Ghidra có VSA tổng quát và pipeline jump-table chuyên biệt; đề tài khảo sát khả năng tái sử dụng/mở rộng chúng.
- **Experiment fact:** `T3_nested` có baseline 2/3 và prototype 3/3 trên hai version reference đã lưu.
- **Experiment fact:** năm CFR fixture có ground truth hữu hạn đã vượt validator upstream; validator không tự chứng minh ground truth.
- **Inference:** đề tài có cơ sở kỹ thuật và một feasibility result cụ thể.
- **Hypothesis:** extension tích hợp sẽ tạo cải thiện có ý nghĩa trên chương trình compiler-generated thực tế.

## Important files / evidence / entry points

- [README.md](README.md)
- [analysis/evidence/README.md](analysis/evidence/README.md)
- [docs/DoAn_Report/README.md](docs/DoAn_Report/README.md)
- [docs/DoAn_Report/Chuong/1_Gioi_thieu.tex](docs/DoAn_Report/Chuong/1_Gioi_thieu.tex)
- [docs/WORKSPACE.md](docs/WORKSPACE.md)
- [docs/REPRODUCING_TESTS.md](docs/REPRODUCING_TESTS.md)
- [validation/benchmark-manager-v1.1/README.md](validation/benchmark-manager-v1.1/README.md)
- [validation/wsl-toolchain/README.md](validation/wsl-toolchain/README.md)
- [validation/neat-cfr-validation.json](validation/neat-cfr-validation.json)

## Active work

- Task ID: T-20261021-02
- Status: IN_PROGRESS
- Authoritative task context: [docs/DoAn_Report/TASK.md](docs/DoAn_Report/TASK.md)

## Child scopes

| Path | Responsibility | Context file | State |
|---|---|---|---|
| `docs/DoAn_Report/` | Thesis LaTeX project | [docs/DoAn_Report/CONTEXT.md](docs/DoAn_Report/CONTEXT.md) | T-20261021-02 đang sửa kiến trúc và hoàn thiện Chương 2. |
| `analysis/evidence/` | Source/experiment evidence | none | README và artifact manifests hiện đủ cho trạng thái ổn định. |

## Related scopes

- [../project/CONTEXT.md](../project/CONTEXT.md): artifact được diễn giải.
- [../benchmark/CONTEXT.md](../benchmark/CONTEXT.md): nguồn run/result mới.
- [../workspace/CONTEXT.md](../workspace/CONTEXT.md): preservation và migration provenance.

