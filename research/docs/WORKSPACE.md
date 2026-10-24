# Hiểu cấu trúc workspace

## Ba lớp dữ liệu cần phân biệt

**Đầu vào có phiên bản** là fixture ELF, manifest, generator, mã adapter/evaluator và raw export tham chiếu. Đây là các tệp cần giữ khi chia sẻ hoặc đưa dự án vào Git. Địa chỉ và ground truth thuộc về đúng binary có SHA-256 tương ứng.

**Đầu ra lần chạy** nằm trong `runs/<tên-lần-chạy>/`. Mỗi lần chạy có binary dựng lại, log, kết quả và thông tin công cụ. Chúng có thể sinh lại, không được trộn vào bộ fixture hoặc ghi đè kết quả tham chiếu.

**Tư liệu lịch sử** gồm bằng chứng đã trích trong báo cáo và snapshot công việc trước đây. Chúng phục vụ truy nguyên; không lấy lệnh cũ trong snapshot làm hướng dẫn chạy hiện hành.

## Mỗi thư mục chứa gì?

| Vị trí | Nội dung và cách dùng |
|---|---|
| `benchmarks/rv32i-edgecases/` | Sáu ELF RV32I cố định, listing để đọc, manifest và năm CFR có ground truth hữu hạn. Đây là suite bổ sung của dự án, không phải bản chuyển kiến trúc của 100 binary SUNBench25. |
| `benchmarks/generators/rv32i_edgecases.py` | Mã dựng đúng bytes của sáu fixture, không cần GCC/assembler. Chỉ ghi vào thư mục mới được chỉ định. |
| `benchmarks/harness/verify_rv32i.py` | Oracle độc lập giải mã/thực thi bytes; không import generator, không lấy listing làm oracle. |
| `benchmarks/harness/runner.py` | Dựng fixture, chạy Ghidra hoặc replay, lấy reference tại site, gọi evaluator, tính metric và lưu provenance. |
| `benchmarks/harness/cfr.py` | Đổi VA sang file offset từ PT_LOAD, xuất/kiểm tra CFR và phân loại tập kết quả. |
| `src/riscv_recovery/finite_set.py` | Hàm `evaluate(graph, k=8, budget=200)` trên đồ thị def-use thực của Ghidra. Có từ chối khi không biết, vượt ngưỡng, gặp chu trình hoặc opcode chưa hỗ trợ. |
| `tools/ghidra/DumpRecovery.java` | GhidraScript xuất instruction, raw/high P-code, reference và target graph. Không bổ sung reference hay switch override. |
| `tools/legacy/` | Probe ngữ nghĩa, audit samples, JUnit launcher và script biên dịch lại sản phẩm cũ từ source ngoài workspace. |
| `tests/` | Regression test cho dữ liệu đầu vào, phép chuyển offset, xử lý unknown, bảo vệ output và lỗi thiếu export. |
| `results/reference/` | Export từ hai lần đo Ghidra 12.0.4/12.1.4 đã có trong nghiên cứu cũ. Manifest khóa hash từng dump/graph. Replay sử dụng chúng như đầu vào. |
| `results/validation/` | Bằng chứng kiểm tra cấu trúc mới: chạy fresh, replay, legacy và CFR validator. |
| `runs/` | Mọi đầu ra mới của benchmark/audit. Thư mục lần chạy có trạng thái PASS/FAIL; chỉ sử dụng số liệu khi lần chạy hoàn thành. |
| `analysis/evidence/` | Các kết luận, JSON tổng hợp và văn bản trích xuất đã dùng cho báo cáo khảo sát. Giữ nguyên đường dẫn này để IDE và báo cáo hiện tại tiếp tục truy cập. |
| `docs/inputs/` | Bốn DOCX đầu vào ban đầu, giữ nguyên nội dung. |
| `docs/template/` | Template LaTeX gốc, không sửa. |
| `docs/DoAn_Report/` | Project báo cáo đang biên soạn; các đường dẫn LaTeX được giữ nguyên. Chỉ Chương 1 đã được viết cho đề tài hiện tại. |
| `output/` | Báo cáo khả thi đã xuất DOCX/Markdown/PDF và ZIP chứng cứ cũ. Không dùng ZIP cũ thay cho harness mới. |
| `archive/research-2026-10-17/` | Toàn bộ thư mục Ghidra/legacy/scripts cũ, gồm cả source audit, project database, logs và bản script trước refactor. |
| `archive/report-review/` | Lịch sử giao việc Gemini, feedback, build thử và ảnh kiểm tra báo cáo. Không phải benchmark. |
| `archive/report-generation/` | Render và thư mục tạm tạo báo cáo trước đây. |
| `.local/tools/` | Bản Ghidra tải riêng cho nghiên cứu. Không sửa bản Ghidra của người dùng ở ngoài workspace. |
| `.local/downloads/` | ZIP release Ghidra đã tải và kiểm checksum. |
| `.local/reference/` | Một số tệp upstream tải về để kiểm tra định dạng; có thể tải lại từ commit trong `integrations/neat/upstream.json`. |
| `config/benchmark.example.json` | Ví dụ cấu hình đường dẫn công cụ. Copy thành `benchmark.local.json` nếu muốn dùng cấu hình riêng máy. |
| `maintenance/` | Công cụ di chuyển một lần và kiểm tra bảo toàn; không nằm trong luồng benchmark thông thường. |

## Luồng chạy

```mermaid
flowchart LR
    G[Generator] --> B[ELF dựng lại]
    P[Fixture và SHA-256 đã pin] --> V[Verifier bytes độc lập]
    B --> V
    V --> H[Ghidra headless mới]
    R[Raw export tham chiếu] --> O[Replay ngoại tuyến]
    H --> M[Metric reference tại raw BRANCHIND]
    O --> M
    H --> E[Finite-set trên High P-code]
    O --> E
    M --> S[results.json và summary.md]
    E --> S
    V --> C[CFR với file offsets cho NEAT]
```

## Đã di chuyển những gì?

| Vị trí trước đây | Vị trí hiện tại |
|---|---|
| `analysis/ghidra/bench/*.elf`, `*.asm.txt` | `benchmarks/rv32i-edgecases/` để dùng; bản lịch sử còn trong archive |
| Export xen lẫn trong `analysis/ghidra/bench/` | `results/reference/ghidra-12.0.4/` |
| `analysis/ghidra/baseline-12.1.4/results/` | `results/reference/ghidra-12.1.4/` |
| `analysis/ghidra/build_microbench.py` | `benchmarks/generators/rv32i_edgecases.py`, đã thêm tham số output và chặn ghi đè |
| `analysis/scripts/verify_microbench.py` | `benchmarks/harness/verify_rv32i.py` |
| `analysis/scripts/evaluate_target_sets.py` | Lõi thuật toán tại `src/riscv_recovery/finite_set.py`; luồng chạy tại harness |
| `analysis/ghidra/Run-Baseline.ps1`, `summarize_baselines.py` | Thay bằng `scripts/benchmark.py run/replay`; bản gốc giữ trong archive |
| `analysis/legacy/` | Source chạy được tại `tools/legacy/`; output cũ và source gốc tại archive |
| `analysis/tools/` | `.local/tools/` và `.local/downloads/` |
| DOCX ở root và `docs/` | `docs/inputs/` |
| `analysis/chapter1/`, `analysis/render/`, `.tmp/report/` | Các thư mục archive báo cáo tương ứng |

[Manifest migration](workspace-migration.json) ghi chi tiết đường dẫn và hash đã đối chiếu. Khi đọc báo cáo cũ thấy một đường dẫn không còn tồn tại, dùng bảng này hoặc manifest để tìm bản trong archive. Không sửa nội dung báo cáo lịch sử chỉ để đổi tên đường dẫn.

Các active source được tách từ bản gốc rồi refactor; hash active source có thể khác snapshot. Hash của **ELF**, raw export tham chiếu, DOCX đầu vào và bằng chứng báo cáo vẫn được kiểm tra riêng. Trong lúc chuyển thư mục review, một log Gemini còn mở đã được đóng; snapshot log trước khi đóng cũng được giữ với hậu tố `.pre-resume`.

## Quy tắc khi tiếp tục phát triển

1. Thêm corpus/kiến trúc mới thành suite mới dưới `benchmarks/`, có manifest và verifier riêng.
2. Giữ API evaluator độc lập với dữ liệu benchmark; adapter chuyển dữ liệu công cụ về schema chung.
3. Không sửa ELF đã pin rồi giữ ground truth cũ. Thay binary phải cập nhật hash, xác minh lại ground truth và dùng phiên bản suite phù hợp.
4. Ghi output vào `runs/`, không vào `benchmarks/`, `src/` hay `results/reference/`.
5. Chỉ đưa kết quả mới vào báo cáo sau khi có mode chạy, version/revision, hash, log và điều kiện đo rõ ràng.

`.gitignore` loại công cụ tải về, cache, outputs và archive nặng. Nó không loại fixture ELF hoặc raw export nhỏ cần cho replay. Workspace chưa được tự động khởi tạo Git hay tạo commit.
