# Báo cáo Thực nghiệm: Bảng điểm Đối soát Cơ sở (Ghidra 12.1.4 Baseline Scorecard)

> [!NOTE]
> **Trạng thái tài liệu (Historical Micro-benchmark Snapshot — `DE-10`):**
> Bảng điểm này ghi nhận kết quả lịch sử (`2026-11-08`) của **Ghidra 12.1.4 Baseline** trên **12 ca vi kiểm chuẩn có kiểm soát** (đóng vai trò *counter-example witnesses* chứng minh khoảng trống của `JumpBasic2` / `CircleRange`, không dùng để suy diễn tần suất thực tế).
> Số liệu thực nghiệm quy mô lớn trên mã C biên dịch thực tế (`324` ELF, `9,896` site corpus, `204` ca Lớp `0+1` non-clean, và kết quả bóc tách 2 tầng Hướng A `160/204 = 78.43%`, `0` DWARF cross-function false edges) được lưu tại:
> - [SURVEY_REPORT.md](corpus-survey/full-v1/SURVEY_REPORT.md)
> - [ABLATION_REPORT.md](direction-a-ablation-full-v1/ABLATION_REPORT.md)
> - [ablation_summary.json](direction-a-ablation-full-v1/ablation_summary.json)

**Ngày ghi nhận:** 08-11-2026  
**Môi trường thử nghiệm:** Ghidra 12.1.4 PUBLIC, Java 21 LTS, Windows x86_64, Processor `RISCV:LE:32:default`, Compiler Spec `gcc`.  
**Script trích xuất:** `benchmark/ghidra_scripts/DumpRecovery.java`  
**Bộ kiểm chuẩn:** 12 ca kiểm chuẩn phân tầng toàn diện (7 ca cơ sở + 5 ca mở rộng).  
**Vị trí lưu trữ artifact thô:** `benchmark/reference/ghidra-12.1.4/` và `benchmark/reference/extended-12.1.4/`.  

> [!WARNING]
> **Lưu ý đối soát (2026-11-22):** Bảng điểm này lập ngày `08-11-2026`. Danh mục 12 ca thực chất gồm 6 ca pinned core (`T0..T4, T7`) + 5 ca extended (`T5, T6, T8, T9, C1`) + 1 ca assembled (`S3`). Tỷ lệ Goal Achievement `3/12` ở Decompiler CFG bao gồm cả các ca từ chối an toàn (`T7..T9`). Tài liệu xếp hàng cập nhật diễn giải theo chuẩn Viva Voce sau khảo sát corpus (`DE-10`).  

---

## 1. Mục đích Thực nghiệm

Ghi nhận hiện trạng năng lực thực tế của **Ghidra 12.1.4 Decompiler nguyên bản (chưa có giải pháp đề xuất)** trên toàn bộ không gian bài toán nhảy gián tiếp `BRANCHIND` của RV32I. Số liệu này tạo thành **mốc đối chứng cơ sở (Baseline Evidence)** để định lượng chính xác mức độ cải thiện của giải thuật BPA / Block Model trong các giai đoạn tiếp theo.

---

## 2. Bảng điểm Đối soát Chi tiết Ghidra 12.1.4 Baseline

| STT | Mã ca kiểm chuẩn | Cấu trúc luồng điều khiển | Ground Truth | Ghidra 12.1.4 (Program DB) | Ghidra 12.1.4 (Decompiler) | Cảnh báo Decompiler | Trạng thái Decompiler |
|---|---|---|---|---|---|---|---|
| 1 | **`T0_table`** | Bảng phẳng `.rodata` (`lw`) | 3 targets (`0x10060`, `0x10080`, `0x100a0`) | 3/3 targets | `BRANCHIND` (3 targets) | Không | **PASS (100%)** |
| 2 | **`T1_phi2`** | Rẽ nhánh 2 chiều $\phi(A, B)$ | 2 targets (`0x10060`, `0x10080`) | 2/2 targets | `BRANCHIND` (2 targets) | Không | **PASS (100%)** |
| 3 | **`T2_phi3`** | Rẽ nhánh 3 chiều $\phi(A, B, C)$ | 3 targets (`0x10060`, `0x10080`, `0x100a0`) | 3/3 targets | **`CALLIND`** | `Backward normalization not implemented` | **FAIL (Giáng cấp)** |
| 4 | **`T3_nested`** | Nhánh lồng nhau $\phi(\phi(A, B) + 4, C)$ | 3 targets (`0x10060`, `0x10080`, `0x100a0`) | **2/3 targets** (thiếu `0x10060`) | **`CALLIND`** | `Too many branches` / `Treating indirect jump as call` | **PARTIAL / FAIL** |
| 5 | **`T4_phi3_affine`** | Nhánh $\phi$ kèm affine offset | 3 targets (`0x10060`, `0x10080`, `0x100a0`) | 3/3 targets | **`CALLIND`** | `Backward normalization not implemented` | **FAIL (Giáng cấp)** |
| 6 | **`T5_phi_table`** | Chỉ số $\phi(0, 1)$ nạp từ `.rodata` | 2 targets (`0x10060`, `0x10080`) | 2/2 targets | `BRANCHIND` (2 targets) | Không | **PASS (100%)** |
| 7 | **`T6_dual_table`** | Hợp nhất 2 bảng `.rodata` qua $\phi$ | 4 targets (`0x10060`, `0x10080`, `0x100a0`, `0x100c0`) | 4/4 targets | **`CALLIND`** | `Too many branches` / `Treating indirect jump as call` | **FAIL (Giáng cấp)** |
| 8 | **`T7_unknown`** | Thanh ghi tự do (`jalr a0`) | `UNKNOWN` (Kỳ vọng từ chối an toàn) | 0 targets | **`CALLIND`** | Không | **TỪ CHỐI BỊ ĐỘNG** |
| 9 | **`T8_unsafe_mem`** | Nạp từ vùng nhớ biến đổi (`.data`) | `UNKNOWN` (Kỳ vọng `UNSAFE_MEMORY_LOAD`) | 0 targets | **`CALLIND`** | Không | **TỪ CHỐI BỊ ĐỘNG** |
| 10 | **`T9_set_limit`** | 9 nhánh vượt ngưỡng $K=8$ | `UNKNOWN` (Kỳ vọng `SET_LIMIT`) | 9/9 targets | **`CALLIND`** | `Too many branches` / `Treating indirect jump as call` | **FAIL (Vỡ CFG)** |
| 11 | **`S3_nested_assembled`** | Hợp ngữ `T3` qua toolchain WSL | 3 targets (`0x10060`, `0x10080`, `0x100a0`) | **2/3 targets** (thiếu `0x10060`) | **`CALLIND`** | `Too many branches` / `Treating indirect jump as call` | **PARTIAL / FAIL** |
| 12 | **`C1_nested_switch`** | FSM 2 tầng (mã tương đương compiler) | 3 targets (`0x10060`, `0x10080`, `0x100a0`) | 3/3 targets | **`CALLIND`** | `Too many branches` / `Treating indirect jump as call` | **FAIL (Giáng cấp)** |

---

## 3. Lượng hóa Chỉ số Hiệu năng Ghidra Baseline

### 3.1. Tỷ lệ Ca Hoàn thành Mục tiêu (Goal Achievement Rate):
* Số ca decompiler phục hồi hoàn hảo (bảo toàn CFG, không cảnh báo, đủ 100% đích): **3 / 12 ca** (`T0_table`, `T1_phi2`, `T5_phi_table`).
* Số ca decompiler thất bại (bị giáng cấp thành `CALLIND`, phát sinh cảnh báo, hoặc bỏ sót đích): **9 / 12 ca** (75.0%).
$$\text{Goal Achievement Rate (Ghidra Baseline)} = \frac{3}{12} = \mathbf{25.0\%}$$

### 3.2. Độ Thu hồi Đích trên các ca Hữu hạn (Target Recall):
* Tổng số đích Ground Truth hợp lệ trên 9 ca hữu hạn (`T0, T1, T2, T3, T4, T5, T6, S3, C1`): **26 đích**.
* Số đích thực tế được Ghidra Decompiler kết nối thành công vào đồ thị luồng điều khiển `BRANCHIND`: **7 đích** (3 từ `T0`, 2 từ `T1`, 2 từ `T5`).
$$\text{Decompiler CFG Target Recall (Ghidra Baseline)} = \frac{7}{26} = \mathbf{26.9\%}$$

*(Lưu ý: Ở tầng tham chiếu Program Database, Ghidra dò được 24/26 đích (92.3%), nhưng do thuật toán decompiler `JumpBasic2` và `CircleRange` bị nghẽn, decompiler đã loại bỏ các nhánh này và hạ cấp thành `CALLIND`, khiến đồ thị CFG bị đứt gãy hoàn toàn trong 6 ca).*

---

## 4. Các Kết luận Kỹ thuật Rút ra từ Baseline

1. **Ghidra chỉ giải quyết được các cấu trúc đơn giản:**
   * Bảng nhảy phẳng tuần tự (`T0_table`) và bảng nhảy đơn có chỉ số qua $\phi$ 2 nhánh (`T5_phi_table`).
   * Rẽ nhánh thuần túy không qua bộ nhớ với đúng 2 đầu vào (`T1_phi2`).
2. **Ghidra thất bại có tính hệ thống khi độ phức tạp tăng:**
   * Khi số nhánh $\phi \ge 3$ (`T2_phi3`, `T4_phi3_affine`, `C1_nested_switch`), `JumpBasic2` lập tức từ bỏ và giáng cấp `CALLIND`.
   * Khi cấu trúc rẽ nhánh lồng nhau (`T3_nested`, `S3_nested_assembled`), phân tích khoảng bị sai lệch, bỏ sót 33.3% số đích (`0x10060`).
   * Khi hợp nhất nhiều bảng nhớ (`T6_dual_table`), decompiler vỡ trận dù Program DB có tham chiếu.
3. **Mục tiêu của Giải pháp Đề xuất (Giai đoạn 3B & Giai đoạn 4):**
   * Nâng **Tỷ lệ ca hoàn thành mục tiêu** từ **25.0% lên 100.0%**.
   * Nâng **Độ thu hồi đích CFG Decompiler** từ **26.9% lên 100.0%** (26/26 đích).
   * Kích hoạt cơ chế từ chối an toàn minh bạch trên các ca biên `T7`, `T8`, `T9`.
