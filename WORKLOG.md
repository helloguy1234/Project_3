# Worklog — RV32I / Ghidra Thesis Workspace

## 2026-10-21 — T-20261021-01 — Bootstrap persistent context system

Status at end: IN_PROGRESS
Task context: [TASK.md](TASK.md)

### What was done

Đọc protocol mới trong `AGENTS.md`, kiểm tra cấu trúc thật của repository và tạo hệ thống context ban đầu cho root cùng bốn ownership scope.

### Evidence / files

- `CONTEXT.md`, `TASK.md`
- `project/CONTEXT.md`, `benchmark/CONTEXT.md`, `research/CONTEXT.md`, `workspace/CONTEXT.md`
- `research/validation/benchmark-manager-v1.1/validation.json`
- `research/validation/wsl-toolchain/validation.json`

### Validation

Chưa chạy test/link validation ở milestone này.

### Decisions / findings

- Root sở hữu task bootstrap; không tạo nhiều bản `TASK.md` cho cùng công việc.
- Không gán task ID hồi tố cho các lần làm việc trước. Lịch sử cũ tiếp tục được truy nguyên bằng validation artifacts và snapshot bàn giao.

### Why work stopped

Đây là checkpoint trước validation.

### Exact next step

Kiểm tra liên kết/context contract, chạy project tests, benchmark tests và preservation checker, sau đó hoàn tất task.

## 2026-10-21 — T-20261021-01 — Persistent context bootstrap completed

Status at end: DONE
Task context: [TASK.md](TASK.md)

### What was done

Hoàn tất hệ thống context phân cấp tại root và bốn ownership scope. Root map chỉ đến context chi tiết; task root ghi đầy đủ final handoff; worklog giữ checkpoint và completion theo thứ tự thời gian.

### Evidence / files

- `CONTEXT.md`, `TASK.md`, `WORKLOG.md`
- `project/{CONTEXT.md,WORKLOG.md}`
- `benchmark/{CONTEXT.md,WORKLOG.md}`
- `research/{CONTEXT.md,WORKLOG.md}`
- `workspace/{CONTEXT.md,WORKLOG.md}`

### Validation

- 11 context/task/worklog files: không thiếu file, ngày hoặc link; chỉ có root `TASK.md`.
- Project tests: 2/2 passed.
- Benchmark tests: 35/35 passed, gồm hai Streamlit AppTest.
- Preservation checker: 191 hashes checked; algorithm và report/template/evidence/fixtures unchanged.
- `git diff --check`: passed.

### Decisions / findings

- Không có active task kỹ thuật được khôi phục từ lịch sử; không tạo task con giả định.
- `CHAT_CONTEXT.md` được giữ như historical snapshot và trỏ sang context system mới.
- Không chạy lại fresh Ghidra, compiler smoke, SUNBench25 container hoặc LaTeX vì task chỉ thêm/sửa tài liệu context.



## 2026-10-22 — T-20261021-02 — Refactor luận văn và hoàn thiện Chương 2 hoàn tất

Status at end: DONE
Task context: [research/docs/DoAn_Report/TASK.md](research/docs/DoAn_Report/TASK.md)

### What was done

- Viết mới hoàn chỉnh `Chuong/2_Khao_sat.tex` gồm 7 mục theo cấu trúc luận văn nghiên cứu kỹ thuật, tích hợp 3 bảng đối chuẩn (related work, microbenchmark fixtures, Ghidra 12.0.4/12.1.4 baseline) và 8 yêu cầu kỹ thuật có thể truy nguyên sang Chương 4.
- Dọn dẹp `DoAn.tex` loại bỏ các phụ lục template mẫu, biên dịch thành công `DoAn.pdf` (30 trang) qua `latexmk` với 0 lỗi và 0 citation undefined.
- Xác nhận các bộ kiểm thử project (2/2) và benchmark (35/35) đều vượt qua.

### Evidence / files

- `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`
- `research/docs/DoAn_Report/DoAn.pdf`
- `research/docs/DoAn_Report/TASK.md`
- `research/docs/DoAn_Report/CONTENT_BANK.md`
- `research/docs/DoAn_Report/Danh_sach_tai_lieu_tham_khao.bib`

### Validation

- LaTeX build: `DoAn.pdf` 30 trang biên dịch sạch hoàn toàn.
- Project tests: 2/2 passed.
- Benchmark tests: 35/35 passed.

### Decisions / findings

- Toàn bộ khung 6 chương đã khóa theo định hướng nghiên cứu binary analysis, loại bỏ hoàn toàn các khung sườn phần mềm ứng dụng / use case của template cũ.


## 2026-10-22 — T-20261022-01 — Dọn dẹp tàn dư và chuẩn hóa thư mục gốc

Status at end: DONE
Task context: [TASK.md](TASK.md)

### What was done

- Đã lập và phê duyệt kế hoạch dọn dẹp toàn diện workspace (`cleanup_plan.md`).
- Đối chiếu hash kiểm tra giữa `docs/` cũ và `research/docs/`; tạo bản nén sao lưu an toàn `archive/backup_legacy_docs_root.zip` (1.6 MB) và `archive/backup_legacy_root_shims.zip`.
- Xóa các thư mục rỗng và cache: `tools/`, `results/`, `maintenance/`.
- Xóa thư mục `docs/` cũ ở thư mục gốc (vốn tồn đọng từ đợt migration 18/10 do Windows lock file PDF); triệt tiêu hoàn toàn nguy cơ mở nhầm file PDF/báo cáo cũ.
- Gỡ bỏ các shims tương thích ngược đã lỗi thời: `src/`, `benchmarks/`, `tests/`, `scripts/`.
- Di chuyển các file ghi nhận migration cũ vào `archive/migration-records/`: `TASK_REORGANIZE_BENCHMARK_V1_1.md`, `project_tree.txt`.
- Cập nhật `README.md` và `CONTEXT.md` phản ánh cấu trúc sạch 4 miền trách nhiệm.

### Evidence / files

- `archive/backup_legacy_docs_root.zip`
- `archive/backup_legacy_root_shims.zip`
- `archive/migration-records/`
- `README.md`
- `CONTEXT.md`

### Validation

- `python -m unittest discover project/tests`: 2/2 passed.
- `python -m unittest discover benchmark/tests`: 35/35 passed.
- `python -m benchmark.cli --help`: passed.
- `latexmk` build `DoAn.pdf` tại `research/docs/DoAn_Report/`: up-to-date, 0 lỗi.
- Cây thư mục gốc sạch sẽ, chỉ gồm 4 miền chuẩn (`project/`, `benchmark/`, `research/`, `workspace/`) và các thư mục dữ liệu lịch sử/môi trường cục bộ (`runs/`, `output/`, `archive/`, `.local/`).

### Decisions / findings

- Không giữ lại các shims mỏng vì toàn bộ codebase và tài liệu đã chuyển sang import trực tiếp chuẩn mới.


## 2026-10-24 — T-20261024-01 — Khởi động kế hoạch khảo sát gap và tích hợp BPA

Status at end: IN_PROGRESS
Task context: [TASK.md](TASK.md)

### What was done

- Lập và phê duyệt kế hoạch việc cần làm 5 giai đoạn thích ứng với hiện trạng của repository:
  1. Phân tích thực trạng và chứng minh giá trị của gap Ghidra (mã nguồn `jumptable.cc` và khảo sát mẫu C thực tế).
  2. Cập nhật cơ sở học thuật Block-based Points-to Analysis (BPA - NDSS 2021) và Mô hình bộ nhớ khối (CompCert 2008) vào luận văn; loại bỏ hoàn toàn Amme et al. (2000).
  3. Mở rộng evaluator `finite_set.py` hỗ trợ toán tử `LOAD` trên memory block tĩnh theo Block Model.
  4. Đóng gói Ghidra Java Extension bản địa (`RV32IBPARecoveryPlugin.java`) tự động phục hồi và ghi đè CFG in-place.
  5. Nghiệm thu toàn diện trên benchmark suite và cập nhật context.
- Khởi tạo nhiệm vụ `T-20261024-01` trong `TASK.md`, cập nhật `CONTEXT.md`.

### Evidence / files

- `TASK.md`
- `CONTEXT.md`
- `WORKLOG.md`
- `research/analysis/evidence/input_2.txt`
- `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`

### Validation

- Kiểm tra tính nhất quán của hệ thống context phân cấp theo `AGENTS.md`.

### Decisions / findings

- Đã loại bỏ hoàn toàn việc trích dẫn thuật toán Amme et al. (2000) do không phù hợp bài toán.
- Khung lý thuyết phục hồi gián tiếp trên High P-code SSA thống nhất theo phương pháp BPA và Block Memory Model.

### Why work stopped

Checkpoint khởi tạo task và đăng ký context thành công.

### Exact next step

Triển khai Giai đoạn 1: Khai thác trực tiếp các mẫu kiểm chứng đã có (`T3_nested`, `S3_nested_assembled` biên dịch qua GCC/Clang trong WSL, và bằng chứng audit Ghidra `input_2.txt`), cập nhật Mục 2.3, 2.5 và 2.6 trong `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`.


## 2026-10-24 — T-20261024-01 — Hoàn thành Giai đoạn 1: Phân tích thực trạng và chứng minh giá trị Gap Ghidra

Status at end: IN_PROGRESS
Task context: [TASK.md](TASK.md)

### What was done

- Hoàn thiện toàn diện Mục 2.3 trong `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`:
  + Phân tích cơ chế phân loại lệnh nhảy gián tiếp trong SLEIGH RV32I (`jalr rd, rs1, imm` thành `CALLIND` khi `rd = ra/t0`, `BRANCHIND` khi `rd = x0` / `jr`).
  + Phân tích quy trình trì hoãn (`tablelist.push_back`) tại `flow.cc` và tiền xử lý rút gọn biểu thức SSA (`partial Funcdata`, Action "jumptable") tại `funcdata_block.cc`.
  + Phân tích cơ chế thất bại do bùng nổ miền giá trị `CircleRange` (vượt ngưỡng `max_jumptable_size = 1024`) trong mô hình `JumpBasic` (`jumptable.cc`).
  + Phân tích nút thắt cấu trúc $\phi$-node trong `JumpBasic2`: hàm `findUnnormalized()` bị ràng buộc cứng với `numInput() == 2`, ném `LowlevelError("Backward normalization not implemented")` khi gặp cấu trúc $\phi$ đa nhánh hoặc lồng nhau.
  + Phân tích cơ chế cắt cụt `truncateIndirectJump`: giáng cấp `BRANCHIND` thành `CALLIND` kèm cảnh báo `"Too many branches"` và `"Treating indirect jump as call"`.
- Hoàn thiện Mục 2.5 trong `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`:
  + Làm rõ nguyên nhân `T3_nested` chỉ phục hồi 2/3 đích (bỏ sót `0x10060`, recall 66.7%) do vi phạm giả định đường thẳng của `JumpBasic` và vượt giới hạn 2 đầu vào của `JumpBasic2`.
  + Bổ sung bằng chứng thực nghiệm độc lập từ `S3_nested_assembled` được biên dịch qua GCC 15.2.0 và Clang 21.1.8 trong WSL, chứng minh lỗi tương tự tái lập trên mã nhị phân thực tế.
  + Phân tích sự phân tầng giữa tầng phân tích hợp ngữ Program Database (vẫn đủ reference) và tầng High P-code Decompiler (bị gãy CFG).
- Hoàn thiện Mục 2.6 trong `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`:
  + Định nghĩa bản chất khoảng trống kỹ thuật: thiếu miền trừu tượng tập hữu hạn cho các điểm hội tụ $\phi$, phụ thuộc mẫu cấu trúc cứng nhắc, cơ chế fallback phá vỡ ngữ nghĩa.
  + Lượng hóa 3 giá trị thực tiễn: Bảo toàn tính toàn vẹn CFG (khôi phục 33.3% cạnh bị mất, xóa bỏ unreachable code), Nâng cao độ trung thực Decompiler (khôi phục cấu trúc `switch-case`, xóa bỏ `CALLIND` giả mạo và cảnh báo nhiễu), và Hỗ trợ phòng thủ an ninh CFI / phân tích gadget JOP.
  + Xác lập hệ thống 8 yêu cầu kỹ thuật đối với giải pháp đề xuất.
- Kiểm tra biên dịch LaTeX: `DoAn.pdf` (38 trang) biên dịch sạch 100% qua `latexmk` không có lỗi.
- Kiểm tra bảo toàn toàn bộ bộ kiểm thử: 2/2 project unit tests và 35/35 benchmark tests đạt pass 100%.

### Evidence / files

- `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`
- `research/docs/DoAn_Report/DoAn.pdf`
- `research/analysis/evidence/input_2.txt`
- `TASK.md`
- `WORKLOG.md`

### Validation

- `latexmk -pdf -interaction=nonstopmode DoAn.tex`: Exit code 0, tạo `DoAn.pdf` (38 trang).
- `python -m unittest discover -s project/tests -v`: 2/2 passed.
- `python -m unittest discover -s benchmark/tests -v`: 35/35 passed.

### Decisions / findings

- Luận văn khẳng định Ghidra đã có hạ tầng phân tích dòng dữ liệu ngược (SSA backward data-flow), do đó đóng góp của đồ án được định vị chính xác là đề xuất giải thuật xử lý điểm hội tụ $\phi$ (`MULTIEQUAL`) qua mô hình tập giá trị hữu hạn (BPA / Block Model), thay vì tuyên bố chung chung là "bổ sung backward data-flow".

### Why work stopped

Hoàn thành trọn vẹn toàn bộ tiêu chí nghiệm thu của Giai đoạn 1. Sẵn sàng chuyển tiếp sang Giai đoạn 2.

### Exact next step

Triển khai Giai đoạn 2: Bổ sung trích dẫn BPA (NDSS 2021) và Block Model (JAR 2008) vào `Danh_sach_tai_lieu_tham_khao.bib`, cập nhật bảng đối chuẩn Mục 2.2 Chương 2 và soạn thảo Mục 3.7 Chương 3.


## 2026-10-24 — T-20261024-01 — Cập nhật hoàn chỉnh Chương 1 và Chương 2 báo cáo luận văn

Status at end: IN_PROGRESS
Task context: [TASK.md](TASK.md)

### What was done

- **Cập nhật BibTeX (`Danh_sach_tai_lieu_tham_khao.bib`)**:
  + Bổ sung trích dẫn bài báo BPA (Kim et al., NDSS 2021) và Mô hình bộ nhớ khối của CompCert (Leroy & Blazy, JAR 2008).
- **Cập nhật Chương 1 (`Chuong/1_Gioi_thieu.tex`)**:
  + Tích hợp nền tảng lý thuyết BPA (NDSS 2021) và Mô hình bộ nhớ khối vào Mục 1.2 và Mục 1.3; làm rõ nguyên lý loại bỏ theo dõi numeric offset để triệt tiêu hiện tượng bùng nổ khoảng giá trị.
- **Cập nhật Chương 2 (`Chuong/2_Khao_sat.tex`)**:
  + Mục 2.2: Bổ sung đoạn phân tích chuyên sâu về Block-based Points-to Analysis (BPA), giải thích lý do VSA truyền thống thất bại do *numeric offset tracking*; cập nhật Bảng~\ref{tab:related_work} (Bảng 2.1) đối chuẩn BPA và phương pháp của đồ án.
  + Mục 2.6.2: Tái cấu trúc trả lời toàn diện câu hỏi "Bức tranh thực tế" qua 3 mảnh ghép (nguồn gốc sinh mã thực tế từ FSM/protocol parser/RTOS event dispatcher; thảm họa decompile hạ cấp `CALLIND`, cắt vụn hàm và tạo hàm mồ côi; nguy cơ an ninh CFI/RPA đối với vi điều khiển RV32I); bổ sung Bảng~\ref{tab:practical_comparison} đối soát trực quan giữa Ghidra gốc và giải pháp đề xuất.
- **Nghiệm thu biên dịch**:
  + Biên dịch sạch 100% bằng `latexmk`: `DoAn.pdf` tăng lên 40 trang, 0 error, 0 undefined citation/reference.
  + Chương 3 được tạm hoãn theo chỉ đạo của người dùng.

### Evidence / files

- `research/docs/DoAn_Report/Chuong/1_Gioi_thieu.tex`
- `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`
- `research/docs/DoAn_Report/Danh_sach_tai_lieu_tham_khao.bib`
- `research/docs/DoAn_Report/DoAn.pdf`
- `TASK.md`
- `WORKLOG.md`

### Validation

- `latexmk -pdf -interaction=nonstopmode DoAn.tex`: Exit code 0, tạo `DoAn.pdf` (40 trang).

### Decisions / findings

- Chương 1 và 2 đã thiết lập một hệ thống lập luận hoàn chỉnh, chặt chẽ từ bài toán thực tế, bằng chứng audit mã nguồn Ghidra Decompiler, đến phương pháp luận BPA / Block Memory Model.

### Exact next step

Chuyển sang Giai đoạn 3: Mở rộng `project/src/riscv_recovery/finite_set.py` để hỗ trợ toán tử `LOAD` từ memory block tĩnh theo Block Model của BPA, bổ sung unit test trong `project/tests/test_finite_set.py`.


## 2026-10-30 — T-20261024-01 — Đúc rút Workspace Skill project-context-analysis

Status at end: IN_PROGRESS
Task context: [TASK.md](TASK.md)

### What was done

- Người dùng gọi lệnh `/learn` yêu cầu đúc rút kỹ năng tìm kiếm và phân tích context hiện tại của dự án.
- Phân tích nguyên nhân gốc rễ (Root Cause Analysis): giải quyết hiện tượng "Cold Start Amnesia" khi bắt đầu phiên hội thoại mới, loại bỏ nguy cơ nghi ngờ mã nguồn/benchmark chưa commit hoặc đề xuất làm lại các bước đã hoàn tất (như mẫu C, audit Ghidra C++ decompiler).
- Soạn thảo đề xuất `learning_proposal.md` theo quy chuẩn `AGENTS.md` và `agy-customizations`, nhận được sự phê duyệt của người dùng.
- Hiện thực Workspace Skill tại `.agent/skills/project-context-analysis/SKILL.md` gồm quy trình 4 giai đoạn chuẩn mực:
  1. Duyệt cây ngữ cảnh phân cấp (`AGENTS.md` -> Root `CONTEXT.md` -> Authoritative `TASK.md` -> Scoped `CONTEXT.md`).
  2. Xác minh chân lý kỹ thuật bằng lệnh CLI tất định (`git status`, `git log`, unit tests).
  3. Bộ lọc "Do Not Redo" & bảo toàn ranh giới 4 miền trách nhiệm.
  4. Giao thức cập nhật và bàn giao ngữ cảnh phân tách 3 trách nhiệm (CONTEXT vs TASK vs WORKLOG).

### Evidence / files

- `.agent/skills/project-context-analysis/SKILL.md`
- `learning_proposal.md`
- `WORKLOG.md`

### Validation

- `python -m unittest discover project/tests`: 2/2 passed.
- `python -m unittest discover benchmark/tests`: 35/35 passed.
- `git status`: nhận diện chính xác file skill mới tại `.agent/skills/project-context-analysis/SKILL.md`.

### Decisions / findings

- Đóng gói quy trình thành Workspace Skill (thay vì Rule) để cung cấp runbook hành động cụ thể cho Agent khi tái tạo ngữ cảnh.

### Exact next step

Tiếp tục Giai đoạn 3 của task `T-20261024-01`: Mở rộng `project/src/riscv_recovery/finite_set.py` cho toán tử `LOAD` theo Block Memory Model của BPA.

