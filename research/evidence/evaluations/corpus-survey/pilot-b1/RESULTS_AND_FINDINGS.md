# Kết quả và Phát hiện Thực nghiệm Giai đoạn 1 (`pilot-b1`)

Tất cả số liệu dưới đây được trích xuất và kiểm chứng trực tiếp từ thư mục chạy thô `benchmark/runs/corpus-survey-pilot-b1/` (`build_status.jsonl`, `scan_status.jsonl`, `sites.jsonl`, `manifest.lock.json`, `spot_check_sample.md`).

---

## 1. Phạm vi và Kết quả Build / Scan

- **Commit mã nguồn C đã ghim (`manifest.lock.json`):**
  - `embench-iot`: `09c2ed8c3b7008c95d08b038de4a3f6dc103ed70` (tách thành 19 sub-benchmark độc lập để tránh trùng ký hiệu `benchmark()` / `initialise_benchmark()`)
  - `coremark`: `1f483d5b8316753a742cbf5590caf5bd0a4e4777`
  - `coremqtt`: `9dd07d7701e0499dfae54047ef489b7f02ca9c8d`
- **Tổng số cấu hình thực thi:** 21 recipe (19 sub-benchmark của `embench-iot` + `coremark` + `coremqtt`) x 6 pilot cells (`rv32imac` x `{gcc, clang}` x `{O2, Os, O2_pic}`) = **126 cặp ELF**.
- **`build_status.jsonl`:** **126/126 `OK`** (`validate_elf_pair().ok == True`, 0 lỗi VMA/EMPTY_CORPUS, số hàm corpus mỗi ELF nằm trong khoảng 13 đến 153, `is_rvc == True`).
- **`scan_status.jsonl` (Ghidra 12.1.4 headless):** **126/126 `OK`** (0 crash, 0 timeout). Tổng thời gian quét 126 ELF là **1,244.214 giây** (~20.7 phút), trung bình **9.875 giây/ELF** (từ 8.613s đến 15.113s). Toàn bộ 126 ELF đạt đối chiếu chính xác 100% tập địa chỉ `jr`/`c.jr` so với `riscv64-unknown-elf-objdump -d` (1,496/1,496 site).

---

## 2. Phân rã Điểm Nhảy Gián Tiếp (`sites.jsonl`)

### 2.1. Tách nhiễu Newlib / CRT / Libgcc

Tổng số site phát hiện trên cả 126 `.stripped.elf` là **1,496** site, trong đó:
- **Thuộc mã nguồn corpus (`is_corpus_source = True`):** **734** site.
- **Ngoài corpus (`is_corpus_source = False`):** **762** site (`486` site không có `source_file`, `252` site trong `libgcc/config/riscv/save-restore.S`, `18` site trong `vfprintf.c`, `6` site trong `libgcc/soft-fp/divdf3.c`). Bộ lọc đường dẫn DWARF đạt **0 ca rò rỉ** từ thư viện chuẩn hoặc startup stub vào tập corpus.

### 2.2. Thống kê theo Repository (trên 734 site corpus)

| Repository | Tổng site (`1,496`) | Site Corpus (`734`) | Direct `auipc+jr` (Lớp `'7'`) | Non-`auipc+jr` (đều là `switch`) |
|---|---:|---:|---:|---:|
| `coremark` | 68 | 38 | 31 | 7 |
| `coremqtt` | 406 | 274 | 217 | 57 |
| `embench-iot` | 1,022 | 422 | 389 | 33 (`picojpeg`: 27, `qrduino`: 6) |
| **Tổng cộng** | **1,496** | **734** | **637** | **97** |

### 2.3. Độ phân giải DWARF (trên 734 site corpus)

- `source_file`: **734/734 (100.00%)**
- `source_func`: **734/734 (100.00%)**
- `source_line`: **731/734 (99.59%, đạt ngưỡng >= 95%)** (3 site thiếu dòng nằm tại hàm `Rotate` trong `embench-iot/wikisort` bản Clang, cả 3 đều là `auipc+jr`).
- `source_construct`: `switch` = **97**, `other` = **637** (`fnptr` = 0, `computed_goto` = 0).

---

## 3. Phân loại 8 Lớp, Trạng thái Ghidra và Đánh giá `finite_set`

### 3.1. Phân bố Lớp Taxonomy

- **Trên toàn bộ 1,496 site:** `'7'` (`auipc+jr`): **853** | `'6b_other'`: **252** (`save-restore.S`) | `'2b'`: **252** | `'0'`: **105** | `'1'`: **34**.
- **Trên 734 site corpus:**
  - Lớp `'7'` (`is_direct_auipc_jr`): **637**
  - Lớp `'0'` (`C1=True, C2=True, C3=True`): **63**
  - Lớp `'1'` (`C1=True, C2=True, C3=False`): **34**
  - Lớp `'6b_tailcall'`: **0** | `'UNCLASSIFIED'`: **0**

### 3.2. Chi tiết trên 97 Site `switch` Thực (Non-`auipc+jr` Corpus)

Vì 637 site `auipc+jr` thực chất là lệnh gọi xa/gọi đuôi tĩnh (kiểm chứng ở mục 4), 97 site `switch` còn lại mới là đối tượng đại diện cho bảng nhảy nội hàm ở Đợt 1:

| Tổ hợp `(Taxonomy, Ghidra Status, Disasm Missed)` | Số lượng | Diễn giải |
|---|---:|---|
| `('0', 'RECOVERED_CLEAN', False)` | 47 | Ghidra phục hồi sạch hoàn toàn |
| `('1', 'RECOVERED_CLEAN', False)` | 25 | Ghidra phục hồi sạch hoàn toàn (`C3=False`) |
| `('0', 'DECOMPILER_FAILED', True)` | 11 | Ghidra baseline sót disassemble (`UNDISASSEMBLED`), Pass 1B mới cứu được lệnh |
| `('0', 'DECOMPILER_FAILED', False)` | 3 | Ghidra disassemble được nhưng decompiler lỗi |
| `('1', 'DECOMPILER_FAILED', False)` | 9 | Chủ yếu nằm ở `embench-iot/picojpeg` (Clang/GCC) |
| `('0', 'PARTIAL_PDB', False)` | 2 | `coremark @ 0x80000a3a` (GCC Os) và `coremark @ 0x80001016` (Clang O2 PIC) |
| **Tổng site `switch` thực** | **97** | **72 `RECOVERED_CLEAN`, 23 `DECOMPILER_FAILED`, 2 `PARTIAL_PDB`** |

Kết quả chạy bộ đánh giá nguyên mẫu `finite_set` trên đúng 97 site này:
- **`SKIPPED`: 87**, gồm **72** ca `GHIDRA_SELECTOR_REWRITTEN` (Ghidra đã phục hồi sạch ở chế độ baseline nên không chạy lại) và **15** ca `GRAPH_TRUNCATED_OR_MISSING` (bao gồm 11 ca `UNDISASSEMBLED` và 4 ca `MISSING_HIGH` thiếu đồ thị đầu vào).
- **`REFUSED`: 9**, gồm **6** ca `UNSUPPORTED_INDIRECT`, **2** ca `RV32_ALIGNMENT` (ví dụ `picojpeg` @ `0x80003420` dưới Clang O2), và **1** ca `UNSAFE_MEMORY_LOAD` (`coremark @ 0x80001016` do PIC gộp `.rodata`).
- **`FINITE_UNDER_MODEL`: 1** (duy nhất ca `coremark @ 0x80000a3a` tại `core_state_transition`, trong đó cờ cảnh báo `folded_partial_slice = True` phát hiện High P-code chỉ còn 1 đích `0x80000a3c` dù Program DB có 8 đích).

---

## 4. Các Phát hiện Kỹ thuật Quan trọng từ Đợt 1

1. **`is_direct_auipc_jr` chiếm tỷ trọng rất lớn trong corpus (`637/734` = 86.8%):**  
   Khi biên dịch không bật relaxation (`-Wl,--no-relax`) với `-mcmodel=medany`, các lời gọi đuôi/gọi xa hàm tĩnh biên dịch thành cặp `auipc + jr` (hoặc `jalr`). Mẫu kiểm tra trực tiếp tại `coreMQTT` dòng 4231 (`MQTT_Init` gọi `MQTT_InitConnect`) xác nhận đây là **lời gọi trực tiếp có đích tĩnh cố định**, không phải `BRANCHIND` động. Nếu không gắn nhãn tách riêng thành Lớp `'7'`, nhóm này (cộng thêm 450 ca bị Ghidra baseline bỏ sót disassembly) sẽ làm sai lệch nghiêm trọng thống kê tỷ lệ lỗi bảng nhảy của Ghidra.
2. **Ghidra auto-analysis trên `.stripped.elf` bỏ sót nặng các hàm mồ côi và khối mã sau switch lỗi (`461/734` corpus site):**  
   Trong 734 site corpus, có **461** site (450 `auipc+jr` và 11 `switch` thật như `coremark/get_seed_32` hoặc một số nhánh trong `picojpeg/transformBlock*`) chưa từng được Ghidra tự động disassemble ban đầu. Pass 1B trong `CorpusSurveyScan.java` dùng `objdump -d` trực tiếp trên vùng thực thi `PT_LOAD(PF_X)` của `.stripped.elf` (hoàn toàn không đụng `.debug.elf` hay DWARF) để định vị, ghi nhận cờ `ghidra_disasm_missed=True` rồi mới gọi `DisassembleCommand` nhằm vẫn đo trung thực độ sót của Ghidra baseline.
3. **High P-code Selector Rewrite làm biến dạng biểu đồ phân loại:**  
   Trên hầu hết 72 `switch` đạt `RECOVERED_CLEAN`, pha phục hồi switch của Ghidra đã thay biến đầu vào của `BRANCHIND` bằng selector đã chuẩn hóa kích thước 1 byte (`size=1`). Dùng đồ thị sau rewrite sẽ xếp nhầm các `switch` sạch vào Lớp `2b`/`6b_other`. Do đó `CorpusSurveyScan.java` phải trích xuất `raw_graph` trước khi rewrite để phục vụ phân loại 8 lớp, đồng thời đánh dấu `SKIPPED (GHIDRA_SELECTOR_REWRITTEN)` khi chạy `finite_set`.
4. **Cơ chế an toàn của `finite_set` hoạt động đúng trên hai ca biên (`PARTIAL_PDB`):**  
   - Với `coremark @ 0x80001016` (`rv32imac_clang_O2_pic`), linker script picolibc gộp `.rodata` với `.data.rel.ro`/`.got` thành phân đoạn `PT_LOAD` có quyền `PF_R|PF_W` (`p_flags == 6`). `BlockMemory` coi vùng khả ghi này là không bất biến và trả `REFUSED (UNSAFE_MEMORY_LOAD)`, đúng chính sách an toàn.
   - Với `coremark @ 0x80000a3a` (`rv32imac_gcc_Os`), cờ `folded_partial_slice=True` ngăn việc nhầm kết quả gấp 1 nhánh của High P-code là đã phục hồi trọn vẹn 8 nhánh của `switch`.
5. **Đợt 1 xác nhận khoảng trống thực tế của cả Ghidra lẫn `finite_set` trên `switch` thật, nhưng chưa đủ mẫu cho con trỏ hàm / computed goto:**  
   Trong 97 `switch` thực của Đợt 1, Ghidra lỗi hoàn toàn 23 ca (`DECOMPILER_FAILED`, nhiều nhất ở `embench-iot/picojpeg` với 15 mẫu xuất hiện trong [spot_check_sample.md](spot_check_sample.md)) và lỗi một phần 2 ca (`PARTIAL_PDB`), nhưng cả 23 ca đó hoặc thiếu đồ thị P-code (`15`), hoặc dùng mẫu thao tác chưa được `finite_set` hỗ trợ (`9` `REFUSED`), hoặc bị Ghidra gập nhánh (`1`). Vì Đợt 1 cho `0` mẫu `fnptr`/`computed_goto`/`6b_tailcall`, cần bước sang Đợt 2 (`lua`, `zlib`, `picohttpparser`, `freertos_kernel`, `mbedtls`/`mongoose`) để có bức tranh đầy đủ.
