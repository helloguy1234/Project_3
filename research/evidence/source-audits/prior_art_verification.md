# Kiểm chứng prior art và giá trị đề tài

Ngày truy cập: 17/10/2026. Đối chiếu báo cáo đầu vào `input_1.txt`, đặc biệt mục 6, kết luận và tài liệu [4]–[6]. Chỉ dùng nguồn từ tác giả, nhà xuất bản, hội nghị hoặc dự án. Đây là kiểm chứng tài liệu/mã nguồn; không thay thế thực nghiệm Ghidra trên binary RV32I.

## Kết luận cần đưa vào báo cáo mới

1. Bài toán phục hồi đích nhảy gián tiếp có thật và có giá trị. Tuy nhiên, **giữ nhiều giá trị khi hợp luồng và finite-set có ngưỡng K không phải ý tưởng thuật toán mới**. Đây là kỹ thuật phân tích tĩnh đã tồn tại; cần phân biệt đóng góp triển khai, bộ đánh giá và đóng góp nghiên cứu mới.
2. **SJA 2024, Cifuentes 2001, NEAT SAS 2026 và SUNBench25 đều tồn tại.** Không cần loại NEAT vì năm xuất bản gần đây; trang hội nghị và repository trực tiếp xác nhận.
3. Bằng chứng về hạn chế một model `JumpBasic2` **không chứng minh toàn Ghidra không xử lý PHI/multi-path**. Model này chuyên cho một đường giá trị mặc định và một đường tính toán chính. Các cơ chế khác có thể đã xử lý hoặc chuẩn hóa một ca trước đó.
4. **Relative jump table không phải vùng trắng của ngành hoặc của kiến trúc Ghidra.** Có thể bổ sung cho resolver cũ, nhưng không được tuyên bố đó là tính năng chưa từng có ở Ghidra.
5. Định hướng đáng bảo vệ: bộ benchmark RV32I gắn ground truth với binary + evaluator hữu hạn có giải thích và giới hạn rõ + tích hợp bổ sung vào các site baseline thực sự bỏ sót. Hiệu quả và tính phổ biến của khoảng trống vẫn phải đo.

## Ma trận xác minh

| Giả thuyết/nhận định | Phán quyết | Chứng cứ trực tiếp và giới hạn |
|---|---|---|
| SJA, DOI `10.1145/3650212.3680301`, ISSTA 2024 là tài liệu thật | **Xác nhận** | Trang chương trình ISSTA [P1], bản tác giả [P2] và artifact tác giả [P3] trùng tiêu đề, tác giả. Nghiên cứu xử lý cấu trúc code pointer và cận bằng abstract interpretation. Không phải kết quả do project hiện tại thực hiện. |
| SJA chứng minh Ghidra hiện tại thất bại ở mọi multi-path | **Không đủ chứng cứ** | SJA mô tả hạn chế đường đi trong các công cụ được khảo sát, đồng thời triển khai phân tích tiến toàn đường đi [P2]. Kết quả trên phiên bản/dataset của bài không tự chuyển thành kết luận cho snapshot Ghidra tháng 10/2026 hoặc RV32I. |
| Giữ `{A,B}` thay cho `Unknown` là thuật toán mới | **Bác bỏ ở mức nguyên lý** | Eva 22.0 đã có tập số nguyên hữu hạn và ngưỡng `-eva-ilevel`; vượt ngưỡng thì xấp xỉ bằng interval [P8, §6.6.1]. SJA cũng phân tích nhiều đường đi [P2]. Không có cơ sở gọi bounded powerset/PHI union là sáng tạo thuật toán độc lập. |
| Cifuentes–Van Emmerik 2001, DOI `10.1016/S0167-6423(01)00014-4` là thật | **Xác nhận** | Nhà xuất bản ghi Science of Computer Programming 40(2–3), 171–188, tháng 7/2001 [P4]. Cách tiếp cận slicing/copy propagation đã xử lý bảng chứa địa chỉ hoặc offset. Có phiên bản hội nghị 1999; phải giữ đúng metadata bản journal khi trích DOI 2001. |
| NEAT: A Benchmark for Indirect Control Flow Recovery, SAS 2026 | **Xác nhận** | Trang chính thức SAS 2026 ghi đúng tiêu đề, Tullis Nelson và 9 đồng tác giả; mô tả microbenchmark tối giản và ground truth kiểm chứng [P5]. Trang hội nghị chưa tự chứng minh mọi kết quả thực nghiệm của paper; lượt này chưa truy xuất toàn văn/DOI proceedings. |
| SUNBench25 tồn tại và có thể dùng trực tiếp cho RV32I | **Tồn tại; dùng trực tiếp cho RV32I là sai** | README chính chủ [P6] ghi 100 binary **x86-64**, ELF và PE, kèm CFR ground truth. Có thể tham khảo format, cách phân loại và framework; không chuyển ground truth sang binary RISC-V biên dịch lại. |
| Ghidra chưa có relative jump table nên đây là phương án mới chắc chắn | **Bác bỏ khẳng định tổng quát; mẫu cụ thể cần chạy** | Trong snapshot [P7], `JumpBasic::buildAddresses` mô phỏng biểu thức target, và `executeLoad` đọc bộ nhớ qua engine P-code. Cơ chế này không bị giới hạn ở việc lấy word làm địa chỉ tuyệt đối; phép cộng base sau LOAD nằm trong đường tính toán. Khả năng phục hồi một binary RV32I cụ thể vẫn cần kiểm tra baseline. |
| `JumpBasic2` đúng 2 input ⇒ mọi PHI ≥3 là gap chắc chắn | **Suy luận không hợp lệ** | [P7], `JumpBasic2::recoverModel`, dòng 1601–1631 có điều kiện đúng 2 input, nhưng đó là model thêm đường default. `JumpBasic::checkUnrolledGuard` cũng đã xử lý MULTIEQUAL ở guard hợp luồng. Điều kiện cục bộ chỉ tạo giả thuyết kiểm thử, không chứng minh đầu ra toàn pipeline. |

## Đặt đóng góp đúng mức

**Giá trị sản phẩm/đồ án:** mở rộng năng lực resolver cũ; adapter P-code; thông báo lý do từ chối; đầu ra có provenance; benchmark RV32I và kịch bản so sánh tự động. Những đóng góp này hữu ích dù miền trừu tượng đã biết.

**Giá trị nghiên cứu có điều kiện:** xác định một lớp binary do compiler thực tế sinh ra mà Ghidra pinned bỏ sót; chứng minh evaluator tìm đúng hơn với chi phí có kiểm soát; công bố benchmark và phân tích thất bại tái lập được. Một vài assembly do người viết cố tình tạo ra chỉ chứng minh sự tồn tại của counterexample, chưa chứng minh tầm quan trọng ngoài thực tế.

**Chưa được phép khẳng định:** thuật toán mới; vượt SJA; cải thiện Ghidra nói chung; tỷ lệ gap trong phần mềm thực; soundness toàn chương trình. Muốn so với SJA cần kiểm tra lifter/kiến trúc hỗ trợ và chạy cùng binary; số liệu paper không phải baseline cùng điều kiện.

Finite-set không quan hệ còn mất tương quan giữa các biến: hai đường có `(base,index)=(A,0)` và `(B,1)` có thể bị ghép thành bốn tổ hợp nếu union riêng từng biến. Khi K vượt giới hạn phải trả TOP/UNKNOWN và lý do, không cắt bỏ phần tử rồi gọi tập còn lại là đầy đủ. Đây là suy luận thiết kế từ semantics của miền, cần có ca âm/ca tương quan trong benchmark.

Nếu hướng PHI không mang lại cải thiện, có thể đổi sang **phân tích độ bao phủ jump table RV32I qua GCC/Clang và PIC/non-PIC**, bổ sung relative table cho sản phẩm cũ, hoặc xây dựng hồi quy/metamorphic testing cho Ghidra. Cần mô tả đây là đóng góp thực nghiệm/kỹ thuật, không tự nâng thành novelty thuật toán.

## Nguồn primary có URL kiểm tra lại

- **[P1] ISSTA 2024, trang bài:** https://2024.issta.org/details/issta-2024-papers/44/Scalable-Sound-and-Accurate-Jump-Table-Analysis — xác nhận metadata và DOI.
- **[P2] SJA, bản tác giả (12 trang):** https://www.seclab.cs.sunysb.edu/seclab/pubs/issta24.pdf — đặc biệt §1–4; baseline/history phải đọc trong bối cảnh bài 2024. Không suy rộng các hệ số cải thiện sang RISC-V.
- **[P3] Artifact SJA phiên bản v1:** https://doi.org/10.5281/zenodo.12670597 — tác giả phát hành VM chứa tool/script/paper; chỉ xác nhận artifact tồn tại, lượt này không tải VM 8,7 GB.
- **[P4] Elsevier, Cifuentes–Van Emmerik:** https://doi.org/10.1016/S0167-6423(01)00014-4 — metadata và abstract; không dựa vào việc truy xuất toàn văn đóng phí.
- **[P5] SAS 2026, NEAT:** https://conf.researchr.org/details/splash-issta-2026/sas-2026-papers/18/NEAT-A-Benchmark-for-Indirect-Control-Flow-Recovery — xác nhận bài và quan hệ với SUNBench25.
- **[P6] SUNBench25, repository chính chủ:** https://github.com/Program-Understanding/SUNBench25 — README/Layout/CFR/Ground truth. Nhánh `main` có thể đổi; cần pin commit nếu tái sử dụng, lượt này chưa lấy được hash qua web.
- **[P7] Ghidra, source pin đúng snapshot đầu vào:** https://github.com/NationalSecurityAgency/ghidra/blob/918d44ebc2962a53d23eeee52b8f44c7816e7815/Ghidra/Features/Decompiler/src/decompile/cpp/jumptable.cc — `executeLoad`, `isprune`, `checkUnrolledGuard`, `buildAddresses`, `JumpBasic2::recoverModel`. Đây là URL bất biến theo commit.
- **[P8] Eva 22.0 manual (CEA LIST, 2020):** https://www.frama-c.com/download/eva-manual-22.0-Titanium.pdf — §6.6.1, trang in 84–85: ngưỡng tập số nguyên; ví dụ tăng ngưỡng để giữ tập giá trị chính xác. Dẫn một phiên bản cũ cố định để xác nhận prior art, không mô tả cấu hình Eva mới nhất.

Ghi nhận truy xuất: các URL đoán cho `datatests/jumptable.xml`, `datatests/switch.xml` và API hash SUNBench25 không truy xuất được bằng web tool. **Không tìm được file/hash qua kênh này không đồng nghĩa chúng không tồn tại.** Không dùng chúng làm chứng cứ.
