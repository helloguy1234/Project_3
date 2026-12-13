# Bộ dựng đồ thị P-code

Gói `riscv.recovery.adapter.ghidra` chuyển dữ liệu từ API nội bộ của Ghidra thành cấu trúc thuần Java cho tầng lõi. Hai bộ dựng `HighPcodeGraphBuilder` và `RawPcodeGraphBuilder` chuẩn hóa đầu vào về cùng kiểu `UnifiedGraph`, còn `LocalGuardDetector` dò lệnh chặn biên cục bộ tạo `LocalGuard`.

## 1. Cấu trúc đồ thị chuẩn hóa

Mọi điểm nhảy đưa vào `FiniteSetEvaluator` đều đi qua cùng một kiểu dữ liệu `riscv.recovery.domain.model.UnifiedGraph` gồm `alignment`, `root`, danh sách `UnifiedGraph.Node`, `localGuard` và `oracleContext`. Kích thước đồ thị bị chặn ở `MAX_GRAPH_NODES = 500`; nếu vượt quá giới hạn này, bộ dựng gắn nút đánh dấu `TRUNCATED` để tầng lõi từ chối an toàn.

```mermaid
flowchart LR
    HighFn["HighFunction và Varnode\n(Ghidra Decompiler)"]
    RawInsn["Instruction và CFG\n(Ghidra Listing)"]
    HighBuild["HighPcodeGraphBuilder\n(adapter.ghidra)"]
    RawBuild["RawPcodeGraphBuilder\n(adapter.ghidra)"]
    GuardDet["LocalGuardDetector\n(adapter.ghidra)"]
    Graph["UnifiedGraph\n(domain.model)"]
    Guard["LocalGuard\n(domain.model)"]

    HighFn --> HighBuild --> Graph
    RawInsn --> RawBuild --> Graph
    RawInsn --> GuardDet --> Guard --> Graph
```

## 2. So sánh hai bộ dựng

Hai bộ dựng khác nhau ở nguồn dữ liệu và cách truy vết, nhưng chia sẻ chung định dạng đầu ra để bộ giải không phụ thuộc vào nguồn P-code:

| Khía cạnh | `HighPcodeGraphBuilder` | `RawPcodeGraphBuilder` |
|---|---|---|
| **Đầu vào** | `Varnode` gốc từ `highOp.getInput(0)` (hoặc giao diện thuần Java `SsaVarnode` cho unit test). | Lệnh máy `Instruction` chứa `BRANCHIND` (hoặc `buildFromRaw()` thuần Java cho unit test). |
| **Cách duyệt** | Duyệt rộng (BFS) theo chuỗi định nghĩa `vn.getDef()`, chống chu trình và khử trùng lặp DAG bằng `IdentityHashMap`. | Lùi ngược trong khối cơ bản tối đa `MAX_BLOCK_INSNS = 256` lệnh, khớp thanh ghi hoặc biến tạm `unique`, rồi truy ngược các khối tiền nhiệm CFG (`MAX_CFG_BLOCKS_FUNC = 128` nếu có hàm, `MAX_CFG_BLOCKS_ORPHAN = 16` nếu mồ côi). |
| **Xử lý lời gọi hàm và nhánh gộp** | Tận dụng trực tiếp nút `MULTIEQUAL` và quy tắc SSA đã có sẵn từ bộ dịch ngược Ghidra. | Xóa thanh ghi *caller-saved* qua lời gọi hàm (`isCalleeSavedName`), gấp biểu thức hằng thuần bằng `evalConstSubDag()`, và tự tổng hợp nút `MULTIEQUAL` khi nhiều đường CFG hội tụ với các hằng khác nhau. |

## 3. Dò lệnh chặn cục bộ

Trước khi gọi bộ giải, `LocalGuardDetector.detectFromGhidra(site.instr, oracleCtx.prevFuncEntry())` quét ngược tối đa `MAX_SCAN_BYTES = 256` byte (không quá `MAX_SCAN_INSNS = 128` lệnh và không vượt qua `prevFuncEntry`) để tìm cặp lệnh so sánh chặn trên không dấu `bltu` hoặc `bgeu` của RV32.

Cận trên phát hiện được giới hạn ở `MAX_BOUND = 65536` và đóng gói vào `LocalGuard` (`riscv.recovery.domain.model`). Lớp này cung cấp thêm cấu trúc thuần Java `InsnView` phục vụ kiểm thử đơn vị không cần Ghidra, cùng hàm `resolveInstructionAlignment(minLanguageAlignment, hasTwoByteInstruction)` trả về `2` cho RV32C và `4` cho RV32I thuần.

---

Xem tiếp: [Mốc biên kép](staking.md) · [Quay lại Tài liệu phát triển](../README.md)
