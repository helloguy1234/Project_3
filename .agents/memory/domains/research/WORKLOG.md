# Worklog — research/

## 2026-10-21 — T-20261021-01 — Bootstrap research context

Status at end: IN_PROGRESS
Task context: [../TASK.md](../TASK.md)

### What was done

Ghi lại ownership của evidence/report, mức hoàn thiện của thesis và các ràng buộc về truth discipline. Không sửa LaTeX hoặc primary evidence.

### Evidence / files

- `research/CONTEXT.md`
- `research/analysis/evidence/README.md`
- `research/validation/benchmark-manager-v1.1/README.md`
- `research/docs/DoAn_Report/Chuong/1_Gioi_thieu.tex`

### Validation

Preservation checker sẽ được chạy ở checkpoint hoàn tất. Không yêu cầu rebuild LaTeX vì task không sửa report source.

### Decisions / findings

Chưa tạo context con cho thesis vì hiện không có active thesis-writing task. Quy trình Gemini viết/Codex kiểm tra được giữ như một quyết định bền vững từ cuộc trao đổi.

### Why work stopped

Chờ validation chung của task root.

### Exact next step

Chạy preservation checker và cập nhật milestone khi task root hoàn tất.

## 2026-10-21 — T-20261021-01 — Research context validated

Status at end: DONE
Task context: [../TASK.md](../TASK.md)

### What was done

Nghiệm thu context của evidence, validation và thesis project; không sửa báo cáo hoặc primary evidence.

### Evidence / files

- `research/CONTEXT.md`
- `research/analysis/evidence/`
- `research/validation/`

### Validation

Preservation checker xác nhận report/template/evidence/fixtures unchanged. LaTeX không rebuild vì source không đổi.

### Decisions / findings

Research scope không có active task sau bootstrap; context con cho thesis chỉ tạo khi bắt đầu một task dài hạn thực sự.



## 2026-10-22 — T-20261021-02 — Hoàn tất refactor luận văn và Chương 2

Status at end: DONE
Task context: [archive/superseded-notes/thesis-drafting-202610/TASK.md](archive/superseded-notes/thesis-drafting-202610/TASK.md)

### What was done

- Hoàn thiện `Chuong/2_Khao_sat.tex` gồm 7 mục từ 2.1 đến 2.7, tích hợp 3 bảng đối chuẩn (related work, microbenchmark fixtures, Ghidra 12.0.4/12.1.4 baseline) và 8 yêu cầu kỹ thuật đối với giải pháp.
- Dọn dẹp `DoAn.tex` loại bỏ các phụ lục template mẫu, biên dịch thành công `DoAn.pdf` (30 trang) qua `latexmk` với 0 lỗi và 0 citation undefined.

### Evidence / files

- `research/docs/DoAn_Report/Chuong/2_Khao_sat.tex`
- `research/docs/DoAn_Report/DoAn.pdf`
- `research/docs/DoAn_Report/TASK.md`

### Validation

- LaTeX build: 30 pages, 0 errors, 0 undefined citations.
- Project tests: 2/2 passed.
- Benchmark tests: 35/35 passed.

### Decisions / findings

- Đã khóa toàn bộ kiến trúc 6 chương theo đề cương nghiên cứu kỹ thuật. Không còn nội dung use case hay CSDL/UI của template.


## 2026-11-08 — T-20261024-01 — Hoàn thiện 6 chương luận văn và bảng điểm đối soát

Status at end: DONE
Task context: [../TASK.md](../TASK.md) *(tái dựng từ commits `05c4d69`, `c828665` và root `WORKLOG.md`)*

### What was done

- Thiết lập bảng điểm đối soát cơ sở Ghidra và Prototype Python (`BANG_DIEM_CO_SO_GHIDRA_BASELINE.md`, `BANG_DIEM_PROTOTYPE_PYTHON.md`).
- Hoàn thiện nội dung Chương 3–6 của luận văn trong `research/docs/DoAn_Report/`, xóa các thẻ `% TODO:` và biên dịch `DoAn.pdf`.

### Evidence / files

- Commits `05c4d69`, `c828665`
- `research/analysis/evidence/BANG_DIEM_CO_SO_GHIDRA_BASELINE.md`, `research/analysis/evidence/BANG_DIEM_PROTOTYPE_PYTHON.md`

### Validation

- Build `DoAn.pdf` sạch không lỗi `latexmk`.

## 2026-11-15 — T-20261115-01 — Khắc phục CRIT-02/INFO-01 & 3 báo cáo phản biện Viva Voce

Status at end: DONE
Task context: [../TASK.md](../TASK.md) *(tái dựng từ commits `1fd91d5`, `b6b5b25`, `867a3e2`, `b2e34e6`, `89f1428`)*

### What was done

- Điền thông tin hành chính và viết lại tóm tắt 4 phần trong `DoAn_Report` (`1fd91d5`).
- Căn chỉnh mô tả `RV32IBPARecoveryPlugin` (`GhidraScript` độc lập vs hướng phát triển `AutoAnalysisManager`) trong `research/CONTEXT.md` và Chương 4, 6 (`b6b5b25`).
- Biên dịch lại `DoAn.pdf` (106 trang) và xuất bản 3 báo cáo kiểm định/mô phỏng bảo vệ đồ án (`b2e34e6`, `89f1428`).

### Evidence / files

- `research/defense_audit_theme1_testing_report.md`, `research/defense_audit_theme2_design_report.md`, `research/defense_simulation_report.md`
- `research/docs/DoAn_Report/DoAn.pdf` (106 trang)

### Validation

- Số trang `DoAn.pdf` xác minh qua `pypdf`: 106 trang.

## 2026-11-22 — T-20261122-01 — Đồng bộ research/CONTEXT.md và sửa broken links

Status at end: DONE
Task context: [../TASK.md](../TASK.md)

### What was done

- Xóa Task ID ảo `T-20261115-01 IN_PROGRESS` trong `research/CONTEXT.md` (chuyển `Active work` về `none`).
- Bổ sung 3 báo cáo phản biện Viva Voce và 2 bảng điểm đối soát vào mục tài liệu chính; đồng bộ trạng thái `DoAn_Report/` (106 trang).

### Evidence / files

- `research/CONTEXT.md`, `research/reports/CONTEXT.md`

### Validation

- `check_context_md.py`: Exit 0 (0 broken links, 0 sync errors).

## 2026-11-22 — T-20261122-02 — Tái cấu trúc research sang 5 nhánh thích ứng

Status at end: DONE
Task context: [../TASK.md](../TASK.md)

### What was done

- Di chuyển toàn bộ tệp trong `research/` sang kiến trúc 5 nhánh (`reports/`, `evidence/`, `notes/`, `references/`, `archive/`).
- Cô lập 2 project LaTeX: `reports/DoAn_Report/` (báo cáo chính, sạch tệp build và tệp mẫu dư) và `reports/template/` (mẫu chuẩn SoICT nguyên bản).
- Chuẩn hóa ghi chú: tách `tóm tắt project.md` thành `project-synthesis.md` và `corpus-survey-and-cleanup-plan.md`; tách lý thuyết sạch sang `block-memory-and-bpa.md` và `jump-table-and-sja-notes.md`.
- Tạo manifest `research/layout.json` (schema v1) và script kiểm chuẩn `workspace/maintenance/check_research_layout.py`.
- Lưu trữ tài liệu cũ, nháp superseded và snapshot lịch sử vào `research/archive/` có Git theo dõi.
- Cập nhật script đóng gói `package_benchmark.py` đọc cấu hình `packaging` từ manifest.
- Biên dịch lại và nghiệm thu báo cáo chính `research/reports/DoAn_Report/DoAn.pdf` (106 trang).

### Evidence / files

- `research/layout.json`
- `workspace/maintenance/check_research_layout.py`
- `research/reports/` (`DoAn_Report/`, `template/`, `CONTEXT.md`, `WORKLOG.md`, `README.md`)
- `research/evidence/` (`source-audits/`, `evaluations/`, `README.md`)
- `research/notes/` (`architecture/`, `theory/`, `defense/`, `README.md`)
- `research/references/` (`papers/`, `surveys-and-specs/`, `writing-guides/`, `README.md`)
- `research/archive/` (`from-old-project/`, `superseded-notes/`, `validation-snapshots/`, `README.md`)

### Validation

- `check_context_md.py`: 32 MD files checked, 0 broken links, AGENTS.md=12271B, DEAD_ENDS.md=19L, TASK.md=76L, 4 skills synced.
- `check_research_layout.py`: Exit code 0 (cấu trúc và manifest khớp 100%).
- `latexmk`: Biên dịch sạch `DoAn.pdf` (106 trang, 577,555 bytes, 0 lỗi).
- `project/tests`: 10/10 tests pass OK.
- `benchmark/tests`: 35/35 tests pass OK.
- `benchmark.cli doctor`: 10/10 checks OK, 12 testcase manifests hợp lệ.
- `package_benchmark.py`: Đóng gói smoke-test thành công (302 files, 6,232,524 bytes, testzip pass).

### Decisions / findings

- Thư mục `research/` chuyển hoàn toàn từ cấu trúc phẳng/hỗn tạp sang kiến trúc 5 nhánh theo vai trò nội dung rõ ràng.
- Toàn bộ liên kết tương đối trong các tệp tài liệu và context đã được cập nhật đồng bộ, đảm bảo tính toàn vẹn và thích ứng qua `research/layout.json`.

### Why work stopped

Task hoàn thành nghiệm thu đầy đủ tất cả các tiêu chí của kế hoạch T-20261122-02.

### Exact next step

Sẵn sàng nhận nhiệm vụ tiếp theo từ người dùng.
