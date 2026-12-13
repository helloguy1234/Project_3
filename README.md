# Phục hồi đích nhảy gián tiếp nội hàm RV32I/RV32C trên Ghidra

Công cụ phân tích tĩnh bổ trợ cho **Ghidra 12.1.4**, tập trung phục hồi các bảng nhảy nội hàm (`BRANCHIND`) bị bỏ sót hoặc dịch ngược thiếu nhánh trên tệp nhị phân **RV32I/RV32C** (đặc biệt là tệp ELF32 đã lược bỏ ký hiệu). Ghidra mặc định đã có bộ phân tích tập giá trị (`ValueSetSolver`, `CircleRange`) và chuỗi phục hồi bảng nhảy chuyên biệt (`JumpBasic`, `JumpBasic2`); tiện ích mở rộng này hoạt động như bước phân tích bổ trợ chỉ can thiệp khi Ghidra mặc định chưa phục hồi đầy đủ hoặc phát sinh cạnh điều khiển sai lệch xuyên biên hàm.

## Phạm vi phục hồi và ranh giới từ chối an toàn

- **Phục hồi được:** Các bảng nhảy `switch-case` tĩnh đặt trong phân đoạn chỉ đọc `.rodata` (kể cả điểm nhảy nằm trong vùng mã chưa được giải mã/chưa dựng hàm trên tệp đã lược bỏ ký hiệu, và các mẫu chọn nhánh lồng nhau như `T3_nested`). Mọi đích nhảy phục hồi đều được kiểm tra biên hàm để đảm bảo **0 cạnh điều khiển sai lệch xuyên biên hàm** (cạnh nối nhầm sang thân hoặc đầu của một hàm khác do đọc tràn bảng nhảy).
- **Từ chối an toàn (Sound Refusal):** Công cụ không đoán mò và sẽ từ chối tường minh khi gặp:
  - Đọc con trỏ đích từ vùng RAM có quyền ghi (`.data`, `.bss`).
  - Lệnh gọi gián tiếp qua con trỏ hàm hoặc tối ưu gọi đuôi (*tail-call*).
  - Nhảy tính toán động (`computed goto`) dưới `-fPIC` hoặc biểu thức vượt ngưỡng tập hữu hạn ($K_\phi = 8$, $K_{\text{table}} = 256$).

## Cài đặt và chạy nhanh trên Ghidra 12.1.4

### 1. Cài đặt Extension vào Ghidra GUI

1. Mở **Ghidra 12.1.4** → chọn **File → Install Extensions...** → nhấn biểu tượng dấu cộng (`+`) và chọn tệp nén `project/dist/*.zip`.
2. Khởi động lại Ghidra để nạp phần mở rộng.
3. Mở tệp ELF32 RV32I/RV32C trong **CodeBrowser** (chạy Auto-Analysis mặc định) → mở **Window → Script Manager** → tìm nhóm `RISCV_Recovery` và chạy `RV32IBPARecoveryPlugin.java`.

### 2. Chạy tự động qua dòng lệnh (`analyzeHeadless`)

```powershell
.local\tools\ghidra_12.1.4_PUBLIC\support\analyzeHeadless.bat `
    <project_dir> <project_name> `
    -import <target.elf> -overwrite `
    -postScript RV32IBPARecoveryPlugin.java `
        --mode=full --json-out=<report.json>
```

### 3. Chạy nhanh bộ kiểm chuẩn (Benchmark CLI / UI)

Cần **Python 3.11+**. Kiểm tra môi trường, chạy lại ca phản ví dụ `T3_nested` (Ghidra mặc định phục hồi 2/3 đích `{0x10080, 0x100a0}`, bộ giải phục hồi đủ 3/3 đích `{0x10060, 0x10080, 0x100a0}`), hoặc mở giao diện quản lý:

```powershell
python -m benchmark.cli doctor
python -m benchmark.cli replay T3_nested --version 12.1.4 --expect-reference
python -m benchmark.cli run T3_nested --ghidra-home .local/tools/ghidra_12.1.4_PUBLIC --expect-reference
python -m benchmark.cli ui
```

## Lưu ý vận hành

- **Phiên bản hỗ trợ:** Ghidra **12.1.4** (chạy ở dạng kịch bản độc lập `GhidraScript` qua GUI hoặc `analyzeHeadless -postScript`; không tích hợp ngầm vào `AutoAnalysisManager` để tránh xung đột khóa giao dịch đa luồng).
- **Cờ dòng lệnh chính:** `--mode=full` (mặc định, chạy đủ tiền xử lý hạ tầng, kiểm duyệt biên hàm và bộ giải ba chặng), `--mode=infra-only` (chỉ chạy giải mã bù và dựng hàm mồ côi), `--audit-clean-tables` (kiểm duyệt chỉ đọc các bảng Ghidra mặc định đánh dấu sạch), và `--json-out=<path>` (xuất báo cáo định lượng JSON).
- **Tài liệu biên dịch, kiểm thử và kiến trúc:** Toàn bộ hướng dẫn build Gradle, chạy kiểm thử (JUnit 5 & Python), sơ đồ kiến trúc và tài liệu mã nguồn được quản lý tập trung trong thư mục `docs/` (không lặp lại tại đây).

## Đi tiếp từ đây

- **Người dùng / Giảng viên muốn hiểu cơ chế 5 lượt, cờ CLI và cách đọc báo cáo JSON:** xem [Hướng dẫn sử dụng chi tiết](docs/user-guide.md).
- **Developer / Contributor muốn build, chạy test và tra cứu cấu trúc mã nguồn:** xem [Tài liệu phát triển & Bản đồ kiến trúc](docs/README.md).
