# Phục hồi đích nhảy gián tiếp nội hàm RV32I/RV32C trên Ghidra

Công cụ phân tích tĩnh bổ trợ cho **Ghidra 12.1.4**, tập trung phục hồi các bảng nhảy nội hàm (`BRANCHIND`) bị bỏ sót hoặc dịch ngược thiếu nhánh trên tệp nhị phân **RV32I/RV32C** (đặc biệt là tệp ELF32 đã lược bỏ ký hiệu). Ghidra mặc định đã có bộ phân tích tập giá trị (`ValueSetSolver`, `CircleRange`) và chuỗi phục hồi bảng nhảy chuyên biệt (`JumpBasic`, `JumpBasic2`). Tiện ích mở rộng này chạy như bước phân tích bổ trợ, chỉ can thiệp khi Ghidra mặc định chưa phục hồi đầy đủ hoặc sinh cạnh điều khiển sai lệch xuyên biên hàm.

## Phạm vi xử lý

- **Phạm vi phục hồi:** Các bảng nhảy `switch-case` tĩnh đặt trong phân đoạn chỉ đọc `.rodata`, kể cả điểm nhảy nằm trong vùng mã chưa được giải mã hoặc chưa dựng hàm trên tệp đã lược bỏ ký hiệu, cùng các mẫu chọn nhánh lồng nhau như `T3_nested`. Mọi đích nhảy thu hồi đều đi qua bước kiểm duyệt biên hàm để bảo đảm **0 cạnh điều khiển sai lệch xuyên biên hàm** (cạnh nối nhầm sang thân hoặc đầu của một hàm khác do đọc tràn bảng nhảy).
- **Ngoài phạm vi (từ chối tường minh):** Công cụ không đoán mò và từ chối trả về tập đích khi gặp:
  - Đọc con trỏ đích từ vùng RAM có quyền ghi (`.data`, `.bss`).
  - Lệnh gọi gián tiếp qua con trỏ hàm hoặc tối ưu gọi đuôi (*tail-call*).
  - Nhảy tính toán động (`computed goto`) dưới `-fPIC` hoặc biểu thức vượt ngưỡng tập hữu hạn ($K_\phi = 8$, $K_{\text{table}} = 256$).

## Cài đặt nhanh

Yêu cầu **Ghidra 12.1.4**.

### 1. Cài extension trên giao diện Ghidra

1. Mở **Ghidra 12.1.4**, chọn **File → Install Extensions...**, nhấn dấu cộng (`+`) và chọn tệp `project/dist/*.zip`.
2. Khởi động lại Ghidra để nạp phần mở rộng.
3. Mở tệp ELF32 RV32I/RV32C trong **CodeBrowser** (chạy Auto-Analysis mặc định), mở **Window → Script Manager**, tìm nhóm `RISCV_Recovery` và chạy `RV32IBPARecoveryPlugin.java`.

### 2. Chạy dòng lệnh không giao diện

Dùng `analyzeHeadless.bat` để chạy tự động theo lô:

```powershell
.local\tools\ghidra_12.1.4_PUBLIC\support\analyzeHeadless.bat `
    <project_dir> <project_name> `
    -import <target.elf> -overwrite `
    -postScript RV32IBPARecoveryPlugin.java `
        --mode=full --json-out=<report.json>
```

### 3. Chạy bộ kiểm chuẩn

Cần **Python 3.11+**. Các lệnh dưới đây kiểm tra môi trường, chạy lại ca phản ví dụ `T3_nested` (Ghidra mặc định phục hồi 2/3 đích `{0x10080, 0x100a0}`, bộ giải phục hồi đủ 3/3 đích `{0x10060, 0x10080, 0x100a0}`), hoặc mở giao diện Benchmark UI:

```powershell
python -m benchmark.cli doctor
python -m benchmark.cli replay T3_nested --version 12.1.4 --expect-reference
python -m benchmark.cli run T3_nested --ghidra-home .local/tools/ghidra_12.1.4_PUBLIC --expect-reference
python -m benchmark.cli ui
```

## Lưu ý vận hành

- **Phiên bản hỗ trợ:** Ghidra **12.1.4**, chạy ở dạng kịch bản độc lập `GhidraScript` qua GUI hoặc `analyzeHeadless -postScript`. Kịch bản không tích hợp ngầm vào `AutoAnalysisManager` để tránh xung đột khóa giao dịch đa luồng.
- **Cờ dòng lệnh chính:** `--mode=full` (mặc định, chạy đủ tiền xử lý hạ tầng, kiểm duyệt biên hàm và bộ giải ba chặng), `--mode=infra-only` (chỉ chạy giải mã bù và dựng hàm mồ côi), `--audit-clean-tables` (kiểm duyệt chỉ đọc các bảng Ghidra mặc định đánh dấu sạch), và `--json-out=<path>` (xuất báo cáo định lượng JSON).
- **Biên dịch và kiến trúc:** Hướng dẫn build Gradle, bộ kiểm thử (JUnit 5 và Python), sơ đồ kiến trúc cùng tài liệu mã nguồn nằm tập trung trong thư mục `docs/`.

## Đọc tiếp

- Muốn nắm quy trình 5 lượt, cờ dòng lệnh và cách đọc báo cáo: xem [Hướng dẫn sử dụng](docs/user-guide.md).
- Muốn biên dịch, kiểm thử hoặc sửa mã nguồn: xem [Tài liệu phát triển](docs/README.md).
