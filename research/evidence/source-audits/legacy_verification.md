# Kiểm chứng độc lập sản phẩm cũ RISC-V-disassembler

Ngày kiểm tra: 17/10/2026. Repository được đọc tại `D:/BT/RISC-V-disassembler`.

## Kết luận có thể sử dụng trong báo cáo chính

Sản phẩm cũ chạy được và có giá trị tái sử dụng làm hạ tầng RV32I/ELF32 và baseline. Đã biên dịch mới toàn bộ 44 Java production files, 25 Java test files và chạy **110/110 tests thành công**. Đã dựng phản ví dụ qua chính `CodeDiscoveryEngine`: hai đường đi chọn hai bảng, mỗi bảng chứa hai target; ground truth là bốn target nhưng engine chỉ lấy hai, recall tại site bằng **0,5**. Đây là bằng chứng trực tiếp rằng hạn chế nhiều predecessor tồn tại trong sản phẩm cũ.

Tuy nhiên, báo cáo cũ cần sửa ba diễn giải quan trọng: `State.join()` không được gọi trong production; discovery worklist không phải solver đạt fixpoint cho state/target; ba ELF jump-table test hiện tại thực tế dùng `jalr ra,0(t2)` được decoder phân loại `CALL`, chưa trực tiếp kiểm thử phạm vi indirect jump tương ứng `BRANCHIND` của đề tài mới.

Không thể suy ra từ kết quả này rằng Ghidra cũng bỏ sót các ca tương ứng, rằng miền tập hữu hạn là ý tưởng mới, hoặc rằng prototype hoàn chỉnh đã được triển khai. Các phát biểu đó cần bằng chứng riêng.

## 1. Phiên bản và cách chạy

- HEAD: `6ee86e5bb45a6fa02273028fe69e9d7330768fda`.
- Working tree có nhiều thay đổi tài liệu/sample. **`git diff HEAD -- src pom.xml` không có khác biệt.** Vì vậy source/test được kiểm tra khớp HEAD; không đánh đồng toàn bộ working tree với trạng thái commit.
- Lưu trạng thái: `analysis/legacy/git-head.txt`, `git-status.txt`, `source-vs-head.diff`.
- `source_sha256.csv`: SHA256 của 78 đầu vào gồm production/test source, pom và test resources. `samples` ngoài test resources được copy phục vụ các unit test dùng đường dẫn tương đối; không được coi là đồng nhất HEAD nếu working tree đã sửa.
- Compiler/runtime: Java 21.0.8. Dùng `javac --release 21`, JavaFX 21.0.2 từ cache, JUnit Jupiter 5.10.2 và Platform 1.10.2 từ cache.
- Chạy lại từ workspace: `powershell -ExecutionPolicy Bypass -File analysis/legacy/Run-Audit.ps1`. Script chỉ đọc repo cũ và Maven cache; mọi class, log, temp, bản copy sample được ghi vào `analysis/legacy/`.
- Đây là chạy test trực tiếp bằng JUnit Launcher sau khi biên dịch mới, **không phải chạy Maven lifecycle, kiểm tra đóng gói/shade, JaCoCo hay kiểm thử GUI**. Không tải dependency mạng, không dùng class/JAR build cũ trong `target` của repo.

## 2. Đối chiếu giả thuyết với bằng chứng

| Nhận định | Kết luận kiểm chứng | Bằng chứng |
|---|---|---|
| Parser/decoder/pipeline của Project 2 là hạ tầng có thật | Xác nhận source và chạy test | `ElfLoader.java:64–72,82–94,106–118`: ELF32, little-endian, EM_RISCV; `DisassemblyPipeline.java:61–66`: load → adapt/resolve → discovery → emit. Toàn bộ suite 110 pass |
| Resolver đã tích hợp, không phải module bỏ quên | Xác nhận source và runtime | `CodeDiscoveryEngine.java:140–181`: mọi `jalr` có semantic gọi buildState, extractStructure, bound, resolveTargets rồi thêm edges/targets. `samples.log` và `probe.log` thấy đúng chuỗi gọi |
| `buildState` xử lý đầy đủ nhiều predecessor | Phủ nhận bằng source và phản ví dụ | `IndirectBranchResolver.java:213–246`: tối đa 20 lệnh, predecessor `.findFirst()` ở dòng 222, đảo thành một đường tuyến tính. Đảo thứ tự edge đổi state từ 4160 sang 4176 |
| Khác nhau qua `State.join` thành Unknown | Xác nhận riêng API, cần sửa cách diễn giải runtime | `State.java:52–75`; probe API thực tế trả Unknown. Tìm `State.join` toàn `src`: chỉ định nghĩa và ba lần gọi trong `StateTest.java:41,52,62`, không có caller production |
| Sửa riêng join sẽ chữa prototype | Phủ nhận | Caller production không dùng join; phải sửa traversal/solver, cách hợp state và cách revisit site, không chỉ thân hàm join |
| Worklist discovery đã là fixpoint analysis | Phủ nhận cách gọi mạnh này | `CodeDiscoveryEngine.java:104–105` bỏ seed đã decode; `130–131` không decode lại lệnh; resolver chạy trên snapshot tại lúc đầu gặp jalr. Có worklist mở rộng vùng code nhưng chưa có dependency invalidation/reanalysis khi CFG/state thay đổi |
| Pattern hiện hỗ trợ bảng tuyệt đối | Xác nhận | `IndirectBranchResolver.java:34–48,115–155,538–577`: nhận LOAD(Base+index*scale), đọc little-endian word thành target cuối |
| Đã hỗ trợ bảng offset tương đối tổng quát | Phủ nhận | `CodeBase + LOAD(TableBase+index*scale)` không khớp matcher; probe xác nhận absolute=true, relative=false. `resolveTargets` không cộng CodeBase, không sign-extend offset và luôn đọc 4 byte |
| Semantic AST hiện bao quát đủ RV32I để tái dùng nguyên vẹn | Phủ nhận | Decoder nhận mnemonic `andi/sub/srli/srai/...` nhưng để semantic null. Ví dụ thực tế ANDI ghi đè t0 bị bỏ qua, state giữ giá trị cũ |
| Test cũ đủ chứng minh BRANCHIND recovery mạnh | Phủ nhận | Ba sample đều raw `0x000380e7`, operands `[ra,0(t2)]`, type CALL. Integration tests chỉ đếm addi 10/20/30/40, không assert exact target set/edge provenance |

Các đường dẫn source trong bảng đều tương đối với `src/main/java/org/hello/riscvdisassembler/`; tên `State.java` thuộc `core/discover/indirect/domain/`, resolver thuộc `core/discover/indirect/`, discovery thuộc `core/discover/`, decoder thuộc `core/decode/`, loader thuộc `adapters/input/elf/`, pipeline thuộc `app/pipeline/`.

## 3. Các thí nghiệm đã thực sự thực hiện

### 3.1. Bài kiểm tra gộp hai predecessor

`AuditProbe.java` tạo CFG có hai predecessor cùng ghi `t0`, một cho 0x1040 và một cho 0x1050. Gọi **hàm gốc đã compile mới** `IndirectBranchResolver.buildState` trên cùng instruction set:

```text
first=A: ImmediateExpr[value=4160]
first=B: ImmediateExpr[value=4176]
expected target set {4160,4176}
```

Đây là kiểm thử cấp API với CFG tổng hợp, chưa qua ELF/decoder. Nó cô lập chính xác sai khác do thứ tự predecessor. Một lời gọi riêng `State.join` cho hai singleton này trả `UnknownExpr`; không dùng kết quả đó để giải thích runtime production.

### 3.2. Hai bảng hội tụ qua engine thật

CFG kiểm soát trong probe có guard `a0<2`, rồi tùy `a1` chọn base 0x2000 hoặc 0x2010. Sau merge, tính `base + (a0<<2)`, LOAD, `jalr`. Bảng thứ nhất chứa 0x1040,0x1044; bảng thứ hai chứa 0x1050,0x1054. Cả hai lựa chọn đều khả thi; bytes bảng thật được đặt trong BinaryImage. Probe chạy **`CodeDiscoveryEngine`, resolver, đọc memory gốc**, dùng một `InstructionDecoder` nhỏ trả về các IR đã biết để loại nhiễu từ decoding.

```text
truth=[4160,4164,4176,4180]
recovered=[4160,4164]
precision=1; recall=0.5; exact-match=false
```

Không có symbol nào seed sẵn các case. Các địa chỉ case thực sự chỉ được khám phá qua recovered edges. Vì vậy kết quả không phải hiệu ứng đếm instruction được seed trước. Đây là phản ví dụ đủ để bác bỏ tính đầy đủ của resolver trên lớp CFG này; **không phải kết quả baseline Ghidra và chưa phải ELF/compiler-generated benchmark**.

### 3.3. Thiếu semantic gây giữ giá trị cũ

Probe decode ba machine words thật `0x000022b7,0x0002f293,0x00028067`, tương ứng:

```text
lui  t0,2        # t0=8192
andi t0,t0,0     # t0=0
jalr x0,t0,0
```

Decoder gốc nhận đúng ANDI nhưng `semantic=null`. `buildState` chỉ cập nhật với AssignExpr, nên trả `t0=8192` thay vì concrete `0`. Thí nghiệm này chứng minh không được xem semantic IR hiện tại là đầy đủ hoặc mặc nhiên sound. Chưa khẳng định ca này sinh sai jump-table edge: đây là kiểm tra state/transfer, không phải kết quả resolver cuối.

### 3.4. Chạy ELF sample thật

`SampleAudit.java` đọc ba ELF trong test resources qua loader/adapter/decoder/discovery gốc:

| Sample | Site | Type | Kết quả quan sát |
|---|---|---|---|
| simple | 0x80000020 | CALL | guard bound=4, bốn outgoing target/call edges |
| equiv_class | 0x8000002c | CALL | guard bound=4, bốn outgoing target/call edges |
| exceed_threshold | 0x800000fc | CALL | bound=null; còn một edge fallthrough do semantics CALL |

Vì engine không gắn loại/provenance vào `ControlFlowEdge`, không được đếm mọi outgoing edge của jalr là target do resolver tìm thấy. Trong ca threshold, một outgoing edge không chứng minh resolver phục hồi được một target.

Sample simple đặt `a0=2` cố định từ đầu nhưng analyzer vẫn chủ ý xét bốn case. Cần phân biệt tập candidate của cấu trúc switch với tập target thực sự khả thi từ entry của binary. Tập bốn case không thể được dùng máy móc làm ground truth reachable-target toàn chương trình.

## 4. Kế hoạch tái sử dụng cụ thể

| Thành phần | Tái sử dụng để làm gì | Việc cần làm trước khi dùng trong nghiên cứu |
|---|---|---|
| ELF loader/adapter, BinaryImage/Section/Symbol | Đọc dữ liệu, ánh xạ file offset ↔ virtual address trong prototype RV32I | Giữ phạm vi ELF32 little-endian; không tuyên bố ELF64/RV64/relocation/dynamic loader support. Read-only memory policy cần thêm vì BinarySection hiện chỉ giữ executable flag |
| RV32I syntax decoder + InstructionIr | Phát hiện site, tạo corpus kiểm soát, in assembly và debug | Tách jump/call/return. Với benchmark BRANCHIND dùng `jalr x0,0(reg)`; xác nhận bytes thật |
| Semantic AST | Contract nhỏ cho thử nghiệm độc lập | Bổ sung transfer còn thiếu hoặc kill destination về Unknown khi gặp write chưa hỗ trợ. Thêm width/signedness, giữ x0=0, semantics `jalr & ~1`. `lb/lbu` và `lh/lhu` hiện cùng kiểu MemoryLoadExpr, chỉ lưu size nên chưa đủ phân biệt mở rộng dấu |
| Discovery + CFG models | Baseline và khung thu thập edge/site | Phải thay tuyến truy ngược một predecessor; thiết kế worklist state/target có revisit thực sự nếu muốn gọi fixed-point. Phân loại direct edge, indirect edge, call fallthrough và trạng thái complete/incomplete |
| IndirectBranchResolver | Baseline tuyệt đối hiện tại; tài liệu failure modes | Đóng băng kết quả baseline trước khi sửa. Không quảng bá như SJA đầy đủ. Matcher có cả nhánh đảo operands SHIFT_LEFT mặc dù phép dịch không giao hoán (`115–129`), cần loại khỏi evaluator mới |
| State/Expression/substitution | Mã tham chiếu và fixture cho bài toán hợp state | Finite-set domain cần thiết kế riêng; sửa join đơn độc không tác dụng. Kiểm soát correlations khi Cartesian product nhiều biến; TOP không đồng nghĩa tập rỗng |
| Test/resources và harness | Regression nhanh, mẫu format và chiến lược negative test | Sửa corpus CALL→jump đúng mục tiêu, input symbolic, exact target sets, case merge nhiều predecessor/loop, signed relative load, unsupported write. Không dùng count addi làm metric nghiên cứu |
| JSON/CFG/text emitters, CLI/UI | Xuất kết quả/debug/demo | Đủ để trình diễn; không phải đóng góp nghiên cứu chính |

Nếu sản phẩm cuối là **Ghidra extension**, phần tái sử dụng trực tiếp chủ yếu là benchmark, test ideas, ground-truth/measurement harness và specification. Không coi `State` hay AST Java của repo là P-code/SSA sẵn dùng; cần viết adapter/evaluator theo Varnode/PcodeOp và API Ghidra. Parser/decoder riêng giúp đối chứng nhưng Ghidra đã có hạ tầng tương ứng, không nên duy trì hai pipeline đầy đủ trong MVP nếu không có mục tiêu đo cụ thể.

## 5. Sửa nội dung cũ và giới hạn kết luận

1. Thay câu “runtime join khác nhau thành Unknown” bằng “runtime hiện chọn một predecessor; join có cùng giới hạn biểu diễn nếu được sử dụng, nhưng đang chỉ có trong unit test”.
2. Thay “iterative refinement/fixpoint đã có” bằng “recursive discovery có bổ sung target vào worklist; chưa re-evaluate state/site khi đồ thị thay đổi”.
3. Giữ nhận định “hạ tầng dùng được” nhưng bỏ suy luận “vì có đủ class nên chỉ cần sửa ít”. Thiếu semantic, loop, dependency, target validation và benchmark đúng scope là công việc thật.
4. Không kế thừa điểm sao về novelty, độ khả thi hoặc tính sound như dữ kiện đã được đo. Test pass chứng minh suite hiện có chạy được; phản ví dụ chứng minh limitation cục bộ; cả hai chưa cho biết frequency trên binary thực tế.
5. Legacy gap đã được xác nhận. Ghidra gap, mức cải thiện trên compiler-generated code và novelty so với literature phải được kiểm chứng độc lập. Relative-table gap chỉ được xác nhận cho **resolver cũ**, không mặc nhiên là khoảng trống mới của Ghidra/nghiên cứu.

Artifacts kiểm tra: `analysis/legacy/AuditProbe.java`, `SampleAudit.java`, `RunLegacyTests.java`, `Run-Audit.ps1`, `probe.log`, `samples.log`, `tests.log`, `source_sha256.csv`.
