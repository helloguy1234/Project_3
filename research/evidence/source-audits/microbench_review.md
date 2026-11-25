# Review độc lập ELF/RV32I microbenchmark

Ngày 17/10/2026. Không sửa builder hay script của agent Ghidra. Đã đọc `analysis/ghidra/build_microbench.py`, `scripts/DumpRecovery.java`, manifest, dump và bytes ELF thực tế. Verifier riêng: `analysis/scripts/verify_microbench.py`, Python standard library; kết quả: `analysis/evidence/microbench_verification.json`.

## Phán quyết

**T0–T4 hợp lệ cho kiểm tra tồn tại counterexample.** Ground truth dương không chỉ suy ra từ nhãn kỳ vọng: verifier giải mã ELF/program headers, nạp bytes theo virtual address, giải mã và thực thi các lệnh RV32I trước site, tính target của JALR theo `(rs1 + sext(imm12)) & ~1`, rồi kiểm tra bytes ở đích là mã thật trong segment executable. SHA-256 từng ELF khớp manifest. Verifier không import builder và không dùng assembly listing làm oracle.

Mỗi fixture chạy 25 cặp `(a0,a1)` với từng thanh ghi nhận `{0,1,2,3,0xffffffff}`. T1–T4 chỉ chia đường theo `a0==0`/`a1==0`, và ghi target hằng theo đường đi; tập đầu vào này phủ mọi lớp đường đi liên quan. T0 chỉ vào jump table khi `a0<3` theo unsigned; đã chạy từng index 0,1,2 và hai giá trị ngoài cận. Không gặp đọc thanh ghi chưa khởi tạo, opcode ngoài mô hình, truy cập bộ nhớ sai hoặc quá giới hạn bước.

| Fixture | Đích JALR tính từ bytes | Kết quả |
|---|---|---|
| T0_table | 0x10060, 0x10080, 0x100a0 | Khớp manifest; 10/25 lần return trước site do ngoài cận |
| T1_phi2 | 0x10060, 0x10080 | Khớp |
| T2_phi3 | 0x10060, 0x10080, 0x100a0 | Khớp |
| T3_nested | 0x10060, 0x10080, 0x100a0 | Khớp; 0x10060 thực sự reachable |
| T4_phi3_affine | 0x10060, 0x10080, 0x100a0 | Khớp |
| T7_unknown | Phụ thuộc toàn bộ giá trị a0 | **UNKNOWN**, không phải tập đích rỗng |

Witness độc lập của target bị bỏ sót trong T3: `(a0,a1)=(1,0)` đi qua `0x10000 → 0x10004 → 0x10014 → 0x10018 → 0x1001c → 0x10020 → 0x1002c`; các byte tính `t0=0x10000+0x5c+4=0x10060`. Bytes tại 0x10060 là `addi a0,x0,1`, tiếp theo `jalr x0,x1,0` (return). Vì vậy thiếu đích 0x10060 ở dump baseline không do nhãn ground truth khai sai.

## Những điều phải giữ đúng khi diễn giải

- Site có encoding `0x00028067`: `rd=x0`, `rs1=x5`, `imm=0`; đây là jump không ghi link. x5 cũng là alternate link register trong ABI, nhưng SLEIGH 12.0.4 thực tế và RAW dump xác nhận site là `BRANCHIND`, không phải `RETURN`. `ret` dùng x1 có encoding khác. Các địa chỉ code đều chia hết cho 4, không dựa vào compressed instruction.
- ELF là ELF32 little-endian, ET_EXEC, EM_RISCV=243, entry 0x10000, e_flags=0, PT_LOAD RX chứa code; T0 có PT_LOAD R chứa bảng. Không có section/symbol table: fixture cố ý giống stripped ELF; Ghidra tự tạo function `entry`. Function bị thiếu body tại target chưa tìm được chính là hậu quả cần đo, không nên tự tạo đầy đủ function body từ expected target trước baseline.
- Builder `addr()` chưa tổng quát: dùng upper immediate không cộng bù khi low 12 bits có bit sign. **Không ảnh hưởng địa chỉ hiện tại** (low bits <0x800); nếu đổi layout/target phải sửa hoặc bắt assert. Branch/jump encoder cũng chưa assert cận; layout hiện tại nằm trong cận và được verifier kiểm tra bằng trace.
- `DumpRecovery.java` không thêm reference/override. Phải lưu version Ghidra thực thi và lựa chọn analyzer; mã nguồn pin 918d44... không tự đồng nghĩa executable đang chạy cùng version. T0 positive control đã recover đủ ba computed edges, loại bớt khả năng setup hỏng toàn bộ.
- **Đo `COMPUTED_JUMP` reference/flows từ chính site**, không lấy thẳng `HighFunction.getJumpTables().getCases()`. T0 metadata có thêm default 0x10008, nhưng runtime JALR không nhảy tới default này. Đếm nó sẽ tạo false positive giả.
- T1/T2/T4 có thể đủ references nhưng decompiler vẫn warning/fallback. Cần tách metric CFG edge khỏi metric nhận dạng switch/decompiler. “Không tạo switch đẹp” không bằng “không biết target”.
- T3 baseline 12.0.4 có raw BRANCHIND nhưng High P-code đổi site thành CALLIND sau lỗi recovery. Target vẫn là biểu thức nested MULTIEQUAL/INT_ADD/CAST/PTRSUB. Prototype chỉ tìm High BRANCHIND sẽ bỏ mất ca này; nên tìm site từ raw BRANCHIND/computed flow rồi đối chiếu High target cùng site, kể cả khi decompiler fallback sang CALLIND. Không mở rộng tùy tiện sang mọi CALLIND.
- T7 `ground_truth=[]` đang là ký hiệu “chưa biết”. Không tính nó như GT rỗng trong precision/recall. Giá trị input mẫu 2 tạo target 2, có thể trap vì IALIGN=32; ca âm này kiểm tra từ chối/unknown, không là mẫu có tập valid target đã chứng minh.

## Giới hạn của review

Verifier chỉ mô hình các opcode thực sự có trong fixture, không phải emulator RISC-V đầy đủ, QEMU hay kiểm chứng hình thức. Nó dừng trước khi thực thi indirect transfer và kiểm tra landing bytes đối với ca dương. Việc đúng ở các fixture tổng hợp không chứng minh tần suất lỗi trên binary compiler thực tế. Chưa chứng minh extension mới đã sửa lỗi; báo cáo phải tách **gap được tái lập** khỏi **giải pháp đã triển khai/đo**.

Lệnh tái lập: `python analysis/scripts/verify_microbench.py`.
