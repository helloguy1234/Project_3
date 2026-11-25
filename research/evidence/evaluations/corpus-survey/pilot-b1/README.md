# Hồ sơ Giai đoạn 1: Khảo sát Thực nghiệm Corpus RV32 (`pilot-b1`)

**Ngày ghi nhận:** 2026-11-24  
**Trạng thái:** Hoàn tất Milestone M0–M3, đạt Gate G0–G2, dừng duyệt xong tại Trạm S2 (sẵn sàng bước vào Đợt 2 / M4).

---

## 1. Mục tiêu và phạm vi Giai đoạn 1

Giai đoạn 1 triển khai nửa đầu của kế hoạch [RV32I/RV32IC Empirical Corpus Survey](../../../../../docs/superpowers/plans/2026-11-22-rv32-corpus-survey-plan.md): xây dựng đường ống tự động clone, biên dịch chéo sang RV32IMAC, quét tĩnh bằng Ghidra 12.1.4 headless, ánh xạ DWARF và phân loại 8 lớp, sau đó chạy thử nghiệm (pilot) trên 3 mã nguồn C nhúng nhẹ (`embench-iot`, `coremark`, `coremqtt`).

Mục đích của Đợt 1 là kiểm định độ chính xác của bộ quét và bộ phân loại trước khi mở rộng ma trận đầy đủ sang 8 mã nguồn ở Đợt 2.

Ma trận cấu hình Đợt 1 gồm 6 ô (`pilot`):
1. `rv32imac_gcc_O2`
2. `rv32imac_gcc_Os`
3. `rv32imac_gcc_O2_pic`
4. `rv32imac_clang_O2`
5. `rv32imac_clang_Os`
6. `rv32imac_clang_O2_pic`

Mỗi ô sinh cặp nhị phân song sinh `.debug.elf` (giữ DWARF phục vụ truy nguồn C) và `.stripped.elf` (loại bỏ toàn bộ symbol để Ghidra phân tích độc lập, không lộ thông tin debug).

---

## 2. Truy nguyên Git và Ranh giới Cô lập

Các milestone đã commit tách biệt trên nhánh `main` (giữ nguyên 136 mục staged của quá trình tái cấu trúc `research/` và không chỉnh sửa `project/src/`, `DumpRecovery.java`, 12 microbenchmark đã khóa hay `DoAn_Report/`):

| Milestone | Commit SHA | Nội dung chính | Thay đổi |
|---|---|---|---|
| **M1 (Task 1 + Gate G0)** | `49a77d3` | `registry.py`, `fetcher.py`, preflight CLI, unit test nền | 6 files (`+729`) |
| **M2 (Tasks 2–3 + Gate G1)** | `74da596` | Dual-ELF `builder.py`, `recipes.py` Đợt 1, build CLI | 5 files (`+1356 / -13`) |
| **M3 (Tasks 4–5 + Gate G2)** | `22608f9` | `CorpusSurveyScan.java`, `ghidra_runner.py`, `dwarf_mapper.py`, `classifier.py`, `scan`/`classify` CLI | 7 files (`+4761 / -6`) |

---

## 3. Kiểm chứng Tự động (Sau commit `22608f9`)

Toàn bộ lệnh kiểm tra chạy lại trực tiếp trên đĩa đều đạt:
- `python -m unittest benchmark.tests.test_corpus_survey`: **31/31 OK** (`0.281s`)
- `python -m unittest discover -s project/tests -p "test_*.py"`: **10/10 OK** (`0.001s`)
- `python -m unittest discover -s benchmark/tests -p "test_*.py" -q`: **66/66 OK** (`5.146s`)
- `python -m benchmark.cli doctor`: **10/10 checks `ok: true`** (WSL `kali-linux`, GCC 15.2.0, Clang 21.1.8, Binutils 2.46, Ghidra 12.1.4)
- `python D:\BT\Project_3\.agent\skills\project-context-analysis\scripts\check_context_md.py --root .`: **OK** (32 tệp Markdown, 0 liên kết hỏng)

---

## 4. Phân tầng Mức độ Khẳng định (`AGENTS.md`)

1. **Source fact:** Đường ống phân tách `CorpusSurveyScan.java` thành Pass 1A (Decompile trước) và Pass 1B (`objdump -d` trên `.stripped.elf` + `DisassembleCommand` + rút trích raw P-code), tách riêng khỏi `project/src/`.
2. **Experiment fact:** Toàn bộ số liệu 126/126 ELF, 1,496 tổng site (734 site corpus, 97 site `switch` thực non-`auipc+jr`) được đo trực tiếp từ `benchmark/runs/corpus-survey-pilot-b1/` trên Ghidra 12.1.4, GCC 15.2.0 và Clang 21.1.8.
3. **Inference:** Phân tích mẫu tại `coreMQTT` dòng 4231 (`MQTT_InitConnect`) cho thấy nhóm 637 site `is_direct_auipc_jr` trong corpus là lời gọi xa/gọi đuôi tĩnh sinh dưới `-mcmodel=medany`, không phải bảng nhảy động.
4. **Hypothesis:** Cấu trúc con trỏ hàm, `computed goto` và bảng nhảy đa tầng sẽ xuất hiện dày hơn ở Đợt 2 (`lua`, `zlib`, `picohttpparser`, `freertos_kernel`, `mbedtls`), khi đó mới đủ cỡ mẫu nền để so sánh tỷ lệ bao phủ giữa Hướng A và Hướng B.

---

## 5. Danh mục Tài liệu trong Thư mục Này

- [RESULTS_AND_FINDINGS.md](RESULTS_AND_FINDINGS.md): Số liệu định lượng, phân rã taxonomy, trạng thái Ghidra/`finite_set` và các phát hiện định tính của `pilot-b1`.
- [ITERATIONS_AND_ADJUSTMENTS.md](ITERATIONS_AND_ADJUSTMENTS.md): Biên niên sử cạm bẫy toolchain ở G0/G1, 4 vòng kiểm định Gate G2 (5 lỗi Iter 1 + edge-case DWARF Iter 2–3), và 4 ghi chú hardening cho Đợt 2.
- [spot_check_sample.md](spot_check_sample.md): Bản sao nguyên văn (SHA-256 khớp tuyệt đối) 20 mẫu kiểm tra đối chiếu mã C gốc của `pilot-b1`.
- Hiện vật chạy thô tương ứng: `benchmark/runs/corpus-survey-pilot-b1/` (`build_status.jsonl`, `scan_status.jsonl`, `sites.jsonl`, `build_manifest.json`).
