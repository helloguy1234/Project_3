# Biên niên sử Kiểm định và Điều chỉnh Kỹ thuật (M0–M3)

Tài liệu này tổng hợp các vướng mắc thực tế và điều chỉnh kỹ thuật đã thực hiện từ lúc khởi tạo đường ống (Gate G0, G1) cho tới khi hoàn tất 4 vòng kiểm định Gate G2 trước Trạm dừng S2. Nguồn đối chiếu chính: biên bản `handoff.md` của M2/M3 và `GATE_STATUS.md` Iteration 1–4.

---

## 1. Giai đoạn M1 & M2 (Gates G0, G1 và Trạm dừng S1)

### 1.1. Cạm bẫy Toolchain WSL (`kali-linux`) và Linker Picolibc
- **Cảnh báo Sysroot của Clang 21.1.8:** Clang bản Debian không tự tìm thấy `<string.h>` và thư viện C nhúng nếu chỉ gọi `--target=riscv32-unknown-elf`. Phải ép tường minh `--sysroot=/usr/riscv64-unknown-elf -isystem /usr/riscv64-unknown-elf/include -c` rồi liên kết qua `riscv64-unknown-elf-gcc`.
- **Lỗi `riscv64-unknown-elf-strip --strip-all`:** Chạy `strip` trực tiếp trên ELF picolibc/newlib làm hỏng cấu trúc cấp phát segment (`section .data can't be allocated in segment 1`). Giải pháp ổn định: đóng gói toàn bộ `.o` của thư viện đích vào `libcorpus.a` và liên kết hai lần giống hệt nhau bằng `-Wl,--whole-archive libcorpus.a -Wl,--no-whole-archive` (lần 2 thêm `-Wl,--strip-all`), kèm kiểm định bắt buộc `validate_elf_pair()`.
- **Trôi địa chỉ VMA do relaxation (`jal`/`c.jal`) ở đoạn `.init`:** Khi bật `-Wl,--strip-all`, linker mặc định chạy relaxation làm xê dịch nhẹ địa chỉ giữa bản `.debug.elf` và `.stripped.elf`. Việc bổ sung `-Wl,--no-relax` giữ nguyên 100% VMA và SHA-256 phần byte thực thi `PF_X` giữa hai bản ELF, qua đó phát sinh cặp `auipc + jr` ở lời gọi xa/đuôi (về sau được phân tách sạch vào Lớp `'7'`).
- **Đặc thù `-fPIC` trên picolibc (`p_flags == 6`):** Ở cấu hình `-O2 -fPIC`, linker script mặc định của picolibc gom `.rodata`, `.data.rel.ro` và `.got` vào chung một segment `PT_LOAD` mang cờ `PF_R|PF_W` (`6`). `validate_elf_pair()` chấp nhận hợp lệ cấu hình này (trên 53 artifact PIC ở `pilot-b1`), còn ở pha `classifier.py` nó lý giải chính xác vì sao `BlockMemory` từ chối nạp segment khả ghi này (`UNSAFE_MEMORY_LOAD`).

### 1.2. Điều chỉnh Recipe Đợt 1 (Giới hạn 2 lượt thử tại S1, không sửa source repo gốc)
- Tách `embench-iot` thành 19 recipe con độc lập trong `.local/corpus/_build/` để tránh xung đột tên hàm toàn cục (`benchmark()`, `verify_benchmark()`, `initialise_benchmark()`).
- Bổ sung tham số biên dịch tối thiểu ngoài cây nguồn cho `embench-iot` (`-std=gnu11` cho `wikisort` trên GCC 15, macro `GLOBAL_SCALE_FACTOR`/`HAVE_BOARDSUPPORT_H=1`, `-lm`), header giả lập tối thiểu cho `coremark` (`core_portme.h`, `seed*_volatile`), và các weak symbol `stdin`/`stdout`/`stderr` trong `entry_stub.c`.
- Kết quả **Gate G1:** **126/126** cặp ELF Đợt 1 biên dịch và qua `validate_elf_pair()` sạch sẽ (`74da596`).

---

## 2. Giai đoạn M3: Gate G2 qua 4 Iteration Kiểm định Độc lập

Ở mỗi Iteration, kết quả đều được thẩm định song song bởi Forensic Auditor, 2 Reviewer và 2 Challenger độc lập.

### Iteration 1 (FAIL: Phát hiện 5 lỗi thực nghiệm trọng yếu)
1. **Critical (`CorpusSurveyScan.java`):** Auto-analysis trên `.stripped.elf` bỏ sót disassembly nhiều hàm mồ côi (`get_seed_32`) và các khối mã phía sau switch lỗi (`pjpeg_decode_mcu`), làm mất **461/1,496 (30.8%)** site `jr`/`c.jr` (trong đó có **7** bảng nhảy switch thật).  
   -> **Sửa:** Tách Pass 1A (Decompile baseline trước) khỏi Pass 1B (chạy `objdump -d` trực tiếp trên vùng `PT_LOAD(PF_X)` của `.stripped.elf`, đánh dấu `ghidra_disasm_missed`, rồi chạy `DisassembleCommand` có định hướng để lấy raw P-code).
2. **Critical (`CorpusSurveyScan.java` + `classifier.py`):** Trên các switch `RECOVERED_CLEAN`, Ghidra rewrite đầu vào `BRANCHIND` thành selector `size=1`, khiến **71/72 (98.6%)** switch sạch bị phân loại nhầm sang `2b`/`6b_other`.  
   -> **Sửa:** Trích xuất `raw_graph` P-code thô 2 tầng trước bước rewrite của decompiler để phân loại `(C1, C2, C3)`, đồng thời bỏ qua `finite_set.evaluate()` trên đồ thị selector đã rewrite (`GHIDRA_SELECTOR_REWRITTEN`).
3. **Major (`classifier.py`):** `_candidate_addresses_in_slice` đi xuyên qua cạnh `INDIRECT`/`CALL`/`CALLIND`/`LOAD` làm lẫn chuỗi `.rodata` không liên quan (`coremqtt 0x8000482a`); `stage_c1` khi `C2=True` bỏ sót taint `MULTIEQUAL` nhánh anh em; chưa gắn cờ `folded_partial_slice` cho ca gập 1 nhánh (`coremark 0x80000a3a`).  
   -> **Sửa:** Cô lập taint trong slice, giữ cờ `folded_partial_slice` và từ chối PIC `.rodata` rõ ràng.
4. **Major (`cli.py`):** Lệnh `run-batch --resume` khi lọc tập con `--repos`/`--configs` ghi đè mất các bản ghi cũ trong `build_manifest.json` và `sites.jsonl`.  
   -> **Sửa:** Hợp nhất (merge) với dữ liệu tồn tại của `run_id` hiện hành.
5. **Medium (`dwarf_mapper.py`):** Phép logic thừa `A and (B or A)` gắn nhầm lời gọi con trỏ hàm gần `switch` thành `'switch'`; cửa sổ quét `[-25, +5]` bỏ sót `switch` inlined của Clang cách 21 dòng bên dưới (`picojpeg/processMarkers`).

### Iteration 2 (FAIL: Đạt parity `1496/1496`, bắt tiếp edge-case C parser)
- Đợt quét lại 126 ELF hoàn tất `1496/1496` parity với `objdump -d` (`0` sai lệch, `97/97` switch phân vào Lớp `'0'`/`'1'`). Reviewer 1 & 2 và Auditor đều đồng thuận `APPROVE`/`CLEAN`.
- Tuy nhiên **Challenger 1** bắt thêm 4 lỗi biên trong `_detect_source_construct()` của `dwarf_mapper.py` liên quan tới ranh giới khối `switch`, comment và con trỏ hàm.

### Iteration 3 (FAIL: Vá 4 lỗi trước, Challenger phát hiện thêm 6 mẫu C-syntax phức tạp)
- Đã sửa xong 4 lỗi từ Iteration 2; bộ test mở rộng lên `28/28` passes; Auditor `CLEAN` và 2 Reviewer `APPROVE`.
- **Challenger 1 & 2** dựng hàng loạt mẫu C đối kháng (adversarial syntax) và tái hiện thêm các trường hợp: khai báo tham số kiểu `(*cb)(int)` không phải `(void)`, chuỗi/comment chưa được strip đồng bộ trong `near_window`/`target_join`, rò rỉ nhãn `goto *` và Allman/GNU brace đóng mở cùng dòng `} if (y) { fp(); }` hoặc có `__attribute__`, cùng trường hợp outer `switch` che mất `switch` lồng bên trong.

### Iteration 4 (PASS: Commit `22608f9`)
- Viết lại phần chuẩn hóa mã C trong `dwarf_mapper.py` với `_strip_c_lines` toàn bộ đệm, `_has_indirect_fp_call`, `_has_bounded_near_computed_goto`, duyệt ngược `reversed(sw_candidates)` có phân tách `before_close`/`after_close`, `_starts_func_def_header` và `_strip_c_attributes`.
- Bổ sung unit test khóa toàn bộ các mẫu đối kháng (tổng **31/31** trong `test_corpus_survey.py`), chạy lại `classify --run-id pilot-b1`.
- **Toàn bộ 5 tác nhân kiểm định đều đồng thuận PASS:** Forensic Auditor (`CLEAN`), Reviewer 1 & 2 (`APPROVE`, trong đó Challenger 1 xác nhận 45/45 probe đối kháng đều qua, Challenger 2 xác nhận 6/6 mẫu tái hiện trước đó và e2e).

---

## 3. Bốn Ghi chú Hardening cho Đợt 2 (Non-blocking)

Trước khi chạy `classify` trên Đợt 2 (`lua`, `mbedtls`, `freertos_kernel`, `zlib`, `picohttpparser`), nhóm kiểm định lưu ý 4 tinh chỉnh nhỏ cho `dwarf_mapper.py`:
1. **`prev_ctx` với chỉ thị tiền xử lý `#...`:** Bỏ qua dòng bắt đầu bằng `#` (`#ifdef`, `#endif`) ngay phía trên `(*ctx->fn)(x)` để không nhận nhầm tên macro tiền xử lý thành token kiểu dữ liệu C.
2. **Mảng con trỏ hàm đa chiều `tbl[i][j](x)`:** Mở rộng regex nhận diện truy cập mảng nhiều ngoặc vuông liên tiếp `(?:\s*\[[^\]]+\])+`.
3. **Vị trí `{` trước `case` ở hàm khai báo 1 dòng:** Giới hạn `_CASE_RE.search` vào phần văn bản trước dấu `{` trong `_starts_func_def_header`.
4. **Lời gọi ép kiểu `((fn_t)p)(x)`:** Hiện ánh xạ về `other` (`6b_other`), cần xác nhận cách phân biệt với lời gọi đuôi nếu gặp thường xuyên trong `lua` hoặc `mbedtls`.
