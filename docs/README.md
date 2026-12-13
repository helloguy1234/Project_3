# Tài liệu phát triển

Hướng dẫn biên dịch, kiểm thử và tra cứu cấu trúc mã nguồn trong `project/`. Phần triển khai Java tổ chức theo hai trục: phân tầng Hexagonal (Ports & Adapters) ở trục dọc và chuỗi 4 bộ lọc có điều phối (Orchestrated Pipes-and-Filters) ở trục ngang.

## 1. Biên dịch nhanh

Yêu cầu **JDK 21+** (tương thích Ghidra 12.1.4), **Python 3.11+**, và thư mục cài đặt Ghidra tại `.local/tools/ghidra_12.1.4_PUBLIC` (hoặc đặt biến môi trường `GHIDRA_INSTALL_DIR`).

```powershell
# 1. Biên dịch, chạy 62 ca kiểm thử JUnit 5 và đóng gói Ghidra Extension (.zip)
Set-Location project
.\gradlew.bat clean test buildExtension
Set-Location ..

# 2. Chạy 36 ca kiểm thử nguyên mẫu Python (không cần Ghidra)
python -m unittest discover -s project/tests -v

# 3. Kiểm tra liên kết tài liệu Markdown trong workspace
python .agents/skills/project-context-analysis/scripts/check_context_md.py
```

Quá trình đóng gói sinh tệp `project/dist/*.zip` gồm `lib/*.jar` (23 lớp biên dịch từ `project/src/main/java/riscv/recovery/`) và `ghidra_scripts/RV32IBPARecoveryPlugin.java` (0 tệp `.py`).

## 2. Kiến trúc hai chiều

### Góc nhìn kiến trúc phân tầng

Trục dọc tách tầng lõi `domain/` khỏi tầng kết nối `adapter/` theo mô hình Hexagonal. Toàn bộ gói `riscv.recovery.domain.*` có **0 dòng `import ghidra.*`** và **0 dòng `import riscv.recovery.adapter.*`**, nên mọi thuật toán lõi đều chạy và kiểm thử đơn vị được bằng Java thuần mà không cần khởi động Ghidra.

```mermaid
flowchart TD
    Entry["Bộ điều phối 5 lượt trong Ghidra\n(RV32IBPARecoveryPlugin.java, default package)"]
    AdGhidra["Bộ chuyển đổi API Ghidra\n(adapter.ghidra)"]
    AdMem["Bộ nhớ .rodata giả lập cho test\n(adapter.memory)"]
    AdIO["Bộ đọc cờ CLI & xuất JSON\n(adapter.io)"]
    Port["Cổng đọc vùng chỉ đọc .rodata\n(domain.port: RodataMemory)"]
    Pipeline["Lõi xử lý 4 bộ lọc thuần Java\n(domain.pipeline.*)"]
    Model["Hợp đồng dữ liệu dùng chung\n(domain.model)"]

    Entry --> AdGhidra
    Entry --> AdIO
    Entry --> Pipeline
    Entry -. "cài đặt GhidraRodataMemory" .-> Port
    AdGhidra --> Pipeline
    AdGhidra --> Model
    AdMem -. "cài đặt" .-> Port
    Pipeline --> Port
    Pipeline --> Model
```

### Luồng xử lý theo bộ lọc

Trục ngang tổ chức lõi phân tích thành 4 bộ lọc kế tiếp, chạy dưới sự điều phối 5 lượt (Pass A → E) của `RV32IBPARecoveryPlugin.java`.

```mermaid
flowchart LR
    F1["Filter 1: Lọc lệnh máy\n(domain.pipeline.disasm)\nPass B"]
    F2["Filter 2: Dựng mốc biên kép\n(domain.pipeline.staking)\nPass C"]
    F3["Filter 3: Sàng lọc & kiểm duyệt\n(domain.pipeline.audit)\nPass A, D"]
    F4["Filter 4: Bộ giải kết hợp 3 chặng\n(domain.pipeline.solver)\nPass E"]

    F1 --> F2 --> F3 --> F4
```

## 3. Cấu trúc gói mã nguồn

Tra bảng sau để định vị nhanh gói hoặc tệp cần đọc trong `project/src/`:

| Gói / Tệp (`project/src/...`) | Vai trò & phạm vi xử lý | Không nằm ở đây (loại trừ nhanh) |
|---|---|---|
| `src/riscv_recovery/RV32IBPARecoveryPlugin.java` | Điểm vào `GhidraScript` (default package), điều phối Pass A → E, quản lý giao dịch `ProgramDB` và nội lớp `GhidraRodataMemory`. | Không chứa thuật toán suy luận tập giá trị hay quét mốc biên thuần Java. |
| `riscv.recovery.domain.model` (7 tệp) | Các kiểu dữ liệu bất biến truyền giữa các chặng: `UnifiedGraph`, `OracleContext`, `LocalGuard`, `EvaluationResult`, `EvaluationStatus`, `RefuseException`, `JumpTableAuditResult`. | Không chứa logic quét lệnh, đọc Ghidra hay thuật toán giải. |
| `riscv.recovery.domain.port` (1 tệp) | Giao diện cổng đọc vùng chỉ đọc `RodataMemory` (`readEntry`, `isRodataAddr`, `readWord`, `empty`). | Không chứa hiện thực đọc `Program.getMemory()` hay parser ELF. |
| `riscv.recovery.domain.pipeline.disasm` (1 tệp) | Bộ lọc tiền giải mã `RiscvInstructionFilter` chặn byte đệm `0x0000`/`0xFFFF` và mã hóa >32 bit trước khi gọi `DisassembleCommand`. | Không gọi trực tiếp Ghidra disassembly; không dựng khung hàm. |
| `riscv.recovery.domain.pipeline.staking` (3 tệp) | Quét lệnh gọi trực tiếp (`CallStakeScanner`), gập địa chỉ `.rodata` (`PabFoldScanner`), và lập chỉ mục mốc biên kép (`DualStakingIndex`). | Không xử lý P-code fallback, không kiểm duyệt bảng nhảy và không gọi Ghidra API. |
| `riscv.recovery.domain.pipeline.audit` (2 tệp) | Quyết định giữ bảng sạch mặc định (`JumpTableDeferral`) và kiểm duyệt đích nhảy vượt biên hàm (`JumpTableAuditor`). | Không sửa `ProgramDB`; không trực tiếp thu thập mốc biên. |
| `riscv.recovery.domain.pipeline.solver` (2 tệp) | Trích xuất gốc con trỏ bảng (`TablePointerExtractor`) và bộ đánh giá tập hữu hạn + quét bảng ba chặng (`FiniteSetEvaluator`). | Không dựng đồ thị P-code; không giải mã lệnh máy RV32. |
| `riscv.recovery.adapter.ghidra` (4 tệp) | Nhóm duy nhất `import ghidra.*`: thu thập mốc biên (`GhidraDualStakingCollector`), dựng đồ thị High/Raw P-code (`HighPcodeGraphBuilder`, `RawPcodeGraphBuilder`), dò lệnh chặn cục bộ (`LocalGuardDetector`). | Không chạy thuật toán tập hữu hạn hay ghi đè `JumpTable`. |
| `riscv.recovery.adapter.memory` (1 tệp) | Bộ nhớ `.rodata` trong RAM (`InMemoryRodata`) phục vụ kiểm thử đơn vị và phân tích tệp ELF32 không cần Ghidra. | Không dùng khi chạy thực trong Ghidra (`GhidraRodataMemory` đảm nhiệm). |
| `riscv.recovery.adapter.io` (2 tệp) | Phân tích cờ dòng lệnh (`RecoveryOptions`) và tuần tự hóa báo cáo JSON không phụ thuộc thư viện ngoài (`RecoveryReport`). | Không chứa logic phân tích nhị phân. |

## 4. Tài liệu chuyên sâu

### Chuyên đề theo thành phần

Năm tài liệu trong `docs/architecture/` tương ứng với từng nhóm thành phần trong mã nguồn:

1. [Bộ điều phối năm lượt](architecture/orchestrator.md): Quy trình Pass A đến Pass E trong `RV32IBPARecoveryPlugin.java`, quyết định chuyển dự phòng sang Raw P-code, `unwrapJalrLsbMask()` và ghi đè `ProgramDB`.
2. [Bộ dựng đồ thị P-code](architecture/pcode-builders.md): Các adapter trong `adapter.ghidra` (`HighPcodeGraphBuilder`, `RawPcodeGraphBuilder`, `LocalGuardDetector`) chuẩn hóa đầu vào thành `UnifiedGraph` và `LocalGuard`.
3. [Mốc biên kép](architecture/staking.md): Thu thập và lập chỉ mục mốc biên `.text`/`.rodata` qua `CallStakeScanner`, `PabFoldScanner`, `DualStakingIndex`, `GhidraDualStakingCollector` và `OracleContext`.
4. [Kiểm duyệt bảng nhảy](architecture/audit.md): Sàng lọc bảng sạch với `JumpTableDeferral` và kiểm duyệt cạnh vượt biên hàm qua `JumpTableAuditor`.
5. [Bộ giải kết hợp ba chặng](architecture/solver.md): Chiến lược tính chính xác trước rồi quét khối `.rodata` trong `FiniteSetEvaluator`, `TablePointerExtractor`, cổng `RodataMemory` và `RefuseException`.

### Tài liệu tham chiếu

- [Từ điển thuật ngữ (GLOSSARY.md)](GLOSSARY.md): Chuẩn hóa tên khái niệm giữa mã nguồn và báo cáo học thuật.
- [ADR 0001: Khóa phạm vi vào bảng nhảy tĩnh trong `.rodata`](architecture-decisions/0001-scope-class-0-1-jump-tables.md)
- [ADR 0002: Chiến lược Exact-First Block-Fallback và hàm chiếu một biến](architecture-decisions/0002-exact-first-rodata-block-fallback.md)
- [ADR 0003: Khoanh biên bằng mốc biên kép và định vị Java Extension](architecture-decisions/0003-dual-staking-and-table-boundary-oracle.md)

---

Xem thêm: [Trang chủ](../README.md) · [Hướng dẫn sử dụng](user-guide.md)
