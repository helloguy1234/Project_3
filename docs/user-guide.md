# Hướng dẫn sử dụng chi tiết

Tài liệu này giải thích cơ chế vận hành 5 lượt trên tệp nhị phân RV32I/RV32C, cách cấu hình cờ dòng lệnh và cách đọc kết quả từ log hoặc báo cáo JSON của `RV32IBPARecoveryPlugin.java`.

## 1. Quy trình xử lý 5 lượt (Pass A → E)

Khi chạy trên một tệp ELF32 đã qua bước phân tích mặc định của Ghidra, công cụ thực thi tuần tự 5 lượt xử lý để vừa tận dụng tối đa khả năng có sẵn của Ghidra, vừa cô lập an toàn các điểm nhảy tồn đọng:

```mermaid
flowchart LR
    A["Pass A\nGhi nhận hiện trạng\n& giữ bảng sạch"] --> B["Pass B\nGiải mã bù vùng .text\ntìm điểm nhảy mồ côi"]
    B --> C["Pass C\nDựng khung hàm &\nlập mốc biên kép"]
    C --> D["Pass D\nDịch ngược lại &\nkiểm duyệt biên hàm"]
    D --> E["Pass E\nBộ giải 3 chặng &\nkiểm chứng lần 2"]
```

- **Pass A (Ghi nhận hiện trạng mặc định):** Quét toàn bộ lệnh đã giải mã để tìm các lệnh nhảy gián tiếp (`BRANCHIND`), tự động loại bỏ cặp lệnh nhảy trực tiếp tương đối theo PC (`auipc` + `jalr zero`). Với các điểm nhảy mà Ghidra mặc định đã phục hồi bảng nhảy đầy đủ và không còn cảnh báo dịch ngược, công cụ đánh dấu giữ nguyên (`SKIPPED_BASELINE_CLEAN`) và không ghi đè.
- **Pass B (Giải mã bù trên `.text`):** Trên tệp nhị phân đã lược bỏ ký hiệu, các khối lệnh phía sau một điểm nhảy chưa giải thường bị bỏ trống chưa giải mã. Công cụ rà các vùng byte chưa định nghĩa trong phân đoạn thực thi, lọc bỏ đệm 0 (`0x0000`) hoặc mã lệnh không hợp lệ theo căn chỉnh RV32I (4 byte) / RV32C (2 byte), rồi giải mã bù để phát hiện thêm các điểm nhảy mồ côi.
- **Pass C (Dựng khung hàm & lập mốc biên kép):** Dò ngược từ các điểm nhảy mồ côi chưa thuộc hàm nào để ghép vào thân hàm liền kề hoặc dựng hàm mới. Sau đó, công cụ dựng chỉ mục **mốc biên kép** một lần duy nhất cho toàn chương trình: tập mốc đầu hàm trên `.text` (phân biệt giữa tập hợp ranh giới suy luận và tập mốc chứng minh trực tiếp từ lệnh gọi `JAL`/`C.JAL`/`AUIPC+JALR`) và tập mốc dữ liệu trên `.rodata`.
- **Pass D (Dịch ngược lại & kiểm duyệt biên hàm):** Xóa bộ đệm dịch ngược và để Ghidra mặc định chạy lại trên các hàm vừa được bổ sung hạ tầng.
  - Ở chế độ `--mode=infra-only`, công cụ dừng tại đây và ghi nhận các điểm nhảy còn tồn đọng.
  - Ở chế độ `--mode=full`, mọi bảng nhảy mới do Ghidra dựng ra sau Pass B/C đều phải đi qua cửa kiểm duyệt ranh giới hàm dựa trên tập mốc gọi trực tiếp. Nếu bảng nhảy có đích lọt ra ngoài biên hàm hiện tại (cạnh điều khiển sai lệch xuyên biên hàm), kết quả đó bị bác bỏ và chuyển sang Pass E.
- **Pass E (Bộ giải kết hợp ba chặng & kiểm chứng lần 2):** Chạy trên các điểm nhảy còn tồn đọng (kể cả điểm nhảy mồ côi chưa có khung hàm):
  1. Ưu tiên trích xuất đồ thị luồng dữ liệu bậc cao (**High P-code SSA**). Nếu không dựng được hoặc gặp nút bị cắt cụt/chưa hỗ trợ (trừ hai lỗi dừng cứng là `SET_LIMIT` và `UNSAFE_MEMORY_LOAD`), công cụ tự động thử lại bằng đồ thị **Raw P-code**.
  2. Chạy đánh giá tập hữu hạn chính xác trước; khi nhánh chỉ số gặp biến động nhưng gốc con trỏ nằm chắc chắn trong `.rodata`, chuyển sang quét bảng có kiểm soát biên bằng bộ dò biên ba tầng (lệnh chặn cục bộ `bltu`/`bgeu`, mốc `.rodata`, và ranh giới hàm trên `.text`).
  3. Khi thu hồi thành công, công cụ giải mã các nhánh đích mới lộ ra, ghi tham chiếu `COMPUTED_JUMP`, ghi đè bảng nhảy, sửa lại thân hàm, rồi dịch ngược lại lần 2 để xác nhận cảnh báo đã biến mất.

## 2. Cấu hình cờ dòng lệnh

Truyền tham số ngay sau tên kịch bản trong `analyzeHeadless -postScript RV32IBPARecoveryPlugin.java ...`. Mọi tham số có giá trị đều dùng cú pháp `key=value`:

| Cờ dòng lệnh | Mặc định | Ý nghĩa |
|---|---|---|
| `--mode=full` | Có | Chạy đủ Pass A → E, gồm kiểm duyệt biên hàm tại Pass D và bộ giải kết hợp ba chặng tại Pass E. |
| `--mode=infra-only` | Không | Chỉ chạy Pass A → D (giải mã bù và dựng khung hàm mồ côi), không kiểm duyệt chặt bảng mới và không chạy bộ giải Pass E. Dùng để tách riêng đóng góp của hạ tầng khỏi thuật toán giải. |
| `--audit-clean-tables` | Tắt | Bật lượt kiểm duyệt **chỉ đọc** trên các bảng nhảy mà Ghidra mặc định đã đánh dấu sạch ở Pass A, báo cáo các cạnh có dấu hiệu vượt biên hàm mà không chỉnh sửa chương trình. |
| `--json-out=<path>` | Không xuất | Ghi báo cáo định lượng dạng JSON (tự động tạo thư mục cha nếu chưa tồn tại). |

## 3. Hành động theo từng điểm nhảy và mã từ chối an toàn

### Trạng thái hành động (`action`) trong báo cáo

| Giá trị `action` | Ý nghĩa |
|---|---|
| `SKIPPED_BASELINE_CLEAN` | Ghidra mặc định đã phục hồi sạch từ Pass A; giữ nguyên không can thiệp. |
| `CLEANED_BY_INFRA` | Điểm nhảy trở nên sạch sau Pass B/C (và vượt qua cửa kiểm duyệt biên hàm nếu chạy `--mode=full`). |
| `RECOVERED_BY_SOLVER` | Bộ giải Pass E thu hồi thành công tập đích và ghi đè bảng nhảy vào Ghidra. |
| `REFUSED_BY_SOLVER` | Bộ giải từ chối an toàn; xem trường `reason` để biết nguyên nhân chính xác. |
| `INFRA_ONLY_RESIDUAL` | Điểm nhảy còn tồn đọng khi chạy ở chế độ `--mode=infra-only`. |
| `NO_FUNCTION` | Không thể dựng khung hàm và cũng không dựng được đồ thị Raw P-code để giải. |
| `NO_HIGH_PCODE` | Hàm dịch ngược thất bại hoặc không thấy phép toán nhảy gián tiếp, đồng thời không dựng được đồ thị Raw P-code dự phòng. |
| `OVERRIDE_FAILED` | Bộ giải tìm được tập đích nhưng gặp lỗi khi ghi giao dịch vào cơ sở dữ liệu Ghidra. |

### Mã lý do (`reason`) khi từ chối hoặc không thể giải

Khi bộ giải từ chối an toàn (`REFUSED_BY_SOLVER`) hoặc bước điều phối chưa thể dựng đồ thị/khung hàm (`NO_HIGH_PCODE`, `NO_FUNCTION`, `INFRA_ONLY_RESIDUAL`), trường `reason` ghi rõ ràng buộc an toàn hay điều kiện biên đã kích hoạt:

| Mã `reason` | Nguyên nhân & ý nghĩa |
|---|---|
| `UNSAFE_MEMORY_LOAD` | Biểu thức đích nhảy đọc từ vùng RAM có quyền ghi (`.data`/`.bss`), vùng chưa khởi tạo, hoặc không tìm thấy gốc con trỏ hợp lệ trong `.rodata`. |
| `SET_LIMIT` | Kích thước tập giá trị trung gian vượt ngưỡng cho phép ($K_\phi = 8$ với nhánh gộp `MULTIEQUAL` hoặc $K_{\text{table}} = 256$ với bảng nhảy). |
| `CROSS_FUNCTION_TARGET` | Đích nhảy đọc từ bảng có lệnh chặn cục bộ nằm ngoài khoảng ranh giới hàm hiện tại `[prevFuncEntry, nextFuncEntry)`. |
| `INVALID_TABLE_TARGET` | Đích nhảy đọc từ bảng có lệnh chặn cục bộ không thẳng hàng lệnh RV32 hoặc rơi ngoài phân đoạn mã thực thi `.text`. |
| `EMPTY_OR_DEGENERATE_TABLE` | Quét bảng `.rodata` không thu đủ số đích tối thiểu (tối thiểu 1 đích nếu có lệnh chặn cục bộ, 2 đích nếu không có). |
| `STAGE3_MULTI_DYNAMIC` | Biểu thức tính địa chỉ đích sau khi đọc bảng chứa từ hai ẩn động độc lập trở lên (ví dụ mẫu nhảy tính toán động phức tạp). |
| `RV32_ALIGNMENT` | Địa chỉ đọc bảng hoặc địa chỉ đích nhảy vi phạm căn chỉnh bộ nhớ/lệnh máy (2 byte với RV32C, 4 byte với RV32I thuần). |
| `UNSUPPORTED_LOAD_SIZE` | Kích thước đọc phần tử bảng không thuộc tập `{1, 2, 4}` byte. |
| `UNSUPPORTED_INPUT` / `UNSUPPORTED_<OP>` | Gặp đầu vào ngoài hàm (tham số hàm, con trỏ hàm truyền vào, tail-call) hoặc phép toán P-code không nằm trong tập hỗ trợ. |
| `CYCLE` | Đồ thị phụ thuộc dữ liệu có vòng lặp chưa hội tụ trong bước tính tập hữu hạn. |
| `BUDGET` | Vượt ngân sách duyệt nút (`200` nút) hoặc độ sâu đệ quy tối đa (`100`). |
| `EMPTY_NO_REACHABILITY_PROOF` | Nút gộp nhánh rỗng hoặc không có giá trị khả đạt để chứng minh. |
| `DECOMPILE_FAILED` / `NO_BRANCHIND_OP` / `NO_FUNCTION` | *(Cấp điều phối)* Ghidra không dịch ngược được hàm, không khớp được phép toán `BRANCHIND`, hoặc không dựng được khung hàm lẫn đồ thị Raw P-code dự phòng (gắn cùng `NO_HIGH_PCODE`, `NO_FUNCTION` hoặc `INFRA_ONLY_RESIDUAL`). |

## 4. Cách đọc log và báo cáo JSON (`--json-out`)

### Đọc nhanh log console (`[RV32I-BPA]`)

Các thẻ tiền tố giúp lọc nhanh kết quả chạy trên terminal:

- `[SKIP]`: Bảng nhảy sạch từ Ghidra mặc định, được giữ nguyên.
- `[INFRA-CLEAN]` / `[INFRA-REJECTED]`: Điểm nhảy sạch sau Pass B/C được chấp nhận, hoặc bị bác bỏ do phát hiện cạnh vượt biên hàm và chuyển sang bộ giải.
- `[RECOVERED]` / `[REFUSED]`: Kết quả cuối cùng của bộ giải kèm nguồn đồ thị (`high_pcode` hoặc `raw_pcode`), số nút đã duyệt và thời gian thực thi.
- `[VERIFIED]` / `[WARNING]`: Kết quả kiểm chứng dịch ngược lần 2 sau khi ghi đè bảng nhảy.
- `[AUDIT-WARN]`: Cảnh báo cạnh vượt biên hàm từ cờ `--audit-clean-tables`.

### Cấu trúc báo cáo JSON

```json
{
  "program": "T3_nested.elf",
  "mode": "full",
  "alignment": 4,
  "baseline_clean_sites_skipped": 0,
  "orphan_instructions_disassembled": 0,
  "orphan_sites_disassembled": 0,
  "orphan_functions_created": 0,
  "sites_cleaned_by_infra_only": 0,
  "residual_non_clean_sites": 1,
  "sites_recovered_by_solver": 1,
  "total_elapsed_ms": 420,
  "audit_clean_tables": false,
  "clean_tables_audited": 0,
  "clean_tables_with_cross_function_edges": 0,
  "sites": [
    {
      "address": "0x1002c",
      "source": "baseline",
      "ghidra_clean_before": false,
      "ghidra_clean_after": true,
      "action": "RECOVERED_BY_SOLVER",
      "targets": ["0x10060", "0x10080", "0x100a0"],
      "reason": null,
      "graph_source": "high_pcode",
      "elapsed_ms": 12
    }
  ],
  "clean_table_audits": []
}
```

- **Nhóm bộ đếm tổng hợp (cấp gốc):** Tóm tắt số điểm nhảy sạch mặc định, số lệnh/điểm nhảy/hàm mồ côi được phục hồi ở Pass B–C, số điểm nhảy giải được ở Pass D và Pass E, cùng tổng thời gian (`total_elapsed_ms`).
- **Mảng `sites`:** Chi tiết từng điểm nhảy gồm nguồn phát hiện (`baseline`, `orphan_unframed`, `orphan_disassembled`), trạng thái sạch trước/sau (`ghidra_clean_before`, `ghidra_clean_after`), hành động (`action`), danh sách đích nhảy (`targets`), mã từ chối (`reason`), và nguồn đồ thị (`graph_source`).
- **Mảng `clean_table_audits`:** Chỉ có dữ liệu khi bật `--audit-clean-tables`, ghi rõ biên hàm ước lượng (`prev_func_entry`, `next_func_entry`) và danh sách đích vi phạm (`cross_function_targets`).

---

Xem thêm: [Trang chủ (README)](../README.md) · [Tài liệu phát triển & Kiến trúc](README.md)
