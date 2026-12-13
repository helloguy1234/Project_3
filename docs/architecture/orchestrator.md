# Bộ điều phối năm lượt

Bộ điều phối chính nằm tại `project/src/riscv_recovery/RV32IBPARecoveryPlugin.java` (default package). Tệp này chạy ở dạng `GhidraScript` độc lập, kết nối tầng `adapter/` với chuỗi bốn bộ lọc thuần Java trong `domain/pipeline/`.

## 1. Quy trình năm lượt

Kịch bản `RV32IBPARecoveryPlugin.run()` đọc cờ đầu vào qua `RecoveryOptions.parse(getScriptArgs())` (`riscv.recovery.adapter.io`), điều phối năm lượt phân tích kế tiếp từ Pass A đến Pass E rồi xuất báo cáo bằng `RecoveryReport`.

| Lượt | Mục tiêu kỹ thuật | Hàm và mô-đun chính |
|---|---|---|
| **Pass A** | Ghi nhận tập lệnh hiện có, lọc điểm nhảy `BRANCHIND` (bỏ cặp nhảy trực tiếp `auipc` + `jalr zero` qua `isDirectAuipcJr`), dịch ngược để đánh dấu giữ nguyên các bảng sạch (`SKIPPED_BASELINE_CLEAN`). | `decompileFunctionView()`, `scopeDecompilerOutputForSite()`, `JumpTableDeferral.shouldDeferCleanSite()` |
| **Pass B** | Quét các khoảng byte chưa định nghĩa trong phân đoạn thực thi `.text`, lọc bỏ byte đệm và mã lệnh không hợp lệ rồi gọi `DisassembleCommand` để lộ ra các điểm nhảy mồ côi (`orphan_disassembled`). | `runCompensatoryDisassembly()`, `sweepUndefinedRange()`, `RiscvInstructionFilter.isValidCandidate()` (`domain.pipeline.disasm`) |
| **Pass C** | Dò ngược tìm đầu hàm cho điểm nhảy mồ côi (`walkBackwardToFunctionEntry`, `findIncomingFlowFunction`), ghép vào thân hàm liền kề hoặc tạo hàm mới; sau đó thu thập chỉ mục mốc biên kép **một lần duy nhất** cho toàn chương trình. | `frameOrphanSites()`, `GhidraDualStakingCollector.collect()` (`adapter.ghidra`) |
| **Kiểm duyệt chỉ đọc** *(tùy chọn)* | Khi bật `--audit-clean-tables`, kiểm duyệt các bảng sạch từ Pass A theo ranh giới `F_stakes` mà không chỉnh sửa `ProgramDB`. | `DualStakingIndex.buildContextForSite()`, `JumpTableAuditor.audit()` |
| **Pass D** | Xóa bộ đệm dịch ngược (`decomp.flushCache()`), dịch ngược lại các hàm có điểm nhảy tồn đọng. Ở `--mode=full`, mọi bảng mới sạch phải vượt qua kiểm duyệt biên hàm bằng `callFStakes`; nếu vi phạm sẽ bị bác bỏ và chuyển sang Pass E. | `JumpTableDeferral.shouldAcceptInfraCleanSite()`, `DualStakingIndex.buildCallStakedContextForSite()` |
| **Pass E** | Giải từng điểm nhảy tồn đọng (kể cả điểm nhảy mồ côi không thuộc hàm nào trong `residualNoFuncSites`), ghi đè bảng nhảy trong giao dịch `ProgramDB`, rồi dịch ngược lần 2 để xác nhận hết cảnh báo. | `evaluateAndRecoverSite()`, `applyJumpTableOverride()`, `verifyPass2Decompile()` |

Sau Pass A và Pass B, plugin cập nhật căn chỉnh lệnh yêu cầu (`requiredAlignment`) qua `LocalGuardDetector.resolveInstructionAlignment(minAlignment, hasTwoByteInsn)`. Hàm trả về `2` khi ngôn ngữ hỗ trợ hoặc nhị phân có lệnh 2-byte RV32C, còn RV32I thuần trả về `4`.

## 2. Cơ chế chuyển dự phòng

Tại mỗi điểm nhảy cần giải ở Pass E, `evaluateAndRecoverSite()` dựng ngữ cảnh biên hàm (`OracleContext`), gọi `LocalGuardDetector.detectFromGhidra(site.instr, oracleCtx.prevFuncEntry())` để dò lệnh chặn cục bộ, rồi chọn dùng High P-code SSA hay chuyển dự phòng sang Raw P-code:

```mermaid
flowchart TD
    Start["evaluateAndRecoverSite()\nNhận site, HighFunction, OracleContext, LocalGuard"]
    HasHigh{"Có HighFunction và\nPcodeOp BRANCHIND?"}
    BuildHigh["Dựng đồ thị High P-code SSA\n(HighPcodeGraphBuilder.build)"]
    EvalHigh["Chạy bộ giải\n(FiniteSetEvaluator.evaluate)"]
    HighOk{"Trạng thái\nFINITE_UNDER_MODEL?"}
    RetryCheck{"shouldRetryWithRawPcode(reason)\n(khác SET_LIMIT và UNSAFE_MEMORY_LOAD)?"}
    BuildRaw["Cắt lát ngược Raw P-code\n(RawPcodeGraphBuilder.build)"]
    Unwrap["Gỡ mặt nạ bit thấp JALR\n(unwrapJalrLsbMask)"]
    EvalRaw["Chạy bộ giải trên đồ thị Raw\n(FiniteSetEvaluator.evaluate)"]
    Apply["applyJumpTableOverride()\nGhi COMPUTED_JUMP và JumpTable"]
    Refuse["Ghi nhận REFUSED_BY_SOLVER\nhoặc NO_FUNCTION / NO_HIGH_PCODE"]

    Start --> HasHigh
    HasHigh -- "Có" --> BuildHigh --> EvalHigh --> HighOk
    HighOk -- "Đúng" --> Apply
    HighOk -- "Không" --> RetryCheck
    RetryCheck -- "Không" --> Refuse
    RetryCheck -- "Có" --> BuildRaw
    HasHigh -- "Không" --> BuildRaw
    BuildRaw -- "Tạo được đồ thị" --> Unwrap --> EvalRaw
    BuildRaw -- "Optional.empty()" --> Refuse
    EvalRaw -- "FINITE_UNDER_MODEL" --> Apply
    EvalRaw -- "REFUSED" --> Refuse
```

Hàm `shouldRetryWithRawPcode()` chặn thử lại khi gặp `SET_LIMIT` hoặc `UNSAFE_MEMORY_LOAD` vì hai lý do này đã chứng minh giới hạn an toàn ngay trên High P-code (vượt ngưỡng tập giá trị hoặc đọc vùng nhớ ghi được). Thử lại bằng Raw P-code trong hai trường hợp này vừa tốn thời gian vừa không được phép nới lỏng ràng buộc an toàn. Ngược lại, các lý do như `UNSUPPORTED_INPUT`, `CYCLE`, hay thiếu nút do bộ dịch ngược tối ưu quá tay có thể được phục hồi chính xác từ luồng lệnh Raw P-code.

Trên nhánh Raw P-code, đặc tả SLEIGH của lệnh `jalr` trong RV32I luôn chèn phép toán `INT_AND` với mặt nạ `0xFFFFFFFE` (hoặc `INT_NEGATE(1)`) để xóa bit thấp nhất của địa chỉ đích. Hàm `unwrapJalrLsbMask()` bóc lớp nút `INT_AND` gốc này trước khi đưa vào `FiniteSetEvaluator`, giúp hàm chiếu Chặng 3 nhìn thẳng vào biểu thức cộng độ lệch của bảng nhảy.

## 3. Ghi đè bảng nhảy

Khi `evaluateAndRecoverSite()` nhận `FINITE_UNDER_MODEL`, `applyJumpTableOverride()` gói gọn 4 bước trong một giao dịch `ProgramDB` duy nhất:

1. Giải mã mọi địa chỉ đích chưa có lệnh nằm trong phân đoạn thực thi đã khởi tạo (`DisassembleCommand`).
2. Bảo đảm điểm nhảy thuộc về một `Function` hợp lệ (`ensureFunctionForSiteInTransaction`).
3. Xóa tham chiếu `COMPUTED_JUMP` cũ và ghi danh sách tham chiếu `COMPUTED_JUMP` (`SourceType.USER_DEFINED`) mới.
4. Gọi `JumpTable.writeOverride(targetFunc)` và `CreateFunctionCmd.fixupFunctionBody()`.

Sau khi xử lý xong mọi điểm nhảy trong cùng một hàm, `verifyPass2Decompile()` xóa bộ đệm dịch ngược và kiểm tra lại bằng `JumpTableDeferral.shouldDeferCleanSite()` để ghi nhận `ghidraCleanAfter`.

---

Xem tiếp: [Bộ dựng đồ thị P-code](pcode-builders.md) · [Quay lại Tài liệu phát triển](../README.md)
