# Mốc biên kép

Trên tệp ELF32 đã lược bỏ ký hiệu, gói `riscv.recovery.domain.pipeline.staking` (`CallStakeScanner`, `PabFoldScanner`, `DualStakingIndex`) phối hợp với adapter `GhidraDualStakingCollector` (`riscv.recovery.adapter.ghidra`) để khoanh ranh giới hàm và dữ liệu chỉ đọc trước khi giải hoặc kiểm duyệt bảng nhảy.

## 1. Giới hạn thân hàm mặc định

Khi một hàm chứa lệnh `BRANCHIND` chưa giải, bộ phân tích mặc định của Ghidra dừng mở rộng thân hàm ngay tại điểm nhảy đó. Kết quả là `func.getBody()` bị cắt cụt và bỏ lọt toàn bộ các nhánh `case` nằm phía sau. Ngược lại, nếu chỉ tin ranh giới hàm do `FunctionManager` suy luận, bảng nhảy dễ bị đọc tràn sang hàm kế tiếp (sinh cạnh điều khiển sai lệch xuyên biên hàm) hoặc bị băm nhỏ quá mức trên tệp đã lược bỏ ký hiệu.

`GhidraDualStakingCollector.collect()` chạy **một lần duy nhất** sau Pass C để dựng chỉ mục mốc biên kép (`DualStakingIndex`) hoàn toàn độc lập với `func.getBody()`.

## 2. Luồng thu thập mốc biên

```mermaid
flowchart LR
    Ghidra["Dữ liệu chương trình Ghidra\n(GhidraDualStakingCollector.collect)"]
    CallScan["Quét lệnh gọi trực tiếp RV32\n(CallStakeScanner)"]
    PabScan["Gập cặp địa chỉ .rodata\n(PabFoldScanner)"]
    Index["Chỉ mục mốc biên kép\n(DualStakingIndex)"]
    CtxFull["Ngữ cảnh biên hàm đầy đủ\n(buildContextForSite -> OracleContext)"]
    CtxCall["Ngữ cảnh biên theo lệnh gọi\n(buildCallStakedContextForSite -> OracleContext)"]

    Ghidra --> CallScan --> Index
    Ghidra --> PabScan --> Index
    Ghidra --> Index
    Index --> CtxFull
    Index --> CtxCall
```

## 3. Ba tập mốc biên

`DualStakingIndex` lưu ba mảng địa chỉ 32-bit không dấu, đã sắp xếp và khử trùng lặp, hỗ trợ truy vấn nhị phân $O(\log N)$:

1. **Tập mốc biên hàm tổng hợp (`fStakes`):**
   - Nguồn: biên `[start, end)` của các khối thực thi `.text`, mọi điểm vào hàm từ `FunctionManager`, và đích lệnh gọi trực tiếp từ `Instruction.getFlows()` hay `ReferenceManager`.
   - Cách dùng: `buildContextForSite(siteAddr)` tạo `OracleContext` với khoảng nửa mở `[prevFuncEntry, nextFuncEntry)` (`prevFuncEntry = max { f <= siteAddr }`, `nextFuncEntry = min { f > siteAddr }`). Dùng cho bộ giải Pass E và lượt kiểm duyệt chỉ đọc `--audit-clean-tables`.
2. **Tập mốc biên hàm chứng minh từ mã máy (`callFStakes`):**
   - Nguồn: chỉ gồm biên khối `.text` và kết quả của `CallStakeScanner.scanRawInstructions()`.
   - Cách quét của `CallStakeScanner`: giải mã trực tiếp mã máy 2-byte và 4-byte trong `.text` để thu các đích gọi hàm chắc chắn gồm `JAL rd != 0` (opcode `0x6F`), `C.JAL` (RV32C, `(hw & 0xE003) == 0x2001`), và cặp liền kề `AUIPC r` + `JALR ra, imm(r)` (trong đó thanh ghi đích `r` của `AUIPC` làm `rs1` cho `JALR`, còn lệnh `JALR` có thanh ghi đích `rd == 1`, tức `ra`).
   - Cách dùng: `buildCallStakedContextForSite(siteAddr)` dùng riêng cho bước kiểm duyệt Pass D (`--mode=full`). Vì không chứa các hàm giả do `FunctionManager` hay Pass C tự tách từ nhánh `switch` nội tuyến, tập này tránh bác bỏ nhầm bảng nhảy sạch trên tệp đã lược bỏ ký hiệu mà vẫn chặn được bảng nhảy đọc tràn sang hàm khác.
3. **Tập mốc biên dữ liệu chỉ đọc (`rStakes`):**
   - Nguồn: biên `[start, end)` của các khối chỉ đọc (`.rodata`), các địa chỉ gập từ `PabFoldScanner.scanRawInstructions()`, tham chiếu dữ liệu từ `ReferenceManager`, và ký hiệu trong `SymbolTable` nằm trong `.rodata`.
   - Cách quét của `PabFoldScanner`: theo dõi các cặp `auipc` hoặc `lui` kết hợp `addi`, `load`, `store` (kể cả lệnh nén RV32C như `C.LUI`, `C.ADDI`, `C.LW`, `C.SW`, `C.MV`) trong cửa sổ tối đa `MAX_PAIR_GAP_BYTES = 128` byte, xóa trạng thái khi gặp rào chắn nhảy không điều kiện hoặc lời gọi hàm làm ghi đè thanh ghi *caller-saved*.

## 4. Ngữ cảnh biên cục bộ

`OracleContext` (`riscv.recovery.domain.model`) đóng gói thông tin biên cục bộ cho từng điểm nhảy để truyền sang tầng kiểm duyệt và tầng giải:

- `siteAddr`: địa chỉ lệnh `BRANCHIND` đang xét.
- `prevFuncEntry` và `nextFuncEntry`: hai mốc hàm kẹp điểm nhảy thành khoảng nửa mở `[prevFuncEntry, nextFuncEntry)`.
- `rodataStakes`: danh sách mốc biên dữ liệu trong `.rodata` lấy từ `rStakes`.
- `validTextRanges`: danh sách các khoảng thực thi hợp lệ `TextRange(start, end)`.

---

Xem tiếp: [Kiểm duyệt bảng nhảy](audit.md) · [Quay lại Tài liệu phát triển](../README.md)
