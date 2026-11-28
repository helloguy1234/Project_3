# Giải pháp Kỹ thuật 4 Bức tường cho Hướng đi A (`T-20261128-01`)

> [!NOTE]
> **Mã tác vụ:** `T-20261128-01` (Cột mốc M4)  
> **Mục tiêu:** Tài liệu kỹ thuật tổng hợp giải pháp chi tiết cho 4 bức tường kiểm thử của Hướng đi A trên bộ dữ liệu `full-v1`, làm cơ sở trực tiếp để biên soạn đặc tả M1.

---

## 1. Thuật ngữ cốt lõi (Terminology Glossary)

| Thuật ngữ tiếng Anh | Thuật ngữ tiếng Việt / Giải thích ý nghĩa | Vai trò trong hệ thống |
| :--- | :--- | :--- |
| **Dataflow Direction (Đọc / Ghi)** | **Chiều ĐỌC (Backward Dataflow) và Chiều GHI (Forward Dataflow):** Hướng phân tích dòng dữ liệu từ điểm rẽ nhánh ngược về ô nhớ đích (Đọc) và từ kết quả giải ngược cập nhật lại cấu trúc chương trình (Ghi). | Phân định rõ chức năng giữa bộ giải thuật toán (Đọc) và bộ công cụ can thiệp hệ thống Ghidra (Ghi). |
| **Unified Def-Use Graph** | **Adapter chuẩn hóa (Đồ thị Định nghĩa - Sử dụng Thống nhất):** Lớp trừu tượng hóa trung gian bọc lấy các cấu trúc P-code khác nhau. | Giúp bộ giải 3 chặng chỉ cần xử lý một định dạng đồ thị duy nhất dù đầu vào là High P-code hay Raw P-code. |
| **Demand-driven disassembly** | **Giải mã theo nhu cầu:** Phương pháp chỉ thực hiện phân rã mã lệnh (disassemble) tại các vùng địa chỉ thực sự cần thiết do bộ giải đề xuất. | Giúp tiết kiệm tài nguyên tính toán và vượt qua các vùng dữ liệu nhiễu trong file nhị phân bị lược bỏ biểu tượng. |
| **Linear sweep** | **Quét giải mã tuyến tính:** Phương pháp quét tuần tự qua các phân đoạn thực thi để tìm kiếm và giải mã các lệnh chưa được lập chỉ mục. | Bổ trợ cho giải mã theo nhu cầu để đảm bảo không bỏ sót mã lệnh hợp lệ. |
| **False Positive (FP)** | **Dương tính giả:** Lỗi suy diễn trong đó công cụ nhận diện sai một vùng dữ liệu thuần túy thành mã lệnh hoặc bảng nhảy hợp lệ. | Cần phải được triệt tiêu hoàn toàn bằng các tầng kiểm tra biên bảng nghiêm ngặt. |
| **Exact-First, Block-Fallback** | **Thử giải chính xác trước, dự phòng bằng khối sau:** Cơ chế chạy thử tập hữu hạn chính xác cho con trỏ đọc bảng trước; chỉ khi gặp biến động mới cắt truy ngược và đọc cả khối bảng `.rodata`. | Bảo toàn độ chính xác tuyệt đối của 12 testcase cũ (Mã `3`, `5`), đồng thời mở khóa được 204 ca `switch` thực tế (Mã `0`, `1`). |
| **Structural Extraction (`Base + Index * Scale`)** | **Tách biểu thức cấu trúc (mượn nhẹ từ SJA):** Thay vì đòi tính ra số cụ thể cho biến chỉ số `x`, giữ dạng công thức để tách riêng địa chỉ đầu bảng cố định (`table_base`) khỏi phần chỉ số động (`index_expr`). | Giúp nhận diện đúng bảng nhảy `.rodata` ngay cả khi `x` đến từ tham số ngoài (`INPUT`), lời gọi hàm (`CALL`) hoặc biến vướng alias (`INDIRECT`). |
| **Local Guard (`local_guard`)** | **Lệnh kiểm tra biên cục bộ:** Phép so sánh giới hạn chỉ số (ví dụ `if (x < 12)`) nằm ngay trước điểm nhảy `BRANCHIND`. | Cung cấp cận trên chính xác `N` cho số phần tử bảng khi có sẵn; nếu không có, hệ thống tự chuyển sang Bộ định biên bảng ở Tường 4. |

---

## 2. Bảng tiến độ chốt 4 bức tường (Four Walls Status Summary)

| Bức tường kiểm thử | Nội dung chính | Trạng thái hiện tại |
| :--- | :--- | :--- |
| **Bức tường 1** | Khắc phục đứt gãy trước High P-code (`168/204` ca Lớp `0+1`). | **ĐÃ CHỐT** |
| **Bức tường 2** | Cắt Chặng 1 tại `LOAD(.rodata)` trên đồ thị chuẩn hóa (Exact-First, Block-Fallback). | **ĐÃ CHỐT** |
| **Bức tường 3** | Mở rộng cỡ bảng `K_table = 128` và hỗ trợ phần tử nạp `1/2/4` byte. | **Đang phân tích** |
| **Bức tường 4** | Khoanh biên `.rodata` qua Table Boundary Oracle để triệt tiêu cạnh giả. | **Chờ phân tích** |

---

## 3. Bức tường 1: Khắc phục đứt gãy tiền đề High P-code (`168/204` ca)

### Nguyên nhân gốc (Root Cause Analysis)
Khảo sát thực tế trên `sites.jsonl` cho thấy `168/204` trường hợp Lớp `0+1` thất bại do thiếu biểu diễn cao cấp `HighFunction`:
1. **100 trường hợp** hoàn toàn chưa được phân rã mã lệnh (`UNDISASSEMBLED`).
2. **68 trường hợp** thiếu `HighFunction`, trong đó có `62` trường hợp không thuộc cấu trúc hàm hợp lệ (gồm `44` trường hợp có chứa mốc `PARTIAL_PDB` và `18` trường hợp máy dịch ngược gặp lỗi `DECOMPILER_FAILED`), cùng với `6` trường hợp nằm trong hàm nhưng bị bộ dịch ngược cắt nhánh cụt.
3. **36 trường hợp** đã vào được tới `HighFunction` nhưng bị từ chối do lệnh gọi gián tiếp (`CALLIND`) hoặc rẽ nhánh phức tạp (`BRANCHIND` chứa `folded_partial_slice`).

### Giải pháp kỹ thuật 3 bước: Chiều ĐỌC — Lõi giải — Chiều GHI
1. **Thông Cửa 1 (Chiều ĐỌC & Khảo sát ban đầu):** Chỉ quét phân đoạn `.text` thực thi (`block.isExecute() && block.isInitialized()`), bỏ qua các vùng đệm giá trị `0x0000`, thực hiện giải mã theo nhu cầu từ các đích mới được cứu kết hợp quét tuyến tính bổ trợ (`DisassembleCommand`). Cơ chế này giúp thu thập đầy đủ `raw_graph` cho toàn bộ `204/204` điểm.
2. **Thông Cửa 2 & 3 (Adapter chuẩn hóa):** Tách biệt tầng **Adapter** thành hai module độc lập (`HighPcodeGraphAdapter` sử dụng `extractBfsGraph` và `RawPcodeGraphAdapter` sử dụng `extractRawBackwardGraph` được định nghĩa trong `benchmark/ghidra_scripts/CorpusSurveyScan.java`). Cả hai module này đều quy đổi dữ liệu về chung một định dạng `Unified Def-Use Graph` (`id`, `opcode`, `inputs`, `constant`, `size`, `storage` kèm theo `local_guard`), giúp bộ giải lõi 3 chặng chỉ phải triển khai một lần duy nhất.
3. **Khép Cửa 2 (Chiều GHI can thiệp hệ thống):** Sau khi bộ giải 3 chặng trả về tập đích `{t_1..t_n}`, hệ thống tiến hành gọi `DisassembleCommand` cho các đích mới, tạo mới cấu trúc hàm bằng `CreateFunctionCmd` (cho các điểm mồ côi) hoặc hiệu chỉnh thân hàm (`fixupFunctionBody`), ghi đè bảng nhảy qua `JumpTable.writeOverride`, và tiến hành dịch ngược lượt thứ hai (`DecompileCmd`).

### Hệ thống kiểm soát Dương tính giả (False Positive) không cần mã nguồn
Để đảm bảo an toàn tuyệt đối, hệ thống áp dụng 4 lớp kiểm soát tuần tự:
1. Chỉ quét phân đoạn `.text` thực thi hợp lệ.
2. Loại bỏ hoàn toàn các chuỗi byte đệm `0x0000`.
3. Kiểm định cú pháp tập lệnh kiến trúc RISC-V (RV32I).
4. Áp dụng nguyên tắc kiểm soát: *"Cửa 1 chỉ đề xuất ứng viên, các Bức tường 2 đến 4 mới có quyền phê duyệt và ghi vào cơ sở dữ liệu `ProgramDB`"*.

**Bằng chứng thực nghiệm trên `full-v1`:** Thống kê thực tế ghi nhận `2,351/2,351` (`100%`) ứng viên từ vòng lọc sơ cấp `Pass 1B` đều ánh xạ chính xác vào các hàm thực tế trong thông tin gỡ rối DWARF, ghi nhận `0` trường hợp rác (`[Experiment fact]`). Chi tiết về phương pháp đo đạc bóc tách và các chỉ số lan truyền sai số được tham chiếu trực tiếp tại [direction-a-ablation-study-design.md](direction-a-ablation-study-design.md).

---

## 4. Bức tường 2: Cắt Chặng 1 tại `LOAD(.rodata)` (`34` ca `REFUSED` có `HighFunction`)

### 4.1. Bản chất vấn đề & Nguyên nhân gốc
Trong một lệnh `switch (x)` biên dịch sang RV32I, quá trình tính địa chỉ nhảy luôn đi qua 3 chặng nối tiếp:
1. **Chặng 1 (Tính chỉ số):** Lấy biến điều khiển `x` (từ tham số hàm, kết quả gọi hàm, hoặc biến trạng thái) và tính địa chỉ ô bảng `addr = table_base + x * stride`.
2. **Chặng 2 (Tra bảng nhảy — `LOAD`):** Đọc phần tử `entry` tại `addr` trong vùng chỉ đọc `.rodata`.
3. **Chặng 3 (Tính đích nhảy):** Nếu bảng lưu offset tương đối (Lớp `0`), cộng thêm địa chỉ mốc `target = anchor + sext(entry)`; nếu bảng lưu địa chỉ tuyệt đối (Lớp `1`), dùng thẳng `entry` rồi nhảy (`BRANCHIND`).

Bộ giải hiện tại ([finite_set.py](../../../project/src/riscv_recovery/finite_set.py)) duyệt ngược và đòi tính ra **tập giá trị số cụ thể** cho mọi nút trên đồ thị, nên đâm thẳng lên Chặng 1 để cố tính xem `x` bằng mấy. Trên 34 ca Lớp `0+1` đã lọt vào tới `HighFunction` của `full-v1`, cách làm này vấp toàn bộ nhóm biến động ngoài đời thực (`[Experiment fact]`):
- **`UNSUPPORTED_CALL` (`12` ca):** `x` là kết quả trả về từ lời gọi hàm (ví dụ `switch (luaL_checkoption(...))`).
- **`UNSUPPORTED_INDIRECT` (`10` ca):** `x` vướng nút phụ thuộc gián tiếp qua con trỏ/bộ nhớ trong SSA (ví dụ `switch (state->mode)` trong vòng lặp của `zlib`).
- **`UNSUPPORTED_INPUT` (`8` ca):** `x` là tham số truyền từ ngoài vào hàm (`void f(int x)`).
- **`RV32_ALIGNMENT` (`2` ca):** đọc phần tử bảng 1 hoặc 2 byte nhưng bị ép căn chỉnh 4 byte (xử lý nối tiếp ở Bức tường 3).
- **`UNSUPPORTED_SUBPIECE` (`1` ca):** thiếu hỗ trợ toán tử cắt byte thanh ghi (`SUBPIECE`).
- **`UNSAFE_MEMORY_LOAD` (`1` ca):** linker gộp `.rodata` vào chung phân đoạn có cờ khác `PF_R` thuần (như `PF_R|PF_X` hoặc segment `-fPIC`) khiến `BlockMemory` nhận nhầm vùng chỉ đọc.

**Phân biệt triệu chứng và điểm cắt:** *"Không tìm được `x`"* là triệu chứng chung, còn **`LOAD(.rodata)` là điểm cắt an toàn duy nhất**. Chỉ khi `x` bị "nhốt" trong một bảng tĩnh nằm ở `.rodata` ta mới được phép dừng truy ngược `x` và đọc bảng; còn nếu nhảy thẳng qua `x` (`jr x`) hoặc đọc từ bộ nhớ động (`LOAD(heap + x)`) thì bắt buộc từ chối.

### 4.2. Định vị lý thuyết: Giao điểm SJA — BPA — Finite-Set
- **SJA (ISSTA 2024)** thiết kế riêng cho bài toán bảng nhảy bằng cách mô tả `x` qua biểu thức cấu trúc (`Base + Index * Scale`) và chạy phân tích tiến + lớp tương đương + lặp điểm cố định trên toàn CFG để tìm cận chính xác của `x`. Hướng này mạnh nhất nhưng quá nặng so với quỹ thời gian 4 tuần.
- **BPA (NDSS 2021)** vốn thiết kế cho bài toán gọi hàm gián tiếp (`CALLIND`, chỉ dừng ở Chặng 2): bỏ qua hoàn toàn offset số học bên trong khối nhớ để không phải mô tả độ phức tạp của `x`, đổi lại gánh bài toán khó nhất khi chuyển sang `BRANCHIND` là **xác định biên khối bảng `.rodata`** (Bức tường 4).
- **Thiết kế ghép của Hướng A** tận dụng đúng điểm giao gọn nhẹ của cả ba:
  1. **Mượn bước tách biểu thức nhẹ của SJA** tại `LOAD(ptr)`: biểu diễn `ptr` dạng `table_base + index_expr` và duyệt ngược nhẹ trong khối cơ sở lân cận để lấy `local_guard` (`idx < N`) nếu có.
  2. **Rơi về nguyên lý khối của BPA** khi Chặng 1 quá phức tạp hoặc không tìm được `local_guard`: cắt đứt truy ngược `index_expr` và giao `table_base` cho Bộ định biên bảng (Bức tường 4) lấy tập phần tử bảng.
  3. **Giữ lõi Finite-Set** cho Chặng 3 (`anchor + sext(entry)`) và cho các mẫu không đi qua bảng `.rodata` (`T3_nested`, `T4_phi3_affine`). Thiết kế này đồng thời xử lý dứt điểm độ vênh lý thuyết `DE-09`.

### 4.3. Quy tắc kích hoạt trên Ma trận 8 tổ hợp (`0`..`7`)
Áp lên bảng 8 tổ hợp trong [project-synthesis.md](project-synthesis.md) (Phần 3.3), cơ chế cắt Chặng 1 tuân theo **đúng 1 điều kiện kép**:

> **Chỉ cắt Chặng 1 khi và chỉ khi `C1 = Có` (chỉ số động/không giải được bằng tập hữu hạn) VÀ `C2 = Có` (biểu thức con trỏ của `LOAD` chứa hằng địa chỉ gốc `table_base ∈ .rodata`).**

| Mã | Tổ hợp (`C1, C2, C3`) | Cắt Chặng 1? | Hành vi bộ giải |
| :--- | :--- | :--- | :--- |
| **`0`** | **Có, Có, Có** | **CÓ CẮT** | Bảng nhảy tương đối (`-O2`/`-Os`/`-fPIC`): cắt tại `LOAD(.rodata)` lấy khối offset (Chặng 2) → Finite-Set tính `anchor + sext(off)` (Chặng 3). |
| **`1`** | **Có, Có, Không** | **CÓ CẮT** | Bảng địa chỉ tuyệt đối 32-bit (Clang non-PIC): cắt tại `LOAD(.rodata)` lấy thẳng tập địa chỉ đích → hợp nhánh & kiểm tra căn chỉnh. |
| **`2a`** | Có, **Không**, Có | **Không** | Không có `LOAD(.rodata)` (`T3_nested`, `T4_phi3_affine`): chạy thẳng Finite-Set như cũ. |
| **`2b`** | Có, **Không**, Có | **Không** | Không thấy bảng `.rodata` trong lát cắt cục bộ (`base + idx*stride`, `lua_jumptable -fPIC`) → trả `REFUSED` an toàn. |
| **`3`** | **Không**, Có, Có | **Không** | Chỉ số tĩnh giải được ngay (`T5_phi_table` bản tương đối): đọc chính xác các ô tới được rồi tính Chặng 3, không cắt cả khối. |
| **`4`** | **Không**, **Không**, Có | **Không** | Nạp hằng và cộng trừ thuần túy: chạy thẳng Finite-Set. |
| **`5`** | **Không**, Có, Không | **Không** | Đọc thẳng từ 1 hoặc vài ô cố định trong `.rodata`: giải chính xác địa chỉ ô, không cắt. |
| **`6a`** | Có, **Không**, Không | **Không** | Chọn trực tiếp hằng địa chỉ qua `MULTIEQUAL` (`T1_phi2`, `T2_phi3`): chạy thẳng Finite-Set. |
| **`6b`** | Có, **Không**, Không | **Không** | Con trỏ hàm (`a0`, `CALL`, struct trong RAM/Heap, tail-call `jr reg`): không có `LOAD(.rodata)` → bắt buộc trả `REFUSED`. |
| **`7`** | **Không**, **Không**, Không | **Không** | Nhảy/gọi xa cố định `auipc + jr`: đích đơn trị cố định. |

### 4.4. Đặc tả thuật toán 2 bước tại nút `LOAD(ptr)` (Exact-First, Block-Fallback)
Tại thời điểm chạy, bộ giải không cần nhãn phân loại trước mà tự nhận biết qua quy trình 2 bước mỗi khi gặp nút `LOAD(ptr)` trên `Unified Def-Use Graph`:

```text
function eval_load(node, ptr_id):
  # Bước 1 — Exact-First (bảo toàn Mã 3, Mã 5 và 12/12 testcase cũ)
  try:
    ptr_addrs = eval_finite_set(ptr_id, limit=K_phi)
    return { read_entry(a, node.size) for a in ptr_addrs }   # yêu cầu mọi a ∈ .rodata
  except Refuse as err:
    if err.reason not in {UNSUPPORTED_INPUT, UNSUPPORTED_CALL, UNSUPPORTED_INDIRECT,
                          CYCLE, SET_LIMIT, BUDGET}:
      raise err  # giữ nguyên lỗi không thuộc nhóm chỉ số động (vd: UNSAFE_MEMORY_LOAD)

  # Bước 2 — Block-Fallback (kích hoạt cắt Chặng 1 cho Mã 0 và Mã 1)
  extracted = extract_rodata_base(ptr_id)   # tách cấu trúc: table_base + index_expr
  if extracted is None or not block_model.is_rodata_addr(extracted.table_base):
    raise Refuse("UNSAFE_MEMORY_LOAD")      # chặn sạch Mã 6b (struct/stack/heap)

  # Chuyển giao sang Tường 3 & Tường 4 để đọc khối bảng có kiểm soát
  return resolve_rodata_table(
      table_base  = extracted.table_base,
      entry_size  = node.size,              # 1, 2 hoặc 4 byte (Tường 3)
      stride      = extracted.stride or node.size,
      local_guard = graph.local_guard,      # cận trên từ nhánh điều kiện cục bộ nếu có
      stage3_ctx  = current_stage3_context  # dùng ở Tường 4 để kiểm chứng từng đích rơi vào .text
  )
```

**Quy tắc hàm `extract_rodata_base(ptr_id)`:**
- Duyệt đệ quy nông trên biểu thức cộng/trừ/gán (`INT_ADD`, `PTRADD`, `PTRSUB`, `COPY`, `CAST`, `INT_ZEXT`, `INT_SEXT`, `MULTIEQUAL` tối đa `K_phi` nhánh).
- Tìm hằng số địa chỉ (hoặc kết quả gấp hằng từ `lui + addi` / `auipc + addi`) thỏa mãn `block_model.is_rodata_addr(const_addr)`.
- Nếu thấy phép dịch trái/nhân (`INT_LEFT` với `1`/`2`, `INT_MULT` hoặc `PTRADD` với `2`/`4`) ở nhánh còn lại thì ghi nhận `stride`; mặc định `stride = node.size`.
- Hỗ trợ gom nhiều bảng (`T6_dual_table` bản chỉ số động): nếu nút `ptr_id` đi qua `MULTIEQUAL` trỏ tới 2 `table_base` hợp lệ trong `.rodata`, hợp kết quả cả 2 bảng trong giới hạn tổng `K_table`.

### 4.5. Các vá lỗi phụ trợ & Bất biến an toàn
1. **Bổ sung opcode `SUBPIECE`:** Hỗ trợ cắt byte thấp/cao theo `(val >> (offset * 8)) & mask` để giải quyết `1` ca `UNSUPPORTED_SUBPIECE` và tương thích với bảng nhảy 1/2 byte.
2. **Nhận diện chính xác `.rodata` trong `BlockMemory`:** Ngoài Program Headers (`PT_LOAD`), đọc thêm ELF Section Headers (ưu tiên section mang cờ `SHF_ALLOC` và **không** mang `SHF_WRITE`, như `.rodata`, `.rodata.*`) để không từ chối nhầm khi linker gộp `.rodata` vào phân đoạn `PF_R|PF_X` hoặc segment `-fPIC` (`1` ca `UNSAFE_MEMORY_LOAD`).
3. **Bất biến an toàn (`DE-04`):** Tuyệt đối không nới lỏng cho phân đoạn khả ghi (`.data`, `.bss`, stack, heap). Mọi lệnh nhảy không chứa `table_base ∈ .rodata` trong `LOAD` đều phải giữ nguyên `REFUSED`.

### 4.6. Hợp đồng giao tiếp sang Bức tường 3 & 4
- **Tường 2 cung cấp:** `(table_base, entry_size ∈ {1, 2, 4}, stride, local_guard | None, stage3_ctx)`.
- **Tường 3 quy định:** Giới hạn cỡ bảng riêng `K_table = 128` (tách khỏi `K_phi = 8`) và cơ chế đọc ô `1/2/4` byte (`read_entry`).
- **Tường 4 chịu trách nhiệm:** Dùng `Table Boundary Oracle` để xác định điểm dừng của bảng từ `table_base`, đảm bảo `0` cạnh nhảy giả xuyên hàm.

---

## 5. Bức tường 3: Cỡ bảng `K_table = 128` & Phần tử `1/2/4` byte

> [!IMPORTANT]
> Phần nội dung này sẽ được cập nhật chi tiết sau khi hoàn tất khảo sát phân bố kích thước bảng `.rodata`.

---

## 6. Bức tường 4: Table Boundary Oracle khoanh biên `.rodata`

> [!IMPORTANT]
> Phần nội dung này sẽ được cập nhật chi tiết sau khi hoàn tất thiết kế cơ chế kiểm tra biên chéo hàm.
