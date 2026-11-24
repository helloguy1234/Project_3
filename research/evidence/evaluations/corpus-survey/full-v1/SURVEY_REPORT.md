# Báo cáo khảo sát thực nghiệm điểm nhảy gián tiếp RV32I/RV32IC (`full-v1`)

Tài liệu này tổng hợp kết quả đo đạc tự động từ `sites.jsonl`, `build_status.jsonl`, `scan_status.jsonl`, `classify_status.jsonl` và `manifest.lock.json`. Mọi nhận định được gắn nhãn phân tầng gồm `[Source fact]`, `[Experiment fact]`, `[Inference]` và `[Hypothesis]` theo kỷ luật nghiên cứu của workspace.

## 1. Tóm tắt điều hành và cỡ mẫu nền

- [Experiment fact] Trên toàn bộ ma trận `full` (12 cấu hình biên dịch x 9 repository dựng thành công), đường ống thu được `16124` điểm nhảy thô, lọc giữ `9896` site thuộc mã nguồn corpus và loại `6228` site ngoài corpus với `0` ca rò rỉ thư viện chuẩn.
- [Experiment fact] Trên cấu hình nền duy nhất `rv32imac_gcc_O2` (không cộng dồn qua nhiều bộ cờ), cỡ mẫu đo được là `812` site corpus (452 vị trí `(source_file, source_line)` duy nhất), đạt ngưỡng >= 300 site nền. Trong đó có `210` site không phải `auipc+jr`, gồm `21` ca `6b_tailcall` và `189` site nội hàm (74 vị trí nguồn duy nhất).
- [Experiment fact] Sau khi tách riêng Lớp `7` (`auipc+jr`: 7396/9896 (74.74%, 95% CI [73.87%, 75.58%])) và `6b_tailcall` (218/2500 (8.72%, 95% CI [7.68%, 9.89%]) trong tập không phải `auipc+jr`), tập nội hàm còn lại gồm `2282` site. Trong tập nội hàm này, Ghidra phục hồi sạch `1642` site (71.95% [70.08%, 73.76%]) và lỗi hoặc thiếu một phần trên `640` site (28.05% [26.24%, 29.92%] micro; `47.37%` macro trên 9 repo).
- [Experiment fact] Trong `640` ca Ghidra chưa sạch ở mức nội hàm, nhóm bảng nhảy Lớp `0+1` chiếm 204/640 (31.87%, 95% CI [28.38%, 35.58%]) theo micro, `46.31%` theo macro trên 9 repo, `56.43%` theo macro trên 4 nhóm, 127/215 (59.07%, 95% CI [52.39%, 65.43%]) ở nhánh không PIC và 180/293 (61.43%, 95% CI [55.75%, 66.82%]) khi tách riêng `lua_jumptable`.
- [Experiment fact] Nhóm Lớp `2a` (mẫu kiểu `T3_nested`, `C1=True, C2=False, C3=True` không nhiễm con trỏ/lời gọi ngoài) xuất hiện `0/9896` lần trên toàn bộ corpus. Bộ đánh giá `finite_set` trên `640` ca Ghidra chưa sạch đạt `0/640` ca phục hồi đầy đủ (`2` ca trả về lát cắt gấp nhánh `folded_partial_slice=True`).
- [Inference] Khoảng trống thực tế ở mã C biên dịch bằng GCC/Clang trên RV32 nằm tập trung ở bảng nhảy Lớp `0+1` và nhánh `2b` (`computed goto` / PIC), chứ không nằm ở mẫu `2a` (`T3_nested`). Tuy nhiên, `168/204` ca lỗi Lớp `0+1` (82.35%) không có đồ thị High P-code để đưa vào `finite_set` hiện tại (`100` ca Ghidra sót disassemble, `68` ca không sinh `HighFunction`), chỉ `34` ca bị từ chối ở tầng `HighFunction` và `2` ca bị gấp lát cắt.

## 2. Vệ sinh thực thi và truy xuất nguồn gốc DWARF

### 2.1 Trạng thái biên dịch, quét Ghidra và thay thế fallback

- [Experiment fact] Build hệ thống (`build_status.jsonl`): `336` cặp ELF, phân bố trạng thái `COMPILE_FAILED`: 12, `OK`: 324.
- [Experiment fact] Cơ chế fallback tại Van S3 (`manifest.lock.json`): `mbedtls` thay bằng `mongoose` (Valve S3 triggered: Mbed-TLS/mbedtls 4.3.0 (0e2cc5fd) splits crypto into uncloned submodule tf-psa-crypto (include/mbedtls/build_info.h:17 requires tf-psa-crypto/build_info.h; library/mbedtls_common.h:42 requires tf_psa_crypto_platform_requirements.h) while shallow clone without --recurse-submodules and read-only corpus source boundary prohibit patching .local/corpus/mbedtls.).
- [Experiment fact] Quét Ghidra (`scan_status.jsonl`): `324` lượt, trạng thái `OK`: 324, tổng thời gian quét ELFs hợp lệ `4500.1s` (trung bình `13.89s`, cực đại `87.17s`).
- [Experiment fact] Phân loại (`classify_status.jsonl`): `324` lượt, trạng thái `OK`: 324.

### 2.2 Độ phân giải DWARF và chênh lệch GCC với Clang

| Phạm vi | Tổng site | Có `source_file` | Có `source_func` | Có `source_line` | Phân bố `source_construct` |
|---|---:|---:|---:|---:|---|
| Toàn corpus | 9896 | 100.00% [99.96%, 100.00%] | 100.00% [99.96%, 100.00%] | 92.70% [92.17%, 93.20%] | `other`: 7861, `switch`: 1331, `tail_call_fp`: 218, `unresolved`: 486 |
| GCC (toàn corpus) | 5078 | 100.00% [99.92%, 100.00%] | 100.00% [99.92%, 100.00%] | 100.00% [99.92%, 100.00%] | `other`: 4318, `switch`: 652, `tail_call_fp`: 108 |
| Clang (toàn corpus) | 4818 | 100.00% [99.92%, 100.00%] | 100.00% [99.92%, 100.00%] | 85.01% [83.98%, 85.99%] | `other`: 3543, `switch`: 679, `tail_call_fp`: 110, `unresolved`: 486 |
| GCC (nội hàm) | 976 | 100.00% [99.61%, 100.00%] | 100.00% [99.61%, 100.00%] | 100.00% [99.61%, 100.00%] | `other`: 324, `switch`: 652 |
| Clang (nội hàm) | 1306 | 100.00% [99.71%, 100.00%] | 100.00% [99.71%, 100.00%] | 62.79% [60.13%, 65.37%] | `other`: 141, `switch`: 679, `unresolved`: 486 |

- [Experiment fact] Mọi ca thiếu `source_line` đều xuất phát từ bản biên dịch Clang (DWARF `line=0` khiến `addr2line` trả về `:?`, tổng `722` ca). Phân bố theo repo: `embench-iot`: 6, `lua_jumptable`: 562, `lua_switch`: 82, `mongoose`: 72; theo lớp: `1`: 15, `2b`: 471, `7`: 236. Tuy thiếu số dòng chính xác cho mục đích đoán `source_construct`, toàn bộ `9896/9896` site corpus vẫn định danh chính xác tệp nguồn và hàm, bảo đảm `0` rò rỉ từ newlib hoặc CRT.

## 3. Tách nhiễu `auipc+jr` và lời gọi đuôi `6b_tailcall` khỏi tập nội hàm

- [Source fact] Khi biên dịch RV32 với `-mcmodel=medany` và không dùng linker relaxation, các lời gọi hàm xa hoặc lời gọi đuôi tới hàm cố định sinh cặp `auipc + jr/jalr` (gắn nhãn `is_direct_auipc_jr`, Lớp `7`). Đồng thời, `dwarf_mapper.py` và `classifier.py` tách riêng lời gọi đuôi qua con trỏ hàm (`tail_call_fp`) sang lớp `6b_tailcall` để tránh gộp gọi hàm liên thủ tục vào mẫu lỗi bảng nhảy nội hàm.
- [Experiment fact] Trên toàn corpus (`9896` site), Lớp `7` chiếm 7396/9896 (74.74%, 95% CI [73.87%, 75.58%]), còn lại `2500` site không phải `auipc+jr`. Trong `2500` site đó, `6b_tailcall` chiếm 218/2500 (8.72%, 95% CI [7.68%, 9.89%]), tách sạch phần còn lại thành `2282` site nội hàm (`intraprocedural`). Trên cấu hình nền `rv32imac_gcc_O2`, các con số tương ứng là `602` site Lớp `7`, `21` site `6b_tailcall` (10.00% [6.63%, 14.80%] của nhóm không phải `auipc+jr`), và `189` site nội hàm.

## 4. Phân bố phân loại 8 lớp, độ phủ Ghidra và `finite_set.py`

### 4.1 So sánh Micro và Macro (theo repo và theo nhóm)

| Góc nhìn tổng hợp | Mẫu (`n` / đơn vị) | Ghidra chưa sạch | Lớp `0+1` trong chưa sạch | Lớp `2a+2b+3` trong chưa sạch | Lớp `4/5/6a/6b_other` trong chưa sạch |
|---|---|---:|---:|---:|---:|
| Toàn corpus (Micro) | 2282 site nội hàm (640 chưa sạch) | 28.05% [26.24%, 29.92%] | 31.87% [28.38%, 35.58%] | 56.25% [52.38%, 60.04%] | 11.88% [9.59%, 14.61%] |
| Toàn corpus (Macro theo repo) | 9 repo | 47.37% | 46.31% | 44.83% | 8.86% |
| Toàn corpus (Macro theo nhóm) | 4 nhóm | 46.78% | 56.43% | 35.21% | 8.37% |
| Chỉ `DECOMPILER_FAILED` (Micro) | 563 site | 24.67% | 25.04% [21.64%, 28.78%] | 61.46% [57.37%, 65.39%] | 13.50% [10.92%, 16.57%] |
| Chỉ `PARTIAL_PDB` (Micro) | 77 site | 3.37% | 81.82% [71.76%, 88.85%] | 18.18% [11.15%, 28.24%] | 0.00% [0.00%, 4.75%] |
| Cấu hình nền `rv32imac_gcc_O2` (Micro) | 189 site (16 chưa sạch) | 8.47% [5.28%, 13.31%] | 50.00% [28.00%, 72.00%] | 6.25% [1.11%, 28.33%] | 43.75% [23.10%, 66.82%] |
| Cấu hình nền `rv32imac_gcc_O2` (Macro theo repo) | 9 repo | 37.25% | 51.79% | 14.29% | 33.93% |

- [Experiment fact] Phân bố chi tiết từng lớp trên `2282` site nội hàm: Lớp `0` = `912` (39.96% [37.97%, 41.99%]), Lớp `1` = `474` (20.77% [19.16%, 22.48%]), Lớp `2a` = `0`, Lớp `2b` = `812` (35.58% [33.64%, 37.57%]), Lớp `6b_other` = `84` (3.68% [2.98%, 4.53%]), các lớp `3`, `4`, `5`, `6a`, `UNCLASSIFIED` đều bằng `0`.

### 4.2 Thống kê theo từng repository

| Repo | Nhóm | Đợt | Corpus | Lớp `7` | `6b_tailcall` | Nội hàm | Sạch | Chưa sạch (95% CI) | `0+1` trong chưa sạch | `2b` trong chưa sạch | `6b_other` trong chưa sạch |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `coremark` | `embedded_rtos` | 1 | 76 | 62 | 0 | 14 | 2 | 12 (85.71% [60.06%, 95.99%]) | 9 (75.0%) | 3 (25.0%) | 0 (0.0%) |
| `coremqtt` | `callback_security` | 1 | 548 | 434 | 0 | 114 | 80 | 34 (29.82% [22.20%, 38.77%]) | 17 (50.0%) | 17 (50.0%) | 0 (0.0%) |
| `embench-iot` | `embedded_rtos` | 1 | 844 | 778 | 0 | 66 | 19 | 47 (71.21% [59.36%, 80.73%]) | 47 (100.0%) | 0 (0.0%) | 0 (0.0%) |
| `freertos_kernel` | `embedded_rtos` | 2 | 268 | 248 | 8 | 12 | 8 | 4 (33.33% [13.81%, 60.94%]) | 0 (0.0%) | 4 (100.0%) | 0 (0.0%) |
| `lua_jumptable` | `vm_interpreter` | 2 | 3624 | 2332 | 24 | 1268 | 921 | 347 (27.37% [24.98%, 29.89%]) | 24 (6.9%) | 299 (86.2%) | 24 (6.9%) |
| `lua_switch` | `vm_interpreter` | 2 | 2890 | 2332 | 24 | 534 | 479 | 55 (10.30% [8.00%, 13.17%]) | 24 (43.6%) | 7 (12.7%) | 24 (43.6%) |
| `mongoose` | `callback_security` | 2 | 1378 | 1026 | 162 | 190 | 94 | 96 (50.53% [43.48%, 57.55%]) | 50 (52.1%) | 18 (18.8%) | 28 (29.2%) |
| `picohttpparser` | `parser_compression` | 2 | 12 | 0 | 0 | 12 | 4 | 8 (66.67% [39.06%, 86.19%]) | 0 (0.0%) | 8 (100.0%) | 0 (0.0%) |
| `zlib` | `parser_compression` | 2 | 256 | 184 | 0 | 72 | 35 | 37 (51.39% [40.07%, 62.57%]) | 33 (89.2%) | 4 (10.8%) | 0 (0.0%) |

### 4.3 Thống kê theo từng nhóm ứng dụng

| Nhóm | Repo thành viên | Nội hàm (Micro) | Chưa sạch Micro | Chưa sạch Macro (theo repo) | `0+1` Micro trong chưa sạch | `0+1` Macro (theo repo) |
|---|---|---:|---:|---:|---:|---:|
| `callback_security` | `coremqtt`, `mongoose` | 304 | 130/304 (42.76%) | 40.18% | 67/130 (51.54%) | 51.04% |
| `embedded_rtos` | `coremark`, `embench-iot`, `freertos_kernel` | 92 | 63/92 (68.48%) | 63.42% | 56/63 (88.89%) | 58.33% |
| `parser_compression` | `picohttpparser`, `zlib` | 84 | 45/84 (53.57%) | 59.03% | 33/45 (73.33%) | 44.59% |
| `vm_interpreter` | `lua_jumptable`, `lua_switch` | 1802 | 402/1802 (22.31%) | 18.83% | 48/402 (11.94%) | 25.28% |

### 4.4 Phân rã kết quả `finite_set` trên tập Ghidra chưa sạch và nhóm Lớp 0+1

- [Experiment fact] Trên `640` ca Ghidra chưa sạch nội hàm: `SKIPPED` = `531` (82.97% [79.86%, 85.68%]; lý do: `GRAPH_TRUNCATED_OR_MISSING`: 531; trong đó `UNDISASSEMBLED` = `143`, `MISSING_HIGH` = `388`), `REFUSED` = `107` (16.72% [14.03%, 19.81%]; lý do: `RV32_ALIGNMENT`: 2, `UNSAFE_MEMORY_LOAD`: 3, `UNSUPPORTED_CALL`: 12, `UNSUPPORTED_INDIRECT`: 15, `UNSUPPORTED_INPUT`: 72, `UNSUPPORTED_SUBPIECE`: 3), `FINITE_UNDER_MODEL` = `2` (`0` ca đầy đủ, `2` ca `folded_partial_slice=True`), và `pic_rodata_merged_refusal` = `1`.
- [Experiment fact] Riêng trên `204` ca Ghidra chưa sạch thuộc Lớp `0+1`: `SKIPPED` = `168` (82.35% [76.54%, 86.97%]; gồm `100` `UNDISASSEMBLED` và `68` `MISSING_HIGH`), `REFUSED` = `34` (16.67% [12.18%, 22.39%]; lý do: `RV32_ALIGNMENT`: 2, `UNSAFE_MEMORY_LOAD`: 1, `UNSUPPORTED_CALL`: 12, `UNSUPPORTED_INDIRECT`: 10, `UNSUPPORTED_INPUT`: 8, `UNSUPPORTED_SUBPIECE`: 1), và `FINITE_UNDER_MODEL` = `2` (`0` đầy đủ, `2` `folded_partial_slice=True`).

### 4.5 Ghi chú chẩn đoán `vmbreak` trên `lua_jumptable`

- [Experiment fact] Trên `lua_jumptable`, có `738` site Lớp `2b` (chủ yếu từ cơ chế threaded dispatch `vmbreak` trong `lvm.c`). Do macro `#define vmbreak goto *disptab[GET_OPCODE(i)]` định nghĩa trong header, `dwarf_mapper.py` phân loại `source_construct` là `other`: 264, `switch`: 9, `unresolved`: 465, nhưng `264` trích đoạn nguồn chứa trực tiếp từ khóa `vmbreak` (số còn lại là các ca Clang `line=0` thiếu trích đoạn). Ở nhánh không PIC, Ghidra chưa sạch `4/441` ca; sang nhánh `-O2 -fPIC`, tỷ lệ chưa sạch vọt lên `295/297` ca do thiếu `HighFunction` (`MISSING_HIGH`).

## 5. Ảnh hưởng của kiến trúc và cờ biên dịch

| Lát cắt cấu hình / cờ | Nội hàm | Sạch | Chưa sạch (95% CI) | `0+1` trong chưa sạch | `2b` trong chưa sạch | `6b_other` trong chưa sạch |
|---|---:|---:|---:|---:|---:|---:|
| Đợt 1 (`batch1`) | 194 | 101 | 93 (47.94% [41.02%, 54.94%]) | 73 (78.49% [69.10%, 85.63%]) | 20 (21.51%) | 0 (0.00%) |
| Đợt 2 (`batch2`) | 2088 | 1541 | 547 (26.20% [24.36%, 28.13%]) | 131 (23.95% [20.56%, 27.70%]) | 340 (62.16%) | 76 (13.89%) |
| Kiến trúc `rv32i` | 1141 | 784 | 357 (31.29% [28.66%, 34.04%]) | 119 (33.33% [28.64%, 38.38%]) | 200 (56.02%) | 38 (10.64%) |
| Kiến trúc `rv32imac` | 1141 | 858 | 283 (24.80% [22.38%, 27.39%]) | 85 (30.04% [24.99%, 35.61%]) | 160 (56.54%) | 38 (13.43%) |
| Trình biên dịch `gcc` | 976 | 719 | 257 (26.33% [23.67%, 29.18%]) | 73 (28.40% [23.24%, 34.20%]) | 148 (57.59%) | 36 (14.01%) |
| Trình biên dịch `clang` | 1306 | 923 | 383 (29.33% [26.92%, 31.85%]) | 131 (34.20% [29.63%, 39.09%]) | 212 (55.35%) | 40 (10.44%) |
| Cờ `-O2` (non-PIC) | 846 | 721 | 125 (14.78% [12.54%, 17.33%]) | 77 (61.60% [52.85%, 69.66%]) | 22 (17.60%) | 26 (20.80%) |
| Cờ `-Os` (non-PIC) | 584 | 494 | 90 (15.41% [12.71%, 18.56%]) | 50 (55.56% [45.27%, 65.38%]) | 20 (22.22%) | 20 (22.22%) |
| Gộp non-PIC (`O2` + `Os`) | 1430 | 1215 | 215 (15.03% [13.28%, 16.98%]) | 127 (59.07% [52.39%, 65.43%]) | 42 (19.53%) | 46 (21.40%) |
| Cờ `-O2 -fPIC` (`O2_pic`) | 852 | 427 | 425 (49.88% [46.53%, 53.23%]) | 77 (18.12% [14.75%, 22.06%]) | 318 (74.82%) | 30 (7.06%) |
| Loại trừ `lua_jumptable` | 1014 | 721 | 293 (28.90% [26.19%, 31.76%]) | 180 (61.43% [55.75%, 66.82%]) | 61 (20.82%) | 52 (17.75%) |

Chi tiết từng ô trong ma trận build:

| Cell ID | Arch | Compiler | Opt | PIC | Corpus | Nội hàm | Chưa sạch (95% CI) | Lớp `0` | Lớp `1` | Lớp `2b` | `0+1` trong chưa sạch |
|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `rv32i_gcc_O2` | `rv32i` | `gcc` | `O2` | `False` | 812 | 189 | 25 (13.23% [9.12%, 18.80%]) | 111 | 0 | 71 | 14 (56.0%) |
| `rv32i_gcc_Os` | `rv32i` | `gcc` | `Os` | `False` | 870 | 107 | 24 (22.43% [15.56%, 31.21%]) | 97 | 0 | 5 | 15 (62.5%) |
| `rv32i_gcc_O2_pic` | `rv32i` | `gcc` | `O2` | `True` | 857 | 192 | 95 (49.48% [42.49%, 56.49%]) | 114 | 0 | 71 | 18 (18.9%) |
| `rv32i_clang_O2` | `rv32i` | `clang` | `O2` | `False` | 764 | 234 | 50 (21.37% [16.60%, 27.06%]) | 0 | 141 | 87 | 30 (60.0%) |
| `rv32i_clang_Os` | `rv32i` | `clang` | `Os` | `False` | 881 | 185 | 32 (17.30% [12.53%, 23.40%]) | 0 | 92 | 87 | 14 (43.8%) |
| `rv32i_clang_O2_pic` | `rv32i` | `clang` | `O2` | `True` | 764 | 234 | 131 (55.98% [49.58%, 62.20%]) | 120 | 0 | 100 | 28 (21.4%) |
| `rv32imac_gcc_O2` | `rv32imac` | `gcc` | `O2` | `False` | 812 | 189 | 16 (8.47% [5.28%, 13.31%]) | 114 | 0 | 68 | 8 (50.0%) |
| `rv32imac_gcc_Os` | `rv32imac` | `gcc` | `Os` | `False` | 870 | 107 | 14 (13.08% [7.96%, 20.77%]) | 101 | 0 | 1 | 9 (64.3%) |
| `rv32imac_gcc_O2_pic` | `rv32imac` | `gcc` | `O2` | `True` | 857 | 192 | 83 (43.23% [36.42%, 50.30%]) | 117 | 0 | 68 | 9 (10.8%) |
| `rv32imac_clang_O2` | `rv32imac` | `clang` | `O2` | `False` | 764 | 234 | 34 (14.53% [10.59%, 19.62%]) | 0 | 145 | 83 | 25 (73.5%) |
| `rv32imac_clang_Os` | `rv32imac` | `clang` | `Os` | `False` | 881 | 185 | 20 (10.81% [7.11%, 16.11%]) | 0 | 96 | 83 | 12 (60.0%) |
| `rv32imac_clang_O2_pic` | `rv32imac` | `clang` | `O2` | `True` | 764 | 234 | 116 (49.57% [43.23%, 55.93%]) | 138 | 0 | 88 | 22 (19.0%) |

- [Inference] Hai yếu tố làm dịch chuyển mạnh tỷ trọng lỗi là `-fPIC` và lựa chọn bộ giải thích bytecode của Lua. Ở các ô không PIC, tỷ lệ Ghidra chưa sạch là 215/1430 (15.03%, 95% CI [13.28%, 16.98%]), với `127/215` (59.07%) ca lỗi nằm ở Lớp `0+1`. Khi bật `-O2 -fPIC`, tỷ lệ chưa sạch tăng lên 425/852 (49.88%, 95% CI [46.53%, 53.23%]), chủ yếu do `lua_jumptable` chuyển sang `MISSING_HIGH` ở Lớp `2b`. Ngoài ra, toàn bộ các ca Lớp `1` trong tập chưa sạch tập trung ở nhánh Clang không PIC (trong khi GCC giữ địa chỉ bảng nhảy sát mẫu chuẩn Lớp `0`), còn `pic_rodata_merged_refusal` ghi nhận đúng `1` ca bị từ chối an toàn khi `.rodata` bị gộp chung phân đoạn khả ghi.

## 6. Ma trận khuyến nghị chiến lược: Hướng A và Hướng B

Bảng đối chiếu dưới đây neo trực tiếp trên số liệu đo được của đợt chạy để làm căn cứ chốt hướng cho luận văn tại Trạm dừng S4.

| Tiêu chí quyết định | Bằng chứng thực nghiệm (`[Experiment fact]`) | Hàm ý cho Hướng A (Mở rộng bộ giải `.rodata` / BPA) | Hàm ý cho Hướng B (Ổn định lõi, chuẩn hóa lý thuyết và tích hợp khảo sát) |
|---|---|---|---|
| Độ lớn khoảng trống Lớp `0+1` trên mã C thực tế | Lớp `0+1` chiếm `204/640` (`31.87%`) ca chưa sạch theo micro, `46.31%` theo macro repo, `59.07%` ở non-PIC và `61.43%` khi loại `lua_jumptable`. | Xác nhận tiền đề thực nghiệm rằng bảng nhảy `switch` (`0+1`) là nhóm lỗi nội hàm phổ biến ở mã nhúng non-PIC, đáng để đầu tư nếu xử lý được tầng đầu vào. | Cung cấp động lực định lượng minh bạch cho Chương 2 và Chương 4 luận văn mà không cần dựa vào phỏng đoán trên testcase nhỏ. |
| Độ sẵn sàng của đồ thị High P-code trên ca lỗi `0+1` | `168/204` (`82.35%`) ca lỗi `0+1` thiếu đồ thị High P-code (`100` `UNDISASSEMBLED`, `68` `MISSING_HIGH`). Chỉ `34` ca vào tới `finite_set.evaluate(high_graph)` và bị `REFUSED`, cùng `2` ca bị gấp lát cắt. | **Rào cản kỹ thuật chính:** nếu chỉ bổ sung tách block `.rodata` trên High P-code SSA, trần lợi ích tối đa chỉ chạm `34` ca `REFUSED` trên tổng `640` ca chưa sạch. Muốn vượt trần này, Hướng A bắt buộc phải mở rộng sang phân tích raw P-code / lát cắt liên khối và kích hoạt disassemble bù. | Giữ nguyên `finite_set.py` và `RV32IBPARecoveryPlugin.java` hiện có, chỉ rõ giới hạn phụ thuộc `HighFunction` là một phát hiện thực nghiệm có giá trị thay vì sửa chắp vá. |
| Tần suất mẫu `T3_nested` (Lớp `2a`) | Lớp `2a` xuất hiện `0/9896` lần trên toàn bộ corpus. | Định hướng nâng cấp (nếu chọn Hướng A) phải nhắm vào phục hồi biên bảng `.rodata` và raw P-code cho Lớp `0+1`, không nhắm vào biến thể `2a`. | Chỉnh văn phong luận văn nhất quán: giữ `T3_nested` như ca kiểm chứng có kiểm soát cho khoảng trống cục bộ, không khẳng định đây là mẫu phổ biến của GCC/Clang. |
| Ranh giới `2b` (`vmbreak`/con trỏ) và `6b` (`tailcall` / `other`) | `6b_tailcall` có `218` ca được tách riêng; `6b_other` chiếm `76/640` (`11.88%`) ca chưa sạch; `2b` chiếm `360/640` (`56.25%`), tập trung ở `lua_jumptable` `-fPIC`. | Cần giữ nguyên chính sách từ chối an toàn đối với `6b` và `2b` chứa giá trị con trỏ hàm / tham số ngoài để tránh sinh cạnh giả. | Xác nhận định lượng lý do thiết kế `Sound Refusals` (`UNSUPPORTED_INPUT`, `UNSAFE_MEMORY_LOAD`) trong luận văn là phù hợp với thực tế mã C. |
| Rủi ro gộp phân đoạn `.rodata` khi bật `-fPIC` | `pic_rodata_merged_refusal` xuất hiện `1` lần trong tập chưa sạch; nhánh `-fPIC` có tỷ lệ chưa sạch `49.88%`. | Cần kiểm tra kỹ cờ `SHF_WRITE` ở mức section và tách bạch `.data.rel.ro` nếu muốn nới lỏng kiểm tra `PT_LOAD` cho `-fPIC`. | Bảo toàn nguyên tắc an toàn hiện tại của `BlockMemory` (`PF_W == 0`), trình bày rõ đánh đổi an toàn và độ phủ trên `-fPIC`. |

- [Inference] Nếu ưu tiên hoàn thiện luận văn đúng hạn với phạm vi kiểm chứng đã khóa, **Hướng B** phù hợp hơn vì lõi hiện tại đã qua unit test, trong khi nâng cấp chỉ trên High P-code chỉ tác động tối đa tới 34/640 ca `REFUSED` Lớp `0+1`. Nếu chọn **Hướng A**, cần xác định rõ phạm vi kiến trúc mới phải kèm cơ chế thu hồi từ raw P-code hoặc disassemble cho 168 ca thiếu High P-code, bên cạnh tách block `.rodata`.

## 7. Đánh dấu mức độ khẳng định và tệp bằng chứng đi kèm

- `[Source fact]`: Cách Ghidra phân tách VSA tổng quát và pipeline jump-table; cơ chế phân loại 8 lớp trên `raw_graph` và tách Lớp `7` / `6b_tailcall` trong `benchmark/corpus_survey/classifier.py` và `dwarf_mapper.py`.
- `[Experiment fact]`: Toàn bộ số liệu đếm, tỷ lệ, khoảng tin cậy Wilson 95%, độ phân giải DWARF GCC/Clang, sự kiện fallback trong `manifest.lock.json`, và phân rã `finite_set` trích từ chạy thực nghiệm.
- `[Inference]`: Nhận định về tác động của `lua_jumptable` và `-fPIC` lên tỷ lệ micro so với macro, cũng như trần lợi ích của Hướng A nếu chỉ thao tác trên High P-code.
- `[Hypothesis]`: Một bộ giải hybrid kết hợp raw P-code, disassemble bù và khoanh vùng `.rodata` có thể thu hồi thêm bao nhiêu trong `168` ca thiếu High P-code (cần thiết kế và đo kiểm riêng nếu triển khai Hướng A).

Tệp đi kèm trong thư mục báo cáo: `summary.json`, `tables.csv`, `spot_check_sample.md` và `SURVEY_REPORT.md`.
