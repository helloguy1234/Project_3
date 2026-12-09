# Từ điển thuật ngữ (Project Glossary)

Từ điển này thống nhất tên gọi cho các khái niệm dùng chung trong phân tích nhảy gián tiếp RV32I trên Ghidra, bộ giải ghép của Hướng A và quy trình đánh giá.

## Bộ giải và thế hệ kiến trúc

**Finite-Set Backward Evaluator (v1)**:
Bộ giải thế hệ đầu tiên duyệt ngược trên đồ thị **High P-code SSA**, tính chính xác số học địa chỉ trong ngưỡng hẹp và chỉ cho phép đọc vùng nhớ chỉ đọc.
_Avoid_: BPA-Lite (khi chỉ phiên bản mới hoặc khi ngụ ý bỏ độ lệch số học).

**Hybrid 3-Stage Evaluator (v2)**:
Bộ giải ghép ba chặng của Hướng A, cắt truy ngược chỉ số động tại bảng hằng chỉ đọc (Chặng 1-2) rồi chiếu chính xác độ lệch mã lệnh để thu hồi đích nhảy (Chặng 3).
_Avoid_: BPA-Lite.

**Intraprocedural Jump Site**:
Vị trí một lệnh nhảy gián tiếp (`BRANCHIND`) mà mọi đích hợp lệ đều nằm bên trong cùng một hàm đang thực thi, thường sinh ra từ cấu trúc `switch-case`.
_Avoid_: Indirect call, **Tail-Call** (vốn chuyển luồng sang hàm khác).

**Tail-Call**:
Lời gọi hàm ở dòng cuối hàm được trình biên dịch tối ưu thành lệnh nhảy trực tiếp sang đầu hàm đích, dễ bị nâng lệnh thành `BRANCHIND` nhưng thuộc nhóm **Sound Refusal**.
_Avoid_: Switch jump table.

## Biểu diễn đồ thị và mốc địa chỉ bảng nhảy

**High P-code SSA**:
Đồ thị luồng dữ liệu bậc cao do bộ dịch ngược Ghidra dựng sau khi khôi phục khung hàm, biến gán một lần và nút gộp nhánh `MULTIEQUAL`.
_Avoid_: Raw IR.

**Raw P-code**:
Tập phép toán trung gian dịch thẳng từng lệnh máy sau bước giải mã lệnh, luôn trích xuất được ngay cả khi bộ dịch ngược không dựng được **High P-code SSA**.
_Avoid_: Decompiler IR.

**Unified Def-Use Graph**:
Đồ thị định nghĩa - sử dụng trung gian chuẩn hóa đầu vào từ cả **High P-code SSA** lẫn **Raw P-code** để lõi của **Hybrid 3-Stage Evaluator (v2)** xử lý đồng nhất.
_Avoid_: Raw dump.

**PAB Base**:
Hằng địa chỉ gốc trong phân đoạn chỉ đọc `.rodata` được nạp vào thanh ghi để làm điểm xuất phát cho phép tính con trỏ bảng nhảy (`pab_base`).
_Avoid_: `table_base` (dùng chung gây nhầm với địa chỉ đã dịch lùi).

**Effective Table Base**:
Địa chỉ bắt đầu lập chỉ mục thực tế tại nút đọc bảng sau khi cộng độ lệch tĩnh âm hoặc dương vào **PAB Base** (`effective_base`).
_Avoid_: `table_base`.

**Stage-3 Anchor**:
Hằng địa chỉ gốc được cộng với phần tử đọc ra từ bảng hằng ở Chặng 3 để tính ra địa chỉ lệnh đích trong vùng mã thực thi (`stage3_anchor`).
_Avoid_: `table_base`, `base` (mơ hồ).

**Stage-3 Projection**:
Hàm biến đổi một biến ánh xạ từng phần tử thô trong bảng hằng sang địa chỉ lệnh đích (`stage3_project`), dùng để kiểm tra biên bảng ngay trong lúc quét.
_Avoid_: Backward slice.

## Khoanh biên, kiểm soát an toàn và đánh giá

**Exact-First Block-Fallback**:
Chiến lược tại nút đọc bộ nhớ: chạy tập hữu hạn chính xác trước, chỉ chuyển sang quét khối `.rodata` khi nhánh chỉ số vướng biến động nhưng gốc con trỏ vẫn thuộc phân đoạn chỉ đọc.
_Avoid_: Unconditional block scan.

**Local Guard**:
Lệnh rẽ nhánh kiểm tra cận trên không dấu của chỉ số bảng ngay trước điểm nhảy (`local_guard`), cung cấp số lượng phần tử tối đa cho **Table Boundary Oracle**.
_Avoid_: Global range check.

**Dual Staking**:
Cơ chế cắm cọc kép trên tệp nhị phân: dựng tập cọc đầu hàm trên `.text` và tập cọc tham chiếu/khối trên `.rodata` làm ranh giới tĩnh cho **Table Boundary Oracle**.
_Avoid_: `func.getBody()` (bị cắt cụt ngay tại `BRANCHIND` chưa giải).

**Table Boundary Oracle**:
Bộ dò biên bảng ba tầng kết hợp **Local Guard**, cọc `.rodata` của **Dual Staking**, và sàng địa chỉ lệnh nội hàm để chặn đọc tràn trên **Stripped ELF**.
_Avoid_: Heuristic table sizer.

**Unreachable Hole**:
Ô trống trong bảng nhảy thưa trỏ tới nhãn rỗng 0-byte ở cuối hàm hiện tại (trùng địa chỉ đầu hàm kế tiếp), phải bỏ qua (`SKIP`) thay vì dừng quét sớm (`STOP`).
_Avoid_: **Cross-Function False Edge**.

**Orphan Site**:
**Intraprocedural Jump Site** nằm trong vùng mã lệnh chưa được giải mã hoặc chưa gắn vào bất kỳ đối tượng hàm hợp lệ nào của Ghidra.
_Avoid_: Dead code.

**Cross-Function False Edge**:
Cạnh nhảy sai nối một **Intraprocedural Jump Site** sang thân hoặc đầu của một hàm khác, gây hỏng cấu trúc hàm khi dịch ngược.
_Avoid_: **Unreachable Hole**.

**Sound Refusal**:
Hành vi từ chối trả về tập đích một cách tường minh khi biểu thức vượt ngoài giả định an toàn, như đọc vùng nhớ ghi được, con trỏ hàm, **Tail-Call**, hoặc phương trình hai ẩn động ở Chặng 3.
_Avoid_: Empty target set.

**Stripped ELF**:
Tệp thực thi ELF đã lược bỏ bảng ký hiệu và thông tin gỡ rối DWARF để kiểm định khả năng phục hồi độc lập ngoài thực tế.
_Avoid_: Debug binary.

## Quy chuẩn chuyển đổi sang văn phong học thuật tiếng Việt (Luận văn & Slide bảo vệ)

Mục này lưu dài hạn quy chuẩn ánh xạ từ thuật ngữ, mã quản lý và cách gọi nội bộ trong repo sang văn phong học thuật tiếng Việt dùng trong quyển luận văn (`DoAn_Report/`) và slide bảo vệ. Mọi mã quản lý nội bộ (`full-v1`, `pilot-b1`, `Hướng A`, `Mức A2`, `M1`–`M5`, `DE-01`–`DE-13`, `v2`, `Spec #1`) chỉ dùng trong bộ nhớ `.agents/` và hồ sơ kỹ thuật nội bộ, không đưa vào văn bản nộp hội đồng.

| ID | Cách viết nội bộ / dịch thô | Chuẩn học thuật tiếng Việt | Quy tắc sử dụng |
|---|---|---|---|
| **R01** | `corpus C biên dịch full-v1` | **tập mẫu thực nghiệm chương trình C biên dịch** (324 tệp ELF32) | Bỏ hẳn mã `full-v1`, `pilot-b1`, `Hướng A`, `M4`, `DE-09`/`DE-10`; chỉ mô tả cấu thành thực nghiệm (324 tệp ELF32 từ 9 dự án C dưới 12 cấu hình). |
| **R02** | `9 kho mã nguồn mở` | **9 dự án mã nguồn mở viết bằng C** | Dùng "dự án" hoặc "chương trình/thư viện" thay cho "kho". |
| **R03** | `chưa phục hồi sạch` / `thu hồi sạch` / `tỷ lệ sạch` | **phục hồi không đầy đủ hoặc thất bại** / **phục hồi đầy đủ** / **tỷ lệ phục hồi đầy đủ** | Định nghĩa tường minh một lần ở Chương 4 (có bảng nhảy hợp lệ và không còn cảnh báo dịch ngược lỗi hay thiếu nhánh). |
| **R04** | `Lớp 0+1` | **nhóm bảng nhảy tĩnh cấu trúc chuẩn** (hoặc **bảng nhảy `switch` trong `.rodata`**) | Ở Tóm tắt, Mở đầu, Kết luận: chỉ dùng tên ngữ nghĩa. Ở Chương 4 (sau bảng phân loại): ghi kèm ký hiệu, ví dụ *bảng nhảy tĩnh (Nhóm 0--1)*. |
| **R05** | `nhóm 6b` / `rò rỉ nhóm 6b` | **nhóm lệnh gọi gián tiếp qua con trỏ hàm** / **nhận diện nhầm (dương tính giả)** | Tuyệt đối không dùng "rò rỉ" cho dương tính giả. Viết: *0/294 trường hợp nhận diện nhầm trên nhóm lệnh gọi qua con trỏ hàm*. |
| **R06** | `Lớp 2b` (`vmbreak`) | **nhóm nhảy tính toán động (`computed goto`) dưới `-fPIC`** | Giải thích rõ ngữ nghĩa thay vì chỉ ghi mã `2b`. |
| **R07** | `cạnh giả xuyên hàm` / `DWARF false edges` | **cạnh điều khiển sai lệch xuyên biên hàm** (đối chiếu DWARF; tiêu đề cột ngắn: **Cạnh sai xuyên biên hàm (DWARF)**) | Giữ nguyên `DWARF`, luôn dịch `false edges` sang tiếng Việt; **bắt buộc định nghĩa tường minh 1 câu ở lần xuất hiện đầu** (cạnh CFG nối nhầm từ một điểm nhảy nội hàm sang thân/đầu của một hàm khác do đọc tràn bảng nhảy, làm hỏng cấu trúc hàm khi dịch ngược). |
| **R08** | `Ghidra cơ sở` | **Ghidra mặc định (phiên bản 12.1.4)** hoặc **Ghidra nguyên bản** | Tránh dịch cứng chữ *baseline* thành "cơ sở". |
| **R09** | `vi kiểm chuẩn phản ví dụ` | **bộ 12 ca kiểm thử có kiểm soát** (đóng vai trò phản ví dụ) | Nhấn rõ mục đích kiểm chứng cơ chế lỗi; tránh ghép 4 từ Hán-Việt nặng nề. |
| **R10** | `Hybrid 3-Stage Evaluator v2` / `kiến trúc ghép lai 3 chặng` | **bộ đánh giá kết hợp ba chặng** / **kiến trúc phân tích kết hợp ba chặng** (tiếng Anh: *three-stage hybrid evaluator*) | Bỏ từ "ghép lai", bỏ hậu tố `v2` và không chêm nguyên cụm tên tự đặt trong ngoặc đơn; khi phân biệt hai thế hệ thì gọi *nguyên mẫu ban đầu* và *kiến trúc mở rộng ba chặng*. |
| **R11** | `Tier 1 (infra-only)` / `Tier 2 (full)` | **cấu hình Tầng 1 (chỉ tiền xử lý hạ tầng)** / **cấu hình Tầng 2 (đầy đủ thuật toán và kiểm duyệt biên hàm)** | Trong Chương 4 có thể chú thích ngắn cờ dòng lệnh tương ứng (`--mode=infra-only`, `--mode=full`) ở phần thiết lập thực nghiệm. |
| **R12** | `cắm cọc kép` (`F_stakes`, `R_stakes`) | **cơ chế xác định mốc biên kép** (tập mốc biên hàm $\mathcal{F}$ và mốc biên dữ liệu chỉ đọc $\mathcal{R}$) | Tránh từ lóng "cắm cọc" trong văn bản nộp hội đồng. |
| **R13** | `khung phân tích` (`framework`) | Giữ nguyên **`framework`** | Tiếng Việt không dùng "khung" tương đương `framework` cho nền tảng phần mềm; giữ nguyên từ tiếng Anh gốc. |
| **R14** | `vi thao tác chuẩn hóa tối giản (micro-operations)` | Giữ nguyên **`micro-operations`** (có thể chú thích ngắn là phép toán nguyên tử mức thanh ghi ở lần xuất hiện đầu) | Bỏ bản dịch 1-1 dài dòng; giữ nguyên `micro-operations`. |
| **R15** | `bổ cứu bổ sung (complementary fallback pass)` | **bước phân tích bổ trợ** (hoặc **chặng phân tích dự phòng khi cơ chế mặc định thất bại**) | Bỏ cặp lặp nghĩa "bổ cứu bổ sung" và tránh dịch cứng từng chữ. |
| **R16** | `bộ giải dịch ngược` | **bộ dịch ngược** (`decompiler`) | Bỏ chữ "giải" thừa trong "bộ giải dịch ngược". |
| **R17** | Nhồi tên hàm/biến/lớp nội bộ (`sweepUndefinedRange()`, `callFStakes`, `CLEANED_BY_INFRA`, `FiniteSetEvaluator`, `CallStakeScanner`) làm chủ ngữ trong văn xuôi & sơ đồ (Chương 3–6) | **Tách biệt tầng khái niệm và tầng mã nguồn (áp dụng toàn quyển)** | Văn xuôi và sơ đồ ở mọi chương (kể cả Chương 5, 6) chỉ dùng **vai trò và cơ chế** làm chủ ngữ bằng tiếng Việt chuẩn; đặt tên ký hiệu nội bộ trong ngoặc đơn khi thật cần đối chiếu và gom toàn bộ tên class/hàm/biến cài đặt vào một **Bảng ánh xạ kiến trúc – mã nguồn** riêng ở Chương 4. |
| **R18** | Tiêu đề mục kiểu ghép `"A và B"` khi hai vế không phải hai chủ đề độc lập | **Tiêu đề đi thẳng vào trọng tâm duy nhất** | Không ghép cơ học `"A và B"` gây hiểu nhầm thành hai phần rời rạc (ví dụ: Mục 3.4.3, Mục 3.7). |
| **R19** | Câu tự giải thích cấu trúc kiểu AI (`"Không lặp lại đặc tả chi tiết ở Chương 4"`, `"Chương này mô tả/phân tích..."`) | **Mở chương bằng tóm tắt trực tiếp nội dung chính** | Xóa sạch mọi câu meta tự nói về cấu trúc hoặc nhắc lại vai trò của chương. |
| **R20** | `gây bùng nổ miền giá trị trong VSA` | **gây phình rộng tập giá trị ước lượng của biến do nhiễu xấp xỉ tích lũy trong VSA** | Phân biệt rõ: không phải "bùng nổ miền giá trị" (abstract domain), cũng không phải quá nhiều đích thật, mà là phép hợp khoảng làm tăng nhiễu (over-approximation) khiến ước lượng mất độ chính xác, không dùng được để dựng CFG. |
| **R21** | Dịch cứng `pipeline`, `overhead`, `ground truth`, `wrapper` | `pipeline` → **chuỗi xử lý** / **quy trình phân tích**; giữ nguyên tiếng Anh cho **`overhead`**, **`ground truth`**, **`wrapper`** | Giữ nguyên các thuật ngữ chuyên ngành phổ biến (`framework`, `micro-operations`, `overhead`, `ground truth`, `wrapper`); dịch tự nhiên `pipeline` sang "chuỗi xử lý" hoặc "quy trình phân tích". |
| **R22** | Cụm danh từ ghép mơ hồ tác nhân kiểu `"X từ Y"` (`"biên hàm từ FunctionManager của Ghidra"`) | **Viết rõ động từ quan hệ / tác nhân tạo ra dữ liệu** (`"ranh giới hàm do trình quản lý hàm của Ghidra suy luận ra"`) | Tránh viết rút gọn kiểu `"X từ Y"` dễ gây hiểu nhầm giữa thuộc tính nội tại của `Y` với kết quả `Y` suy luận/trả về; đồng thời bỏ mã nội bộ (`DE-12`) khỏi văn bản. |
