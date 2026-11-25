# Writing brief — T-20261021-02

Tài liệu này là contract biên tập cho Gemini. Nó không phải nội dung luận văn và không thay thế primary source hoặc experiment artifact.

## Mục tiêu biên tập

1. Sửa Chương 1 theo kế hoạch: giữ động cơ, prior work/gap, mục tiêu/phạm vi, high-level approach và bố cục; chuyển chi tiết xuống content bank.
2. Thay skeleton Chương 2–6 theo cấu trúc nghiên cứu kỹ thuật đã khóa.
3. Viết hoàn chỉnh Chương 2 như một khảo sát có phân tích, kết thúc bằng khoảng trống và yêu cầu giải pháp.
4. Dọn bibliography và acronym mẫu không liên quan.

## Cấu trúc bắt buộc của Chương 2

- 2.1 Tổng quan bài toán phục hồi đích nhảy gián tiếp.
- 2.2 Các nghiên cứu và hướng tiếp cận liên quan.
- 2.3 Cơ chế phục hồi jump table hiện tại của Ghidra.
- 2.4 Khảo sát công cụ RISC-V-disassembler tiền đề.
- 2.5 Khảo sát thực nghiệm và các trường hợp thất bại.
- 2.6 Khoảng trống và yêu cầu đối với giải pháp.
- 2.7 Kết chương.

Mỗi mục phải có cả lớp mô tả và lớp phán đoán. Chương không được biến thành danh sách tài liệu hoặc giáo trình nền tảng; kiến thức RV32I/ELF/P-code/SSA chi tiết để Chương 3.

## Nguồn và mức khẳng định

| Nội dung | Nguồn có thẩm quyền | Mức được phép viết |
|---|---|---|
| Cifuentes–Van Emmerik 2001 | DOI `10.1016/S0167-6423(01)00014-4`; `research/analysis/evidence/prior_art_verification.md` | Source/literature fact: slicing và copy propagation; xử lý địa chỉ/offset. |
| SJA 2024 | DOI `10.1145/3650212.3680301`; trang ISSTA và bản tác giả trong evidence | Literature fact: structured code-pointer domain và bounds analysis; số liệu là kết quả tác giả trên dataset của họ, không phải baseline RV32I. |
| NEAT/SUNBench25 | Trang SAS 2026; `benchmark/integrations/neat/upstream.json`; pinned commit `f169137e24c8c76595c59458e4ddcff985c2767a` | Literature/source fact: minimal cases và ground truth; dataset upstream là x86-64 ELF/PE, suite RV32I chỉ tái sử dụng format/framework. |
| Ghidra jump-table pipeline | `research/analysis/evidence/ghidra_verification.md`; pinned `jumptable.cc` commit `918d44...`; release 12.1.4 source | Source fact: `JumpBasic`, `JumpBasic2`, `PathMeld`, guard, emulation và `CircleRange`; không viết Ghidra không có VSA. |
| Legacy RISC-V-disassembler | `research/analysis/evidence/legacy_verification.md` | Source/experiment facts của audit; 110 test pass không chứng minh indirect recovery đúng. Runtime chọn predecessor đầu tiên; `State.join()` không được production gọi. |
| Fixture và baseline RV32I | `research/analysis/evidence/{microbench_review.md,ghidra_verification.md}`; `benchmark/reference/baseline_results.json` | Experiment fact: T3 baseline 2/3 ở 12.0.4 và 12.1.4; T2 ba nhánh phẳng đủ 3/3; warning không đồng nghĩa thiếu reference. |
| Prototype finite-set | `research/analysis/evidence/evaluator_results*.json`; `project/src/riscv_recovery/finite_set.py` | Feasibility fact dưới model hiện tại; chưa phải extension, chưa ghi reference/override, chưa có corpus C/performance. |
| WSL compiler smoke | `research/validation/wsl-toolchain/` | Assembly-source smoke với GCC/Clang; không gọi là C optimizer corpus hoặc prevalence evidence. |

## Các claim cấm hoặc phải ghi là giả thuyết

- Ghidra không có VSA hoặc không xử lý `MULTIEQUAL`.
- Mọi PHI ba input/nested đều thất bại.
- Warning “Too many branches” luôn đồng nghĩa thiếu target.
- `T3_nested` là mẫu phổ biến của GCC/Clang.
- Finite set luôn chính xác/tốt hơn `CircleRange`.
- Prototype hiện là plugin/extension Ghidra hoàn chỉnh.
- Bộ RV32I là bản chuyển kiến trúc trực tiếp của SUNBench25.
- SJA/NEAT result là baseline cùng điều kiện với thí nghiệm RV32I.

## Phân bổ content từ Chương 1

- RV32I, ELF32, `jalr`, P-code, SSA, `MULTIEQUAL`, def-use → Bank D / Chương 3.
- `JumpBasic`, `JumpBasic2`, Ghidra version và T3 baseline → Bank B/C / Chương 2 và 4.
- K, budget, cycle, unknown/reject, `K=8` → Bank E / Chương 4.
- Prototype 3/3, runtime/memory và comparison → Bank F / Chương 4.
- Đóng góp kỹ thuật chi tiết → Chương 5.

## Yêu cầu đối với Chương 2

- Có bảng so sánh related work theo cùng tiêu chí và đoạn nhận xét sau bảng.
- Có bảng/đoạn tổng hợp khảo sát sáu fixture nhưng không biến Chương 2 thành chương kết quả đầy đủ.
- Phân biệt baseline target recovery với chất lượng decompiler/switch reconstruction.
- Mục 2.6 phải dẫn ra yêu cầu truy nguyên sang Chương 4: xác định đúng raw site; tập hữu hạn không cắt cụt; từ chối minh bạch; giới hạn tài nguyên; provenance/tái lập; không sửa ground truth; đánh giá finite/unknown riêng; tích hợp không seed expected target.
- Mở chương nối từ Chương 1; kết chương chốt gap/yêu cầu và dẫn sang nền tảng ở Chương 3.

## Quy tắc LaTeX và văn phong

- Giữ `\documentclass[../DoAn.tex]{subfiles}` và `\begin{document}`/`\end{document}`.
- Dùng tiếng Việt khoa học, mỗi đoạn một ý chính, không phóng đại.
- Citation đặt sát claim được hỗ trợ; không đưa đường dẫn thô vào thân bài.
- Escape ký tự LaTeX (`_`, `%`, `&`, `#`) đúng ngữ cảnh.
- Không sửa template ở `research/docs/template/` hoặc project cũ ở root `docs/DoAn_Report/`.

