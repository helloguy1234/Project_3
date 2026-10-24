# Tích hợp suite RV32I với NEAT / SUNBench25

## Phần tái sử dụng và phần riêng của dự án

Nguồn chính thức: [Program-Understanding/SUNBench25](https://github.com/Program-Understanding/SUNBench25). Đã kiểm tra code ở commit **`f169137e24c8c76595c59458e4ddcff985c2767a`**; hash các tệp liên quan ở [upstream.json](upstream.json).

SUNBench25 đi kèm framework NEAT và 100 binary **x86-64**, gồm ELF/PE. Dự án này bổ sung một suite **RV32I** riêng và tái sử dụng giao diện câu hỏi CFR, phép so sánh tập và quy trình đánh giá. Không biên dịch lại source SUNBench25 rồi giữ ground truth của binary x86-64; source không tái tạo được nguyên trạng binary đã phát hành.

Hiện đã thực hiện: xuất năm CFR + ELF, kiểm offset từ program headers, chạy validator CFR của upstream thành công và chạy native Ghidra 12.0.4/12.1.4 qua harness của dự án. **Chưa chạy toàn bộ Docker evaluation của SUNBench25** trong lượt tổ chức lại này. Đây là hai mức kiểm chứng khác nhau.

## Định dạng và quy đổi địa chỉ

CFR yêu cầu `program`, `question`, `groundtruth`, `evaluation`. `program` là đường dẫn binary tương đối với CFR; `groundtruth` là các chuỗi **file offset**, `evaluation` là `set`.

Ví dụ T3, không được nhầm hai hệ địa chỉ:

| Đại lượng | Virtual address trong Ghidra | File offset trong CFR |
|---|---|---|
| Site JALR | `0x1002c` | `0x102c` |
| Đích bị baseline bỏ sót | `0x10060` | `0x1060` |
| Hai đích còn lại | `0x10080`, `0x100a0` | `0x1080`, `0x10a0` |

Adapter tìm đúng PT_LOAD chứa instruction và tính `p_offset + (VA - p_vaddr)`. Không trừ một hằng base cho mọi ELF. Địa chỉ ngoài segment executable hoặc ngoài bytes được file bảo đảm sẽ bị từ chối.

Câu hỏi xuất ra giữ đúng mẫu dấu nháy/khoảng trắng mà `questions.json` của upstream dùng để nhận câu hỏi. Các field thêm như `architecture`, `binary_sha256`, `local_case` là metadata, không thay đổi ground truth.

T7 là regression/refusal test, **không có ground truth hữu hạn**. Nó được ghi trong `export-manifest.json.excluded`, không xuất `groundtruth: []` cho NEAT. Các refusal của công cụ ở ca ground truth hữu hạn vẫn có thể tạo kết quả Empty; điều đó khác unknown ground truth.

## Xuất bộ dữ liệu

```powershell
python scripts/benchmark.py export-cfr --out runs/my-neat-export
```

Thư mục để đưa sang framework là `runs/my-neat-export/neat/`. Nó gồm năm ELF, năm `*-cfr.json` và `export-manifest.json`; không cần copy dump/graph Ghidra cũ. Hoặc dùng các CFR đã pin, đặt cạnh ELF trong `benchmarks/rv32i-edgecases/`.

Trong `results.json` của replay/fresh run, `file_offsets` chứa ground truth và câu trả lời baseline/evaluator đã đổi cùng hệ địa chỉ. JSON này là kết quả của harness địa phương, không được quảng cáo là output native của driver NEAT.

## Đưa vào checkout upstream

Các lệnh sau là hướng dẫn cho Linux/WSL, cần Git, Bash, jq, Python và Docker hoạt động. Chúng không được chạy tự động bởi harness.

```bash
git clone https://github.com/Program-Understanding/SUNBench25.git
cd SUNBench25
git checkout f169137e24c8c76595c59458e4ddcff985c2767a
mkdir -p benchmark/rv32i-edgecases
# Thay đường dẫn nguồn bằng gói neat vừa export ở workspace của bạn.
cp /path/to/my-neat-export/neat/*.elf benchmark/rv32i-edgecases/
cp /path/to/my-neat-export/neat/*-cfr.json benchmark/rv32i-edgecases/
cd analysis
python3 validate_cfr_files
```

Validator upstream kiểm JSON, field bắt buộc và sự tồn tại của program. Nó **không chứng minh ground truth đúng**; phần ấy thuộc verifier bytes/trace của dự án và kiểm offset của adapter. Khi validator quét checkout đầy đủ, nó sẽ kiểm cả các CFR upstream, không chỉ năm CFR mới.

Driver ở commit này không nhận positional argument là thư mục dataset. Dùng `--only_cfr` để lọc các CFR có đường dẫn chứa tên suite:

```bash
cd tools/ghidra-xrefs
bash build
cd ../..
bash analyze --only_tool ghidra-xrefs --only_cfr '*rv32i-edgecases*' --timeout 120
```

Các lệnh build tool có thể tải image/dependency lớn. Chạy khi môi trường Docker đã được chuẩn bị; không cần build tất cả tool chỉ để kiểm suite nhỏ.

## Khác biệt phiên bản và kiến trúc phải kiểm

Dockerfile Ghidra upstream tại commit trên dùng **Ghidra 11.2**, còn báo cáo của dự án đo **12.0.4 và 12.1.4**. Vì vậy chạy stock container không tái lập nguyên trạng baseline trong báo cáo. Tên version wrapper trong `questions.json` cũng không phải version Ghidra bên trong container.

Để so trực tiếp, cần một integration tool/container riêng với đúng Ghidra pinned, ghi lại Dockerfile/image digest và đối chiếu processor `RISCV:LE:32:default`, compiler spec `gcc`, cách import và thời điểm lấy reference. Đây chưa phải hạng mục đã hoàn thành. Native harness hiện tại đã cố định các tham số đó và lưu argv/properties/log cho mỗi lần chạy.

README upstream nhắc tới script override theo CFR, nhưng không dựa vào mô tả đó để giả định mọi chức năng đã tồn tại trong driver pin. Hướng dẫn ở đây dùng các option đã đối chiếu trực tiếp với `analysis/analyze`.

## Thêm suite khác về sau

Giữ binary và CFR cùng nhau, khóa hash, xác minh ground truth theo đúng binary và đổi VA bằng loader mapping. Phân tách câu hỏi jump/call/return; không trộn unknown target set với tập rỗng. Suite compiler-generated hoặc ISA khác nên có thư mục/version riêng để không làm đổi bộ phản ví dụ hiện tại.
