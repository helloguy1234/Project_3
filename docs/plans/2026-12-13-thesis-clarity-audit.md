# Báo cáo Thẩm định Độ rõ ràng, Tính nhất quán Kỹ thuật và Đồng bộ Mã nguồn Luận văn (`DoAn_Report`)

- **Ngày thẩm định:** 2026-12-13
- **Vai trò:** Phản biện kỹ thuật độc lập (chuyên ngành phân tích chương trình & dịch ngược mã nhị phân, đọc lạnh từ đầu đến cuối).
- **Phạm vi đối soát:**
  - Toàn bộ 6 chương + Tóm tắt tiếng Việt/Anh + tệp cấu hình chính (`research/reports/DoAn_Report/DoAn.tex`, `Bia.tex`, `Bia_lot.tex`, `Tu_viet_tat.tex`, `Danh_sach_tai_lieu_tham_khao.bib`, `Chuong/{0_3,0_4,1,2,3,4,5,6}_*.tex`).
  - Mã nguồn Java sau refactor Hexagonal + Pipeline tại commit `a5a9096` (`project/src/main/java/riscv/recovery/` với 23 tệp trong 9 gói con và `project/src/riscv_recovery/RV32IBPARecoveryPlugin.java`), mô hình Python đối chứng (`project/src/riscv_recovery/finite_set.py`), và bộ kiểm thử tự động (`62` JUnit 5 + `36` Python `project/tests` + `78` Python `benchmark/tests` = `176/176` — **đã xác minh đúng số lượng**).
  - Bằng chứng thực nghiệm gốc (`benchmark/reference/ghidra-12.1.4/*.dump.txt`, `research/evidence/evaluations/evaluator_results_12.1.4.json`, `SURVEY_REPORT.md`, `ABLATION_REPORT.md`, `ablation_summary.json`, `gcc-commands.json`, log thực thi `mongoose_rv32i_gcc_O2_full.script.log`).
  - Quy chuẩn thuật ngữ & bẫy kỹ thuật (`docs/GLOSSARY.md` mục `R01`–`R22`, `.agents/memory/DEAD_ENDS.md`).

---

## Tổng quan Điều hành

Luận văn có cấu trúc nghiên cứu chặt chẽ, động cơ thực nghiệm mạnh (324 tệp ELF32, đối chiếu DWARF, thực nghiệm bóc tách hai tầng) và phần lớn số liệu tập mẫu C biên dịch (`9,896` điểm, `204` điểm Nhóm 0--1 chưa giải, `160/204 = 78.43%`, `1,342/1,386 = 96.83%`, `0` cạnh sai xuyên biên hàm, `0/294` dương tính giả, `176/176` bài kiểm thử) **khớp chính xác** với hiện vật thực nghiệm.

Tuy nhiên, quá trình đọc lạnh kết hợp đối chiếu trực tiếp mã nguồn `a5a9096` và dump thực nghiệm gốc phát hiện **29 điểm cần chỉnh sửa** (đã tích hợp và mở rộng đủ 4 hạng mục người dùng chỉ ra ban đầu):

| Mức độ | Số lượng | Trọng tâm rủi ro trước hội đồng bảo vệ |
|---|---:|---|
| **Critical** (`C-01`–`C-10`) | **10** | Lỗi cộng hex nhân đôi `+ 4` trên `T3_nested`, mâu thuẫn dữ liệu `T1_phi2` và phép cộng cột Recall ở Bảng 4.4, điều kiện lọc `rs1 ∉ {x1, x5}` loại nhầm `jr t0` của cả bộ kiểm thử, sai ngữ nghĩa `PTRSUB` và `INDIRECT`, nhầm lẫn 3 Chặng cấu trúc vs 2 Pha thực thi + sai mã giả `HasRodataLoad`, lệch kiến trúc 9 gói `a5a9096` & sai vị trí `--audit-clean-tables`, đánh đồng `fStakes` với `callFStakes`, bất nhất miền `Addr`/`CircleRange`/độ phức tạp ở Chương 3, gán nhầm `4` ca `SKIPPED_BASELINE_CLEAN` thành "không dựng được đồ thị". |
| **Major** (`M-01`–`M-10`) | **10** | Thiếu sơ đồ TikZ luồng 5 lượt (Mục 4.1.2) và sơ đồ kiến trúc Hexagonal 9 gói (Mục 4.1.3), thiếu trace cụ thể của 1 điểm nhảy C thật đi qua `EvalStage3 -> ScanTable`, thiếu giải thích cơ chế `ResolveStartAddr` (độ lệch âm), 4 hướng rẽ `LocalGuardDetector`, chính sách `shouldRetryWithRawPcode` + `unwrapJalrLsbMask`, khoảng nhảy mẫu số trong Chương 4 (`133->127`, `1,642->2,315`, `299->295/297`), thiếu bảng 1-byte/RV32C ở đầu Chương 3, trùng lặp gây lệch giữa Chương 3 và 4, lệch tên đề tài trên bìa & thông tin giữ chỗ. |
| **Minor** (`m-01`–`m-09`) | **9** | Quá tải nhãn `"Tầng 1/2/3"` và `(T1)/(T2)/(T3)`, thiếu mục từ viết tắt & lỗi typo `RPA`, sót vài vi phạm `R08`/`R10`/`R13`/`R17`/`R18`/`R19`/`DE-09`, lệch quy ước dấu thập phân/hàng nghìn (`,` vs `.`), lệch tên trình biên dịch/distro WSL giữa Chương 2 và 4, đồng nhất chính tả (`SLEIGH`/`Sleigh`, `decompiler`/`bộ dịch ngược`), câu chạy dài ở Abstract tiếng Anh. |

---

## PHẦN 1: CRITICAL — Gây hiểu nhầm kỹ thuật / Lệch mã nguồn / Mâu thuẫn số liệu

### C-01. Lỗi số học hex nhân đôi `+ 4` trong phương trình biểu diễn phản ví dụ trọng tâm `T3_nested`
- **Vị trí:** `research/reports/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex:363, 366`
- **Trích dẫn / Lỗi:**
  - L363: `v_{target} = \phi(\phi(0\text{x5c}, 0\text{x7c}) + 4, \ 0\text{x100a0} - 0\text{x10004}) + 0\text{x10004}`
  - L366: *"$\phi(0\text{x5c}, 0\text{x7c}) + 4 = \{0\text{x60}, 0\text{x80}\}$, cộng mốc $0\text{x10004}$ được $\{0\text{x10060}, 0\text{x10080}\}$..."*
- **Vì sao phản biện sẽ bắt bẻ ngay:**
  - Phép cộng `0x60 + 0x10004` bằng **`0x10064`** (và `0x80 + 0x10004 = 0x10084`), **không phải** `0x10060` và `0x10080`!
  - Đối chiếu trực tiếp với Listing 4.2 ngay bên dưới (`4_Ket_qua_thuc_nghiem.tex:376-377`: `iVar1 = (param_2 == 0) ? 0x5c : 0x7c; UNRECOVERED_JUMPTABLE = (code *)(iVar1 + 0x10004);`) và dump High P-code gốc (`benchmark/reference/ghidra-12.1.4/T3_nested.elf.dump.txt:89-100`): Ghidra đã gộp sẵn `0x10000 + 4` thành hằng `0x10004` (`0x5c + 0x10004 = 0x10060`, `0x7c + 0x10004 = 0x10080`), còn nhánh ngoài là hằng `0x100a0` (`PTRSUB(0x0, 0x100a0)`). Phương trình L363 đã cộng `+ 4` hai lần!
- **Đề xuất sửa tối thiểu:**
  - Sửa L363 thành đúng đồ thị High P-code SSA:
    `v_{target} = \phi\big(\phi(0\text{x5c}, 0\text{x7c}) + 0\text{x10004}, \; 0\text{x100a0}\big)`
    *(có thể chú thích 1 câu rằng ở mã máy gốc hằng `0x10000` và lệnh `addi t0, t0, 4` đã được Ghidra gộp thành `+ 0x10004`)*.
  - Sửa L366 thành: *"$\phi(0\text{x5c}, 0\text{x7c}) = \{0\text{x5c}, 0\text{x7c}\}$, cộng mốc gộp $0\text{x10004}$ được $\{0\text{x10060}, 0\text{x10080}\}$, rồi hợp với nhánh ngoài $\{0\text{x100a0}\}$..."*

---

### C-02. Mâu thuẫn giữa Chương 2, Chương 4 và dump thực nghiệm Ghidra 12.1.4 trên `T1_phi2`, kèm lỗi cộng cột Recall ở Bảng 4.4
- **Vị trí:** `research/reports/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex:328-354` (Bảng 4.4), `2_Khao_sat.tex:216-232, 250` (Bảng 2.3), `6_Ket_luan.tex:57` (Bảng 6.1)
- **Trích dẫn / Lỗi:**
  1. **Mâu thuẫn trực diện về `T1_phi2`:**
     - `2_Khao_sat.tex:250` khẳng định: *"Tại các fixture `T1_phi2`, `T2_phi3` và `T4_phi3_affine`, log của Ghidra vẫn xuất hiện cảnh báo `Too many branches` và bộ decompiler thực hiện hạ cấp toán tử từ `BRANCHIND` thành `CALLIND`."*
     - Bằng chứng gốc `benchmark/reference/ghidra-12.1.4/T1_phi2.elf.dump.txt:55-57,69` và `research/evidence/evaluations/evaluator_results_12.1.4.json:22-24` **xác nhận điều này**: Ghidra 12.1.4 thực sự giáng cấp `T1_phi2` thành `CALLIND` với cảnh báo `Too many branches` / `Treating indirect jump as call` (dù ProgramDB có 2/2 tham chiếu `COMPUTED_JUMP`).
     - Trái lại, Bảng 4.4 (`4_Ket_qua_thuc_nghiem.tex:330`) ghi `T1_phi2 (T1) | BRANCHIND: 2/2 | PASS` (kế thừa sai lệch từ báo cáo cũ `BANG_DIEM_CO_SO_GHIDRA_BASELINE.md:33`).
  2. **Trộn lẫn hai tầng dữ liệu trong cùng một cột và sai phép cộng tổng cột:**
     - Ở Cột 3 Bảng 4.4 (`Ghidra 12.1.4 mặc định`), các dòng `T2_phi3`, `T4_phi3_affine`, `T6_dual_table`, `C1_nested_sw` ghi `CALLIND: 0/3` / `0/4` (đếm số đích CFG của **Decompiler** — tức `0` do bị giáng cấp `CALLIND`, dù ProgramDB tìm đủ `3/3`, `3/3`, `4/4`, `3/3`).
     - Trong khi đó, ngay cùng cột đó, `T3_nested` và `S3_nested_asm` lại ghi `CALLIND: 2/3 (thiếu 0x10060)` (đếm số đích của **ProgramDB**, dù Decompiler cũng giáng cấp thành `CALLIND` = `0/3` nhánh switch!).
     - Hệ quả: nếu hội đồng cộng các phân số ghi trong Cột 3 (`3+2+0+2+0+2+0+2+0`), tổng ra **`11/26`**, mâu thuẫn thẳng với dòng tổng hợp L353 ghi **`Recall: 7/26 (26.9%)`** (chỉ cộng `T0(3) + T1(2) + T5(2)`).
     - Đồng thời, đối chiếu Bảng 2.3 (`T2_phi3` = `3/3`, `T4_phi3_affine` = `3/3`, `\checkmark`) với Bảng 4.4 (`T2_phi3` = `0/3`, `T4_phi3_affine` = `0/3`), người đọc lạnh sẽ tưởng tác giả tự mâu thuẫn kết quả đo giữa Chương 2 và Chương 4.
     - Ngoài ra, chỉ số `Đạt mục tiêu: 3/12 (25.0%)` quy 3 ca từ chối `T7_unknown`, `T8_unsafe_mem`, `T9_set_limit` vào nhóm Ghidra "thất bại", trong khi với `T7`/`T8` Ghidra không tạo cạnh giả (chỉ từ chối bị động qua `CALLIND`).
- **Đề xuất sửa tối thiểu:**
  - Tách Cột 3 của Bảng 4.4 thành 2 cột con tường minh: **ProgramDB (`COMPUTED_JUMP`)** (`24/26 = 92.3%`, thiếu đúng `0x10060` ở `T3_nested` và `S3_nested_asm`) và **Decompiler (`BRANCHIND` sạch)** — đối chiếu lại đúng dump `benchmark/reference/ghidra-12.1.4/*.dump.txt` (nếu giữ đúng dump 12.1.4 thì `T1_phi2` là `2/2` ở ProgramDB nhưng `CALLIND (0/2)` ở Decompiler, tức Decompiler sạch là **`2/9` ca hữu hạn = `5/26` đích (`19.2%`)** gồm `T0_table` và `T5_phi_table`; cần kiểm tra lại xem có artifact khác của `T1_phi2` hay cập nhật nhất quán ở cả Bảng 4.4 lẫn Bảng 6.1 L57).
  - Bổ sung chú thích rõ ở tiêu đề Bảng 2.3 rằng Bảng 2.3 đo tầng **tham chiếu ProgramDB (`COMPUTED_JUMP`)**, còn Mục 2.5 đoạn cuối & Bảng 4.4 phân tách thêm tầng **Decompiler CFG**.

---

### C-03. Điều kiện lọc lệnh nhảy máy `rd = x0 ∧ rs1 ∉ {x1, x5}` loại trừ nhầm toàn bộ lệnh `jr t0` của bộ kiểm thử
- **Vị trí:** `research/reports/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex:22, 113`
- **Trích dẫn / Lỗi:**
  - L22: *"quét các lệnh \texttt{jalr} nội hàm ($rd = x0 \land rs1 \notin \{x1, x5\}$)"*
  - L113: `\text{Instr} = \texttt{jalr} \quad \land \quad rd = x0 \quad \land \quad rs1 \notin \{x1, x5\}`
- **Vì sao phản biện sẽ bắt bẻ ngay:**
  - Trong quy ước ABI RISC-V (chính Bảng 3.1 `3_Cong_nghe.tex:172` đã ghi), **`x5` chính là thanh ghi tạm `t0`**!
  - Toàn bộ các ca kiểm thử cốt lõi (`T0_table`, `T1_phi2`, `T2_phi3`, `T3_nested`, `T4_phi3_affine`, `T5_phi_table`, `T6_dual_table`, `T7_unknown`, `T9_set_limit`, `C1_nested_switch`) đều sử dụng lệnh **`jr t0`** $\equiv$ **`jalr x0, 0(x5)`** (`rs1 = x5`)! Nếu lọc theo L113 thì chính hệ thống sẽ bỏ qua `T3_nested`!
  - Hơn nữa, L113 mâu thuẫn ngay với dòng L108 ở phía trên 5 dòng (*"Khi $rd = x0$ và $rs1 \ne x1$"*), mâu thuẫn với `3_Cong_nghe.tex:240` (*"$rd = x0$ và $rs_1 \ne x_1$"*), và khác với mã nguồn thật `RV32IBPARecoveryPlugin.java:1028` (lọc bằng `hasRawBranchInd(ins) && !isDirectAuipcJr(ins)`, bao gồm cả lệnh nén `c.jr` và không hề loại `rs1 = x5`).
  - *(Ghi chú gốc rễ: sự nhầm lẫn phát sinh do `rd ∈ {x1, x5}` là điều kiện của lời gọi `CALLIND`, không phải điều kiện loại `rs1` cho `BRANCHIND`.)*
- **Đề xuất sửa tối thiểu:**
  - Sửa L22 và L113 thành điều kiện thực tế: lệnh nâng thành toán tử thô `BRANCHIND` (`jalr`/`c.jr` với $rd = x0 \land rs1 \ne x1$) và không phải cặp nhảy trực tiếp xa `auipc + jr` (`hasRawBranchInd(ins) && !isDirectAuipcJr(ins)`).

---

### C-04. Sai ngữ nghĩa toán tử `PTRSUB` trong phương trình hàm chuyển trạng thái Chương 4
- **Vị trí:** `research/reports/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex:210`
- **Trích dẫn / Lỗi:**
  `\mathcal{E}(\text{INT\_SUB/PTRSUB}) &= \{ (a - b) \ \& \ \text{mask} \mid a \in S_1, b \in S_2 \}`
- **Vì sao phản biện sẽ bắt bẻ ngay:**
  - Trong đặc tả Ghidra P-code, `PTRSUB(base, offset)` là **Pointer Subcomponent** (tính địa chỉ trường/phần tử con: **`a + b`**), **tuyệt đối không phải phép trừ con trỏ**!
  - Trong mã nguồn `project/src/main/java/riscv/recovery/domain/pipeline/solver/FiniteSetEvaluator.java:630-631`:
    ```java
    case "INT_ADD", "PTRSUB" -> a + b;
    case "INT_SUB" -> a - b;
    ```
  - Ngay trong dump `T3_nested.elf.dump.txt:96`, Ghidra biểu diễn hằng địa chỉ `0x100a0` bằng `PTRSUB (const, 0x0, 4), (const, 0x100a0, 4)` — nếu tính `a - b` sẽ ra `0xFFFEFF60` (sai hoàn toàn).
- **Đề xuất sửa tối thiểu:**
  - Đổi L209–210 thành:
    `\mathcal{E}(\text{INT\_ADD/PTRSUB}) &= \{ (a + b) \ \& \ \text{mask} \mid a \in S_1, b \in S_2 \}`
    `\mathcal{E}(\text{INT\_SUB}) &= \{ (a - b) \ \& \ \text{mask} \mid a \in S_1, b \in S_2 \}`

---

### C-05. Hiểu sai toán tử Ghidra `INDIRECT`, thiếu 2 toán tử hỗ trợ và ghi nhầm `UNSUPPORTED_SUBPIECE` trong bộ giải mới
- **Vị trí:** `research/reports/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex:171-177, 285`, `5_Giai_phap_dong_gop.tex:55`
- **Trích dẫn / Lỗi:**
  1. `4_Ket_qua_thuc_nghiem.tex:177`: *"Các toán tử ngoài phạm vi an toàn như lời gọi hàm (\texttt{CALL}), **nhảy gián tiếp lồng (\texttt{INDIRECT})**..."* — **Sai kiến thức Ghidra IR!** Toán tử `CPUI_INDIRECT` trong Ghidra High P-code SSA **không phải** lệnh nhảy gián tiếp lồng, mà là **toán tử giả mô hình hóa tác dụng phụ / khả năng bị ghi đè gián tiếp** (*indirect side-effect / aliasing*) lên thanh ghi hoặc ô nhớ đi qua một lệnh `CALL` hay `STORE`.
  2. `4_Ket_qua_thuc_nghiem.tex:173-175`: Chỉ liệt kê 18 toán tử, bỏ sót **`INT_EQUAL`** và **`INT_NOTEQUAL`** vốn nằm trong `FiniteSetEvaluator.SUPPORTED_OPS` (tổng 20 toán tử, `FiniteSetEvaluator.java:30-37`).
  3. `4_Ket_qua_thuc_nghiem.tex:285` (Bảng 4.3) và `5_Giai_phap_dong_gop.tex:55`: Liệt kê `UNSUPPORTED_SUBPIECE` là mã từ chối của *bộ đánh giá kết hợp ba chặng*, nhưng `SUBPIECE` **đã được hỗ trợ** (chính L173, L201 và `FiniteSetEvaluator.java:37,207,647` xác nhận). Mã `UNSUPPORTED_SUBPIECE` chỉ tồn tại trong kết quả khảo sát nguyên mẫu v1 (Bảng 4.8 L554).
- **Đề xuất sửa tối thiểu:**
  - Sửa L177 thành *"toán tử mô hình hóa tác dụng phụ gián tiếp qua lời gọi hoặc ghi bộ nhớ (`INDIRECT`)"*.
  - Bổ sung `INT_EQUAL`, `INT_NOTEQUAL` vào L174 (nêu rõ đủ 20 toán tử hỗ trợ).
  - Xóa `UNSUPPORTED_SUBPIECE` khỏi Bảng 4.3 (`4_Ket_qua_thuc_nghiem.tex:285`) và `5_Giai_phap_dong_gop.tex:55` (chỉ giữ ở Bảng 4.8 lịch sử nguyên mẫu ban đầu).

---

### C-06. Trùng nhãn "Chặng 1" (3 Chặng dữ liệu xuôi vs 2 Pha thực thi ngược) và lệch điều kiện `HasRodataLoad(G)` trong Thuật toán 3.1 *(Gồm Mục 1 của người dùng + phát hiện mới)*
- **Vị trí:** `research/reports/DoAn_Report/Chuong/3_Cong_nghe.tex:803-849` (`alg:hybrid_3stage`), `3_Cong_nghe.tex:711` (Bảng 3.3), `0_4_Tom_tat_noi_dung_English.tex:10`, `5_Giai_phap_dong_gop.tex:20`, `6_Ket_luan.tex:18`
- **Trích dẫn / Lỗi:**
  1. **Trùng lặp khái niệm Chặng vs Pha (đã xác nhận từ góp ý người dùng + mở rộng ra toàn luận văn):**
     - Mục 3.7.5 (`3_Cong_nghe.tex:690-692`) định nghĩa 3 chặng theo chiều xuôi luồng dữ liệu: **Chặng 1 ($C_1$)** = tính chỉ số động trước `LOAD`, **Chặng 2 ($C_2$)** = đọc bảng `.rodata`, **Chặng 3 ($C_3$)** = phép biến đổi độ lệch mã lệnh sau `LOAD`.
     - Nhưng tại `alg:hybrid_3stage` L808, chú thích lại viết `\tcp*{Chặng 1: Thử giải tập hữu hạn chính xác trước}`, ngay dưới L824 lại gọi `EvalStage3` (Chặng 3) rồi L827 mới gọi `ScanTable` (Chặng 2)! Lỗi trộn nhãn tương tự cũng xuất hiện ở:
       - `3_Cong_nghe.tex:711` (Bảng 3.3, Nhóm 2a): *"được giải trực tiếp bằng tập hữu hạn ở Chặng 1"* (phải là *Pha 1 — nhánh giải chính xác*);
       - `0_4_Tom_tat_noi_dung_English.tex:10`: *"Stage 1 applies exact-first finite-set evaluation and falls back to block-cutting at LOAD"*;
       - `5_Giai_phap_dong_gop.tex:20` & `6_Ket_luan.tex:18`: *"bị từ chối ở Chặng 1"*.
     - Hơn nữa, một người đọc lần đầu thấy `EvalStage3` chạy **trước** `ScanTable` (Chặng 3 trước Chặng 2!) mà không được giải thích *tại sao* thứ tự chạy lại đảo ngược so với sơ đồ Hình 3.1 (`Chặng 1 -> Chặng 2 -> Chặng 3`).
  2. **Lệch mã nguồn ở dòng 814 (`alg:hybrid_3stage`) và văn xuôi L848:**
     - Mã giả L814 viết: `\If{\textit{err} \notin \text{FallbackReasons} \textbf{or} \neg\,\textsc{HasRodataLoad}(G)}` (và L848: *"và lát cắt có chứa nút đọc `LOAD` trên `.rodata`"*).
     - Thực tế trong **cả Java lẫn Python** (`FiniteSetEvaluator.java:89, 394-402` và `finite_set.py:900-903`), **không tồn tại** hàm quét trước `HasRodataLoad(G)`! Điều kiện gác cổng thực sự là `canActivateTableFallback(graph)`: đồ thị phải có `localGuard != null` **hoặc** `oracleContext` có `validTextRanges` khác rỗng hay khoảng biên hàm `[prevFuncEntry, nextFuncEntry)` hợp lệ. Việc xác nhận có nút `LOAD` trỏ vào `.rodata` hay không chỉ xảy ra *bên trong* quá trình lần ngược `evalStage3` và `TablePointerExtractor.extract` (nếu không gặp `LOAD`, `evalStage3` ném lại `origErr`; nếu gốc con trỏ không thuộc `.rodata`, `TablePointerExtractor` ném `UNSAFE_MEMORY_LOAD`).
- **Đề xuất sửa tối thiểu:**
  - Tại `alg:hybrid_3stage` L808–812: đổi chú thích thành **Pha 1** (*Thử giải tập hữu hạn chính xác `ExactVisit`*) và **Pha 2** (*Dự phòng cắt khối theo chiều ngược: `EvalStage3` $\to$ `ScanTable`*).
  - Bổ sung 3–4 câu ngay sau `alg:hybrid_3stage` tách bạch rõ: (a) **3 chặng cấu trúc luồng dữ liệu theo chiều xuôi** ($C_1$ chỉ số động $\to C_2$ nạp bảng `.rodata` $\to C_3$ chiếu độ lệch mã lệnh) với **2 pha thực thi theo chiều ngược** (`try ExactVisit` vs `catch -> EvalStage3 -> ScanTable`); (b) giải thích vì bộ đánh giá duyệt **ngược** từ nút gốc `G.root` (đích nhảy `BRANCHIND`) về nút `LOAD`, nó gặp các phép toán của Chặng 3 trước, dồn chúng thành hàm chiếu một biến `P` (`Stage3Projection`), rồi truyền `P` vào `ScanTable` (Chặng 2) để chiếu và sàng lọc biên hàm trực tuyến cho từng ô `.rodata` ngay trong vòng quét.
  - Sửa `\neg\,\textsc{HasRodataLoad}(G)` (L814) thành `\neg\,\textsc{CanActivateFallback}(G)` (kiểm tra có `localGuard` hoặc `oracleContext` hợp lệ), và đồng bộ văn xuôi L848, Bảng 3.3 L711, Abstract tiếng Anh L10 và Chương 5–6.

---

### C-07. Lệch kiến trúc mã nguồn sau refactor `a5a9096` (Bảng 4.2) và sai thứ tự thực thi Pha A–E (`--audit-clean-tables`) *(Gồm Mục 2 & 3 của người dùng + phát hiện mới)*
- **Vị trí:** `research/reports/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex:19-52` (Mục 4.1.2 & Bảng 4.1), `4_Ket_qua_thuc_nghiem.tex:54-92` (Mục 4.1.3 & Bảng 4.2)
- **Trích dẫn / Lỗi:**
  1. **Sai vị trí thực thi `--audit-clean-tables` và thiếu tên Pha E:**
     - `4_Ket_qua_thuc_nghiem.tex:22` (và Bảng 4.1 L41) mô tả `--audit-clean-tables` chạy ngay trong **Pha A**. Điều này **bất khả thi về mặt phụ thuộc dữ liệu và sai so với mã nguồn**: `DualStakingIndex` chỉ được thu thập **một lần sau Pha C** (`RV32IBPARecoveryPlugin.java:1108`), và lượt kiểm toán chỉ đọc `--audit-clean-tables` thực chất chạy **sau Pha C, trước Pha D** (`RV32IBPARecoveryPlugin.java:1118-1149`).
     - Mục 4.1.2 L25 gộp việc dựng `DualStakingIndex` vào Pha D, còn bước giải cốt lõi (L26) không đánh nhãn **Pha E** (trong khi Bảng 4.1 tách thành "Đánh giá" và "Lượt 2"), lệch với quy ước 5 lượt `Pass A -> E` trong `RV32IBPARecoveryPlugin.java` và `docs/architecture/orchestrator.md`.
  2. **Bảng 4.2 (`tab:arch_code_mapping`, L69–92) lỗi thời so với cấu trúc 9 gói Hexagonal sau commit `a5a9096`:**
     - Liệt kê tên lớp phẳng, thiếu đường dẫn package `riscv.recovery.domain.*` và `riscv.recovery.adapter.*`.
     - **Bỏ sót hoàn toàn** lớp `InMemoryRodata` (`riscv.recovery.adapter.memory`), 6 lớp dữ liệu cốt lõi trong `domain.model` (`OracleContext`, `LocalGuard`, `EvaluationResult`, `EvaluationStatus`, `RefuseException`, `JumpTableAuditResult`), phương thức cổng `RodataMemory.empty()` (tách `solver` khỏi `adapter.memory`), và chữ ký đã tinh gọn `JumpTableDeferral.shouldAcceptInfraCleanSite(boolean, ...)` (tách `audit` khỏi `adapter.io.RecoveryOptions.Mode`).
     - Xếp ngang hàng các inner class/nested record (`SiteTelemetry` trong `RecoveryReport`, `GhidraVarnodeAdapter` là `private static` trong `HighPcodeGraphBuilder`, `GhidraRodataMemory` là `private final` trong `RV32IBPARecoveryPlugin`) với top-level public classes mà không ghi rõ quan hệ chứa.
- **Đề xuất sửa tối thiểu:**
  - Chỉnh lại Mục 4.1.2 & Bảng 4.1 theo đúng 5 lượt thực tế: **Pha A** (chụp trạng thái nền, bỏ qua bảng sạch `SKIPPED_BASELINE_CLEAN`) $\to$ **Pha B** (giải mã bù `.text`) $\to$ **Pha C** (khoanh hàm điểm mồ côi + dựng `DualStakingIndex` một lần + tùy chọn kiểm toán chỉ đọc `--audit-clean-tables`) $\to$ **Pha D** (dịch ngược lại + rẽ nhánh `--mode=infra-only` hoặc kiểm duyệt `callFStakes` ở `--mode=full`) $\to$ **Pha E** (bộ giải 3 chặng cho điểm tồn đọng & mồ côi với dự phòng High $\to$ Raw P-code, ghi đè giao tác và dịch ngược Lượt 2).
  - Cập nhật toàn bộ Bảng 4.2 theo đúng 9 gói con Hexagonal (`domain.*` và `adapter.*`) kèm `RV32IBPARecoveryPlugin` như bản mẫu chuẩn ở **Phụ lục A** cuối báo cáo này.

---

### C-08. Đánh đồng hai tập mốc biên hàm (`fStakes` vs `callFStakes`) và mô tả sai điều kiện biên `CROSS_FUNCTION_TARGET`
- **Vị trí:** `3_Cong_nghe.tex:762, 794, 901, 931`, `4_Ket_qua_thuc_nghiem.tex:25, 64, 254, 279, 303, 662`, `5_Giai_phap_dong_gop.tex:86`
- **Trích dẫn / Lỗi:**
  1. **Đánh đồng `fStakes` với `callFStakes`:**
     - Văn bản nhiều lần khẳng định tập mốc biên hàm $\mathcal{F}$ được dựng *thuần túy từ chứng cứ lệnh gọi mã máy* (`JAL rd!=0`, `C.JAL`, `AUIPC+JALR`) và *"tách biệt khỏi ranh giới hàm do trình quản lý hàm của Ghidra suy luận ra"* (`3_Cong_nghe.tex:931`, `5_Giai_phap_dong_gop.tex:86`).
     - Kiểm tra mã nguồn (`GhidraDualStakingCollector.java:58-95,140-142`, `DualStakingIndex.java:20-21,70-81`, `RV32IBPARecoveryPlugin.java:883,1126,1201`) cho thấy hệ thống thực tế duy trì **hai tập mốc biên hàm tách biệt**:
       - $\mathcal{F}_{\text{all}}$ (`fStakes`): hợp của biên khối `.text`, **các điểm vào hàm từ `FunctionManager`**, và đích gọi trực tiếp của Ghidra $\to$ dùng qua `buildContextForSite()` cho **Pha E (bộ giải)** và **`--audit-clean-tables`**.
       - $\mathcal{F}_{\text{call}}$ (`callFStakes`): **chỉ** gồm biên khối `.text` và đích gọi chứng minh từ mã máy qua `CallStakeScanner` (`JAL rd!=0`, `C.JAL`, cặp liền kề `AUIPC + JALR ra` với `rd = x1`) $\to$ dùng riêng qua `buildCallStakedContextForSite()` cho **lượt kiểm duyệt Pha D** để tránh lỗi phân mảnh hàm của `FunctionManager` (bẫy `DE-12`).
     - Nếu phản biện mở `GhidraDualStakingCollector.java:87` thấy dòng `for (Function func : fm.getFunctions(true))` đưa vào `fStakes`, khẳng định "$\mathcal{F}$ tách biệt hoàn toàn khỏi `FunctionManager`" sẽ bị bắt lỗi lệch code!
  2. **Sai ranh giới nửa mở cho `CROSS_FUNCTION_TARGET` tại `4_Ket_qua_thuc_nghiem.tex:279`:**
     - Bảng 4.3 L279 ghi: `CROSS_FUNCTION_TARGET` kích hoạt khi *"Đích thuộc bảng có cận cục bộ nhưng rơi ngoài khoảng $[\text{prevFuncEntry}, \text{nextFuncEntry})$"* — điều này hàm ý khi $t = \text{nextFuncEntry}$ cũng ném `CROSS_FUNCTION_TARGET`!
     - Thực tế trong `FiniteSetEvaluator.java:584-592` (và khớp với `alg:boundary_oracle` L882-888): nhánh `if (target == next) return TargetVerdict.SKIP;` chạy **trước** kiểm tra `guarded`, nên `CROSS_FUNCTION_TARGET` chỉ ném khi $t < \text{prevFuncEntry} \lor t > \text{nextFuncEntry}$!
     - Ngược lại, trong `JumpTableAuditor.java:51` (dùng ở Pha D và `--audit-clean-tables`), điều kiện lại là nửa mở nghiêm ngặt (`target < prev || target >= next`, tức `target == next` bị coi là cạnh vượt biên). Sự khác biệt có chủ đích giữa `ScanTable` (`SKIP` lỗ trống `.L_unreachable`) và `JumpTableAuditor` (kiểm tra nửa mở trên bảng Ghidra đã dựng) chưa hề được giải thích.
- **Đề xuất sửa tối thiểu:**
  - Phân biệt rõ hai ký hiệu $\mathcal{F}$ (tập mốc biên hàm tổng hợp dùng ở Pha E và kiểm toán mặc định) và $\mathcal{F}_{\text{call}}$ (tập mốc lệnh gọi thuần mã máy dùng riêng cho kiểm duyệt Pha D, tránh băm nhỏ hàm bởi `FunctionManager`). Nêu rõ `AUIPC+JALR` trong `CallStakeScanner` kiểm tra cụ thể `rd = ra (x1)`.
  - Sửa `4_Ket_qua_thuc_nghiem.tex:279` thành "$t < \text{prevFuncEntry}$ hoặc $t > \text{nextFuncEntry}$ (trường hợp $t = \text{nextFuncEntry}$ được bỏ qua như lỗ trống không tới được)", và thêm 1 câu giải thích vì sao `JumpTableAuditor` dùng khoảng nửa mở nghiêm ngặt $[\text{prevFuncEntry}, \text{nextFuncEntry})$.

---

### C-09. Ba điểm chưa chặt về hình thức toán học ở Mục 3.7 (`CircleRange`, độ phức tạp Bảng 3.2, miền $\text{Addr}$ trên nút trung gian)
- **Vị trí:** `research/reports/DoAn_Report/Chuong/3_Cong_nghe.tex:520-523, 628, 653, 678`
- **Trích dẫn / Lỗi:**
  1. **L653 (`CircleRange`):** Khẳng định *"`CircleRange` trừu tượng hóa giá trị bằng một khoảng liên tục duy nhất `[left, right]`... Để biểu diễn `T = {0x10060, 0x10080, 0x100a0}`, `CircleRange` buộc phải dùng một khoảng bao đóng liên tục... chứa tới `65` giá trị địa chỉ."*
     - **Bắt bẻ chuyên môn:** Trong Ghidra C++ (`rangeutil.hh`), `CircleRange` thực tế là **khoảng xoay vòng có bước nhảy** `(left, right, mask, step)` với `step` là lũy thừa của 2! Với địa chỉ căn chỉnh 4 byte, `step=4` chỉ có 17 phần tử; thậm chí trên `{0x10060, 0x10080, 0x100a0}` (cách đều `0x20`), `step=32` chỉ có đúng 3 phần tử! Lý do thực sự khiến `T3_nested` thất bại là giới hạn cấu trúc `JumpBasic2` (`numInput() == 2` / $\phi$-node lồng nhau), còn hạn chế vỏ lồi của `CircleRange` bộc lộ khi khoảng cách giữa các đích **không đồng đều** (ví dụ `{0x10060, 0x1006c, 0x100a0}` buộc `step` tụt về ước chung 4 byte, kéo theo mọi địa chỉ lệnh xen giữa) hoặc khi điều kiện bảo vệ bị tách rời làm khoảng phình thành $[0, 2^{32}-1]$.
  2. **L678 (Bảng 3.2):** Ghi độ phức tạp tính toán của đồ án là *"Tuyến tính theo ngưỡng cấu hình $\mathcal{O}(k_\phi)$ hoặc $\mathcal{O}(k_{\text{table}})$"*.
     - **Bắt bẻ chuyên môn:** Thiếu hẳn số nút tối đa (ngân sách $B = 200$) và mâu thuẫn với L917, L965 (nơi chính luận văn nêu chi phí tổ hợp $\mathcal{O}(k_\phi^2)$ tại phép toán nhị phân)! Độ phức tạp chặn trên chính xác là $\mathcal{O}(B \cdot k_\phi)$ ở pha giải chính xác (nhờ chốt chặn tích Đề-các $\le k_\phi$ trong $\mathcal{O}(1)$ trước khi lặp) và $\mathcal{O}(k_\phi \cdot k_{\text{table}})$ khi hợp tối đa $k_\phi$ con trỏ bảng ở Chặng 2--3.
  3. **L520–523 & L628 (lệch kiểu miền $\mathcal{D}_{target}$ vs $\mathcal{E}_{int}$):** L522 định nghĩa $\text{Addr}$ là tập các địa chỉ đã căn chỉnh `req_align` (2 hoặc 4 byte), rồi L628 yêu cầu mọi nhánh của `MULTIEQUAL` trả về $S_i \in \mathcal{P}_{\le K}(\text{Addr})$. Nhưng các nút trung gian như chỉ số bảng $\phi(0, 1)$ (trong `T5_phi_table`) hay offset 1 byte **không chia hết cho 2 hay 4**! Trong mã nguồn (`FiniteSetEvaluator.java:104-108`), kiểm tra căn chỉnh `req_align` chỉ thực hiện tại **nút gốc cuối cùng** (và khi phân loại đích ở Chặng 3), không áp đặt lên nút trung gian.
- **Đề xuất sửa tối thiểu:**
  - Sửa L653 để thừa nhận `CircleRange` có bước nhảy lũy thừa của 2 (`step`), phân tích nhược điểm vỏ lồi trên tập đích có khoảng cách không đều (ví dụ `{0x10060, 0x1006c, 0x100a0}`) hoặc khi mất biên bảo vệ, và tách rõ nguyên nhân thất bại của `T3_nested` là `JumpBasic2`.
  - Sửa L678 (Bảng 3.2) thành $\mathcal{O}(B \cdot k_\phi)$ ở pha chính xác (với $B \le 200$) và $\mathcal{O}(k_{\text{table}})$ mỗi bảng ở pha quét khối (tối đa $\mathcal{O}(k_\phi \cdot k_{\text{table}})$ khi hợp nhiều bảng).
  - Tại Mục 3.7.3 (L570–635), ghi rõ toàn bộ hàm chuyển trung gian vận hành trên miền số nguyên $\mathcal{E}_{int} : \text{Varnode} \to \mathcal{P}_{\le K}(\mathbb{Z}_{2^{32}}) \cup \{\top, \bot\}$, và điều kiện căn chỉnh $\text{Addr}$ chỉ được kiểm chứng tại kết quả đích cuối cùng.

---

### C-10. Nhầm lẫn `no_graph = 4` ở Bảng 4.10 thành "4 điểm không dựng được đồ thị" (lây sang Hạn chế Chương 6)
- **Vị trí:** `research/reports/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex:627, 692`, `6_Ket_luan.tex:72`
- **Trích dẫn / Lỗi:**
  - Bảng 4.10 (`4_Ket_qua_thuc_nghiem.tex:627`): `Không dựng được đồ thị | 4 | 0 | 0 | 4`
  - Bảng 4.12 (`4_Ket_qua_thuc_nghiem.tex:692`): `SKIPPED_BASELINE_CLEAN | 4 | lua_switch (2), lua_jumptable (2)... thuộc PARTIAL_PDB ban đầu nhưng không còn cảnh báo ở lượt đầu của kịch bản`
  - `6_Ket_luan.tex:72`: *"...cùng 4 điểm không dựng được đồ thị và 4 điểm bị chặn do đích vượt biên hàm..."*
- **Vì sao phản biện sẽ bắt bẻ ngay:**
  - Cộng kiểm chứng từ `ablation_summary.json:48-78, 138-145`:
    - `cleaned_by_infra` = `127` (đầy đủ `127`).
    - `high_pcode` = `53` (`17` đầy đủ + `7` có đích chưa sạch Lượt 2 + `29` từ chối gồm `15 UNSUPPORTED_INPUT + 7 UNSAFE_MEMORY_LOAD + 4 CROSS_FUNCTION_TARGET + 3 EMPTY_OR_DEGENERATE_TABLE = 29`).
    - `raw_pcode` = `20` (`16` đầy đủ + `4` có đích chưa sạch Lượt 2 + `0` từ chối). Tổng có đích chưa sạch Lượt 2 = `7 + 4 = 11`.
    - Còn lại đúng **`4` điểm** có `graph_source == null` (`no_graph` trong JSON) **chính là 4 điểm `SKIPPED_BASELINE_CLEAN`** ở Bảng 4.12! Chúng không hề thất bại ở bộ dựng đồ thị, mà đơn giản là bị bỏ qua ngay ở Pha A nên không gửi vào bộ dựng đồ thị!
  - Việc dịch `no_graph` thành *"Không dựng được đồ thị"* rồi trích lại ở Chương 6 như một lỗi của bộ dựng đồ thị là hiểu nhầm nhãn telemetry.
- **Đề xuất sửa tối thiểu:**
  - Đổi nhãn hàng 4 Bảng 4.10 (`4_Ket_qua_thuc_nghiem.tex:627`) thành *"Bỏ qua ở Pha A (`SKIPPED_BASELINE_CLEAN`, không gọi bộ dựng đồ thị)"*.
  - Sửa `6_Ket_luan.tex:72`: thay *"cùng 4 điểm không dựng được đồ thị"* thành *"4 điểm bị bỏ qua ngay ở Pha A do không còn cảnh báo dịch ngược (`SKIPPED_BASELINE_CLEAN`, dù chứa cạnh tràn cần kiểm toán riêng qua `--audit-clean-tables`)"*.

---

## PHẦN 2: MAJOR — Giải thích thiếu / Nhảy cóc logic / Thiếu sơ đồ minh họa

### M-01. Thiếu sơ đồ khối TikZ luồng xử lý 5 lượt (Pass A $\to$ E) tại Mục 4.1.2 *(Mục 2a của người dùng)*
- **Vị trí:** `research/reports/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex:16-52`
- **Vấn đề:** Mục 4.1.2 mô tả một chuỗi điều phối đa nhánh phức tạp (`SKIPPED_BASELINE_CLEAN`, `--audit-clean-tables`, `--mode=infra-only` vs `--mode=full`, `CLEANED_BY_INFRA` vs `INFRA-REJECTED`, dự phòng `High -> Raw P-code`, `RECOVERED_BY_SOLVER` vs `REFUSED`) hoàn toàn bằng chữ và một bảng tĩnh (Bảng 4.1). Người đọc lần đầu rất khó hình dung điểm rẽ nhánh nào dừng sớm và dữ liệu từ Pha C nuôi Pha D/E như thế nào.
- **Đề xuất sửa tối thiểu:** Bổ sung **Hình 4.1 (TikZ flowchart)** cho quy trình 5 lượt Pass A $\to$ E ngay trong Mục 4.1.2, thể hiện đủ các nhánh quyết định theo đặc tả chi tiết ở **Phụ lục B** (đồng bộ `RV32IBPARecoveryPlugin.java:996-1358`).

---

### M-02. Thiếu sơ đồ kiến trúc phân tầng Hexagonal + Pipes-and-Filters tại Mục 4.1.3 *(Mục 2b của người dùng)*
- **Vị trí:** `research/reports/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex:54-92`
- **Vấn đề:** Sau refactor `a5a9096`, điểm mạnh kỹ thuật phần mềm nổi bật nhất của mã nguồn Java là tách sạch lõi thuần Java (`domain.*`, 0% phụ thuộc `ghidra.*` và 0% phụ thuộc `adapter.*`) khỏi tầng adapter Ghidra/I/O/Memory, kết hợp trục ngang 4 bộ lọc (`disasm -> staking -> audit -> solver`). Hiện Mục 4.1.3 không có hình vẽ kiến trúc nào để truyền tải trực quan cấu trúc này.
- **Đề xuất sửa tối thiểu:** Bổ sung **Hình 4.2 (TikZ layered Hexagonal architecture)** trong Mục 4.1.3 theo đúng 9 gói thực tế (`RV32IBPARecoveryPlugin` $\to$ `adapter.{ghidra,memory,io}` $\to$ `domain.{model,port,pipeline.{disasm,staking,audit,solver}}`), nhấn mạnh mũi tên phụ thuộc một chiều vào tầng `domain` và giải thích vì sao cấu trúc này cho phép chạy 62 bài kiểm thử JUnit 5 mà không cần khởi động Ghidra. (Xem khung sơ đồ ở **Phụ lục C**.)

---

### M-03. Thiếu ví dụ vết thực thi cụ thể trên mã C biên dịch thật đi qua Pha 2 (`EvalStage3 -> ScanTable`) *(Mục 2d của người dùng, bổ sung dữ liệu thực)*
- **Vị trí:** `research/reports/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex` (Mục 4.8.1 hoặc Mục 4.10.3)
- **Vấn đề:** Ví dụ giải tay duy nhất trong toàn luận văn là `T3_nested` (Mục 4.8.1), nhưng `T3_nested` chỉ chạy qua **Pha 1 (`ExactVisit`)** trên ca tổng hợp. Người đọc chưa từng thấy một điểm nhảy từ mã C biên dịch thực tế đi xuyên `Pass B/C -> DualStakingIndex -> Pass D [INFRA-REJECTED] -> High -> Raw P-code -> EvalStage3 -> ScanTable` trông như thế nào.
- **Đề xuất sửa tối thiểu:** Chèn một hộp minh họa ngắn (6–8 dòng) ở cuối Mục 4.10.3 (hoặc đầu Mục 4.10.2) sử dụng chính ca thực đã có bằng chứng đầy đủ trong `benchmark/runs/direction-a-ablation-full-v2/logs/mongoose_rv32i_gcc_O2_full.script.log` và `ablation_summary.json:180-348`: điểm nhảy **`0x80010ca0`** trong hàm `modbus_ev_handler` của dự án `mongoose` (`rv32i_gcc_O2`). (Xem bản trace hoàn chỉnh đã xác minh ở **Phụ lục D**.)

---

### M-04. Nhảy cóc logic trong Thuật toán 3.2 (`alg:boundary_oracle`): thiếu giải thích độ lệch âm `ResolveStartAddr`, điều kiện `anchorCard` và thoát vòng đọc `.rodata`
- **Vị trí:** `research/reports/DoAn_Report/Chuong/3_Cong_nghe.tex:861-897`
- **Vấn đề:**
  1. Dòng 865 gọi `ResolveStartAddr(...)` với chú thích ngắn *"Chặn lùi trước gốc bảng"*, nhưng không giải thích **tại sao** con trỏ bảng nhảy lại có độ lệch tĩnh âm (`dispOffset < 0`) và hàm thăm dò hoạt động ra sao.
  2. Dòng 862 thiếu kiểm tra `anchorCard > 1 && maxEntries > kTable / anchorCard` (khi có cận cục bộ, `FiniteSetEvaluator.java:417-419` ném `SET_LIMIT`) và `anchorCard > kTable` (khi không có cận, L421 ném `SET_LIMIT`).
  3. Dòng 871 ghi `raw <- M.ReadEntry(entryAddr, s)` nhưng không nói rõ khi `!guarded` mà chạm cuối `.rodata` (`UNSAFE_MEMORY_LOAD` / `RV32_ALIGNMENT`), mã nguồn (`FiniteSetEvaluator.java:454-461`) dùng `break` để dừng vòng quét an toàn thay vì từ chối cả bảng (chỉ bảng `guarded` mới ném ngoại lệ).
- **Đề xuất sửa tối thiểu:**
  - Thêm 3–4 câu trong đoạn giải thích sau `alg:boundary_oracle` (L897): khi câu lệnh `switch(x)` có nhãn nhỏ nhất khác 0 (ví dụ `case 5..12`), trình biên dịch thường tối ưu `table[x - 5]` thành `(pabBase - 5*stride) + x*stride`, tạo ra `dispOffset < 0` làm `effectiveBase < pabBase`. Nếu không có cận cục bộ, `ResolveStartAddr` thăm dò ô tại `effectiveBase` qua phép chiếu $P$; nếu không ra đích nội hàm hợp lệ thì lùi điểm bắt đầu quét về `pabBase` để tránh đọc rác phía trước bảng.
  - Bổ sung ghi chú ngắn vào L862 (kiểm tra `anchorCard`) và L871 (`catch` $\to$ `break` khi không có cận).

---

### M-05. Thiếu giải thích cơ chế trích xuất cận trên từ 4 dạng lệnh `BLTU`/`BGEU` của bộ dò cận cục bộ
- **Vị trí:** `research/reports/DoAn_Report/Chuong/3_Cong_nghe.tex:899`, `4_Ket_qua_thuc_nghiem.tex:254`
- **Vấn đề:** Luận văn chỉ ghi *"tìm lệnh so sánh rẽ nhánh không dấu (`BLTU` hoặc `BGEU`) trong phạm vi 256 byte"*. Giảng viên chuyên ngành kiến trúc/trình biên dịch sẽ hỏi ngay: làm sao phân biệt được `idx < C` (`upperBound = C`) với `idx <= C` (`upperBound = C + 1`, sinh từ giả lệnh `bgtu idx, C, default` $\equiv$ `bltu C, idx, default`) và tránh nhận nhầm một lệnh `bltu` không liên quan?
- **Đề xuất sửa tối thiểu:** Bổ sung 3 câu trong Mục 3.8.3 (L899) bám sát `LocalGuardDetector.java:256-313`: bộ dò kiểm tra đích rẽ nhánh có nằm trong cửa sổ `(branchAddr, siteAddr]` (nhánh vào dispatch) hay nhảy ra ngoài (nhánh `default`), lần ngược tối đa 64 lệnh (không vượt rào chắn nhảy và xóa thanh ghi *caller-saved* qua `CALL`) để xác định đúng một toán hạng hằng `C` (`LI`/`LUI`/`ADDI`/`MV`), từ đó rút ra `upperBound = C` (cho `bgeu idx, C, default` và `bltu idx, C, dispatch`) hoặc `upperBound = C + 1` (cho `bltu C, idx, default` và `bgeu C, idx, dispatch`), giới hạn dưới `MAX_BOUND = 65536`.

---

### M-06. Thiếu giải thích chính sách `shouldRetryWithRawPcode` và lý do kỹ thuật của `unwrapJalrLsbMask`
- **Vị trí:** `research/reports/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex:146`
- **Vấn đề:** Đoạn L146 chỉ lướt qua việc chuyển sang Raw P-code và bóc mặt nạ xóa bit thấp của `jalr`, bỏ qua hai quyết định thiết kế rất hay trong `RV32IBPARecoveryPlugin.java:830-872`:
  1. Khi High P-code từ chối, **không phải mọi mã từ chối đều được thử lại bằng Raw P-code**: `shouldRetryWithRawPcode()` **cấm thử lại** với `SET_LIMIT` và `UNSAFE_MEMORY_LOAD` (vì đã chứng minh giới hạn an toàn, không được phép nới lỏng bằng Raw P-code), chỉ thử lại với các lỗi do mất ngữ cảnh dịch ngược như `UNSUPPORTED_INDIRECT`, `UNSUPPORTED_INPUT`, `CYCLE`.
  2. Vì sao phải bóc `INT_AND(target, 0xFFFFFFFE)` / `INT_NEGATE(1)` ở gốc đồ thị Raw P-code (`unwrapJalrLsbMask`): bởi `INT_AND` **không** thuộc danh sách phép chiếu hỗ trợ của `evalStage3` (`FiniteSetEvaluator.java:207`), nên nếu giữ nguyên nút `INT_AND` do SLEIGH sinh ra ở gốc thì nhánh dự phòng Chặng 3 sẽ không thể chạm tới nút `LOAD`.
- **Đề xuất sửa tối thiểu:** Bổ sung 1 đoạn ngắn (4–5 dòng) vào cuối Mục 4.2.3 giải thích rõ hai cơ chế trên.

---

### M-07. Các khoảng nhảy về mẫu số và đếm số liệu trong Chương 4, 5, 6 chưa được kết nối tường minh
- **Vị trí:** `4_Ket_qua_thuc_nghiem.tex:501, 507, 573, 591, 604, 652, 660, 672, 692`, `5_Giai_phap_dong_gop.tex:20`, `6_Ket_luan.tex:18`
- **Các chỗ khiến người đọc lạnh bị khựng khi cộng/đối chiếu số:**
  1. **`133` $\to$ `127` `CLEANED_BY_INFRA` (`4_Ket_qua_thuc_nghiem.tex:585, 604, 621`):** Chưa giải thích rõ 6 điểm chênh (`133 - 127 = 6`) chính là 6 vị trí `mongoose` bị Pha D bác bỏ (`INFRA-REJECTED`) để chuyển về bộ giải (nâng số điểm đi vào bộ giải lên `n = 73` = `53` High + `20` Raw).
  2. **Mẫu số `1,386` vs `1,642` (`4_Ket_qua_thuc_nghiem.tex:497, 573, 591`):** Bảng 4.7 có `1,642` điểm nội hàm sạch mặc định, nhưng sang Bảng 4.9 đột ngột xuất hiện `1,182 / 1,386` mà chưa tách `1,642` thành `1,182` (Nhóm 0--1) + `460` (Nhóm 2b/6b sạch) — hoặc nêu `1,386 = 912 (Nhóm 0) + 474 (Nhóm 1)`.
  3. **Mẫu số `2,315` ở `--audit-clean-tables` (`4_Ket_qua_thuc_nghiem.tex:660`):** Lớn hơn `1,642` ở Bảng 4.7 tới `673` bảng mà không giải thích vì sao! *(Lý do thật: `--audit-clean-tables` quét toàn bộ tệp ELF32 gồm cả hàm thư viện chuẩn/CRT, trong khi `1,642` là tập đã lọc DWARF chỉ giữ mã nguồn 9 dự án.)*
  4. **Hàng `BRANCHIND = 8` đạt `0/8` ở Bảng 4.11 (`4_Ket_qua_thuc_nghiem.tex:652`) và `SKIPPED_BASELINE_CLEAN = 4` ở Bảng 4.12 (`L692`):** Chưa giải thích tại sao 8 điểm vốn có mã `BRANCHIND` lại không phục hồi thêm được điểm nào (gồm 4 điểm `PARTIAL_PDB` được Pha A bỏ qua vì không còn cảnh báo dịch ngược và 4 điểm bị từ chối an toàn).
  5. **`299` (Bảng 4.8 L531) vs `295/297` (Mục 4.10.4 L672, L699) trên `lua_jumptable`:** Chưa giải thích `299` = `4` (không PIC) + `295` (`-fPIC`, trên tổng `297` điểm `-fPIC` Nhóm 2b theo `SURVEY_REPORT.md:86`).
  6. **Cộng thiếu 2 điểm ở Chương 5 & 6 và đặt nhầm chú thích ở Bảng 4.7:**
     - `5_Giai_phap_dong_gop.tex:20` và `6_Ket_luan.tex:18` viết *"gồm 168/204 điểm thiếu khung hàm bậc cao và 34/204 điểm bị từ chối..."* — thiếu `2/204` điểm lát cắt không đầy đủ (`168 + 34 = 202 != 204`)!
     - `4_Ket_qua_thuc_nghiem.tex:507` đặt chú thích `"(2 ca lát cắt không đầy đủ)"` ngay trong dòng **Nhóm 2a** của Bảng 4.7, gây hiểu nhầm 2 ca này thuộc Nhóm 2a trong khi Bảng 4.8 L556 xếp chúng vào **Nhóm 0--1** (`168 + 34 + 2 = 204`).
     - `4_Ket_qua_thuc_nghiem.tex:501` nêu `59.07%` và `61.43%` nhưng thiếu phân số gốc (`127/215` và `180/293`).
- **Đề xuất sửa tối thiểu:** Bổ sung 1 câu giải thích ngắn cho từng mẫu số tại đúng vị trí xuất hiện đầu tiên; chuyển chú thích `(2 ca lát cắt không đầy đủ)` khỏi dòng Nhóm 2a sang Nhóm 0--1; thêm `+ 2` ca lát cắt không đầy đủ vào `5_Giai_phap_dong_gop.tex:20` và `6_Ket_luan.tex:18`.

---

### M-08. Độ lệch nền tảng trong Chương 3 (thiếu bảng 1-byte ở 3.2.2, thiếu RV32C ở 3.3.1, chỉ chọn High P-code ở 3.5.4)
- **Vị trí:** `research/reports/DoAn_Report/Chuong/3_Cong_nghe.tex:119-125, 151, 391`
- **Vấn đề:**
  - Mục 3.2.2 (`L119-125`) trình bày bảng offset tương đối chỉ nhắc *"16-bit hoặc 32-bit"* và công thức `ReadHalfWord(... + i * 2)`, bỏ sót hoàn toàn **bảng 8-bit (1 byte)** (`lb`/`lbu` nhân bước nhảy 1 hoặc dịch trái), dù bảng 1 byte dưới GCC `-O2`/`-Os` là động cơ chính ở Mục 3.8 và Chương 4–5.
  - Mục 3.3.1 (`L151`) khẳng định *"Độ dài mọi chỉ lệnh máy cố định chính xác là 32-bit (4 byte) và phải được căn chỉnh trên ranh giới 4 byte"*, chưa giới thiệu ngay mở rộng nén **RV32C / RV32IC** (lệnh 16-bit căn chỉnh 2 byte, `c.jr`, `c.jal`) dù tiêu đề/Tóm tắt/Chương 1 đã nêu `RV32I/RV32IC`.
  - Mục 3.5.4 (`L391`) khẳng định High P-code *"chính là tầng biểu diễn mà đồ án lựa chọn"*, mâu thuẫn với Mục 3.8 và Chương 4 dùng **cả High P-code SSA lẫn Raw P-code dự phòng**.
- **Đề xuất sửa tối thiểu:** Bổ sung 2 câu về bảng độ lệch 1 byte vào Mục 3.2.2; bổ sung 1 ý về mở rộng nén RV32C (16-bit, căn chỉnh 2 byte) ngay sau L151 ở Mục 3.3.1; sửa L391 thành *"làm tầng biểu diễn ưu tiên, kết hợp Raw P-code làm tầng dự phòng khi bộ dịch ngược không dựng được hàm mức cao"*.

---

### M-09. Trùng lặp lớn gây trôi nội dung giữa Chương 3 (`3.7`–`3.8`) và Chương 4 (`4.3`–`4.6`)
- **Vị trí:** `3_Cong_nghe.tex:574-646, 938-963` vs `4_Ket_qua_thuc_nghiem.tex:193-226, 263-288`
- **Vấn đề:** Hai chương lặp lại gần như nguyên văn hệ phương trình hàm chuyển trạng thái (`CONST`, `COPY/CAST/ZEXT`, `INT_SEXT`, `INT_ADD`, `INT_SUB`, `PTRADD`, `MULTIEQUAL`) và cả hai đều có một bảng liệt kê toàn bộ mã từ chối (Bảng 3.5 và Bảng 4.3). Sự trùng lặp này không chỉ làm mạch đọc dài dòng mà còn trực tiếp gây lệch: Bảng 4.3 thiếu 3 mã so với Bảng 3.5 (`INVALID_TABLE_TARGET`, `UNSUPPORTED_LOAD_SIZE`, `EMPTY_NO_REACHABILITY_PROOF`), thừa mã cũ `UNSUPPORTED_SUBPIECE`, và dính lỗi `PTRSUB` (C-04).
- **Đề xuất sửa tối thiểu:** Đặt Chương 3 làm **nguồn chuẩn duy nhất** cho định nghĩa toán học hình thức và Bảng mã từ chối đầy đủ (Bảng 3.5). Tại Chương 4 (Mục 4.4–4.6), rút gọn phần lặp phương trình bằng cách tham chiếu ngược Mục 3.7.3 và Bảng 3.5, tập trung trình bày các chi tiết *hiện thực* chưa có ở Chương 3 (`widthMask`, chốt chặn tích Đề-các $\mathcal{O}(1)$ `guardCartesianSize`, cờ `fromTable`, kiến trúc Hexagonal, sơ đồ 5 lượt và trace thực tế).

---

### M-10. Lệch tên đề tài trên trang bìa và còn sót thông tin giữ chỗ tác giả / giảng viên hướng dẫn
- **Vị trí:** `research/reports/DoAn_Report/Bia.tex:16, 18-19, 32`, `Bia_lot.tex:16, 18-19, 32`, `DoAn.tex:83-84`, `Chuong/0_3_Tom_tat_noi_dung.tex:17`
- **Trích dẫn / Lỗi:**
  - `DoAn.tex:83` và `1_Gioi_thieu.tex:4`: *"Khảo sát và cải thiện phục hồi đích nhảy gián tiếp **nội hàm** trên RISC-V **trong Ghidra** bằng **mô hình phân tích kết hợp khối và** tập giá trị hữu hạn"*
  - `Bia.tex:16` và `Bia_lot.tex:16`: *"Khảo sát và cải thiện phục hồi đích nhảy gián tiếp **cục bộ** trên RISC-V bằng phân tích tập giá trị hữu hạn"* (tên đề tài cũ, thiếu "trong Ghidra" và "mô hình phân tích kết hợp khối"!).
  - Còn nguyên giữ chỗ `NGUYỄN VĂN A`, `a.nv21xxxx@sis.hust.edu.vn`, `TS. Giảng viên Hướng dẫn`.
- **Đề xuất sửa tối thiểu:** Đồng bộ `Bia.tex` và `Bia_lot.tex` dùng trực tiếp `\TITLE` và `\AUTHOR` định nghĩa tại `DoAn.tex`, và điền thông tin thật của sinh viên/GVHD trước khi nộp.

---

## PHẦN 3: MINOR — Diễn đạt / Tiêu đề / Đồng nhất thuật ngữ (`R01`–`R22`)

### m-01. Quá tải nhãn `"Tầng 1 / Tầng 2 / Tầng 3"` và nhãn nhóm `(T1)/(T2)/(T3)` chưa định nghĩa
- **Vị trí:** `3_Cong_nghe.tex:763, 767, 899-901`, `4_Ket_qua_thuc_nghiem.tex:248-254, 328-350, 570`
- **Vấn đề:** Cụm `"Tầng 1 / Tầng 2"` đồng thời chỉ 3 khái niệm khác nhau: (1) cấu hình bóc tách `Tier 1`/`Tier 2` (`R11`), (2) 3 tầng của bộ dò biên bảng, và (3) 2 mức căn chỉnh ngay sát nhau trong cùng Mục 4.6.2 (`L248-254`)! Ngoài ra, Bảng 4.4 (`L328-350`) gắn ký hiệu `(T1)`, `(T2)`, `(T3)` sau tên ca kiểm thử mà không định nghĩa, lại trùng với tên ca `T1_phi2`, `T2_phi3`, `T3_nested`.
- **Đề xuất sửa:** Đổi Mục 4.6.2 L248–252 từ *"hai tầng căn chỉnh"* thành *"hai cấp kiểm tra căn chỉnh (Cấp dữ liệu bảng / Cấp lệnh máy đích)"*; đổi `(T1)/(T2)/(T3)` ở Bảng 4.4 thành `(N1)/(N2)/(N3)` kèm chú thích 1 dòng *(N1: vi mô cơ sở, N2: từ chối an toàn, N3: biên dịch GNU/Clang)*.

---

### m-02. Danh mục từ viết tắt quá mỏng (`Tu_viet_tat.tex`) và lỗi chính tả/thuật ngữ lạ `RPA`, thiếu chú giải `Zicfilp`
- **Vị trí:** `research/reports/DoAn_Report/Tu_viet_tat.tex:1-52`, `Chuong/2_Khao_sat.tex:304, 326`
- **Vấn đề:**
  - `Tu_viet_tat.tex` chỉ có 8 mục (`CFG`, `ISA`, `ELF`, `SSA`, `IR`, `VSA`, `RV32I`, `P-code`), thiếu hàng loạt từ viết tắt xuất hiện thường xuyên: `ABI`, `BPA`, `CFI`, `CRT`, `DAG`, `DF`, `DWARF`, `FSM`, `JOP`, `LE`, `LSB`, `PAB`, `PC`, `PIC`, `PIE`, `RPO`, `RV32IC`/`RV32C`, `SESE`, `SMT`, `VMA`.
  - Bảng 2.4 (`2_Khao_sat.tex:326`) viết `An ninh nhị phân (CFI/RPA)` — từ `RPA` không xuất hiện hay được định nghĩa ở bất kỳ đâu (nghi typo của `JOP`/`ROP` hoặc `Return-Address Protection`).
  - `2_Khao_sat.tex:304` dùng `Zicfilp` (`lpad`) chưa có chú thích mở ngoặc ngắn.
- **Đề xuất sửa:** Bổ sung các từ viết tắt trọng yếu vào `Tu_viet_tat.tex`; sửa `CFI/RPA` ở L326 thành `CFI/JOP`; thêm chú thích cho `Zicfilp` (*phần mở rộng bảo vệ luồng điều khiển cạnh xuôi của RISC-V*).

---

### m-03. Sót vi phạm quy chuẩn `GLOSSARY.md` (`R08`, `R10`, `R13`) và `DEAD_ENDS.md` (`DE-09`)
- **Vị trí:** `Tu_viet_tat.tex:50`, `Chuong/2_Khao_sat.tex:314, 318, 320`
- **Chi tiết:**
  - `Tu_viet_tat.tex:50`: *"trong **khung** dịch ngược Ghidra"* $\to$ vi phạm `R13` (đổi thành *trong **framework** dịch ngược Ghidra*).
  - `2_Khao_sat.tex:314, 318`: *"Hiện trạng **Ghidra gốc**"* $\to$ vi phạm `R08` (đổi thành *Ghidra mặc định (12.1.4)*); *"Giải pháp đề xuất (**BPA / Block Model**)"* $\to$ vi phạm `R10` và `DE-09` (đổi thành *Bộ đánh giá kết hợp ba chặng*).
  - `2_Khao_sat.tex:320`: viết tắt *"trên T3"* và tuyên bố *"Khôi phục đầy đủ 100% các cạnh điều khiển hợp lệ"* chưa giới hạn phạm vi *"trên bộ ca kiểm thử có kiểm soát"* (dễ bị phản biện hỏi vặn so với 78.43% / 96.83% trên mã C thực tế).

---

### m-04. Tiêu đề ghép kiểu `"A và B"`, calque tiếng Anh và nhồi cờ dòng lệnh (`R17`/`R18`)
- **Vị trí:**
  - `2_Khao_sat.tex:267`: `\subsection{Lượng hóa giá trị thực tiễn và bức tranh thực tế của bài toán}` (lặp nghĩa *thực tiễn* / *thực tế*) $\to$ *"Lượng hóa tác động thực tiễn của khoảng trống kỹ thuật"*.
  - `3_Cong_nghe.tex:11`: `\subsection{Khái niệm và định nghĩa hình thức đồ thị dòng điều khiển}` $\to$ *"Định nghĩa hình thức đồ thị dòng điều khiển"*.
  - `3_Cong_nghe.tex:216`: `\subsection{Cơ chế nạp địa chỉ 32-bit và phân định ranh giới ngữ nghĩa}` $\to$ tách rõ hoặc đổi thành *"Cơ chế nạp địa chỉ 32-bit và phân loại lệnh nhảy \texttt{jalr}"*.
  - `3_Cong_nghe.tex:647`: `\subsection{So sánh định lượng và ưu thế so với CircleRange của Ghidra}` (nội dung là so sánh đặc tính định tính, không có thực nghiệm định lượng) $\to$ *"So sánh miền tập đích hữu hạn với \texttt{CircleRange} và VSA"*.
  - `4_Ket_qua_thuc_nghiem.tex:235`: `\section{Giới hạn phân tích, bộ dò biên bảng và cơ chế từ chối an toàn}` $\to$ *"Khoanh biên bảng nhảy và chính sách từ chối an toàn"*.
  - `4_Ket_qua_thuc_nghiem.tex:245`: `\subsection{Tách hai tầng kiểm tra căn chỉnh và bộ dò biên bảng ba tầng}` $\to$ *"Kiểm tra căn chỉnh và bộ dò biên bảng ba tầng"*.
  - `4_Ket_qua_thuc_nghiem.tex:512`: `\subsection{Phân bố theo từng dự án và bốn bức tường kỹ thuật}` (*"bốn bức tường"* là dịch thô *"four walls"*, lệch với *"bốn rào cản kỹ thuật"* ở `3_Cong_nghe.tex:731`) $\to$ *"Phân bố theo dự án và bốn rào cản kỹ thuật"*.
  - `4_Ket_qua_thuc_nghiem.tex:565`: `\section{Thực nghiệm bóc tách hai tầng (\textit{Ablation Study}) và kiểm toán DWARF}` $\to$ bỏ ngoặc tiếng Anh thừa trong tiêu đề.
  - `4_Ket_qua_thuc_nghiem.tex:657`: `\subsection{Kiểm toán bảng nhảy mặc định của Ghidra (\texttt{--audit-clean-tables})}` $\to$ bỏ cờ CLI trong tiêu đề (`R17`), đưa `--audit-clean-tables` xuống thân đoạn.
  - `5_Giai_phap_dong_gop.tex:126`: `\section{Tóm tắt chương}` $\to$ đổi thành `\section{Kết chương}` để đồng nhất với Chương 2, 3 và 4.

---

### m-05. Sót câu meta tự giải thích cấu trúc kiểu AI (`R19`)
- **Vị trí:** `2_Khao_sat.tex:20` (*"Phần này khảo sát..."*), `2_Khao_sat.tex:78` (*"phần này trình bày..."*), `2_Khao_sat.tex:270` (*"phần này phân tích..."*), `3_Cong_nghe.tex:482` (*"Mục này thiết lập..."*), `3_Cong_nghe.tex:731` (*"...trình bày chi tiết dưới đây"*).
- **Đề xuất sửa:** Viết thẳng vào nội dung kỹ thuật bỏ chủ ngữ meta *"Phần này / Mục này"*.

---

### m-06. Không đồng nhất dấu thập phân và dấu phân cách hàng nghìn xuyên suốt bản tiếng Việt
- **Vị trí:**
  - Chuẩn Việt (dấu `.` hàng nghìn, dấu `,` thập phân): `0_3_Tom_tat_noi_dung.tex:12` (`9.896`, `78,43%`, `85,28%`, `96,83%`, `1.342/1.386`, `6,0 ms`).
  - Lẫn lộn ngay trong cùng Chương 2: `2_Khao_sat.tex:273` (`9.896`) nhưng `2_Khao_sat.tex:227, 284, 320` (`0.67`, `66.7%`, `33.3%`).
  - Chuẩn Anh (dấu `,` hàng nghìn, dấu `.` thập phân): toàn bộ `4_Ket_qua_thuc_nghiem.tex`, `5_Giai_phap_dong_gop.tex`, `6_Ket_luan.tex` (`16,124`, `9,896`, `1,342/1,386`, `78.43%`, `6.0 ms`).
- **Đề xuất sửa:** Chọn duy nhất một quy ước (khuyến nghị chuẩn tiếng Việt HUST: `.` phân cách hàng nghìn, `,` dấu thập phân; hoặc thống nhất chuẩn Anh `,`/`.` trên mọi bảng biểu/văn xuôi) và áp dụng toàn bộ từ `0_3` đến Chương 6.

---

### m-07. Lệch thông tin chuỗi công cụ và môi trường WSL giữa Chương 2, Chương 4 và hiện vật tái lập
- **Vị trí:** `2_Khao_sat.tex:245`, `4_Ket_qua_thuc_nghiem.tex:412, 426`
- **Chi tiết:**
  - `2_Khao_sat.tex:245` ghi trình biên dịch là `riscv32-unknown-elf-gcc`, trong khi `4_Ket_qua_thuc_nghiem.tex:426` và hiện vật gốc `research/evidence/evaluations/wsl-toolchain/gcc-commands.json:29,65` đều dùng `/usr/bin/riscv64-unknown-elf-gcc` kèm cờ `-march=rv32i -mabi=ilp32`.
  - `4_Ket_qua_thuc_nghiem.tex:412` ghi `WSL2 (Ubuntu Linux)`, trong khi `gcc-commands.json:7` và `DEAD_ENDS.md` (`DE-06`) ghi phân phối WSL là `kali-linux`.
- **Đề xuất sửa:** Đồng bộ `2_Khao_sat.tex:245` sang `riscv64-unknown-elf-gcc` với `-march=rv32i -mabi=ilp32`, và ghi đúng phân phối Linux WSL2 đã chạy (`Kali Linux` / môi trường Linux WSL2).

---

### m-08. Đồng nhất chính tả thuật ngữ phụ, nhãn bảng và dẫn trước số liệu
- **Vị trí & chi tiết:**
  1. `SLEIGH` (`2_Khao_sat.tex:80-98`) vs `Sleigh` (`3_Cong_nghe.tex:346,389`, `4_Ket_qua_thuc_nghiem.tex:119`) $\to$ chuẩn hóa viết hoa `SLEIGH`.
  2. `decompiler` / `bộ decompiler` (`2_Khao_sat.tex`, `3_Cong_nghe.tex`) vs `bộ dịch ngược` (`R16`, Chương 4–6) $\to$ thống nhất dùng *"bộ dịch ngược"*.
  3. `đồ thị dòng điều khiển` (`Tu_viet_tat.tex`, Ch. 1–3) vs `đồ thị luồng điều khiển` (`0_3`, Ch. 1, 2, 4, 5) $\to$ thống nhất một cụm từ (khuyến nghị *đồ thị dòng điều khiển* khớp `Tu_viet_tat.tex`).
  4. `nhảy đuôi (tail-call)` (`4_Ket_qua_thuc_nghiem.tex:108`) vs `lời gọi đuôi` (`4_Ket_qua_thuc_nghiem.tex:493`, Ch. 5–6) $\to$ thống nhất *lời gọi đuôi (tail-call)*.
  5. Bảng 4.6 (`4_Ket_qua_thuc_nghiem.tex:445-463`): cột `Nhóm ứng dụng` đang in mã `snake_case` nội bộ (`embedded_rtos`, `callback_security`, `parser_compression`, `vm_interpreter`) và cột `Đợt` (`1`/`2`) không được giải thích ở đâu trong Chương 4 $\to$ đổi sang nhãn tiếng Việt dễ đọc và giải thích ngắn (hoặc bỏ cột `Đợt`).
  6. `2_Khao_sat.tex:279` dẫn trước tỷ lệ `204/640` khi chưa giải thích `640` là số điểm nội hàm chưa phục hồi đầy đủ trên tổng `2.282` điểm nội hàm $\to$ thêm mệnh đề mở ngoặc giải thích ngắn kèm dẫn chiếu Bảng 4.7.

---

### m-09. Câu chạy dài ở Abstract tiếng Anh và hoàn thiện mục tham khảo `neat_sas_2026`
- **Vị trí:** `research/reports/DoAn_Report/Chuong/0_4_Tom_tat_noi_dung_English.tex:10`, `Danh_sach_tai_lieu_tham_khao.bib:44-49`
- **Vấn đề:**
  - Câu thứ hai của đoạn 2 trong Abstract tiếng Anh (`0_4_Tom_tat_noi_dung_English.tex:10`) dài **133 từ** với nhiều mệnh đề lồng nhau và dấu chấm phẩy, làm mờ cấu trúc 3 chặng (kèm lỗi trùng nhãn Stage 1/Phase 1 nêu ở C-06).
  - Mục `neat_sas_2026` trong `.bib` dùng `author={Nelson, Tullis and others}` thiếu tên đồng tác giả và số trang/DOI so với chuẩn IEEE của các tài liệu còn lại.
- **Đề xuất sửa:** Tách câu 133 từ thành 3 câu ngắn tách rõ hạ tầng (`Pass B/C + Unified Def-Use Graph`), 2 pha thực thi (`exact-first -> Stage-3 projection + Stage-2 .rodata block scan with 3-tier boundary oracle`), và ghi đè `ProgramDB`. Kiểm tra và bổ sung thông tin xuất bản đầy đủ cho `neat_sas_2026` nếu đã công bố chính thức.

---

## PHỤ LỤC HỖ TRỢ TRIỂN KHAI CHỈNH SỬA (Sẵn dùng cho tác giả / agent biên tập)

### Phụ lục A — Bảng ánh xạ Kiến trúc -- Mã nguồn chuẩn theo 9 gói refactor `a5a9096` (thay thế Bảng 4.2)

| Tầng / Gói (`riscv.recovery.*`) | Vai trò kiến trúc | Thành phần cài đặt chính (23 tệp Java + Entry point + Python đối chứng) |
|---|---|---|
| **Điều phối (default package)** | Điểm vào `GhidraScript`, điều phối Pass A--E, ghi đè `ProgramDB` và kiểm chứng Lượt 2 | `RV32IBPARecoveryPlugin` (chứa nội lớp `GhidraRodataMemory`; các phương thức `runCompensatoryDisassembly()`, `sweepUndefinedRange()`, `frameOrphanSites()`, `walkBackwardToFunctionEntry()`, `evaluateAndRecoverSite()`, `shouldRetryWithRawPcode()`, `unwrapJalrLsbMask()`, `applyJumpTableOverride()`, `verifyPass2Decompile()`) |
| `adapter.io` | Cổng CLI & xuất báo cáo JSON không phụ thuộc ngoài | `RecoveryOptions` (`Mode.FULL`, `Mode.INFRA_ONLY`, `--audit-clean-tables`, `--json-out`), `RecoveryReport` (gồm record lồng `SiteTelemetry`, `CleanTableAuditTelemetry`) |
| `adapter.ghidra` | Adapter duy nhất `import ghidra.*`: thu thập mốc biên, dựng đồ thị P-code, dò cận cục bộ | `GhidraDualStakingCollector`, `HighPcodeGraphBuilder` (chứa nội lớp `GhidraVarnodeAdapter`, giao diện `SsaVarnode`), `RawPcodeGraphBuilder`, `LocalGuardDetector` |
| `adapter.memory` | Adapter mô phỏng bộ nhớ `.rodata` từ ảnh ELF32 phục vụ kiểm thử Java thuần | `InMemoryRodata` (`fromElfBytes()`, kiểm tra `PF_W`/`SHF_WRITE`) |
| `domain.port` *(Java thuần)* | Cổng trừu tượng hóa bộ nhớ chỉ đọc (khóa mô hình bộ nhớ khối ở tầng lõi) | `RodataMemory` (`readEntry(addr, size)`, `isRodataAddr()`, `RodataMemory.empty()`) |
| `domain.model` *(Java thuần)* | Hợp đồng dữ liệu bất biến truyền qua các bộ lọc | `UnifiedGraph`, `OracleContext` (`TextRange`), `LocalGuard`, `EvaluationResult`, `EvaluationStatus`, `RefuseException`, `JumpTableAuditResult` |
| `domain.pipeline.disasm` *(Java thuần)* | Bộ lọc 1 (Pha B): lọc byte đệm và tiền tố lệnh RV32I/RV32C hợp lệ | `RiscvInstructionFilter` (`isValidCandidate()`) |
| `domain.pipeline.staking` *(Java thuần)* | Bộ lọc 2 (Pha C): dựng chỉ mục mốc biên kép $\mathcal{F}$, $\mathcal{F}_{\text{call}}$ và $\mathcal{R}$ | `CallStakeScanner` (`JAL`/`C.JAL`/`AUIPC+JALR ra`), `PabFoldScanner`, `DualStakingIndex` (`buildContextForSite()`, `buildCallStakedContextForSite()`) |
| `domain.pipeline.audit` *(Java thuần)* | Bộ lọc 3 (Pha A, C, D): sàng lọc bảng sạch và kiểm duyệt biên hàm | `JumpTableAuditor` (`audit()`), `JumpTableDeferral` (`shouldDeferCleanSite()`, `shouldAcceptInfraCleanSite(boolean, ...)`) |
| `domain.pipeline.solver` *(Java thuần)* | Bộ lọc 4 (Pha E): bộ đánh giá kết hợp 3 chặng và trích xuất con trỏ bảng | `FiniteSetEvaluator` (`ExactVisit`, `EvalStage3`, `ScanTable`), `TablePointerExtractor`; mô hình đối chứng Python: `finite_set.py` (`BlockMemory`) |

---

### Phụ lục B — Đặc tả Sơ đồ TikZ Luồng thực thi 5 lượt (cho Mục 4.1.2)

Luồng điều khiển chính xác theo `RV32IBPARecoveryPlugin.java:996-1358` để dựng hình TikZ:
1. **Pass A (Baseline Snapshot):** Quét lệnh `BRANCHIND` (bỏ cặp `auipc + jr`), dịch ngược lượt đầu $\to$ nhánh `sạch` ghi **`SKIPPED_BASELINE_CLEAN`**; nhánh `chưa sạch / mồ côi` chuyển tiếp.
2. **Pass B (Giải mã bù `.text`):** Quét các khoảng chưa định nghĩa trong `.text`, lọc qua `RiscvInstructionFilter`, chạy `DisassembleCommand` (tắt auto-analysis) $\to$ phát hiện thêm các điểm `orphan_disassembled`.
3. **Pass C (Khoanh hàm mồ côi & Thu thập mốc biên kép):** Gọi `frameOrphanSites()` dựng khung hàm sơ cấp $\to$ gọi `GhidraDualStakingCollector.collect()` **một lần duy nhất** dựng `DualStakingIndex` ($\mathcal{F}$, $\mathcal{F}_{\text{call}}$, $\mathcal{R}$).
   - *Nhánh rẽ tùy chọn:* Nếu bật `--audit-clean-tables`, chạy kiểm toán chỉ đọc trên toàn bộ bảng `SKIPPED_BASELINE_CLEAN` của Pass A đối chiếu $\mathcal{F}$ (không sửa `ProgramDB`).
4. **Pass D (Dịch ngược lại & Rẽ nhánh chế độ):** Xóa bộ đệm dịch ngược, dịch ngược lại các hàm có điểm tồn đọng:
   - Nếu Ghidra tự giải sạch ở `--mode=infra-only` $\to$ **`CLEANED_BY_INFRA`**; các điểm còn lại dừng ở **`INFRA_ONLY_RESIDUAL`** (kết thúc sớm).
   - Ở `--mode=full`: gọi `shouldAcceptInfraCleanSite(true, ..., callFStakes)`:
     - Không có cạnh vượt biên $\mathcal{F}_{\text{call}}$ $\to$ **`CLEANED_BY_INFRA`**.
     - Có cạnh vượt biên $\mathcal{F}_{\text{call}}$ $\to$ **`[INFRA-REJECTED]`** (bác bỏ và đẩy xuống Pass E).
5. **Pass E (Bộ giải 3 chặng & Kiểm chứng Lượt 2):** Trên từng điểm tồn đọng (kể cả `residualNoFuncSites`):
   - Dựng ngữ cảnh biên (`OracleContext` từ $\mathcal{F}$) và `LocalGuard`.
   - Nếu có `HighFunction` + `BRANCHIND/CALLIND`: chạy `HighPcodeGraphBuilder` $\to$ `FiniteSetEvaluator`. Nếu bị từ chối và `shouldRetryWithRawPcode(reason)` đúng (`!= SET_LIMIT` và `!= UNSAFE_MEMORY_LOAD`) $\to$ chuyển dự phòng sang `RawPcodeGraphBuilder` + `unwrapJalrLsbMask` $\to$ `FiniteSetEvaluator`.
   - Nếu không có `HighFunction`: đi thẳng sang `RawPcodeGraphBuilder` + `unwrapJalrLsbMask` $\to$ `FiniteSetEvaluator`.
   - Kết quả: **`FINITE_UNDER_MODEL`** $\to$ `applyJumpTableOverride()` (giao tác nguyên tử) $\to$ `verifyPass2Decompile()` $\to$ **`RECOVERED_BY_SOLVER`**; ngược lại ghi nhận **`REFUSED_BY_SOLVER`** (hoặc `NO_FUNCTION`/`NO_HIGH_PCODE`) kèm mã lý do vào `RecoveryReport` JSON.

---

### Phụ lục C — Đặc tả Sơ đồ TikZ Kiến trúc phân tầng Hexagonal + Pipeline (cho Mục 4.1.3)

Vẽ theo 2 trục trực giao:
- **Khối trên cùng (Entry Point):** `RV32IBPARecoveryPlugin` (`GhidraScript`, default package) + nội lớp `GhidraRodataMemory`.
- **Tầng giữa (Adapters — `riscv.recovery.adapter.*`):** 3 hộp ngang:
  - `adapter.ghidra` *(duy nhất import `ghidra.*`)*: `GhidraDualStakingCollector`, `HighPcodeGraphBuilder`, `RawPcodeGraphBuilder`, `LocalGuardDetector`
  - `adapter.memory`: `InMemoryRodata` *(cài đặt cổng `RodataMemory` cho unit test ELF32)*
  - `adapter.io`: `RecoveryOptions`, `RecoveryReport`
- **Tầng lõi dưới cùng (Pure-Java Domain — `riscv.recovery.domain.*`, đóng khung nét đứt ghi chú *"0% phụ thuộc `ghidra.*` & `adapter.*`"*):**
  - **Cổng (`domain.port`):** `RodataMemory` *(có `empty()`)*
  - **Hợp đồng dữ liệu (`domain.model`):** `UnifiedGraph`, `OracleContext`, `LocalGuard`, `EvaluationResult`, `EvaluationStatus`, `RefuseException`, `JumpTableAuditResult`
  - **Trục ngang Pipes-and-Filters (`domain.pipeline.*`):** `disasm` (`RiscvInstructionFilter`) $\longrightarrow$ `staking` (`CallStakeScanner`, `PabFoldScanner`, `DualStakingIndex`) $\longrightarrow$ `audit` (`JumpTableAuditor`, `JumpTableDeferral`) $\longrightarrow$ `solver` (`TablePointerExtractor`, `FiniteSetEvaluator`).
- Mọi mũi tên phụ thuộc đều đi **từ ngoài vào trong** (`Plugin` $\to$ `adapter.*` $\to$ `domain.*`); không có cạnh ngược từ `domain.*` ra `adapter.*` hay `ghidra.*`.

---

### Phụ lục D — Vết thực thi thực tế đề xuất cho Mục 4.10 (`mongoose / rv32i_gcc_O2` @ `0x80010ca0`)

Trích xuất trực tiếp từ hiện vật `benchmark/runs/direction-a-ablation-full-v2/logs/mongoose_rv32i_gcc_O2_full.script.log` và `research/evidence/evaluations/direction-a-ablation-full-v1/ablation_summary.json:180-348` (một điểm nhảy `switch` thật của hàm `modbus_ev_handler`, Nhóm 0, đi trọn cả 5 lượt và nhánh dự phòng Chặng 2--3):

1. **Pass A--B:** Điểm nhảy `0x80010ca0` ban đầu nằm trong vùng chưa giải mã của `.text`; giải mã bù ở Pass B làm lộ chỉ lệnh nhảy bảng gián tiếp này (`orphan_disassembled`).
2. **Pass C:** `frameOrphanSites()` dựng hàm ứng viên tại `0x80010bf8`; `DualStakingIndex` thu thập `237` mốc $\mathcal{F}$, `196` mốc $\mathcal{F}_{\text{call}}$ và `758` mốc $\mathcal{R}$ trên toàn tệp ELF đã lược bỏ bảng ký hiệu.
3. **Pass D (`--mode=full`):** Ghidra dịch ngược lại và sinh bảng nhảy *không kèm cảnh báo*, nhưng chứa **17 cạnh đọc tràn** sang hàm `mg_dash_parse_field` (`0x8001c154`--`0x8001c2a0`) và `mg_ws_cb` (`0x80025df8`--`0x80026330`). Lượt kiểm duyệt `shouldAcceptInfraCleanSite(true, ...)` đối chiếu với khoảng $\mathcal{F}_{\text{call}} = [\texttt{0x8000f868}, \texttt{0x80011028})$ lập tức bác bỏ (`[INFRA-REJECTED]`) và chuyển về Pass E.
4. **Pass E (dự phòng High $\to$ Raw P-code):** Đồ thị High P-code bị từ chối với `UNSUPPORTED_INDIRECT`; chính sách `shouldRetryWithRawPcode` kích hoạt `RawPcodeGraphBuilder` kèm `unwrapJalrLsbMask` dưới khung biên hàm $[\texttt{0x80010bf8}, \texttt{0x80011028})$ (không có cận cục bộ).
5. **Bộ giải 3 chặng (`EvalStage3 -> ScanTable`):** Pha 1 (`ExactVisit`) vướng chỉ số động $\to$ Pha 2 dồn phép chiếu Chặng 3 thành $P$, trích xuất gốc bảng `.rodata` rồi quét từng ô dưới rào chắn mốc $\mathcal{R}$ và khoảng $\mathcal{F}$ $\to$ thu hồi đúng **6 đích nội hàm hợp lệ** `\{0x80010ca4, 0x80010d14, 0x80010d1c, 0x80010de4, 0x80010efc, 0x80010f90\}` trong **5 ms** (`21` nút duyệt).
6. **Ghi đè & Xác nhận Lượt 2:** `applyJumpTableOverride()` ghi đè bảng nhảy và `verifyPass2Decompile()` xác nhận mã giả sạch cảnh báo với **0 cạnh điều khiển sai lệch xuyên biên hàm** khi đối chiếu DWARF `.symtab`.
