# Luồng điều phối 5 lượt & chuyển đổi đồ thị P-code

Tài liệu này mô tả luồng điều khiển cấp cao trong bộ điều phối chính (`project/src/riscv_recovery/RV32IBPARecoveryPlugin.java`, default package) và cách hai bộ chuyển đổi đồ thị (`riscv.recovery.adapter.ghidra.HighPcodeGraphBuilder` và `RawPcodeGraphBuilder`) chuẩn hóa đầu vào về hợp đồng dữ liệu dùng chung (`riscv.recovery.domain.model.UnifiedGraph`).

## 1. Điều phối 5 lượt trong `RV32IBPARecoveryPlugin.run()`

Kịch bản chạy ở dạng `GhidraScript` độc lập, phân tích cờ đầu vào qua `RecoveryOptions.parse(getScriptArgs())` (`riscv.recovery.adapter.io`) và kết thúc bằng xuất báo cáo qua `RecoveryReport`.

| Lượt | Mục tiêu kỹ thuật | Hàm / Mô-đun chính |
|---|---|---|
| **Pass A** | Ghi nhận tập lệnh hiện có, lọc điểm nhảy `BRANCHIND` (bỏ cặp nhảy trực tiếp `auipc` + `jalr zero` qua `isDirectAuipcJr`), dịch ngược để đánh dấu giữ nguyên các bảng sạch (`SKIPPED_BASELINE_CLEAN`). | `decompileFunctionView()`, `scopeDecompilerOutputForSite()`, `JumpTableDeferral.shouldDeferCleanSite()` |
| **Pass B** | Quét các khoảng byte chưa định nghĩa trong phân đoạn thực thi `.text`, lọc bỏ byte đệm và mã lệnh không hợp lệ rồi gọi `DisassembleCommand` để lộ ra các điểm nhảy mồ côi (`orphan_disassembled`). | `runCompensatoryDisassembly()`, `sweepUndefinedRange()`, `RiscvInstructionFilter.isValidCandidate()` (`domain.pipeline.disasm`) |
| **Pass C** | Dò ngược tìm đầu hàm cho điểm nhảy mồ côi (`walkBackwardToFunctionEntry`, `findIncomingFlowFunction`), ghép vào thân hàm liền kề hoặc tạo hàm mới; sau đó thu thập chỉ mục mốc biên kép **một lần duy nhất** cho toàn chương trình. | `frameOrphanSites()`, `GhidraDualStakingCollector.collect()` (`adapter.ghidra`) |
| **Kiểm duyệt chỉ đọc** *(tùy chọn)* | Khi bật `--audit-clean-tables`, kiểm duyệt các bảng sạch từ Pass A theo ranh giới `F_stakes` mà không chỉnh sửa `ProgramDB`. | `DualStakingIndex.buildContextForSite()`, `JumpTableAuditor.audit()` |
| **Pass D** | Xóa bộ đệm dịch ngược (`decomp.flushCache()`), dịch ngược lại các hàm có điểm nhảy tồn đọng. Ở `--mode=full`, mọi bảng mới sạch phải vượt qua kiểm duyệt biên hàm bằng `callFStakes`; nếu vi phạm sẽ bị bác bỏ và chuyển sang Pass E. | `JumpTableDeferral.shouldAcceptInfraCleanSite()`, `DualStakingIndex.buildCallStakedContextForSite()` |
| **Pass E** | Giải từng điểm nhảy tồn đọng (kể cả điểm nhảy mồ côi không thuộc hàm nào trong `residualNoFuncSites`), ghi đè bảng nhảy trong giao dịch `ProgramDB`, rồi dịch ngược lần 2 để xác nhận hết cảnh báo. | `evaluateAndRecoverSite()`, `applyJumpTableOverride()`, `verifyPass2Decompile()` |

> **Lưu ý về căn chỉnh lệnh (`requiredAlignment`):** Sau Pass A và Pass B, plugin cập nhật căn chỉnh yêu cầu qua `LocalGuardDetector.resolveInstructionAlignment(minAlignment, hasTwoByteInsn)` — trả về `2` nếu ngôn ngữ hỗ trợ hoặc có bất kỳ lệnh 2-byte RV32C nào, ngược lại là `4` cho RV32I thuần.

## 2. Quyết định đồ thị & dự phòng Raw P-code trong `evaluateAndRecoverSite()`

Tại mỗi điểm nhảy cần giải, `evaluateAndRecoverSite()` dựng ngữ cảnh biên hàm (`OracleContext`) và dò lệnh chặn cục bộ (`LocalGuardDetector.detectFromGhidra(site.instr, oracleCtx.prevFuncEntry())`), sau đó chọn nguồn đồ thị theo luồng sau:

```mermaid
flowchart TD
    Start["evaluateAndRecoverSite()\nNhận site, HighFunction, OracleContext, LocalGuard"]
    HasHigh{"Có HighFunction &\nPcodeOp BRANCHIND?"}
    BuildHigh["Dựng đồ thị High P-code SSA\n(HighPcodeGraphBuilder.build)"]
    EvalHigh["Chạy bộ giải\n(FiniteSetEvaluator.evaluate)"]
    HighOk{"Trạng thái\nFINITE_UNDER_MODEL?"}
    RetryCheck{"shouldRetryWithRawPcode(reason)\n(khác SET_LIMIT & UNSAFE_MEMORY_LOAD)?"}
    BuildRaw["Cắt lát ngược Raw P-code\n(RawPcodeGraphBuilder.build)"]
    Unwrap["Gỡ mặt nạ bit thấp JALR\n(unwrapJalrLsbMask)"]
    EvalRaw["Chạy bộ giải trên đồ thị Raw\n(FiniteSetEvaluator.evaluate)"]
    Apply["applyJumpTableOverride()\nGhi COMPUTED_JUMP & JumpTable"]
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

**Tại sao `shouldRetryWithRawPcode()` chặn thử lại với `SET_LIMIT` và `UNSAFE_MEMORY_LOAD`?**
Hai lý do này phản ánh giới hạn an toàn hoặc cấu trúc biểu thức đã được chứng minh ngay trên High P-code (vượt ngưỡng tập giá trị hoặc đọc vùng nhớ ghi được). Thử lại bằng Raw P-code trong hai trường hợp này vừa lãng phí thời gian vừa không được phép nới lỏng ràng buộc an toàn. Ngược lại, các lý do như `UNSUPPORTED_INPUT`, `CYCLE` hoặc thiếu nút do bộ dịch ngược bỏ qua/tối ưu quá tay có thể được phục hồi chính xác từ luồng lệnh Raw P-code.

**Tại sao cần `unwrapJalrLsbMask()` trên Raw P-code?**
Đặc tả SLEIGH của lệnh `jalr` trong RV32I luôn chèn phép toán `INT_AND` với mặt nạ `0xFFFFFFFE` (hoặc `INT_NEGATE(1)`) để xóa bit thấp nhất của địa chỉ đích. Hàm `unwrapJalrLsbMask()` bóc lớp nút `INT_AND` gốc này trước khi đưa vào `FiniteSetEvaluator` để hàm chiếu Chặng 3 nhìn thẳng vào biểu thức cộng độ lệch của bảng nhảy.

## 3. So sánh hai bộ dựng `UnifiedGraph`

Cả hai bộ dựng đều nằm trong `riscv.recovery.adapter.ghidra` và xuất ra cùng một cấu trúc `UnifiedGraph` (gồm `alignment`, `root`, danh sách `UnifiedGraph.Node`, `localGuard`, `oracleContext`), bị chặn kích thước tối đa `MAX_GRAPH_NODES = 500` (nếu vượt sẽ gắn nút đánh dấu `TRUNCATED`).

| Khía cạnh | `HighPcodeGraphBuilder` | `RawPcodeGraphBuilder` |
|---|---|---|
| **Đầu vào** | `Varnode` gốc từ `highOp.getInput(0)` (hoặc giao diện thuần Java `SsaVarnode` cho unit test). | Lệnh máy `Instruction` chứa `BRANCHIND` (hoặc `buildFromRaw()` thuần Java cho unit test). |
| **Cách duyệt** | Duyệt rộng (BFS) theo chuỗi định nghĩa `vn.getDef()`, chống chu trình và khử trùng lặp DAG bằng `IdentityHashMap`. | Lùi ngược trong khối cơ bản tối đa `MAX_BLOCK_INSNS = 256` lệnh, khớp thanh ghi/biến tạm `unique`, rồi truy ngược các khối tiền nhiệm CFG (`MAX_CFG_BLOCKS_FUNC = 128` nếu có hàm, `MAX_CFG_BLOCKS_ORPHAN = 16` nếu mồ côi). |
| **Xử lý lời gọi hàm & nhánh gộp** | Tận dụng trực tiếp nút `MULTIEQUAL` và quy tắc SSA đã có sẵn từ bộ dịch ngược Ghidra. | Xóa thanh ghi *caller-saved* qua lời gọi hàm (`isCalleeSavedName`), gấp biểu thức hằng thuần bằng `evalConstSubDag()`, và tự tổng hợp nút `MULTIEQUAL` khi nhiều đường CFG hội tụ với các hằng khác nhau. |

## 4. Ghi đè bảng nhảy và kiểm chứng lần 2

Khi `evaluateAndRecoverSite()` nhận `FINITE_UNDER_MODEL`, `applyJumpTableOverride()` thực hiện gói gọn 4 bước trong một giao dịch `ProgramDB` duy nhất:
1. Giải mã mọi địa chỉ đích chưa có lệnh nằm trong phân đoạn thực thi đã khởi tạo (`DisassembleCommand`).
2. Bảo đảm điểm nhảy thuộc về một `Function` hợp lệ (`ensureFunctionForSiteInTransaction`).
3. Xóa tham chiếu `COMPUTED_JUMP` cũ và ghi danh sách tham chiếu `COMPUTED_JUMP` (`SourceType.USER_DEFINED`) mới.
4. Gọi `JumpTable.writeOverride(targetFunc)` và `CreateFunctionCmd.fixupFunctionBody()`.

Sau khi hoàn tất mọi điểm nhảy trong cùng một hàm, `verifyPass2Decompile()` xóa bộ đệm dịch ngược và kiểm tra lại bằng `JumpTableDeferral.shouldDeferCleanSite()` để ghi nhận `ghidraCleanAfter`.

---

Xem tiếp: [Cơ chế mốc biên kép & kiểm duyệt bảng nhảy](staking-and-audit.md) · [Quay lại Bản đồ kiến trúc](../README.md)
