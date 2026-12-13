# Kiểm duyệt bảng nhảy

Gói `riscv.recovery.domain.pipeline.audit` gồm hai lớp thuần Java `JumpTableDeferral` và `JumpTableAuditor`. Cụm này nhận ngữ cảnh biên `OracleContext` từ tầng mốc biên kép để quyết định giữ nguyên bảng nhảy mặc định của Ghidra hay bác bỏ để chuyển xuống bộ giải Pass E.

```mermaid
flowchart LR
    Targets["Tập đích bảng nhảy\n(jumpTableTargets)"]
    Decomp["Mã C dịch ngược\n(decompilerOutput)"]
    Ctx["Ngữ cảnh biên\n(OracleContext)"]
    Defer["Sàng lọc bảng sạch\n(JumpTableDeferral)"]
    Audit["Kiểm duyệt biên hàm\n(JumpTableAuditor)"]
    Keep["Giữ nguyên bảng sạch"]
    Reject["Bác bỏ [INFRA-REJECTED]"]
    PassE["Chuyển xuống Pass E\n(điểm nhảy tồn đọng)"]

    Targets --> Defer
    Decomp --> Defer
    Ctx --> Defer
    Defer -- "mode=infra-only, sạch" --> Keep
    Defer -- "mode=full, sạch" --> Audit
    Defer -- "Còn cảnh báo hoặc rỗng" --> PassE
    Audit -- "clean == true" --> Keep
    Audit -- "crossFunctionTargets khác rỗng" --> Reject --> PassE
```

## 1. Sàng lọc bảng sạch

`JumpTableDeferral` kiểm tra xem kết quả dịch ngược hiện tại của Ghidra tại một điểm nhảy đã sạch cảnh báo hay chưa:

- `hasJumpTableWarning(decompilerOutput)` quét 4 chuỗi cảnh báo đặc trưng của bộ dịch ngược Ghidra: `"Could not recover jumptable"`, `"Too many branches"`, `"UNRECOVERED_JUMPTABLE"`, và `"Treating indirect jump as call"`.
- `shouldDeferCleanSite(hasNonEmptyJumpTable, decompilerOutput)` chỉ trả `true` khi Ghidra có bảng nhảy khác rỗng và mã C dịch ngược (đã lọc theo từng điểm nhảy bởi `scopeDecompilerOutputForSite`) không chứa cảnh báo nào.

## 2. Kiểm duyệt biên hàm

`JumpTableAuditor.audit(targets, oracleContext)` khử trùng lặp, sắp xếp tập đích theo thứ tự không dấu rồi tách thành hai nhóm theo khoảng nửa mở `[prevFuncEntry, nextFuncEntry)` trong `OracleContext`:

- `inFunctionTargets`: các đích nằm gọn trong `[prevFuncEntry, nextFuncEntry)`.
- `crossFunctionTargets`: các đích lọt ra ngoài khoảng này.

Hàm trả về `JumpTableAuditResult(clean, inFunctionTargets, crossFunctionTargets)` (`riscv.recovery.domain.model`), trong đó `clean` chỉ mang giá trị `true` khi `crossFunctionTargets` rỗng.

## 3. Quyết định chấp nhận bảng

Ở Pass D, sau khi giải mã bổ sung và dịch ngược lại, bộ điều phối gọi `JumpTableDeferral.shouldAcceptInfraCleanSite(boolean auditFunctionBounds, Collection<Long> jumpTableTargets, String decompilerOutput, OracleContext oracleContext)`. Chữ ký dùng cờ `boolean auditFunctionBounds` để giữ gói `domain.pipeline.audit` hoàn toàn độc lập với `adapter.io.RecoveryOptions.Mode`.

`RV32IBPARecoveryPlugin` truyền `options.mode() == Mode.FULL` làm tham số `auditFunctionBounds`:

- Khi `auditFunctionBounds == false` (`--mode=infra-only`): giữ nguyên quyết định của `shouldDeferCleanSite`.
- Khi `auditFunctionBounds == true` (`--mode=full`): bảng nhảy bắt buộc vượt qua `JumpTableAuditor.audit(jumpTableTargets, oracleContext).clean()`. Nếu có bất kỳ đích nào lọt ra ngoài `[prevFuncEntry, nextFuncEntry)`, bảng nhảy bị bác bỏ (`[INFRA-REJECTED]`) và chuyển xuống bộ giải Pass E.

---

Xem tiếp: [Bộ giải kết hợp ba chặng](solver.md) · [Quay lại Tài liệu phát triển](../README.md)
