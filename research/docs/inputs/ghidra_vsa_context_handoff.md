# CONTEXT HANDOFF — GHIDRA JUMP-TABLE / VSA / RISC-V PROJECT

_Last updated: 2026-10-18_

## 1. Mục tiêu tổng thể của đề tài

Đề tài hiện tại tập trung vào:

**Khảo sát và cải thiện phục hồi đích nhảy gián tiếp cục bộ trên RISC-V trong Ghidra bằng phân tích tập giá trị (Value-Set Analysis).**

Bối cảnh chính:

- Kiến trúc mục tiêu: **RV32I**
- Định dạng binary: **ELF32 little-endian**
- Phạm vi: **intraprocedural / local**
- Vị trí phân tích chính: **raw `BRANCHIND`**
- Mục tiêu cuối: phục hồi đúng tập target của indirect jump, ghi target trở lại Ghidra, cải thiện CFG và decompilation
- Không nhắm tới:
  - interprocedural indirect-call analysis tổng quát
  - return analysis
  - self-modifying code
  - mutable-memory jump table phức tạp
  - toàn bộ memory VSA

---

## 2. Phát hiện quan trọng nhất đến hiện tại

### 2.1. Ghidra **đã có VSA thật**

Không được viết trong luận văn:

> “Ghidra không có VSA”  
> “Đề tài xây VSA cho Ghidra từ đầu”

Ghidra đã có một subsystem VSA với các thành phần chính:

- `ValueSet`
- `ValueSetRead`
- `ValueSetSolver`
- `CircleRange`
- `Widener`
- fixed-point iteration
- branch constraints
- xử lý `MULTIEQUAL`

Về bản chất, đây là một abstract interpretation intraprocedural trên P-code/SSA.

`ValueSetSolver` bắt đầu từ các tập giá trị tối thiểu, lan truyền qua P-code cho đến khi hội tụ, có widening để xử lý vòng lặp.

### 2.2. Abstract domain chính là `CircleRange`

Ghidra không dùng arbitrary exact powerset làm domain mặc định.

`CircleRange` biểu diễn:

- modular interval
- có thể có stride/step
- phù hợp để compact hóa range lớn
- nhưng có thể over-approx khi tập giá trị sparse, low-cardinality và không khớp một stride/range duy nhất

Ví dụ cần lưu ý:

```text
Giá trị thật:
{0, 4, 12}

Một range/stride đơn có thể phải bao phủ thêm:
8
```

Với data-flow thông thường thì over-approx có thể chấp nhận được.

Nhưng với **control-flow target**, over-approx có thể tạo ra **fake CFG edges**, nên precision quan trọng hơn.

---

## 3. Ghidra dùng VSA hiện tại để làm gì?

Các use case đã xác nhận trong source:

### 3.1. Stack/load alias reasoning

`Heritage::analyzeNewLoadGuards()` dùng value-set analysis để ước lượng:

> một `LOAD` có thể alias tới vùng stack nào

Sau khi heritage/SSA hoàn thành, Ghidra dùng VSA để tính range địa chỉ stack mà LOAD có thể chạm tới.

### 3.2. Range inspection

Decompiler có command dạng:

```text
analyze range full|partial <varnode>
```

để chạy VSA trên current function.

### 3.3. VSA hiện tại **không phải pass toàn cục cho mọi BRANCHIND**

Đây là điểm quan trọng đối với đề tài.

---

## 4. Jump-table pipeline của Ghidra hiện tại

Jump-table recovery chủ yếu dựa trên subsystem riêng:

- `JumpBasic`
- `JumpBasic2`
- `PathMeld`
- `GuardRecord`
- `JumpValuesRange`
- emulation / address-table reconstruction

### 4.1. `JumpBasic`

Source mô tả đây là model phổ biến nhất:

- phép tính tương đối straight-line từ switch variable đến `BRANCHIND`
- switch variable bị giới hạn bởi một hoặc nhiều guards
- unnormalized switch variable được phục hồi qua một số transform cơ bản

### 4.2. `PathMeld`

`PathMeld` có thể chứa nhiều data-flow path:

- path có thể split rồi rejoin
- tìm các Varnode xuất hiện trên mọi path
- dùng chúng làm candidate switch variables

=> Không được nói:

> “Ghidra chỉ xử lý một path”

Câu an toàn hơn:

> Ghidra có hỗ trợ multi-path ở một số shape, nhưng jump-table recovery vẫn dựa trên model chuyên biệt chứ không phải generic value-set solving cho mọi data-flow shape.

### 4.3. `JumpBasic2`

`JumpBasic2` được tạo để xử lý một failure class của `JumpBasic` khi có quá nhiều path.

Nhưng nó **không phải multi-path solver tổng quát**.

Source mô tả shape chính:

```text
một default-value path
+
một normal-switch path
```

Do đó các structure như:

```text
special1
   \
    merge1
   /
special2
      \
       merge2 -> arithmetic -> BRANCHIND
      /
normal
```

là candidate hợp lý để vượt khỏi model.

---

## 5. Quan hệ giữa VSA và jump-table recovery

### Kết luận hiện tại

Không nên viết:

> “Jump table của Ghidra không dùng value analysis”

Câu này quá mạnh.

Jump-table subsystem có dùng:

- `CircleRange`
- guards
- range reasoning
- symbolic/path model

Nhưng qua source search hiện tại:

- **generic `ValueSetSolver` không có direct call site rõ ràng từ `jumptable.cc`**
- `ValueSetSolver` được gọi ở các vị trí như `heritage.cc` và `ifacedecomp.cc`
- jump-table recovery dùng machinery riêng

### Cách framing chính xác

> Ghidra đã có generic VSA trong decompiler core, nhưng jump-table recovery chủ yếu dựa trên model chuyên biệt (`JumpBasic`, `JumpBasic2`, `PathMeld`, guards, emulation). Đề tài khảo sát liệu có thể tái sử dụng và/hoặc mở rộng VSA hiện có để hỗ trợ phục hồi target của `BRANCHIND`.

Đây là framing hiện tại nên giữ.

---

## 6. Hướng đề tài đã thay đổi

### Không nên dùng framing cũ

```text
“Xây dựng VSA cho Ghidra”
“Áp dụng VSA vào Ghidra”
```

vì Ghidra đã có VSA.

### Framing mới

Một trong hai câu sau phù hợp hơn:

> **Ứng dụng và mở rộng Value-Set Analysis hiện có của Ghidra cho phục hồi đích nhảy gián tiếp trên RISC-V.**

hoặc:

> **Cải thiện phục hồi đích nhảy gián tiếp trong Ghidra bằng phân tích tập giá trị trên High P-code.**

---

## 7. Hai nhánh đóng góp có thể xảy ra

### Nhánh A — Integration contribution

Nếu `ValueSetSolver` hiện tại đã recover được đủ target trong failure case:

```text
JumpBasic/JumpBasic2
        ↓
       fail / thiếu
        ↓
ValueSetSolver
        ↓
candidate target values
        ↓
validation
        ↓
bổ sung CFG edges
```

Đây là hướng thấp rủi ro, phù hợp ĐATN engineering.

### Nhánh B — Domain contribution

Nếu `ValueSetSolver` hiện tại cũng thiếu precision:

```text
ExactFiniteSet <= K
        +
CircleRange fallback
        ↓
Hybrid domain
```

Ý tưởng:

- exact set cho sparse low-cardinality target
- fallback sang CircleRange khi domain lớn
- tránh fake target do over-approx

Đây là hướng nghiên cứu mạnh hơn.

### Lưu ý

Không được claim arbitrary finite set luôn “tốt hơn” CircleRange.

Trade-off:

- exact finite set: precision tốt với sparse small set
- CircleRange: scalable hơn với range lớn/loop

---

## 8. Testcase quan trọng nhất: `T3_nested`

Trong tài liệu đồ án hiện tại:

- Ghidra 12.0.4: recover 2/3 target
- Ghidra 12.1.4: recover 2/3 target
- finite-set prototype trên High P-code: recover 3/3
- ground truth được xác minh độc lập từ binary

Pattern:

```text
A ----\
       MULTIEQUAL -> t1 ----\
B ----/                       MULTIEQUAL -> arithmetic -> BRANCHIND
C --------------------------/
```

Ý nghĩa:

- nested data convergence
- arithmetic after merge
- target không đi theo một straight-line expression đơn giản

### Không được claim quá mức

Hiện chưa được viết:

> “T3_nested là pattern phổ biến do GCC/Clang sinh ra”

Vì mới là controlled counterexample.

Cần benchmark compiler để xác nhận mức độ thực tế.

---

## 9. Tình huống thực tế có thể tương ứng với `T3_nested`

Các source-level situation hợp lý:

### 9.1. State-machine dispatcher

```c
if (error)
    next = 0;
else {
    if (mode == FAST)
        next = state + 1;
    else
        next = state + 2;
}

switch (next) {
    ...
}
```

SSA có thể thành:

```text
state+1     state+2
   \          /
    MULTIEQUAL
         \
          MULTIEQUAL <- error/default path
               |
            normalize
               |
           jump table
               |
             JALR
```

### 9.2. Parser / protocol state machine

Nhiều nhánh tính `next_state`, merge nhiều lần rồi dispatch.

### 9.3. Coroutine / async dispatcher

Compiler-generated state transitions có thể tạo nhiều path và indirect dispatch.

### 9.4. Computed goto

GCC extension:

```c
goto *targets[idx];
```

Có thể tạo benchmark rõ ràng cho indirect jump.

---

## 10. Các edge case đang nghiên cứu

Quy ước trong báo cáo hiện tại:

- A = có bằng chứng trực tiếp
- B = có cơ sở từ source/design
- C = giả thuyết cần kiểm chứng

Đây chỉ là **ký hiệu nội bộ**, không phải standard học thuật.

### EC-1. Multi-path derivation

Base/index được hình thành từ nhiều path.

VSA tiềm năng: cao.

### EC-2. Nested merge + arithmetic (`T3_nested`)

Đã có testcase nội bộ.

VSA tiềm năng: rất cao.

### EC-3. Không suy ra được bounds

Tài liệu đào tạo Ghidra nói warning “too many branches” có thể xuất hiện khi decompiler không xác định được bounds của switch variable.

VSA có thể giúp nếu branch constraints đủ tốt.

### EC-4. Nhiều special/default path

Vượt shape hai-path của `JumpBasic2`.

Cần benchmark RV32I.

### EC-5. PIC/PIE, signed relative offsets, multi-level table

Có issue thực tế.

VSA thuần không đủ nếu phải đi qua dynamic LOAD.

### EC-6. Sparse domain / missing case

Có issue thực tế và động lực cho exact finite-set.

### EC-7. “Too many branches” trong state-machine/coroutine/control-flow lớn

Có issue thực tế.

Cần phân biệt root cause.

### EC-8. Indirect jump bị hiểu thành indirect call

Có issue thực tế.

Nếu root cause là target calculation thì VSA có thể giúp.

Nếu root cause là ISA/SLEIGH semantics thì VSA không giúp.

### EC-9. Processor semantics / addressing-mode modeling sai

VSA không phải giải pháp chính.

### EC-10. Upstream analysis sai

Ví dụ constant folding / function boundary / semantics sai.

VSA chạy sau có thể chỉ khuếch đại kết luận sai.

---

## 11. Một nguyên tắc cực kỳ quan trọng: traceability của “bằng chứng”

Bản `report.docx` hiện tại có citation số `[1] ... [15]`, nhưng cách trình bày chưa tốt.

Khi viết bản mới, mỗi edge case nên có cấu trúc:

```text
Edge case:
...

Mức bằng chứng:
A / B / C

Bằng chứng:
- tên issue / paper / source file / testcase

Nguồn trực tiếp:
- URL / file / commit / source path

Nguồn thực sự chứng minh điều gì:
- claim hẹp, chính xác

Điều chưa được chứng minh:
- hypothesis / extrapolation
```

Ví dụ:

```text
EC-5 PIC/PIE relative offsets

Mức bằng chứng:
A

Bằng chứng:
Ghidra Issue #8049

Nguồn trực tiếp:
https://github.com/NationalSecurityAgency/ghidra/issues/8049

Chứng minh:
Ghidra đã fail với một dạng table dùng signed relative offsets / multi-stage address calculation.

Không chứng minh:
mọi PIC jump table đều fail.
```

---

## 12. Nguồn đang dùng trong báo cáo edge-case

### Ghidra source

- `jumptable.hh`
- `jumptable.cc`
- `rangeutil.hh`
- `rangeutil.cc`
- `heritage.cc`
- `ifacedecomp.cc`

### Paper

- H. Nguyen, S. Priyadarshan, R. Sekar  
  **Scalable, Sound, and Accurate Jump Table Analysis**  
  ISSTA 2024  
  DOI: `10.1145/3650212.3680301`

### Ghidra issues đã đưa vào báo cáo

- #8049 — PIC / relative offset / complex tables
- #8892 — Clang-20 coroutine/async, too many branches
- #6282 — missing switch case
- #8817 — V850 switch not recognized / jump as call
- #6694 — Borland C++ switch / CS-relative
- #9191 — x86-64 jump-table recovery failure / upstream modeling
- #2030 — MIPS too many branches
- #6674 — V850 too many branches
- #2452 — SuperH too many branches
- #7064 — 68HC05 incorrect indexed jump semantics

### Internal evidence

`DoAn(1).pdf`

T3_nested:

- Ghidra baseline 2/3
- finite-set prototype 3/3
- ground truth from binary

---

## 13. Benchmark architecture hiện tại

Benchmark nên chạy backend bằng CLI để:

- reproducible
- batch-friendly
- agent-friendly
- đo runtime dễ
- CI-compatible

Nhưng user-facing workflow nên có GUI.

### Core architecture

```text
Python Benchmark Runner
        |
        +--> GCC / Clang
        |
        +--> objdump / readelf
        |
        +--> Ghidra analyzeHeadless
                 |
                 +--> Java Ghidra script
                         |
                         +--> BRANCHIND
                         +--> jump-table baseline
                         +--> High P-code
                         +--> ValueSetSolver
                         +--> JSON
        |
        +--> compare with ground truth
        |
        +--> TP / FN / FP
        +--> precision / recall
        +--> runtime
        +--> reject reason
```

### Vai trò công nghệ

Python:

- orchestration
- compile
- run processes
- collect JSON
- evaluate
- export results

Java Ghidra script:

- Decompiler API
- High P-code
- `BRANCHIND`
- jump targets
- `ValueSetSolver`

Không nên viết lại `ValueSetSolver` bằng Python nếu research question là:

> “VSA có sẵn của Ghidra có giải được failure của jump-table pipeline không?”

---

## 14. GUI benchmark manager

User không muốn mỗi lần test phải thao tác một đống file/CLI.

Workflow mong muốn sau setup:

```text
Open app
  ↓
New/Edit testcase
  ↓
Select compiler
  ↓
Select optimization
  ↓
Set/verify ground truth
  ↓
RUN
  ↓
View result
```

### GUI nên có

#### Setup

- Ghidra path
- GCC path
- Clang path
- objdump/readelf
- workspace

#### Test Cases

- list
- new
- edit
- clone
- delete
- source code
- expected labels / target set
- notes

#### Run

- GCC / Clang
- `-O0/-O1/-O2/-O3/-Os`
- Run / Stop
- progress

#### Results

- Ghidra targets
- VSA targets
- ground truth
- TP
- FN
- FP
- precision
- recall
- runtime
- reason for reject/failure

#### Logs

- compiler stdout/stderr
- Ghidra logs
- script errors

### Công nghệ GUI đề xuất

Để agent dựng nhanh:

**Streamlit**

```bash
streamlit run app.py
```

Sau này nếu cần desktop app đẹp hơn thì dùng PySide6.

### Nguyên tắc kiến trúc

GUI **không chứa benchmark logic**.

Cả CLI và GUI đều gọi:

```python
BenchmarkRunner.run(config)
```

Như vậy:

```text
Human:
GUI -> BenchmarkRunner

Agent/CI:
CLI -> BenchmarkRunner
```

---

## 15. Test-case data model nên gọn

Không để người dùng quản lý thủ công nhiều file.

Mỗi testcase nên có manifest nội bộ, ví dụ:

```yaml
id: B2
name: nested_merge_arithmetic

source:
  file: test.c

ground_truth:
  labels:
    - target_0
    - target_1
    - target_2

compiler:
  gcc: true
  clang: true

optimization:
  - O2
  - O3
```

GUI ẩn YAML này.

Người dùng chỉ thấy:

```text
Name
Source
Ground Truth
Compiler
Optimization
Run
```

---

## 16. Bộ benchmark đề xuất

### B0 — Flat merge

Control case.

### B1 — Nested merge, không arithmetic

Đo riêng ảnh hưởng merge depth.

### B2 — Nested merge + arithmetic

T3_nested class.

### B3 — Multiple special/default paths

Thử vượt `JumpBasic2`.

### B4 — Sparse set

Ví dụ:

```text
{0, 4, 12}
```

So sánh CircleRange vs exact finite-set.

### B5 — Guard xa switch / multiple guards

Đo khả năng bounds/constraints.

### B6 — PIC relative offsets

Có thể cần memory semantics.

### B7 — Two-level table

Đánh giá giới hạn LOAD/table modeling.

### B8 — State-machine / coroutine-like

Đo path/state explosion.

### B9 — Negative control cho ISA/lifter problem

Chứng minh VSA không chữa mọi failure.

---

## 17. Compiler matrix đề xuất

```text
GCC
Clang
```

Optimization:

```text
-O0
-O1
-O2
-O3
-Os
```

Khi phù hợp:

```text
-fPIC
-PIE
```

Mỗi run nên lưu:

- source
- compiler/version
- flags
- ELF binary
- disassembly
- raw P-code
- High P-code
- baseline targets
- VSA targets
- ground truth
- runtime
- reject reason

---

## 18. Metrics

Target-level:

- TP
- FN
- FP
- Precision
- Recall
- F1

System-level:

- runtime
- nodes visited
- max set size
- reject rate
- reason distribution

CFG/decompiler-level:

- correct CFG edges
- false CFG edges
- missing CFG edges
- decompilation improvement

---

## 19. Research Questions hiện tại

### RQ1

Những data-flow/control-flow shape nào làm jump-table model hiện tại của Ghidra bỏ sót hoặc không phục hồi target trên RV32I?

### RQ2

`ValueSetSolver` hiện có của Ghidra, nếu áp dụng vào input của `BRANCHIND`, khắc phục được bao nhiêu failure case mà không tăng false positive?

### RQ3

Khi VSA hiện tại chưa đủ, nguyên nhân nằm ở:

- `CircleRange`
- branch constraints
- unsupported operation
- LOAD/memory semantics
- widening
- state explosion
- upstream analysis

?

### RQ4

Hybrid:

```text
ExactFiniteSet + CircleRange
```

có cải thiện precision cho sparse low-cardinality targets với chi phí chấp nhận được không?

### RQ5

Việc ghi target phục hồi trở lại Ghidra có cải thiện CFG và decompilation không?

---

## 20. Thí nghiệm quan trọng nhất cần làm tiếp

Trước khi viết thêm algorithm mới:

```text
T3_nested
    ↓
BRANCHIND input Varnode
    ↓
run existing ValueSetSolver
    ↓
observe result
```

Cần ghi:

- ValueSet ở từng Varnode quan trọng
- CircleRange cuối
- branch constraints
- MULTIEQUAL merges
- có qua unsupported op không
- có widening không
- có LOAD không

### Hai outcome

#### Outcome A

`ValueSetSolver` thấy đủ 3 target, JumpBasic chỉ 2/3.

=> Strong evidence:

```text
capability already exists
but jump-table pipeline does not exploit it
```

Đề tài thiên về integration.

#### Outcome B

`ValueSetSolver` cũng fail / over-approx / unknown.

=> Trace root cause.

Đề tài thiên về extension/domain design.

---

## 21. Các claim phải tránh

Không viết:

> Ghidra không có VSA.

Không viết:

> Ghidra không xử lý MULTIEQUAL.

Không viết:

> Jump-table recovery hoàn toàn không dùng value/range analysis.

Không viết:

> Generic `ValueSetSolver` chắc chắn không liên quan gì đến jump-table internals.

Câu an toàn:

> Không tìm thấy direct call-site của generic `ValueSetSolver` từ `jumptable.cc` trong source hiện khảo sát; jump-table recovery sử dụng machinery riêng và shared range abstractions.

Không viết:

> T3_nested là pattern phổ biến do GCC/Clang sinh ra.

Chưa được chứng minh.

Không viết:

> mọi warning “Too many branches” có cùng root cause.

Không đúng.

Không viết:

> exact finite-set luôn tốt hơn CircleRange.

Không đúng.

Không viết:

> VSA có thể sửa lỗi ISA/SLEIGH semantics.

Không đúng.

---

## 22. File đã tạo trong cuộc trò chuyện

### `report.docx`

Nội dung:

- nghiên cứu edge cases jump-table recovery
- 10 edge-case groups
- evidence level
- benchmark proposal
- research questions
- references

Vấn đề hiện tại:

- citation có tồn tại nhưng traceability chưa đủ trực quan
- mỗi edge-case nên được sửa thành dạng:
  - evidence
  - direct source
  - what source proves
  - what remains hypothesis

### `Ghidra_JumpTable_EdgeCases_v2.docx`

Bản có thêm giải thích ký hiệu nội bộ:

- A/B/C
- M1-M5
- EC-x
- B0-B9
- RQx
- TP/FN/FP
- K

Lưu ý:

- A/B/C là internal convention, không phải standard
- B0-B9: B = Benchmark, không phải evidence level B

---

## 23. Tài liệu đồ án chính

File:

```text
DoAn(1).pdf
```

Nội dung thực sự quan trọng chủ yếu ở Chương 1.

Các phần về sau còn nhiều template placeholder.

Do đó:

- không được coi mọi nội dung trong file là implementation đã hoàn tất
- cần phân biệt:
  - achieved
  - planned
  - template text

### Đã kiểm chứng

- T3_nested failure
- finite-set prototype 3/3
- baseline Ghidra 2/3
- ground truth độc lập

### Chưa hoàn tất / đang planned

- full Java Ghidra extension
- auto write/override flow refs
- broad GCC/Clang evaluation
- runtime/scalability
- CFG/decompiler impact analysis

---

## 24. SJA positioning

SJA là paper 2024:

**Scalable, Sound, and Accurate Jump Table Analysis**

Không được nói:

> Ghidra đã dùng SJA lâu rồi

Không đúng.

SJA là research method riêng, paper so sánh với Ghidra baseline.

SJA không phải synonym của jump-table analysis trong Ghidra.

Framing nên là:

> Khác với các nghiên cứu tổng quát như SJA, đề tài tập trung khảo sát và khắc phục một lớp failure cụ thể của Ghidra trên RV32I bằng cách tái sử dụng/mở rộng VSA có sẵn.

---

## 25. Phiên bản Ghidra / reproducibility

Experiments hiện dùng:

- Ghidra 12.0.4
- Ghidra 12.1.4

Một số source research gần đây dùng current NSA Ghidra GitHub default branch.

Do đó:

- khi viết claim version-exact cho thesis, phải fetch source/tag của **12.1.4**
- không được tự động giả định current master giống hoàn toàn 12.1.4

---

## 26. Câu tóm tắt ngắn nhất cho chat mới

Nếu cần hiểu project chỉ trong vài dòng:

> Ghidra đã có generic VSA (`ValueSetSolver` + `CircleRange`) trong decompiler core, nhưng jump-table recovery hiện chủ yếu dựa trên model riêng (`JumpBasic`, `JumpBasic2`, `PathMeld`, guards, emulation). Đề tài đang chuyển từ “xây VSA cho Ghidra” sang “tái sử dụng và nếu cần mở rộng VSA hiện có để hỗ trợ phục hồi target của `BRANCHIND` trên RV32I”. Controlled testcase `T3_nested` hiện cho thấy Ghidra 12.0.4/12.1.4 recover 2/3 target trong khi finite-set prototype trên High P-code recover 3/3. Thí nghiệm quyết định tiếp theo là chạy chính `ValueSetSolver` hiện có trên input của `BRANCHIND` trong `T3_nested` để phân biệt “pipeline integration gap” và “abstract-domain precision gap”.

---

## 27. Next actions đề xuất

1. Fetch exact Ghidra 12.1.4 source cho:
   - `jumptable.hh`
   - `jumptable.cc`
   - `rangeutil.hh`
   - `rangeutil.cc`
   - `heritage.cc`

2. Trace exact T3_nested failure:
   - JumpTable recovery entry
   - JumpBasic
   - PathMeld
   - determining varnodes
   - guard/range recovery
   - JumpBasic2 fallback

3. Chạy `ValueSetSolver` trực tiếp trên BRANCHIND input.

4. Ghi kết quả ra JSON:
   - baseline
   - VSA
   - ground truth

5. Chốt nhánh đề tài:
   - integration-only
   - hoặc hybrid ExactFiniteSet + CircleRange

6. Refactor benchmark thành:
   - `BenchmarkRunner`
   - CLI
   - Streamlit GUI

7. Sửa `report.docx` để mỗi edge case có evidence traceability rõ ràng.

---

## 28. Style yêu cầu khi tiếp tục ở chat khác

- Trả lời bằng tiếng Việt.
- Phân biệt rất rõ:
  - fact từ source
  - fact từ experiment
  - inference
  - hypothesis
- Không suy diễn nguyên nhân exact của T3_nested nếu chưa trace source/debug.
- Không tự đặt ký hiệu mà không giải thích.
- Nếu đưa claim “có bằng chứng”, phải chỉ rõ:
  - bằng chứng nào
  - link/file/source nào
  - source đó chứng minh chính xác điều gì
  - điều gì vẫn chưa được chứng minh
- Với claim về Ghidra version-specific hoặc source internals, ưu tiên official NSA GitHub source/tag.
