# Giải pháp Kỹ thuật 4 Bức tường cho Hướng đi A (`T-20261128-01`)

> [!NOTE]
> **Mã tác vụ:** `T-20261128-01` (Thiết kế M1 — Triển khai M2–M4)  
> **Mục tiêu:** Tài liệu kỹ thuật tổng hợp giải pháp chi tiết cho 4 bức tường kiểm thử của Hướng đi A trên bộ dữ liệu `full-v1`, làm cơ sở trực tiếp để biên soạn đặc tả M1. Thuật ngữ chuẩn hóa toàn dự án xem tại [docs/GLOSSARY.md](../../../docs/GLOSSARY.md).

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
| **Local Guard (`local_guard`)** | **Lệnh kiểm tra biên cục bộ:** Phép so sánh giới hạn chỉ số (ví dụ `if (x < 12)`, mã máy `bltu`/`bgeu`) nằm trước điểm nhảy `BRANCHIND`. | Cung cấp cận trên chính xác `N` cho số phần tử bảng ở ~91%–98% ca Lớp `0+1`; khi vắng mặt, hệ thống chuyển sang cọc `.rodata` và sàng đích ở Tường 4. |
| **Pointer-Arithmetic-Base (`PAB`)** | **Địa chỉ gốc phép tính con trỏ (mượn từ Bước 1 của BPA):** Hằng địa chỉ trong `.rodata` được nạp vào thanh ghi (`auipc/lui + addi`) hoặc cộng với thanh ghi chỉ số để truy cập bộ nhớ. | Đóng vai trò "cọc ranh giới" chia phân đoạn `.rodata` phẳng lì thành các khối bảng độc lập. |
| **Function Entry Staking (`[prev_func_entry, next_func_entry)`)** | **Cắm cọc đầu hàm trên `.text`:** Thu thập vạch xuất phát các hàm từ `FunctionManager` và đích các lệnh gọi hàm trực tiếp (`jal ra, addr` / `CALL`) để kẹp phạm vi hàm chứa `site`. | Giải quyết bẫy "con gà — quả trứng" khi `raw_graph` không chứa biên hàm và `func.getBody()` bị cụt tại `BRANCHIND`. |
| **Unreachable Hole (`SKIP` vs `STOP`)** | **Lỗ trống nhánh rỗng cuối hàm:** Ô trống trong bảng `switch` thưa được trình biên dịch trỏ vào nhãn `.L_unreachable` 0-byte ở cuối hàm hiện tại, trùng địa chỉ mở đầu của hàm kế tiếp (`== next_func_entry`). | Khi gặp `target == next_func_entry`, bộ giải bỏ qua không nhận làm đích (`SKIP` / `continue`) thay vì dừng đọc sớm (`STOP` / `break`), tránh bỏ sót các nhánh `case` hợp lệ phía sau lỗ trống. |

---

## 2. Bảng tiến độ chốt 4 bức tường (Four Walls Status Summary)

| Bức tường kiểm thử | Nội dung chính | Trạng thái hiện tại |
| :--- | :--- | :--- |
| **Bức tường 1** | Khắc phục đứt gãy trước High P-code (`168/204` ca Lớp `0+1`). | **ĐÃ CHỐT** |
| **Bức tường 2** | Cắt Chặng 1 tại `LOAD(.rodata)` trên đồ thị chuẩn hóa (Exact-First, Block-Fallback). | **ĐÃ CHỐT** |
| **Bức tường 3** | Tách ngưỡng `K_phi = 8` / `K_table = 256` (cấu hình được) và hỗ trợ đọc ô `.rodata` `1/2/4` byte. | **ĐÃ CHỐT** |
| **Bức tường 4** | Khoanh biên `.rodata` qua Table Boundary Oracle 3 tầng & cọc hàm `.text` (`0` cạnh xuyên hàm). | **ĐÃ CHỐT** |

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
- **Tường 2 cung cấp:** `(pab_base, effective_base, entry_size ∈ {1, 2, 4}, stride, local_guard | None, stage3_ctx)`.
- **Tường 3 quy định:** Giới hạn cỡ bảng riêng `k_table = 256` (tách khỏi `k_phi = 8`) và cơ chế đọc ô `1/2/4` byte (`read_entry`).
- **Tường 4 chịu trách nhiệm:** Dùng `Table Boundary Oracle` để xác định điểm dừng của bảng từ `table_base`, đảm bảo `0` cạnh nhảy giả xuyên hàm.

---

## 5. Bức tường 3: Tách ngưỡng `K_phi` / `K_table` & Đọc phần tử `1/2/4` byte

### 5.1. Bản chất vấn đề & Nguyên nhân gốc
Trước hết cần phân biệt rõ **hai loại giới hạn hoàn toàn khác nhau** trong [finite_set.py](../../../project/src/riscv_recovery/finite_set.py#L162-L170):
- **Chặn chiều sâu đồ thị (tránh duyệt ngược vô hạn):** Đã do cơ chế phát hiện chu trình (`CYCLE`), độ sâu tối đa (`max_depth = 100`), và ngân sách số nút (`budget = 200`) đảm nhiệm — **không phải việc của `K`**. Ngoài ra, không thể chỉ dựa vào điểm đầu hàm `Function` của Ghidra làm biên chặn, vì theo kết quả Bức tường 1 có tới `162/204` ca lỗi Lớp `0+1` (`100` `UNDISASSEMBLED` + `62` `MISSING_HIGH`) chưa hề có đối tượng `Function`.
- **Chặn bề ngang tập giá trị tại một nút (`K`):** Một hàm chỉ dài vài dòng lệnh vẫn có thể chứa bảng `switch` 85 nhánh hoặc chuỗi `if-else` cộng dồn vượt quá `K = 8`.

Khảo sát `full-v1` chỉ ra **hai lỗi trực tiếp** của bản v1 ở Bức tường 3 (`[Experiment fact]`):
1. **Dùng chung một ngưỡng `K = 8` cho mọi nút:** Trên `1,182` bảng nhảy sạch Lớp `0+1`, có **`47.1%` (`557/1,182`) bảng có `> 8` đích** (`p50 = 8`, `p90 = 14`, `max = 85`; riêng nhóm `PARTIAL_PDB` có `28.6%` lớn hơn `8`, `max = 56`). Khóa cứng `K = 8` làm gần một nửa bảng nhảy thật bị từ chối oan (`SET_LIMIT`).
2. **Đọc cứng 4 byte và ép căn chỉnh 4 byte:** Hàm `BlockMemory.read_word(addr, alignment)` ([finite_set.py](../../../project/src/riscv_recovery/finite_set.py#L94-L105)) luôn giải nén 4 byte (`<I`) và ép `addr % alignment == 0`. Khi GCC `-O2`/`-Os` nén bảng nhảy tương đối (Lớp `0`) xuống phần tử **1 byte** hoặc **2 byte**, bộ giải vấp lỗi `RV32_ALIGNMENT` (gây trực tiếp `2` ca lỗi trong Bức tường 2) hoặc đọc chồng byte sang ô kế tiếp.

### 5.2. Tách hai tham số cấu hình được (`k_phi`, `k_table`) & Căn cứ khoa học

Thay vì đóng đinh một hằng số `K`, bộ giải tách làm **hai tham số cấu hình được** gắn với cờ nguồn gốc `from_table: bool`:

| Tham số | Mặc định | Áp dụng khi | Căn cứ lý luận, thực nghiệm & Nguồn tham khảo |
| :--- | :--- | :--- | :--- |
| **`k_phi`** (cấu hình được) | **`8`** | `from_table = False` (nút gộp $\phi$ `MULTIEQUAL` và phép toán tổ hợp không đi qua bảng `.rodata`). | **Tham số đánh đổi mặc định có tiền lệ (không phải hằng số thống kê từ corpus):**<br>1. **Tiền lệ công cụ tĩnh:** Frama-C / Eva 22.0 (CEA LIST, 2020, §6.6.1, tr. 84–85 — mục `[P8]` tại [prior_art_verification.md](../../evidence/source-audits/prior_art_verification.md#L19-L47)) dùng ngưỡng tập số nguyên rời rạc mặc định `-eva-ilevel = 8` và cho phép người dùng tăng khi cần giữ tập rời rạc lớn hơn.<br>2. **Rủi ro tổ hợp giả không nhạy đường đi (*non-relational / path-insensitive*):** Như đã phân tích tại [prior_art_verification.md](../../evidence/source-audits/prior_art_verification.md#L34), khi hợp riêng từng biến rồi nhân tích Đề-các (`itertools.product`), hai nhánh loại trừ nhau `(A, 0)` và `(B, 1)` bị ghép chéo thành 4 tổ hợp (sinh địa chỉ nhảy không tồn tại lúc chạy); đồng thời chi phí mỗi phép toán 2 ngôi tăng theo $O(K_\phi^2)$.<br>3. **Thực nghiệm & tương thích:** Trên `full-v1`, nhóm `MULTIEQUAL` không qua bảng (Lớp `2a`/`6a`) chiếm **`0/9,896`** ca `[Experiment fact]`; giữ mặc định `8` bảo toàn nguyên vẹn bài test ngưỡng `T9_set_limit` (`9` nhánh), đồng thời cho phép người dùng nâng `k_phi` (vd: `16`, `32`) nếu gặp bài toán đặc thù. |
| **`k_table`** (cấu hình được) | **`256`** | `from_table = True` (tập phần tử đọc từ bảng `.rodata` ở Chặng 2 và lan truyền tuyến tính qua Chặng 3). | **Có cơ sở định lượng trực tiếp từ `full-v1` + thực tế máy trạng thái (FSM):**<br>1. Trên `1,182` bảng sạch Lớp `0+1`, bảng lớn nhất có `85` đích (`p50 = 8`, `p90 = 14`, `max = 85`).<br>2. Máy trạng thái (FSM) hoặc bộ phân tích byte (`switch (unsigned char)`) ngoài thực tế có thể lên tới `256` nhánh và luôn được GCC/Clang biên dịch thành bảng `.rodata` (không phải `MULTIEQUAL` lồng nhau); Chặng 3 (`anchor + sext(entry)`) chỉ là phép cộng tuyến tính `1 × N` nên chạy trong `< 1 ms` và **không** sinh tổ hợp chéo giả.<br>3. Đóng vai trò **van an toàn tối hậu** (phanh khẩn cấp nếu Bộ định biên Tường 4 đọc tràn `.rodata`), chặt hơn ngưỡng `1024` của Ghidra. |

**Hai ví dụ đối chiếu hành vi:**
- *Ví dụ 1 (dùng `k_phi = 8`):* Hai cụm `if-else` không qua bảng tạo `a` (`3` giá trị) và `b` (`4` giá trị), sau đó `target = a + b` tạo `3 × 4 = 12` giá trị với `from_table = False` → `12 > 8` → trả `SET_LIMIT` (trừ khi người dùng chủ động nâng `k_phi >= 12`).
- *Ví dụ 2 (dùng `k_table = 256`):* Bảng `.rodata` 50 nhánh `entry = LOAD(0x14200 + state * 2)` → `from_table = True` (`50` giá trị) → `INT_SEXT(entry)` (`50` giá trị) → `0x10040 + off` (`1 × 50 = 50` giá trị, `from_table = True`) → `50 <= 256` → **chấp nhận**.

### 5.3. Đặc tả thuật toán lan truyền cờ `(values, from_table)`
Mỗi lệnh gọi `visit(key, depth)` trả về tuple **`(values: set[int], from_table: bool)`**:

```text
function visit(key, depth):
  # (giữ nguyên kiểm tra CYCLE, cache, visits > budget, depth > max_depth)

  # 1. Hằng số hoặc INPUT đọc ô RAM tĩnh -> from_table = False, limit = k_phi
  if "constant" in node or node.op == "INPUT":
    values = eval_const_or_static_ram(node)
    check_limit(values, limit=k_phi)
    return (values, False)

  # 2. Lệnh LOAD(.rodata) (nhánh Exact-First hoặc Block-Fallback của Tường 2)
  if node.op == "LOAD":
    values = eval_load(node, ptr_id)         # đọc 1/2/4 byte từ BlockMemory
    check_limit(values, limit=k_table)
    return (values, True)                    # gắn cờ nguồn gốc từ bảng .rodata

  # 3. Toán tử 1 ngôi (COPY, CAST, INT_ZEXT, INT_SEXT, SUBPIECE)
  if node.op in UNARY_OPS:
    (v0, ft0) = visit(inputs[0], depth + 1)
    values = apply_unary(node.op, v0, node)
    check_limit(values, limit=(k_table if ft0 else k_phi))
    return (values, ft0)

  # 4. Nút gộp nhánh MULTIEQUAL (hỗ trợ gộp nhiều bảng như T6_dual_table)
  if node.op == "MULTIEQUAL":
    arg_results = [visit(i, depth + 1) for i in inputs]
    ft = any(r.from_table for r in arg_results)
    limit = k_table if ft else k_phi
    values = set().union(*(r.values for r in arg_results))
    check_limit(values, limit=limit)
    return (values, ft)

  # 5. Toán tử nhiều ngôi (INT_ADD, INT_SUB, PTRADD, PTRSUB, INT_LEFT, ...)
  arg_results = [visit(i, depth + 1) for i in inputs]
  ft = any(r.from_table for r in arg_results)
  limit = k_table if ft else k_phi

  # Chốt chặn O(1) chống nổ tích Đề-các trước khi chạy itertools.product:
  # Chặng 3 chuẩn (anchor 1 giá trị + bảng 256 giá trị -> 1 * 256 <= 256) luôn đi qua;
  # ngược lại cộng 2 tập bảng lớn (50 * 50 = 2500 > 256) bị chặn ngay lập tức.
  estimated_product = prod(len(r.values) for r in arg_results)
  if estimated_product > limit:
    raise Refuse("SET_LIMIT")

  values = apply_nary_product(node.op, [r.values for r in arg_results], limit)
  return (values, ft)
```

### 5.4. Đặc tả nâng cấp `BlockMemory` đọc `1 / 2 / 4` byte & Tách hai tầng căn chỉnh
1. **Lưu trữ byte thô thay vì chỉ cắt từ 4-byte:**
   - Trong `BlockMemory.from_elf_bytes()`, lưu trực tiếp các lát byte `(start_addr, raw_bytes)` của mọi phân đoạn/section chỉ đọc `.rodata` (kết hợp Section Headers `SHF_ALLOC & ~SHF_WRITE` từ Bức tường 2).
   - Giữ tương thích ngược với trường `words: dict[int, int]` cho các unit test cũ dựng `BlockMemory.from_dict({addr: word})`.
2. **Hàm đọc tổng quát `read_entry(addr, size)`:**

```text
function read_entry(addr, size):
  if size not in (1, 2, 4):
    raise Refuse("UNSUPPORTED_LOAD_SIZE")
  if addr % size != 0:                       # Căn chỉnh Tầng 1: theo kích thước ô bảng (1/2/4)
    raise Refuse("RV32_ALIGNMENT")
  if is_writable(addr, size):                # Bất biến DE-04: cấm đọc vùng ghi được (.data/.bss)
    raise Refuse("UNSAFE_MEMORY_LOAD")
  raw = read_rodata_bytes(addr, size)        # Trả None nếu nằm ngoài mọi khối .rodata
  if raw is None:
    raise Refuse("UNSAFE_MEMORY_LOAD")
  fmt = {1: "<B", 2: "<H", 4: "<I"}[size]    # Luôn giải nén không dấu; INT_SEXT ở Chặng 3 xử lý dấu
  return struct.unpack(fmt, raw)[0]
```

*(Giữ `read_word(addr, alignment=4)` làm wrapper gọi sang `read_entry(addr, 4)` để không làm gãy caller/test cũ.)*

3. **Tách biệt hoàn toàn 2 tầng kiểm tra căn chỉnh:**

| Tầng kiểm tra | Vị trí áp dụng | Quy tắc căn chỉnh | Lý do tách |
| :--- | :--- | :--- | :--- |
| **Tầng 1 — Dữ liệu bảng `.rodata`** | Trong `read_entry(addr, size)` ở Chặng 2 | `addr % entry_size == 0` (`1`, `2`, hoặc `4` byte) | Bảng offset 1-byte có địa chỉ lẻ (`0x14201`) và bảng 2-byte có địa chỉ bội 2 (`0x14202`) là hợp lệ trên RV32I; sửa dứt điểm `2` ca `RV32_ALIGNMENT` ở Bức tường 2. |
| **Tầng 2 — Địa chỉ đích lệnh máy** | Sau khi kết thúc Chặng 3 (tập `result` cuối cùng) | `target % req_align == 0` (`2` byte với RV32C, `4` byte với RV32I) | Mọi lệnh máy RV32C/RV32I đích của `BRANCHIND` bắt buộc căn chỉnh 2 hoặc 4 byte. |

### 5.5. Danh sách kiểm thử bắt buộc cho Bức tường 3 (M2)
1. **Bảo toàn `T9_set_limit`:** 9 nhánh `MULTIEQUAL` không qua bảng vẫn trả `REFUSED (SET_LIMIT)` với `k_phi = 8`.
2. **Tính cấu hình của `k_phi`:** Cùng đồ thị `3 × 4 = 12` nhánh không qua bảng bị từ chối ở `k_phi = 8` nhưng giải thành công khi truyền `k_phi = 16`.
3. **Bảng `.rodata` lớn:** Bảng 85 nhánh và 256 nhánh (kèm `INT_SEXT` + `INT_ADD(anchor)`) giải thành công với `k_table = 256`; bảng 257 nhánh bị chặn `SET_LIMIT`.
4. **Chốt chặn tích Đề-các 2 bảng:** Phép cộng 2 tập bảng `50 × 50` bị chặn ngay ở $O(1)$ với `SET_LIMIT`, không treo vòng lặp.
5. **Đọc ô `1 / 2 / 4` byte:** Bảng 1-byte (địa chỉ lẻ + offset âm qua `INT_SEXT`) và bảng 2-byte (địa chỉ bội 2, không chia hết cho 4) giải đúng 100%, không báo `RV32_ALIGNMENT` giả; ô 2-byte ở địa chỉ lẻ vẫn bị từ chối đúng `RV32_ALIGNMENT`.
6. **Gộp 2 bảng (`T6_dual_table`):** `MULTIEQUAL` gộp hai nhánh `LOAD(.rodata)` giữ `from_table = True` và giới hạn tổng `<= k_table`.

---

## 6. Bức tường 4: Table Boundary Oracle khoanh biên `.rodata` & Rào chắn nội hàm

### 6.1. Đối chiếu với cơ chế phân block của BPA gốc (NDSS 2021)
Trong bài báo gốc ([BPA_NDSS21.pdf](../../references/papers/BPA_NDSS21.pdf), Kim et al., NDSS 2021), có hai sự thật nền tảng (`[Source fact]`):
1. **BPA gốc tách riêng bảng nhảy `switch` ra khỏi động cơ phân block:** Tại Mục IV-C (tr. 5) và Mục VI-E (tr. 11), BPA dùng bộ heuristic truyền thống để giải trước các bảng nhảy nội hàm (`table-jumps`) ở khâu tiền xử lý dựng DCFG; bộ phân block toàn cục của BPA chỉ nhắm tới lời gọi hàm gián tiếp (`CALLIND`) và `tail-call`.
2. **Cơ chế phân block vùng nhớ toàn cục của BPA (Mục V-B, tr. 6–7) gồm 3 nhịp ("cắm cọc — nhổ cọc — rây qua sàng đầu hàm"):**
   - **Bước 1 (Cắm cọc `PAB` — *Pointer-Arithmetic-Base*):** Quét mã máy để gom các hằng địa chỉ toàn cục đi kèm phép cộng thanh ghi (`addr + r`, `addr + r*scale`) hoặc được nạp vào thanh ghi/ô nhớ. Xếp tăng dần các mốc `PAB` để tạo vạch ngăn giữa các khối.
   - **Bước 2 (Nhổ cọc lọt giữa `struct`):** Ước lượng khoảng địa chỉ tối thiểu mà mỗi `PAB` quét qua trong vòng lặp để xóa các cọc con rơi vào giữa mảng `struct` (ví dụ `445.gobmk`: xóa cọc trường `flag` `1004` nằm trong `[1000..1007]` của mảng `rules[]`), chấp nhận **gộp thô (*coarse-grained*)** nhiều cấu trúc kề nhau để không bỏ sót đích cho CFI (*soundness*). *(Lưu ý: BPA có chia `memory chunks` cho hằng đọc cố định, nhưng hễ đọc qua chỉ số `addr + r*scale` thì vẫn lấy toàn bộ `block`).*
   - **Bước 3 (Sàng lọc bằng danh bạ đầu hàm `AT` — *Address-Taken Functions*):** Khi vơ toàn bộ giá trị trong một block `.rodata`, BPA chỉ giữ các giá trị trùng khít với địa chỉ mở đầu của các hàm từng xuất hiện như hằng số trong chương trình (tìm từ đích `call` trực tiếp và mẫu mở đầu hàm *prologue*). Chuỗi ASCII hay hằng số lẻ tự động rơi rụng, nhưng nếu thiếu cọc giữa hai mảng con trỏ hàm thì BPA vẫn vơ gộp cả hai.

**Ba điểm lệch bản chất khiến Bức tường 4 không thể bê nguyên BPA sang `BRANCHIND` trên RV32I:**
- *Thuận lợi hơn BPA:* Bảng nhảy `switch` luôn là mảng 1 chiều đồng nhất (`1/2/4` byte), không bao giờ là mảng `struct` nhiều trường đan xen, nên **bỏ hoàn toàn Bước 2 (nhổ cọc gộp khối)** của BPA.
- *Ngược chiều hàm mục tiêu:* CFI chấp nhận dư vài hàm, còn Decompiler Ghidra yêu cầu **`0` cạnh nhảy giả xuyên hàm** (chỉ 1 cạnh nhảy sang giữa hàm hàng xóm cũng làm `JumpTable.writeOverride` + `fixupFunctionBody` nuốt hỏng thân hàm bên cạnh).
- *Thiếu cọc đuôi & mất sàng `AT`:* Khi có vùng `.text` ban đầu chưa giải mã hết hoặc bảng nằm ở cuối `.rodata` / trước hằng số không cọc, cái hộp bị hở đuôi; đồng thời đích của `switch` là các nhãn lệnh nội hàm (và ở Lớp `0` chỉ lưu độ lệch tương đối), nên không thể lọc bằng danh bạ đầu hàm `AT` của BPA.

### 6.2. Giải quyết bẫy "con gà — quả trứng" về giới hạn hàm với Bức tường 1
Kiểm tra trực tiếp `extractRawBackwardGraph` trong [CorpusSurveyScan.java](../../../benchmark/ghidra_scripts/CorpusSurveyScan.java#L760-L1025) xác nhận (`[Source fact]`):
1. **`raw_graph` không chứa giới hạn hàm:** Nó chỉ là lát cắt ngược dòng dữ liệu cục bộ quanh `BRANCHIND` (`{ program, site, alignment, root, nodes }`), không có `func_start` hay `func_end`.
2. **Không được dùng `func.getBody()` của Ghidra tại thời điểm giải:** Trên `204` ca lỗi Lớp `0+1`, có `162/204` ca (`79.4%`) đang ở trạng thái mồ côi (`func == null`), và ngay cả ở `42/204` ca đã có `Function`, `func.getBody()` của Ghidra bị **cắt cụt ngay tại lệnh `BRANCHIND` chưa giải được** (toàn bộ các nhánh `case` nằm ở nửa dưới chưa được nối vào thân hàm). Kiểm tra `func.getBody().contains(target)` sẽ bác bỏ nhầm chính các nhánh `case` thật.

**Lời giải — Hệ thống "Cắm cọc kép" trên `.text` và `.rodata`:**
Sau khi Bức tường 1 hoàn tất quét giải mã bù `.text`, hệ thống dựng hai tập cọc tĩnh toàn cục trước khi giải từng điểm nhảy:
- **Tập cọc đầu hàm trên `.text` (`F_stakes`):** Hợp của (i) mọi `entryPoint` trong `FunctionManager` của Ghidra, và (ii) mọi địa chỉ đích của các lệnh gọi hàm trực tiếp (`jal ra, addr` / `CALL`) trên toàn bộ `.text` (cùng biên đầu/cuối section `.text`). Với điểm nhảy tại `site`, hàm hiện tại được kẹp cứng trong nửa khoảng **`[prev_func_entry, next_func_entry)`** (với `prev_func_entry = max { f ∈ F_stakes | f <= site }` và `next_func_entry = min { f ∈ F_stakes | f > site }`), không hề bị cắt cụt tại `BRANCHIND`.
- **Tập cọc khối trên `.rodata` (`R_stakes`):** Hợp của mọi hằng địa chỉ `PAB` rơi vào `.rodata` (gấp hằng từ `auipc/lui + addi`), mọi `data xref`, `symbol` (nếu còn), và biên kết thúc từng section `.rodata`.

### 6.3. Năm bằng chứng thực nghiệm xác định trên toàn bộ `full-v1`
Đo kiểm trực tiếp bằng script xác định trên toàn bộ `204` ca lỗi Lớp `0+1` (Subset A) và `1,182` ca sạch Lớp `0+1` (Subset B) của `corpus-survey-full-v1` ghi nhận 5 kết quả nền tảng (`[Experiment fact]`):

1. **Gấp hằng đệ quy trích xuất `table_base ∈ .rodata` đạt `204 / 204` (`100%`):**
   Trong `raw_graph`, địa chỉ đầu bảng được tạo bởi cây con hằng số (`lui + addi` hoặc `auipc + addi`). Khi gấp hằng đệ quy trên đồ thị, trọn vẹn `204/204` ca (`123` ca Lớp `0` + `81` ca Lớp `1`) đều xác định được `table_base` nằm trong section chỉ đọc `.rodata` (`SHF_ALLOC & ~SHF_WRITE`).
2. **Bẫy byte đệm `0x00` ở cuối bảng Lớp `0` tự triệt tiêu `100%` (`912 / 912` ca Lớp `0`):**
   Trên toàn bộ `912/912` (`100%`) ca bảng nhảy tương đối Lớp `0` của cả corpus (`123` ca lỗi + `789` ca sạch, trên cả GCC lẫn Clang, cả `-O2`, `-Os`, `-fPIC` và non-PIC), trình biên dịch trên RISC-V tiết kiệm thanh ghi bằng cách **nạp duy nhất một địa chỉ `t4 = table_base` (`.L_table` trong `.rodata`) và dùng lại chính `t4` làm `anchor` ở Chặng 3** (`target = LOAD(t4 + idx * stride) + t4`, trong đó ô bảng lưu số âm `.L_case - .L_table`; ví dụ tại `embench-iot/picojpeg` `rv32i_gcc_O2` `site = 0x80001b48`, `t4 = 0x800047a0 ∈ .rodata`).
   - *Hệ quả:* Khi gặp byte đệm căn chỉnh `0x00` ở cuối bảng hoặc cuối `.rodata`, Lớp `0` cho `target = 0 + table_base = table_base ∈ .rodata` (nằm ngoài `.text`), còn Lớp `1` cho `target = 0x0` (cũng nằm ngoài `.text`). **100% vùng đệm `0x00` tự bị loại ngay bởi điều kiện `target ∈ .text`.** *(Để phòng thủ cho cả mã hợp ngữ viết tay nếu đặt `anchor` trong `.text`, bộ giải từ chối thêm đích trỏ ngược vào cụm lệnh nạp bảng trước `site` và cắt chuỗi `0` lặp ở đuôi khi không có `local_guard`).*
3. **Độ phủ của `local_guard` (`BLTU`/`BGEU`) đạt `90.69%` – `98.04%` trên `204` ca lỗi:**
   Quét mã máy `.text` trên `stripped_elf` của `204` ca lỗi Lớp `0+1`: có **`185/204` (`90.69%`)** ca chứa lệnh rẽ nhánh kiểm tra cận không dấu (`bltu`/`bgeu`, opcode `0x63`, `funct3 ∈ {6, 7}`) ngay trong vòng `64` byte trước `site`, và tăng lên **`200/204` (`98.04%`)** trong phạm vi `256` byte trước `site` (chỉ có `4/204` ca vắng `bltu`/`bgeu` trong `256` byte, đều thuộc cùng một mẫu hàm trong `lgc.c` của Lua trên Clang).
4. **Thực tế xếp bảng sát nhau trong cùng một hàm (`embench-iot/picojpeg`):**
   Trong hàm `pjpeg_decode_mcu` (`0x800014b4..0x80003204`), GCC xếp 4 bảng nhảy của 4 câu `switch` nối đuôi khít nhau trong `.rodata` (`0x800047a0`, `0x800047b4`, `0x800047cc`, `0x800047e0`), và ngay sau bảng thứ 4 tại `0x800047f8` là hằng con trỏ `.bss` `0x80400654`. Đuôi bảng 4 bị chặn bởi sàng `.text` (Tầng 3), còn ranh giới giữa bảng 1–2–3 (cùng trỏ vào một hàm) được cắt khít bởi `local_guard` (Tầng 1) và các cọc `PAB` `0x800047b4`, `0x800047cc` (Tầng 2) sau khi Bức tường 1 giải mã bù `.text`.
5. **Phát hiện lỗi "đọc tràn thầm lặng xuyên 5 hàm" của chính Ghidra trên `lua_switch` (`lgc.c:164`) & Quy tắc lỗ trống `SKIP` vs `STOP`:**
   Đối chiếu `1,182` ca "sạch" của Ghidra với `.symtab` (`STT_FUNC`) cho thấy `1,156/1,182` (`97.80%`, gồm `100%` ca GCC) nằm gọn trong `[func_start, next_func_start)`, còn `26` ca ngoại lệ trên Clang `-O2` ở `lgc.c` (ví dụ `propagatemark` tại `site = 0x80018700`, nhúng hàm `getgclist(o)` có các `case` tại mã `5..9` và `38`, `default: return 0` gây *Undefined Behavior* khi giải tham chiếu bên ngoài):
   - *Cách Clang tối ưu:* Bỏ hẳn lệnh `bltu`, đặt bảng 34 ô (cho mã `5..38`) tại `PAB = 0x8004de70`, rồi lùi `-20` byte ngay trong lệnh đọc `lw a1, -20(a1)` (`0x8004de5c + tt * 4`, với `tt` đọc từ `lbu` 1-byte `0..255`). Các lỗ trống không dùng (`10..37`) được điền nhãn rỗng `.L_unreachable` dài **0 byte** đặt ngay sau lệnh `ret` (`0x80018f84`) của `propagatemark` — do dài 0 byte nên nhãn này trùng khít địa chỉ mở đầu của hàm kế tiếp `traverseephemeron` (`0x80018f88`: `addi sp, sp, -64`).
   - *Chứng minh `0x80018f88` là nhánh rỗng không hợp lệ (không phải gọi hàm):* Tại `0x80018700`, `propagatemark` đang giữ khung stack `-32` byte chưa thu hồi (`0x80018f80: addi sp, sp, 32`); nhảy vào `0x80018f88` sẽ làm lệch chồng khung stack và hỏng `ra`.
   - *Cách Ghidra sập bẫy:* Thấy `lbu` (`0..255`) không có `bltu`, Ghidra thay `tt = 0..255` vào `0x8004de5c + tt * 4`, đọc lùi 5 ô vào bảng của hàm `freeobj` phía trên (`freeobj + 0x154`) và đọc tràn 217 ô xuyên qua bảng của `traverseephemeron`, `finishgencycle`, `correctgraylist` phía dưới — gom **31 đích nhảy của 5 hàm khác nhau** mà không phát bất kỳ cảnh báo nào.
   - *Bài học quyết định cho Tầng 3:* Phải phân biệt hai trạng thái không hợp lệ:
     - **`target == next_func_entry` (`0x80018f88`):** Là lỗ trống nhánh rỗng `.L_unreachable` nằm xen giữa bảng thưa $\rightarrow$ **`SKIP` (`continue`)**: loại khỏi tập đích trả về nhưng **tiếp tục đọc** các ô sau nó (nhờ đó cứu trọn vẹn nhánh `case 38` ở ô thứ 33 `0x8004def4` trước khi chạm cọc `.rodata` `0x8004def8`!).
     - **`target` rơi vào giữa thân hàm khác (`freeobj + 0x154`, `traverseephemeron + 0x258`) hoặc ngoài `.text`:** Là đọc tràn thực sự $\rightarrow$ **`STOP` (`break`)** ngay lập tức; đồng thời ở đầu trước không bao giờ đọc lùi về trước mốc `pab_base` (`0x8004de70`) nếu không có `local_guard` xác nhận.

### 6.4. Đặc tả thuật toán 3 tầng `resolve_rodata_table` (Table Boundary Oracle)

```text
function resolve_rodata_table(pab_base, disp_offset, entry_size, stride, local_guard, stage3_eval, ctx):
  # Xác định điểm bắt đầu quét bảng an toàn (chống tràn lùi kiểu lw -20(a1) khi mất guard)
  effective_base = (pab_base + disp_offset) & 0xFFFFFFFF
  if local_guard is not None:
    # Có cận trên N từ nhánh điều kiện cục bộ (vd: idx < N)
    start_addr = effective_base
    max_entries = min(local_guard.upper_bound, k_table)
  else:
    # Không có local_guard: nếu disp_offset < 0 khiến effective_base lùi trước cọc pab_base,
    # kiểm tra ô effective_base; nếu trượt rào chắn hàm thì neo thẳng từ cọc pab_base!
    start_addr = effective_base if disp_offset >= 0 else pab_base
    max_entries = k_table

  # Tầng 2 — Cọc chặn vật lý trên .rodata (mép section .rodata hoặc cọc PAB/xref/symbol kế tiếp)
  rodata_stop = ctx.next_rodata_stake_after(start_addr)   # <= rodata_section_end

  valid_targets = set()
  zero_streak = 0

  for i in range(max_entries):
    entry_addr = start_addr + i * stride
    if entry_addr + entry_size > rodata_stop:
      break                                               # Chạm cọc Tầng 2 -> STOP

    raw_val = block_model.read_entry(entry_addr, entry_size)
    target = stage3_eval(raw_val)                         # Qua Chặng 3 (sext + cộng anchor, hoặc giữ nguyên)

    # Phòng thủ phụ cho mã viết tay đặt anchor trong .text gặp chuỗi padding 0x00
    if local_guard is None and raw_val == 0:
      zero_streak += 1
      if zero_streak >= 2 or ctx.is_dispatch_sequence(target, ctx.site_addr):
        break
    else:
      zero_streak = 0

    # Tầng 3a & 3b — Kiểm định vùng .text, căn chỉnh lệnh (2/4B) & lệnh RV32 hợp lệ (khác 0x0000, không đâm giữa lệnh 4B)
    if not ctx.is_valid_text_instruction_boundary(target, ctx.req_align):
      if local_guard is not None:
        raise Refuse("INVALID_TABLE_TARGET")
      break                                               # Trượt sàng .text khi dò mù -> STOP

    # Tầng 3c — Kiểm định cọc phạm vi hàm [prev_func_entry, next_func_entry)
    if target == ctx.next_func_entry:
      # Nhãn rỗng .L_unreachable cuối hàm trùng đầu hàm kế tiếp -> lỗ trống (HOLE), bỏ qua nhưng ĐỌC TIẾP!
      continue

    if not (ctx.prev_func_entry <= target < ctx.next_func_entry):
      # Rơi sang hàm khác (giữa thân hàm khác hoặc đầu hàm xa) -> đọc tràn thực sự!
      if local_guard is not None:
        raise Refuse("CROSS_FUNCTION_TARGET")
      break                                               # Chạm đất hàm khác khi dò mù -> STOP

    valid_targets.add(target)

  if len(valid_targets) < (1 if local_guard is not None else 2):
    raise Refuse("EMPTY_OR_DEGENERATE_TABLE")

  return valid_targets
```

**Đánh giá phần rủi ro tồn đọng ở block cuối cùng:**
Kịch bản duy nhất còn lại để lọt 1 đích giả nội hàm là khi **cả 3 biến cố** xảy ra đồng thời: (1) mất `local_guard` (chỉ chiếm `1.96%` = `4/204` ca ở phạm vi `256B`), (2) thiếu cọc `.rodata` chặn đuôi (bảng nằm cuối `.rodata` trước hằng số khác `0x00`), và (3) hằng số 32-bit ngoài bảng khi cộng `table_base` tình cờ rơi đúng vào vài trăm byte của `[prev_func_entry, next_func_entry)` và trúng biên lệnh hợp lệ. Với phần tử bảng 4-byte trên RV32, xác suất ngẫu nhiên của biến cố (3) chỉ cỡ $\frac{1000}{2^{32}} \approx 2.3 \times 10^{-7}$ (`< 1` phần 4 triệu), trong khi rào chắn `[prev_func_entry, next_func_entry)` vẫn đảm bảo cứng **`0` cạnh nhảy giả xuyên hàm**.

### 6.5. Danh sách kiểm thử bắt buộc cho Bức tường 4 (M2 & M3)
1. **Có `local_guard` (`BLTU`/`BGEU`):** Đọc chính xác đúng `N` phần tử bất kể phía sau bảng trong `.rodata` là bảng nhảy khác của cùng hàm.
2. **Cọc `.rodata` giữa 2 bảng cùng hàm (`picojpeg` pattern):** Khi vắng `local_guard`, cọc `PAB` của bảng thứ 2 chặn đứng bảng thứ 1 đúng tại ranh giới.
3. **Bẫy padding `0x00` ở block cuối `.rodata`:** Cả Lớp `0` (`anchor == table_base ∈ .rodata`) và Lớp `1` đều dừng sạch khi chạm chuỗi `0x00000000`, không lọt đích giả.
4. **Mẫu lỗ trống & dịch âm kiểu `propagatemark` (`lgc.c`):** Với biểu thức `lw -20(a1)` không có `local_guard` và chứa các lỗ trống `== next_func_entry` ở giữa bảng, bộ giải không tràn lùi sang hàm trên (`freeobj`), bỏ qua (`SKIP`) các ô `next_func_entry`, thu hồi đủ các nhánh nội hàm phía sau lỗ trống, và dừng đúng trước hàm kế tiếp (`0` cạnh xuyên hàm).
5. **Từ chối an toàn khi có đích xuyên hàm dưới `local_guard`:** Trả `REFUSED (CROSS_FUNCTION_TARGET)` thay vì ghi đè làm hỏng `fixupFunctionBody`.

### 6.6. Diễn giải trực quan & Giải đáp 4 thắc mắc trọng tâm (Q&A thực chiến)

Phần này lưu lại nguyên vẹn các ví dụ mã máy và sơ đồ bộ nhớ thực tế trên `full-v1` để tra cứu nhanh mà không cần đọc lại lịch sử thảo luận. *(Phần diễn giải cơ chế "cắm cọc — nhổ cọc — rây qua sàng" của BPA gốc xem tại [block-memory-and-bpa.md](../theory/block-memory-and-bpa.md#5-diễn-giải-trực-quan-cơ-chế-phân-block-vùng-nhớ-toàn-cục-của-bpa-kèm-qa)).*

#### Q1: Ở Bức tường 1, `raw_graph` (hoặc Ghidra) đã có sẵn thông tin giới hạn 1 hàm chưa?
**Chưa hề có.** Đây là bẫy "con gà — quả trứng" rất dễ mắc nếu không soi kỹ mã nguồn:
- Bản thân `raw_graph` (hàm `extractRawBackwardGraph` tại [CorpusSurveyScan.java](../../../benchmark/ghidra_scripts/CorpusSurveyScan.java#L760-L1025)) chỉ là một lát cắt ngược dòng dữ liệu tối đa `256` lệnh quanh điểm nhảy (`{ program, site, alignment, root, nodes }`), không chứa địa chỉ đầu hay cuối hàm.
- Không thể hỏi `func.getBody()` của Ghidra tại thời điểm đang giải bảng nhảy vì: (1) ở `162/204` ca lỗi (`79.4%`), vùng code đang mồ côi nên `func == null`; (2) ở `42/204` ca đã có `func != null`, Ghidra dựng `func.getBody()` bằng cách lần theo các cạnh nhảy đã biết từ đầu hàm — khi tắc ở `BRANCHIND`, toàn bộ các nhánh `case` bên dưới bị đứt lìa nên **`func.getBody()` bị cắt cụt ngay tại `BRANCHIND`**. Nếu kiểm tra `func.getBody().contains(target)` thì sẽ bác bỏ nhầm luôn các nhánh `case` thật!
- **Cách gỡ:** Thay vì hỏi *"thân hàm hiện tại kết thúc ở đâu"*, ta hỏi *"hàm kế tiếp bắt đầu ở đâu"* bằng cách gom tất cả các `entryPoint` sẵn có cộng với mọi địa chỉ đích gọi hàm trực tiếp (`jal ra, addr`) trên `.text` để kẹp `site` giữa hai cọc:
  ```text
     [prev_func_entry]  <=  ...  site (lệnh switch)  ...  <  [next_func_entry]
     ▲                                                        ▲
     Đầu hàm hiện tại                                         Đầu hàm hàng xóm kế tiếp
  ```

#### Q2: Với bảng tương đối Lớp `0` (`đích = base + độ_lệch`), tại sao đọc trúng byte đệm `0x00` lại ra địa chỉ thuộc `.rodata` chứ không phải `.text`?
Nếu trình biên dịch giữ `table_base` (ở `.rodata`) riêng và `base` (ở `.text`) riêng thì `base + 0` đúng là sẽ rơi vào `.text`. Nhưng thực tế trên toàn bộ `912/912` (`100%`) ca Lớp `0` của `full-v1`, GCC và Clang trên RISC-V dùng **mẹo tiết kiệm thanh ghi**: chỉ nạp **duy nhất 1 địa chỉ là đầu bảng `t4 = .L_table` (trong `.rodata`)** rồi dùng chung cho cả lệnh đọc bảng lẫn lệnh cộng đích nhảy.

Ví dụ 6 lệnh máy thật tại `embench-iot/picojpeg` (`rv32i_gcc_O2`, `site = 0x80001b48`):
```asm
# 1. Nạp địa chỉ đầu bảng .rodata vào t4:
0x80001b30: auipc t4, 0x3
0x80001b34: addi  t4, t4, -0x390     # => t4 = 0x800047a0 (nằm trong .rodata!)

# 2. Dùng t4 để đọc độ lệch tại (t4 + idx * 4):
0x80001b38: slli  t5, idx, 2         # t5 = idx * 4
0x80001b3c: add   t5, t5, t4         # t5 = 0x800047a0 + idx * 4
0x80001b40: lw    t5, 0(t5)          # t5 = (.L_case - .L_table), là một số âm (vd: -0x2be8)

# 3. Cộng độ lệch với CHÍNH t4 (0x800047a0) để lùi từ .rodata về .text:
0x80001b44: add   t5, t5, t4         # target = độ_lệch + 0x800047a0 (vd: 0x80001bb8 ∈ .text)
0x80001b48: jr    t5
```
Vì bảng lưu `.L_case - .L_table`, khi đụng phải byte đệm `0x00000000`, phép tính `0 + t4` trả về chính `0x800047a0` (nằm trong `.rodata`, ngoài `.text`) nên bị sàng `.text` loại sạch 100%.

#### Q3: Tại sao chính Ghidra lại đọc tràn thầm lặng xuyên qua 5 hàm trên ca `propagatemark` (`lgc.c:164`) mà không báo lỗi?
Trong mã nguồn Lua (`lgc.c`, dòng 163–177), hàm `getgclist(o)` (được nhúng vào `propagatemark` tại `site = 0x80018700` trên bản build `lua_switch` / `rv32i_clang_O2`) viết:
```c
static GCObject **getgclist (GCObject *o) {
  switch (o->tt) {          // o->tt là biến 1 byte không dấu (0..255)
    case LUA_VTABLE:    ... // mã số = 5
    case LUA_VLCL:      ... // mã số = 6
    case LUA_VUSERDATA: ... // mã số = 7
    case LUA_VTHREAD:   ... // mã số = 8
    case LUA_VPROTO:    ... // mã số = 9
    case LUA_VCCL:      ... // mã số = 38
    default: lua_assert(0); return 0;
  }
}
```
Clang `-O2` thực hiện 3 tối ưu hóa khiến Ghidra sập bẫy:
1. Tạo bảng 34 ô (cho mã `5..38`) đặt ở `0x8004de70`, nhưng không tốn lệnh tính `o->tt - 5` mà **trừ lùi `5 × 4 = 20` byte ngay trong lệnh đọc**: `lw a1, -20(a1)` $\rightarrow$ địa chỉ đọc là `0x8004de5c + (o->tt) * 4`.
2. Vì bên ngoài giải tham chiếu ngay kết quả `*getgclist(o)`, rơi vào `default: return 0` (`NULL`) là *Undefined Behavior* trong C $\rightarrow$ Clang suy luận `o->tt` lúc chạy thật không bao giờ nằm ngoài `5..38` nên **xóa bỏ luôn lệnh kiểm tra biên `bltu`**.
3. Ghidra nhìn mã máy chỉ thấy `o->tt` đọc từ lệnh 1-byte `lbu` (`0..255`) và không có lệnh `if` cản lại, nên thay mù toàn bộ `o->tt = 0, 1, ..., 255` vào `0x8004de5c + (o->tt) * 4` — đọc liền 256 ô:

```text
 Sơ đồ thực tế trong .rodata (lua_switch / rv32i_clang_O2):
 ┌───────────────────────┬──────────────────────────┬───────────────────────────────────┐
 │ 0x8004de5c .. de6c    │ 0x8004de70 .. 0x8004def4 │ 0x8004def8 .. 0x8004e258          │
 │ (5 ô cuối trong bảng  │ (34 ô BẢNG THẬT của      │ (217 ô tiếp theo: bảng switch của │
 │  của hàm freeobj      │  propagatemark, ứng với  │  các hàm hàng xóm đứng dưới:      │
 │  đứng ở phía trên!)   │  o->tt = 5 .. 38)        │  traverseephemeron, correctgray!) │
 └───────────────────────┴──────────────────────────┴───────────────────────────────────┘
   ▲                       ▲                          ▲                                 ▲
 tt = 0..4               tt = 5                     tt = 39                          tt = 255
 (Tràn lùi 5 ô vào       (Đầu bảng thật)            (Tràn xuôi 217 ô sang bảng của
  freeobj + 0x154!)                                  3 hàm kế tiếp!)
```
Do các ô hàng xóm cũng là địa chỉ lệnh hợp lệ trong `.text`, Ghidra gom nhầm **31 đích của 5 hàm khác nhau** vào một lệnh `switch` mà không phát bất kỳ cảnh báo nào. Hệ thống cắm cọc kép của Bức tường 4 chặn đứng cả hai đầu: đầu trước neo tại `pab_base = 0x8004de70` (loại `freeobj + 0x154`), đầu sau dừng tại cọc `.rodata` `0x8004def8` và rào chắn hàm `< 0x80018f88`.

#### Q4: Giá trị `0x80018f88` (`== traverseephemeron + 0x0`) trong các ô trống của bảng `propagatemark` là một lần tối ưu gọi hàm trực tiếp hay là nhánh rỗng không hợp lệ?
**Chắc chắn 100% là nhánh rỗng không hợp lệ (0 lệnh), không phải gọi hàm.** Bằng chứng nằm ở 4 lệnh máy ngay tại ranh giới `0x80018f80..0x80018f88`:
```asm
# Cuối hàm propagatemark:
0x80018f80: addi sp, sp, 32       # Trả lại 32 byte khung stack của propagatemark
0x80018f84: ret                   # Kết thúc hàm propagatemark
.L_unreachable:                   # <-- Nhãn rỗng lấp lỗ trống (dài 0 byte, không sinh lệnh!)

# Đầu hàm traverseephemeron ngay sát dưới:
0x80018f88: addi sp, sp, -64      # Mở khung stack mới 64 byte của traverseephemeron
```
- Lúc đang đứng ở lệnh `switch` (`0x80018700`), `propagatemark` vẫn đang giữ khung stack `-32` byte chưa dọn; nếu nhảy thẳng vào `0x80018f88` (`addi sp, sp, -64`), ngăn xếp `sp` sẽ bị lệch chồng chéo và sập chương trình khi `ret`. Do nhãn `.L_unreachable` dài 0 byte nên trình liên kết xếp đầu hàm `traverseephemeron` đè trùng lên đúng địa chỉ `0x80018f88`.
- **Tại sao phải xử lý là `SKIP` (`continue`) chứ không được `STOP` (`break`)?**
  Trong 34 ô của bảng `propagatemark` (`0x8004de70..def4`), Ô `4` (`0x8004de80`) và Ô `6..32` (`0x8004de88..def0`) đều chứa lỗ trống `0x80018f88`, trong khi nhánh thật `case 38` nằm tận Ô `33` (`0x8004def4 -> propagatemark + 0x2a8`). Nếu gặp `target == next_func_entry` mà `STOP` ngay ở Ô `4` thì sẽ đánh mất Ô `5` và Ô `33`; còn xử lý là `SKIP` (không đưa `0x80018f88` vào tập đích nhưng vẫn đọc tiếp tới cọc `0x8004def8`) giúp thu hồi trọn vẹn **6/6 nhánh `case` thật** với **`0` cạnh xuyên hàm**.
