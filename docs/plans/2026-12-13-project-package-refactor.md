# Kế hoạch Refactor cấu trúc Package Java (`project/`) — Phương án A

- **Ngày lập:** 2026-12-13
- **Trạng thái:** DONE (2026-12-13)
- **Phạm vi:** Cô lập 100% trong `project/` (`src/main/java/`, `src/test/java/`, `src/riscv_recovery/RV32IBPARecoveryPlugin.java`, `project/dist/`). Đã xác minh `0` tham chiếu `riscv.recovery` trong `benchmark/` và `scripts/`, và `0` kiểu top-level `package-private` trong 23 file Java hiện hành.
- **Bất biến bắt buộc (Zero Behavior Change):**
  - Không đổi tên bất kỳ class/interface/enum/record nào trong 23 file (giữ khớp 100% với Bảng ánh xạ kiến trúc – mã nguồn tại Chương 4 của `DoAn.pdf`).
  - Không thay đổi logic thuật toán hay hành vi runtime.
  - Giữ nguyên vị trí `project/src/riscv_recovery/RV32IBPARecoveryPlugin.java` ở default package để `project/build.gradle` đóng gói vào `ghidra_scripts/` và giữ tương thích với Ghidra Script Manager / `analyzeHeadless -postScript`.

---

## 1. Mục tiêu kiến trúc

Tổ chức lại 23 file Java phẳng trong `project/src/main/java/riscv/recovery/` theo mô hình **Hexagonal Architecture (Ports & Adapters)** ở trục dọc kết hợp **Orchestrated Pipes-and-Filters** ở trục ngang:

- **Trục dọc (Layered API):** Tách tuyệt đối tầng lõi Java thuần (`domain.*` — `0%` phụ thuộc `ghidra.*` và `0%` phụ thuộc `adapter.*`) khỏi tầng kết nối bên ngoài (`adapter.*`).
- **Trục ngang (Pipes & Filters):** Tách 4 bộ lọc xử lý nối tiếp nhau (`disasm` → `staking` → `audit` → `solver`) chạy dưới sự điều phối 5 lượt (Pass A → E) của `RV32IBPARecoveryPlugin.java`.

---

## 2. Bản đồ di chuyển 23 file Java (Giai đoạn 1)

| Package đích (`riscv.recovery.*`) | Vai trò kiến trúc | Danh sách file di chuyển | Số file |
|---|---|---|---:|
| `domain.model` | Data Contracts / Pipes (Java thuần, chỉ chứa kiểu dữ liệu) | `UnifiedGraph.java`, `OracleContext.java`, `LocalGuard.java`, `EvaluationResult.java`, `EvaluationStatus.java`, `RefuseException.java`, `JumpTableAuditResult.java` | 7 |
| `domain.port` | Port Interface do tầng lõi định nghĩa | `RodataMemory.java` | 1 |
| `domain.pipeline.disasm` | Filter 1 — Lọc lệnh máy RV32I/RV32C hợp lệ | `RiscvInstructionFilter.java` | 1 |
| `domain.pipeline.staking` | Filter 2 — Dựng mốc biên kép `.text` + `.rodata` | `CallStakeScanner.java`, `PabFoldScanner.java`, `DualStakingIndex.java` | 3 |
| `domain.pipeline.audit` | Filter 3 — Sàng lọc & kiểm duyệt bảng nhảy | `JumpTableAuditor.java`, `JumpTableDeferral.java` | 2 |
| `domain.pipeline.solver` | Filter 4 — Bộ giải kết hợp 3 chặng | `TablePointerExtractor.java`, `FiniteSetEvaluator.java` | 2 |
| `adapter.ghidra` | Adapter nối Ghidra API (duy nhất nhóm này `import ghidra.*`) | `GhidraDualStakingCollector.java`, `HighPcodeGraphBuilder.java`, `RawPcodeGraphBuilder.java`, `LocalGuardDetector.java` | 4 |
| `adapter.memory` | Adapter giả lập bộ nhớ `.rodata` cho unit test | `InMemoryRodata.java` | 1 |
| `adapter.io` | Adapter đầu vào CLI & đầu ra báo cáo JSON | `RecoveryOptions.java`, `RecoveryReport.java` | 2 |

**Ràng buộc kiểm tra sau di chuyển:**
- Cập nhật khai báo `package` và `import` trong cả 23 file.
- Chỉ mở quyền `public` ở mức tối thiểu nếu có hàm/constructor `package-private` bị gọi xuyên sub-package.
- Kiểm tra bằng grep: `0` dòng `import ghidra.` hoặc `import riscv.recovery.adapter.` trong toàn bộ `src/main/java/riscv/recovery/domain/`.

---

## 3. Đồng bộ Entry Point & 16 file JUnit 5 Test (Giai đoạn 2)

1. Cập nhật các dòng `import riscv.recovery.*` trong `project/src/riscv_recovery/RV32IBPARecoveryPlugin.java` sang các sub-package mới; kiểm tra chỉ thị `//@importpackage` tương thích với Ghidra Script loader.
2. Di chuyển 16 file test trong `project/src/test/java/riscv/recovery/` sang đúng sub-package tương ứng và cập nhật `package`/`import`.

---

## 4. Cổng kiểm chứng 4 lớp (Giai đoạn 3)

Refactor chỉ được xem là hoàn tất khi vượt qua đủ 4 kiểm chứng:

1. **JUnit 5 + Đóng gói Ghidra Extension:**
   - Chạy `.\gradlew.bat clean test buildExtension` trong `project/`.
   - Tiêu chí: `62/62` JUnit 5 tests PASS; sinh gói `.zip` mới trong `project/dist/` có đủ `lib/*.jar`, `ghidra_scripts/RV32IBPARecoveryPlugin.java`, và `0` file `.py`.
2. **Kiểm chứng Ghidra 12.1.4 Headless End-to-End:**
   - Chạy `RV32IBPARecoveryPlugin.java` cùng extension `.zip` mới trên `T3_nested.elf`.
   - Tiêu chí: nạp thành công mọi sub-package (không `ClassNotFoundException`), phục hồi đủ `3/3` đích `{0x10060, 0x10080, 0x100a0}` và sạch cảnh báo decompiler.
3. **Hồi quy Python & ngữ cảnh:**
   - Chạy `python -m unittest discover -s project/tests -v` (`36/36` PASS).
   - Chạy `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py` (`0` broken links).
4. **Cập nhật đồ thị mã nguồn:**
   - Chạy `graphify update .` để xác minh `0` import cycles và xác nhận phân cụm kiến trúc mới.

---

## 5. Hệ thống tài liệu giải thích mã nguồn (Giai đoạn 4 — Commit riêng sau khi Giai đoạn 3 xanh)

Áp dụng nguyên tắc **Progressive Disclosure** (mỗi cánh cửa chỉ đưa đúng lượng thông tin người đọc cần ở bước đó), tách bạch hoàn toàn **2 con đường tiếp cận**:

### 5.1. Con đường 1 — Người dùng có chuyên môn (Reverse Engineer / Giảng viên)
Chỉ cần biết công cụ làm gì, cài đặt & chạy thế nào, cấu hình ra sao và khi nào tin được kết quả — **không** nhồi nhét cấu trúc 23 file Java hay chi tiết nội bộ.

1. **`README.md` (gốc repo — Cửa 1, đọc trong ~2 phút):**
   - Dự án này là gì & giải quyết vấn đề gì của Ghidra trên RV32I/RV32C.
   - Làm được gì & giới hạn an toàn (bảng nhảy tĩnh trong `.rodata`, `0` cạnh sai xuyên biên hàm; từ chối an toàn với RAM ghi được, con trỏ hàm, `computed goto` `-fPIC`).
   - Hướng dẫn cài đặt `.zip` extension vào Ghidra 12.1.4 GUI và chạy nhanh (GUI Script Manager + `analyzeHeadless -postScript` + 1 mục ngắn cho Benchmark CLI/UI).
   - Lưu ý vận hành (`Ghidra 12.1.4`, `--mode=full|infra-only`, `--audit-clean-tables`, `--json-out`) và ghi chú rõ rằng toàn bộ hướng dẫn build/test, kiến trúc và tài liệu phát triển nằm tập trung tại `docs/`.
   - 2 đường dẫn đi tiếp rõ ràng: `docs/user-guide.md` (hiểu cách hoạt động để cấu hình) và `docs/README.md` (hướng dẫn build/test & bản đồ kiến trúc dành cho Developer).
2. **`docs/user-guide.md` (Cửa 2 — chỉ mở khi cần hiểu cơ chế để dùng & config):**
   - Giải thích ở mức khái niệm (không nhắc tên class Java): 5 lượt xử lý (Pass A → E) làm gì trên tệp ELF.
   - Giải thích tường minh các cờ CLI, ý nghĩa các trạng thái & mã từ chối an toàn (`FINITE_UNDER_MODEL`, `REFUSED`, `UNSAFE_MEMORY_LOAD`, `SET_LIMIT`, `CROSS_FUNCTION_TARGET`…), và cách đọc báo cáo JSON (`--json-out`).

### 5.2. Con đường 2 — Developer / Contributor (Quay lại sau thời gian dài hoặc mới tham gia)
Mục tiêu là **loại trừ nhanh** những module không liên quan và **nhắm thẳng** tới đúng file/hàm cần đọc, sau đó đọc code kèm comment giải thích *"tại sao"*.

3. **`docs/README.md` (Cửa 1 — Bản đồ định tuyến & Developer Quickstart):**
   - **Developer Quickstart** ngay trên cùng: lệnh build Gradle (`.\gradlew.bat clean test buildExtension`), chạy `62` JUnit 5 + `36` Python tests và đóng gói `.zip` extension.
   - Sơ đồ kiến trúc 2 chiều gọn, không đè hộp (Trục dọc: Layered API `domain/` vs `adapter/`; Trục ngang: 4 Filter `disasm → staking → audit → solver`).
   - Bảng định tuyến nhanh theo từng package/vai trò (mỗi mục 1–2 dòng đủ để nhận diện & loại trừ ngay, ví dụ biết `staking` không phải chỗ xử lý P-code fallback để nhảy thẳng sang cụm đúng).
   - Liên kết tới 3 tài liệu chuyên đề trong `docs/architecture/`, `docs/GLOSSARY.md` và `docs/architecture-decisions/` (3 ADR).
4. **`docs/architecture/` (Cửa 2 — Chỉ 3 file ngắn theo 3 cụm nghiệp vụ chính):**
   - `docs/architecture/workflow-and-pcode.md`: Luồng 5 Pass trong `RV32IBPARecoveryPlugin.java` + cơ chế dựng `UnifiedGraph` và fallback giữa High P-code (`HighPcodeGraphBuilder`) và Raw P-code (`RawPcodeGraphBuilder`), chỉ đích danh hàm mấu chốt (`evaluateAndRecoverSite()`, `shouldRetryWithRawPcode()`).
   - `docs/architecture/staking-and-audit.md`: Cơ chế mốc biên kép (`CallStakeScanner`, `PabFoldScanner`, `DualStakingIndex`) và kiểm duyệt bảng nhảy (`JumpTableAuditor`, `JumpTableDeferral`).
   - `docs/architecture/three-stage-solver.md`: Bộ giải 3 chặng (`TablePointerExtractor`, `FiniteSetEvaluator`, cổng `RodataMemory`) + cơ chế từ chối an toàn (`RefuseException`).
5. **`project/README.md` (Chỉ giữ bản rút gọn tối thiểu để tránh gãy link cũ):**
   - Chỉ 4–6 dòng nêu phạm vi thư mục `project/` (mã nguồn + unit tests, không chứa hướng dẫn build trùng lặp) và trỏ thẳng sang `../docs/README.md`.

### 5.3. Hoàn thiện & Nghiệm thu Giai đoạn 4
- Kiểm tra nhất quán thuật ngữ với `docs/GLOSSARY.md` và không làm sai lệch bất biến nghiên cứu (`AGENTS.md`, `DEAD_ENDS.md`).
- Chạy `python D:\BT\Project_3\.agents\skills\project-context-analysis\scripts\check_context_md.py` (`0` broken links).
- Đồng bộ `.agents/memory/domains/project/CONTEXT.md` và `.agents/memory/WORKLOG.md`.
- Tách bạch 2 commit sạch:
  - **Commit 1 (sau Giai đoạn 3):** `refactor(project): organize Java packages into Hexagonal + Pipeline layout`
  - **Commit 2 (sau Giai đoạn 4):** `docs: restructure user and developer documentation with 2-journey navigation`
