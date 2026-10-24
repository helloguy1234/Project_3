# Kiểm chứng Ghidra — kết luận cuối ngày 17/10/2026

## Phiên bản và tính tái lập

- Source snapshot được báo cáo cũ chỉ định: `918d44ebc2962a53d23eeee52b8f44c7816e7815`. GitHub API chính thức xác nhận commit 08/10/2026, merge `origin/Ghidra_12.2`; metadata lưu `analysis/ghidra/source/commit.json`. Đây là source audit, **chưa build/chạy binary đúng commit 12.2-DEV này**.
- Binary cài sẵn: Ghidra **12.0.4**, revision `e40ed13014025f82488b1f8f7bca566894ac376b`; log ở `analysis/ghidra/headless-rv32.log`, dumps/target graphs ở `analysis/ghidra/bench/`.
- Binary xác minh bổ sung: Ghidra **12.1.4**, revision `8b6bbb857accdfa20dc5b2f5dea471178c2e9fbc`, tải release official `Ghidra_12.1.4_build`. Archive `ghidra_12.1.4_PUBLIC_20260921.zip`, 569649598 bytes, SHA256 `ddac49f903da9d5bac833e5cc79395098b9c33cfd3279be5f31bd00387d2d4db` khớp digest chính thức. Metadata API lưu `analysis/ghidra/release-12.1.4.json`.
- 12.1.4 cài trong `analysis/tools/`, không thay bản cài của người dùng. Replay script: `analysis/ghidra/Run-Baseline.ps1`; arguments, application.properties, logs và kết quả riêng ở `analysis/ghidra/baseline-12.1.4/`.
- Language/compiler thực dùng: `RISCV:LE:32:default:gcc`. Lần đầu launcher chỉ định nhầm cspec `default`, bị từ chối trước import; đã sửa thành `gcc` theo `riscv.ldefs`, rồi chạy toàn bộ suite thành công. Các kết quả báo cáo là lượt thành công có đủ sáu dump, không dùng lượt cấu hình lỗi.

## Kết quả

`analysis/scripts/summarize_baselines.py` đo COMPUTED_JUMP references từ đúng site, lưu `baseline_results.json`. **Hai phiên bản có cùng tập reference ở cả sáu fixture**:

| Ca | Site | Ground truth | 12.0.4 | 12.1.4 |
|---|---|---|---|---|
| T0 bảng tuyệt đối có guard | 0x10020 | 0x10060,0x10080,0x100a0 | Đủ 3 | Đủ 3 |
| T1 hai nhánh | 0x10018 | 0x10060,0x10080 | Đủ 2 | Đủ 2 |
| T2 ba nhánh | 0x10028 | 0x10060,0x10080,0x100a0 | Đủ 3 | Đủ 3 |
| T3 hợp lồng + cộng | 0x1002c | 0x10060,0x10080,0x100a0 | Thiếu 0x10060 | Thiếu 0x10060 |
| T4 ba nhánh + cộng base | 0x10030 | 0x10060,0x10080,0x100a0 | Đủ 3 | Đủ 3 |
| T7 input chưa biết | 0x10004 | UNKNOWN, không phải rỗng | Không refs | Không refs |

T1/T2/T4 có warning `Too many branches` và High CALLIND dù listing references đã đầy đủ. T3 có cả thiếu reference và decompiler failure; không có High JumpTable, function entry body chỉ [0x10000,0x1002f]. Ground truth và witness của target thiếu đã được agent độc lập kiểm tra từ bytes; xem `microbench_review.md` và `microbench_verification.json`.

Raw site của cả T1–T4 là BRANCHIND, nhưng High decompiler chuyển thành CALLIND sau recovery fail. Do đó adapter phải xác định site từ raw và ánh xạ High target, không chỉ scan High BRANCHIND. Def-use graph T3 vẫn còn MULTIEQUAL lồng + INT_ADD + COPY/CAST/PTRSUB.

Prototype finite-set đã chạy trên graphs thật của **cả hai phiên bản**. K=8 trả đúng tập target T1/T2/T3/T4, T3 thăm 13 node; T0 normalized selector INPUT bị từ chối, T7 unknown bị từ chối. K=2 trên T3, budget=1, và graph cycle đều bị từ chối với lý do. Logs JSON: `evaluator_results.json` và `evaluator_results_12.1.4.json`. Đây là proof of concept đọc graph, **chưa** ghi reference/override/reanalysis hoặc sửa decompilation.

## Phán quyết về các giả thuyết

1. Có tồn tại lớp ca RV32I thiếu target và dữ liệu High còn đủ để suy ra: **xác nhận bằng một fixture T3 trên 12.0.4 và 12.1.4**.
2. Mọi PHI ba input/nested đều thất bại: **suy luận quá rộng, không chấp nhận**. T2 ba input đủ reference; chỉ T3 đã tái hiện thiếu đích.
3. Warning đồng nghĩa thiếu reference: **bác bỏ** bằng T1/T2/T4.
4. Ghidra chưa có backward data-flow: **bác bỏ từ source**; JumpBasic/PathMeld đã làm phân tích liên quan.
5. JumpBasic2 chỉ xét cấu trúc hai input ở model này: **xác nhận cục bộ từ source**; không suy ra giới hạn toàn pipeline. Source pinned `jumptable.cc`, `JumpBasic2::recoverModel` kiểm tra `numInput()!=2` (khoảng dòng 1617).
6. Relative table là vùng trắng của Ghidra: **không đúng dạng tổng quát**. JumpBasic buildAddresses emulates biểu thức, không chỉ xem word LOAD là absolute target. Một binary RV32I relative cụ thể chưa được thử trong suite này.
7. Dễ ghi kết quả vào Ghidra vì có API: **xác nhận cơ chế tham khảo, chưa xác nhận implementation mới**. Script chính thức `SwitchOverride.java` 12.1.4 dòng 139 thêm COMPUTED_JUMP, 143–144 tạo/ghi JumpTable override, 147 fixupFunctionBody. Đường dẫn script `Ghidra/Features/Decompiler/ghidra_scripts/SwitchOverride.java`. Cần transaction, validation, provenance và vòng reanalysis trong extension.

## Issue trong báo cáo cũ

- [Issue #9271](https://github.com/NationalSecurityAgency/ghidra/issues/9271) thực có, mở 11/06/2026, báo môi trường 12.2-DEV và conditional moves x86. **Chính issue nói listing vẫn có reference đúng**. Chỉ dùng làm bằng chứng về decompiler fallback/model, không dùng làm chứng minh thiếu đích RV32I. Chưa chạy binary issue này.
- [Issue #8892](https://github.com/NationalSecurityAgency/ghidra/issues/8892) thực có, mở 20/01/2026, đề cập binary clang-20 và switch coroutine chưa decompile. Không đủ để suy ra cùng nguyên nhân/kiến trúc với T3; chưa chạy lại attachment.

## Nguồn primary

- [Commit snapshot](https://github.com/NationalSecurityAgency/ghidra/commit/918d44ebc2962a53d23eeee52b8f44c7816e7815).
- [jumptable.cc pinned](https://github.com/NationalSecurityAgency/ghidra/blob/918d44ebc2962a53d23eeee52b8f44c7816e7815/Ghidra/Features/Decompiler/src/decompile/cpp/jumptable.cc).
- [Release 12.1.4](https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.1.4_build).
- [P-code bổ sung](https://ghidra.re/ghidra_docs/languages/html/additionalpcode.html): PTRSUB tính cộng, CAST sao chép, MULTIEQUAL tương ứng các predecessor.
- [SwitchOverride.java tại release 12.1.4](https://github.com/NationalSecurityAgency/ghidra/blob/Ghidra_12.1.4_build/Ghidra/Features/Decompiler/ghidra_scripts/SwitchOverride.java).

## Giới hạn

Fixture viết tay chỉ chứng minh tồn tại, chưa đo tần suất hoặc hiệu quả trên compiler-generated code. Chưa test T5/T6 LOAD-relative, CALL/CALLOTHER semantics, mutable memory, correlation hoặc interprocedural. Verifier subset không phải emulator đầy đủ. Không suy rộng hai phiên bản release thành mọi Ghidra hoặc snapshot 12.2 đã chạy. Chưa chứng minh soundness/exactness toàn analyzer và chưa có tích hợp tự ghi.
