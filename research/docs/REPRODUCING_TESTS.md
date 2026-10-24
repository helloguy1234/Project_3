# Tái lập các phép kiểm tra và benchmark

## 1. Chọn đúng mức kiểm tra

| Mục đích | Lệnh | Cần Ghidra/Java? |
|---|---|---|
| Kiểm tra môi trường | `python scripts/benchmark.py doctor` | Không bắt buộc |
| Dựng lại và kiểm ground truth từ bytes | `python scripts/benchmark.py verify` | Không |
| Tái tính kết quả từ export cũ | `python scripts/benchmark.py replay --version 12.1.4 --expect-reference` | Không |
| Chạy phân tích Ghidra mới | `python scripts/benchmark.py run --ghidra-home <thư-mục-cài>` | Có |
| Chuẩn bị dữ liệu cho NEAT | `python scripts/benchmark.py export-cfr` | Không |
| Kiểm tra harness | `python -m unittest discover -s tests -v` | Không |
| Audit/JUnit sản phẩm cũ | `tools/legacy/Run-Audit.ps1` với tham số bên dưới | JDK, source cũ, Maven cache |

`verify` và `export-cfr` đều dựng lại fixture, kiểm SHA-256, chạy verifier và chuẩn bị gói CFR. `replay`/`run` thực hiện các bước ấy trước khi đo target sets. **Replay không phải bằng chứng rằng Ghidra trên máy mới đã chạy thành công**; mode được lưu trong `run.json`.

## 2. Chuẩn bị môi trường

Chạy lệnh từ root workspace. Phần Python cần Python **3.11+**, không cần `pip install`. Đã kiểm tra trên Python 3.14.3, Windows 11. Đường dẫn source được tính theo vị trí script, không gắn với tên tài khoản hoặc ổ D.

Để chạy fresh, cài JDK 21 và một trong hai bản Ghidra đã đo: **12.0.4** hoặc **12.1.4**. `java` cần có trong PATH. Tham số `--ghidra-home` trỏ vào thư mục chứa `Ghidra/application.properties`, không trỏ vào `support/` hoặc ZIP.

Với 12.1.4, nguồn tải là [release chính thức](https://github.com/NationalSecurityAgency/ghidra/releases/tag/Ghidra_12.1.4_build). ZIP đã dùng là `ghidra_12.1.4_PUBLIC_20260921.zip`, SHA-256:

```text
ddac49f903da9d5bac833e5cc79395098b9c33cfd3279be5f31bd00387d2d4db
```

Revision được ghi nhận:

| Bản chạy | `application.revision.ghidra` |
|---|---|
| 12.0.4 | `e40ed13014025f82488b1f8f7bca566894ac376b` |
| 12.1.4 | `8b6bbb857accdfa20dc5b2f5dea471178c2e9fbc` |

Có ba cách chỉ công cụ: `--ghidra-home` ưu tiên cao nhất, tiếp theo `GHIDRA_HOME`, rồi `config/benchmark.local.json`; nếu chưa có, harness tìm trong `.local/tools/`. Không tự tải/cài công cụ, sửa PATH hay sửa cấu hình Ghidra toàn máy.

```powershell
python scripts/benchmark.py doctor
# Nếu cần cấu hình riêng máy:
Copy-Item config/benchmark.example.json config/benchmark.local.json
# Mở file vừa copy và sửa ghidra_home cho đúng máy.
```

## 3. Tái lập nhanh, hoàn toàn ngoại tuyến

```powershell
python scripts/benchmark.py verify
python scripts/benchmark.py replay --version 12.0.4 --expect-reference
python scripts/benchmark.py replay --version 12.1.4 --expect-reference
```

Mỗi lần chạy tự có tên riêng. Nếu muốn đặt tên, dùng một thư mục **chưa tồn tại**:

```powershell
python scripts/benchmark.py replay --version 12.1.4 --expect-reference --out runs/my-first-replay
```

Các bước thực hiện:

1. Generator tạo sáu ELF và manifest trong thư mục lần chạy.
2. So sánh metadata và SHA-256 ELF với suite đã pin. Binary thay đổi sẽ báo lỗi.
3. Verifier độc lập đọc ELF/program headers, thực thi bytes và kiểm landing code; mỗi case chạy 25 cặp input.
4. Kiểm hash rồi copy đủ dump/graph tham chiếu của phiên bản được chọn. Thiếu tệp hoặc hash khác sẽ báo lỗi, không bỏ qua case.
5. Lấy `COMPUTED_JUMP` references từ đúng site; chạy evaluator trên graph thật; tính metric.
6. Kiểm các ca từ chối K=2, budget=1 và chu trình; xuất năm CFR có ground truth hữu hạn.

## 4. Chạy Ghidra từ đầu

Trong workspace hiện tại:

```powershell
python scripts/benchmark.py run --ghidra-home .local/tools/ghidra_12.1.4_PUBLIC --expect-reference
python scripts/benchmark.py run --ghidra-home D:/Types_of_software/ghidra_12.0.4_PUBLIC --expect-reference
```

Đường dẫn thứ hai chỉ là vị trí cài trên máy hiện tại; đổi thành đường dẫn 12.0.4 trên máy bạn. Không cần giữ tên ổ đĩa đó.

Harness tạo **project mới** và settings/cache/temp riêng dưới thư mục lần chạy, import bằng `RISCV:LE:32:default`, compiler spec `gcc`, dùng tối đa hai CPU và timeout phân tích 60 giây mỗi file. Giới hạn toàn lệnh mặc định 600 giây; có thể tăng bằng `--timeout 1200`.

GhidraScript xuất dữ liệu sau auto-analysis. Các reference trong dump được lấy trước lần decompile tường minh của script. Không dùng danh sách expected target để tạo function/reference/override trước baseline. Muốn xem bằng GUI, mở `.gpr` trong `runs/<run>/ghidra/project/`.

`--expect-reference` kiểm tập reference baseline với kết quả đã công bố cho version đó; nó không so byte của log/graph vì ID nội bộ có thể khác giữa lần chạy. Khi thử một bản Ghidra mới, bỏ cờ này, đọc version/revision thực tế và kết quả đo; đừng mặc định rằng một khác biệt là lỗi harness.

## 5. Đọc kết quả đúng nghĩa

```text
runs/<run>/
  run.json              mode, trạng thái, lệnh, Python/OS, hash source và công cụ
  fixtures/             ELF/listing/manifest vừa dựng lại
  verification.json     trace và witness từ verifier bytes
  raw/                  dump và High P-code graph của từng case
  results.json          target sets, TP/FP/FN, classification, refusal, file offsets
  summary.md            bảng kết quả dễ đọc
  neat/                 năm ELF + CFR, cùng export-manifest.json
  ghidra-command.json   argv thực chạy; chỉ có ở mode run
  application.properties
  console.log, headless.log, script.log
  ghidra/               database, settings, cache, temp của fresh run
```

Các mục Ghidra/raw/results chỉ có ở mode tương ứng. Nếu chạy thất bại, giữ thư mục đó để đọc lỗi và tạo tên khác khi chạy lại. `run.json.status=PASS` nói pipeline hoàn thành, **không nói tất cả công cụ đã recover đúng mọi case**.

| Case | Baseline 12.0.4/12.1.4 | Finite-set K=8, budget=200 |
|---|---|---|
| T0_table | Correct, 3/3 | REFUSED — graph đích hiện xuất ra là INPUT |
| T1_phi2 | Correct, 2/2 | Correct, 2/2 |
| T2_phi3 | Correct, 3/3 | Correct, 3/3 |
| T3_nested | Under, 2/3; thiếu `0x10060` | Correct, 3/3 |
| T4_phi3_affine | Correct, 3/3 | Correct, 3/3 |
| T7_unknown | NotScored | REFUSED; không suy ra một tập đích hữu hạn |

Precision/recall chỉ tính cho ground truth hữu hạn. Phân loại `Correct/Over/Under/Other/Empty` dựa trên quan hệ giữa hai tập. Với T7, `ground_truth_kind=UNKNOWN`; trường danh sách rỗng **không có nghĩa là tập đích đúng rỗng**.

T1/T2/T4 có thể đủ references nhưng vẫn báo `Too many branches` hoặc hạ High P-code thành `CALLIND`. Đây là metric decompiler khác với metric tập đích. T3 được nhận diện từ **raw BRANCHIND**, rồi đối chiếu High P-code cùng site, nên không bị mất khi decompiler fallback thành CALLIND. Không áp dụng tùy tiện cho mọi lời gọi gián tiếp.

Witness cần xem ở T3: input `(a0,a1)=(1,0)` đi đến `0x10060`. Verifier không phải emulator RISC-V đầy đủ; tính đầy đủ ở các fixture này còn dựa trên phân hoạch đường đi `a0==0`, `a1==0`, hoặc ba index hợp lệ của T0. Không suy rộng 25 lần chạy thành chứng minh cho binary tùy ý.

## 6. Thử thay đổi ngân sách

```powershell
python scripts/benchmark.py replay --version 12.1.4 --k 2 --budget 200
```

T3 phải trả `REFUSED/SET_LIMIT`, không trả hai đích rồi coi là đầy đủ. K=8 là cấu hình thử nghiệm, chưa được tối ưu. `--expect-reference` vẫn chỉ kiểm baseline, không buộc evaluator với K tùy chỉnh phải đạt 3/3.

## 7. Kiểm tra sản phẩm cũ

Xem [hướng dẫn legacy](../tools/legacy/README.md). Đây là nhóm khác với sáu binary RV32I: gồm JUnit của sản phẩm cũ, probe IR/CFG và audit các samples. Không chuyển số liệu từ probe IR hoặc sample CALL thành kết quả BRANCHIND ELF của suite mới.

## 8. Thêm edge case

1. Mô tả mệnh đề cần kiểm, đối chứng phải thành công và kết quả kỳ vọng. Ưu tiên mỗi case chỉ thay đổi một đặc điểm.
2. Với suite hiện tại, thêm construction vào generator; emitter này chỉ hỗ trợ layout đơn giản đã kiểm, không phải assembler tổng quát. Đổi ISA/memory model lớn thì tạo suite mới.
3. Dựng vào một thư mục thử nghiệm mới. Giữ đúng `jalr rd=x0`, RV32I alignment và loại raw flow. Listing chỉ để đọc.
4. Xác minh ground truth từ bytes bằng một oracle độc lập; bổ sung opcode/phân hoạch input nếu cần. Không lấy manifest do generator tự ghi làm chứng minh duy nhất.
5. Đưa ELF/listing/manifest đã được review vào suite; ghi SHA-256 và `ground_truth_kind` tường minh. Gán ID mới, không tái sử dụng ID cũ cho binary khác.
6. Chạy Ghidra pinned từ đầu, giữ raw exports và provenance; chỉ cập nhật reference sau khi review kết quả. Không sửa reference chỉ để làm test xanh.
7. Bổ sung acceptance/regression cần thiết, chạy unittest và fresh run. Cập nhật tài liệu ca thử.
8. Xuất lại CFR bằng `export-cfr`; ca unknown vẫn thuộc regression/refusal suite, không thuộc dataset chấm set equality.

Oracle của suite hiện tại, các negative check và bảng kết quả gắn với sáu case đã pin. Khi thêm case mới phải cập nhật các phần liên quan hoặc tạo suite/version mới; harness chưa phải bộ nạp tùy ý mọi chương trình RISC-V.

## 9. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Output already exists | Bỏ `--out` hoặc chọn tên mới. Không xóa kết quả tham chiếu. |
| Not a Ghidra installation | Kiểm tra thư mục có `Ghidra/application.properties`. |
| Java không tìm thấy hoặc lỗi class version | Cài/chọn JDK 21, chạy `java -version`, `javac -version`, rồi `doctor`. |
| Ghidra timeout/compilation failure | Đọc `console.log` và `script.log`; nếu máy chậm tăng timeout. Không bỏ qua case thiếu output. |
| Wrong import language | Phải là `RISCV:LE:32:default`; không dùng import raw/RV64 cho fixture này. |
| Hash mismatch | Kiểm tra file bị sửa, fixture khác version hoặc copy thiếu; không bỏ kiểm hash để tiếp tục chấm. |
| matches_published_baseline_targets=false | So version/revision, binary hash và raw refs; kết quả công cụ có thể đã thay đổi. |
| Prototype từ chối T0 | Giới hạn hiện tại của graph/evaluator, không phải chứng cứ baseline bỏ sót T0. |
| Maven/JavaFX/JUnit thiếu | Xem mục chuẩn bị dependency trong hướng dẫn legacy. |

Không cần cài CLI agent hoặc có lịch sử chat để thực hiện các bước trên.

## 10. Chuyển bộ test sang máy khác

```powershell
python scripts/package_benchmark.py
```

Script in tên ZIP mới trong `output/`, kèm manifest SHA-256 của các thành viên. Không đóng gói `.local/`, `runs/`, archive lịch sử hoặc cấu hình đường dẫn riêng máy. Người nhận giải nén, vào thư mục vừa giải nén và chạy hai lệnh quickstart trong README. Replay chỉ cần Python; fresh run vẫn cần tự cung cấp JDK/Ghidra và legacy audit vẫn cần repository cũ/cache dependency.

Gói có các tài liệu lịch sử và manifest migration để tham khảo, nhưng không có toàn bộ archive. Vì vậy lệnh `maintenance/verify_workspace.py` chỉ dành cho workspace đầy đủ, không phải điều kiện chạy benchmark của người nhận.
