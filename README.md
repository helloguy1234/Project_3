# RV32I / Ghidra thesis workspace

Workspace nghiên cứu phục hồi đích nhảy gián tiếp nội hàm trên RV32I/RV32C, quanh
`BRANCHIND`, High P-code SSA và phân tích tập giá trị trong Ghidra. Đóng góp
phần mềm hiện gồm bộ giải Python BPA-Lite (`finite_set.py` hỗ trợ `BlockMemory`,
`LOAD`, căn chỉnh RV32C 2-byte, `INT_NOTEQUAL`/`INT_EQUAL`) và kịch bản Ghidra
Java độc lập (`RV32IBPARecoveryPlugin.java` chạy qua GUI hoặc `analyzeHeadless
-postScript` để ghi `COMPUTED_JUMP` và `SwitchOverride`). Tích hợp ngầm vào
`AutoAnalysisManager` (`AbstractAnalyzer`) và kiểm chứng trên corpus compiler
quy mô lớn là hướng phát triển tiếp theo.

```text
project/                  Phần triển khai đóng góp của đồ án
  src/riscv_recovery/      Evaluator finite-set và Ghidra Java Script BPA-Lite
  tests/                  Kiểm tra artifact (10/10 unit tests), không cần Ghidra
benchmark/                Công cụ thực nghiệm dùng để đánh giá artifact
  core/                   BenchmarkRunner, cấu hình, compiler/Ghidra, storage
  harness/                Parser, oracle bytes độc lập, CFR
  testcases/              Manifest JSON và source của 12 testcase
  rv32i-edgecases/         Sáu fixture ELF/ground truth đã pin, giữ nguyên bytes
  generators/             Generator fixture xác định (gồm rv32i_extended.py)
  ghidra_scripts/          Script xuất baseline/raw/High P-code
  configs/                Defaults, profile, cấu hình riêng máy
  reference/              Raw exports 12.0.4/12.1.4/extended-12.1.4 đã khóa hash
  ui/                     Streamlit Benchmark Manager
  runs/                   Mỗi lần chạy mới có thư mục riêng
  exports/                Gói bàn giao và dữ liệu xuất mới
  tests/, integrations/   Regression (35/35 tests) và NEAT/SUNBench25
research/                 Hồ sơ nghiên cứu (5 nhánh: reports, evidence, notes, references, archive)
  reports/                Dự án luận văn chính DoAn_Report (106 trang) & template SOICT
  evidence/               Bằng chứng kỹ thuật sống (source-audits & evaluations)
  notes/                  Tài liệu ghi chú phân tích theo chủ đề (architecture, theory, defense)
  references/             Tài liệu gốc (papers, surveys-and-specs, writing-guides)
  archive/                Lưu trữ lịch sử, đồ project cũ và snapshot di chuyển
.agents/                  Hệ sinh thái AI (skills, plugins, memory tập trung)
scripts/                  Tiện ích bảo trì (đóng gói, kiểm tra layout)
.local/                   Ghidra/dependency cục bộ; không phải mã đồ án
archive/                  Archive, legacy runs/output/workspace và biên bản migration
```

Hướng phụ thuộc: `benchmark -> project`, `benchmark -> external tools`.
`project` không phụ thuộc benchmark hoặc tài liệu nghiên cứu.

Cần Python 3.11+. Để kiểm tra môi trường và chạy lại kết quả đã lưu:

```powershell
python -m benchmark.cli doctor
python -m benchmark.cli list
python -m benchmark.cli replay T3_nested --version 12.1.4 --expect-reference
```

Replay dùng export Ghidra đã khóa hash; nó không chạy Ghidra mới. Chạy thực bằng
bản Ghidra đã cài trong workspace và JDK tương thích:

```powershell
python -m benchmark.cli run T3_nested --ghidra-home .local/tools/ghidra_12.1.4_PUBLIC --expect-reference
```

Mở Benchmark Manager:

```powershell
python -m pip install -r benchmark/requirements-ui.txt
python -m benchmark.cli ui
```

Trong workspace này Streamlit đã được cài riêng tại `.local/python`; lệnh `ui`
tự nạp vị trí đó. GUI có Setup, Test Cases, Configure Run và Results; mọi lần
chạy đều qua cùng `BenchmarkRunner`. GCC/Clang chỉ áp dụng cho testcase source/driver;
sáu fixture pin được dựng trực tiếp từ bytes, không có compiler/optimization.
Đường dẫn máy lưu trong `benchmark/configs/benchmark.local.json`, không sửa Python.

Toolchain RISC-V trong WSL cũng được hỗ trợ: chọn `wsl` và distro ở Setup.
Cấu hình máy này đã chọn `kali-linux`; GCC 15.2.0 và Clang 21.1.8 đã chạy thực
qua ELF RV32I tới Ghidra Windows. Xem [hướng dẫn WSL](benchmark/README.md#windows-with-a-wsl-toolchain).

Kết quả mới nằm tại `benchmark/runs/<run-id>/`: mở `run.json`, `results.json`,
`summary.md`, hoặc xem trang Results. Mỗi run lưu snapshot source/manifest,
ground truth/hash, ELF, commands, phiên bản công cụ, P-code và log khi được tạo.
Lỗi công cụ là `FAIL` có category; model từ chối là `ANALYSIS_REJECTED`, có thể
làm run thành `PARTIAL`. Không tính từ chối như một tập đích rỗng thành công.

`T3_nested` vẫn có baseline `{0x10080, 0x100a0}` và prototype/ground truth
`{0x10060, 0x10080, 0x100a0}`. `T7_unknown` không được chấm như ground truth rỗng.

Tài liệu, ngữ cảnh và kiểm tra:

- [Ngữ cảnh dự án (CONTEXT.md)](.agents/memory/CONTEXT.md) và [Ngõ cụt cần tránh (DEAD_ENDS.md)](.agents/memory/DEAD_ENDS.md).
- [Artifact và cách dùng evaluator](project/README.md).
- [Benchmark: CLI, GUI, schema testcase, cấu hình, kết quả và lỗi](benchmark/README.md).
- [Hồ sơ nghiên cứu và báo cáo](research/README.md).
- [Kế hoạch, phân loại và mapping migration](archive/migration-records/migration-plan.md).
- [Báo cáo nghiệm thu và giới hạn xác minh](research/archive/validation-snapshots/benchmark-manager-v1.1/README.md).
- [Tích hợp NEAT/SUNBench25](benchmark/integrations/neat/README.md).

```powershell
python -m unittest discover -s project/tests -v
python -m unittest discover -s benchmark/tests -v
python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py
python scripts/package_benchmark.py
```

Toàn bộ tài liệu, template và báo cáo luận văn chính thức nằm tại `research/reports/`.
Các thư mục tàn dư cũ và shim tương thích ngược đã được dọn dẹp sạch vào ngày 2026-10-22
(bản lưu an toàn nằm tại `archive/backup_legacy_docs_root.zip` và `archive/backup_legacy_root_shims.zip`).
