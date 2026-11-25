# RV32I/RV32IC Empirical Corpus Survey Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use `superpowers:subagent-driven-development` (recommended) or `superpowers:executing-plans` (hoặc điều phối qua `/teamwork` / `/swarm` theo đúng bảng Gate & Trạm dừng bên dưới) để triển khai từng task. Các bước dùng checkbox (`- [ ]`) để theo dõi tiến độ. Tuyệt đối KHÔNG tự vượt qua các Trạm dừng (Stop-Station) khi gặp lỗi quá số lần thử hoặc tới điểm duyệt bắt buộc.

**Goal:** Xây dựng đường ống tự động hóa khảo sát thực nghiệm (Empirical Corpus Survey) trên 8 mã nguồn C nhúng thực tế biên dịch chéo sang RV32I/RV32IC (GCC 15.2.0 & Clang 21.1.8, 3 cấu hình `-O2`, `-Os`, `-O2 -fPIC`), quét toàn bộ điểm nhảy gián tiếp `BRANCHIND` bằng Ghidra 12.1.4 headless, đối chiếu DWARF để lọc libc/tail-call, phân loại đủ 8 tổ hợp mô hình 3 chặng (`0`..`7`) và đánh giá độ phủ `finite_set.py`, tạo bảng số liệu có độ tin cậy thống kê để chốt Hướng A hay Hướng B.

**Architecture:** Toàn bộ mã công cụ khảo sát nằm tách biệt trong gói mới `benchmark/corpus_survey/` kèm 1 script Ghidra headless riêng `benchmark/ghidra_scripts/CorpusSurveyScan.java` (không đụng `DumpRecovery.java`, không sửa `project/src/`, không sửa 12 microbenchmark đã khóa). Mã nguồn C ngoài clone vào `.local/corpus/` (đã gitignore), hiện vật raw của từng lần chạy ghi vào thư mục riêng `benchmark/runs/corpus-survey-<run_id>/`, và báo cáo bằng chứng cuối cùng xuất ra `research/evidence/evaluations/corpus-survey/<run_id>/`. Quy trình chạy theo 2 đợt có trạm dừng ở giữa: Đợt 1 chạy pilot 3 repo nhẹ (`embench-iot`, `coremark`, `coreMQTT`) để kiểm định đường ống và độ chính xác phân loại trước khi mở rộng sang Đợt 2 (5 repo còn lại).

**Tech Stack:** Python 3.14 (`python`, `unittest`), WSL `kali-linux` (`riscv64-unknown-elf-gcc` 15.2.0, `clang` 21.1.8 + newlib `/usr/riscv64-unknown-elf`, `riscv64-unknown-elf-addr2line`, `riscv64-unknown-elf-readelf`, `riscv64-unknown-elf-objdump`), Ghidra 12.1.4 PUBLIC (`AnalyzeHeadless` + Java `GhidraScript`), `project/src/riscv_recovery/finite_set.py` (`evaluate`, `BlockMemory`).

**Spec:** [research/notes/architecture/corpus-survey-and-cleanup-plan.md](../../../research/notes/architecture/corpus-survey-and-cleanup-plan.md) và [research/notes/architecture/project-synthesis.md](../../../research/notes/architecture/project-synthesis.md) (Mục 3.3, 4.1, 4.2, 5.1, 5.2).

## Global Constraints

- **Python trên Windows:** Luôn chạy `python` (Python 3.14.3), không gọi `python3` (`DE-06`).
- **Toolchain WSL (`kali-linux`):**
  - GCC: `/usr/bin/riscv64-unknown-elf-gcc` với `-march=<arch> -mabi=ilp32` (`arch` thuộc `{"rv32i", "rv32imac"}`), liên kết chuẩn với newlib sẵn có.
  - Clang: `/usr/bin/clang --target=riscv32-unknown-elf -march=<arch> -mabi=ilp32 --sysroot=/usr/riscv64-unknown-elf -isystem /usr/riscv64-unknown-elf/include -c` biên dịch ra `.o`, rồi link bằng `/usr/bin/riscv64-unknown-elf-gcc -march=<arch> -mabi=ilp32` (tránh thiếu `string.h` và tránh thiếu LLD theo `DE-06`).
  - **Cấm dùng `riscv64-unknown-elf-strip --strip-all`** trên ELF picolibc/newlib vì gây lỗi đoạn `.data` (`section .data can't be allocated in segment 1`). Thay vào đó tạo `<cell>.stripped.elf` bằng cách link lại đúng tập `.o` với cờ `-Wl,--strip-all` (hoặc `riscv64-unknown-elf-objcopy --strip-debug --strip-unneeded`) và bắt buộc kiểm chứng bằng hàm `validate_elf_pair()`.
  - **Chống linker xóa hàm thư viện:** Khi đóng gói thư viện C vào ELF tĩnh, gom các `.o` của thư viện vào `libcorpus.a` và link kèm `-Wl,--whole-archive libcorpus.a -Wl,--no-whole-archive` cùng `entry_stub.c` (không bật `--gc-sections`).
- **Ghidra 12.1.4 headless:** Lấy đường dẫn qua `benchmark.core.config.ghidra_home()`, dùng `-processor RISCV:LE:32:default -cspec gcc`, per-file timeout mặc định `300s`, chạy `-postScript CorpusSurveyScan.java`.
- **Ranh giới sở hữu (`AGENTS.md`):**
  - Không sửa thuật toán trong `project/src/`, không sửa ground truth 12 microbenchmark, không sửa `benchmark/ghidra_scripts/DumpRecovery.java`.
  - Repo C clone ngoài chỉ lưu tại `.local/corpus/` (gitignored), bắt buộc ghim commit SHA vào `manifest.lock.json`.
  - Mọi lỗi build/timeout/parse phải ghi trạng thái cấu trúc rõ ràng (`COMPILE_FAILED`, `VMA_MISMATCH`, `EMPTY_CORPUS`, `GHIDRA_TIMEOUT`, `GHIDRA_FAILED`), tuyệt đối không ẩn thành `0` site hay thành công.
  - Bảo toàn `45/45` tests hiện có (`10/10` `project/tests` + `35/35` `benchmark/tests`) và `check_context_md.py` exit `0`.
- **Kỷ luật nghiên cứu (`AGENTS.md`, `DE-09`, `DE-10`, `DE-11`):** Phân tách rạch ròi `Experiment fact`, `Inference`, `Hypothesis`; không gộp các cấu hình tối ưu khác nhau thành mẫu độc lập khi tính cỡ mẫu nền; không sửa mã nguồn C của các repo tải về (chỉ được cung cấp header cấu hình tối thiểu như `FreeRTOSConfig.h`, `mbedtls_config.h` và `entry_stub.c` đặt ngoài cây nguồn trong `.local/corpus/_build/`).

## Review Focus

1. **Nhiễu newlib/CRT trong ELF liên kết tĩnh:** Linking qua `riscv64-unknown-elf-gcc` kéo theo `memset`/`memcpy`/`_start` vốn có lệnh `jr` viết tay trong assembly; nếu không lọc chặt theo đường dẫn file DWARF nằm trong `.local/corpus/<repo_id>/`, mọi binary sẽ đếm lặp hàng chục `jr` của libc làm sai lệch thống kê. *(Ghim bằng test trong Task 5.)*
2. **Lệch địa chỉ VMA giữa `.debug.elf` và `.stripped.elf`:** Nếu bước strip làm dịch chuyển bất kỳ đoạn `PT_LOAD` hay byte nào trong `.text`, `addr2line` trên `.debug.elf` sẽ ánh xạ sai dòng C cho địa chỉ quét từ `.stripped.elf`. *(Ghim bằng test trong Task 2.)*
3. **ELF rỗng hàm mục tiêu (dead-code elimination / quên object):** Nếu link thiếu `-Wl,--whole-archive` hoặc biên dịch thiếu file lõi, ELF sinh ra vẫn hợp lệ nhưng chỉ có `main()` và `0` site `BRANCHIND`, tạo số `0` giả. *(Ghim bằng test trong Task 2.)*
4. **Nhầm tail-call (`6b`) thành lỗi bảng nhảy nội hàm (`DE-11`):** Trên RV32I/RV32IC `-O2`/`-Os`, lệnh `return cb(x);` biên dịch thành `jr reg` (`rd=x0`), bị SLEIGH nâng thành `BRANCHIND` và Ghidra hạ cấp `CALLIND`; không tách riêng bằng DWARF + ngữ cảnh dòng C sẽ thổi phồng giả tỷ lệ lỗi bảng nhảy của Ghidra. *(Ghim bằng test trong Task 5.)*
5. **Sai lệch mẫu do nhân bản cấu hình hoặc 1 repo chiếm đa số:** Gộp 6 bản build (`gcc`/`clang` x 3 cờ) của cùng 1 hàm thành 6 mẫu độc lập, hoặc chỉ báo cáo micro-average để `lua`/`zlib` lấn át 70% kết quả mà không có per-repo breakdown, macro-average theo nhóm và khoảng tin cậy 95% Wilson. *(Ghim bằng test trong Task 8.)*

---

## Gates & Stop-Stations (Cơ chế kiểm soát cho `/teamwork` và `/swarm`)

Mọi agent thực thi bắt buộc tuân thủ 5 Gate và 4 Trạm dừng sau:

| Gate | Sau Task | Điều kiện ĐẠT (Pass Criteria) | Trạm dừng & Quy tắc xử lý khi gặp khó (Stop-Station) |
|---|---|---|---|
| **G0** | Task 1 | Unit test registry/preflight xanh; `cli preflight` xác nhận đủ `gcc`, `clang` + newlib sysroot, `addr2line`, `readelf`, `objdump`, Ghidra 12.1.4 và `git`. | **S0 (Hard Stop):** Thiếu bất kỳ công cụ nào hoặc Clang không tìm thấy `string.h` -> DỪNG NGAY, báo log chính xác cho người dùng. Không tự bỏ qua Clang. |
| **G1** | Task 3 | Đợt 1 (`embench-iot`, `coremark`, `coreMQTT`) clone xong kèm commit SHA; toàn bộ ô cấu hình mục tiêu pass `validate_elf_pair()` (VMA + `.text` SHA-256 trùng khớp, `corpus_symbol_count > 0`). | **S1 (Escalation after 2 retries):** Một repo Đợt 1 lỗi compile ở một cờ quá **2 lần thử vá cờ/stub** -> DỪNG, xuất stderr + lệnh chính xác hỏi người dùng (giữ skip có ghi nhận, sửa stub, hay đổi cờ). Không tự sửa source C của repo. |
| **G2** | Task 5 | Ghidra headless quét sạch 100% ELF Đợt 1 (0 crash/timeout); bộ lọc libc loại sạch site ngoài `.local/corpus/`; DWARF resolve `>= 95%` site corpus; `spot_check_sample.md` (15–20 site mẫu hoặc 100% ca Ghidra lỗi nếu `< 20`) đạt độ chính xác phân loại `>= 90%`. | **S2 (TRẠM DỪNG BẮT BUỘC — HUMAN REVIEW):** DỪNG LẠI BÁO CÁO NGƯỜI DÙNG sau Đợt 1 (số site từng repo, thời gian chạy, tỷ lệ tail-call, mẫu `spot_check_sample.md`, tỷ lệ `UNCLASSIFIED`). Chỉ chạy Đợt 2 khi người dùng xác nhận đạt. |
| **G3** | Task 7 | Đợt 2 (`zlib`, `picohttpparser`, `lua` chế độ `LUA_USE_JUMPTABLE=0` & `=1`, `FreeRTOS-Kernel`, `mbedtls` hoặc fallback `mongoose`) build & scan xong; mọi thất bại đều mang mã lỗi cấu trúc; kiểm tra cỡ mẫu nền (`gcc -O2 rv32imac`). | **S3 (Difficulty & Sufficiency Valve):** (a) Nếu `mbedtls` mất quá **2 lần thử / 20 phút** cấu hình `mbedtls_config.h`, chuyển sang phương án dự phòng đã duyệt là `cesanta/mongoose` và ghi rõ vào `manifest.lock.json`; (b) Nếu 1 ELF bị `GHIDRA_TIMEOUT` (`> 300s`), tách biên dịch theo từng module `.o` -> ELF con (hoặc dừng hỏi người dùng trước khi tăng timeout); (c) Nếu tổng site nền qua 8 repo `< 200`, DỪNG hỏi người dùng có bổ sung repo dự phòng (`lwip`, `wren`, `lz4`) không. |
| **G4** | Task 9 | `SURVEY_REPORT.md` + `summary.json` + `manifest.lock.json` xuất đầy đủ trong `research/evidence/evaluations/corpus-survey/<run_id>/`; `45/45` tests cũ + toàn bộ `test_corpus_survey.py` xanh; `check_context_md.py` exit `0`. | **S4 (TRẠM DỪNG QUYẾT ĐỊNH CHIẾN LƯỢC):** DỪNG, trình kết quả định lượng và ma trận khuyến nghị **Hướng A vs Hướng B** cho người dùng quyết định. Không tự ý sửa `project/src/` hoặc văn bản luận văn LaTeX trước khi người dùng chốt hướng. |

---

## File Structure

| File | Trách nhiệm |
|---|---|
| `benchmark/corpus_survey/__init__.py` | Export các kiểu dữ liệu và phiên bản schema khảo sát (`SCHEMA_VERSION = 1`). |
| `benchmark/corpus_survey/registry.py` | Danh mục 8 repo cố định (Đợt 1, Đợt 2, fallback `mongoose`), ma trận cấu hình (`arch x compiler x opt`), đọc/ghi `manifest.lock.json`, kiểm tra `preflight()`. |
| `benchmark/corpus_survey/fetcher.py` | Shallow-clone repo vào `.local/corpus/<repo_id>/` (idempotent), ghi exact `commit_sha` + `url` + `fetched_at` vào `manifest.lock.json`. |
| `benchmark/corpus_survey/builder.py` | Sinh recipe build cho từng repo (danh sách `.c`, include dirs, stub `entry_stub.c` / `FreeRTOSConfig.h` / `mbedtls_config.h` trong `.local/corpus/_build/`), compile qua WSL GCC/Clang, link `-Wl,--whole-archive` ra `.debug.elf` và `.stripped.elf` (`-Wl,--strip-all`), chạy `validate_elf_pair()`. |
| `benchmark/ghidra_scripts/CorpusSurveyScan.java` | Post-script Ghidra headless quét mọi `BRANCHIND` (kể cả `c.jr` và site bị hạ cấp `CALLIND`), xuất `<name>.survey.json` gồm cảnh báo decompiler, đích Program DB, đích `JumpTable`, và đồ thị def-use High P-code SSA giới hạn `<= 500` nút/site. |
| `benchmark/corpus_survey/ghidra_runner.py` | Gọi `AnalyzeHeadless` trên `.stripped.elf` với `CorpusSurveyScan.java`, quản lý timeout `300s`, ghi log + trạng thái cấu trúc (`OK`, `GHIDRA_TIMEOUT`, `GHIDRA_FAILED`). |
| `benchmark/corpus_survey/dwarf_mapper.py` | Dùng `riscv64-unknown-elf-addr2line` và `readelf -sW` trên `.debug.elf` ánh xạ từng site về `(source_file, line, function, inlined_stack, is_corpus_source)` và trích `±5` dòng code C gốc. |
| `benchmark/corpus_survey/classifier.py` | Phân loại tất định mỗi site corpus vào 8 tổ hợp (`0`, `1`, `2a`, `2b`, `3`, `4`, `5`, `6a`, `6b_tailcall`, `6b_other`, `7`, `UNCLASSIFIED`), đồng thời gọi `riscv_recovery.finite_set.evaluate()` với `BlockMemory.from_elf_bytes()` và alignment động `2`/`4`. |
| `benchmark/corpus_survey/aggregator.py` | Tính phân bố per-repo, per-group (macro-average), micro-average, 95% Wilson CI, tỷ lệ Ghidra thành công/lỗi, độ phủ `finite_set.py`, xuất `summary.json`, `tables.csv`, `spot_check_sample.md` và `SURVEY_REPORT.md`. |
| `benchmark/corpus_survey/cli.py` | CLI thống nhất `python -m benchmark.corpus_survey <subcommand>` hỗ trợ `--batch`, `--repos`, `--configs`, `--run-id`, `--resume`. |
| `benchmark/tests/test_corpus_survey.py` | Unit tests độc lập (không cần mạng/WSL/Ghidra) khóa toàn bộ 5 mục trong Review Focus cùng logic registry, builder validation, classifier và aggregator. |

---

### Task 1: Corpus Registry, Lockfile & Environment Preflight

**Files:**
- Create: `benchmark/corpus_survey/__init__.py`
- Create: `benchmark/corpus_survey/registry.py`
- Create: `benchmark/corpus_survey/fetcher.py`
- Create: `benchmark/corpus_survey/cli.py`
- Test: `benchmark/tests/test_corpus_survey.py`

**Interfaces:**
- Consumes: `benchmark.core.config.load_config`, `benchmark.core.config.ghidra_home`, `benchmark.core.config.tool_path`, `benchmark.core.toolchain.probe`, `benchmark.core.storage.write_json`, `benchmark.core.storage.read_json`.
- Produces:
  - `RepoSpec(id: str, group: str, batch: int, url: str, variant: str = "default", fallback_for: str | None = None)`
  - `BuildCell(arch: str, compiler: str, opt: str, pic: bool)` với `cell_id -> str` (vd `rv32imac_gcc_O2`, `rv32i_clang_O2_pic`)
  - `default_repos(batch: int | None = None, include_fallbacks: bool = False) -> list[RepoSpec]` (Batch 1: `embench-iot`, `coremark`, `coremqtt`; Batch 2: `zlib`, `picohttpparser`, `lua_switch`, `lua_jumptable`, `freertos_kernel`, `mbedtls`; fallback: `mongoose`)
  - `default_build_matrix(mode: str = "full") -> list[BuildCell]` (`mode="pilot"`: `rv32imac` x `gcc,clang` x `O2,Os,O2+pic` = 6 cell; `mode="full"`: thêm `rv32i` = 12 cell)
  - `run_preflight(config: dict) -> dict` (trả về `{"ok": bool, "checks": [...]}` kiểm tra `git`, `gcc`, `clang` + header `/usr/riscv64-unknown-elf/include/string.h`, `addr2line`, `readelf`, `objdump`, Ghidra 12.1.4)
  - `fetch_repos(specs: list[RepoSpec], corpus_root: Path, lock_path: Path) -> dict`

- [ ] **Step 1: Write the failing unit tests for registry, build matrix, and lockfile**

Thêm vào `benchmark/tests/test_corpus_survey.py`:
- `test_default_repos_pre_registered_groups`: xác nhận Đợt 1 gồm đúng 3 repo (`embench-iot`, `coremark`, `coremqtt`), Đợt 2 gồm đúng 6 mục (`zlib`, `picohttpparser`, `lua_switch`, `lua_jumptable`, `freertos_kernel`, `mbedtls`), phủ đủ 4 nhóm (`embedded_rtos`, `parser_compression`, `vm_interpreter`, `callback_security`), và `include_fallbacks=True` có `mongoose` với `fallback_for="mbedtls"`.
- `test_build_matrix_excludes_O0_and_generates_unique_ids`: xác nhận `default_build_matrix("full")` có 12 cell (`rv32i`, `rv32imac` x `gcc`, `clang` x `O2`, `Os`, `O2+pic`), không chứa `O0`, mọi `cell.cell_id` duy nhất.
- `test_lockfile_roundtrip_and_missing_tool_fails_preflight`: mock `probe` trả lỗi cho Clang `<string.h>` -> `run_preflight()` trả `ok == False` với mã check rõ ràng.

- [ ] **Step 2: Run tests to verify failure**

Run: `python -m unittest benchmark.tests.test_corpus_survey -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'benchmark.corpus_survey'`).

- [ ] **Step 3: Implement `registry.py`, `fetcher.py`, `__init__.py`, and `cli.py` (`preflight`, `fetch`)**

- Trong `registry.py`, khai báo 8 repo chính thức (URL GitHub đã xác minh: `embench/embench-iot`, `eembc/coremark`, `FreeRTOS/coreMQTT`, `madler/zlib`, `h2o/picohttpparser`, `lua/lua`, `FreeRTOS/FreeRTOS-Kernel`, `Mbed-TLS/mbedtls`, fallback `cesanta/mongoose`), chú ý `lua_switch` và `lua_jumptable` dùng chung nguồn clone `.local/corpus/lua` nhưng khác cờ macro (`-DLUA_USE_JUMPTABLE=0` vs `=1`).
- Trong `fetcher.py`, gọi `git clone --depth 1 <url> <dest>` trong WSL hoặc Windows nếu thư mục chưa tồn tại, lấy `git rev-parse HEAD`, ghi/cập nhật `manifest.lock.json` có `schema_version`, `repos[id] = {url, commit_sha, dir, fetched_at}`.
- Trong `cli.py`, tạo parser cho `python -m benchmark.corpus_survey preflight` và `fetch --batch 1|2`.

- [ ] **Step 4: Run unit tests and live preflight (Gate G0)**

Run:
- `python -m unittest benchmark.tests.test_corpus_survey -v`
- `python -m benchmark.corpus_survey preflight`
Expected: Tất cả unit test PASS; `preflight` in JSON với `"ok": true` cho cả `gcc`, `clang` + newlib sysroot, `addr2line`, `readelf`, `objdump`, `git`, Ghidra `12.1.4`. **Nếu `ok` là `false` -> KÍCH HOẠT TRẠM DỪNG S0.**

- [ ] **Step 5: Commit**

```powershell
git add benchmark/corpus_survey/__init__.py benchmark/corpus_survey/registry.py benchmark/corpus_survey/fetcher.py benchmark/corpus_survey/cli.py benchmark/tests/test_corpus_survey.py
git commit -m "feat(corpus-survey): add registry, lockfile fetcher, and preflight CLI"
```

---

### Task 2: Dual-Build Cross-Compiler & VMA-Invariance Verifier

**Files:**
- Create: `benchmark/corpus_survey/builder.py`
- Modify: `benchmark/tests/test_corpus_survey.py`

**Interfaces:**
- Consumes: `RepoSpec`, `BuildCell` từ `registry.py`; `benchmark.core.toolchain.tool_command`, `benchmark.core.toolchain.wsl_path`, `benchmark.core.process.invoke`.
- Produces:
  - `BuildRecipe(repo_id: str, c_files: list[str], include_dirs: list[str], defines: list[str], extra_cflags: list[str], generated_headers: dict[str, str], extra_stub_c: str)`
  - `ElfPairCheck(ok: bool, reason: str | None, text_sha256: str, load_segments: list[tuple[int, int, int, int]], corpus_symbol_count: int, is_rvc: bool)`
  - `BuildArtifact(repo_id: str, cell_id: str, status: str, debug_elf: Path | None, stripped_elf: Path | None, check: ElfPairCheck | None, error: str | None)`
  - `compile_object_argv(compiler: str, cell: BuildCell, src_wsl: str, obj_wsl: str, includes_wsl: list[str], defines: list[str], extra_cflags: list[str]) -> list[str]`
  - `validate_elf_pair(debug_elf: Path, stripped_elf: Path, corpus_dir_wsl: str, config: dict) -> ElfPairCheck`
  - `build_cell(config: dict, recipe: BuildRecipe, cell: BuildCell, corpus_root: Path, run_dir: Path) -> BuildArtifact`

- [ ] **Step 1: Write failing unit tests pinning Review Focus #2 (VMA drift) and #3 (empty corpus ELF)**

Thêm vào `benchmark/tests/test_corpus_survey.py`:
- `test_clang_argv_includes_newlib_sysroot_and_pic`: kiểm tra `compile_object_argv("clang", BuildCell("rv32imac", "clang", "Os", True), ...)` có `--target=riscv32-unknown-elf`, `--sysroot=/usr/riscv64-unknown-elf`, `-isystem`, `/usr/riscv64-unknown-elf/include`, `-Os`, `-fPIC`, `-g`, `-c`.
- `test_validate_elf_pair_detects_vma_mismatch`: dựng 2 ELF32 tối thiểu lệch `p_vaddr` của `PT_LOAD` (hoặc khác byte trong `.text`) -> `validate_elf_pair()` trả `ok=False, reason="VMA_MISMATCH"`.
- `test_validate_elf_pair_detects_empty_corpus_symbols`: dựng cặp ELF32 hợp lệ khớp VMA nhưng mock danh sách symbol/DWARF chỉ có `_start` và `memset` (không có symbol nào thuộc `corpus_dir_wsl`) -> `validate_elf_pair()` trả `ok=False, reason="EMPTY_CORPUS"`.
- `test_validate_elf_pair_accepts_matching_pair_and_detects_rvc_flag`: dựng cặp ELF32 giống nhau có `e_flags=0x0001` (`EF_RISCV_RVC`) và `>= 1` corpus function -> `ok=True, is_rvc=True`.

- [ ] **Step 2: Run tests to verify failure**

Run: `python -m unittest benchmark.tests.test_corpus_survey -v`
Expected: FAIL (`ImportError: cannot import name 'builder'`).

- [ ] **Step 3: Implement `benchmark/corpus_survey/builder.py`**

- Parse ELF32 `PT_LOAD` segments trực tiếp bằng `struct` (lấy `(p_vaddr, p_filesz, p_memsz, p_flags)` và SHA-256 phần byte thực thi `PF_X`) + `e_flags & 0x1` cho `is_rvc`.
- Kiểm tra `corpus_symbol_count`: chạy `readelf -sW <debug_elf>` lọc `FUNC` thuộc vùng `PT_LOAD(PF_X)`, dùng `addr2line` theo lô (batch stdin) trên các địa chỉ hàm để đếm số hàm thực sự có đường dẫn nguồn bắt đầu bằng `corpus_dir_wsl`. Nếu `== 0`, trả `EMPTY_CORPUS`.
- `build_cell()` ghi các header sinh thêm (nếu có) và `entry_stub.c` (chứa `int main(void) { return 0; }` + weak syscall stubs tối thiểu nếu cần) vào `<run_dir>/build/<repo>/<cell>/`, compile từng `.c` -> `.o`, đóng `riscv64-unknown-elf-ar rcs libcorpus.a *.o`, rồi link **2 lần từ cùng `libcorpus.a`** bằng `riscv64-unknown-elf-gcc -march=<arch> -mabi=ilp32 entry_stub.o -Wl,--whole-archive libcorpus.a -Wl,--no-whole-archive`:
  - Lần 1 -> `<cell>.debug.elf`
  - Lần 2 thêm `-Wl,--strip-all` -> `<cell>.stripped.elf`
  - Chạy `validate_elf_pair()` ngay; nếu lỗi, ghi trạng thái `VMA_MISMATCH` / `EMPTY_CORPUS` (không xóa log).

- [ ] **Step 4: Run unit tests to verify PASS**

Run: `python -m unittest benchmark.tests.test_corpus_survey -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```powershell
git add benchmark/corpus_survey/builder.py benchmark/tests/test_corpus_survey.py
git commit -m "feat(corpus-survey): add RV32 dual-ELF builder and VMA-invariance validator"
```

---

### Task 3: Batch-1 Recipes & Pilot Build (Gate G1 / Stop-Station S1)

**Files:**
- Create: `benchmark/corpus_survey/recipes.py`
- Modify: `benchmark/corpus_survey/cli.py` (thêm lệnh `build`)
- Modify: `benchmark/tests/test_corpus_survey.py`

**Interfaces:**
- Consumes: `BuildRecipe`, `build_cell` từ `builder.py`; `RepoSpec` từ `registry.py`.
- Produces:
  - `get_recipes(repo_id: str, corpus_root: Path) -> list[BuildRecipe]` (Task 3 hiện thực Đợt 1: `embench-iot`, `coremark`, `coremqtt`; trả `NotImplementedError` cho repo chưa cài đặt recipe).

- [ ] **Step 1: Write failing unit test for Batch-1 recipe discovery**

Thêm `test_batch1_recipes_resolve_sources` trong `benchmark/tests/test_corpus_survey.py` (dùng thư mục tạm mô phỏng cấu trúc `embench-iot/src/*/*.c`, `coremark/*.c`, `coreMQTT/source/*.c`) xác nhận `get_recipes()` chọn đúng danh sách file `.c` lõi, bỏ file `test/`, và tách từng sub-benchmark của `embench-iot` thành recipe riêng để tránh trùng symbol `benchmark()`/`main()`.

- [ ] **Step 2: Run test to verify failure**

Run: `python -m unittest benchmark.tests.test_corpus_survey::CorpusSurveyTests::test_batch1_recipes_resolve_sources -v`
Expected: FAIL.

- [ ] **Step 3: Implement `recipes.py` cho Đợt 1 và nối `cli.py build`**

- `embench-iot`: gom 19 benchmark trong `src/<bench>/*.c` (loại bỏ `beebsc.c`/`boards/` xung đột nếu cần). Vì các thư mục con đều dùng chung tên hàm `benchmark()`, `verify_benchmark()`, `initialise_benchmark()`, `get_recipes(repo_id, corpus_root)` trả **1 `BuildRecipe` riêng cho mỗi sub-benchmark hợp lệ trong `src/`** (còn các repo khác trả danh sách 1 recipe đơn) để tránh 100% lỗi trùng symbol linker.
- `coremark`: `core_list_join.c`, `core_matrix.c`, `core_state.c`, `core_util.c` (kèm `core_portme.h` tối thiểu trong `generated_headers`, tránh phụ thuộc `time.h` OS).
- `coremqtt`: toàn bộ `source/*.c` với include `source/include` và `source/interface` (Zero RTOS dependency).

- [ ] **Step 4: Run unit tests + Live Pilot Fetch & Build for Batch 1 (Gate G1)**

Run:
- `python -m unittest benchmark.tests.test_corpus_survey -v`
- `python -m benchmark.corpus_survey fetch --batch 1`
- `python -m benchmark.corpus_survey build --batch 1 --matrix pilot --run-id pilot-b1`
Expected: 100% recipe Đợt 1 trên 6 ô pilot (`rv32imac` x `gcc,clang` x `O2,Os,O2+pic`) đạt `status == "OK"`, `validate_elf_pair().ok == True`, `corpus_symbol_count > 0`, lưu log đầy đủ tại `benchmark/runs/corpus-survey-pilot-b1/`. **Nếu một repo lỗi quá 2 lần thử vá cờ/stub -> DỪNG TẠI TRẠM DỪNG S1.**

- [ ] **Step 5: Commit**

```powershell
git add benchmark/corpus_survey/recipes.py benchmark/corpus_survey/cli.py benchmark/tests/test_corpus_survey.py
git commit -m "feat(corpus-survey): add Batch-1 recipes and verified pilot build"
```

---

### Task 4: Ghidra Headless Corpus Scanner (`CorpusSurveyScan.java` + `ghidra_runner.py`)

**Files:**
- Create: `benchmark/ghidra_scripts/CorpusSurveyScan.java`
- Create: `benchmark/corpus_survey/ghidra_runner.py`
- Modify: `benchmark/corpus_survey/cli.py` (thêm lệnh `scan`)
- Modify: `benchmark/tests/test_corpus_survey.py`

**Interfaces:**
- Consumes: `benchmark.core.config.ghidra_home`, `benchmark.core.process.invoke`.
- Produces:
  - `<binary>.survey.json` schema:
    ```json
    {
      "schema_version": 1,
      "program": "...",
      "language": "RISCV:LE:32:default",
      "alignment": 2,
      "functions_total": 42,
      "decompile_failures": 0,
      "sites": [
        {
          "site": "0x80000076",
          "mnemonic": "c.jr",
          "instr_len": 2,
          "function_entry": "0x80000040",
          "function_name": "FUN_80000040",
          "high_opcode": "BRANCHIND|CALLIND|MISSING_HIGH",
          "decompiler_warnings": ["Too many branches", "..."],
          "has_jumptable_warning": false,
          "downgraded_to_callind": false,
          "pdb_computed_jump_targets": ["0x80000090", "..."],
          "hf_jumptable_targets": ["0x80000090", "..."],
          "graph_truncated": false,
          "graph": { "program": "...", "site": "...", "alignment": 2, "root": 0, "nodes": [...] }
        }
      ]
    }
    ```
  - `ScanOutcome(elf_path: Path, status: str, survey_json: Path | None, duration_sec: float, error: str | None)`
  - `scan_elf(config: dict, stripped_elf: Path, out_dir: Path, timeout: int = 300) -> ScanOutcome`

- [ ] **Step 1: Write failing unit tests for `ghidra_runner.py`**

Thêm vào `benchmark/tests/test_corpus_survey.py`:
- `test_ghidra_runner_command_uses_corpus_survey_scan_and_timeout`: xác nhận lệnh chạy `AnalyzeHeadless` gọi `-postScript CorpusSurveyScan.java`, dùng `RISCV:LE:32:default`, không gọi `DumpRecovery.java`.
- `test_ghidra_runner_maps_timeout_to_structured_status`: mock `invoke` ném `BenchmarkError('TIMEOUT', ...)` -> `scan_elf()` trả `ScanOutcome(status="GHIDRA_TIMEOUT", survey_json=None, ...)`.

- [ ] **Step 2: Run tests to verify failure**

Run: `python -m unittest benchmark.tests.test_corpus_survey -v`
Expected: FAIL (`ImportError`).

- [ ] **Step 3: Implement `CorpusSurveyScan.java` and `ghidra_runner.py`**

- Trong `CorpusSurveyScan.java` (tham khảo khung [DumpRecovery.java](../../../benchmark/ghidra_scripts/DumpRecovery.java) nhưng KHÔNG sửa `DumpRecovery.java`):
  - Bước 1: Quét toàn bộ `Instruction` trong `Listing` tìm mọi lệnh có raw P-code chứa `PcodeOp.BRANCHIND` (bắt cả `jalr x0` 4-byte lẫn `c.jr` 2-byte, kể cả lệnh nằm trong hàm bị decompiler bỏ sót hoặc chưa có `HighFunction`).
  - Bước 2: Với mỗi hàm chứa ít nhất 1 site (chỉ decompile các hàm có raw `BRANCHIND` để tăng tốc gấp 10x–20x trên thư viện lớn!), gọi `decomp.decompileFunction(func, 60, monitor)`, trích xuất:
    - `high_opcode` (`BRANCHIND` / `CALLIND` / `MISSING_HIGH`),
    - danh sách dòng `/* WARNING: ... */` trong C output (`Too many branches`, `Could not recover jumptable`, `Treating indirect jump as call`, `UNRECOVERED_JUMPTABLE`),
    - danh sách đích `RefType.COMPUTED_JUMP` từ `Instruction.getReferencesFrom()`,
    - danh sách đích từ `hf.getJumpTables()` khớp địa chỉ site,
    - đồ thị def-use High P-code SSA với giới hạn tối đa `MAX_GRAPH_NODES = 500` (nếu vượt đánh dấu `graph_truncated = true` thay vì OOM).
  - Xuất đúng 1 file `<name>.survey.json` bằng `GsonBuilder`.
- Trong `ghidra_runner.py`: tạo thư mục Ghidra tạm cô lập theo từng ELF dưới `out_dir/ghidra_work/`, chạy `AnalyzeHeadless` và thu dọn thư mục project tạm sau khi đã lấy được `.survey.json` + logs để không phình ổ đĩa.

- [ ] **Step 4: Run unit tests + smoke scan 1 Batch-1 stripped ELF**

Run:
- `python -m unittest benchmark.tests.test_corpus_survey -v`
- `python -m benchmark.corpus_survey scan --run-id pilot-b1 --repos coremark`
Expected: Unit tests PASS; `coremark` `.survey.json` xuất ra sạch không lỗi Java/Ghidra, có đầy đủ trường schema.

- [ ] **Step 5: Commit**

```powershell
git add benchmark/ghidra_scripts/CorpusSurveyScan.java benchmark/corpus_survey/ghidra_runner.py benchmark/corpus_survey/cli.py benchmark/tests/test_corpus_survey.py
git commit -m "feat(corpus-survey): add Ghidra headless CorpusSurveyScan and runner"
```

---

### Task 5: DWARF Mapper, 8-Class Classifier & Batch-1 Pilot Calibration (Gate G2 / MANDATORY Stop-Station S2)

**Files:**
- Create: `benchmark/corpus_survey/dwarf_mapper.py`
- Create: `benchmark/corpus_survey/classifier.py`
- Modify: `benchmark/corpus_survey/cli.py` (thêm lệnh `classify`, `run-batch`)
- Modify: `benchmark/tests/test_corpus_survey.py`

**Interfaces:**
- Consumes: `<binary>.survey.json` từ Task 4; `riscv_recovery.finite_set.evaluate`, `riscv_recovery.finite_set.BlockMemory`.
- Produces:
  - `map_sites_with_dwarf(config: dict, debug_elf: Path, sites: list[dict], corpus_dir_wsl: str) -> list[dict]` (gắn thêm `source_file`, `source_line`, `source_func`, `inlined_frames`, `is_corpus_source: bool`, `source_snippet: str`, `source_construct: "switch"|"computed_goto"|"tail_call_fp"|"other"|"unresolved"`)
  - `classify_site(site: dict, elf_memory: BlockMemory, alignment: int) -> dict` (trả bản ghi có `stage_c1`, `stage_c2`, `stage_c3`, `taxonomy_class` trong `{"0","1","2a","2b","3","4","5","6a","6b_tailcall","6b_other","7","UNCLASSIFIED"}`, `ghidra_status` trong `{"RECOVERED_CLEAN","DECOMPILER_FAILED","PARTIAL_PDB"}`, `finite_set_result`)
  - `write_spot_check_sample(sites: list[dict], out_md: Path, max_samples: int = 20) -> Path`

- [ ] **Step 1: Write failing unit tests pinning Review Focus #1 (libc filter), #4 (tail-call `6b`), and all 8 classes (`0`..`7`)**

Thêm vào `benchmark/tests/test_corpus_survey.py`:
- `test_dwarf_mapper_filters_newlib_and_crt_sites`: truyền 2 site (1 site có path `/mnt/d/.../.local/corpus/coremark/core_state.c:120`, 1 site có path `.../newlib/libc/machine/riscv/memset.S:45` hoặc `??:0`) -> site corpus có `is_corpus_source == True`, site newlib có `is_corpus_source == False`.
- `test_classifier_separates_tail_call_6b_from_switch`: site có `source_construct == "tail_call_fp"` (`return ctx->cb(arg);`) + High P-code `INPUT` -> `taxonomy_class == "6b_tailcall"`, `finite_set_result["status"] == "REFUSED"`.
- `test_classifier_covers_all_8_taxonomy_classes`: 10 đồ thị P-code tổng hợp nhỏ kiểm tra đầy đủ các nhãn `0` (relative table + `INPUT` idx), `1` (absolute table + `INPUT` idx), `2a` (`T3_nested`-style `MULTIEQUAL` + `INT_ADD`), `2b` (`base + INPUT * 4` không `LOAD`), `3` (constant/phi `.rodata` `LOAD` + `INT_ADD` anchor), `4` (constant/phi + `INT_ADD`, không `LOAD`), `5` (constant `.rodata` `LOAD`), `6a` (pure `MULTIEQUAL` of constants), `6b_other` (writable `.data` `LOAD` hoặc `CALL` input), `7` (single constant).
- `test_classifier_passes_explicit_block_memory_without_benchmark_discovery`: đảm bảo `classify_site` truyền `BlockMemory` trực tiếp cho `finite_set.evaluate()` (không dựa vào `_discover_elf_memory`).

- [ ] **Step 2: Run tests to verify failure**

Run: `python -m unittest benchmark.tests.test_corpus_survey -v`
Expected: FAIL.

- [ ] **Step 3: Implement `dwarf_mapper.py` and `classifier.py`**

- `dwarf_mapper.py`: gọi `riscv64-unknown-elf-addr2line -e <debug_elf> -f -i -a` theo lô cho toàn bộ site VMAs; đánh dấu `is_corpus_source = True` CHỈ KHI đường dẫn chuẩn hóa nằm trong `corpus_dir_wsl` (không phải `entry_stub.c`, không phải `/usr/`, không phải `??`). Đọc `±5` dòng từ file nguồn gốc và xác định `source_construct`:
  - Regex nhận diện `computed_goto` (`goto\s*\*`),
  - Nhận diện `switch` (có `switch\s*\(` trong cửa sổ ngữ cảnh / hàm lân cận),
  - Nhận diện `tail_call_fp` (dòng nguồn là `return <expr>(...);` hoặc lời gọi qua con trỏ hàm `->...(` / `(*...)(` ở cuối hàm mà lệnh máy là `jr`/`jalr x0`).
- `classifier.py`: phân tích đồ thị High P-code SSA của mỗi site:
  - `C2` (`has_rodata_load`): tồn tại nút `LOAD` (hoặc `INPUT (ram, addr, 4)`) có địa chỉ cơ sở rơi vào vùng `.rodata` (`PF_R` không `PF_W`).
  - `C3` (`has_code_arith`): tồn tại phép toán số học/địa chỉ (`INT_ADD`, `INT_SUB`, `INT_LEFT`, `PTRADD`, `PTRSUB`, `INT_SEXT` cộng vào anchor `.text`) nằm **giữa `LOAD` (nếu có `C2`) và `root`**, hoặc nằm trên đường tới `root` (nếu không có `C2`).
  - `C1` (`has_dynamic_or_complex_index`): trước `LOAD` (nếu có `C2`) hoặc trong đồ thị có nút `INPUT` (tham số/thanh ghi ngoài), `CYCLE`, `CALL`, hoặc nhánh phức tạp `MULTIEQUAL`.
  - Ánh xạ sang đúng 8 tổ hợp `0`..`7` (tách `2a`/`2b` và `6a`/`6b_tailcall`/`6b_other`), đánh dấu `UNCLASSIFIED` nếu `graph_truncated` hoặc thiếu High P-code để không ép nhãn sai.
  - Chạy `finite_set.evaluate(graph, memory=elf_memory, alignment=alignment)` và lưu nguyên kết quả.

- [ ] **Step 4: Run unit tests + Full Batch-1 Pilot Pipeline -> GATE G2 & STOP-STATION S2**

Run:
- `python -m unittest benchmark.tests.test_corpus_survey -v`
- `python -m benchmark.corpus_survey scan --run-id pilot-b1`
- `python -m benchmark.corpus_survey classify --run-id pilot-b1`
Expected: Unit tests PASS; toàn bộ ELF Đợt 1 sinh `sites.jsonl` và `spot_check_sample.md`; `>= 95%` site corpus resolve được DWARF; `0` site newlib lọt vào tập `is_corpus_source == True`.

- [ ] **Step 5: Commit Batch-1 pipeline & PAUSE AT STOP-STATION S2**

```powershell
git add benchmark/corpus_survey/dwarf_mapper.py benchmark/corpus_survey/classifier.py benchmark/corpus_survey/cli.py benchmark/tests/test_corpus_survey.py
git commit -m "feat(corpus-survey): add DWARF mapper, 8-class classifier, and Batch-1 pilot"
```
**TRẠM DỪNG BẮT BUỘC S2:** Báo cáo kết quả pilot Đợt 1 (`embench-iot`, `coremark`, `coreMQTT`) kèm `spot_check_sample.md` cho người dùng duyệt trước khi bước vào Task 6 (Đợt 2).

---

### Task 6: Batch-2 Build Recipes (`zlib`, `picohttpparser`, `lua` dual-mode, `FreeRTOS-Kernel`, `mbedtls` / fallback `mongoose`)

**Files:**
- Modify: `benchmark/corpus_survey/recipes.py`
- Modify: `benchmark/tests/test_corpus_survey.py`

**Interfaces:**
- Produces: mở rộng `get_recipes(repo_id: str, corpus_root: Path) -> list[BuildRecipe]` cho toàn bộ 6 mục Đợt 2 + fallback `mongoose`.

- [ ] **Step 1: Write failing unit tests for Batch-2 recipes**

Thêm `test_batch2_recipes_include_lua_dual_modes_and_fallback_mongoose`: xác nhận `lua_switch` truyền `-DLUA_USE_JUMPTABLE=0`, `lua_jumptable` truyền `-DLUA_USE_JUMPTABLE=1`, `freertos_kernel` chỉ lấy lõi (`tasks.c`, `queue.c`, `list.c`, `timers.c`, `event_groups.c`, `stream_buffer.c` + `portable/GCC/RISC-V/port.c` với `FreeRTOSConfig.h` sinh tự động), `mbedtls` sinh `mbedtls_config.h` tối giản (tắt filesystem/net sockets/threading OS), và `mongoose` dùng `mongoose.c` với `-DMG_ARCH=MG_ARCH_NEWLIB`.

- [ ] **Step 2: Run test to verify failure**

Run: `python -m unittest benchmark.tests.test_corpus_survey -v`
Expected: FAIL.

- [ ] **Step 3: Implement Batch-2 recipes in `recipes.py`**

- `zlib`: các file `.c` lõi (`adler32.c`, `compress.c`, `crc32.c`, `deflate.c`, `infback.c`, `inffast.c`, `inflate.c`, `inftrees.c`, `trees.c`, `uncompr.c`, `zutil.c` — loại `gz*.c` phụ thuộc POSIX file I/O).
- `picohttpparser`: `picohttpparser.c`.
- `lua_switch` / `lua_jumptable`: toàn bộ file lõi Lua (`lapi.c`..`lvm.c`, bỏ `lua.c`, `luac.c`, `loslib.c`, `liolib.c` nếu vướng syscall), chỉ khác cờ `-DLUA_USE_JUMPTABLE=0` vs `-DLUA_USE_JUMPTABLE=1`.
- `freertos_kernel`: lõi RTOS + `portable/GCC/RISC-V/port.c` + `FreeRTOSConfig.h` sinh trong `.local/corpus/_build/`.
- `mbedtls`: nhóm `library/*.c` thuần crypto/ASN.1/TLS (bỏ `net_sockets.c`, `timing.c`, `fs_io`) kèm `mbedtls_config.h` bare-metal; nếu vượt ngưỡng khó tại Trạm dừng S3 (quá 2 lần thử / 20 phút) thì kích hoạt ngay recipe dự phòng `mongoose`.

- [ ] **Step 4: Run unit tests + fetch Batch-2 repos**

Run:
- `python -m unittest benchmark.tests.test_corpus_survey -v`
- `python -m benchmark.corpus_survey fetch --batch 2`
Expected: PASS và `manifest.lock.json` ghi đủ commit SHA cho toàn bộ repo Đợt 1 + Đợt 2.

- [ ] **Step 5: Commit**

```powershell
git add benchmark/corpus_survey/recipes.py benchmark/tests/test_corpus_survey.py
git commit -m "feat(corpus-survey): add Batch-2 embedded C recipes and mongoose fallback"
```

---

### Task 7: Full Corpus Matrix Execution (Gate G3 / Stop-Station S3)

**Files:**
- Modify: `benchmark/corpus_survey/cli.py` (hỗ trợ `--resume` bỏ qua ô đã `status == "OK"`, ghi checkpoint sau mỗi ELF)

**Interfaces:**
- Consumes: `build_cell`, `scan_elf`, `map_sites_with_dwarf`, `classify_site`.
- Produces: đầy đủ `benchmark/runs/corpus-survey-<run_id>/` (cả Đợt 1 + Đợt 2, `rv32i` và `rv32imac`, `gcc` và `clang`, `-O2`, `-Os`, `-O2 -fPIC`, lưu `build_status.jsonl`, `scan_status.jsonl`, `sites.jsonl`).

- [ ] **Step 1: Write unit test for `--resume` idempotency**

Thêm `test_cli_resume_skips_completed_cells` xác nhận chạy lại với `--resume` không build/scan lại ô đã có `status == "OK"` nhưng tự chạy lại các ô chưa hoàn tất.

- [ ] **Step 2: Run full Batch-1 + Batch-2 matrix**

Run:
- `python -m benchmark.corpus_survey run-batch --batch all --matrix full --run-id full-v1 --resume`
Expected: Toàn bộ các ô build & Ghidra headless hoàn tất (hoặc ghi trạng thái lỗi cấu trúc nếu timeout/compile fail).

- [ ] **Step 3: Check Gate G3 & Stop-Station S3 criteria**

Kiểm tra nhanh từ `sites.jsonl` và `scan_status.jsonl`:
- Số site `is_corpus_source == True` trên cấu hình nền duy nhất (`rv32imac_gcc_O2`) có đạt `>= 300` không?
- Có repo nào dính `GHIDRA_TIMEOUT` hoặc `COMPILE_FAILED` không?
- **Nếu kích hoạt bất kỳ nhánh nào của Trạm dừng S3 (mbedtls quá khó, timeout ELF lớn, hoặc `< 200` site nền) -> DỪNG, thực thi fallback hoặc báo người dùng theo đúng quy định S3.**

- [ ] **Step 4: Commit `--resume` CLI improvement**

```powershell
git add benchmark/corpus_survey/cli.py benchmark/tests/test_corpus_survey.py
git commit -m "feat(corpus-survey): add resumable full-matrix runner"
```

---

### Task 8: Statistical Aggregator, Wilson 95% CI & Decision Matrix

**Files:**
- Create: `benchmark/corpus_survey/aggregator.py`
- Modify: `benchmark/corpus_survey/cli.py` (thêm lệnh `report`)
- Modify: `benchmark/tests/test_corpus_survey.py`

**Interfaces:**
- Consumes: `sites.jsonl`, `build_status.jsonl`, `scan_status.jsonl`, `manifest.lock.json` từ `run_dir`.
- Produces:
  - `wilson_ci(successes: int, total: int, z: float = 1.96) -> tuple[float, float]`
  - `aggregate_run(run_dir: Path) -> dict`
  - `render_report(summary: dict, out_md: Path) -> None`

- [ ] **Step 1: Write failing unit tests pinning Review Focus #5 (no multi-flag double counting, macro vs micro breakdown, Wilson CI)**

Thêm vào `benchmark/tests/test_corpus_survey.py`:
- `test_wilson_ci_known_values`: kiểm tra `wilson_ci(0, 10)`, `wilson_ci(50, 100)` khớp công thức Wilson chuẩn sai số `< 1e-4`.
- `test_aggregator_separates_configs_and_reports_macro_vs_micro`: dựng `sites.jsonl` giả lập có 2 cấu hình (`rv32imac_gcc_O2`, `rv32imac_gcc_Os`) và 2 repo lệch kích thước (Repo A: 90 site loại `1`, Repo B: 10 site loại `0`) -> kiểm tra:
  - Cỡ mẫu nền `baseline_unique_sites` chỉ đếm riêng `rv32imac_gcc_O2` (= 100, KHÔNG bị nhân đôi thành 200).
  - `micro_average` phản ánh đúng 90%/10%, trong khi `macro_average_by_repo` phản ánh 50%/50%, tránh che giấu độ lệch giữa các repo.
  - Tail-call (`6b_tailcall`) được báo cáo thành cột/tỷ lệ tách riêng khỏi tập `intraprocedural_sites`.

- [ ] **Step 2: Run tests to verify failure**

Run: `python -m unittest benchmark.tests.test_corpus_survey -v`
Expected: FAIL.

- [ ] **Step 3: Implement `aggregator.py` and wire `cli.py report`**

Xuất 4 tệp trong `run_dir/report/`:
1. `summary.json`: toàn bộ số liệu cấu trúc (per-config, per-repo, per-group macro-average, micro-average, 95% Wilson CI, tỷ lệ Ghidra Decompiler failed / Program DB partial, tỷ lệ `finite_set.py` giải được / lý do từ chối, tỷ lệ `6b_tailcall`, tỷ lệ `0`+`1` trong tập lỗi nội hàm của Ghidra).
2. `tables.csv`: bảng phẳng dễ đưa vào LaTeX/biểu đồ.
3. `spot_check_sample.md`: mẫu ngẫu nhiên phân tầng 30 site (ưu tiên toàn bộ ca Ghidra thất bại + mẫu nền) kèm đoạn code C gốc và nhãn phân loại để người dùng tự kiểm chéo.
4. `SURVEY_REPORT.md`: báo cáo tiếng Việt chuẩn kỷ luật nghiên cứu (`Experiment fact` vs `Inference`), có mục **Ma trận khuyến nghị Hướng A vs Hướng B** neo thẳng vào số liệu thật.

- [ ] **Step 4: Run unit tests + generate full report**

Run:
- `python -m unittest benchmark.tests.test_corpus_survey -v`
- `python -m benchmark.corpus_survey report --run-id full-v1`
Expected: Unit tests PASS; 4 tệp báo cáo sinh sạch, không có `NaN` hay chia cho 0.

- [ ] **Step 5: Commit**

```powershell
git add benchmark/corpus_survey/aggregator.py benchmark/corpus_survey/cli.py benchmark/tests/test_corpus_survey.py
git commit -m "feat(corpus-survey): add statistical aggregator with Wilson CI and report generator"
```

---

### Task 9: Evidence Publication, Regression Verification & Context Sync (Gate G4 / Stop-Station S4)

**Files:**
- Create: `research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md`
- Create: `research/evidence/evaluations/corpus-survey/full-v1/summary.json`
- Create: `research/evidence/evaluations/corpus-survey/full-v1/manifest.lock.json`
- Modify: `CONTEXT.md`, `benchmark/CONTEXT.md`, `research/CONTEXT.md`, `WORKLOG.md`

- [ ] **Step 1: Export published evidence artifacts**

Chép `SURVEY_REPORT.md`, `summary.json`, `tables.csv`, `spot_check_sample.md` và `manifest.lock.json` từ `benchmark/runs/corpus-survey-full-v1/` sang `research/evidence/evaluations/corpus-survey/full-v1/` (chỉ chép báo cáo nhẹ & lockfile, KHÔNG chép binary ELF hay log hàng trăm MB vào Git).

- [ ] **Step 2: Run full regression suite and context lint (Gate G4)**

Run:
- `python -m unittest discover project/tests -v`
- `python -m unittest discover benchmark/tests -v`
- `python -m benchmark.cli doctor`
- `python D:\BT\Project_3\.agent\skills\project-context-analysis\scripts\check_context_md.py`
Expected:
- `project/tests`: `10/10` OK.
- `benchmark/tests`: `35/35` tests cũ + toàn bộ `test_corpus_survey.py` OK.
- `check_context_md.py`: `0 broken links`, mọi giới hạn kích thước đạt chuẩn (`AGENTS.md <= 20000B`, `TASK.md <= 150L`, `DEAD_ENDS.md <= 150L`).

- [ ] **Step 3: Sync context & append `WORKLOG.md`**

Cập nhật đường dẫn kết quả khảo sát mới vào `CONTEXT.md`, `benchmark/CONTEXT.md`, `research/CONTEXT.md` và ghi nối tiếp 1 mục vào `WORKLOG.md` (không sửa lịch sử cũ). Chạy lại `check_context_md.py` để xác nhận exit `0`.

- [ ] **Step 4: Commit & PAUSE AT STOP-STATION S4**

```powershell
git add research/evidence/evaluations/corpus-survey/full-v1/ CONTEXT.md benchmark/CONTEXT.md research/CONTEXT.md WORKLOG.md
git commit -m "docs(evidence): publish RV32I/RV32IC empirical corpus survey report"
```
**TRẠM DỪNG CUỐI S4:** Trình `SURVEY_REPORT.md` cho người dùng duyệt và chọn **Hướng A** hay **Hướng B**. Tuyệt đối chưa sửa `project/src/` hay `research/reports/DoAn_Report/` ở task này.
