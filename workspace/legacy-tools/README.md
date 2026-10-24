# Chạy lại audit sản phẩm RISC-V-disassembler cũ

Nhóm kiểm tra này đọc source ở repository khác, biên dịch vào `runs/` và không dùng thư mục `target` cũ.

| Tệp | Vai trò |
|---|---|
| `AuditProbe.java` | Dựng IR/CFG để kiểm thứ tự predecessor, `State.join`, thiếu transfer semantics và hai bảng nhảy hội tụ. Đây là probe ở mức model, không phải machine-code ELF benchmark. |
| `SampleAudit.java` | Nạp các samples qua loader/decoder thật, in encoding, operands, control-flow type và edges tại `jalr`. Các sample cũ hiện là CALL (`rd=ra`), không thay thế fixture raw BRANCHIND. |
| `RunLegacyTests.java` | Chạy JUnit toàn package, thất bại khi không có test hoặc có test chưa thành công. |
| `Run-Audit.ps1` | Copy sample/resources, ghi source hash và Git state, biên dịch production/test từ source rồi chạy ba nhóm kiểm tra. |

## Môi trường

Cần Windows PowerShell, Git, JDK 21, source repository và Maven local cache có JavaFX **21.0.2 Windows**, JUnit Jupiter **5.10.2**, Platform **1.10.2**, opentest4j **1.3.0**, apiguardian **1.1.2**. Script mặc định đọc Maven cache tại `%USERPROFILE%/.m2/repository`; đổi bằng `-MavenCache`.

Trên máy chưa có dependency, dùng Maven của repository cũ để tải dependency trước (`mvn dependency:go-offline` trong repo đó), hoặc cung cấp Maven cache đã chuẩn bị tương ứng. Harness không tự tải dependency và không sửa `pom.xml`. Việc chuẩn bị cache là bước môi trường, không phải kết quả benchmark.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools/legacy/Run-Audit.ps1 -LegacyRoot D:/BT/RISC-V-disassembler
```

Đổi `LegacyRoot` cho máy khác. Có thể thêm `-OutputDirectory D:/BT/Project_3/runs/my-legacy-audit`, nhưng thư mục đó phải chưa tồn tại và không nằm trong repo source cũ.

Kết quả nằm ở thư mục được in cuối lệnh: `probe.log`, `samples.log`, `tests.log`, `run.json`, `source_sha256.csv`, `git-head.txt`, `git-status.txt`, `source-vs-head.diff`. Source và resources sử dụng đều có hash; cần so cả commit lẫn diff, không chỉ tên nhánh.

Lần đã xác minh trước đây và lần tái chạy khi tổ chức lại workspace đều có **110/110 test thành công**, probe `ALL_PROBES_PASS`, ví dụ merged tables tìm 2/4 đích. Source HEAD khảo sát là `6ee86e5...`; xem hash đầy đủ tại `archive/research-2026-10-17/legacy/git-head.txt` và so với lần chạy mới. Nếu source đã thay đổi, số lượng test hoặc hành vi khác không tự chứng minh harness sai.

Các probe đang chứa assertion mô tả hạn chế baseline. Khi sửa resolver để hết hạn chế, chúng cần được chuyển thành acceptance test tương ứng; không giữ assertion mong đợi hành vi sai rồi gọi kết quả FAIL là lỗi sản phẩm mới.
