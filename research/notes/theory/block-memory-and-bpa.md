# Nền tảng Lý thuyết: Mô hình Bộ nhớ Khối (CompCert) và Phân tích Điểm trỏ BPA

> **Ghi chú nguồn:** Tài liệu tổng hợp kiến thức lý thuyết được chuẩn hóa từ ghi chú gốc `mô.txt` (bản nháp gốc được lưu trữ tại [research/archive/superseded-notes/mô.txt](../../archive/superseded-notes/mô.txt)).

---

## 1. Mô hình bộ nhớ phẳng (Flat Memory Model)

Trong mô hình phẳng (cách tổ chức phần cứng RAM vật lý):
- Không gian địa chỉ là một mảng byte tuyến tính trải dài từ $0$ đến $2^{32}-1$ (với kiến trúc 32-bit).
- Con trỏ đơn thuần là một số nguyên biểu diễn chỉ số offset trên mảng byte này.

**Hệ quả đối với phân tích tĩnh:**
- Hai con trỏ $p_1$ và $p_2$ có thể trỏ gối lên nhau hoặc trỏ sang nhau tùy thuộc vào phép toán số học cộng/trừ offset: $p' = p + \text{offset}$.
- Bộ phân tích buộc phải tính toán và duy trì chính xác từng giá trị offset để biết con trỏ đang trỏ vào đâu.

---

## 2. Giới hạn của Phân tích Tập giá trị (VSA) trên Mô hình Phẳng

Thuật toán VSA (Balakrishnan & Reps, CC 2004) cố gắng chia bộ nhớ thành các vùng (vùng trừu tượng `a-loc`). Tuy nhiên, do nền tảng là mô hình phẳng:
1. Các vùng `a-loc` nằm kề nhau trên cùng không gian số học; con trỏ tại một `a-loc` có thể tràn sang `a-loc` khác khi thực hiện phép cộng con trỏ.
2. Khi gặp các biểu thức tính offset phức tạp hoặc phụ thuộc đầu vào người dùng, để bảo đảm tính đúng (soundness), toán tử nới rộng (widening) buộc phải mở rộng miền giá trị ra toàn bộ không gian số học $\top = [0, 2^{32}-1]$.
3. Kết quả là tập giá trị bị bùng nổ, làm tê liệt khả năng thu hẹp đích nhảy trong các công cụ dịch ngược thời gian thực.

---

## 3. Mô hình Bộ nhớ Khối (CompCert Block Memory Model)

*Tham khảo chính:* Xavier Leroy and Sandrine Blazy, *"Formal verification of a C-like memory model and its uses for verifying program transformations"*, Journal of Automated Reasoning, vol. 41, no. 1, pp. 1–31, 2008.

**Nguyên lý cốt lõi:**
- Không gian bộ nhớ được mô hình hóa thành tập hợp các **khối rời rạc** (blocks), ký hiệu $b \in \text{block}$.
- Mỗi biến toàn cục, mỗi khung stack cục bộ của một hàm, hoặc mỗi vùng cấp phát heap động là một khối độc lập.
- Con trỏ được biểu diễn dưới dạng cặp có cấu trúc: $(b, \text{offset})$.
- **Tiên đề bảo toàn:** Các phép toán số học con trỏ hợp lệ trong ngôn ngữ C chỉ di chuyển con trỏ bên trong cùng một khối $b$. Một con trỏ trỏ vào khối $b$ không thể hợp lệ trỏ sang khối $b' \ne b$ thông qua phép cộng offset.

---

## 4. Thuật toán BPA (Block-based Points-to Analysis, NDSS 2021)

*Tham khảo chính:* Sun Hyoung Kim, Cong Sun, Dongrui Zeng, Gang Tan, *"Refining Indirect Call Targets at the Binary Level"*, in Proceedings of the Network and Distributed System Security Symposium (NDSS), 2021. Bản PDF lưu tại [research/references/papers/BPA_NDSS21.pdf](../../references/papers/BPA_NDSS21.pdf).

**Cách BPA khai thác Block Model:**
- BPA giải bài toán phục hồi lời gọi hàm gián tiếp `CALLIND` (và `tail-call`) trên toàn bộ tệp nhị phân x86 đã strip để bảo vệ CFI. *(Lưu ý từ Mục IV-C tr. 5 và Mục VI-E tr. 11 của bài báo gốc: BPA **không** dùng bộ phân block toàn cục cho bảng nhảy `switch` nội hàm, mà tách riêng `table-jumps` ra giải trước bằng bộ heuristic dò bảng nhảy truyền thống ngay ở khâu tiền xử lý).*
- Nhận thức rằng tính toán chi tiết offset dẫn đến bùng nổ trạng thái, BPA **loại bỏ hoàn toàn biến đổi số học offset bên trong khối**.
- Mọi địa chỉ $p + \text{offset}$ trỏ vào khối $b_1$ đều được trừu tượng hóa về chung định danh khối $b_1$.
- Toàn bộ con trỏ và đích hàm trong cùng một khối được gom chung vào tập đích tiềm năng của khối đó, chuyển bài toán sang động cơ quan hệ Datalog (Soufflé).

---

## 5. Diễn giải Trực quan Cơ chế Phân Block Vùng nhớ Toàn cục của BPA (Kèm Q&A)

Phần này diễn giải chi tiết Mục V-B (*Global memory region partitioning*, tr. 6–7 trong [BPA_NDSS21.pdf](../../references/papers/BPA_NDSS21.pdf)) qua sơ đồ ô nhớ trực quan để thấy rõ BPA tự kẻ ranh giới khối trên tệp nhị phân đã `strip` bằng cách nào.

### 5.1. Bài toán thực tế trên dải nhớ phẳng lì đã `strip`
Giả sử trong mã C, lập trình viên khai báo 3 đối tượng nối đuôi nhau trong phân đoạn chỉ đọc `.rodata`:
1. Mảng 3 con trỏ hàm xử lý menu: `menu[3] = { &mo_file, &luu_file, &thoat }` (`0x2000`..`0x200B`, mỗi ô 4 byte).
2. Chuỗi hằng ký tự `"OK\0\0"` (`0x200C`, giá trị số `0x00004B4F`).
3. Mảng 2 con trỏ hàm mạng: `net[2] = { &ket_noi, &ngat_mang }` (`0x2010`..`0x2017`).

Sau khi biên dịch và `strip`, tên mảng và kích thước `[3]`, `[2]` biến mất hoàn toàn; `.rodata` chỉ còn là một dải số phẳng lì:

```text
Địa chỉ:  0x2000      0x2004      0x2008      0x200C      0x2010      0x2014
Giá trị:  [&mo_file]  [&luu_file] [&thoat]    ["OK\0\0"]  [&ket_noi]  [&ngat_mang]
```

Khi gặp lệnh gọi hàm `eax = Mem[0x2000 + k * 4]; call eax` (với `k` do người dùng nhập lúc chạy nên không tính ra số cụ thể được), muốn áp dụng tiên đề CompCert (*"cộng `k * 4` từ `0x2000` chỉ được chạy trong mảng `menu`"*), BPA buộc phải tự dựng lại vạch ngăn giữa các mảng qua **3 bước: Cắm cọc — Nhổ cọc — Rây qua sàng đầu hàm**.

### 5.2. Ba bước tự kẻ "hộp" (phân block) của BPA

#### Bước 1: Cắm cọc đầu khối nhìn ngược từ `.text` sang `.rodata` (`PAB` — *Pointer-Arithmetic-Base*)
Vì nhìn thẳng vào `.rodata` không thấy vạch ngăn, BPA quét toàn bộ các lệnh máy trong `.text` để tìm những hằng số địa chỉ toàn cục được chương trình dùng làm mốc gốc ở 2 dạng:
- *(i)* Đi kèm phép cộng thanh ghi chỉ số (`addr + reg` hoặc `addr + reg * scale`) — ví dụ `Mem[0x2000 + k * 4]` cắm cọc ở **`0x2000`**, và `Mem[0x2010 + m * 4]` cắm cọc ở **`0x2010`**.
- *(ii)* Nạp hằng địa chỉ vào thanh ghi hoặc ô nhớ — ví dụ `a0 = 0x200C; call printf` cắm cọc ở **`0x200C`**. *(Nếu một địa chỉ hằng chỉ được đọc trực tiếp cố định kiểu `Mem[0x2018]` không kèm phép tính chỉ số, BPA tách riêng thành ô nhỏ `memory chunk`; nhưng hễ truy cập qua chỉ số `addr + reg * scale` thì BPA bỏ qua `chunk` và đọc cả `block` bao ngoài).*

Nhờ 3 cây cọc `0x2000`, `0x200C`, `0x2010`, dải nhớ tự động chia thành 3 khối vừa khít:

```text
        Cọc 1                               Cọc 2       Cọc 3
          ▼                                   ▼           ▼
Địa chỉ:  | 0x2000      0x2004      0x2008    | 0x200C    | 0x2010      0x2014      |
Giá trị:  | [&mo_file]  [&luu_file] [&thoat]  | ["OK\0\0"]| [&ket_noi]  [&ngat_mang]|
          └────────── Block 1 (menu) ─────────┘─ Block 2 ─┴───── Block 3 (net) ─────┘
```

#### Bước 2: Nhổ bớt "cọc cắm nhầm" vào giữa một mảng `struct`
Bước 1 sẽ bị cắt vụn sai nếu gặp **mảng các `struct`** (ví dụ `445.gobmk` ở Hình 4–5 bài báo gốc). Giả sử mảng `rules[3]` có mỗi phần tử dài 8 byte gồm `{ con_trỏ_hàm (4B), biến_cờ (4B) }`:

```text
          rules[0]              rules[1]              rules[2]
Địa chỉ:  0x3000    0x3004      0x3008    0x300C      0x3010    0x3014
Giá trị:  [&ham_1]  [co_1]      [&ham_2]  [co_2]      [&ham_3]  [co_3]
```

Trong vòng lặp `for (i...)`, trình biên dịch sinh 2 lệnh đọc riêng: `Mem[0x3000 + i * 8]` (cắm cọc ở `0x3000`) và `Mem[0x3004 + i * 8]` (cắm thêm cọc ở `0x3004`). Nếu giữ cọc `0x3004`, `Block 1` bị chặt đứt chỉ còn `[0x3000..0x3003]` (`&ham_1`), làm rơi mất `&ham_2` và `&ham_3` sang block sau (thiếu đích — *unsound*).

Vì vậy ở Bước 2, BPA ước lượng khoảng địa chỉ tối thiểu mà mỗi cọc quét qua (thấy trong vòng lặp thì đoán `i` chạy ít nhất `0, 1` $\rightarrow$ `0x3000 + i*8` phủ tối thiểu `[0x3000..0x300F]`). Vì `0x3004` nằm lọt thỏm bên trong `[0x3000..0x300F]`, BPA hiểu `0x3004` chỉ là trường con của `struct` nên **nhổ bỏ cọc `0x3004`**, chấp nhận gộp thô thành một block lớn để giữ tính bao trùm (*soundness*).

#### Bước 3: "Vơ cả hộp rồi rây qua sàng danh bạ đầu hàm (`AT`)"
Khi giải `call Mem[0x3000 + i * 8]`, BPA bỏ qua `+ i * 8`, vơ toàn bộ giá trị trong hộp `0x3000..0x3017` (`{ &ham_1, co_1, &ham_2, co_2, &ham_3, co_3 }`), rồi đổ qua một **cái sàng lọc cuối cùng**: đối chiếu với tập **`AT` (*Address-Taken functions*)** — danh sách các địa chỉ bắt đầu của hàm thật sự từng xuất hiện như hằng số trong chương trình. Các biến cờ `co_1 = 0`, `co_2 = 1` hay chuỗi `"OK\0\0"` không trùng đầu hàm nào nên rơi sạch, chỉ còn lại `{ &ham_1, &ham_2, &ham_3 }`.

### 5.3. Giải đáp các thắc mắc trọng tâm (Q&A)

- **Hỏi 1: File nhị phân đã `strip` mất sạch tên hàm rồi thì BPA lấy "danh bạ địa chỉ đầu hàm" ở đâu ra, và danh bạ đó có giúp BPA phát hiện "đọc tràn" không?**
  - *Cách tìm đầu hàm (Mục IV-C, tr. 5):* Trước khi phân block, BPA quét toàn bộ `.text` để nhặt: (1) đích của mọi lệnh gọi hàm trực tiếp (`call 0x10400` trên x86 hoặc `jal ra, 0x10400` trên RISC-V — chắc chắn 100% là đầu hàm), kết hợp (2) bộ nhận diện mẫu lệnh mở đầu hàm (*prologue*, như `addi sp, sp, -32; sw ra, 28(sp)` ngay sau `ret`).
  - *Giới hạn quan trọng:* Danh bạ đầu hàm **không giúp BPA phát hiện đã đọc tràn để dừng lại**, mà chỉ lọc đúng **kiểu dữ liệu đầu hàm**. Nếu hộp bị thiếu cọc chặn đuôi (ví dụ ở block cuối hoặc giữa 2 mảng con trỏ hàm chưa lộ cọc), phần tràn sang hàm khác (`&ket_noi = 0x10400`) **vẫn có tên trong danh bạ đầu hàm**, nên BPA vẫn vơ nhầm như thường! Với bảo mật CFI của BPA, lấy dư vài hàm chỉ làm lưới lọc hơi lỏng ra; nhưng với Decompiler Ghidra trong bài toán `switch` (`BRANCHIND`), lấy dư sang hàm khác sẽ nối CFG xuyên hàm và làm hỏng mã dịch ngược ngay.

- **Hỏi 2: Khi chuyển từ `CALLIND` của BPA sang bảng nhảy `switch` (`BRANCHIND`) trên RV32I của đồ án, bước nào dùng được và bước nào phải thay?**
  1. *Bỏ được Bước 2 ("nhổ cọc"):* Bảng nhảy `switch` luôn là mảng 1 chiều đồng nhất (`1/2/4` byte), không bao giờ là mảng `struct` đan xen nhiều trường.
  2. *Giữ Bước 1 ("cắm cọc `.rodata`"):* Nhưng phải quét giải mã bù `.text` trước (Bức tường 1) để các câu `switch` mồ côi lộ hết cọc `PAB` của chúng.
  3. *Bắt buộc thay cái sàng Bước 3:* Vì `switch` nhảy tới các nhãn lệnh nội hàm (và ở Lớp `0` bảng chỉ lưu độ lệch âm `.L_case - .L_table`), danh bạ đầu hàm `AT` hoàn toàn vô dụng. Ta phải thay bằng **Bộ định biên bảng 3 tầng (`Table Boundary Oracle`)**: bắt lệnh gác cổng `local_guard` (`bltu`/`bgeu`) + cọc `.rodata` + sàng kiểm định đích nhảy nằm gọn trong khoảng cọc hàm `[prev_func_entry, next_func_entry)` trên `.text`.

---

## 6. Lưu ý Đối chiếu với Mã nguồn của Đề tài (`DE-09` & Hướng A)

> [!WARNING]
> - Bản v1 hiện hành trong [project/src/riscv_recovery/finite_set.py](../../../project/src/riscv_recovery/finite_set.py) và [RV32IBPARecoveryPlugin.java](../../../project/src/riscv_recovery/RV32IBPARecoveryPlugin.java) là **Finite-Set Backward Evaluator** tính chính xác số học địa chỉ trong ngưỡng $K=8$, mới chỉ kế thừa **chốt chặn phân vùng bất biến `.rodata`** (`BlockMemory`, từ chối `.data`/`.bss` theo `DE-04`).
> - Thiết kế nâng cấp **Hướng A (`T-20261128-01`)** hiện thực hóa đầy đủ mô hình ghép 3 chặng (cắt Chặng 1 tại `LOAD(.rodata)` theo khối BPA + giải chính xác Chặng 3 bằng Finite-Set + khoanh biên bằng `Table Boundary Oracle` 3 tầng); xem toàn bộ đặc tả và dẫn chứng mã máy thực tế tại [project-synthesis.md](../architecture/project-synthesis.md) và [direction-a-four-walls-solutions.md](../architecture/direction-a-four-walls-solutions.md) (Mục 4–6).
