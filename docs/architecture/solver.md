# Bộ giải kết hợp ba chặng

Lõi suy luận giá trị nằm trong `riscv.recovery.domain.pipeline.solver` (`FiniteSetEvaluator`, `TablePointerExtractor`), đọc vùng chỉ đọc qua cổng `riscv.recovery.domain.port.RodataMemory` (cài đặt bởi `GhidraRodataMemory` và `InMemoryRodata`) và báo vi phạm ràng buộc bằng `riscv.recovery.domain.model.RefuseException`.

## 1. Chiến lược tính chính xác trước

`FiniteSetEvaluator.evaluate(UnifiedGraph, RodataMemory)` luôn chạy đánh giá tập hữu hạn chính xác trước, chỉ chuyển sang quét bảng `.rodata` ở Chặng 3 khi lệnh `LOAD` gặp chỉ số động nhưng có đủ thông tin khoanh biên:

```mermaid
flowchart TD
    In["Đầu vào: UnifiedGraph và RodataMemory"]
    Exact["Bước 1: Đánh giá tập hữu hạn chính xác\n(Session.visit: kPhi=8, budget=200, maxDepth=100)"]
    ExactOk{"Thu được tập đích\nhợp lệ?"}
    CanFallback{"Lý do thuộc FALLBACK_REASONS\nvà canActivateTableFallback()?"}
    Stage3["Bước 2: Truy vết hàm chiếu Chặng 3\n(evalStage3 -> Stage3Projection)"]
    Extract["Bước 3: Trích xuất con trỏ bảng .rodata\n(TablePointerExtractor.extract)"]
    Scan["Bước 4: Quét bảng theo Bộ dò biên 3 tầng\n(scanTable và classifyTableTarget)"]
    Align{"Mọi đích thỏa mãn\ncăn chỉnh RV32?"}
    Ok["Trả FINITE_UNDER_MODEL\n(tập đích đã sắp xếp)"]
    Refuse["Bắt RefuseException\nTrả REFUSED và mã lý do"]

    In --> Exact --> ExactOk
    ExactOk -- "Có" --> Align
    ExactOk -- "RefuseException" --> CanFallback
    CanFallback -- "Không" --> Refuse
    CanFallback -- "Có" --> Stage3 --> Extract --> Scan --> Align
    Align -- "Đúng" --> Ok
    Align -- "Sai (RV32_ALIGNMENT)" --> Refuse
```

### Đánh giá tập hữu hạn

Bước đầu chạy qua `Session.visit` với các tham số mặc định `DEFAULT_K_PHI = 8`, `DEFAULT_K_TABLE = 256`, `DEFAULT_BUDGET = 200`, `DEFAULT_MAX_DEPTH = 100`. Bộ giải hỗ trợ 20 phép toán P-code (`SUPPORTED_OPS`): `COPY`, `CAST`, `MULTIEQUAL`, `INT_ADD`, `INT_SUB`, `INT_MULT`, `INT_AND`, `INT_OR`, `INT_XOR`, `INT_LEFT`, `INT_RIGHT`, `INT_SRIGHT`, `INT_ZEXT`, `INT_SEXT`, `INT_NOTEQUAL`, `INT_EQUAL`, `PTRADD`, `PTRSUB`, `SUBPIECE`, `LOAD`.

Các ca rẽ nhánh lồng nhau có tập giá trị nhỏ (như `T3_nested`) hoặc bảng đọc theo chỉ số hữu hạn được giải xong ngay ở bước này, giữ nguyên trần $K_\phi = 8$ để tránh phình rộng tập hợp trên `MULTIEQUAL`.

### Điều kiện kích hoạt Chặng 3

Nhánh dự phòng `evalStage3` chỉ chạy khi bước chính xác ném một lý do thuộc `FALLBACK_REASONS` (`UNSUPPORTED_INPUT`, `UNSUPPORTED_CALL`, `UNSUPPORTED_INDIRECT`, `CYCLE`, `SET_LIMIT`, `BUDGET`) **và** `canActivateTableFallback()` xác nhận đồ thị có `localGuard` hoặc `oracleContext` hợp lệ (có `validTextRanges` hoặc biên hàm `[prevFuncEntry, nextFuncEntry)`).

## 2. Phân tích truy cập bảng

Chặng 3 tách riêng phép biến đổi phần tử bảng và biểu thức tính địa chỉ đọc:

1. **Dựng hàm chiếu (`evalStage3`):** Đi từ nút gốc `graph.root` xuống nút `LOAD`, tách nhánh hằng (tính chính xác trong giới hạn `kPhi`) khỏi nhánh động duy nhất để ghép thành chuỗi biến đổi một biến `Stage3Projection` (ví dụ `target = anchor + signExtend(entry) << shift`). Nếu một phép toán nhị phân hay tam phân có từ hai nhánh con động trở lên, bộ giải từ chối ngay bằng `STAGE3_MULTI_DYNAMIC`.
2. **Trích xuất thông tin con trỏ (`TablePointerExtractor.extract`):** Tại nút `LOAD`, làm phẳng biểu thức địa chỉ con trỏ qua `INT_ADD`, `PTRSUB`, `INT_SUB`, `PTRADD` và `MULTIEQUAL` (tối đa `kPhi` nhánh) thành danh sách `TablePointerInfo(pabBase, effectiveBase, dispOffset, stride)`:
   - Mọi nhánh đều bắt buộc có hằng gốc nằm trong `.rodata` (`memory.isRodataAddr`); nếu không sẽ ném `UNSAFE_MEMORY_LOAD`.
   - Tự phát hiện bước nhảy phần tử `stride` (`1`, `2`, hoặc `4` byte) từ `INT_LEFT`, `INT_MULT`, `PTRADD` hoặc mặc định bằng `loadSize`.
   - Với bảng không có lệnh chặn cục bộ nhưng có độ lệch tĩnh âm (`dispOffset < 0`), `resolveStartAddr()` thăm dò phần tử tại `effectiveBase`; nếu không chiếu ra đích hợp lệ thì lùi điểm bắt đầu quét về `pabBase`.

## 3. Bộ dò biên ba tầng

Khi `scanTable()` quét từng ô `entryAddr = startAddr + i * stride` trên `.rodata`, ba tầng chặn được áp dụng đồng thời:

1. **Tầng 1 (lệnh chặn cục bộ `LocalGuard`):** Nếu có `localGuard`, giới hạn số phần tử tối đa ở `min(localGuard.upperBound(), kTable)` (có xét tích với lực lượng `anchorCard`). Bảng có guard yêu cầu tối thiểu `1` đích; bảng không có guard yêu cầu tối thiểu `2` đích (ngược lại ném `EMPTY_OR_DEGENERATE_TABLE`).
2. **Tầng 2 (mốc biên `.rodata` `findNextRodataStop` và chuỗi 0):** Dừng quét ngay khi `entryAddr + loadSize` vượt quá mốc `R_stake` kế tiếp. Với bảng không có guard, vòng quét còn dừng khi gặp 2 phần tử `0` liên tiếp (`zeroStreak >= 2`) hoặc phần tử `0` chiếu về chính `siteAddr`.
3. **Tầng 3 (phân loại đích nhảy `classifyTableTarget`):**
   - `ACCEPT`: thỏa căn chỉnh RV32, nằm trong `validTextRanges` và nằm gọn trong `[prevFuncEntry, nextFuncEntry)`.
   - `SKIP`: khi `target == nextFuncEntry`, nhận diện ô trống không tới được (**Unreachable Hole**) trỏ về nhãn rỗng cuối hàm để bỏ qua thay vì dừng quét sớm.
   - `STOP` (bảng không có guard) hoặc ném `INVALID_TABLE_TARGET` / `CROSS_FUNCTION_TARGET` (bảng có guard) khi vi phạm căn chỉnh, rơi ngoài `.text` hoặc vượt biên hàm.

## 4. Ràng buộc bộ nhớ an toàn

Giao diện `RodataMemory` (`riscv.recovery.domain.port`) khóa chặt mô hình bộ nhớ khối ở tầng lõi:

- Chỉ chấp nhận kích thước đọc `1`, `2`, hoặc `4` byte (`UNSUPPORTED_LOAD_SIZE`).
- Kiểm tra căn chỉnh địa chỉ đọc theo kích thước phần tử (`RV32_ALIGNMENT`).
- Cấm tuyệt đối mọi thao tác đọc ngoài vùng chỉ đọc bất biến (`UNSAFE_MEMORY_LOAD`).
- Cung cấp `RodataMemory.empty()` trả về góc nhìn chỉ đọc rỗng, giữ nguyên kiểm tra kích thước/căn chỉnh và từ chối mọi phép đọc bằng `UNSAFE_MEMORY_LOAD`. `FiniteSetEvaluator.evaluate()` dùng phương thức này khi `memory == null` để giữ `domain.pipeline.solver` độc lập hoàn toàn với `adapter.memory.InMemoryRodata`.

Hai adapter cài đặt cổng này theo hai môi trường:

- **`GhidraRodataMemory`** (nội lớp trong `RV32IBPARecoveryPlugin.java`): kiểm tra trực tiếp `MemoryBlock` của Ghidra (`block.isRead() && !block.isWrite() && block.isInitialized()`) và đọc số nguyên little-endian từ `Program.getMemory()`.
- **`InMemoryRodata`** (`riscv.recovery.adapter.memory`): phục vụ unit test Java thuần và cung cấp `fromElfBytes(byte[])` tự phân tích tiêu đề ELF32 little-endian, tách biệt các đoạn hoặc phân đoạn có cờ ghi (`PF_W` / `SHF_WRITE`) để chặn mọi phép đọc vùng RAM khả biến.

Mọi vi phạm ranh giới an toàn hoặc vượt ngưỡng tính toán đều ném `RefuseException(reason)` (lớp con của `RuntimeException`). `FiniteSetEvaluator.evaluate()` bắt ngoại lệ này tại biên ngoài cùng để chuyển thành `EvaluationResult(EvaluationStatus.REFUSED, List.of(), reason, totalVisits)`, không bao giờ trả về tập rỗng mập mờ như một kết quả thành công.

---

Quay lại: [Tài liệu phát triển](../README.md) · [Hướng dẫn sử dụng](../user-guide.md)
