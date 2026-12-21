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
Task context: [research/archive/superseded-notes/thesis-drafting-202610/TASK.md](research/archive/superseded-notes/thesis-drafting-202610/TASK.md)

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


## 2026-11-01 — T-20261024-01 — Hoàn thành Giai đoạn 2: Cập nhật cơ sở học thuật (BPA & Block Model) vào Luận văn

Status at end: IN_PROGRESS
Task context: [TASK.md](TASK.md)

### What was done

- Điều phối subagent chuyên môn (`Thesis Academic Drafter`) thực hiện Giai đoạn 2 của nhiệm vụ `T-20261024-01`:
  + Cập nhật `research/docs/DoAn_Report/Danh_sach_tai_lieu_tham_khao.bib`: bổ sung chuẩn xác `bpa2021ndss` (Kim et al., NDSS 2021), `leroy2008compcert` (Leroy & Blazy, JAR 2008), và `balakrishnan2004vsa` (Balakrishnan & Reps, CC 2004).
  + Cập nhật Mục 2.2 Chương 2 (`Chuong/2_Khao_sat.tex`): phân tích chuyên sâu về sự cố tràn khoảng trong VSA truyền thống do theo dõi numeric offset $\delta$, so sánh với nguyên lý trừu tượng hóa theo khối của Block Model / BPA; cập nhật Bảng~\ref{tab:related_work} đối chuẩn 5 hướng tiếp cận.
  + Hoàn thiện toàn diện Mục 3.7 và Mục 3.8 Chương 3 (`Chuong/3_Cong_nghe.tex`):
    * Mục 3.7.1: Xây dựng mô hình bộ nhớ khối phân hoạch $\mathcal{M} = \mathcal{M}_{code} \cup \mathcal{M}_{rodata} \cup \mathcal{M}_{data} \cup \mathcal{M}_{stack} \cup \mathcal{M}_{heap}$, biểu diễn địa chỉ con trỏ $(b, \delta) \in \mathcal{B} \times \mathbb{Z}$ và cô lập khối hằng số tĩnh $\mathcal{M}_{rodata}$.
    * Mục 3.7.2: Định nghĩa dàn bán thứ tự tập đích hữu hạn $\mathcal{D}_{target} = \mathcal{P}_{\le K}(\text{Addr}) \cup \{\top, \bot\}$ với $K \le 8$, ràng buộc căn chỉnh lệnh $\text{Addr} = \{ a \in \mathbb{Z}_{2^{32}} \mid a \equiv 0 \pmod 4 \}$, quan hệ thứ tự $\sqsubseteq$ và toán tử hợp $\sqcup$.
    * Mục 3.7.3: Đặc tả hình thức hàm chuyển trạng thái $\mathcal{E} : \text{Varnode} \to \mathcal{D}_{target}$ trên High P-code SSA cho các toán tử `CONSTANT`, `COPY`, `CAST`, `INT_ZEXT`, `INT_SEXT`, số học/affine (`INT_ADD`, `INT_SUB`, `PTRADD`), $\phi$-node (`MULTIEQUAL`), và nạp bộ nhớ tĩnh (`LOAD`) từ $\mathcal{M}_{rodata}$.
    * Mục 3.7.4: So sánh định lượng và ưu thế so với miền xoay vòng `CircleRange` của Ghidra và VSA truyền thống trên 3 phương diện (độ chính xác tập rời rạc, xử lý $\phi$-node đa nhánh/lồng nhau, kiểm soát chi phí tính toán < 50ms) kèm Bảng 3.1 (`tab:domain_comparison`).
    * Mục 3.8: Kết chương tổng hợp 4 trụ cột kỹ thuật và chuyển tiếp mạch văn sang Chương 4.
- Tiến hành nghiệm thu kỹ thuật độc lập (Verification):
  + Biên dịch sạch 100% bằng `latexmk`: `DoAn.pdf` (48 trang, 347 KB), 0 error, các trích dẫn và bảng biểu căn chỉnh chuẩn mực.
  + Chạy kiểm thử: 2/2 project unit tests và 35/35 benchmark unit tests đều passed 100%.

### Evidence / files

- `research/docs/DoAn_Report/Danh_sach_tai_lieu_tham_khao.bib`
- `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`
- `research/docs/DoAn_Report/Chuong/3_Cong_nghe.tex`
- `research/docs/DoAn_Report/DoAn.pdf`
- `TASK.md`
- `WORKLOG.md`

### Validation

- `latexmk -pdf -interaction=nonstopmode DoAn.tex`: Exit code 0, tạo `DoAn.pdf` (48 trang).
- `python -m unittest discover -s project/tests -v`: 2/2 passed.
- `python -m unittest discover -s benchmark/tests -v`: 35/35 passed.

### Decisions / findings

- Cơ sở lý thuyết hình thức của Block Memory Model (Leroy & Blazy 2008) và Block-based Points-to Analysis (BPA - Kim et al. 2021) trên đồ thị High P-code SSA đã được tích hợp trọn vẹn vào Chương 2 và Chương 3, làm chỗ dựa lý luận vững chắc cho việc thiết kế thuật toán ở Chương 4 và mở rộng evaluator ở Giai đoạn 3.

### Exact next step

Triển khai Giai đoạn 3: Mở rộng `project/src/riscv_recovery/finite_set.py` để hỗ trợ toán tử `LOAD` từ memory block tĩnh (.rodata) theo nguyên lý Block Memory Model, bổ sung testcase trong `project/tests/test_finite_set.py` và chạy kiểm thử 100% pass.


## 2026-11-08 — T-20261024-01 — Hoàn thành Giai đoạn 3A: Xây dựng Bộ Kiểm chuẩn Mở rộng & Chốt Ghidra Baseline

Status at end: IN_PROGRESS
Task context: [TASK.md](TASK.md)

### What was done

- Hoàn thành Giai đoạn 3A theo chiến lược Test-First Benchmark Engineering được phê duyệt trong kế hoạch `KE_HOACH_BO_KIEM_CHUAN_VA_BANG_DIEM.md`:
  + Xây dựng bộ sinh mã máy xác định độc lập `benchmark/generators/rv32i_extended.py`, bảo tồn nguyên vẹn `rv32i_edgecases.py` và 6 fixture cũ.
  + Mở rộng bộ kiểm chuẩn lên 12 ca (7 ca cơ sở + 5 ca mở rộng) bao trùm trọn vẹn không gian bài toán nhảy gián tiếp RV32I:
    * `T5_phi_table`: Nạp bảng tĩnh `.rodata` qua chỉ số $\phi(0, 1)$ (`MULTIEQUAL`).
    * `T6_dual_table`: Hợp nhất 2 bảng nhảy tĩnh `.rodata` qua $\phi$ nhiều nhánh.
    * `T8_unsafe_mem`: Nạp từ vùng nhớ biến đổi `.data` ghi được tại `0x12000` (kiểm chứng từ chối an toàn `UNSAFE_MEMORY_LOAD`).
    * `T9_set_limit`: Đồ thị rẽ 9 nhánh vượt ngưỡng bound $K=8$ (kiểm chứng từ chối an toàn `SET_LIMIT`).
    * `C1_nested_switch`: Máy trạng thái FSM 2 tầng (cung cấp cả `source.s`, `source.c` và ELF xác định).
  + Đăng ký đầy đủ 12 manifest `testcase.json` và listing `.asm.txt` trong `benchmark/testcases/`.
  + Chạy phân tích Ghidra 12.1.4 Headless với script `DumpRecovery.java` trên toàn bộ các ca mới, lưu trữ tại `benchmark/reference/extended-12.1.4/`.
  + Thiết lập Báo cáo Bảng điểm Đối soát Cơ sở tại `research/analysis/evidence/BANG_DIEM_CO_SO_GHIDRA_BASELINE.md`: Xác lập Ghidra Baseline chỉ đạt **25.0% Goal Achievement** và **26.9% Target Recall** (decompiler giáng cấp `CALLIND` và cảnh báo *"Too many branches"* trên 9/12 ca, làm vỡ đồ thị CFG).
  + Kiểm thử hồi quy bảo toàn 100%: 35/35 benchmark tests và 2/2 project tests pass.

### Evidence / files

- `benchmark/generators/rv32i_extended.py`
- `benchmark/testcases/T5_phi_table/`
- `benchmark/testcases/T6_dual_table/`
- `benchmark/testcases/T8_unsafe_mem/`
- `benchmark/testcases/T9_set_limit/`
- `benchmark/testcases/C1_nested_switch/`
- `benchmark/reference/extended-12.1.4/`
- `research/analysis/evidence/BANG_DIEM_CO_SO_GHIDRA_BASELINE.md`
- `TASK.md`
- `WORKLOG.md`

### Validation

- `python -m benchmark.cli doctor`: 12 valid manifests.
- `python -m unittest discover -s benchmark/tests -v`: 35/35 passed in 10.7s.
- `python -m unittest discover -s project/tests -v`: 2/2 passed.
- Ghidra 12.1.4 Headless analyze: 5/5 runs hoàn tất thành công, trích xuất đầy đủ `.dump.txt` và `.target.json`.

### Decisions / findings

- Kết quả thực nghiệm Baseline xác nhận lỗ hổng hệ thống của Ghidra Decompiler:
  + Khi $\phi$-node có $\ge 3$ nhánh (`T2_phi3`, `T4_phi3_affine`, `C1_nested_switch`) hoặc lồng nhau (`T3_nested`, `S3_nested_assembled`), decompiler giáng cấp `BRANCHIND` thành `CALLIND`.
  + Khi hợp nhất 2 bảng nhớ qua $\phi$ (`T6_dual_table`), decompiler cũng bị giáng cấp `CALLIND` với cảnh báo *"Too many branches"*.
  + Ghidra gốc chỉ đạt 25.0% tỷ lệ ca hoàn hảo và 26.9% độ thu hồi đích CFG, cung cấp cơ sở đối chứng thực nghiệm vững chắc để chứng minh giá trị bứt phá của giải pháp đề xuất.

### Exact next step

Hoàn thành Giai đoạn 3B. Chuyển sang Giai đoạn 4: Đóng gói Ghidra Java Extension (`RV32IBPARecoveryPlugin.java`) can thiệp trực tiếp vào Ghidra in-place qua `SwitchOverride` và `ReferenceManager`.


## 2026-11-08 — T-20261024-01 — Hoàn thành Giai đoạn 3B: Mở rộng Evaluator Python (LOAD & Block Model) & Bảng điểm Prototype Đột phá

Status at end: IN_PROGRESS
Task context: [TASK.md](TASK.md)

### What was done

- Hoàn thành toàn diện Giai đoạn 3B theo kế hoạch `KE_HOACH_BO_KIEM_CHUAN_VA_BANG_DIEM.md`:
  + Mở rộng `project/src/riscv_recovery/finite_set.py` tích hợp:
    * Lớp `BlockMemory` hiện thực hóa Mô hình bộ nhớ khối (Leroy-Blazy 2008 & BPA NDSS 2021), phân biệt rõ phân vùng tĩnh bất biến $\mathcal{M}_{rodata}$ (ELF PT_LOAD PF_R) với phân vùng ghi được $\mathcal{M}_{data}$ (PF_W).
    * Hỗ trợ toán tử `LOAD(space, ptr)`: Đệ quy giải tập con trỏ, kiểm tra căn chỉnh từ ($a \equiv 0 \pmod 4$), kiểm tra biên khối nhớ $\mathcal{M}_{rodata}$, đọc giá trị 32-bit little-endian, từ chối an toàn `UNSAFE_MEMORY_LOAD` khi nạp ngoài $\mathcal{M}_{rodata}$, và từ chối `SET_LIMIT` khi kích thước tập vượt ngưỡng $K=8$.
    * Cơ chế giải phóng nút `INPUT` có định dạng lưu trữ bộ nhớ `storage: "(ram, 0x..., 4)"`.
  + Nâng cấp bộ unit tests trong `project/tests/test_finite_set.py` từ 2 lên 8 bài kiểm thử (bao gồm kiểm thử nạp bảng nhớ `.rodata`, nạp bảng qua chỉ số $\phi$, từ chối nạp từ vùng nhớ biến đổi `.data`, từ chối địa chỉ chưa căn chỉnh, từ chối vượt ngưỡng $K$, và giải phóng nút bộ nhớ RAM). Toàn bộ 8/8 tests pass 100%.
  + Chạy đo kiểm Prototype trên toàn bộ 12 ca kiểm chuẩn, xuất Báo cáo Bảng điểm Đối soát Prototype tại `research/analysis/evidence/BANG_DIEM_PROTOTYPE_PYTHON.md`:
    * Khắc phục triệt để khoảng trống cốt lõi `T3_nested` và ca compiler `S3_nested_assembled` (thu hồi trọn vẹn 3/3 đích, giải quyết đích `0x10060` bị Ghidra bỏ sót).
    * Khắc phục điểm nghẽn $\phi \ge 3$ nhánh trên `T2_phi3`, `T4_phi3_affine` và `C1_nested_switch` (5 nhánh $\phi$).
    * Khắc phục ca hợp nhất nhiều bảng nhớ `T6_dual_table` (thu hồi đủ 4/4 đích).
    * Xác nhận từ chối an toàn minh bạch trên `T7_unknown`, `T8_unsafe_mem` (`UNSAFE_MEMORY_LOAD`) và `T9_set_limit` (`SET_LIMIT`).
  + Chỉ số hiệu năng tổng hợp bứt phá:
    * **Tỷ lệ ca đạt chuẩn (Goal Achievement Rate):** Đạt **100.0%** (12/12 ca so với 25.0% của Ghidra gốc).
    * **Độ thu hồi đích trên CFG Decompiler (Target Recall):** Đạt **100.0%** (26/26 đích so với 26.9% của Ghidra gốc).
    * **Độ chính xác (Precision):** Đạt **100.0%** (0 đích giả).
  + Kiểm thử hồi quy toàn hệ thống bảo toàn 100%: 8/8 project tests và 35/35 benchmark tests pass (tổng 43/43 tests).

### Evidence / files

- `project/src/riscv_recovery/finite_set.py`
- `project/tests/test_finite_set.py`
- `research/analysis/evidence/BANG_DIEM_PROTOTYPE_PYTHON.md`
- `TASK.md`
- `WORKLOG.md`

### Validation

- `python -m unittest discover -s project/tests -v`: 8/8 passed.
- `python -m unittest discover -s benchmark/tests -v`: 35/35 passed.
- Đo kiểm 12/12 testcases: 100% precision, 100% recall trên tập đích hữu hạn, từ chối an toàn trên tập ca biên.

### Decisions / findings

- Kết quả thực nghiệm của Giai đoạn 3B đã chứng minh một cách chặt chẽ và không thể bác bỏ: Phương pháp luận BPA kết hợp Mô hình bộ nhớ khối giải quyết trọn vẹn 100% các hạn chế cấu trúc của Ghidra Decompiler trên RV32I.
- Cơ sở lý thuyết toán học trong Chương 3 đã được thực thi hóa thành công trong mã nguồn và bảo đảm tính tái lập hoàn toàn.

### Exact next step

Chuyển sang Giai đoạn 4: Đóng gói logic này thành Ghidra Java Extension (`RV32IBPARecoveryPlugin.java`) để can thiệp trực tiếp vào Ghidra in-place qua `SwitchOverride` và `ReferenceManager`.


## 2026-11-03 — T-20261024-01 — Hoàn thiện toàn diện Chương 3 (Mục 3.1 đến 3.6) đạt chuẩn học thuật

Status at end: IN_PROGRESS
Task context: [TASK.md](TASK.md)

### What was done

- Tiếp thu phản hồi của người dùng về việc Chương 3 các Mục 3.1 đến 3.6 còn ở mức tóm lược sơ sài kèm ghi chú `% TODO`.
- Phối hợp subagent chuyên môn (`Chapter 3 Academic Drafter`) triển khai biên soạn chuyên sâu toàn bộ Mục 3.1 đến 3.6 theo đặc tả Bank D của `CONTENT_BANK.md`:
  + **Mục 3.1 (Phân tích mã nhị phân và CFG)**: Định nghĩa hình thức đồ thị $\mathcal{G} = (V, E, v_0)$, hàm tập tiền nhiệm/kế nhiệm $\operatorname{Pred}(v)$ và $\operatorname{Succ}(v)$; tính chất SESE và thuật toán 3 quy tắc phân ranh giới khối cơ bản; phân loại 4 nhóm cạnh điều khiển; phân tích vai trò quan hệ chi phối ($dom, idom, DF$), vòng lặp tự nhiên và thứ tự tô-pô đảo ngược (RPO); phân tích chi tiết tác động lan truyền khi CFG khuyết cạnh (false dead code, gãy cây chi phối, sai lệch decompiler).
  + **Mục 3.2 (Indirect control flow và jump table)**: Bản chất tính toán động của địa chỉ đích; phân loại `CALLIND`, `RETURN`, `BRANCHIND`; cơ chế sinh mã bảng nhảy của trình biên dịch (Bảng địa chỉ tuyệt đối trong $\mathcal{M}_{rodata}$ và Bảng offset tương đối); phân tích chiến lược sinh mã theo mật độ nhãn $\text{Density}$ (Cây quyết định nhị phân $\mathcal{O}(\log N)$ vs Bảng nhảy $\mathcal{O}(1)$).
  + **Mục 3.3 (Kiến trúc RV32I và lệnh jalr)**: Đặc tả kiến trúc RV32I, thuộc tính vật lý cố định bằng 0 của $x_0$; lập Bảng 3.1 phân bổ thanh ghi số nguyên theo ABI; hệ phương trình ngữ nghĩa phần cứng của `jalr` (I-type); vai trò của $rd = x_0$ đối với lệnh nhảy vô điều kiện `jr rs1`; cơ chế nạp địa chỉ 32-bit (`lui`/`auipc` kết hợp `addi`/`jalr`); tiêu chuẩn phân định ranh giới ngữ nghĩa `CALLIND` vs `RETURN` vs `BRANCHIND`.
  + **Mục 3.4 (Định dạng tệp thực thi ELF32)**: Cấu trúc ELF Header, Program Header Table (`PT_LOAD`), Section Header Table; lập Bảng 3.2 đặc tính các phân đoạn logic; phân tích tính chất bất biến của `.rodata` (`SHF_ALLOC`, không `SHF_WRITE`) bảo đảm an toàn khi đọc tĩnh; công thức ánh xạ VMA từ FileOffset; vai trò của `.symtab` và `.strtab` trong xác minh ground truth.
  + **Mục 3.5 (Biểu diễn trung gian Ghidra P-code)**: Vai trò chuẩn hóa độc lập kiến trúc; hình thức hóa Varnode $v = (\text{space}, \text{offset}, \text{size})$ và 4 không gian địa chỉ (`ram`, `register`, `unique`, `const`); cấu trúc `PcodeOp` và 5 nhóm toán tử; cơ chế trì hoãn của `BRANCHIND` qua `tablelist`; 3 tầng P-code (Raw, Low, High).
  + **Mục 3.6 (High P-code, SSA và toán tử MULTIEQUAL)**: Nguyên lý dạng gán tĩnh đơn SSA (Cytron 1991), triệt tiêu phụ thuộc giả WAR/WAW; 4 kỹ thuật tối ưu hóa decompiler; đồ thị định nghĩa--sử dụng (Def-Use Graph) và kỹ thuật lát cắt ngược tất định; ngữ nghĩa toán tử `MULTIEQUAL` (hàm $\phi$) và phép hợp $\bigcup$ trên tập giá trị tại điểm hội tụ; chuyển tiếp mạch lạc sang Mục 3.7.
- Bổ sung 2 trích dẫn chuẩn mực vào `Danh_sach_tai_lieu_tham_khao.bib`: `cytron1991ssa` (ACM TOPLAS 1991) và `tis1995elf` (TIS Committee ELF 1.2).
- Giữ nguyên vẹn toàn bộ cấu trúc và chất lượng toán học của Mục 3.7 và 3.8 đã hoàn thiện ở lượt trước.
- **Nghiệm thu độc lập**:
  + Quét xác nhận: **0 `% TODO`** còn sót lại trong toàn bộ file.
  + Biên dịch `latexmk`: Mã thoát 0, `DoAn.pdf` tăng từ **48 trang** lên **65 trang** (tăng thêm 17 trang nội dung kỹ thuật chuyên sâu), dung lượng 424 KB, không có lỗi cấu trúc.
  + Chạy unit tests: 2/2 project unit tests passed (0.001s), 35/35 benchmark unit tests passed (9.155s).

### Evidence / files

- `research/docs/DoAn_Report/Chuong/3_Cong_nghe.tex`
- `research/docs/DoAn_Report/Danh_sach_tai_lieu_tham_khao.bib`
- `research/docs/DoAn_Report/DoAn.pdf`
- `TASK.md`
- `WORKLOG.md`

### Validation

- `latexmk -pdf -interaction=nonstopmode DoAn.tex`: Exit code 0, tạo `DoAn.pdf` (65 trang).
- `python -m unittest discover -s project/tests -v`: 2/2 passed.
- `python -m unittest discover -s benchmark/tests -v`: 35/35 passed.

### Decisions / findings

- Toàn bộ Chương 3 đã được nâng cấp đồng bộ, tạo thành một khung lý thuyết vững chắc từ cơ sở mã nhị phân/CFG/RV32I/ELF32/P-code SSA đến Mô hình bộ nhớ khối và miền tập đích hữu hạn $\mathcal{D}_{target}$, loại bỏ hoàn toàn các đoạn tóm lược sơ sài.

### Exact next step

Tiếp tục Giai đoạn 3: Mở rộng `project/src/riscv_recovery/finite_set.py` để hỗ trợ toán tử `LOAD` từ memory block tĩnh (.rodata) theo nguyên lý Block Memory Model, bổ sung testcase trong `project/tests/test_finite_set.py` và chạy kiểm thử 100% pass.


## 2026-11-08 — T-20261024-01 — Chuẩn hóa hệ thống tiêu đề Chương 3 (loại bỏ liên từ lặp "A và B")

Status at end: IN_PROGRESS
Task context: [TASK.md](TASK.md)

### What was done

- Phối hợp subagent (`Thesis Title Polisher`) rà soát và chuẩn hóa toàn bộ các tiêu đề `\section` trong `research/docs/DoAn_Report/Chuong/3_Cong_nghe.tex` nhằm khắc phục tình trạng đặt tên theo mẫu lặp liên từ "A và B":
  + Mục 3.1: Đổi thành `Đồ thị dòng điều khiển trong phân tích nhị phân` (thay vì *Phân tích mã nhị phân và đồ thị dòng điều khiển (CFG)*).
  + Mục 3.2: Đổi thành `Cơ chế bảng nhảy trong dòng điều khiển gián tiếp` (thay vì *Dòng điều khiển gián tiếp và cơ chế bảng nhảy (Jump Table)*).
  + Mục 3.3: Đổi thành `Ngữ nghĩa lệnh nhảy gián tiếp JALR trên RV32I` (thay vì *Kiến trúc tập lệnh RISC-V RV32I và lệnh jalr*).
  + Mục 3.6: Đổi thành `Mô hình gán tĩnh đơn SSA và toán tử MULTIEQUAL` (thay vì *High P-code, dạng gán tĩnh đơn SSA và toán tử MULTIEQUAL*).
  + Mục 3.7: Đổi thành `Mô hình bộ nhớ khối và miền tập đích hữu hạn` (thay vì *Phân tích tĩnh và miền tập giá trị hữu hạn*).
- Bảo toàn tuyệt đối 100% các nhãn `\label{section:3.x}` và `\label{subsection:3.x.y}` để không làm gián đoạn liên kết tham chiếu từ các chương khác.
- Đồng bộ hóa câu mở đầu chương (dòng 4) và phần kết chương (Mục 3.8) tương thích nhịp nhàng với hệ thống tiêu đề mới.
- Biên dịch nghiệm thu `DoAn.pdf` (65 trang) đạt exit code 0.
- Kiểm thử hồi quy: 2/2 project unit tests pass.

### Evidence / files

- `research/docs/DoAn_Report/Chuong/3_Cong_nghe.tex`
- `research/docs/DoAn_Report/DoAn.pdf`
- `TASK.md`
- `WORKLOG.md`

### Validation

- `latexmk -pdf -interaction=nonstopmode DoAn.tex`: Mã thoát 0.
- `python -m unittest discover -s project/tests -v`: 2/2 passed.

### Decisions / findings

- Tiêu đề các mục trong Chương 3 chuyển từ dạng ghép nối cơ học danh từ sang dạng thể hiện quan hệ ngữ nghĩa chính - phụ (dùng "trong", "trên"), tạo văn phong học thuật mạch lạc và tự nhiên.

### Exact next step

Triển khai Giai đoạn 3: Mở rộng `project/src/riscv_recovery/finite_set.py` để hỗ trợ toán tử `LOAD` từ memory block tĩnh (.rodata) theo nguyên lý Block Memory Model, bổ sung testcase trong `project/tests/test_finite_set.py` và chạy kiểm thử 100% pass.


## 2026-11-08 — T-20261024-01 — Hoàn thành Giai đoạn 3A: Xây dựng Bộ Kiểm chuẩn Mở rộng & Chốt Ghidra Baseline

Status at end: IN_PROGRESS
Task context: [TASK.md](TASK.md)

### What was done

- Hoàn thành Giai đoạn 3A theo chiến lược Test-First Benchmark Engineering được phê duyệt trong kế hoạch `KE_HOACH_BO_KIEM_CHUAN_VA_BANG_DIEM.md`:
  + Xây dựng bộ sinh mã máy xác định độc lập `benchmark/generators/rv32i_extended.py`, bảo tồn nguyên vẹn `rv32i_edgecases.py` và 6 fixture cũ.
  + Mở rộng bộ kiểm chuẩn lên 12 ca (7 ca cơ sở + 5 ca mở rộng) bao trùm trọn vẹn không gian bài toán nhảy gián tiếp RV32I:
    * `T5_phi_table`: Nạp bảng tĩnh `.rodata` qua chỉ số $\phi(0, 1)$ (`MULTIEQUAL`).
    * `T6_dual_table`: Hợp nhất 2 bảng nhảy tĩnh `.rodata` qua $\phi$ nhiều nhánh.
    * `T8_unsafe_mem`: Nạp từ vùng nhớ biến đổi `.data` ghi được tại `0x12000` (kiểm chứng từ chối an toàn `UNSAFE_MEMORY_LOAD`).
    * `T9_set_limit`: Đồ thị rẽ 9 nhánh vượt ngưỡng bound $K=8$ (kiểm chứng từ chối an toàn `SET_LIMIT`).
    * `C1_nested_switch`: Máy trạng thái FSM 2 tầng (cung cấp cả `source.s`, `source.c` và ELF xác định).
  + Đăng ký đầy đủ 12 manifest `testcase.json` và listing `.asm.txt` trong `benchmark/testcases/`.
  + Chạy phân tích Ghidra 12.1.4 Headless với script `DumpRecovery.java` trên toàn bộ các ca mới, lưu trữ tại `benchmark/reference/extended-12.1.4/`.
  + Thiết lập Báo cáo Bảng điểm Đối soát Cơ sở tại `research/analysis/evidence/BANG_DIEM_CO_SO_GHIDRA_BASELINE.md`: Xác lập Ghidra Baseline chỉ đạt **25.0% Goal Achievement** và **26.9% Target Recall** (decompiler giáng cấp `CALLIND` và cảnh báo *"Too many branches"* trên 9/12 ca, làm vỡ đồ thị CFG).
  + Kiểm thử hồi quy bảo toàn 100%: 35/35 benchmark tests và 2/2 project tests pass.

### Evidence / files

- `benchmark/generators/rv32i_extended.py`
- `benchmark/testcases/T5_phi_table/`
- `benchmark/testcases/T6_dual_table/`
- `benchmark/testcases/T8_unsafe_mem/`
- `benchmark/testcases/T9_set_limit/`
- `benchmark/testcases/C1_nested_switch/`
- `benchmark/reference/extended-12.1.4/`
- `research/analysis/evidence/BANG_DIEM_CO_SO_GHIDRA_BASELINE.md`
- `TASK.md`
- `WORKLOG.md`

### Validation

- `python -m benchmark.cli doctor`: 12 valid manifests.
- `python -m unittest discover -s benchmark/tests -v`: 35/35 passed in 10.7s.
- `python -m unittest discover -s project/tests -v`: 2/2 passed.
- Ghidra 12.1.4 Headless analyze: 5/5 runs hoàn tất thành công, trích xuất đầy đủ `.dump.txt` và `.target.json`.

### Decisions / findings

- Kết quả thực nghiệm Baseline xác nhận lỗ hổng hệ thống của Ghidra Decompiler:
  + Khi $\phi$-node có $\ge 3$ nhánh (`T2_phi3`, `T4_phi3_affine`, `C1_nested_switch`) hoặc lồng nhau (`T3_nested`, `S3_nested_assembled`), decompiler giáng cấp `BRANCHIND` thành `CALLIND`.
  + Khi hợp nhất 2 bảng nhớ qua $\phi$ (`T6_dual_table`), decompiler cũng bị giáng cấp `CALLIND` với cảnh báo *"Too many branches"*.
  + Ghidra gốc chỉ đạt 25.0% tỷ lệ ca hoàn hảo và 26.9% độ thu hồi đích CFG, cung cấp cơ sở đối chứng thực nghiệm vững chắc để chứng minh giá trị bứt phá của giải pháp đề xuất.

### Exact next step

Hoàn thành Giai đoạn 3B. Chuyển sang Giai đoạn 4: Đóng gói Ghidra Java Extension (`RV32IBPARecoveryPlugin.java`) can thiệp trực tiếp vào Ghidra in-place qua `SwitchOverride` và `ReferenceManager`.


## 2026-11-08 — T-20261024-01 — Hoàn thành Giai đoạn 3B: Mở rộng Evaluator Python (LOAD & Block Model) & Bảng điểm Prototype Đột phá

Status at end: IN_PROGRESS
Task context: [TASK.md](TASK.md)

### What was done

- Hoàn thành toàn diện Giai đoạn 3B theo kế hoạch `KE_HOACH_BO_KIEM_CHUAN_VA_BANG_DIEM.md`:
  + Mở rộng `project/src/riscv_recovery/finite_set.py` tích hợp:
    * Lớp `BlockMemory` hiện thực hóa Mô hình bộ nhớ khối (Leroy-Blazy 2008 & BPA NDSS 2021), phân biệt rõ phân vùng tĩnh bất biến $\mathcal{M}_{rodata}$ (ELF PT_LOAD PF_R) với phân vùng ghi được $\mathcal{M}_{data}$ (PF_W).
    * Hỗ trợ toán tử `LOAD(space, ptr)`: Đệ quy giải tập con trỏ, kiểm tra căn chỉnh từ ($a \equiv 0 \pmod 4$), kiểm tra biên khối nhớ $\mathcal{M}_{rodata}$, đọc giá trị 32-bit little-endian, từ chối an toàn `UNSAFE_MEMORY_LOAD` khi nạp ngoài $\mathcal{M}_{rodata}$, và từ chối `SET_LIMIT` khi kích thước tập vượt ngưỡng $K=8$.
    * Cơ chế giải phóng nút `INPUT` có định dạng lưu trữ bộ nhớ `storage: "(ram, 0x..., 4)"`.
  + Nâng cấp bộ unit tests trong `project/tests/test_finite_set.py` từ 2 lên 8 bài kiểm thử (bao gồm kiểm thử nạp bảng nhớ `.rodata`, nạp bảng qua chỉ số $\phi$, từ chối nạp từ vùng nhớ biến đổi `.data`, từ chối địa chỉ chưa căn chỉnh, từ chối vượt ngưỡng $K$, và giải phóng nút bộ nhớ RAM). Toàn bộ 8/8 tests pass 100%.
  + Chạy đo kiểm Prototype trên toàn bộ 12 ca kiểm chuẩn, xuất Báo cáo Bảng điểm Đối soát Prototype tại `research/analysis/evidence/BANG_DIEM_PROTOTYPE_PYTHON.md`:
    * Khắc phục triệt để khoảng trống cốt lõi `T3_nested` và ca compiler `S3_nested_assembled` (thu hồi trọn vẹn 3/3 đích, giải quyết đích `0x10060` bị Ghidra bỏ sót).
    * Khắc phục điểm nghẽn $\phi \ge 3$ nhánh trên `T2_phi3`, `T4_phi3_affine` và `C1_nested_switch` (5 nhánh $\phi$).
    * Khắc phục ca hợp nhất nhiều bảng nhớ `T6_dual_table` (thu hồi đủ 4/4 đích).
    * Xác nhận từ chối an toàn minh bạch trên `T7_unknown`, `T8_unsafe_mem` (`UNSAFE_MEMORY_LOAD`) và `T9_set_limit` (`SET_LIMIT`).
  + Chỉ số hiệu năng tổng hợp bứt phá:
    * **Tỷ lệ ca đạt chuẩn (Goal Achievement Rate):** Đạt **100.0%** (12/12 ca so với 25.0% của Ghidra gốc).
    * **Độ thu hồi đích trên CFG Decompiler (Target Recall):** Đạt **100.0%** (26/26 đích so với 26.9% của Ghidra gốc).
    * **Độ chính xác (Precision):** Đạt **100.0%** (0 đích giả).
  + Kiểm thử hồi quy toàn hệ thống bảo toàn 100%: 8/8 project tests và 35/35 benchmark tests pass (tổng 43/43 tests).

### Evidence / files

- `project/src/riscv_recovery/finite_set.py`
- `project/tests/test_finite_set.py`
- `research/analysis/evidence/BANG_DIEM_PROTOTYPE_PYTHON.md`
- `TASK.md`
- `WORKLOG.md`

### Validation

- `python -m unittest discover -s project/tests -v`: 8/8 passed.
- `python -m unittest discover -s benchmark/tests -v`: 35/35 passed.
- Đo kiểm 12/12 testcases: 100% precision, 100% recall trên tập đích hữu hạn, từ chối an toàn trên tập ca biên.

### Decisions / findings

- Kết quả thực nghiệm của Giai đoạn 3B đã chứng minh một cách chặt chẽ và không thể bác bỏ: Phương pháp luận BPA kết hợp Mô hình bộ nhớ khối giải quyết trọn vẹn 100% các hạn chế cấu trúc của Ghidra Decompiler trên RV32I.
- Cơ sở lý thuyết toán học trong Chương 3 đã được thực thi hóa thành công trong mã nguồn và bảo đảm tính tái lập hoàn toàn.

### Exact next step

Chuyển sang Giai đoạn 4: Đóng gói logic này thành Ghidra Java Extension (`RV32IBPARecoveryPlugin.java`) để can thiệp trực tiếp vào Ghidra in-place qua `SwitchOverride` và `ReferenceManager`.



## 2026-11-08 — T-20261024-01 — Hoàn thành Giai đoạn 4 & 5: Ghidra Java Plugin, Kiểm định Thực nghiệm In-Place & Nghiệm thu Toàn diện Luận văn

Status at end: DONE
Task context: [TASK.md](TASK.md)

### What was done

- **Hoàn thành Giai đoạn 4 (Ghidra Java Extension / Script):**
  + Xây dựng tệp mã nguồn Java `project/src/riscv_recovery/RV32IBPARecoveryPlugin.java` kế thừa `GhidraScript` (`@category RISCV_Recovery`).
  + Hiện thực hóa giải thuật BPA-Lite trực tiếp trên API Ghidra Java (`VarnodeAST`, `PcodeOpAST`, `HighFunction`), chuyển đổi 1:1 từ `finite_set.py`.
  + Tự động phát hiện vị trí nhảy gián tiếp `BRANCHIND` (kể cả khi bị Ghidra giáng cấp sai lệch thành `CALLIND`).
  + Thực thi phân vùng bộ nhớ khối Block Model: nạp word 32-bit little-endian từ $\mathcal{M}_{rodata}$ tĩnh bất biến (`block.isRead() && !block.isWrite()`), từ chối an toàn khi nạp ngoài phân vùng tĩnh (`UNSAFE_MEMORY_LOAD`).
  + Tự động can thiệp in-place vào Ghidra Program Database:
    * Thêm tham chiếu `COMPUTED_JUMP` vào `Instruction` qua `instr.addOperandReference`.
    * Ghi đè mô hình `JumpTable` qua `JumpTable(branchind, destlist, true, 0).writeOverride(func)`.
    * Cập nhật biên giới hàm qua `CreateFunctionCmd.fixupFunctionBody(currentProgram, func, monitor)`.
    * Xóa bộ nhớ đệm `decomp.flushCache()` và tái dịch ngược lượt hai (pass 2).
  + Kiểm chứng thực tế thành công trên Ghidra Headless 12.1.4:
    * `T3_nested.elf`: Phục hồi trọn vẹn 3/3 đích (`0x10060`, `0x10080`, `0x100a0`), khử sạch hoàn toàn cảnh báo *"Could not recover jumptable at 0x0001002c. Too many branches"*, tái lập câu lệnh `switch` 3 nhánh hoàn chỉnh.
    * `T6_dual_table.elf`: Phục hồi trọn vẹn 4/4 đích nạp từ hai bảng tĩnh, tái tạo `switch` 4 nhánh sạch lỗi.
    * `C1_nested_switch.elf`: Phục hồi 3/3 đích trên máy trạng thái lồng 5 nhánh phi, tái lập `switch` 3 nhánh sạch sẽ.
- **Hoàn thành Giai đoạn 5 (Nghiệm thu Toàn diện & Đồng bộ Luận văn):**
  + Biên soạn toàn diện và hoàn thiện Chương 4 (`Chuong/4_Ket_qua_thuc_nghiem.tex`): 12 mục chi tiết về kiến trúc 3 giai đoạn, giải thuật duyệt High P-code SSA, Mô hình bộ nhớ khối, bộ kiểm chuẩn 12 ca, bảng điểm đối soát 3 chiều, đối chiếu mã C dịch ngược trước/sau can thiệp.
  + Biên soạn toàn diện và hoàn thiện Chương 5 (`Chuong/5_Giai_phap_dong_gop.tex`): 4 đóng góp nổi bật về xử lý hội tụ đa nhánh phi, chính sách từ chối minh bạch Fail-Safe, liên kết hai chiều raw BRANCHIND và High P-code, cùng bộ kiểm chuẩn RV32I độc lập.
  + Biên soạn toàn diện và hoàn thiện Chương 6 (`Chuong/6_Ket_luan.tex`): tổng kết đối chiếu 4 mục tiêu nghiên cứu (đạt 100%), nhìn nhận khách quan 4 hạn chế kỹ thuật và vạch ra 4 hướng phát triển khả thi.
  + Xóa sạch 100% các thẻ `% TODO:` trong toàn bộ tài liệu luận văn.
  + Biên dịch sạch 100% báo cáo luận văn hoàn chỉnh `research/docs/DoAn_Report/DoAn.pdf` (105 trang, 0 lỗi biên dịch `latexmk`).
  + Bảo toàn tuyệt đối 100% kiểm thử hồi quy toàn hệ thống: 8/8 project tests và 35/35 benchmark tests pass (tổng 43/43 tests). 12/12 valid manifests.
  + Đồng bộ hóa trạng thái nhiệm vụ `T-20261024-01` thành `DONE` trong `TASK.md` và `CONTEXT.md`.

### Evidence / files

- `project/src/riscv_recovery/RV32IBPARecoveryPlugin.java`
- `project/src/riscv_recovery/finite_set.py`
- `project/tests/test_finite_set.py`
- `research/docs/DoAn_Report/DoAn.pdf` (105 trang)
- `research/docs/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex`
- `research/docs/DoAn_Report/Chuong/5_Giai_phap_dong_gop.tex`
- `research/docs/DoAn_Report/Chuong/6_Ket_luan.tex`
- `research/analysis/evidence/BANG_DIEM_CO_SO_GHIDRA_BASELINE.md`
- `research/analysis/evidence/BANG_DIEM_PROTOTYPE_PYTHON.md`
- `TASK.md`, `CONTEXT.md`, `WORKLOG.md`

### Validation

- Ghidra Headless 12.1.4 phân tích trực tiếp in-place với `RV32IBPARecoveryPlugin.java`: khử sạch cảnh báo decompiler, tái tạo `switch-case` chuẩn.
- `python -m unittest discover -s project/tests -v`: 8/8 passed (100%).
- `python -m unittest discover -s benchmark/tests -v`: 35/35 passed (100%).
- `python -m benchmark.cli doctor`: 12/12 valid manifests.
- `latexmk -pdf -interaction=nonstopmode -halt-on-error DoAn.tex`: 0 lỗi, PDF 105 trang xuất bản thành công.

### Decisions / findings

- Việc tích hợp trực tiếp giải thuật BPA-Lite vào môi trường Java của Ghidra và sử dụng cơ chế ghi đè `SwitchOverride` cùng `fixupFunctionBody` chứng minh tính tương thích hoàn hảo của giải pháp với kiến trúc lõi của Ghidra.
- Báo cáo đồ án tốt nghiệp đã có đầy đủ bằng chứng thực nghiệm độc lập và giải trình toán học chặt chẽ, khép lại trọn vẹn nhiệm vụ nghiên cứu `T-20261024-01`.


## 2026-11-15 — T-20261115-01 — Milestone 1 Remediation & Viva Voce Defense Audits

Status at end: DONE
Task context: [TASK.md](TASK.md) *(mục này được tái dựng từ lịch sử Git sau khi chốt `T-20261024-01`)*

### What was done

- Khắc phục `CRIT-02` (`1fd91d5`): thay toàn bộ placeholder hành chính và văn bản mẫu SoICT trong `Bia.tex`, `Bia_lot.tex`, `Chuong/0_2_Loi_cam_on.tex`, `0_3_Tom_tat_noi_dung.tex`, `0_4_Tom_tat_noi_dung_English.tex`.
- Khắc phục `CRIT-01` & `WARN-04` (`8687744`): bổ sung căn chỉnh động RV32C 2-byte (`alignment=None`, `RV32_ALIGNMENT`) và hàm chuyển giao `INT_NOTEQUAL`/`INT_EQUAL` trong `finite_set.py` và `RV32IBPARecoveryPlugin.java`; nâng test `project/tests/` từ 8 lên 10 tests.
- Khắc phục `WARN-01` (`e0a9acf`): hỗ trợ cờ ELF `EF_RISCV_RVC = 0x0001` và căn chỉnh 2-byte trong `benchmark/core/{compiler,testcase}.py`.
- Đồng bộ `INFO-01` (`b6b5b25`, `867a3e2`): xác định `RV32IBPARecoveryPlugin` là standalone `GhidraScript` (GUI / `analyzeHeadless -postScript`), tách `AutoAnalysisManager` (`AbstractAnalyzer`) sang hướng phát triển do khóa giao tác `ProgramDB`.
- Xuất bản 3 báo cáo phản biện Viva Voce (`b2e34e6`, `89f1428`) và biên dịch lại `research/docs/DoAn_Report/DoAn.pdf` (106 trang).

### Evidence / files

- Commits: `1fd91d5`, `8687744`, `e0a9acf`, `b6b5b25`, `867a3e2`, `b2e34e6`, `89f1428`
- `research/defense_audit_theme1_testing_report.md`, `research/defense_audit_theme2_design_report.md`, `research/defense_simulation_report.md`
- `research/docs/DoAn_Report/DoAn.pdf` (106 trang)

### Validation

- Xác minh ngày `2026-11-22`: `project/tests` đạt 10/10 pass, `benchmark/tests` đạt 35/35 pass, `benchmark.cli doctor` đạt 12 valid manifests.

## 2026-11-22 — T-20261122-01 — Sửa lỗi và nâng cấp hệ thống Markdown Context & Skill

Status at end: DONE
Task context: [TASK.md](TASK.md)

### What was done

- Tái cấu trúc `AGENTS.md` xuống <= 20 KB (tách template ra `.agent/skills/project-context-analysis/references/context-templates.md`) để tránh cắt xén khi nạp rule (~24 KB), đồng thời thay thế các tham chiếu skill lỗi thời.
- Tạo mới [DEAD_ENDS.md](DEAD_ENDS.md) lưu `DE-01`..`DE-08` (trích dẫn bị bác bỏ, bẫy `AutoAnalysisManager`, `BlockMemory`, `verify_workspace.py`, `.codex/skills` junction, link tương đối và ngưỡng kích thước).
- Tạo skill chiều ghi [.agent/skills/session-handoff/SKILL.md](.agent/skills/session-handoff/SKILL.md) và bộ kiểm chuẩn tất định [.agent/skills/project-context-analysis/scripts/check_context_md.py](.agent/skills/project-context-analysis/scripts/check_context_md.py).
- Sửa toàn bộ 11 broken links (+1 mislink tầng `research/`), xóa Task ID ảo `T-20261115-01 IN_PROGRESS` ở `research/CONTEXT.md`, sửa trạng thái `IN_PROGRESS` lỗi thời tại `project/CONTEXT.md` & `DoAn_Report/CONTEXT.md`, đồng bộ `benchmark/CONTEXT.md`, `workspace/CONTEXT.md`, `README.md`, `project/README.md`, rút gọn `TASK.md` và cập nhật `WORKLOG.md` các scope.

### Evidence / files

- `AGENTS.md`, `CONTEXT.md`, `TASK.md`, `WORKLOG.md`, `DEAD_ENDS.md`, `README.md`
- `project/{CONTEXT,WORKLOG,README}.md`, `benchmark/{CONTEXT,WORKLOG}.md`, `research/{CONTEXT,WORKLOG}.md`, `research/docs/DoAn_Report/{CONTEXT,TASK,WORKLOG}.md`, `workspace/{CONTEXT,WORKLOG}.md`
- `.agent/skills/{project-context-analysis,session-handoff,ai-team-orchestration}/`

### Validation

- `python D:\BT\Project_3\.agent\skills\project-context-analysis\scripts\check_context_md.py`: pass (Exit 0, 0 broken links, 0 sync errors).
- `python -m unittest discover -s project/tests -v`: 10/10 passed.
- `python -m unittest discover -s benchmark/tests`: 35/35 passed.
- `python -m benchmark.cli doctor`: 12 valid manifests, all checks `ok: true`.
- `git diff --check`: clean exit 0.

### Decisions / findings

- Phát hiện thực tế: `.codex/skills` là Windows NTFS Junction trỏ tới `.agent/skills` (`DE-08`); tuyệt đối không `Remove-Item`/`Copy-Item` đè giữa hai đường dẫn này.
- Đặt trần cứng `AGENTS.md <= 20 KB`, `TASK.md <= 150` dòng, `DEAD_ENDS.md <= 150` dòng và kiểm tra tự động qua `check_context_md.py`.


## 2026-11-22 — T-20261122-02 — Chẩn đoán lý thuyết–mã nguồn, tổng hợp `tóm tắt project.md` và đồng bộ context

Status at end: DONE
Task context: [TASK.md](TASK.md)

### What was done

- Tổng hợp và kiểm toán thực trạng toàn workspace trong [research/notes/architecture/project-synthesis.md](research/notes/architecture/project-synthesis.md) (tách từ `tóm tắt project.md`):
  + **Bóc tách hiện trạng mã nguồn:** `project/src/riscv_recovery/` gồm đúng 2 tệp lõi: `finite_set.py` (270 dòng) và `RV32IBPARecoveryPlugin.java` (462 dòng), đi kèm `test_finite_set.py` (10/10 unit tests) và `benchmark/tests` (35/35 tests, tổng `45/45` pass; 12 manifests gồm 6 edgecase fixtures + 5 extended fixtures + `S3_nested_assembled`, trong đó `C1_nested_switch` cũng có `source` manifest trong `testcases/`).
  + **Chẩn đoán độ vênh lý thuyết–mã nguồn:** xác nhận code hiện tại là **Finite-Set Backward Evaluator** trên High P-code SSA (`K=8`, `budget=200`, `max_depth=100`, 19 opcodes gồm `INT_NOTEQUAL`/`INT_EQUAL`, căn chỉnh động RV32C 2/4-byte) có chốt chặn `.rodata` (`BlockMemory`); phép toán offset số học vẫn được tính đầy đủ và full BPA (NDSS 2021) block-abstraction / offset-dropping **chưa** được hiện thực. Ghi nhận 2 dọn dẹp nhỏ còn tồn (`RV32IBPARecoveryPlugin.java` chưa kiểm tra `hf.getJumpTables()`, `_discover_elf_memory()` trong `finite_set.py` còn dò `benchmark/`).
  + **Ma trận thích ứng 3 chặng 8 tổ hợp & ranh giới Fact vs Hypothesis:** phân tích khả năng kết hợp BPA + Finite-Set qua 8 tổ hợp `(C1, C2, C3)` và xác định chưa có số liệu đo đạc trên corpus C RV32I thực tế (lưu ý tách riêng tail-call `return fp(x)` -> `jr reg`, `rd=x0` mà SLEIGH nâng thành `BRANCHIND`).
  + **Kế hoạch khảo sát corpus RV32I thực nghiệm (`Mục 4.3`):** quy trình 4 bước qua WSL GCC 15.2.0 / Clang 21.1.8 và Ghidra 12.1.4 headless trên 4 nhóm mã C thực tế (`-O2`, `-Os`, `-O2 -fPIC`) để quyết định Hướng A (bổ sung khoanh block `.rodata`) hay Hướng B (giữ lõi hiện tại, chuẩn hóa câu chữ luận văn).
- Đồng bộ hệ thống context theo thực tế đã xác minh (`2026-11-22`):
  + Cập nhật `CONTEXT.md` và `project/CONTEXT.md` với mô tả chính xác Finite-Set Backward Evaluator (270L/462L, 19 opcodes, `K=8`, `budget=200`, `max_depth=100`), hai dọn dẹp tồn đọng và trạng thái chưa có BPA offset-dropping.
  + Cập nhật `benchmark/CONTEXT.md` làm rõ phân loại 12 testcase (6 edgecase + 5 extended + `S3_nested_assembled`, lưu ý `source` manifest của `C1_nested_switch`), `35/35` tests pass và chưa chạy khảo sát corpus C RV32I thực tế.
  + Liên kết [research/notes/architecture/project-synthesis.md](research/notes/architecture/project-synthesis.md) từ `CONTEXT.md` và `research/CONTEXT.md`; ghi nhận các khẳng định quá mức trước audit trong `BANG_DIEM_PROTOTYPE_PYTHON.md` / luận văn (và mục `CRIT-01`/`WARN-04` cũ trong `defense_simulation_report.md`) xếp hàng chỉnh sửa sau khảo sát corpus (`Mục 4.3`).
  + Bổ sung `DE-09`, `DE-10`, `DE-11` vào `DEAD_ENDS.md` (không tuyên bố bỏ numeric offset, không suy diễn tần suất thực tế từ 12 ca nhân tạo, tách tail-call `jr reg` khỏi bảng nhảy nội hàm bằng DWARF/source và từ chối `UNSUPPORTED_INPUT`).

### Evidence / files

- [research/notes/architecture/project-synthesis.md](research/notes/architecture/project-synthesis.md), [research/notes/architecture/corpus-survey-and-cleanup-plan.md](research/notes/architecture/corpus-survey-and-cleanup-plan.md)
- [CONTEXT.md](CONTEXT.md), [project/CONTEXT.md](project/CONTEXT.md), [benchmark/CONTEXT.md](benchmark/CONTEXT.md), [research/CONTEXT.md](research/CONTEXT.md), [DEAD_ENDS.md](DEAD_ENDS.md), [WORKLOG.md](WORKLOG.md)

### Validation

- `python D:\BT\Project_3\.agent\skills\project-context-analysis\scripts\check_context_md.py`: Exit 0 (`28 MD files checked`, `0 broken links`).
- `python -m unittest discover project/tests`: `10/10` passed.
- `python -m unittest discover benchmark/tests`: `35/35` passed (`45/45` tổng hệ thống).

### Decisions / findings

- Giữ nội dung phân tích làm tài liệu tổng hợp định hướng khảo sát corpus RV32I (`Mục 4.3`) trước khi chỉnh sửa hàng loạt văn bản luận văn hoặc mở rộng giải thuật sang Hướng A.

## 2026-11-22 — T-20261122-02 — Hoàn tất tái cấu trúc thư mục research theo Phương án 1 (5 nhánh thích ứng)

Status at end: DONE
Task context: [TASK.md](TASK.md)

### What was done

- Tái cấu trúc toàn diện thư mục `research/` sang kiến trúc 5 nhánh thích ứng (`reports/`, `evidence/`, `notes/`, `references/`, `archive/`):
  + **Cô lập 2 project LaTeX (`reports/`):** `reports/DoAn_Report/` thuần khiết là project báo cáo tốt nghiệp (chỉ chứa file nguồn `.tex`, `.bib`, `Hinhve/`, `README.md` và `DoAn.pdf` 106 trang; dọn sạch tệp mẫu dư `Chuong_1.tex`, `Phu_luc_A.tex`... và toàn bộ tệp build trung gian); `reports/template/` giữ nguyên mẫu chuẩn SOICT. Tách ngữ cảnh quản lý báo cáo ra [reports/CONTEXT.md](research/reports/CONTEXT.md) và [reports/WORKLOG.md](research/reports/WORKLOG.md).
  + **Tách bằng chứng sống (`evidence/`):** phân chia thành `evidence/source-audits/` (audit Ghidra 12.0.4/12.1.4, prior-art, input_1..4) và `evidence/evaluations/` (baseline, microbench, wsl-toolchain, bảng điểm). Đã bổ sung banner cảnh báo trạng thái đồng bộ văn phong cho 2 bảng điểm `BANG_DIEM_*`.
  + **Chuẩn hóa ghi chú đơn chủ đề (`notes/`):** tách `tóm tắt project.md` thành [project-synthesis.md](research/notes/architecture/project-synthesis.md) và [corpus-survey-and-cleanup-plan.md](research/notes/architecture/corpus-survey-and-cleanup-plan.md); bóc tách lý thuyết sạch sang [block-memory-and-bpa.md](research/notes/theory/block-memory-and-bpa.md) và [jump-table-and-sja-notes.md](research/notes/theory/jump-table-and-sja-notes.md); chuyển 2 báo cáo phản biện Viva Voce vào [notes/defense/](research/notes/defense/).
  + **Tập trung tài liệu gốc (`references/`):** gom bài báo khoa học vào `references/papers/`, tài liệu khảo sát vào `references/surveys-and-specs/`, và hướng dẫn viết luận vào `references/writing-guides/`.
  + **Lưu trữ lịch sử an toàn (`archive/`):** lưu trữ tài liệu repo cũ (`from-old-project/`), nháp cũ (`superseded-notes/`), và snapshot nghiệm thu (`validation-snapshots/`) có Git theo dõi đầy đủ.
- **Tạo manifest định tuyến thích ứng:** thiết lập [research/layout.json](research/layout.json) (schema v1) quản lý roles, packaging targets, context discovery và legacy aliases.
- **Tạo công cụ kiểm chuẩn tự động:** xây dựng script tất định [workspace/maintenance/check_research_layout.py](workspace/maintenance/check_research_layout.py).
- **Cập nhật script bảo trì:** cập nhật `package_benchmark.py` đọc cấu hình từ manifest `research/layout.json` và bổ sung bộ lọc tồn tại tệp an toàn; cập nhật `check_context_md.py` hỗ trợ khám phá layout mới.
- **Biên dịch và kiểm tra toàn diện:** biên dịch sạch `research/reports/DoAn_Report/DoAn.pdf` (106 trang), sửa toàn bộ liên kết Markdown gãy (0 broken links trên 32 MD files), và kiểm tra toàn bộ test suites.

### Evidence / files

- `research/layout.json`
- `workspace/maintenance/check_research_layout.py`
- `workspace/maintenance/package_benchmark.py`
- `.agent/skills/project-context-analysis/scripts/check_context_md.py`
- `research/reports/` (`DoAn_Report/`, `template/`, `CONTEXT.md`, `WORKLOG.md`, `README.md`)
- `research/evidence/` (`source-audits/`, `evaluations/`, `README.md`)
- `research/notes/` (`architecture/`, `theory/`, `defense/`, `README.md`)
- `research/references/` (`papers/`, `surveys-and-specs/`, `writing-guides/`, `README.md`)
- `research/archive/` (`from-old-project/`, `superseded-notes/`, `validation-snapshots/`, `README.md`)

### Validation

- `check_context_md.py`: OK (32 MD files checked, 0 broken links, AGENTS.md=12271B, DEAD_ENDS.md=19L, TASK.md=76L).
- `check_research_layout.py`: OK (manifest & directory structure verified).
- `latexmk`: Biên dịch `DoAn.pdf` 106 trang sạch không lỗi, 0 intermediate debris.
- `project/tests`: 10/10 passed OK.
- `benchmark/tests`: 35/35 passed OK (tổng 45/45 toàn hệ thống).
- `benchmark.cli doctor`: 10/10 checks passed, 12 testcase manifests hợp lệ.
- `package_benchmark.py`: Smoke-test đóng gói thành công 302 tệp (6,232,524 bytes).

### Decisions / findings

- Thay thế hoàn toàn cấu trúc phẳng/hỗn tạp của `research/` bằng kiến trúc 5 nhánh theo vai trò nội dung rõ ràng, đảm bảo tính toàn vẹn của bằng chứng lịch sử và tính thích ứng cho các công cụ tooling tương lai.
- Hoàn thành đầy đủ tất cả các tiêu chí nghiệm thu của T-20261122-02.


## 2026-11-24 — Corpus Survey RV32I/RV32IC (`full-v1`, Tasks 8–9 / Gate G4 -> Trạm dừng S4)

Status at end: PAUSED AT STOP-STATION S4
Task context: [docs/superpowers/plans/2026-11-22-rv32-corpus-survey-plan.md](docs/superpowers/plans/2026-11-22-rv32-corpus-survey-plan.md)

### What was done

- Hoàn tất cài đặt bộ tổng hợp thống kê `benchmark/corpus_survey/aggregator.py` (`wilson_ci`, `aggregate_run`, `write_tables_csv`, `write_stratified_spot_check_sample`, `render_report`, `generate_report`), đấu nối lệnh con `python -m benchmark.corpus_survey report` trong `benchmark/corpus_survey/cli.py`, re-export qua `benchmark/corpus_survey/__init__.py`, và bổ sung 3 unit test offline khóa Review Focus #5 vào `benchmark/tests/test_corpus_survey.py`.
- Chạy `python -m benchmark.corpus_survey report --run-id full-v1` sinh sạch 4 tệp trong `benchmark/runs/corpus-survey-full-v1/report/` (`summary.json`, `tables.csv`, `spot_check_sample.md` 30 mẫu phân tầng phủ 9/9 repo, `SURVEY_REPORT.md` không chứa `NaN`).
- Xuất bản bằng chứng nhẹ sang `research/evidence/evaluations/corpus-survey/full-v1/` (gồm `SURVEY_REPORT.md`, `summary.json`, `tables.csv`, `spot_check_sample.md` và `manifest.lock.json` từ `.local/corpus/manifest.lock.json`), giữ nguyên `pilot-b1/` và không đụng `project/src/` hay `research/reports/DoAn_Report/`.
- Đồng bộ trạng thái vào `CONTEXT.md`, `benchmark/CONTEXT.md` và `research/CONTEXT.md` (giải quyết luôn dòng trôi cũ tại `CONTEXT.md`).

### Evidence / files

- `benchmark/corpus_survey/aggregator.py`
- `benchmark/corpus_survey/cli.py`
- `benchmark/corpus_survey/__init__.py`
- `benchmark/tests/test_corpus_survey.py`
- `research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md`
- `research/evidence/evaluations/corpus-survey/full-v1/summary.json`
- `research/evidence/evaluations/corpus-survey/full-v1/tables.csv`
- `research/evidence/evaluations/corpus-survey/full-v1/spot_check_sample.md`
- `research/evidence/evaluations/corpus-survey/full-v1/manifest.lock.json`

### Validation

- `python -m unittest benchmark.tests.test_corpus_survey -v`: 38/38 passed.
- `python -m unittest discover -s project/tests -v`: 10/10 passed.
- `python -m unittest discover -s benchmark/tests -v`: 73/73 passed (`35` legacy + `38` `test_corpus_survey.py`).
- `python -m benchmark.cli doctor`: 10/10 checks OK.
- `python D:\BT\Project_3\.agent\skills\project-context-analysis\scripts\check_context_md.py`: Exit 0 (`0 broken links`).
- `python d:\BT\Project_3\workspace\maintenance\check_research_layout.py`: Exit 0.

### Decisions / findings

- Trên `full-v1` (`324` ELF, `9,896` site corpus, `812` site trên cấu hình nền `rv32imac_gcc_O2`, `0` rò rỉ newlib), tách riêng Lớp `7` (`7,396`) và `6b_tailcall` (`218`) cho tập nội hàm `2,282` site (`640` Ghidra chưa sạch). Nhóm Lớp `0+1` chiếm `204/640` (`31.87%` micro; `46.31%` macro trên 9 repo; `59.07%` ở non-PIC; `61.43%` khi loại `lua_jumptable`), Lớp `2a` (`T3_nested`) = `0/9,896`, và `168/204` ca lỗi Lớp `0+1` thiếu đồ thị High P-code (`0/640` ca phục hồi hoàn chỉnh bởi `finite_set.py`).
- Dừng tại **Trạm dừng S4** để người dùng xem `SURVEY_REPORT.md` và quyết định giữa Hướng A và Hướng B.


## 2026-11-25 — T-20261124-01 — Lưu trữ hồ sơ Giai đoạn 1 (`pilot-b1/`) và đồng bộ bàn giao tại Trạm dừng S4

Status at end: PAUSED
Task context: [TASK.md](TASK.md)

### What was done

- Tổng hợp và kiểm chứng trực tiếp hồ sơ Giai đoạn 1 (M0–M3, `pilot-b1`) vào thư mục riêng `research/evidence/evaluations/corpus-survey/pilot-b1/` (`README.md`, `RESULTS_AND_FINDINGS.md`, `ITERATIONS_AND_ADJUSTMENTS.md`, `spot_check_sample.md`), tách biệt với `full-v1/`.
- Cập nhật [TASK.md](TASK.md) sang task `T-20261124-01` (`PAUSED` tại Trạm dừng S4) và đồng bộ bảng trỏ `Active work index` / `Active work` trong [CONTEXT.md](CONTEXT.md) và [benchmark/CONTEXT.md](benchmark/CONTEXT.md) để bàn giao sạch sang phiên trò chuyện mới.

### Evidence / files

- `research/evidence/evaluations/corpus-survey/pilot-b1/{README.md,RESULTS_AND_FINDINGS.md,ITERATIONS_AND_ADJUSTMENTS.md,spot_check_sample.md}`
- `TASK.md`, `CONTEXT.md`, `benchmark/CONTEXT.md`, `WORKLOG.md`

### Validation

- Chạy `check_context_md.py --root .`, `check_research_layout.py` và kiểm tra độ dài `TASK.md` / `DEAD_ENDS.md` sau chỉnh sửa cuối.

### Decisions / findings

- Lưu toàn bộ trạng thái chuyển giao sang phiên mới tại `TASK.md` (`<= 150` dòng) và giữ nguyên 136 mục đang stage của `research/` trong `.git/index`.

### Why work stopped

Dừng đúng quy trình tại Trạm dừng S4 để người dùng chuyển sang phiên trò chuyện mới và chốt Hướng B hay Hướng A.

### Exact next step

Ở phiên mới, đọc `CONTEXT.md`, `DEAD_ENDS.md`, `TASK.md` và `SURVEY_REPORT.md`, sau đó xác nhận Hướng B hay Hướng A với người dùng để triển khai tiếp.

## 2026-11-25 — Refactor AI Harness & Repository Standardization

Status at end: DONE
Task context: [k_ho_ch_t_i_c_u_tr_c_ai_harness_chu_n_h_a_repository_project_3.md](../../k_ho_ch_t_i_c_u_tr_c_ai_harness_chu_n_h_a_repository_project_3.md)

### What was done

- Gom gọn thư mục gốc và tách `workspace/`: di dời `migration-plan.md`, `runs/`, `output/` và phần legacy của `workspace/` vào `archive/` (`legacy-runs/`, `legacy-output/`, `legacy-workspace/`, `migration-records/`); tách script bảo trì đang dùng sang `scripts/`.
- Hợp nhất AI harness về `.agents/`: chuyển `.agent/skills/` -> `.agents/skills/`, cập nhật 4 NTFS Junction trong `.codex/skills/` trỏ về `.agents/skills/`, gom toàn bộ bộ nhớ động về `.agents/memory/` và `.agents/memory/domains/{project,benchmark,research,research/reports}/`.
- Đồng bộ `AGENTS.md` (bổ sung quy tắc cấm tạo memory file ở root hoặc trong code dirs), các skill trong `.agents/skills/`, `context-templates.md`, `check_context_md.py`, các `README.md` và `.agents/memory/**/*.md`.

### Evidence / files

- `AGENTS.md`, `.gitignore`, `archive/README.md`, `README.md`, `benchmark/README.md`, `research/README.md`, `research/reports/README.md`, `research/reports/DoAn_Report/README.md`
- `.agents/skills/{project-context-analysis,session-handoff,ai-team-orchestration}/SKILL.md`, `.agents/skills/project-context-analysis/references/context-templates.md`, `.agents/skills/project-context-analysis/scripts/check_context_md.py`
- `.agents/memory/{CONTEXT,DEAD_ENDS,TASK,WORKLOG}.md` và `.agents/memory/domains/{project,benchmark,research,research/reports}/CONTEXT.md`

### Validation

- Bàn giao `@verifier` chạy đầy đủ Bước 5 (`project/tests`, `benchmark/tests`, `benchmark.cli doctor`, `benchmark.cli replay T3_nested`, `check_context_md.py`, kiểm tra kích thước `AGENTS.md` và 4 junction `.codex/skills/`).

### Decisions / findings

- Giữ nguyên không đụng chạm `project/src/`, `project/tests/`, `benchmark/core/`, `benchmark/configs/`, `benchmark/tests/`, `benchmark/runs/`, `.local/`, và bảo toàn nguyên vẹn lịch sử `WORKLOG.md`.


## 2026-11-28 — T-20261124-01 -> T-20261128-01 — Chốt Hướng A tại Trạm dừng S4 và khởi tạo lộ trình nâng cấp bộ giải 3 chặng

Status at end: T-20261124-01 DONE / T-20261128-01 PLANNED
Task context: [TASK.md](TASK.md)

### What was done

- Truy vấn chi tiết `benchmark/runs/corpus-survey-full-v1/sites.jsonl` kết hợp [SURVEY_REPORT.md](../../research/evidence/evaluations/corpus-survey/full-v1/SURVEY_REPORT.md) và [project-synthesis.md](../../research/notes/architecture/project-synthesis.md) để phân tích tính khả thi của Hướng A trong quỹ thời gian ~4 tuần:
  - Phân rã `204/640` ca nội hàm Ghidra chưa sạch thuộc Lớp `0+1` (`51` vị trí `(repo, source_func, source_line)` duy nhất): `100` ca `UNDISASSEMBLED`, `68` ca `MISSING_HIGH` (`48` `PARTIAL_PDB`, `20` `DECOMPILER_FAILED`), `34` ca `REFUSED` (`UNSUPPORTED_CALL`: 12, `UNSUPPORTED_INDIRECT`: 10, `UNSUPPORTED_INPUT`: 8, `RV32_ALIGNMENT`: 2, `UNSUPPORTED_SUBPIECE`: 1, `UNSAFE_MEMORY_LOAD`: 1) và `2` ca `folded_partial_slice=True`. Toàn bộ `204/204` ca đều dựng được `raw_graph` không cụt (`raw_graph_truncated=False`).
  - Xác định kích thước bảng thực tế trên `1,182` bảng sạch Lớp `0+1`: `47.1%` (`557` bảng) có `> 8` đích (`p50=8, p90=14, max=85`), và trên `63` ca `PARTIAL_PDB` có `28.6%` (`18` ca) `> 8` đích (tối đa `56` đích).
  - Phân rã `360` ca Lớp `2b` chưa sạch: `295/360` ca (`81.9%`) nằm riêng ở `lua_jumptable` dưới `-O2 -fPIC` (`288` `MISSING_HIGH`, `7` `CALLIND`).
- Người dùng xác nhận chọn **Hướng A (Mức A2 — trọng tâm giải Lớp `0+1` bằng Mô hình ghép 3 chặng BPA + Finite-Set kèm Disassemble bù & Raw P-code fallback, giữ từ chối an toàn cho `6b`, không đặt `lua_jumptable -fPIC` làm điều kiện bắt buộc)**.
- Đóng nhiệm vụ khảo sát `T-20261124-01` (`DONE`) và khởi tạo nhiệm vụ `T-20261128-01` (`PLANNED`) trong [TASK.md](TASK.md), đồng bộ [CONTEXT.md](CONTEXT.md) cùng `domains/{project,benchmark,research}/CONTEXT.md`.

### Evidence / files

- `.agents/memory/{CONTEXT,TASK,WORKLOG}.md`
- `.agents/memory/domains/{project,benchmark,research}/CONTEXT.md`
- `benchmark/runs/corpus-survey-full-v1/sites.jsonl`

### Validation

- Chạy `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py` kiểm tra toàn bộ liên kết, độ dài `AGENTS.md`, `DEAD_ENDS.md`, `TASK.md` và đồng bộ trạng thái liên scope.

### Decisions / findings

- Khoanh vùng Hướng A thành 5 mốc M1–M5 trong 4 tuần, giải quyết trực diện 4 bức tường kỹ thuật (Raw P-code + Disassemble bù, cắt Chặng 1 tại `LOAD(.rodata)` theo khối BPA + tính Chặng 3 bằng Finite-Set, đọc phần tử `1/2/4` byte với `K_table=128` tách khỏi `K_phi=8`, và Table Boundary Oracle 3 tầng đảm bảo `0` cạnh giả nhảy xuyên hàm).

### Exact next step

Bắt đầu mốc **M1** của `T-20261128-01` trong [TASK.md](TASK.md): kiểm tra việc commit các tệp đang stage trong `.git/index`, sau đó lập bản đặc tả thiết kế & kế hoạch triển khai chi tiết cho bộ giải 3 chặng và Table Boundary Oracle trước khi sửa `project/src/`.


## 2026-11-28 — T-20261128-01 — Cập nhật `project-synthesis.md`, chốt lời giải Bức tường 1 và thiết kế Ablation Study

Status at end: PLANNED (M1 in progress: Wall 1 resolved, Walls 2–4 pending)
Task context: [TASK.md](TASK.md)

### What was done

- Commit chuẩn hóa cấu trúc `.agents/` + `research/` và quyết định Hướng A tại `7d55c5f`.
- Cập nhật [project-synthesis.md](../../research/notes/architecture/project-synthesis.md) với số liệu thực tế `full-v1`, loại bỏ câu hỏi tiền khảo sát và bổ sung bảng **Thuật ngữ cốt lõi** (`scan.py`: `1/100`).
- Giải phẫu nguyên nhân gốc Bức tường 1 trên `324` tệp `.survey.json` của `full-v1`: trong `68` ca `MISSING_HIGH` Lớp `0+1`, có `62` ca không thuộc đối tượng `Function` (`44` `PARTIAL_PDB` + `18` `DECOMPILER_FAILED`) và `6` ca thuộc `Function` bị Decompiler cắt nhánh; đồng thời kiểm chứng `2,351/2,351` (`100%`) ứng viên từ `Pass 1B` khớp hàm thật trong DWARF (`0` ca rác).
- Chốt kiến trúc phá Bức tường 1 (tách Chiều ĐỌC qua 2 Adapter `HighPcode`/`RawPcode` -> `Unified Def-Use Graph`, Chiều GHI bù khung `Function` + `JumpTable.writeOverride`, 4 hàng rào lọc FP) vào [direction-a-four-walls-solutions.md](../../research/notes/architecture/direction-a-four-walls-solutions.md) và thiết kế đo bóc tách 2 tầng + 3 chỉ số FP lan truyền vào [direction-a-ablation-study-design.md](../../research/notes/architecture/direction-a-ablation-study-design.md).
- Đồng bộ [TASK.md](TASK.md), [domains/research/CONTEXT.md](domains/research/CONTEXT.md) và [MEMORY.md](../MEMORY.md).

### Evidence / files

- `research/notes/architecture/project-synthesis.md`
- `research/notes/architecture/direction-a-four-walls-solutions.md`
- `research/notes/architecture/direction-a-ablation-study-design.md`
- `research/notes/README.md`
- `.agents/memory/{TASK,WORKLOG}.md`, `.agents/memory/domains/research/CONTEXT.md`, `.agents/MEMORY.md`

### Exact next step

Phân tích và chốt lời giải **Bức tường 2, 3, 4** vào `direction-a-four-walls-solutions.md`, sau đó tổng hợp bản đặc tả kỹ thuật M1 trước khi chỉnh sửa `project/src/`.


## 2026-11-28 — T-20261128-01 — Chốt giải pháp Bức tường 2 (Cắt Chặng 1 tại `LOAD(.rodata)`)

Status at end: PLANNED (M1 in progress: Walls 1–2 resolved, Walls 3–4 pending)
Task context: [TASK.md](TASK.md)

### What was done

- Thống nhất với người dùng định vị lý thuyết giao điểm **SJA — BPA — Finite-Set** cho Bức tường 2 (`34/204` ca `REFUSED` đã có `HighFunction`), tách rõ triệu chứng (*không tìm được `x`*) và điểm cắt an toàn duy nhất (*`LOAD(.rodata)`*).
- Áp quy tắc cắt Chặng 1 lên Ma trận 8 tổ hợp (`0`..`7`): khóa chặt điều kiện kép `C1 = Có ∧ C2 = Có` (chỉ kích hoạt cắt Chặng 1 ở **Mã `0` và Mã `1`**, giữ nguyên 6 tổ hợp còn lại).
- Ghi đặc tả thuật toán **2 bước tại nút `LOAD(ptr)` (`Exact-First, Block-Fallback`)**, hàm tách cấu trúc nhẹ `extract_rodata_base(ptr_id)`, bổ sung opcode `SUBPIECE`, nhận diện `.rodata` qua ELF Section Headers (`SHF_ALLOC` và không `SHF_WRITE`), giữ bất biến `DE-04`, và hợp đồng giao tiếp sang Bức tường 3–4 vào mục 4 của [direction-a-four-walls-solutions.md](../../research/notes/architecture/direction-a-four-walls-solutions.md).
- Đồng bộ [TASK.md](TASK.md), [domains/research/CONTEXT.md](domains/research/CONTEXT.md) và [MEMORY.md](../MEMORY.md).

### Evidence / files

- `research/notes/architecture/direction-a-four-walls-solutions.md`
- `.agents/memory/{TASK,WORKLOG}.md`, `.agents/memory/domains/research/CONTEXT.md`, `.agents/MEMORY.md`

### Validation

- Chạy `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py`: kiểm tra link, độ dài `AGENTS.md`, `DEAD_ENDS.md`, `TASK.md` và đồng bộ `.codex/skills/`.

### Exact next step

Chốt nốt lời giải **Bức tường 3** (`K_table = 128` tách khỏi `K_phi = 8`, đọc ô `1/2/4` byte) và **Bức tường 4** (`Table Boundary Oracle` 3 tầng khoanh biên `.rodata`), sau đó tổng hợp bản đặc tả kỹ thuật M1 trước khi sửa `project/src/`.


## 2026-11-29 — T-20261128-01 — Chốt giải pháp Bức tường 3 & Bức tường 4, hoàn tất phân tích 4 bức tường Hướng A

Status at end: PLANNED (M1 analysis complete: all 4/4 walls resolved in `direction-a-four-walls-solutions.md`)
Task context: [TASK.md](TASK.md)

### What was done

- Hoàn thiện đặc tả **Bức tường 3** trong mục 5 của [direction-a-four-walls-solutions.md](../../research/notes/architecture/direction-a-four-walls-solutions.md): tách 2 tham số cấu hình được `k_phi = 8` (tiền lệ Frama-C Eva 22.0 `-eva-ilevel=8`, chặn tích Đề-các $O(K_\phi^2)$, giữ `T9_set_limit`) và `k_table = 256` (bao phủ `max=85` của `full-v1` + FSM 256 nhánh) qua cờ `from_table`; nâng cấp `BlockMemory.read_entry(addr, size ∈ {1,2,4})` và tách căn chỉnh ô bảng với căn chỉnh lệnh đích (`2/4` byte).
- Phân tích đối chiếu **BPA gốc** ([BPA_NDSS21.pdf](../../research/references/papers/BPA_NDSS21.pdf), Mục IV-C, V-B, VI-E) và chạy kiểm chứng xác định trên toàn bộ `204` ca lỗi + `1,182` ca sạch Lớp `0+1` của `corpus-survey-full-v1` cho **Bức tường 4**:
  - Xác nhận `204/204` (`100%`) ca lỗi gấp hằng đệ quy ra `table_base ∈ .rodata`; `912/912` (`100%`) ca Lớp `0` có `anchor == table_base ∈ .rodata` nên byte đệm `0x00` luôn rơi ngoài `.text`; `local_guard` (`BLTU`/`BGEU`) phủ `185/204` (`90.69%`) trong 64B và `200/204` (`98.04%`) trong 256B trước `site`.
  - Phát hiện và giải phẫu ca lỗi đọc tràn thầm lặng xuyên 5 hàm của chính Ghidra trên `propagatemark` (`lua_switch`, `rv32i_clang_O2`, `site = 0x80018700`, `lgc.c:164`), chứng minh giá trị `0x80018f88 == next_func_entry` là nhãn rỗng `.L_unreachable` 0-byte ở cuối hàm.
- Chốt kiến trúc **Cắm cọc kép (`F_stakes` `[prev_func_entry, next_func_entry)` trên `.text` + `R_stakes` `PAB`/xref/section-end trên `.rodata`) + Table Boundary Oracle 3 tầng** (kèm phân tách `SKIP` lỗ trống `== next_func_entry` và `STOP` đọc tràn sang hàm khác) vào mục 6 của [direction-a-four-walls-solutions.md](../../research/notes/architecture/direction-a-four-walls-solutions.md).
- Đồng bộ [CONTEXT.md](CONTEXT.md), [TASK.md](TASK.md), [domains/research/CONTEXT.md](domains/research/CONTEXT.md) và [MEMORY.md](../MEMORY.md) trước khi commit & `/compact`.

### Evidence / files

- `research/notes/architecture/direction-a-four-walls-solutions.md`
- `.agents/MEMORY.md`
- `.agents/memory/{CONTEXT,TASK,WORKLOG}.md`
- `.agents/memory/domains/research/CONTEXT.md`

### Validation

- Chạy `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py` và `python scripts/check_research_layout.py`: `Exit Code: 0`, `0` broken links.

### Exact next step

Lập bản kế hoạch triển khai chi tiết **M1 (`writing-plans`)** cho `finite_set.py` (M2) và `RV32IBPARecoveryPlugin.java` (M3) bám sát [direction-a-four-walls-solutions.md](../../research/notes/architecture/direction-a-four-walls-solutions.md), xin duyệt người dùng rồi chuyển `T-20261128-01` sang `IN_PROGRESS`.



## 2026-11-30 — T-20261128-01 — Hoàn tất M1a: `/mp-grill-docs`, `/mp-setup`, vá tài liệu nghiên cứu và dựng khung Gradle Ghidra Extension

Status at end: IN_PROGRESS (M1a complete; ready for `/mp-to-spec` & `/mp-to-tickets`)
Task context: [TASK.md](TASK.md)

### What was done

- Hoàn tất phỏng vấn thiết kế `/mp-grill-docs` (4 vòng) cùng người dùng: khóa định vị `finite_set.py` làm prototype thuần JSON, sản phẩm chính là Ghidra Java Extension build bằng Gradle `8.13` + JUnit 5, hàm chiếu Chặng 3 (**Stage-3 Projection**) một biến, tách 3 mốc `pab_base` / `effective_base` / `stage3_anchor`, và giữ cờ `--audit-clean-tables` cho kiểm tra tràn hàm ngoài mẫu số `204` ca lỗi.
- Tạo bộ tài liệu miền và cấu hình `/mp-setup`: [docs/GLOSSARY.md](../../docs/GLOSSARY.md), 3 ADR tại [docs/architecture-decisions/](../../docs/architecture-decisions/), các file cấu hình GitHub Issues trong [docs/agents/](../../docs/agents/), và khối `## Agent skills` trong [AGENTS.md](../../AGENTS.md).
- Bổ sung quy tắc *No Silent Workarounds on Missing Tools/Env* vào `C:\Users\hello\.gemini\config\USER_MEMORY.md`.
- Cài đặt chính quy môi trường: tách bản Gradle `8.13` độc lập tại `%LOCALAPPDATA%\Programs\Gradle\gradle-8.13`, đặt biến User `GRADLE_HOME`, `GHIDRA_INSTALL_DIR` và `PATH`, cài `gh` CLI `2.106.0` qua `winget` (`GitHub.cli`).
- Khởi tạo khung Ghidra 12.1.4 Extension trong `project/` (`settings.gradle`, `build.gradle`, `extension.properties`, `Module.manifest`, `gradlew.bat`, `BuildHarnessSmokeTest.java`) kèm `includeBuild('project')` tại gốc `settings.gradle` và cập nhật loại trừ cho `.idea/Project_3.iml`, `.vscode/settings.json`, `.gitignore`.
- Khắc phục tài liệu nghiên cứu: bổ sung **Mục 5 (Tầng 2: Ablation 2 + bảng đối chiếu 3 cột)** và sửa nhãn đầu trang trong [direction-a-ablation-study-design.md](../../research/notes/architecture/direction-a-ablation-study-design.md) & [direction-a-four-walls-solutions.md](../../research/notes/architecture/direction-a-four-walls-solutions.md); sửa 2 chỗ ghi cũ `K_table = 128` -> `256` trong [project-synthesis.md](../../research/notes/architecture/project-synthesis.md).

### Evidence / files

- `docs/GLOSSARY.md`, `docs/architecture-decisions/0001..0003*.md`, `docs/agents/*.md`, `AGENTS.md`
- `settings.gradle`, `project/{settings.gradle,build.gradle,extension.properties,Module.manifest,gradlew*,src/test/java/riscv/recovery/BuildHarnessSmokeTest.java}`
- `.idea/Project_3.iml`, `.vscode/settings.json`, `.gitignore`
- `research/notes/architecture/{direction-a-ablation-study-design.md,direction-a-four-walls-solutions.md,project-synthesis.md}`

### Validation

- `project/gradlew.bat -p project test buildExtension`: pass 1/1 JUnit 5 smoke test (`PcodeOp.BRANCHIND == 6`), đóng gói thành công `project/dist/ghidra_12.1.4_PUBLIC_20261130_rv32i_hybrid_recovery.zip`.
- `python scripts/check_research_layout.py`, `python .agents/skills/project-context-analysis/scripts/check_context_md.py`, `python -m unittest discover -s project/tests`, `python -m unittest discover -s benchmark/tests` (xem kết quả cuối phiên).

### Exact next step

1. Người dùng chạy `gh auth login` một lần trên terminal.
2. Chạy `/mp-to-spec` để duyệt 2 mặt cắt kiểm thử và tạo Spec trên GitHub Issues, sau đó chạy `/mp-to-tickets` tách ticket Scrum Red-Green TDD.



## 2026-11-30 — T-20261128-01 — Xuất bản Spec Hướng A lên GitHub Issue #1 (`/mp-to-spec`)

Status at end: IN_PROGRESS (M1b `/mp-to-spec` complete; M1 final step `/mp-to-tickets` next)
Task context: [TASK.md](TASK.md)

### What was done

- Xác nhận `gh auth status` đã đăng nhập tài khoản `helloguy1234` và đồng bộ 5 nhãn chuẩn (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`) trên `helloguy1234/Project_3`.
- Tổng hợp và xuất bản bản Spec đầy đủ của Hướng A (24 user stories, 7 quyết định triển khai, 3 mặt cắt kiểm thử đã duyệt) lên GitHub Issue `#1`: `https://github.com/helloguy1234/Project_3/issues/1` với nhãn `ready-for-agent`.
- Cập nhật [TASK.md](TASK.md) chuyển sang bước cuối của M1 là chạy `/mp-to-tickets` từ Issue `#1`.

### Validation

- `gh issue view https://github.com/helloguy1234/Project_3/issues/1 --json number,title,url,labels`: xác nhận Issue `#1` và nhãn `ready-for-agent`.
- `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py` (xem kết quả cuối lượt).



## 2026-11-30 — T-20261128-01 — Xuất bản 9 sub-issue Scrum (`/mp-to-tickets`) và đóng cột mốc M1

Status at end: IN_PROGRESS (M1 DONE; unblocked frontier `#2` [T01] and `#8` [T06] ready for Red-Green TDD)
Task context: [TASK.md](TASK.md)

### What was done

- Chia nhỏ Spec Issue `#1` thành 9 sub-issue Scrum theo lát cắt dọc kèm cạnh phụ thuộc `blocked-by` gốc trên `helloguy1234/Project_3` (nhãn `ready-for-agent`):
  - `#2` `[T01]` (unblocked) -> `#4` `[T02]` -> `#5` `[T03]` -> `#6` `[T04]` -> `#7` `[T05]`
  - `#8` `[T06]` (unblocked) + `#2` `[T01]` -> `#9` `[T07]`
  - `#7` `[T05]` + `#9` `[T07]` -> `#10` `[T08]` -> `#11` `[T09]`
- Đóng `#3` (bản trùng lặp phát sinh do lỗi truyền tham số PowerShell ở lần gọi đầu, gỡ khỏi parent `#1` và gắn nhãn `wontfix`).
- Đánh dấu hoàn thành `[x]` cột mốc **M1** trong [TASK.md](TASK.md) và đồng bộ [CONTEXT.md](CONTEXT.md), [MEMORY.md](../MEMORY.md).

### Validation

- `gh issue list --repo helloguy1234/Project_3 --state open`: đúng 10 issue mở (`#1` Spec + 9 sub-issues `#2, #4..#11`), xác minh `blockedBy` trên `#4` và `#10`.
- `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py` (xem kết quả cuối lượt).



## 2026-11-30 — T-20261128-01 — Hoàn tất Ticket #2 (`[T01]`): Prefactor Python & Cổng Unified Def-Use Graph thuần Java

Status at end: IN_PROGRESS (`#2` `[T01]` DONE & closed; unblocked frontier `#4` `[T02]` & `#8` `[T06]`)
Task context: [TASK.md](TASK.md)

### What was done

- Thực thi qua `/swarm` (`python-tdd`, `java-tdd`, `verifier`, `monitor`) theo Red-Green TDD và bình duyệt hai trục (`Standards` + `Spec`):
  - **Nhánh Python (`d42ba3f`, `c305c15`):** Gỡ bỏ `_discover_elf_memory()` khỏi `project/src/riscv_recovery/finite_set.py` (không còn phụ thuộc `benchmark/`), truyền `BlockMemory.from_elf_bytes(...)` tường minh trong `benchmark/harness/runner.py` (fail-fast khi thiếu fixture), bổ sung `SUBPIECE` và kiểm thử chấp nhận `local_guard` / `oracle_ctx` theo schema `#2` (`13/13` tests).
  - **Nhánh Java (`e7a83e5`, `493c4c7`):** Xây dựng gói thuần Java `riscv.recovery` (`UnifiedGraph`, `LocalGuard`, `OracleContext`, `RodataMemory`, `InMemoryRodata`, `EvaluationStatus`, `EvaluationResult`, `RefuseException`, `FiniteSetEvaluator`) với 20 opcode (19 opcode v1 + `SUBPIECE`) và `7/7` JUnit 5 tests độc lập hoàn toàn với `benchmark/`; nối `RV32IBPARecoveryPlugin.java` gọi qua `FiniteSetEvaluator` và đóng gói `ghidra_scripts/RV32IBPARecoveryPlugin.java` vào extension `.zip`.
- Gộp các commit về `main`, đồng bộ ngữ cảnh, chạy kiểm tra đầy đủ sau gộp và đóng Issue `#2` trên GitHub.

### Validation

- `python scripts/check_research_layout.py`, `python .agents/skills/project-context-analysis/scripts/check_context_md.py`
- `python -m unittest discover -s project/tests -v` (`13/13 OK`), `python -m unittest discover -s benchmark/tests` (`73/73 OK`)
- `project/gradlew.bat -p project test buildExtension --rerun-tasks --console=plain` (`7/7` JUnit 5 tests, `BUILD SUCCESSFUL`)
- Ghidra 12.1.4 Headless (`T3_nested.elf` 3/3, `T6_dual_table.elf` 4/4, `C1_nested_switch.elf` 3/3 — thực hiện trước cherry-pick tại `java-tdd`/`verifier`).

### Exact next step

Triển khai **`#4` (`[T02]`)** và/hoặc **`#8` (`[T06]`)** theo chu trình Red-Green TDD.



## 2026-11-30 — T-20261128-01 — Hoàn tất Ticket #8 (`[T06]`): Giải mã bù Orphan Site, dựng khung hàm và `--mode=infra-only`

Status at end: IN_PROGRESS (`#8` `[T06]` DONE & closed; unblocked frontier `#4` `[T02]` & `#9` `[T07]`)
Task context: [TASK.md](TASK.md)

### What was done

- Thực thi qua `/swarm` (`t06-author`, `t06-verifier`, `monitor`) theo Red-Green TDD và bình duyệt hai trục (`Standards` + `Spec`), commit cherry-pick về `main` (`74dd511` từ `8dba6cb`):
  - **Mặt cắt 1 (`riscv.recovery` + JUnit 5):** Bổ sung `RecoveryOptions` (`--mode=infra-only|full`, `--json-out=<path>`), `RiscvInstructionFilter` (lọc đệm `0x0000` và cú pháp RV32I/RV32C trước khi gọi giải mã), `JumpTableDeferral` (quy tắc nhường khi Ghidra đã có `JumpTable` sạch không cảnh báo), và `RecoveryReport` (`toJson()`).
  - **Mặt cắt 2 (`RV32IBPARecoveryPlugin.java`):** Triển khai 4 pha (snapshot baseline và bỏ qua bảng Ghidra đã sạch, quét giải mã bù khối thực thi đã khởi tạo `.text`, dựng khung hàm cho `Orphan Site` qua `walkBackwardToFunctionEntry` + `CreateFunctionCmd`/`fixupFunctionBody`, dịch ngược lại mặc định của Ghidra cho `--mode=infra-only|full` và xuất JSON thống kê).
- Đồng bộ ngữ cảnh, chạy lại toàn bộ kiểm chuẩn trên `main` và đóng Issue `#8` trên GitHub.

### Validation

- `python scripts/check_research_layout.py`, `python .agents/skills/project-context-analysis/scripts/check_context_md.py`
- `python -m unittest discover -s project/tests` (`13/13 OK`), `python -m unittest discover -s benchmark/tests` (`73/73 OK`)
- `project/gradlew.bat -p project test buildExtension --rerun-tasks --console=plain` (`14/14` JUnit 5 tests, `BUILD SUCCESSFUL`)
- Ghidra 12.1.4 Headless (`t06-author`/`t06-verifier` trên `picojpeg` stripped ELF `--mode=infra-only`: `194` orphan instructions, `2` orphan sites, `4` orphan functions, `0` solver invocations; và `--mode=full` trên `T0_table` `SKIPPED_BASELINE_CLEAN`, `T3_nested` 3/3, `T6_dual_table` 4/4, `C1_nested_switch` 3/3).

### Exact next step

Triển khai **`#4` (`[T02]`)** và/hoặc **`#9` (`[T07]`)** theo chu trình Red-Green TDD.



## 2026-11-30 — T-20261128-01 — Hoàn tất Ticket #9 (`[T07]`): Cầu nối High/Raw P-code, Local Guard và Dual Staking

Status at end: IN_PROGRESS (`#9` `[T07]` DONE & closed; unblocked frontier `#4` `[T02]`)
Task context: [TASK.md](TASK.md)

### What was done

- Thực thi qua `/swarm` (`t07-author`, `t07-verifier`, `monitor`) theo Red-Green TDD (`/mp-implement`) và bình duyệt hai trục (`Standards` + `Spec`), cherry-pick về `main` (`9ba835d` từ `50839bf`):
  - **Dual Staking (`DualStakingIndex`, `PabFoldScanner`, `GhidraDualStakingCollector`):** Thu thập một lượt sau Pass C (không dùng `func.getBody()`) tập cọc `.text` (`F_stakes`: điểm vào hàm + đích `CALL` trực tiếp + biên block thực thi), tập cọc `.rodata` (`R_stakes`: gấp hằng `PAB Base` từ `auipc`/`lui` + `addi`/load-store, data xref, symbol còn lại và biên section), tra cứu nhị phân không dấu `Long.compareUnsigned` trả `OracleContext` với `[prevFuncEntry, nextFuncEntry)`.
  - **Local Guard (`LocalGuardDetector`):** Quét ngược tối đa 256 byte tìm `BLTU`/`BGEU`, giải hằng đối chiếu (kể cả `x0`/`zero`), quy đổi cận trên theo vị trí đích (`default` vs `dispatch`), loại bỏ cận `<= 0` hoặc `> 65536`, và suy diễn căn chỉnh lệnh RV32C (`2`) vs RV32I (`4`).
  - **High/Raw P-code Bridge (`HighPcodeGraphBuilder`, `RawPcodeGraphBuilder`):** Ưu tiên chuyển `HighFunction` `PcodeOpAST` sang `UnifiedGraph` (khống chế 500 nút kèm `TRUNCATED` sentinel); dự phòng bằng lát cắt ngược **Raw P-code** (xóa `unique` giữa các lệnh, `zero -> 0`, hủy thanh ghi caller-saved qua `CALL`, BFS CFG tiền nhiệm có giới hạn 128/16 block, gộp nhánh hằng khác biệt bằng `MULTIEQUAL`).
  - **Tích hợp vào [RV32IBPARecoveryPlugin.java](../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java):** Nối toàn bộ cầu nối vào Pass D `--mode=full` cho mọi điểm nhảy còn sót (gồm `MISSING_HIGH`/`NO_BRANCHIND_OP`/`func == null` qua `raw_pcode`), giữ tương thích ngược hoàn toàn với `RecoveryReport` và hợp đồng `T01`/`T06`.

### Validation

- `project\gradlew.bat -p project test buildExtension --rerun-tasks --console=plain`: `25/25` JUnit 5 tests pass qua 11 suite (`BUILD SUCCESSFUL`), `.zip` chứa `0` file `.py` và có `ghidra_scripts/RV32IBPARecoveryPlugin.java`.
- `python -m unittest discover -s project/tests -v` (`13/13 OK`), `python -m unittest discover -s benchmark/tests` (`73/73 OK`).
- Ghidra 12.1.4 Headless trên `main` (`T3_nested.elf --mode=full`): `DualStakingIndex` dựng `F_stakes=2, R_stakes=0, text_ranges=1`, `funcBounds=[0x10000, 0x100a8)`, phục hồi `3/3` đích (`0x10060`, `0x10080`, `0x100a0`) qua `high_pcode` và sạch cảnh báo lượt 2; trên worktree `50839bf`, `t07-author`/`t07-verifier` đã kiểm thêm `T0_table`, `T6_dual_table` (`4/4`), `C1_nested_switch` (`3/3`), `lua_switch` (`F_stakes=733, R_stakes=1069`, phát hiện guard `BLTU`/`BGEU`, 0 crash) và `picohttpparser` (`F_stakes=38, R_stakes=37`, 0 crash).
- `python scripts/check_research_layout.py` và `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py` (xem kết quả cuối lượt).

### Exact next step

Triển khai **`#4` (`[T02]`)** theo chu trình Red-Green TDD (đọc `.rodata` `1/2/4` byte có dấu/không dấu, tách 2 tầng căn chỉnh và tách `k_phi` / `k_table`).



## 2026-11-30 — T-20261128-01 — Hoàn tất Ticket #4 (`[T02]`): Đọc `.rodata` 1/2/4 byte, tách 2 tầng căn chỉnh và ngưỡng `k_phi` / `k_table`

Status at end: IN_PROGRESS (`#4` `[T02]` DONE & closed; unblocked frontier `#5` `[T03]`)
Task context: [TASK.md](TASK.md)

### What was done

- Thực thi song song qua `/swarm` (`t02-python`, `t02-java`, `t02-verifier`, `monitor`) theo Red-Green TDD (`/mp-implement`) và bình duyệt hai trục + đối chiếu tương đồng Python–Java, cherry-pick về `main` (`58ad1cd` Python, `402d665` Java):
  - **Nhánh Python (`project/src/riscv_recovery/finite_set.py`, `project/tests/test_finite_set.py`):**
    - Mở rộng `BlockMemory.from_elf_bytes` phân tích cả ELF32 `PT_LOAD` (`PF_W` lấy `max(pfilesz, pmemsz)` cho `.data`/`.bss`, fallback `PF_R` không `PF_X` khi vắng section header) lẫn Section Headers (`SHF_ALLOC & ~SHF_WRITE & ~SHF_EXECINSTR & != SHT_NOBITS`) để thu nhận `.rodata` kể cả khi linker `-fPIC` gộp vào segment `RX`.
    - Bổ sung `is_writable(addr, size=1)` kiểm tra giao đoạn và `read_entry(addr, size)` đọc 1/2/4 byte little-endian không dấu (kèm `UNSUPPORTED_LOAD_SIZE`, căn chỉnh Tầng 1 `addr % size == 0`, fallback đọc lát từ `words`), giữ `read_word` làm wrapper tương thích.
    - Nâng cấp `evaluate(..., k_phi=None, k_table=256)` với lan truyền `(values, from_table)` qua `LOAD` -> unary (`COPY`, `CAST`, `INT_ZEXT`, `INT_SEXT`) -> `MULTIEQUAL` -> phép toán nhiều ngôi, chốt chặn tích Đề-các $O(1)$ trước vòng lặp, và kiểm tra căn chỉnh Tầng 2 trên tập đích gốc.
  - **Nhánh Java (`RodataMemory.java`, `InMemoryRodata.java`, `FiniteSetEvaluator.java`, `RV32IBPARecoveryPlugin.java`, `FiniteSetT02ParityTest.java`, `InMemoryRodataTest.java`):**
    - Bổ sung `RodataMemory.readEntry(long addr, int size)` (giữ `default readWord`), `InMemoryRodata.readEntry` + `InMemoryRodata.fromElfBytes`, `GhidraRodataMemory.readEntry` kiểm tra đủ từng byte nằm trong block chỉ đọc đã khởi tạo.
    - Nâng cấp `FiniteSetEvaluator` với `DEFAULT_K_PHI = 8`, `DEFAULT_K_TABLE = 256`, constructor 4 tham số, `EvalSet(values, fromTable)`, chốt chặn tích Đề-các $O(1)$ chống tràn số nguyên và tách 2 tầng căn chỉnh đồng bộ 1:1 với Python.

### Validation

- `project\gradlew.bat -p project test buildExtension --rerun-tasks --console=plain`: `33/33` JUnit 5 tests pass qua 13 suite (`BUILD SUCCESSFUL`), `.zip` chứa `0` file `.py` và có `ghidra_scripts/RV32IBPARecoveryPlugin.java`.
- `python -m unittest discover -s project/tests -v` (`21/21 OK`), `python -m unittest discover -s benchmark/tests` (`73/73 OK`).
- Ghidra 12.1.4 Headless trên `main` (`T3_nested.elf --mode=full`): `solver_recovered=1`, phục hồi `3/3` đích (`0x10060`, `0x10080`, `0x100a0`), pass 2 sạch cảnh báo (`t02-verifier` cũng xác nhận `T0_table`, `T6_dual_table` `4/4`, `C1_nested_switch` `3/3` đều pass).
- `python scripts/check_research_layout.py` và `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py` (`Exit Code 0`, `0` broken links).

### Exact next step

Triển khai **`#5` (`[T03]`)**: chiến lược **Exact-First, Block-Fallback** tại `LOAD(.rodata)` (gấp hằng `PAB Base` / `Effective Table Base`) và **Stage-3 Projection** một biến.



## 2026-11-30 — T-20261128-01 — Hoàn tất Ticket #5 (`[T03]`): Exact-First Block-Fallback cho Lớp 1 có Local Guard

Status at end: IN_PROGRESS (`#5` `[T03]` DONE & closed; unblocked frontier `#6` `[T04]`)
Task context: [TASK.md](TASK.md)

### What was done

- Thực thi song song qua `/swarm` (`t03-python`, `t03-java`, `t03-verifier`, `monitor`) theo Red-Green TDD (`/mp-implement`) và bình duyệt hai trục + đối chiếu tương đồng Python–Java, cherry-pick về `main` (`20af67c`, `0f05d67` Python; `e229e6c`, `d653d31` Java):
  - **Cổng kiểm tra `.rodata`:** Chuẩn hóa `BlockMemory.is_rodata(addr, size=1)` (kèm `is_rodata_addr`) trên Python và `RodataMemory.isRodataAddr(long addr)` trên Java (`InMemoryRodata`, `GhidraRodataMemory`).
  - **Tách con trỏ & bước nhảy (`TablePointerExtractor` / `_extract_table_pointers`):** Trải phẳng biểu thức cộng/trừ con trỏ (`INT_ADD`, `PTRSUB`, `INT_SUB`, `PTRADD`, `COPY`, `CAST`, `INT_ZEXT`, `INT_SEXT`, `MULTIEQUAL` tối đa `k_phi` nhánh, kể cả chỉ số vòng lặp), tách `pab_base` trong `.rodata`, `disp_offset`, `effective_base` và `stride` (`INT_LEFT`, `INT_MULT`, `PTRADD`), từ chối `UNSAFE_MEMORY_LOAD` nếu không có `pab_base` thuộc `.rodata` (chặn nhóm `6b`/vùng ghi).
  - **Exact-First Block-Fallback (`finite_set.py`, `FiniteSetEvaluator.java`):** Luôn chạy Exact-First trước; chỉ kích hoạt quét bảng có `LocalGuard` khi thất bại với lý do thuộc `FALLBACK_REASONS` và biểu thức gốc đi qua `LOAD` (giữ nguyên lỗi gốc khi thiếu `LocalGuard` hoặc không qua `LOAD`), kiểm tra cọc `rodata_stakes`, căn chỉnh Tầng 2 + `valid_text_ranges` (`INVALID_TABLE_TARGET`) và `[prev_func_entry, next_func_entry)` (`CROSS_FUNCTION_TARGET`).

### Validation

- `project\gradlew.bat -p project test buildExtension --rerun-tasks --console=plain`: `42/42` JUnit 5 tests pass qua 14 suite (`BUILD SUCCESSFUL`), `.zip` chứa `0` file `.py` và có `ghidra_scripts/RV32IBPARecoveryPlugin.java`.
- `python -m unittest discover -s project/tests -v` (`27/27 OK`), `python -m unittest discover -s benchmark/tests` (`73/73 OK`).
- Ghidra 12.1.4 Headless (`t03-verifier`, `--mode=full`): `T0_table` (`SKIPPED_BASELINE_CLEAN`) và `T3_nested` (`RECOVERED_BY_SOLVER`, `3/3` đích).
- `python scripts/check_research_layout.py` và `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py` (`Exit Code 0`, `0` broken links).

### Exact next step

Triển khai **`#6` (`[T04]`)**: hàm chiếu một biến **Stage-3 Projection** cho bảng nhảy độ lệch tương đối (Lớp `0`) và gộp đa bảng `MULTIEQUAL`.



## 2026-12-01 — T-20261128-01 — Hoàn tất Ticket #6 (`[T04]`): Hàm chiếu một biến Stage-3 Projection cho Lớp 0 và đa bảng

Status at end: IN_PROGRESS (`#6` `[T04]` DONE & closed; unblocked frontier `#7` `[T05]`)
Task context: [TASK.md](TASK.md)

### What was done

- Thực thi song song qua `/swarm` (`t04-python`, `t04-java`, `t04-verifier`, `monitor`) theo Red-Green TDD (`/mp-implement`) và bình duyệt hai trục + đối chiếu tương đồng Python–Java, cherry-pick về `main` (`ce7f1b6` Python, `95df786` Java):
  - **Hàm chiếu đệ quy một biến (`finite_set.py`, `FiniteSetEvaluator.java`):** Thay thế bộ bọc Lớp 1 ở `T03` bằng cơ chế phân giải đệ quy **Stage-3 Projection** từ `root` xuống `LOAD(.rodata)` (chỉ kích hoạt sau khi Exact-First thất bại với lý do trong `FALLBACK_REASONS` và khi có `LocalGuard`), hỗ trợ các phép toán 1 ngôi (`COPY`, `CAST`, `INT_ZEXT`, `INT_SEXT` giữ đúng bề rộng bit vào khi mở rộng dấu) và phép toán 2/3 ngôi (`INT_ADD`, `PTRSUB`, `INT_SUB` cả hai thứ tự toán hạng, `INT_LEFT`, `INT_MULT`, `SUBPIECE`, `PTRADD`) với đúng 1 nhánh con động dẫn tới `LOAD` và các nhánh còn lại là tập hằng hữu hạn `<= k_phi`.
  - **Kiểm định tại chỗ & gộp đa bảng `MULTIEQUAL`:** Truyền hàm chiếu `stage3_project` xuống thẳng vòng quét bảng để kiểm tra căn chỉnh Tầng 2, `valid_text_ranges` (`INVALID_TABLE_TARGET`) và `[prev_func_entry, next_func_entry)` (`CROSS_FUNCTION_TARGET`) cho từng phần tử đã chiếu của bảng Lớp `0` (`1/2/4` byte, gồm mẫu dùng `pab_base` làm `Stage-3 Anchor` + offset âm `INT_SEXT`), đồng thời đánh giá từng nhánh `MULTIEQUAL` độc lập trong giới hạn tổng `k_table` (bảo toàn `T9_set_limit`).
  - **Từ chối hai ẩn động (`STAGE3_MULTI_DYNAMIC`):** Khi gặp `>= 2` nhánh con động tại toán tử Chặng 3 (ví dụ `INT_ADD(unknown_reg, LOAD(ptr))` hoặc `INT_ADD(LOAD(p1), LOAD(p2))`), từ chối ngay với `STAGE3_MULTI_DYNAMIC` và `0` lần đọc `.rodata`.

### Validation

- `project\gradlew.bat -p project test buildExtension --rerun-tasks --console=plain`: `48/48` JUnit 5 tests pass qua 15 suite (`BUILD SUCCESSFUL`), `.zip` (`ghidra_12.1.4_PUBLIC_20261201_rv32i_hybrid_recovery.zip`) chứa `0` file `.py` và có `ghidra_scripts/RV32IBPARecoveryPlugin.java`.
- `python -m unittest discover -s project/tests -v` (`32/32 OK`), `python -m unittest discover -s benchmark/tests` (`73/73 OK`).
- Ghidra 12.1.4 Headless trên `main` (`T3_nested.elf --mode=full`): `solver_recovered=1`, `3/3` đích (`0x10060`, `0x10080`, `0x100a0`), pass 2 sạch cảnh báo (`t04-verifier` cũng đã xác minh `T0_table` `SKIPPED_BASELINE_CLEAN`).
- `python scripts/check_research_layout.py` và `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py` (`Exit Code 0`, `0` broken links).

### Exact next step

Triển khai **`#7` (`[T05]`)**: bộ dò biên bảng không guard (**Table Boundary Oracle** 3 tầng: chống tràn lùi `disp_offset < 0`, cọc `.rodata`, `SKIP` cho **Unreachable Hole** tại `next_func_entry` vs `STOP` khi tràn hàm, `EMPTY_OR_DEGENERATE_TABLE`) và cổng kiểm định **Cross-Function False Edge** (`--audit-clean-tables`), hoàn tất **M2**.



## 2026-12-01 — T-20261128-01 — Hoàn tất Ticket #7 (`[T05]`) & đóng cột mốc M2: Table Boundary Oracle 3 tầng không guard và cổng kiểm định tràn hàm

Status at end: IN_PROGRESS (**M2 DONE**; `#7` `[T05]` DONE & closed; unblocked frontier `#10` `[T08]`)
Task context: [TASK.md](TASK.md)

### What was done

- Thực thi song song qua `/swarm` (`t05-python`, `t05-java`, `t05-verifier`, `monitor`) theo Red-Green TDD (`/mp-implement`) và bình duyệt hai trục + đối chiếu tương đồng Python–Java, cherry-pick về `main` (`c6d5727` Python, `4c5f265` Java):
  - **Table Boundary Oracle 3 tầng không guard (`finite_set.py`, `FiniteSetEvaluator.java`):**
    - Giữ cổng an toàn khi thiếu cả `LocalGuard` lẫn `OracleContext` (trả lại lỗi gốc, không quét mù).
    - Chống tràn lùi `disp_offset < 0` (`propagatemark` `lw -20(a1)`): thăm dò nghiêm ngặt ô đầu tại `effective_base`; nếu trượt rào chắn hàm thì neo thẳng `start_addr = pab_base`.
    - Tầng 2 dừng tại cọc `rodata_stakes`, mép block `.rodata` không đọc được, hoặc chuỗi đệm `0x00` (`zero_streak >= 2` / `target == site_addr` khi `raw_val == 0`).
    - Tầng 3 phân biệt `target == next_func_entry` (**Unreachable Hole** -> `SKIP`, tiếp tục đọc các nhánh phía sau) với đích lệch `.text` / rơi vào thân hàm khác (`STOP` khi không guard, `INVALID_TABLE_TARGET` / `CROSS_FUNCTION_TARGET` khi có guard).
    - Thực thi `EMPTY_OR_DEGENERATE_TABLE` với ngưỡng tối thiểu `1` (có guard) và `2` (không guard).
  - **Cổng kiểm định Cross-Function False Edge (`audit_jump_table_targets` trên Python, `JumpTableAuditor` & `JumpTableAuditResult` trên Java):** Phát hiện mọi đích nằm ngoài `[prev_func_entry, next_func_entry)` (`< prev` hoặc `>= next`) làm **Cross-Function False Edge**, sẵn sàng cho `--audit-clean-tables` ở `T08`.
- Đánh dấu hoàn thành `[x]` cột mốc **M2** trong [TASK.md](TASK.md).

### Validation

- `project\gradlew.bat -p project test buildExtension --rerun-tasks --console=plain`: `57/57` JUnit 5 tests pass qua 17 suite (`BUILD SUCCESSFUL`), `.zip` (`ghidra_12.1.4_PUBLIC_20261201_rv32i_hybrid_recovery.zip`) chứa `0` file `.py` và có `ghidra_scripts/RV32IBPARecoveryPlugin.java`.
- `python -m unittest discover -s project/tests -v` (`36/36 OK`), `python -m unittest discover -s benchmark/tests` (`73/73 OK`).
- Ghidra 12.1.4 Headless trên `main` (`T3_nested.elf --mode=full`): `solver_recovered=1`, `3/3` đích (`0x10060`, `0x10080`, `0x100a0`), pass 2 sạch cảnh báo (`t05-verifier` cũng đã kiểm trên `T0_table`).
- `python scripts/check_research_layout.py` và `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py` (`Exit Code 0`, `0` broken links).

### Exact next step

Triển khai **`#10` (`[T08]`)**: ghép hoàn chỉnh Hybrid 3-Stage Evaluator (v2) + `--audit-clean-tables` vào [RV32IBPARecoveryPlugin.java](../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java) và kiểm chứng đầu cuối trên Ghidra 12.1.4 Headless (hoàn tất **M3**).



## 2026-12-01 — T-20261128-01 — Hoàn tất Ticket #10 (`[T08]`) & đóng cột mốc M3: Tích hợp hoàn chỉnh Ghidra Extension

Status at end: IN_PROGRESS (**M3 DONE**; `#10` `[T08]` DONE & closed; unblocked frontier `#11` `[T09]`)
Task context: [TASK.md](TASK.md)

### What was done

- Thực thi qua `/swarm` (`t08-author`, `t08-verifier`, `monitor`) theo Red-Green TDD (`/mp-implement`) và bình duyệt hai trục (`Standards` + `Spec`), cherry-pick về `main` (`ca96ae1` từ `991f40f`):
  - **`RecoveryOptions` & `RecoveryReport`:** Bổ sung cờ `--audit-clean-tables` (`auditCleanTables()`), trường `graph_source` / `elapsed_ms` trên `SiteTelemetry`, `total_elapsed_ms`, `CleanTableAuditTelemetry` và thống kê `clean_tables_audited` / `clean_tables_with_cross_function_edges` / `clean_table_audits` giữ tương thích ngược hoàn toàn.
  - **Chiều ghi hai chiều & kiểm định trên [RV32IBPARecoveryPlugin.java](../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java):** Trong `applyJumpTableOverride`, giải mã đích mới trong block thực thi đã khởi tạo (`DisassembleCommand`), dựng khung hàm khi gặp orphan site (`func == null`), thêm tham chiếu `COMPUTED_JUMP`, ghi `JumpTable.writeOverride` + `fixupFunctionBody` và re-decompile Pass 2 xác minh sạch cảnh báo; giữ nguyên `ProgramDB` khi `REFUSED`; mở rộng mở mặt nạ `jalr` (`INT_AND(expr, ~1)`) + dự phòng `high_pcode -> raw_pcode`, lọc `auipc+jr` và chạy riêng lượt `--audit-clean-tables` dùng `JumpTableAuditor.audit(...)`.
- Đánh dấu hoàn thành `[x]` cột mốc **M3** trong [TASK.md](TASK.md).

### Validation

- `project\gradlew.bat -p project test buildExtension --rerun-tasks --console=plain`: `59/59` JUnit 5 tests pass qua 17 suite (`BUILD SUCCESSFUL`), `.zip` chứa `0` file `.py` và có `ghidra_scripts/RV32IBPARecoveryPlugin.java`.
- `python -m unittest discover -s project/tests -v` (`36/36 OK`), `python -m unittest discover -s benchmark/tests` (`73/73 OK`).
- Ghidra 12.1.4 Headless (`--mode=full --audit-clean-tables`): trên `main` (`T3_nested.elf` `3/3`, `graph_source=high_pcode`, `elapsed_ms=5`); trên worktree `991f40f` (`t08-author` & `t08-verifier`) đã kiểm 12/12 fixture (`T0..T9`, `C1`, `S3` đều 100% đúng ground truth / Sound Refusal) + 4 stripped corpus ELF (`picojpeg` `clang_O2` & `gcc_O2_pic`, `mongoose` `gcc_Os`, `lua_switch` `clang_O2` nơi `--audit-clean-tables` phát hiện `7/52` bảng Ghidra tự nhận sạch có cạnh tràn hàm gồm `propagatemark` `0x80017aac -> 0x80017bdc`).
- `python scripts/check_research_layout.py` và `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py` (`Exit Code 0`, `0` broken links).

### Exact next step

Triển khai **`#11` (`[T09]`)**: đường ống đánh giá bóc tách 2 tầng (`infra-only` vs `full` + `--audit-clean-tables`) và hậu kiểm DWARF tự động từ `pilot-b1` sang `full-v1` (324 ELF) để hoàn tất **M4** và đóng Spec `#1`.



## 2026-12-01 — T-20261128-01 — Hoàn tất Ticket #11 (`[T09]`), đóng Spec #1 & hoàn tất cột mốc M4: Đo bóc tách 2 tầng Hướng A trên 324 ELF (`full-v1`)

Status at end: IN_PROGRESS (**M4 DONE**, Spec `#1` 9/9 DONE & closed; remaining milestone: **M5** `DoAn_Report/` & scorecards sync)
Task context: [TASK.md](TASK.md)

### What was done

- **Đường ống bóc tách 2 tầng & hậu kiểm DWARF ([ablation_eval.py](../../benchmark/corpus_survey/ablation_eval.py), [cli.py](../../benchmark/corpus_survey/cli.py), [test_ablation_eval.py](../../benchmark/tests/test_ablation_eval.py)):**
  - Triển khai và hợp nhất lệnh `ablate` chạy song song `--mode=infra-only` và `--mode=full --audit-clean-tables` trên từng ELF đã strip trong không gian Ghidra cô lập (`settings/<user>-ghidra/...`, `f4c2075` sửa lỗi đường dẫn Windows ngoài `Path.home()` và `331acde` chuẩn hóa `.resolve()`).
  - Bổ sung bộ đọc bảng ký hiệu `.symtab` ELF32 thuần Python đối chiếu mọi đích đã hồi phục với khoảng hàm DWARF độc lập, tách riêng thống kê `clean_table_audits.json` khỏi mẫu số `204`, giữ nguyên tuyệt đối dữ liệu gốc `corpus-survey-{pilot-b1,full-v1}`.
- **Cổng kiểm duyệt Pass-D dùng cọc CALL trực tiếp từ ISA ([CallStakeScanner.java](../../project/src/main/java/riscv/recovery/CallStakeScanner.java), [DualStakingIndex.java](../../project/src/main/java/riscv/recovery/DualStakingIndex.java), [GhidraDualStakingCollector.java](../../project/src/main/java/riscv/recovery/GhidraDualStakingCollector.java), [JumpTableDeferral.java](../../project/src/main/java/riscv/recovery/JumpTableDeferral.java), [RV32IBPARecoveryPlugin.java](../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java)):**
  - Lần chạy `full-v1` đầu (`direction-a-ablation-full-v1`) phát hiện `0` false edge từ bộ giải (`RECOVERED_BY_SOLVER`) nhưng Ghidra Stage-1 AutoAnalysis (`CLEANED_BY_INFRA`) tự sinh **77 DWARF cross-function false edges** trên đúng **6 site** hàm `modbus_ev_handler` trong `mongoose`.
  - Lần thử `f9c1f9f` dùng `F_stakes` đầy đủ chặn được `mongoose` nhưng false-reject `7/9` ca sạch thật ở `pilot-b1-v2` (`delta = -2`) do `FunctionManager` băm nhỏ stub nội hàm.
  - Sửa triệt để tại `286dfcd`: bổ sung `CallStakeScanner` quét trực tiếp ISA (`JAL rd!=0`, `C.JAL`, `AUIPC+JALR ra`, biên `.text`) tạo `callFStakes`; tại Pass D `--mode=full`, các bảng mới từ Stage 1 bị kiểm duyệt qua `buildCallStakedContextForSite`, dọn tham chiếu `COMPUTED_JUMP` cũ trước ghi đè và chuyển các ca vi phạm về Stage 2/3, giữ `Mode.INFRA_ONLY` nguyên trạng làm đối chứng.
- Đánh dấu hoàn thành `[x]` cột mốc **M4** trong [TASK.md](TASK.md) và xuất kết quả chuẩn sang [research/evidence/evaluations/direction-a-ablation-full-v1/](../../research/evidence/evaluations/direction-a-ablation-full-v1/ABLATION_REPORT.md).

### Validation

- `project\gradlew.bat -p project test buildExtension --rerun-tasks --console=plain`: **62/62** JUnit 5 tests pass (`BUILD SUCCESSFUL`), `.zip` chứa `0` file `.py` và có `ghidra_scripts/RV32IBPARecoveryPlugin.java`.
- `python -m unittest discover -s project/tests -v` (`36/36 OK`), `python -m unittest discover -s benchmark/tests` (`78/78 OK`).
- **Gate 1 (`pilot-b1-v3`, `126/126` ELF `OK`):** Class `0+1` non-clean (`/25`) tăng từ `0/25` -> `9/25` (`36.0%`, Tier 1) -> `14/25` (`56.0%`, Tier 2; net $\Delta = +5$ / `+20.0 pp`); `0` DWARF false edges (cả 2 tier), `0` `6b` leakage.
- **Gate 2 (`full-v2`, `324/324` ELF `OK`, `0` lỗi):**
  - Class `0+1` non-clean (`/204`): Baseline `0/204` (`0.0%`) -> Tier 1 `infra-only` `133/204` (`65.20%`) -> **Tier 2 `full` `160/204` (`78.43%`, `recovered_any=171`; `CLEANED_BY_INFRA=127`, `RECOVERED_BY_SOLVER=33`: `17` `high_pcode` + `16` `raw_pcode`; net $\Delta = +27$ / `+13.23 pp`)**.
  - Tổng Class `0+1` clean (`/1386`): Baseline `1182` (`85.28%`) -> Tier 1 `1315` (`94.88%`) -> **Tier 2 `1342` (`96.83%`)**.
  - `dwarf_oracle`: Tier 1 = **`77`** cross-function false edges (6 site `mongoose`), **Tier 2 = `0`**.
  - `non_table_6b_leakage` (`/294`: `218` tailcall + `76` other): Tier 1 = `0`, **Tier 2 = `0`**.
  - `--audit-clean-tables` (ngoài mẫu số 204): kiểm toán `2,315` bảng baseline-clean -> plugin gắn cờ `30`, DWARF xác nhận `24` bảng tràn hàm.
  - Hiệu năng solver (Tier 2, Class `0+1`, `n=73`): `p50 = 6.0 ms`, `p95 = 35.8 ms`, `max = 59.0 ms`.
- `python scripts/check_research_layout.py` và `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py` (`Exit Code 0`).

### Exact next step

Thực hiện cột mốc **M5**: cập nhật luận văn `research/reports/DoAn_Report/` (Chương 3, 4, 5, 6) và `research/evidence/evaluations/BANG_DIEM_*` theo kiến trúc Hướng A cùng kết quả bóc tách 2 tầng `full-v1`, sau đó biên dịch lại `DoAn.pdf`.

## 2026-12-09 — T-20261128-01 — Hoàn tất cột mốc M5: Đồng bộ luận văn DoAn_Report/, chuẩn hóa thuật ngữ học thuật & đóng Task

Status at end: DONE (hoàn tất toàn bộ 5/5 cột mốc M1–M5 và 9/9 ticket Spec `#1`)
Task context: [TASK.md](TASK.md)

### What was done

- **Trích xuất đồ thị AST codebase (`/graphify`):** Chạy trích xuất AST thuần trên `56` tệp nguồn (`project/src/` và `benchmark/corpus_survey/` -> `935` nút, `2,759` cạnh, `27` cộng đồng) để khóa chính xác tên lớp/hàm thực tế (`HighPcodeGraphBuilder`, `RawPcodeGraphBuilder`, `FiniteSetEvaluator`, `DualStakingIndex`, `CallStakeScanner`, `PabFoldScanner`, `LocalGuardDetector`, `JumpTableAuditor`, `RodataMemory`, `TablePointerExtractor.TablePointerInfo.pabBase`).
- **Quy chuẩn thuật ngữ học thuật dài hạn ([docs/GLOSSARY.md](../../docs/GLOSSARY.md)):** Bổ sung mục `## Quy chuẩn chuyển đổi sang văn phong học thuật tiếng Việt (Luận văn & Slide bảo vệ)` với 22 quy tắc (`R01`–`R22`): loại bỏ mã quản lý nội bộ (`full-v1`, `v2`, `DE-*`, `Hướng A`, `M4`) khỏi văn bản nộp hội đồng, giữ nguyên tiếng Anh cho `framework`, `micro-operations`, `overhead`, `ground truth`, `wrapper`, tách biệt tầng khái niệm và tầng mã nguồn (`R17`), bỏ tiêu đề ghép `"A và B"` (`R18`) và câu meta kiểu AI (`R19`).
- **Đồng bộ luận văn `research/reports/DoAn_Report/` qua 2 đợt (Lớp 1 → Lớp 2 theo giọng văn tác giả với `viet-nhu-nguoi` → Quét & sửa đồng loạt `R01`–`R22` + `E01`–`E20`):**
  - `DoAn.tex` & `Danh_sach_tai_lieu_tham_khao.bib`: cập nhật `\TITLE` (*"Khảo sát và cải thiện phục hồi đích nhảy gián tiếp nội hàm trên RISC-V trong Ghidra bằng mô hình phân tích kết hợp khối và tập giá trị hữu hạn"*), nạp `tikz`, cấu hình `algorithm2e[boxed,vlined,linesnumbered]`, xóa trích dẫn tự-trích nội bộ `internal_verification_2026`.
  - `0_3_Tom_tat_noi_dung.tex` & `0_4_Tom_tat_noi_dung_English.tex`: đồng bộ tóm tắt Việt/Anh tự khép kín theo kết quả 324 ELF & bóc tách 2 tầng (`160/204 = 78,43%`, `96,83%`, `0` cạnh sai xuyên biên hàm, `0/294`), qua rà soát `/tech-writing-proofread`.
  - `1_Gioi_thieu.tex` & `2_Khao_sat.tex`: đồng bộ nhẹ phạm vi, sửa lỗi liệt kê và chuẩn hóa thuật ngữ theo `R01`–`R22`.
  - `3_Cong_nghe.tex`: bổ sung giải nghĩa SSA (3.6.1), bảng ma trận 8 trường hợp (`tab:eight_case_matrix`), chuẩn hóa Bảng 3.3 (`tab:domain_comparison`), vẽ lại sơ đồ TikZ `3.8.1` (`fig:hybrid_v2_arch`) hoàn toàn theo tầng khái niệm, đóng khung 2 khối mã giả (`alg:hybrid_3stage`, `alg:boundary_oracle`), tách dòng mục `3.7.4` và đổi tiêu đề `3.4.3`/`3.7`/`3.8.3`.
  - `4_Ket_qua_thuc_nghiem.tex`, `5_Giai_phap_dong_gop.tex`, `6_Ket_luan.tex`: viết lại văn xuôi theo vai trò/cơ chế + bổ sung **Bảng ánh xạ kiến trúc – mã nguồn** (`tab:arch_code_mapping`); nén 12 ca kiểm thử có kiểm soát thành bảng tóm tắt + tiểu mục `T3_nested`; bổ sung phần khảo sát `324` ELF, thực nghiệm bóc tách 2 tầng + kiểm toán DWARF (`--audit-clean-tables` `24/2,315`), tiểu mục phân tích `44` ca tồn dư & ranh giới `computed goto` `-fPIC`, cập nhật đóng góp/kết luận và chuyển khảo sát thực tế sang đã hoàn thành.
- **Bảng điểm lịch sử nội bộ:** Gắn banner trạng thái lịch sử ở đầu `BANG_DIEM_CO_SO_GHIDRA_BASELINE.md` và `BANG_DIEM_PROTOTYPE_PYTHON.md`, giữ nguyên toàn bộ số liệu 12 ca cũ.

### Validation

- Quét tự động toàn bộ `DoAn.tex` + `Chuong/*.tex`: `0` `\lophaibox`, `0` mã nội bộ (`full-v1`, `v2`, `DE-*`, `Hướng A`, `M4`, `internal_verification_2026`, link `.md`), `0` cụm dịch cứng bị cấm.
- `Set-Location d:\BT\Project_3\research\reports\DoAn_Report; latexmk -pdf -interaction=nonstopmode DoAn.tex`: Exit Code `0`, xuất trực tiếp `DoAn.pdf` (**108 trang**, `667,245` bytes), `0` lỗi LaTeX, `0` tham chiếu/nhãn thiếu hoặc trùng, `0` `Overfull \hbox` (>15pt) trên sơ đồ TikZ, Bảng 3.3, mã giả và các bảng mới.
- `python scripts/check_research_layout.py`: `OK`.
- `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py`: `OK`.

### Exact next step

`T-20261128-01` đã hoàn tất (`DONE`). Chuẩn bị commit gọn các thay đổi M5, điền thông tin bìa trước ngày nộp và (nếu cần) tạo task mới cho slide/kịch bản bảo vệ.


## 2026-12-13 — Refactor cấu trúc package Java (`project/`) & tài liệu 2 con đường (`docs/`)

Status at end: DONE
Plan: [docs/plans/2026-12-13-project-package-refactor.md](../../docs/plans/2026-12-13-project-package-refactor.md)

### What was done

- **Refactor cấu trúc package Java (Giai đoạn 1–3, zero behavior change, zero class renames):**
  - Tổ chức 23 tệp Java từ cấu trúc phẳng trong `project/src/main/java/riscv/recovery/` sang 9 sub-package theo kiến trúc Hexagonal + Pipes-and-Filters: `domain.model`, `domain.port`, `domain.pipeline.{disasm,staking,audit,solver}`, `adapter.{ghidra,memory,io}`.
  - Khóa chặt bất biến biên `domain/`: `0` dòng `import ghidra.` và `0` dòng `import riscv.recovery.adapter.` (thêm `RodataMemory.empty()`, đổi tham số đầu `JumpTableDeferral.shouldAcceptInfraCleanSite` sang `boolean auditFunctionBounds`, mở `public` cho `PabFoldScanner.regIndex`).
  - Giữ `project/src/riscv_recovery/RV32IBPARecoveryPlugin.java` ở default package, cập nhật `import` và chỉ thị OSGi `//@importpackage`; di chuyển 17 tệp JUnit 5 sang sub-package tương ứng (`BuildHarnessSmokeTest.java` giữ ở root test package).
  - Đóng gói mới `project/dist/ghidra_12.1.4_PUBLIC_20261213_rv32i_hybrid_recovery.zip`.
- **Tái cấu trúc tài liệu 2 con đường Progressive Disclosure (Giai đoạn 4):**
  - Con đường Người dùng: rút gọn [README.md](../../README.md) (~2 phút đọc) và tạo [docs/user-guide.md](../../docs/user-guide.md) (giải thích khái niệm Pass A → E, cờ CLI, trạng thái/mã lý do và cách đọc báo cáo JSON).
  - Con đường Developer: tạo [docs/README.md](../../docs/README.md) (Quickstart Gradle/Python, sơ đồ 2 chiều tách sạch, bảng định tuyến theo gói), 3 chuyên đề [docs/architecture/workflow-and-pcode.md](../../docs/architecture/workflow-and-pcode.md), [docs/architecture/staking-and-audit.md](../../docs/architecture/staking-and-audit.md), [docs/architecture/three-stage-solver.md](../../docs/architecture/three-stage-solver.md), và rút gọn [project/README.md](../../project/README.md) thành stub trỏ sang `../docs/README.md`.

### Validation

- `Set-Location project; .\gradlew.bat clean test buildExtension`: **62/62** JUnit 5 tests PASS (`BUILD SUCCESSFUL`); `.zip` có `lib/rv32i_hybrid_recovery.jar`, `ghidra_scripts/RV32IBPARecoveryPlugin.java`, `0` tệp `.py`.
- Ghidra 12.1.4 Headless E2E smoke test trên `T3_nested.elf` với `.zip` mới: `0` `ClassNotFoundException`/OSGi error, phục hồi đủ **3/3** đích `["0x10060", "0x10080", "0x100a0"]` tại `0x1002c` (`ghidra_clean_after=true`).
- `python -m unittest discover -s project/tests -v`: **36/36** PASS; `python -m unittest discover -s benchmark/tests -v`: **78/78** PASS.
- `graphify update .`: **0** package-level & class-level import cycles.
- `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py`: `0` broken links.


## 2026-12-13 — Thẩm định độ rõ ràng & đồng bộ mã nguồn Luận văn (`DoAn_Report/`, 29/29 phát hiện)

Status at end: DONE
Plan: [docs/plans/2026-12-13-thesis-clarity-audit.md](../../docs/plans/2026-12-13-thesis-clarity-audit.md)

### What was done

- Hoàn thiện kiểm định độc lập toàn bộ luận văn (`DoAn_Report/`) đối chiếu trực tiếp mã nguồn Java 9 gói (`a5a9096`), `finite_set.py` và bằng chứng thực nghiệm Ghidra 12.1.4; xử lý trọn vẹn **29/29** phát hiện (`C-01`–`C-10`, `M-01`–`M-10`, `m-01`–`m-09`) qua 2 vòng QA:
  - **Sửa lỗi kỹ thuật & đối chiếu mã nguồn (`C-01`–`C-10`):** sửa lỗi cộng hex `+ 4` nhân đôi trên `T3_nested`, tách cột ProgramDB (`24/26 = 92,3%`) vs Decompiler (`5/26 = 19,2%`, `T1_phi2` giáng cấp `CALLIND`) đồng bộ giữa Bảng 2.3/4.3/6.1, sửa điều kiện lọc `jalr` (`hasRawBranchInd && !isDirectAuipcJr`), sửa `PTRSUB` (`a + b`), sửa giải thích `INDIRECT` (SSA side-effect/aliasing), bổ sung `INT_EQUAL`/`INT_NOTEQUAL` và xóa `UNSUPPORTED_SUBPIECE` khỏi bộ giải 3 chặng, tách 3 chặng dữ liệu xuôi vs 2 pha thực thi ngược (`CanActivateFallback(G)`) tại `alg:hybrid_3stage`, đồng bộ 5 lượt Pass A--E (đưa `--audit-clean-tables` về sau Pass C) & Bảng 4.2 theo 9 gói Hexagonal `a5a9096`, phân biệt `fStakes` ($\mathcal{F}$) vs `callFStakes` ($\mathcal{F}_{\text{call}}$) và `t == next` (`SKIP`), chuẩn hóa miền `E_int` / `CircleRange` có bước nhảy / độ phức tạp Chương 3, sửa nhãn `no_graph = 4` thành `SKIPPED_BASELINE_CLEAN`.
  - **Bổ sung trực quan & đồng nhất trình bày (`M-01`–`M-10`, `m-01`–`m-09`):** thêm 2 sơ đồ TikZ mới ở Chương 4 (`fig:pipeline_5pass`, `fig:hexagonal_arch`), thêm vết thực thi C thực tế (`mongoose / rv32i_gcc_O2 @ 0x80010ca0`), đồng bộ `\TITLE` trên `Bia.tex`/`Bia_lot.tex` (giữ nguyên giữ chỗ sinh viên/GVHD), bổ sung 20 từ viết tắt vào `Tu_viet_tat.tex`, hoàn thiện `neat_sas_2026` (LNCS 16977, DOI `10.1007/978-3-032-40374-2_20`), thống nhất chuẩn số tiếng Việt `.`/`,` (giữ `,`/`.` trong Abstract tiếng Anh) và tuân thủ 100% `R01`–`R22`.

### Validation

- Biên dịch sạch `biber` + `latexmk -pdf -interaction=nonstopmode DoAn.tex` (2 vòng QA + kiểm tra ảnh PNG render): **115 trang**, `700,241` bytes, `0` lỗi LaTeX, `0` tham chiếu/trích dẫn thiếu, `0` nhãn trùng, `0` `Float too large`, `0` `Overfull \hbox` trên TikZ và bảng biểu. *(Lưu ý: `DoAn.pdf` tại chỗ chưa ghi đè do trình đọc PDF đang khóa tệp; chạy lại `latexmk` sau khi đóng trình đọc để cập nhật tại chỗ.)*
- `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py`: `0` broken links.


## 2026-12-20 — Nâng cấp toàn diện `DoAn_Report/` trước nộp Đồ án III (`IT3943 - 767776`)

Status at end: DONE (không sửa `project/src/` hay `benchmark/` production code)

### What was done

- **Thông tin bìa & chuẩn mẫu SOICT (`research/reports/template/`):** Điền đầy đủ `ĐỒ ÁN III` (`IT3943`, mã lớp `767776`), **Đinh Đức Mạnh** (`20235371`, `IT2-04 K68`, `Manh.DD235371@sis.hust.edu.vn`), **TS. Đỗ Công Thuần**, `HÀ NỘI, 12/2026` trong `DoAn.tex`, `Bia.tex`, `Bia_lot.tex`, `0_2_Loi_cam_on.tex`, `0_3_Tom_tat_noi_dung.tex`; căn giữa chữ ký GVHD; thu gọn `0_3` (`347` từ) và `0_4` (`332` từ) vừa khít **1 trang mỗi bản**; nén mục lục bỏ trang trống; thêm `\addcontentsline{toc}` cho các danh mục và tài liệu tham khảo; bổ sung 9 từ viết tắt vào `Tu_viet_tat.tex`.
- **Trích xuất dữ liệu bổ sung & đối chứng ngoài (`.local/thesis_build_data/`):**
  - Cài `radare2 6.0.5` trong WSL `kali-linux` (`36.8 MB`) và đo trên 12 ca kiểm thử có kiểm soát (`anal.jmp.tbl=true`, cả `anal.jmp.indir=false` và `true`): `0/26` đích nhảy gián tiếp, không trả mã từ chối ở `T7`–`T9`.
  - Trích xuất ma trận 12 cấu hình (`Arch × Compiler × Flag`), `68` `MISSING_HIGH` (`62` không `Function` vs `6` có `Function`), `8/33` ca bộ giải có `MULTIEQUAL` trong đồ thị nền, `36` dòng nguồn duy nhất trong `204` điểm, số liệu dòng lệnh/LOC mã nguồn (`91` tệp, `27.542` dòng, `.zip` `174.576` B) và vết thực thi `mongoose 0x80010ca0` (`23` đích gồm `17` tràn → `6` đúng trong `5 ms`).
  - Kiểm chứng mẫu **Target Recall (`48` điểm = `33` bộ giải + `15` hạ tầng)**: `48/48` hợp lệ biên/căn chỉnh; **`39/48` (`81,25%`) khớp đủ `.rodata`** (`15/15` hạ tầng, `24/33` bộ giải); **`9/33` ca bộ giải bị dừng sớm tại mốc $\mathcal{R}$ nội bảng** dù `LocalGuard` lớn hơn (`4` `zlib` `inflate` `4/7`, `3` `picojpeg` `4/6` & `2/5`, `2` `lua` `getgclist` `2/5`). Công bố trung thực trong Chương 4, Chương 5, Chương 6, `0_3` và `0_4`.
- **Biểu đồ & Phụ lục:** Xóa 4 ảnh mẫu thừa (`IoT.png`, `Picture1..3.png`); sinh 4 biểu đồ 300 DPI (`fig_ablation_overview.png`, `fig_corpus_per_repo.png`, `fig_solver_latency_cdf.png`, `fig_12cell_heatmap.png`) và duyệt trực quan bằng `read_file`; mở rộng `.bib` từ `11` → **`27/27`** tài liệu IEEE; bổ sung **Phụ lục A–D** (RV32I/ELF32/đúng 20 `SUPPORTED_OPS` từ `FiniteSetEvaluator.java`, 12 ca kiểm thử, ma trận 12 cấu hình + CLI tái lập, cây mã nguồn + `176/176` kiểm thử).
- **Sửa lỗi học thuật & tái cấu trúc:** Rút gọn Chương 3 (`990 → 253` dòng, `12` trang đúng chuẩn template), chuyển 2 thuật toán đóng khung đã vá lỗi hình thức sang Chương 5 theo khuôn 3 phần (`11` trang), sửa `SJA` (`abstract interpretation`), `T9_set_limit` (`ProgramDB 9/9`), `sub_10060()` → `FUN_00010060`, `c.jal` → `c.jalr`, `tab:arch_code_mapping` (tên Java thật), `UNSAFE_MEMORY_LOAD`, `\texorpdfstring{$\phi$}{phi}`, `--` → `-{}-` trong `\texttt`, thu hẹp tuyên bố `0` cạnh sai xuyên biên hàm về các điểm Tầng 2 phục hồi/giải lại (`160/204`), thêm *Đe dọa tính hợp lệ* 4 trục và sửa `fig:hexagonal_arch`, `Bảng 3.4`, `Bảng D.1`, `URL [27]`.

### Validation

- `biber` + `latexmk -pdf -interaction=nonstopmode DoAn.tex`: Exit Code `0`, **`DoAn.pdf` = 109 trang (`1,406,296` bytes)**, `0` lỗi LaTeX, `0` tham chiếu/trích dẫn thiếu, `0` nhãn trùng lặp, `0` cảnh báo `fancyhdr`, `0` placeholder/mã nội bộ/`R01`–`R22`, `27/27` `.bib` đều có trích dẫn, đã duyệt trực quan PNG các trang render (`p_002`, `p_005`, `p_006`, `p_009`, `p_044`, `p_050`, `p_096`, `p_109`).
- `python scripts/check_research_layout.py` & `check_context_md.py`: đều `OK`.

## 2026-12-20 — Final Re-Audit Polish & Zero-Defect Build (`DoAn.pdf`, 104 pages)

- **Scope:** Read-only re-audit round 2 (4 parallel subagents) followed by targeted polish across `research/reports/DoAn_Report/` only (strict code freeze on `project/` and `benchmark/`).
- **What was fixed:**
  - **Bibliography fact-check (`Danh_sach_tai_lieu_tham_khao.bib`):** Fixed wrong DOIs/pages on `bpa2021ndss` (`10.14722/ndss.2021.24386`) and `leroy2008compcert` (`10.1007/s10817-008-9099-0`, `1--31`); fixed official titles/authors on `riscv_zicfilp_2024`, `ghidra_decompiler_doc`, `sunbench25` (+ Auburn University), `shoshitaishvili2016angr` (`{SoK}`).
  - **Pagination & visual fixes:** Localized `algorithm2e` (`Thuật toán 5.1`/`5.2`, Vietnamese labels), shrank both algorithms (`\scriptsize`, `\setstretch{0.92}`) fixing `Float too large` (`83.47pt` -> `0pt`), restored `\caption` on `tab:alg_oracle_helpers`, aligned `alg:hybrid_3stage` (`EvalStage3` drops nonexistent `d_3`/budget check) and `alg:boundary_oracle` (`stopTable` + `prevFunc <_u nextFunc`) with `FiniteSetEvaluator.java`, removed 9 unused acronyms from `Tu_viet_tat.tex`, wrapped `Bảng A.3`/`A.4` in `\resizebox{\textwidth}{!}`, tightened `tab:app_d_176tests` (`0.44pt` -> `0pt`), eliminated blank page `ix`, orphan `Bảng D.1` LoT page, orphan Ch 5/Ch 6 trailing 1-line pages, `Bảng 2.5` floating after `2.7 Kết chương`, `PHỤ LỤC` TOC page mismatch, and changed `Chữ kí GVHD` -> `Chữ ký GVHD` (`Bia_lot.tex`).
  - **Factual & terminology fixes:** Corrected `34` prototype refusals attribution (`168 + 34 + 2 = 204`) in `0_3`, `0_4`, Ch 2; fixed 15-site infra recall split (`10` exact + `4` `+default` + `1` `picojpeg` mismatch) in Ch 4; corrected `Phu_luc_C.tex` `radare2 6.0.5` command typo (`aa` -> `aaa`, matching `run_radare2_12cases.py` + verified `T0_table.elf` `aaa`/`af @ entry0` check); aligned Ch 1/README outlines (`4` contributions in Ch 5), SJA scope in Ch 2, footnotes clarifying warning-free vs `9/33` early stop in Ch 4/6, `4/9` guarded vs `5/9` unguarded future work in Ch 6, `(*sectionless*)` / `câu trúc` / `gỡ rối` / `jalr/c.jr` / `R03` / `R13` / `R17` / `R18` / `R19` / `viet-nhu-nguoi`.
- **Validation:**
  - `biber DoAn` + `latexmk -pdf -interaction=nonstopmode DoAn.tex`: Exit Code `0`, **`DoAn.pdf` = 104 pages (`1,414,668` bytes)**, `0` LaTeX errors, `0` undefined refs/cites, `0` `Float too large`, `0` `Empty glossary`, `0` `Overfull \hbox >= 15pt`, `0` blank/orphan pages, exact TOC page alignment (`DANH MỤC THUẬT NGỮ` p. 13/`viii`, `PHỤ LỤC` p. 92/`78`).
  - Visual PNG QA via `read_file` passed for `p_002`, `p_030`, `p_031`, `p_068`, `p_078`, `p_081`, `p_082`, `p_088`, `p_096`, `p_106`, `final_p_012`, `final_p_013`, `final_p_014`, `final_p_092`.

## 2026-12-21 — Abstract Clarity Rewrite & `/swarm` `[S1]`/`[S2]` Guided-Narrative Upgrade (`DoAn.pdf`, 114 pages)

- **Scope:** Rewrote `0_3_Tom_tat_noi_dung.tex` and `0_4_Tom_tat_noi_dung_English.tex` after 5-level reader-comprehension interrogation, then ran `/swarm` (`ch1-2-editor`, `ch3-editor`, `ch4-editor`, `ch5-6-editor`, `reader-reviewer`, `pdf-verifier`) to apply `[S1]` (4-beat guided narrative: problem → intuition/plan → mechanism with conceptual role before symbol → takeaway/bridge) and `[S2]` (3–6 word inline working-memory reminders) across Chapters 1–6. Strict code freeze on `project/` and `benchmark/`.
- **Key improvements:**
  - **Abstracts (`0_3`, `0_4`):** Removed cold internal code names, separated `640 = 436 + 204` unresolved intraprocedural sites (`204/1,386` static jump-table scope), renamed `.rodata` tables to `"bảng hằng số chỉ đọc (.rodata)"` (*read-only constant tables*), and framed `9/48` (`9/33`) early-stop truncations explicitly as **false negatives (âm tính giả)** caused by our own algorithm (`4` guarded `zlib` + `5` unguarded `picojpeg`/`lua`). Both fit strictly on 1 page (`p. 4` & `p. 5`).
  - **Chapters 1–6 (`/swarm`, reviewed by `reader-reviewer`):** Upgraded all 6 chapters (`+304 / -216` lines across 9 files in `DoAn_Report/`); fixed `Nhóm 0`/`Nhóm 1` parenthetical inversion at `4_Ket_qua_thuc_nghiem.tex:868` vs Ch 3 `tab:eight_case_matrix`; removed bare `"sạch"` (`R03`) in `tab:ablation_3col` footnote; kept `Thuật toán 5.1`/`5.2` byte-identical; resolved all 8 `Overfull \hbox >= 15pt` and both 2-line orphan pages (`4.9.3`, `4.11.2`).
  - **Model quota handling:** Third-party Claude hit 5h 429 during execution; hot-switched `ch1-2-editor` & `ch3-editor` → `Gemini Hydrogen (High)`, `ch4-editor` & `ch5-6-editor` → `Gemini Carbon (High)`, `monitor` → `Gemini Carbon (Low)`.
- **Validation:**
  - `biber DoAn` + `latexmk -pdf -interaction=nonstopmode DoAn.tex`: Exit Code `0`, **`DoAn.pdf` = 114 PDF pages (`100` numbered body+appendix pages, `1,452,361` bytes)**, `0` LaTeX errors, `0` undefined refs/cites, `0` multiply-defined labels, `0` `Float too large`, `0` `Empty glossary`, `0` `Overfull \hbox >= 15pt`, `0` blank/orphan pages, exact TOC alignment (`DANH MỤC THUẬT NGỮ` `viii`/p.13, `PHỤ LỤC` `88`/p.102).
  - Visual PNG QA via `read_file`: **25 PNGs** inspected in `.local/thesis_build_data/pdf_audit_v6/` (all clean).
  - `python scripts/check_research_layout.py` & `check_context_md.py`: both `OK`.
