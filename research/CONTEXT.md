# Context — research/

Last updated: 2026-11-15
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
- `docs/inputs/` giữ tài liệu đầu vào; `docs/template/` giữ template LaTeX; `docs/DoAn_Report/` là report project hiện hành (106 trang, biên dịch sạch không lỗi với `latexmk`).
- Đã giải quyết triệt để CRIT-02: loại bỏ toàn bộ placeholder hành chính `[...]`, `<...>`, cập nhật đầy đủ thông tin đề tài, lời cảm ơn và bản tóm tắt học thuật tiếng Việt/tiếng Anh 4 phần chuẩn SoICT.
- Mô-đun tích hợp `RV32IBPARecoveryPlugin` hiện hữu hoàn chỉnh bằng Java dưới dạng Ghidra Extension Script độc lập, hỗ trợ giao diện GUI và thực thi tự động hàng loạt qua `analyzeHeadless -postScript`. Việc tích hợp ngầm tự động vào `AutoAnalysisManager` được xếp vào hướng phát triển do bài toán đồng bộ hóa đa luồng và khóa giao tác trên `ProgramDB`.

## Architecture / important concepts

Evidence gốc và validation artifact là nguồn truy nguyên. `CONTEXT.md` chỉ tóm tắt mức khẳng định và chỉ đến evidence; nó không thay thế JSON, log, source note hoặc report.

Khi viết báo cáo, phân biệt `Source fact`, `Experiment fact`, `Inference` và `Hypothesis`. Số liệu mới chỉ được đưa vào thesis sau khi có run mode, tool version/revision, hash, log và điều kiện đo rõ ràng.

## Key decisions / invariants

- Không nâng giả thuyết thành kết luận để làm văn bản mạnh hơn.
- Không tuyên bố finite set luôn tốt hơn `CircleRange` hoặc Ghidra không có VSA.
- **Kiến trúc bộ giải bổ cứu (Complementary Fallback Pass):** BPA-Lite được thiết kế như một bước phân tích bổ trợ, chỉ kích hoạt khi quy trình chuẩn của Ghidra Decompiler thất bại (`jmodel == null`). Đối với bảng phẳng chuẩn trong `.rodata` (`T0_table`), giải pháp tôn trọng và kế thừa kết quả của `JumpBasic`.
- **Giới hạn độ phức tạp $K=8$:** Giới hạn kích thước tập giá trị tối đa $K=8$ nhằm ngăn chặn bùng nổ tích Descartes khi tính toán số học tổ hợp ($|S_1| \times |S_2| \le 64$), bảo đảm thời gian tương tác thực tế từ 2 đến 8 mili-giây mỗi điểm nhảy. Các lệnh switch lớn ($\ge 9$ nhánh) đã được trình biên dịch hạ xuống bảng tĩnh trong `.rodata`.
- **Chính sách từ chối an toàn (Sound Refusals):** Khi gặp chu trình (`CYCLE`), đầu vào không ràng buộc (`UNSUPPORTED_INPUT`), bộ nhớ khả biến RAM (`UNSAFE_MEMORY_LOAD` trên `.data` có cờ `PF_W`), hoặc vượt ngưỡng kích thước ($K > 8$), bộ giải dứt khoát từ chối an toàn với mã lỗi rõ ràng thay vì phỏng đoán hay nới lỏng giả tạo, ngăn ngừa phát sinh cạnh dòng điều khiển ma (spurious edges).
- Template gốc được giữ riêng với report project.

## Research-sensitive facts / hypotheses

- **Source fact:** Ghidra có VSA tổng quát và pipeline jump-table chuyên biệt; đề tài khảo sát khả năng tái sử dụng/mở rộng chúng.
- **Experiment fact (Đánh giá hai tầng Program DB vs. Decompiler CFG):**
  - *Tầng tham chiếu Program Database:* Ghidra Baseline 12.1.4 thu hồi được 24/26 đích (chỉ bỏ sót `0x10060` trên `T3_nested`).
  - *Tầng Decompiler CFG:* Do ràng buộc cứng `numInput() == 2` trong `JumpBasic2` (`jumptable.cc:1617`) và suy biến khoảng `CircleRange`, Ghidra Decompiler sụp đổ trên 6/9 ca hữu hạn (`T2, T3, T4, T6, S3, C1`), giáng cấp `BRANCHIND` thành `CALLIND` (`/* WARNING: Treating indirect jump as call */`), phân mảnh CFG, sinh hàm mồ côi (`sub_10060`) và lời gọi giả mạo `(*UNRECOVERED_JUMPTABLE)()`. Ghidra Baseline chỉ đạt **26.9% độ thu hồi đích CFG (7/26)** và **25.0% tỷ lệ hoàn thành mục tiêu (3/12)**.
  - *BPA-Lite phục hồi toàn diện:* Kết hợp giải thuật ngược SSA với ghi đè `JumpTable`, `fixupFunctionBody` và decompile 2 lượt xóa cache đạt **100.0% độ thu hồi đích CFG (26/26)** và **100.0% tỷ lệ hoàn thành mục tiêu (12/12)**, khôi phục cấu trúc `switch-case` nguyên bản.
- **Experiment fact (`T3_nested` & `S3_nested_assembled` làm Counter-example Witness):** `T3_nested` và `S3_nested_assembled` là chứng nhân phản ví dụ độc lập chứng minh sự suy biến của miền xấp xỉ khoảng `CircleRange` (thu hồi 2/3 đích), trong khi miền tập hữu hạn rời rạc $\mathcal{P}(\mathbb{Z}_{2^{32}})$ phục hồi trọn vẹn 3/3 đích (`0x10060`, `0x10080`, `0x100a0`).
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

- Task ID: T-20261115-01
- Status: IN_PROGRESS
- Authoritative task context: [../TASK.md](../TASK.md)

## Child scopes

| Path | Responsibility | Context file | State |
|---|---|---|---|
| `docs/DoAn_Report/` | Thesis LaTeX project | [docs/DoAn_Report/CONTEXT.md](docs/DoAn_Report/CONTEXT.md) | Báo cáo hoàn thiện 6 chương, giải quyết CRIT-02 & INFO-01. |
| `analysis/evidence/` | Source/experiment evidence | none | README và artifact manifests hiện đủ cho trạng thái ổn định. |

## Related scopes

- [../project/CONTEXT.md](../project/CONTEXT.md): artifact được diễn giải.
- [../benchmark/CONTEXT.md](../benchmark/CONTEXT.md): nguồn run/result mới.
- [../workspace/CONTEXT.md](../workspace/CONTEXT.md): preservation và migration provenance.

