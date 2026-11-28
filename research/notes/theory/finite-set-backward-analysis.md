# Nền tảng Lý thuyết: Phân tích Tập giá trị Hữu hạn Cục bộ (`Finite-Set Backward Evaluator`)

> Tài liệu giải thích nguồn gốc lý thuyết, cơ chế hoạt động trong mã nguồn ([finite_set.py](../../../project/src/riscv_recovery/finite_set.py), [RV32IBPARecoveryPlugin.java](../../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java)), cách phân biệt với VSA / SJA / BPA, và vai trò của thuật toán khi mở rộng sang Hướng A.

## 1. Bản chất trực quan trong một câu

Hiểu ngắn gọn nhất, thuật toán `finite_set` của đồ án là một dạng **phân tích tập giá trị cục bộ lưu danh sách các con số rời rạc** (chặn tối đa $K$ phần tử) thay vì ép chúng về **một đoạn liền có bước nhảy đều** như VSA truyền thống hay lớp `CircleRange` của Ghidra.

Ví dụ một thanh ghi đích có thể nhận 3 địa chỉ lệch bước nhau là `{0x10060, 0x10064, 0x100a0}`:
- **Kiểu khoanh đoạn (`CircleRange` / VSA truyền thống):** phải nối thành một khoảng từ `0x10060` đến `0x100a0`, vô tình ôm thêm hàng chục địa chỉ rác nằm xen giữa, hoặc mất cận rồi bung ra toàn bộ `[0..2^32 - 1]`.
- **Kiểu tập hữu hạn rời rạc (`finite_set`):** giữ nguyên tập hợp đúng 3 con số `{0x10060, 0x10064, 0x100a0}` nên không sinh thêm đích giả dù khoảng cách giữa các nhãn nhảy cóc thế nào.

## 2. Nguồn gốc học thuật (Ghép từ 3 mảnh kinh điển)

Thuật toán này **không lấy từ SJA (ISSTA 2024)** mà được lắp ghép từ ba nền tảng kinh điển đã trích dẫn trong [Danh_sach_tai_lieu_tham_khao.bib](../../reports/DoAn_Report/Danh_sach_tai_lieu_tham_khao.bib) và Mục 3.6, 3.7 của [3_Cong_nghe.tex](../../reports/DoAn_Report/Chuong/3_Cong_nghe.tex):

1. **Miền tập con rời rạc có chặn kích thước $K$ (`k-set abstract domain`, tham chiếu từ bộ phân tích Frama-C Eva 2020):**
   Biểu diễn tập giá trị tại mỗi biến bằng dàn bán thứ tự $\mathcal{D}_{target} = \mathcal{P}_{\le K}(\text{Addr}) \cup \{\top, \bot\}$. Khi số lượng giá trị vượt quá ngưỡng $K$ (hiện đặt $K = 8$), bộ giải đẩy ngay lên trạng thái bất định $\top$ và báo từ chối (`SET_LIMIT`) thay vì nới rộng thành khoảng.
2. **Duyệt lát cắt ngược trên đồ thị SSA (`Cytron et al., 1991` và `Cifuentes & Van Emmerik, 2001`):**
   Xuất phát từ biến đích tại lệnh nhảy gián tiếp (`BRANCHIND`), thuật toán đi ngược theo liên kết định nghĩa biến (`getDef()`) trong phạm vi một hàm đơn lẻ. Gặp nút gộp nhánh `MULTIEQUAL` ($\phi$-node, nơi nhiều luồng `if-else` chập lại) thì lấy phép hợp tập hợp ($\cup$); gặp phép toán số học như `INT_ADD` thì ghép từng cặp phần tử của hai nhánh đầu vào để tính kết quả cụ thể.
3. **Chốt chặn vùng nhớ bất biến (`BlockMemory`, kế thừa từ `CompCert 2008` và `BPA NDSS 2021`):**
   Phân tách bộ nhớ thành các vùng độc lập, chỉ cho phép toán tử đọc bộ nhớ (`LOAD`) lấy giá trị từ phân đoạn hằng chỉ đọc `.rodata` (không có cờ ghi `PF_W`), và từ chối ngay lập tức nếu con trỏ trỏ sang vùng dữ liệu ghi được như `.data`, stack hay heap (`UNSAFE_MEMORY_LOAD`).

## 3. Phân biệt với VSA truyền thống, Ghidra, SJA và BPA

Bảng dưới đây đặt 5 hướng tiếp cận cạnh nhau để tránh nhầm lẫn khi đọc tài liệu hoặc trả lời hội đồng:

| Phương pháp | Cách lưu giá trị của biến | Chiều và phạm vi chạy | Xử lý khi gặp vòng lặp / vượt ngưỡng |
|---|---|---|---|
| **VSA gốc** (Balakrishnan & Reps, 2004) | Đoạn có bước nhảy đều (`strided interval`: `s[l, u]`) theo từng vùng nhớ | Chạy xuôi từ đầu chương trình, xuyên qua mọi hàm | Dùng toán tử nới rộng khoảng (`widening`), dễ phình ra cả vùng nhớ $\top$ |
| **`JumpBasic` / `JumpBasic2`** (Ghidra C++) | Khoảng xoay vòng `CircleRange` kết hợp khớp mẫu cây phẳng ($\le 2$ đầu vào ở $\phi$-node) | Cục bộ 1 điểm nhảy trong Decompiler | Quá `1024` nhánh hoặc lệch mẫu 2 nhánh là báo `Too many branches`, hạ cấp thành `CALLIND` |
| **SJA** (Nguyen et al., ISSTA 2024) | Giữ nguyên cây công thức đại số (`Base + Index * Scale`) và gom các biến bằng nhau vào *lớp tương đương* | Liên hàm, lặp điểm bất động đan xen giải mã lệnh | Truyền hai chiều điều kiện chặn biên (như `if (idx < 5)`) cho cả lớp tương đương |
| **BPA gốc** (Kim et al., NDSS 2021) | Bỏ hẳn phần độ lệch số học (`offset`), chỉ giữ tên khối nhớ (`block ID`) | Toàn chương trình bằng động cơ suy diễn Datalog | Gom chung mọi con trỏ hàm nằm trong cùng một khối nhớ |
| **`finite_set` của đồ án** | Tập hợp liệt kê rời rạc tối đa $K$ con số cụ thể ($\{a_1, a_2, \dots, a_m\}, m \le K$) | Truy ngược cục bộ từ 1 điểm nhảy trong 1 hàm (vài mili-giây) | Chủ động dừng và từ chối minh bạch (`REFUSED`) |

**Lưu ý cách gọi tên khi bảo vệ đồ án:**
Khi tự nhẩm để hiểu bản chất thì coi nó là *"VSA lưu tập rời rạc thay vì khoanh đoạn"* là rất sát. Tuy nhiên, khi trình bày trước hội đồng, các thầy thường mặc định chữ "VSA" đứng một mình là thuật toán chạy xuôi toàn cục dùng `strided-interval` của Balakrishnan & Reps (2004). Vì vậy, gọi đầy đủ là **"phân tích tập giá trị hữu hạn cục bộ duyệt ngược trên SSA"** sẽ chặt chẽ và tránh bị bắt bẻ thuật ngữ (`DE-02`).

## 4. Cơ chế chạy từng bước qua ví dụ `T3_nested`

Trong phản ví dụ `T3_nested`, cây biểu thức High P-code SSA tại thanh ghi nhảy `t0` có dạng:

```text
t0 = MULTIEQUAL(
        INT_ADD(MULTIEQUAL(0x7c, 0x5c), 0x10004),
        PTRSUB(0, 0x100a0)
     )
```

Hàm `visit()` trong [finite_set.py](../../../project/src/riscv_recovery/finite_set.py) đệ quy từ gốc `t0` xuống lá rồi tính ngược lên qua 4 bước:
1. Nhánh con thứ nhất gặp `MULTIEQUAL(0x7c, 0x5c)` trả về tập 2 số `{0x5c, 0x7c}`.
2. Đi qua `INT_ADD(..., 0x10004)`, bộ giải cộng từng phần tử với `0x10004` thu được `{0x10060, 0x10080}`.
3. Nhánh con thứ hai `PTRSUB(0, 0x100a0)` trả về `{0x100a0}`.
4. Nút `MULTIEQUAL` ngoài cùng hợp hai nhánh lại thành `{0x10060, 0x10080, 0x100a0}`, kiểm tra cả 3 số đều chia hết cho bước căn chỉnh lệnh (4 byte trên RV32I, 2 byte trên RV32C) rồi trả kết quả `FINITE_UNDER_MODEL`.

Nếu trong lúc đi ngược gặp một trong 6 tình huống không an toàn sau, hàm ném ngoại lệ `Refuse` ngay lập tức:
- `CYCLE`: gặp chu trình lặp lại nút đang duyệt (vòng lặp biến đổi địa chỉ).
- `BUDGET`: tổng số nút ghé thăm vượt `200` hoặc độ sâu vượt `100`.
- `SET_LIMIT`: hợp nhánh hoặc nhân tổ hợp làm kích thước tập vượt quá $K$.
- `UNSUPPORTED_INPUT` / `UNSUPPORTED_<OP>`: đụng tham số hàm truyền từ ngoài vào (`a0..a7`), kết quả trả về từ `CALL`, alias bộ nhớ `INDIRECT`, hoặc toán tử chưa hỗ trợ.
- `UNSAFE_MEMORY_LOAD`: lệnh `LOAD` đọc ngoài vùng `.rodata` chỉ đọc.
- `RV32_ALIGNMENT`: địa chỉ tính ra bị lẻ byte, sai quy tắc căn chỉnh lệnh.

## 5. Vị trí của thuật toán khi nâng cấp sang Hướng A (`T-20261128-01`)

Khảo sát thực nghiệm `full-v1` (xem Phần 4 trong [project-synthesis.md](../architecture/project-synthesis.md)) cho thấy nếu dùng độc một vòng duyệt `finite_set` xuyên từ lệnh nhảy về tận nguồn biến chỉ số `idx` của câu lệnh `switch`, thuật toán luôn vướng tham số ngoài, lời gọi hàm, vòng lặp hoặc vượt ngưỡng $K=8$.

Khi nâng cấp sang **Mô hình ghép 3 chặng** ở Hướng A, thuật toán `finite_set` đảm nhận hai vai trò rõ ràng:
- **Chế độ không qua bảng nhớ:** giữ nguyên vòng duyệt tập hữu hạn với `K_phi = 8` để giải gọn các cấu trúc rẽ nhánh gán hằng và cộng bù trừ như `T1..T4`, `T3_nested`, `C1_nested_switch`.
- **Chế độ có bảng nhảy `.rodata` (Lớp `0+1`):** sau khi tầng BPA cắt đứt phần tính chỉ số động ở Chặng 1 và quét tuyến tính khối bảng `.rodata` ở Chặng 2 (với ngưỡng bảng `K_table = 128`, đọc phần tử `1/2/4` byte), thuật toán `finite_set` đóng vai trò **Chặng 3** tính chính xác biểu thức địa chỉ lệnh (`anchor + sext(off)` và hợp nhánh `MULTIEQUAL`) để ra tập địa chỉ đích cuối cùng.
