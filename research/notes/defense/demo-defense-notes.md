# Ghi chú chuẩn bị bảo vệ

Ngày cập nhật: 2026-12-20

Tài liệu tra nhanh trước buổi demo và bảo vệ, đối chiếu trực tiếp với [DoAn.pdf](../../reports/DoAn_Report/DoAn.pdf) và các script trong thư mục `scripts/`, `demo/`.

## 1. Công cụ biên dịch sống

Các script đã chuyển từ Project 2 và kiểm chứng chạy trên WSL Kali:

- Linker script: [rv32i-baremetal.ld](../../../scripts/linker/rv32i-baremetal.ld)
- Wrapper biên dịch: [rv32i-baremetal-gcc.sh](../../../scripts/wsl/rv32i-baremetal-gcc.sh) và [rv32i-baremetal-build.sh](../../../scripts/wsl/rv32i-baremetal-build.sh)
- Wrapper kiểm tra nhị phân: [rv32i-baremetal-readelf.sh](../../../scripts/wsl/rv32i-baremetal-readelf.sh) và [rv32i-baremetal-objdump.sh](../../../scripts/wsl/rv32i-baremetal-objdump.sh)
- Mở nhanh terminal WSL: [open-kali-wsl-here.bat](../../../scripts/windows/open-kali-wsl-here.bat)
- Nguồn sửa trực tiếp (ưu tiên C thuần): [live_c_fsm_demo.c](../../../demo/live_c_fsm_demo.c) (FSM 7 trạng thái `enum` + `default: __builtin_unreachable()`; Ghidra mặc định lỗi tại `0x8000004c`, extension cứu đủ 7/7 đích bằng `raw_pcode` trong `19 ms`). Ngoài ra còn có [live_nested_demo.S](../../../demo/live_nested_demo.S) (3 đích) và `demo/live_nested_demo_4targets.S` (4 đích, `RECOVERED_BY_SOLVER` trong `6 ms`).

Toàn bộ lệnh chạy nhanh và kết quả chạy thử 6 file ELF nằm trong `demo/DEMO_CHEATSHEET.md` (thư mục `demo/` bị bỏ qua bởi Git).

## 2. Số liệu chuẩn cần nhớ

Khớp với [DoAn.pdf](../../reports/DoAn_Report/DoAn.pdf) (tránh nhớ nhầm sang 50%, 8%, hay 1.500 ca):

| Chỉ số | Giá trị chuẩn |
|---|---|
| Tập mẫu thực nghiệm | 324 tệp ELF32 (9 dự án C mã nguồn mở, 12 cấu hình GCC/Clang) |
| Tổng điểm nhảy bảng tĩnh (Nhóm 0–1) | 1.386 điểm nhảy |
| Ghidra 12.1.4 mặc định sạch | 1.182 / 1.386 (85,28%), còn 204 ca lỗi |
| Tầng 1 (hạ tầng tiền xử lý Pass B–C) | 133 / 204 (65,20%), nhưng dính 77 cạnh nhảy sai xuyên biên hàm trên 6 điểm nhảy (`mongoose`) nên thực sự sạch là 127 |
| Tầng 2 (kiểm duyệt Pass D + Bộ giải 3 chặng Pass E) | 160 / 204 (78,43%), nâng tổng độ phủ lên 1.342 / 1.386 (96,83%, +11,55 điểm phần trăm) |
| Cạnh sai xuyên biên hàm sau Tầng 2 | 0 (giảm từ 77) |
| Đóng góp trực tiếp của Bộ giải 3 chặng | 33 điểm nhảy sạch (6 ca tràn biên giải lại + 27 ca Ghidra bó tay sau tiền xử lý) |
| Thời gian giải trung vị | 6,0 ms mỗi điểm nhảy |
| Dương tính giả trên con trỏ hàm / lời gọi đuôi | 0 / 294 (0%) |

Phân rã 44 ca tồn dư (`11 + 4 + 29 = 44`):

- 11 ca đã giải ra đích nhưng bộ dịch ngược vẫn còn cảnh báo phụ nên không tính vào tập sạch.
- 4 ca sạch sẵn ở Pass A (`SKIPPED_BASELINE_CLEAN`) nên bỏ qua để không ghi đè.
- 29 ca từ chối an toàn: 15 `UNSUPPORTED_INPUT`, 7 `UNSAFE_MEMORY_LOAD`, 4 `CROSS_FUNCTION_TARGET`, 3 bảng rỗng hoặc suy biến.

## 3. Các lỗi nhầm lẫn cần tránh

- **Không trừ `133 - 77 = 56`.** `133` là số điểm nhảy, còn `77` là số cạnh nhảy sai nằm dồn trên `6` điểm nhảy (riêng `0x80010ca0` của `mongoose` đã tràn 17 cạnh). Phép trừ cùng đơn vị là `133 - 6 = 127`.
- **Phân biệt Tầng 1 với Chặng 1.** Trên 127 ca `CLEANED_BY_INFRA`, Bộ giải 3 chặng (Pass E) không chạy vì Pass D chủ động nhường bảng sạch của Ghidra. Tuy nhiên Ghidra mặc định đứng ở 0/204, nên 127 ca này vẫn là thành quả của lớp tiền xử lý có lọc (`RiscvInstructionFilter`) và dựng khung hàm trong plugin. Tách 2 tầng chỉ để báo cáo minh bạch, không gộp công tiền xử lý vào bộ giải toán học.
- **Không nói "kiểm tra chéo với bản compile".** Khi chạy thật, plugin chỉ nhận duy nhất file `.stripped.elf`. Bản `.debug.elf` (DWARF) chỉ đóng vai trò đáp án độc lập lúc chấm điểm thực nghiệm.
- **Gọi đúng tên công cụ và thuật ngữ.** Luôn nói **Ghidra** (không nhầm sang *Frida*) và **Raw P-code** (không gọi *Low P-code*).

## 4. Trả lời câu hỏi hội đồng

### Vì sao file C nhỏ vẫn cần đồ án

File C nhỏ chỉ có 1 hàm `switch-case` nên thường rơi vào nhóm 85,28% ca dễ mà Ghidra mặc định tự giải được. Lỗi chỉ xuất hiện nhiều trên chương trình C thực tế đã strip dưới tối ưu `-O2`/`-Os`, khi xuất hiện vùng mã mồ côi chưa giải mã và nhiều bảng `.rodata` đặt sát nhau.

### Bảng con trỏ hàm hằng trong `.rodata` có bị nhầm không

Không. Ngoài chốt chặn vùng nhớ chỉ đọc `.rodata` (chặn RAM ghi được bằng `UNSAFE_MEMORY_LOAD`), hệ thống còn chốt chặn thứ hai là mốc biên hàm nội thủ tục. Mọi địa chỉ trong bảng con trỏ hàm đều trỏ sang hàm khác nên bị chặn ngay bằng `CROSS_FUNCTION_TARGET` (thực nghiệm đạt 0 / 294 dương tính giả).

### Vì sao không viết thành `AbstractAnalyzer` chạy ngầm

Plugin phải giải mã bù, dựng khung hàm, ghi đè bảng nhảy và gọi bộ dịch ngược lần 2 trực tiếp trên `ProgramDB`. Khi chạy song song đa luồng trong `AutoAnalysisManager`, thao tác này dễ gây tranh chấp khóa giao tác (`DE-03`). Đóng gói dạng `GhidraScript` chạy được an toàn trên cả GUI và `analyzeHeadless -postScript`; tích hợp `AbstractAnalyzer` đa luồng được để ở hướng phát triển Chương 6.

## 5. Kịch bản demo từng thao tác

### Bước 0. Chuẩn bị trước giờ vào phòng

1. Mở đúng Ghidra 12.1.4 (không dùng shortcut 12.0.4 ngoài Desktop) bằng `.local/tools/ghidra_12.1.4_PUBLIC/ghidraRun.bat`.
2. Cài sẵn extension (chỉ làm một lần): ở Project Manager chọn `File -> Install Extensions...`, bấm dấu `+`, chọn `project/dist/ghidra_12.1.4_PUBLIC_20261213_rv32i_hybrid_recovery.zip`, tick chọn `rv32i_hybrid_recovery`, bấm `OK`, rồi tắt và mở lại Ghidra.
3. Tạo project trống: `File -> New Project...`, chọn `Non-Shared Project`, đặt tên `Demo_RV32I`, bấm `Finish`.
4. Mở sẵn terminal WSL Kali bằng `scripts\windows\open-kali-wsl-here.bat`.

Không gỡ rồi cài lại extension giữa buổi demo. Trạng thái ngay sau khi Import và chạy Auto-Analysis mặc định chính là trạng thái Ghidra trước khi chạy plugin.

### Demo 1. Biên dịch sống C thuần

Mục tiêu: đối chiếu thẳng mã C gốc với cửa sổ Decompiler trước và sau khi chạy plugin (không cần đọc assembly).

1. Mở sẵn [live_c_fsm_demo.c](../../../demo/live_c_fsm_demo.c) (7 nhánh `ST_IDLE` đến `ST_DONE` với các hằng dễ nhận như `+ 11`, `0xaa`, `0x55`, `+ 42`, `0x33`, `+ 99`). Nếu thầy muốn sửa trực tiếp, thêm `ST_RETRY` vào `enum` và thêm một nhánh `case ST_RETRY:` rồi lưu file.
2. Trong terminal WSL Kali, chạy hai lệnh dưới đây (bắt buộc đặt `-O2` trước `-o`, nếu đảo thành `-o -O2` sẽ lỗi linker):

```bash
./scripts/wsl/rv32i-baremetal-build.sh ./demo/live_c_fsm_demo.c -O2 -o ./demo/live_c_fsm_demo.elf
riscv64-unknown-elf-strip -s ./demo/live_c_fsm_demo.elf -o ./demo/live_c_fsm_demo.stripped.elf
```

3. Kéo thả `demo/live_c_fsm_demo.stripped.elf` vào cửa sổ Project Manager của Ghidra, bấm `OK` để import.
4. Nhấp đúp mở file vừa import trong CodeBrowser, chọn `Yes` rồi `Analyze` để chạy Auto-Analysis mặc định.
5. Xem kết quả trước khi chạy plugin: nhấn `G`, gõ `8000002c` (hoặc chọn `FUN_8000002c` trong `Symbol Tree -> Functions`; địa chỉ lệnh nhảy là `0x8000004c`), chỉ vào cửa sổ Decompiler bên phải đang bị lỗi và không dựng được đủ 7 nhánh `switch-case`.
6. Chạy plugin: mở `Window -> Script Manager`, gõ `RV32I` ở ô Filter, nhấp đúp `RV32IBPARecoveryPlugin.java`.
7. Xem kết quả sau khi chạy plugin: Console in `[RECOVERED]` với 7 đích (`raw_pcode`, khoảng 19 ms) và cửa sổ Decompiler tự dựng lại khối `switch` đủ 7 nhánh với đúng các hằng `0xb`, `0xaa`, `0x55`, `0x2a`, `0x33`, `0x63` khớp với file C gốc.

### Demo 2. File C thực tế đã strip

Dùng `demo/03_mongoose_rv32i_gcc_O2.stripped.elf` tại địa chỉ `0x80010ca0`.

1. Kéo thả `demo/03_mongoose_rv32i_gcc_O2.stripped.elf` vào Ghidra, mở file, chọn `Yes` rồi `Analyze`.
2. Nhấn `G`, gõ `80010ca0`, chỉ ra vùng lệnh chưa được giải mã (`??`) và Decompiler trống.
3. Mở `Window -> Script Manager`, nhấp đúp `RV32IBPARecoveryPlugin.java`.
4. Chỉ trên Console hai dòng chính: `[INFRA-REJECTED]` chặn 17 cạnh nhảy tràn sang hàm khác và `[RECOVERED]` khôi phục 6 đích (`raw_pcode`, khoảng 4 ms), đồng thời cửa sổ Decompiler dựng lại 6 nhánh `switch`.

### Demo 3. Từ chối an toàn

Dùng `demo/02_T8_unsafe_mem.elf` tại địa chỉ `0x10008`.

1. Kéo thả `demo/02_T8_unsafe_mem.elf` vào Ghidra, mở file, chọn `Yes` rồi `Analyze`, nhấn `G` tới `10008`.
2. Chạy `RV32IBPARecoveryPlugin.java` trong Script Manager.
3. Chỉ dòng `[REFUSED] reason=UNSAFE_MEMORY_LOAD` trên Console để minh họa plugin từ chối tường minh khi đọc RAM ghi được, không đoán bừa.

### Chốt số liệu

Nhắc lại ngắn gọn kết quả trên 324 ELF: từ 85,28% lên 96,83% bảng nhảy tĩnh sạch, 0 cạnh sai xuyên biên hàm, 0/294 dương tính giả trên con trỏ hàm và lời gọi đuôi.

### Lệnh dự phòng xem mã máy

Chỉ chạy trong WSL nếu thầy chủ động hỏi muốn xem trực tiếp lệnh nhảy trong file `.elf`:

```bash
./scripts/wsl/rv32i-baremetal-objdump.sh -d ./demo/live_c_fsm_demo.stripped.elf | grep -B 6 -A 2 -w jr
```
