# Content Bank — Kho Lưu Trữ Dữ Liệu Kỹ Thuật Đồ Án Tốt Nghiệp

> **Mục đích tài liệu**: Tài liệu này đóng vai trò kho lưu trữ nội bộ (internal planning document) chứa toàn bộ các đoạn văn, phát biểu kỹ thuật, số liệu thực nghiệm và phân tích sâu được rút ra từ Chương 1 trong đợt tái cấu trúc Phase 1 (Task T-20261021-02).
> Tài liệu này **không phải văn bản luận văn**, mà là kho tư liệu có nguồn gốc (provenance) được phân loại theo các Ngân hàng dữ liệu (Banks A--F) từ `WRITING_BRIEF.md`, sẵn sàng để tái sử dụng đúng vị trí ở Chương 2, 3, 4, và 5.

---

## Danh mục các ngân hàng dữ liệu (Bank Mapping Overview)

| Ngân hàng | Chủ đề | Điểm đến dự kiến | Mức xác thực (Truth Category) |
|---|---|---|---|
| **Bank A** | Nghiên cứu liên quan (Related Work) | Chương 2 (Mục 2.2) | Literature fact / Source fact |
| **Bank B** | Cơ chế hiện tại của Ghidra & Disassembler tiền đề | Chương 2 (Mục 2.3, 2.4); Chương 4 (Mục 4.1, 4.10) | Source fact / Audit fact |
| **Bank C** | Bằng chứng thực nghiệm thất bại (Failure Evidence) | Chương 2 (Mục 2.5); Chương 4 (Mục 4.8, 4.10) | Experiment fact |
| **Bank D** | Nền tảng lý thuyết & Kiến trúc (Theory) | Chương 3 (Mục 3.3, 3.4, 3.5, 3.6, 3.7) | Source fact / Literature fact |
| **Bank E** | Phương pháp & Giải thuật phân tích (Method) | Chương 4 (Mục 4.3, 4.4, 4.5, 4.6); Chương 5 (Mục 5.1, 5.2) | Design / Feasibility fact |
| **Bank F** | Kết quả thực nghiệm & Định hướng mở rộng (Results) | Chương 4 (Mục 4.7, 4.9, 4.10, 4.11); Chương 5 (Mục 5.4) | Experiment fact / Hypothesis |

---

## Bank A — Nghiên cứu liên quan (Related Work)

### Item A.1: Phục hồi Jump Table bằng Lát cắt ngược và Lan truyền bản sao (Cifuentes & Van Emmerik)
- **Điểm đến**: Chương 2 (Mục 2.2: Các nghiên cứu và hướng tiếp cận liên quan).
- **Mức xác thực**: Literature fact / Source fact.
- **Chứng cứ / Nguồn thẩm quyền**:
  - Paper: C. Cifuentes và M. Van Emmerik, "Recovery of jump table case statements from binary code", *Science of Computer Programming*, 2001. DOI: `10.1016/S0167-6423(01)00014-4`.
  - Evidence audit: `research/analysis/evidence/prior_art_verification.md` (Item 1).
- **Nội dung kỹ thuật gốc rút từ Chương 1**:
  > "Bài toán phục hồi bảng nhảy từ mã máy đã được khảo sát qua nhiều nghiên cứu trong lĩnh vực kỹ nghệ dịch ngược. Cifuentes và Van Emmerik [2001] đã sớm đề xuất kỹ thuật lát cắt chương trình ngược (backward slicing) kết hợp lan truyền bản sao (copy propagation) để tái tạo biểu thức tính toán đích từ mã nhị phân."
- **Hướng dẫn sử dụng ở Chương 2**:
  - Trình bày nguyên lý backward slicing trên mã máy/IR của Cifuentes: cô lập các chỉ lệnh đóng góp vào thanh ghi nhảy gián tiếp và lan truyền hằng số/biểu thức chỉ số.
  - Phân tích ưu điểm: đặt nền móng cho việc tách biệt logic tính toán địa chỉ đích khỏi luồng điều khiển chung.
  - Phân tích hạn chế: chủ yếu tập trung vào các dạng bảng nhảy tuyến tính liên tục với biểu thức địa chỉ dạng `base + index * scale`; gặp khó khăn khi biểu thức tính đích bị phân mảnh hoặc rẽ nhánh phức tạp qua nhiều khối cơ bản.

### Item A.2: Phân tích bảng nhảy bằng Diễn giải trừu tượng và Giới hạn con trỏ (SJA - Nguyen et al.)
- **Điểm đến**: Chương 2 (Mục 2.2); Chương 4 (Mục 4.11: Thảo luận và hạn chế).
- **Mức xác thực**: Literature fact.
- **Chứng cứ / Nguồn thẩm quyền**:
  - Paper: H. Nguyen, S. Priyadarshan, R. Sekar, "Scalable, Sound, and Accurate Jump Table Analysis", *Proceedings of the 33rd ACM SIGSOFT International Symposium on Software Testing and Analysis (ISSTA '24)*, pp. 541--552, 2024. DOI: `10.1145/3650212.3680301`.
  - Evidence audit: `research/analysis/evidence/prior_art_verification.md` (Item 2).
- **Nội dung kỹ thuật gốc rút từ Chương 1**:
  > "Gần đây, nghiên cứu SJA của Nguyen và các cộng sự [ISSTA 2024] đã ứng dụng lý thuyết giải thích trừu tượng nhằm nâng cao tính chính xác và khả năng mở rộng của phân tích bảng nhảy... Phương pháp tập giá trị hữu hạn không nhằm thay thế các phương pháp phân tích tổng quát hơn như SJA."
- **Hướng dẫn sử dụng ở Chương 2 & 4**:
  - SJA xây dựng miền trừu tượng con trỏ mã có cấu trúc (structured code-pointer domain) và phân tích cận (bounds analysis) để bảo đảm tính an toàn (soundness) và khả năng co giãn trên các binary lớn.
  - Cần lưu ý: Số liệu thực nghiệm của SJA là trên dataset tác giả công bố (x86/x64, ARM), không phải trên tập kiểm chuẩn RV32I của đồ án; không được so sánh số liệu trực tiếp như một baseline cùng điều kiện.
  - Phân tích trade-off: Phân tích tập giá trị hữu hạn cục bộ trong đồ án tập trung giải quyết các ca rẽ nhánh dữ liệu lồng nhau có tập đích nhỏ ($K \le 8$) ở mức intra-procedural trên High P-code, có chi phí nhẹ và thích hợp làm phân tích bổ trợ cục bộ.

### Item A.3: Bộ kiểm chuẩn dòng điều khiển gián tiếp NEAT / SUNBench25
- **Điểm đến**: Chương 2 (Mục 2.2); Chương 4 (Mục 4.8: Thiết kế benchmark và ground truth).
- **Mức xác thực**: Literature fact / Source fact.
- **Chứng cứ / Nguồn thẩm quyền**:
  - Paper: T. Nelson et al., "NEAT: A Benchmark for Indirect Control Flow Recovery", *Static Analysis Symposium (SAS 2026)*.
  - Pinned commit: `f169137e24c8c76595c59458e4ddcff985c2767a` tại `benchmark/integrations/neat/upstream.json`.
- **Nội dung kỹ thuật gốc rút từ Chương 1**:
  > "Bên cạnh đó, các bộ kiểm chuẩn như NEAT [SAS 2026] cũng phản ánh nỗ lực xây dựng các tập dữ liệu có tập đích chuẩn gắn liền với mã thực thi để đánh giá năng lực khôi phục dòng điều khiển."
- **Hướng dẫn sử dụng ở Chương 2 & 4**:
  - NEAT (và SUNBench25) cung cấp các test case tối thiểu (minimal cases) có ground truth được thiết kế chặt chẽ.
  - Lưu ý: Bộ kiểm chuẩn upstream của NEAT tập trung vào định dạng ELF/PE trên x86-64. Bộ vi kiểm chuẩn RV32I của đồ án kế thừa phương pháp luận và cấu trúc tổ chức ground truth của NEAT, nhưng được biên soạn và kiểm chứng riêng cho RV32I ELF32.

---

## Bank B — Cơ chế của Ghidra & Disassembler tiền đề

### Item B.1: Pipeline phân tích Jump Table của Ghidra và các mô hình JumpBasic / JumpBasic2
- **Điểm đến**: Chương 2 (Mục 2.3: Cơ chế phục hồi jump table hiện tại của Ghidra); Chương 4 (Mục 4.1).
- **Mức xác thực**: Source fact (được xác nhận qua kiểm tra mã nguồn chính thức của Ghidra).
- **Chứng cứ / Nguồn thẩm quyền**:
  - Mã nguồn Ghidra: `Ghidra/Features/Decompiler/src/decompile/cpp/jumptable.cc` (commit pinned `918d44...`), các bản phát hành Ghidra 12.0.4 và 12.1.4.
  - Evidence doc: `research/analysis/evidence/ghidra_verification.md`.
- **Nội dung kỹ thuật gốc rút từ Chương 1**:
  > "Ghidra tích hợp các mô hình phân tích bảng nhảy chuyên dụng như `JumpBasic` và `JumpBasic2`... Việc sử dụng tập giá trị hữu hạn giúp phương pháp giảm sự phụ thuộc vào hình dạng của các mô hình cấu trúc như `JumpBasic` và `JumpBasic2`, vì bộ đánh giá trực tiếp truy ngược các nguồn định nghĩa và tính toán các giá trị khả thi của biểu thức đích."
- **Hướng dẫn sử dụng ở Chương 2 & 4**:
  - Mô tả quy trình phục hồi jump table của Ghidra: khi gặp `BRANCHIND`, Ghidra thử lần lượt các model: `JumpBasic` (bảng nhảy cơ bản lập chỉ mục tuyến tính), `JumpBasic2` (xử lý bảng nhảy mở rộng/có biến đổi offset), `PathMeld` (dò vết đường đi), kiểm tra điều kiện bảo vệ (guard analysis), và mô phỏng trừu tượng bằng `CircleRange`.
  - Lưu ý bất biến: Ghidra **có** hệ thống VSA tổng quát (`ValueSetSolver`, `CircleRange`). Không được tuyên bố "Ghidra thiếu VSA" hay "Ghidra không có VSA". Vấn đề là jump table pipeline dựa trên các mô hình cấu trúc định sẵn (structural pattern matching) và phép xấp xỉ khoảng (`CircleRange`), do đó khi gặp các cấu trúc hội tụ rẽ nhánh phức tạp không khớp mô hình hoặc làm bùng khoảng giá trị, pipeline sẽ thất bại.

### Item B.2: Khảo sát và Giới hạn của công cụ RISC-V-disassembler tiền đề
- **Điểm đến**: Chương 2 (Mục 2.4: Khảo sát công cụ RISC-V-disassembler tiền đề).
- **Mức xác thực**: Source fact / Audit fact.
- **Chứng cứ / Nguồn thẩm quyền**:
  - Báo cáo audit: `research/analysis/evidence/legacy_verification.md`.
  - Phân tích mã nguồn legacy: `project/legacy/` (với 110 test unit pass).
- **Nội dung kỹ thuật gốc rút từ Chương 1**:
  > "Project RISC-V-disassembler tiền đề cũng đã có sẵn các mô-đun nạp tệp ELF32, giải mã cú pháp RV32I và cơ chế dựng CFG cơ bản, tạo cơ sở để đối chứng và kế thừa hạ tầng thử nghiệm... Trên công cụ disassembler tiền đề, cơ chế duyệt ngược hiện thời chỉ chọn một nhánh tiền nhiệm khi gặp điểm hội tụ điều khiển, dẫn đến việc bỏ sót các nhánh song song trong các ca phân nhánh kiểm soát... Đồ án kế thừa các kiến thức về cấu trúc ELF32, bộ giải mã cú pháp RV32I và phương pháp kiểm thử tự động từ project RISC-V-disassembler cũ, nhưng không sử dụng trực tiếp mô hình trạng thái cũ vốn chưa bao quát đủ ngữ nghĩa lệnh."
- **Hướng dẫn sử dụng ở Chương 2**:
  - Ghi nhận đóng góp hạ tầng: legacy tool nạp đúng ELF32, giải mã chính xác 37 lệnh RV32I cơ bản, và có hệ thống test tự động 110 ca.
  - Phân tích hạn chế cốt lõi: 110 test pass chỉ phản ánh kiểm thử đơn vị cho bộ giải mã cú pháp (syntax decoding) và một số cấu trúc điều khiển trực tiếp, không chứng minh khả năng phục hồi nhảy gián tiếp.
  - Cơ chế duyệt ngược trong `State`: tại các khối hội tụ điều khiển, mã nguồn production chỉ lấy nhánh tiền nhiệm đầu tiên (`preds[0]`), hoàn toàn bỏ qua các nhánh còn lại; phương thức `State.join()` tuy có trong mã nguồn nhưng không được gọi trong luồng thực thi chính.

---

## Bank C — Bằng chứng thực nghiệm thất bại (Failure Evidence)

### Item C.1: Phản ví dụ T3_nested và Kết quả Baseline của Ghidra (2/3 Đích)
- **Điểm đến**: Chương 2 (Mục 2.5: Khảo sát thực nghiệm và các trường hợp thất bại); Chương 4 (Mục 4.8, 4.10).
- **Mức xác thực**: Experiment fact (đã kiểm chứng độc lập trên Ghidra 12.0.4 và 12.1.4).
- **Chứng cứ / Nguồn thẩm quyền**:
  - Baseline execution log: `benchmark/reference/baseline_results.json`.
  - Báo cáo phân tích: `research/analysis/evidence/ghidra_verification.md` & `research/analysis/evidence/microbench_review.md`.
- **Nội dung kỹ thuật gốc rút từ Chương 1**:
  > "Trên Ghidra, việc kiểm thử trên hai bản phát hành chính thức 12.0.4 và 12.1.4 với bộ vi kiểm chuẩn RV32I cho thấy công cụ xử lý tốt các mẫu rẽ nhánh đơn giản hoặc hợp ba nhánh phẳng, song đối với trường hợp hội tụ dữ liệu lồng nhau có kèm biến đổi số học (phản ví dụ T3_nested), cả hai bản phát hành đều bỏ sót một trong ba đích hợp lệ trong tập tham chiếu chuyển điều khiển và không dựng được cấu trúc bảng nhảy."
- **Hướng dẫn sử dụng ở Chương 2 & 4**:
  - Trình bày đặc điểm của bộ vi kiểm chuẩn: 6 fixture từ T1 đến T6 (`T1_flat2`, `T2_flat3`, `T3_nested`, `T4_loop`, `T5_indirect_call`, `T6_unresolved`).
  - Phân tích kết quả: Ghidra giải quyết thành công `T1_flat2` và `T2_flat3` (hợp phẳng 3 nhánh, thu được 3/3 đích). Tuy nhiên, trên `T3_nested` (2 tầng rẽ nhánh lồng nhau kết hợp biến đổi biểu thức), cả hai bản Ghidra 12.0.4 và 12.1.4 chỉ ghi nhận 2 tham chiếu chuyển điều khiển (2/3 đích), bỏ sót nhánh trong cùng.
  - Phân biệt rõ: Cảnh báo "Too many branches" hoặc log của decompiler không đồng nghĩa với việc thiếu tham chiếu; bằng chứng bỏ sót đích phải căn cứ trên danh sách switch target và CFG edges thực tế.

### Item C.2: Quy trình Xác minh Ground Truth độc lập từ Byte nhị phân
- **Điểm đến**: Chương 2 (Mục 2.5); Chương 4 (Mục 4.8: Thiết kế benchmark và ground truth); Chương 5 (Mục 5.4).
- **Mức xác thực**: Source fact / Verification fact.
- **Chứng cứ / Nguồn thẩm quyền**:
  - Báo cáo kiểm chứng: `research/analysis/evidence/microbench_review.md`.
  - Fixture source và binary disassembly: `benchmark/testcases/`.
- **Nội dung kỹ thuật gốc rút từ Chương 1**:
  > "Tập đích chuẩn của trường hợp này đã được xác minh độc lập từ các byte chỉ lệnh của tệp nhị phân thông qua việc kiểm tra đầy đủ các lớp giá trị đầu vào khả thi."
- **Hướng dẫn sử dụng ở Chương 2 & 4**:
  - Giải thích phương pháp xác minh ground truth: không phụ thuộc vào đầu ra của bất kỳ decompiler hay disassembler nào. Ground truth được trích xuất bằng cách phân tích mã máy nhị phân, lập bảng chuyển trạng thái qua tất cả các lớp tương đương của đầu vào khả thi, tính toán địa chỉ đích tuyệt đối của lệnh `jalr`, đối chiếu trực tiếp với symbol table và vị trí các nhãn khối cơ bản trong tệp ELF.

---

## Bank D — Nền tảng lý thuyết & Kiến trúc (Theory)

### Item D.1: Kiến trúc RV32I, Lệnh jalr và Định dạng ELF32
- **Điểm đến**: Chương 3 (Mục 3.3: RISC-V RV32I và lệnh jalr; Mục 3.4: Định dạng tệp thực thi ELF32).
- **Mức xác thực**: Source fact.
- **Chứng cứ / Nguồn thẩm quyền**:
  - Chuẩn kỹ thuật: RISC-V International, *The RISC-V Instruction Set Manual, Volume I: Unprivileged Architecture*, Version 20240411 (`riscv_spec_2024`).
  - Định dạng ELF32: System V Application Binary Interface.
- **Nội dung kỹ thuật gốc rút từ Chương 1**:
  > "Đối với các hệ thống xây dựng trên kiến trúc tập lệnh mở RISC-V, tập lệnh cơ bản RV32I [2024] định nghĩa 32 thanh ghi số nguyên có độ rộng 32 bit cùng các chỉ lệnh cơ bản, và các chương trình thực thi thường được đóng gói theo định dạng tệp chuẩn ELF (Executable and Linkable Format)... Trong mã máy RV32I, lệnh nhảy gián tiếp cục bộ thường được hiện thực bằng chỉ lệnh `jalr` với toán hạng đích `rd = x0` (địa chỉ liên kết bị bỏ qua do `x0` cố định bằng 0), đóng vai trò hiện thực hóa các cấu trúc rẽ nhánh phức tạp như câu lệnh `switch-case` hay các bảng nhảy điều phối trạng thái."
- **Hướng dẫn sử dụng ở Chương 3**:
  - Trình bày định dạng lệnh I-type của `jalr`: `jalr rd, offset(rs1)`. Khi `rd = x0`, lệnh đóng vai trò là một indirect jump vô điều kiện (địa chỉ trả về không được lưu).
  - Phân tích cơ chế nạp địa chỉ 32-bit trong RISC-V (cặp lệnh `lui`/`auipc` kết hợp `addi` hoặc `jalr`).
  - Phân tích cấu trúc ELF32: các section header, symbol table, và quan hệ giữa địa chỉ ảo nạp trong bộ nhớ và địa chỉ lệnh trong file.

### Item D.2: Biểu diễn Ghidra P-code, High P-code, SSA và Toán tử MULTIEQUAL
- **Điểm đến**: Chương 3 (Mục 3.5: Ghidra P-code; Mục 3.6: High P-code, SSA và MULTIEQUAL).
- **Mức xác thực**: Source fact / Literature fact.
- **Chứng cứ / Nguồn thẩm quyền**:
  - Ghidra Architecture Documentation: NSA Ghidra decompiler source code.
  - Evidence doc: `research/analysis/evidence/ghidra_verification.md`.
- **Nội dung kỹ thuật gốc rút từ Chương 1**:
  > "Trong các khung phân tích nhị phân hiện đại như Ghidra, lệnh nhảy gián tiếp nội bộ được biểu diễn bằng toán tử trung gian `BRANCHIND` (Branch Indirect) trong hệ thống P-code... High P-code có ưu thế là các biến đã được chuẩn hóa về dạng gán tĩnh đơn SSA, trong đó các điểm hội tụ dòng điều khiển được biểu diễn thông qua nút `MULTIEQUAL`."
- **Hướng dẫn sử dụng ở Chương 3**:
  - Phân biệt các cấp độ P-code: Raw P-code (chuyển đổi 1-1 từ lệnh máy), Low P-code (đã chuẩn hóa các biến tạm), và High P-code (sau các bước tối ưu hóa decompiler, dựng đồ thị biến đơn gán tĩnh SSA).
  - Phân tích toán tử `BRANCHIND`: nhận toán hạng là một Varnode đại diện cho địa chỉ đích nhảy.
  - Phân tích nút `MULTIEQUAL`: đóng vai trò hàm $\phi$ (phi-node) trong SSA, biểu diễn sự hội tụ của các định nghĩa biến khác nhau đến từ các nhánh tiền nhiệm trong CFG.

---

## Bank E — Phương pháp & Giải thuật phân tích (Method)

### Item E.1: Phân tích ngược dòng dữ liệu và Mô hình Tập giá trị Hữu hạn (Finite Value Set)
- **Điểm đến**: Chương 4 (Mục 4.3: Truy ngược quan hệ định nghĩa--sử dụng; Mục 4.4: Bộ đánh giá tập giá trị hữu hạn; Mục 4.5: Xử lý hội tụ MULTIEQUAL); Chương 5 (Mục 5.1).
- **Mức xác thực**: Design fact / Feasibility fact.
- **Chứng cứ / Nguồn thẩm quyền**:
  - Mã nguồn giải thuật: `project/src/riscv_recovery/finite_set.py`.
  - Manual phân tích tĩnh: Frama-C Eva manual (`eva_manual_2020`).
- **Nội dung kỹ thuật gốc rút từ Chương 1**:
  > "Nguyên lý cốt lõi của giải pháp là theo dõi tập hợp các giá trị khả thi thay vì một giá trị đơn lẻ: nếu một đường điều khiển đưa đến khả năng đích $A$ và một đường khác đưa đến khả năng đích $B$, phân tích cần duy trì tập giá trị $\{A, B\}$. Việc duy trì tập giá trị có giới hạn kích thước $K$ và hợp các nhánh tại nút phi là kỹ thuật đã được biết đến trong lý thuyết phân tích tĩnh, chẳng hạn như miền tập giá trị số nguyên trong phân hệ Eva của Frama-C [2020]. Đồ án áp dụng nguyên lý này vào phân tích cục bộ trên High P-code..."
- **Hướng dẫn sử dụng ở Chương 4 & 5**:
  - Trình bày giải thuật duyệt ngược trên đồ thị def-use: bắt đầu từ Varnode đầu vào của `BRANCHIND`, duyệt ngược qua các `PcodeOp` sinh ra giá trị (như `INT_ADD`, `INT_SUB`, `COPY`, `PTRADD`).
  - Tại nút `MULTIEQUAL`: thay vì chọn một nhánh như legacy tool, giải thuật đệ quy đánh giá tất cả các Varnode đầu vào của nút phi, sau đó thực hiện phép hợp (union) các tập giá trị thu được: $S_{out} = \bigcup_{i=1}^m S_{in_i}$.
  - Đánh giá các phép toán số học: ánh xạ từng phần tử trong tập giá trị qua phép toán tương ứng (ví dụ: $S + c = \{v + c \mid v \in S\}$).

### Item E.2: Kiểm soát Chi phí: Ngưỡng $K=8$, Ngân sách Nút (Node Budget), và Phát hiện Chu trình
- **Điểm đến**: Chương 4 (Mục 4.4, 4.6: Giới hạn phân tích và cơ chế từ chối; Mục 4.11); Chương 5 (Mục 5.2).
- **Mức xác thực**: Design fact / Experiment fact.
- **Chứng cứ / Nguồn thẩm quyền**:
  - Implementation & test: `project/src/riscv_recovery/finite_set.py`.
- **Nội dung kỹ thuật gốc rút từ Chương 1**:
  > "...kết hợp đặt ngưỡng kích thước tập $K$, giới hạn ngân sách số nút duyệt, và phát hiện chu trình để kiểm soát chi phí tính toán... Tuy nhiên, cách tiếp cận này chuyển giới hạn từ khả năng khớp mô hình sang kích thước của tập giá trị cần theo dõi. Khi số lượng khả năng tăng lớn, chi phí về thời gian xử lý và bộ nhớ cũng tăng, vì vậy ngưỡng $K$ được sử dụng như một ngân sách phân tích nhằm kiểm soát hiện tượng bùng nổ trạng thái. Giá trị $K = 8$ trong prototype hiện tại chỉ là một cấu hình thử nghiệm, chưa được xem là giá trị tối ưu; việc lựa chọn $K$ cần được đánh giá thực nghiệm dựa trên độ bao phủ phục hồi, thời gian xử lý và mức sử dụng bộ nhớ."
- **Hướng dẫn sử dụng ở Chương 4 & 5**:
  - Chi tiết hóa 3 rào chắn kiểm soát:
    1. **Ngưỡng kích thước tập $K$**: khi $|S| > K$, dừng mở rộng và chuyển sang trạng thái từ chối `EXCEEDED_K`.
    2. **Ngân sách nút duyệt (Node Budget)**: giới hạn số lượng toán tử P-code tối đa được duyệt trong một truy vấn (ví dụ: tối đa 64 hoặc 128 bước) để ngăn ngừa phân tích lan man.
    3. **Phát hiện chu trình (Cycle Detection)**: lưu vết các Varnode đang nằm trên ngăn xếp đệ quy; nếu phát hiện chu trình (loop trong luồng dữ liệu), lập tức đánh dấu `CYCLE_DETECTED`.

### Item E.3: Chính sách Từ chối Minh bạch (Transparent Rejection Policy)
- **Điểm đến**: Chương 4 (Mục 4.6); Chương 5 (Mục 5.2: Chính sách từ chối minh bạch).
- **Mức xác thực**: Design fact.
- **Chứng cứ / Nguồn thẩm quyền**:
  - Thiết kế kiến trúc giải pháp: `research/analysis/evidence/evaluator_results.json`.
- **Nội dung kỹ thuật gốc rút từ Chương 1**:
  > "Khi kích thước tập vượt quá $K$, gặp chu trình hoặc phụ thuộc vào đầu vào chưa xác định, bộ đánh giá chủ động trả về trạng thái từ chối kèm lý do kỹ thuật thay vì cắt xén dữ liệu, giúp tránh việc báo cáo một tập đích chưa đầy đủ như thể nó đã hoàn tất. Cơ chế này không khẳng định tính đúng đắn toàn diện cho toàn bộ hệ thống phân tích, mà nhằm kiểm soát rõ ràng biên giới của các kết quả suy diễn được."
- **Hướng dẫn sử dụng ở Chương 4 & 5**:
  - Phân tích triết lý thiết kế: trong phân tích tĩnh an toàn, một tập đích dở dang (incomplete target set) nguy hiểm hơn một kết quả từ chối rõ ràng, bởi vì việc bổ sung thiếu cạnh vào CFG sẽ khiến decompiler tái tạo sai luồng điều khiển mà không cảnh báo.
  - Phân loại rõ các mã trạng thái từ chối kỹ thuật: `REJECT_OVERSIZE` ($|S| > K$), `REJECT_CYCLE` (vướng vòng lặp dữ liệu), `REJECT_UNKNOWN_INPUT` (phụ thuộc giá trị từ ngoài hàm/bộ nhớ không giải quyết được), `REJECT_BUDGET_EXCEEDED` (hết ngân sách số nút).

---

## Bank F — Kết quả thực nghiệm & Định hướng mở rộng (Results)

### Item F.1: Kết quả Đối chứng Thử nghiệm trên T3_nested (3/3 Đích so với Baseline 2/3)
- **Điểm đến**: Chương 4 (Mục 4.10: Kết quả và so sánh); Chương 5 (Mục 5.1).
- **Mức xác thực**: Experiment fact (chứng minh tính khả thi trên mô hình prototype hiện tại).
- **Chứng cứ / Nguồn thẩm quyền**:
  - Log thực nghiệm: `research/analysis/evidence/evaluator_results.json` và `research/analysis/evidence/evaluator_results_12.1.4.json`.
- **Nội dung kỹ thuật gốc rút từ Chương 1**:
  > "Đến giai đoạn hiện tại, kết quả đã được kiểm chứng thực tế là mô hình đánh giá tập hữu hạn thử nghiệm chạy trên đồ thị High P-code thực của hai phiên bản Ghidra 12.0.4 và 12.1.4 đã khôi phục đầy đủ 3 trên 3 đích hợp lệ của phản ví dụ kiểm soát T3_nested (so với mức 2 trên 3 của baseline), đồng thời trả về trạng thái từ chối minh bạch cho các ca vượt ngưỡng hoặc phụ thuộc đầu vào chưa biết [internal_verification_2026]."
- **Hướng dẫn sử dụng ở Chương 4 & 5**:
  - Bảng số liệu đối chứng chi tiết giữa baseline của Ghidra và bộ đánh giá thử nghiệm trên 6 fixture.
  - Nhấn mạnh: kết quả 3/3 trên `T3_nested` chứng minh tính khả thi (feasibility proof-of-concept) của mô hình tập hữu hạn trên đồ thị SSA của Ghidra.
  - Giữ vững kỷ luật nghiên cứu: đây là kết quả trên mô hình vi kiểm chuẩn có kiểm soát, chưa phải là kết quả của một extension Ghidra hoàn chỉnh, và chưa có số liệu thống kê diện rộng trên ứng dụng thực tế.

### Item F.2: Kế hoạch Hiện thực Java Extension và Đánh giá trên Binary Compiler
- **Điểm đến**: Chương 4 (Mục 4.7: Tích hợp kết quả trở lại Ghidra; Mục 4.9: Môi trường thực nghiệm; Mục 4.11); Chương 6 (Mục 6.2: Hướng phát triển).
- **Mức xác thực**: Planned work / Hypothesis / Engineering design.
- **Chứng cứ / Nguồn thẩm quyền**:
  - Báo cáo định hướng: `research/analysis/evidence/final_validation.json`.
- **Nội dung kỹ thuật gốc rút từ Chương 1**:
  > "Các nội dung tiếp theo gồm việc hoàn thiện mô-đun mở rộng viết bằng Java trong Ghidra, tự động hóa quy trình ghi đè tham chiếu chuyển điều khiển, đánh giá mở rộng trên các tệp nhị phân do trình biên dịch GCC hoặc Clang sinh ra, và đo lường chi phí thời gian thực thi là các hạng mục công việc được lập kế hoạch thực hiện trong các chương sau của đồ án."
- **Hướng dẫn sử dụng ở Chương 4 & 6**:
  - Thiết kế tích hợp: chuyển đổi logic từ prototype Python sang script/extension Java chạy trong Ghidra framework.
  - Cơ chế ghi nhận kết quả: sử dụng Ghidra API (`ReferenceManager`, `createTargetMarker`, ghi đè bảng nhảy) để gắn các cạnh điều khiển mới vào chương trình.
  - Kế hoạch đánh giá thực tế: biên dịch các chương trình C mẫu có câu lệnh `switch-case` lồng nhau bằng bộ công cụ GCC/Clang trên môi trường WSL RISC-V cross-compiler để kiểm tra tính đại diện và đo thời gian thực thi/mức tiêu thụ bộ nhớ.
