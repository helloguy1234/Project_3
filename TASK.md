# Active Task — T-20261024-01 — Khảo sát Gap Ghidra và Tích hợp Thuật toán BPA / Block Model cho Phục hồi Nhảy Gián tiếp RV32I

Status: IN_PROGRESS
Owner scope: `/`
Started: 2026-10-24
Last updated: 2026-10-30

## Goal

Giải quyết trọn vẹn khoảng trống (gap) phục hồi đích nhảy gián tiếp `BRANCHIND` trên RISC-V RV32I trong Ghidra bằng cách:
1. Phân tích sâu thực trạng mã nguồn Ghidra Decompiler và chứng minh giá trị thực tiễn của gap.
2. Tích hợp cơ sở học thuật của thuật toán Block-based Points-to Analysis (BPA - NDSS 2021) và Mô hình bộ nhớ khối (CompCert - JAR 2008) vào luận văn.
3. Mở rộng evaluator `finite_set.py` hỗ trợ toán tử `LOAD` trên khối bộ nhớ tĩnh (`.rodata`) theo nguyên lý của Block Model.
4. Hiện thực Ghidra Java Extension bản địa (`RV32IBPARecoveryPlugin.java`) tự động trích xuất High P-code, chạy BPA-Lite và ghi đè CFG in-place qua `ReferenceManager` và `SwitchOverride`.
5. Nghiệm thu toàn diện trên bộ kiểm chuẩn (2/2 project tests và 35/35 benchmark tests).

## Why this task exists

Ghidra Decompiler (`jumptable.cc`) gặp giới hạn cấu trúc khi phân tích nhảy gián tiếp qua các cấu trúc rẽ nhánh đa đường đi hoặc lồng nhau (`JumpBasic2` chỉ hỗ trợ $\phi$-node tối đa 2 đầu vào `numInput() == 2`). Khi gặp cấu trúc phức tạp như `T3_nested`, phân tích VSA nội bộ (`CircleRange`) bị bùng nổ, Ghidra báo cảnh báo *"Too many branches"* và hạ cấp `BRANCHIND` thành `CALLIND`. Việc này làm gãy đồ thị luồng điều khiển (CFG) và phá vỡ các công cụ phân tích an ninh nhị phân (CFI/RPA). 

Việc phân tích rõ giá trị thực tiễn và ứng dụng giải thuật BPA (loại bỏ theo dõi numeric offset, gom nhóm con trỏ theo Memory Block) trên đồ thị High P-code SSA của Ghidra sẽ giải quyết triệt để gap này một cách nhẹ lượng và tối ưu.

## Acceptance criteria

- [x] **Giai đoạn 1: Phân tích thực trạng & Chứng minh giá trị của Gap Ghidra**
  - [x] Kế thừa các mẫu kiểm chứng gap đã có sẵn trong dự án (`T3_nested`, `S3_nested_assembled` biên dịch qua GCC/Clang trong WSL, và audit Ghidra `input_2.txt`).
  - [x] Soạn thảo Mục 2.3 & 2.5 trong `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex` chuyển phân tích audit `jumptable.cc` (nguyên nhân `JumpBasic2` bị nghẽn ở `numInput() == 2` và `CircleRange` bùng nổ) thành văn phong học thuật.
  - [x] Soạn thảo Mục 2.6 trong `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex` lượng hóa giá trị thực tiễn và bức tranh thực tế (CFG integrity, decompiler quality, CFI, Bảng đối soát thực tế).
- [ ] **Giai đoạn 2: Cập nhật cơ sở học thuật (BPA & Block Model) vào Luận văn**
  - [x] Thêm trích dẫn `bpa2021ndss` (NDSS 2021) và `leroy2008compcert` (JAR 2008) vào `Danh_sach_tai_lieu_tham_khao.bib`.
  - [x] Cập nhật Chương 1 (`Chuong/1_Gioi_thieu.tex`) và Mục 2.2 Chương 2 (`Chuong/2_Khao_sat.tex`); đưa BPA vào Bảng~\ref{tab:related_work} và phân tích lý do VSA thất bại (numeric offset tracking) so với Block Memory Model.
  - [ ] Soạn Mục 3.7 Chương 3 (`Chuong/3_Cong_nghe.tex`) định nghĩa cơ sở toán học của Block Model trên High P-code SSA (tạm hoãn theo yêu cầu người dùng).
  - [x] Biên dịch `DoAn.pdf` sạch 100% qua `latexmk` (40 trang, 0 error).
- [ ] **Giai đoạn 3: Hoàn thiện thuật toán Evaluator (`project/src/riscv_recovery/`)**
  - [ ] Mở rộng `finite_set.py` xử lý toán tử `LOAD` từ memory block tĩnh theo Block Model (không tính numeric offset).
  - [ ] Viết testcase bổ sung cho `LOAD` trong `project/tests/test_finite_set.py`, đạt 100% pass.
- [ ] **Giai đoạn 4: Đóng gói Ghidra Java Extension Bản địa**
  - [ ] Tạo plugin `project/src/riscv_recovery/RV32IBPARecoveryPlugin.java` tích hợp High P-code traversal, giải thuật BPA-Lite và tự động đăng ký `COMPUTED_JUMP` / `SwitchOverride`.
  - [ ] Kiểm chứng plugin giải quyết `T3_nested` trực tiếp trong Ghidra (< 50ms), khử bỏ cảnh báo decompiler.
- [ ] **Giai đoạn 5: Nghiệm thu Toàn diện & Đồng bộ Context**
  - [ ] Chạy đạt 100% testsuite của project (2/2) và benchmark (35/35).
  - [ ] Cập nhật trạng thái `TASK.md`, `CONTEXT.md` và `WORKLOG.md` theo quy định `AGENTS.md`.

## Scope

- **Trong phạm vi:**
  - Nhảy gián tiếp nội hàm (`BRANCHIND`) trên RISC-V RV32I trong Ghidra 12.0.4/12.1.4.
  - Phân tích luồng dữ liệu trên High P-code SSA (xử lý $\phi$-node `MULTIEQUAL` và `LOAD` từ `.rodata`).
  - Đóng gói extension Java chạy trực tiếp trong Ghidra headless/GUI.
  - Cập nhật tài liệu học thuật luận văn (`research/docs/DoAn_Report/`).
- **Ngoài phạm vi:**
  - Phân tích liên thủ tục (interprocedural points-to analysis).
  - Kiến trúc ngoài RV32I (x86, ARM).
  - Thay đổi ground truth hoặc baseline semantics của bộ microbenchmark đã khóa.

## Current state

Đã hoàn thành xuất sắc **Giai đoạn 1**: Phân tích thực trạng và chứng minh giá trị của Gap Ghidra. Đang chuyển sang **Giai đoạn 2**: Cập nhật cơ sở học thuật (BPA & Block Model) vào Luận văn.

## Work completed

- Đã audit chi tiết 433 đoạn mã nguồn Ghidra Decompiler (`flow.cc`, `funcdata_block.cc`, `jumptable.cc`) tại `research/analysis/evidence/input_2.txt`.
- Đã xác lập kết quả thực nghiệm baseline: Ghidra 12.0.4/12.1.4 chỉ phục hồi được 2/3 nhánh trên `T3_nested`.
- Đã hiện thực prototype `finite_set.py` phục hồi thành công 3/3 nhánh trên `T3_nested` qua nút phi `MULTIEQUAL` với $K \le 8$.
- Đã phân tích cơ chế trích xuất High P-code (`DumpRecovery.java`) và ghi đè CFG (`SwitchOverride.java`).
- Đã loại bỏ hoàn toàn thuật toán không phù hợp của Amme et al. (2000), thống nhất phương pháp luận theo BPA (NDSS 2021) và Mô hình bộ nhớ khối (CompCert 2008).
- **[Hoàn thành Giai đoạn 1]**:
  - Soạn thảo và cập nhật toàn diện Mục 2.3 trong `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`: làm rõ cơ chế phân loại từ SLEIGH (`jalr` -> `CALLIND` vs `BRANCHIND`), trì hoãn phục hồi tại `flow.cc` (`tablelist`), tiền xử lý SSA tại `funcdata_block.cc`, phân tích chi tiết giới hạn của `JumpBasic` (`CircleRange` bùng nổ), nút thắt `JumpBasic2` tại `numInput() == 2` của `MULTIEQUAL`, và cơ chế cắt cụt `truncateIndirectJump` giáng cấp thành `CALLIND`.
  - Cập nhật Mục 2.5: phân tích chi tiết nguyên nhân thất bại trên `T3_nested`, bổ sung thực nghiệm mở rộng trên mẫu assembly biên dịch thực tế `S3_nested_assembled` (GCC 15.2.0 / Clang 21.1.8 qua WSL), giải thích sự phân tầng giữa decompiler log và Program Database references.
  - Soạn thảo Mục 2.6: lượng hóa 3 giá trị thực tiễn cốt lõi (Bảo toàn CFG Integrity, Nâng cao chất lượng Decompiler Fidelity, và Hỗ trợ phòng thủ CFI / phân tích gadget JOP) cùng hệ thống 8 yêu cầu kỹ thuật cho giải pháp.
  - Biên dịch kiểm tra `DoAn.pdf` qua `latexmk` đạt chuẩn 100% không lỗi.

## Current working point

Đã hoàn thành toàn diện việc cập nhật Chương 1, Chương 2 và BibTeX (`bpa2021ndss`, `leroy2008compcert`). Đã biên dịch nghiệm thu `DoAn.pdf` (40 trang, 0 error). Chương 3 được tạm hoãn theo chỉ đạo của người dùng. Sẵn sàng chuyển tiếp sang Giai đoạn 3 (Nâng cấp thuật toán Evaluator trong `project/src/riscv_recovery/finite_set.py` cho toán tử `LOAD`) hoặc triển khai theo yêu cầu kế tiếp.

## Exact next actions

1. Chuyển sang Giai đoạn 3: Mở rộng `finite_set.py` để hỗ trợ toán tử `LOAD` từ memory block tĩnh (.rodata) theo nguyên lý Block Memory Model của BPA.
2. Viết unit tests cho `LOAD` trong `project/tests/test_finite_set.py` và chạy kiểm thử 100% pass.
3. Khi người dùng yêu cầu tiếp tục viết báo cáo: triển khai biên soạn toàn diện Chương 3 (`3_Cong_nghe.tex`).

## Files currently involved

- `TASK.md`
- `CONTEXT.md`
- `WORKLOG.md`
- `.agent/skills/project-context-analysis/SKILL.md`
- `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`
- `research/docs/DoAn_Report/Danh_sach_tai_lieu_tham_khao.bib`
- `research/analysis/evidence/input_2.txt`
- `project/src/riscv_recovery/finite_set.py`
- `project/tests/test_finite_set.py`

## Evidence / results

- `research/analysis/evidence/input_2.txt`: Kết quả audit mã nguồn Ghidra C++ Decompiler.
- `benchmark/runs/` & `baseline_results.json`: Bằng chứng baseline 2/3 trên `T3_nested`.
- `project/src/riscv_recovery/finite_set.py`: Prototype giải quyết 3/3 target đã kiểm chứng.

## Decisions made

- Áp dụng phương pháp luận **Block-based Points-to Analysis (BPA - NDSS 2021)** kết hợp **Mô hình bộ nhớ khối (CompCert - JAR 2008)**.
- Loại bỏ hoàn toàn trích dẫn Amme et al. (2000) do khác biệt bài toán (instruction scheduling vs binary indirect jump recovery).
- Tận dụng tối đa hạ tầng High P-code SSA bản địa của Ghidra thay vì dựng solver ngoài cồng kềnh.

## Do not redo

- Không audit lại mã nguồn Ghidra Decompiler (đã có sẵn trong `input_2.txt`).
- Không sửa đổi ground truth của 6 microbenchmark fixture RV32I.
- Không viết lại phần giải `MULTIEQUAL` đã chạy đúng trong `finite_set.py`.

## Related contexts

- `CONTEXT.md`
- `project/CONTEXT.md`
- `benchmark/CONTEXT.md`
- `research/CONTEXT.md`
- `research/docs/DoAn_Report/CONTEXT.md`

## Related tasks

- Tiền nhiệm: `T-20261021-02` (Viết Chương 2 - DONE), `T-20261022-01` (Dọn dẹp root - DONE).

## Handoff note

Nhiệm vụ `T-20261024-01` đã được khởi tạo và ghi nhận bền vững vào context. Tiếp tục triển khai Giai đoạn 1: soạn 2 mẫu C và hoàn thiện Mục 2.3, 2.5, 2.6 trong báo cáo.
