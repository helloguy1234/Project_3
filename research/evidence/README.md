# Bằng chứng Kiểm chứng & Đánh giá Kỹ thuật (Live Evidence)

Thư mục này lưu trữ các bằng chứng sống phục vụ đối soát kỹ thuật cho đề tài: các bản bóc tách mã nguồn Ghidra/legacy/prior-art, dữ liệu trích xuất từ tài liệu đầu vào, kết quả benchmark cơ sở và oracle thực thi byte-level.

---

## Cấu trúc thư mục

| Nhánh | Nội dung & Mục đích | Tệp chính |
|---|---|---|
| `source-audits/` | Bằng chứng bóc tách mã nguồn độc lập, audit Ghidra 12.0.4/12.1.4, legacy `RISC-V-disassembler`, prior art và 4 bản trích xuất văn bản đầu vào | [ghidra_verification.md](source-audits/ghidra_verification.md), [legacy_verification.md](source-audits/legacy_verification.md), [prior_art_verification.md](source-audits/prior_art_verification.md), [inputs.json](source-audits/inputs.json), `input_1.txt`..`input_4.txt` |
| `evaluations/` | Bảng điểm đối chuẩn cơ sở, dữ liệu nghiệm thu JSON, xác thực định dạng NEAT CFR và kết quả toolchain WSL Clang/GCC | [baseline_results.json](evaluations/baseline_results.json), [evaluator_results_12.1.4.json](evaluations/evaluator_results_12.1.4.json), [microbench_verification.json](evaluations/microbench_verification.json), [neat-cfr-validation.json](evaluations/neat-cfr-validation.json), [wsl-toolchain/](evaluations/wsl-toolchain/) |

---

## Bảng điểm Đối soát & Cảnh báo Đồng bộ

Hai bảng điểm đối soát nằm trong `evaluations/`:
- [BANG_DIEM_CO_SO_GHIDRA_BASELINE.md](evaluations/BANG_DIEM_CO_SO_GHIDRA_BASELINE.md): Bảng điểm cơ sở Ghidra 12.1.4 trên 12 ca kiểm thử.
- [BANG_DIEM_PROTOTYPE_PYTHON.md](evaluations/BANG_DIEM_PROTOTYPE_PYTHON.md): Bảng điểm đối soát 3 chiều giữa Ground Truth, Ghidra Baseline và Prototype Python.

> [!WARNING]
> Hai bảng điểm trên chứa một số nhận định lập luận từ giai đoạn trước audit ngày `2026-11-15` (như nhận định *"chứng minh không thể chối cãi"* trên 12 ca nhân tạo, hoặc số test cũ 8/8 thay vì 10/10). Các số liệu thô được giữ nguyên vẹn để bảo toàn provenance, và đang xếp hàng đồng bộ văn phong sau khi hoàn tất khảo sát thực nghiệm corpus RV32I (`DE-09`, `DE-10`).

---

## Lưu ý Vận hành & Đường dẫn

- Tệp runtime đang dùng của `baseline_results.json` nằm tại [benchmark/reference/baseline_results.json](../../benchmark/reference/baseline_results.json). Bản lưu tại đây là bản chứng cứ gốc (SHA-256 đối khớp 100%).
- Các tệp snapshot lịch sử nghiệm thu workspace cũ (`artifact_manifest.json`, `document_validation.json`, `final_validation.json`, `evaluator_results.json`) được lưu trữ tại [research/archive/validation-snapshots/](../archive/validation-snapshots/).
- Các hướng dẫn vận hành hiện hành: xem [README.md toàn workspace](../../README.md) và [benchmark/README.md](../../benchmark/README.md).
