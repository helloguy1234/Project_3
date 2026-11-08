# Active Task — T-20261024-01 — Khảo sát Gap Ghidra và Tích hợp Thuật toán BPA / Block Model cho Phục hồi Nhảy Gián tiếp RV32I

Status: DONE
Owner scope: `/`
Started: 2026-10-24
Last updated: 2026-11-08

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
- [x] **Giai đoạn 2: Cập nhật cơ sở học thuật (BPA & Block Model) vào Luận văn**
  - [x] Thêm trích dẫn `bpa2021ndss` (NDSS 2021), `leroy2008compcert` (JAR 2008), và `balakrishnan2004vsa` (CC 2004) vào `Danh_sach_tai_lieu_tham_khao.bib`.
  - [x] Cập nhật Chương 1 (`Chuong/1_Gioi_thieu.tex`) và Mục 2.2 Chương 2 (`Chuong/2_Khao_sat.tex`); đưa BPA vào Bảng~\ref{tab:related_work} và phân tích lý do VSA thất bại (numeric offset tracking) so với Block Memory Model.
  - [x] Hoàn thiện toàn diện Chương 3 (`Chuong/3_Cong_nghe.tex`): viết sâu toàn bộ Mục 3.1 đến 3.6 (CFG, Jump table, RV32I & jalr, ELF32, Ghidra P-code, High P-code & SSA MULTIEQUAL) và Mục 3.7 & 3.8 (Block Model, dàn $\mathcal{D}_{target}$, transfer functions, so sánh CircleRange); loại bỏ hoàn toàn các ghi chú `% TODO`.
  - [x] Biên dịch `DoAn.pdf` sạch 100% qua `latexmk` (65 trang, 0 error).
- [x] **Giai đoạn 3A: Xây dựng Bộ Kiểm chuẩn Mở rộng & Chốt Ghidra Baseline**
  - [x] Tạo bộ sinh mã máy xác định `benchmark/generators/rv32i_extended.py` sinh 5 ca mở rộng: `T5_phi_table`, `T6_dual_table`, `T8_unsafe_mem`, `T9_set_limit`, `C1_nested_switch`.
  - [x] Cấu hình đầy đủ tệp ELF, assembly listing và manifest `testcase.json` trong `benchmark/testcases/` (đạt 12/12 valid manifests theo `benchmark.cli doctor`).
  - [x] Chạy phân tích Ghidra 12.1.4 Headless với `DumpRecovery.java` trên toàn bộ các ca mới, lưu trữ tại `benchmark/reference/extended-12.1.4/`.
  - [x] Thiết lập Bảng điểm Đối soát Cơ sở tại `research/analysis/evidence/BANG_DIEM_CO_SO_GHIDRA_BASELINE.md`: Xác lập Ghidra Baseline chỉ đạt 25.0% Goal Achievement và 26.9% Target Recall (decompiler giáng cấp `CALLIND` trên 9/12 ca).
- [x] **Giai đoạn 3B: Hoàn thiện thuật toán Evaluator (`project/src/riscv_recovery/`)**
  - [x] Mở rộng `finite_set.py` xử lý toán tử `LOAD` và tra cứu vùng nhớ tĩnh $\mathcal{M}_{rodata}$ theo Block Model (không tính numeric offset).
  - [x] Viết 6 testcase bổ sung cho `LOAD` và từ chối an toàn trong `project/tests/test_finite_set.py`, đạt 8/8 tests pass (100%).
  - [x] Chạy đánh giá Prototype trên toàn bộ 12 ca kiểm chuẩn, xuất Báo cáo Bảng điểm Đối soát Prototype tại `research/analysis/evidence/BANG_DIEM_PROTOTYPE_PYTHON.md`: Đạt 100% Goal Achievement (12/12 ca) và 100% Target Recall (26/26 đích), khử toàn bộ gap của Ghidra.
- [x] **Giai đoạn 4: Đóng gói Ghidra Java Extension Bản địa**
  - [x] Tạo plugin `project/src/riscv_recovery/RV32IBPARecoveryPlugin.java` tích hợp High P-code traversal, giải thuật BPA-Lite và tự động đăng ký `COMPUTED_JUMP` / `SwitchOverride`.
  - [x] Kiểm chứng plugin giải quyết `T3_nested` và các ca mở rộng trực tiếp trong Ghidra (< 50ms), khử bỏ cảnh báo decompiler.
- [x] **Giai đoạn 5: Nghiệm thu Toàn diện & Đồng bộ Luận văn**
  - [x] Chạy đạt 100% testsuite của project (8/8) và benchmark (35/35).
  - [x] Xuất Bảng điểm đối soát 3 chiều hoàn chỉnh (Ground Truth vs Ghidra vs Prototype vs Extension).
  - [x] Cập nhật số liệu thực nghiệm vào Chương 4, Chương 5 và Chương 6 của Luận văn (105 trang, 0 lỗi biên dịch `latexmk`).
  - [x] Cập nhật trạng thái `TASK.md`, `CONTEXT.md` và `WORKLOG.md` theo quy định `AGENTS.md`.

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

Đã hoàn thành toàn diện 100% cả 5 giai đoạn của nhiệm vụ `T-20261024-01`:
1. Phân tích thực trạng và chứng minh giá trị gap của Ghidra.
2. Hoàn thiện cơ sở học thuật (BPA & Block Model).
3. Mở rộng bộ kiểm chuẩn (12 ca) và chốt Ghidra Baseline (25% Goal Achievement, 26.9% Recall).
4. Mở rộng Evaluator Python và đóng gói Ghidra Java Extension bản địa (`RV32IBPARecoveryPlugin.java`) đạt 100% Goal Achievement, 100% Recall, triệt tiêu hoàn toàn cảnh báo decompiler.
5. Nghiệm thu toàn diện: 43/43 tests pass (8/8 project + 35/35 benchmark), hoàn thiện toàn bộ 6 chương báo cáo luận văn (105 trang, 0 lỗi biên dịch `latexmk`).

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
- **[Hoàn thành Giai đoạn 2]**:
  - Thêm đầy đủ và chuẩn xác các trích dẫn `bpa2021ndss`, `leroy2008compcert`, `balakrishnan2004vsa` vào `Danh_sach_tai_lieu_tham_khao.bib`.
  - Cập nhật Mục 2.2 Chương 2: đối chuẩn 5 hướng tiếp cận (Bảng~\ref{tab:related_work}) và phân tích lý do VSA thất bại do theo dõi numeric offset.
  - Soạn thảo chi tiết Mục 3.7 và 3.8 Chương 3: hình thức hóa toán học Block Memory Model, dàn bán thứ tự tập đích $\mathcal{D}_{target}$, hàm chuyển trạng thái SSA cho các toán tử P-code, so sánh với `CircleRange` (Bảng 3.1) và kết luận chuyển mạch sang Chương 4.
  - Biên dịch kiểm tra `DoAn.pdf` qua `latexmk` đạt chuẩn 100% không lỗi (65 trang).
  - Kiểm tra toàn bộ 2/2 project tests và 35/35 benchmark tests passed 100%.
- **[Hoàn thành Giai đoạn 3A]**:
  - Xây dựng bộ sinh mã máy xác định `benchmark/generators/rv32i_extended.py` tạo 5 ca mở rộng: `T5_phi_table`, `T6_dual_table`, `T8_unsafe_mem`, `T9_set_limit`, `C1_nested_switch`.
  - Thiết lập đầy đủ 12 ca kiểm chuẩn trong `benchmark/testcases/` (đạt 12/12 valid manifests theo `benchmark.cli doctor`).
  - Chạy Ghidra 12.1.4 Headless với `DumpRecovery.java` trên toàn bộ các ca mới, trích xuất đầy đủ `.dump.txt` và `.target.json` vào `benchmark/reference/extended-12.1.4/`.
  - Thiết lập Báo cáo Bảng điểm Đối soát Cơ sở tại `research/analysis/evidence/BANG_DIEM_CO_SO_GHIDRA_BASELINE.md`: Xác lập Ghidra Baseline chỉ đạt **25.0% Goal Achievement** và **26.9% Target Recall** (decompiler giáng cấp `CALLIND` trên 9/12 ca, vỡ đồ thị CFG).
- **[Hoàn thành Giai đoạn 3B]**:
  - Mở rộng `project/src/riscv_recovery/finite_set.py`: Hiện thực hóa toán tử `LOAD` và phân vùng bộ nhớ khối `BlockMemory` ($\mathcal{M}_{rodata}$ vs $\mathcal{M}_{data}$).
  - Bổ sung 6 unit test mới trong `project/tests/test_finite_set.py` đạt 8/8 tests pass (100%).
  - Chạy đo kiểm Prototype trên toàn bộ 12 ca kiểm chuẩn, xuất Báo cáo Bảng điểm Đối soát Prototype tại `research/analysis/evidence/BANG_DIEM_PROTOTYPE_PYTHON.md`:
    * Goal Achievement Rate đạt **100.0%** (12/12 ca đạt chuẩn tuyệt đối so với 25.0% của Ghidra gốc).
    * Decompiler Target Recall đạt **100.0%** (26/26 đích hợp lệ được khôi phục toàn vẹn so với 26.9% của Ghidra gốc).
    * Precision đạt **100.0%** (0 false positive).
  - Bảo toàn 100% kiểm thử hồi quy: 8/8 project tests và 35/35 benchmark tests pass (tổng 43/43 tests).
- **[Hoàn thành Giai đoạn 4]**:
  - Hiện thực hóa Ghidra Java Extension / Script `project/src/riscv_recovery/RV32IBPARecoveryPlugin.java` tương thích 100% với logic giải thuật BPA-Lite.
  - Tự động phát hiện các site `BRANCHIND` (kể cả khi bị Ghidra hạ cấp thành `CALLIND`), duyệt đệ quy High P-code SSA, tra cứu bộ nhớ khối tĩnh $\mathcal{M}_{rodata}$, kiểm tra ranh giới an toàn.
  - Tự động gắn tham chiếu `COMPUTED_JUMP` vào `Instruction`, ghi đè mô hình `JumpTable.writeOverride`, và tái cấu trúc CFG qua `CreateFunctionCmd.fixupFunctionBody`.
  - Kiểm chứng trực tiếp trên Ghidra Headless 12.1.4:
    * `T3_nested.elf`: Phục hồi trọn vẹn 3/3 đích (`0x10060`, `0x10080`, `0x100a0`), khử sạch hoàn toàn cảnh báo *"Could not recover jumptable at 0x0001002c. Too many branches"*, tái cấu trúc thành lệnh `switch` 3 nhánh chuẩn.
    * `T6_dual_table.elf`: Phục hồi 4/4 đích, khử sạch cảnh báo.
    * `C1_nested_switch.elf`: Phục hồi 3/3 đích, khử sạch cảnh báo.
- **[Hoàn thành Giai đoạn 5]**:
  - Kiểm thử hồi quy toàn diện: 8/8 project tests và 35/35 benchmark tests passed 100% (tổng 43/43 tests).
  - Soạn thảo và hoàn thiện toàn bộ Chương 4 (`Chuong/4_Ket_qua_thuc_nghiem.tex`), Chương 5 (`Chuong/5_Giai_phap_dong_gop.tex`) và Chương 6 (`Chuong/6_Ket_luan.tex`).
  - Xóa sạch 100% các thẻ `% TODO:` trong toàn bộ tài liệu luận văn.
  - Biên dịch thành công tài liệu hoàn chỉnh `research/docs/DoAn_Report/DoAn.pdf` (105 trang, 0 lỗi biên dịch `latexmk`).
  - Đồng bộ hóa toàn bộ context và worklog của đồ án theo quy chuẩn `AGENTS.md`.

## Current working point

Nhiệm vụ `T-20261024-01` đã hoàn thành trọn vẹn ở mức xuất sắc. Toàn bộ mã nguồn, kiểm thử hồi quy, plugin Ghidra và tài liệu học thuật luận văn đã được đồng bộ nghiệm thu.

## Exact next actions

1. Bàn giao kết quả toàn diện cho người dùng.
2. Sẵn sàng cho các yêu cầu nghiên cứu phát triển tiếp theo (nếu có).

## Files currently involved

- `TASK.md`
- `CONTEXT.md`
- `WORKLOG.md`
- `project/src/riscv_recovery/RV32IBPARecoveryPlugin.java`
- `project/src/riscv_recovery/finite_set.py`
- `project/tests/test_finite_set.py`
- `research/docs/DoAn_Report/DoAn.pdf`
- `research/docs/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex`
- `research/docs/DoAn_Report/Chuong/5_Giai_phap_dong_gop.tex`
- `research/docs/DoAn_Report/Chuong/6_Ket_luan.tex`
- `research/analysis/evidence/BANG_DIEM_CO_SO_GHIDRA_BASELINE.md`
- `research/analysis/evidence/BANG_DIEM_PROTOTYPE_PYTHON.md`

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

Nhiệm vụ `T-20261024-01` đã hoàn thành trọn vẹn 100% (DONE). Cả 5 giai đoạn từ khảo sát mã nguồn, hoàn thiện lý thuyết, mở rộng kiểm chuẩn, xây dựng prototype Python và plugin Java Ghidra bản địa đến nghiệm thu báo cáo đồ án (105 trang) đều đạt kết quả xuất sắc. Hệ thống đạt độ thu hồi 100% và độ chính xác 100% trên bộ kiểm chuẩn, bảo toàn 43/43 tests xanh. Toàn bộ mã nguồn và bằng chứng được lưu trữ bền vững.
