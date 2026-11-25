# Tài liệu Tham khảo & Đặc tả Đầu vào (References)

Thư mục này lưu trữ các tài liệu bên ngoài làm cơ sở nghiên cứu và quy chuẩn biên soạn của đề tài: các bài báo khoa học PDF, báo cáo khảo sát ban đầu và hướng dẫn viết luận văn kỹ thuật.

---

## Cấu trúc các nhánh

| Nhánh | Nội dung | Mục đích & Trách nhiệm |
|---|---|---|
| `papers/` | Các bài báo khoa học và luận án tiến sĩ (PDF) | Tài liệu nghiên cứu học thuật nền tảng |
| `surveys-and-specs/` | Các báo cáo khảo sát và nghiên cứu edge-case ban đầu (DOCX) | Tài liệu nguồn khởi đầu đề tài |
| `writing-guides/` | Hướng dẫn viết bài luận và kế hoạch sửa chữa theo mẫu SoICT (DOCX) | Quy chuẩn kết cấu và văn phong học thuật |

---

## Chi tiết Tài liệu trong `papers/`

1. **`BPA_NDSS21.pdf`** (Kim et al., NDSS 2021):
   - *Tên đầy đủ:* "Refining Indirect Call Targets at the Binary Level" (Sun Hyoung Kim, Cong Sun, Dongrui Zeng, Gang Tan).
   - *Vai trò:* **Tài liệu tham khảo cốt lõi đang được trích dẫn trực tiếp** (`bpa2021ndss` trong `DoAn.tex` và các chương 1, 2, 3, 5).
2. **`anthony-dis-pro-augmented.pdf`** (Anthony Romano, Stanford Dissertation 2014):
   - *Tên đầy đủ:* "Methods for Binary Symbolic Execution".
   - *Vai trò:* Tài liệu đọc nền về thực thi biểu trưng trên mã nhị phân (chưa trích dẫn trực tiếp trong luận văn).
3. **`lu-cse-12-001.pdf`** (Bin Zeng, Lehigh Univ Tech Report):
   - *Tên đầy đủ:* "Static Analysis on Binary Code".
   - *Vai trò:* Báo cáo kỹ thuật tổng quan về phân tích tĩnh nhị phân (chưa trích dẫn trực tiếp trong luận văn).

---

## Chi tiết Tài liệu Đầu vào (`surveys-and-specs/` & `writing-guides/`)

- `Báo cáo khảo sát RISC-V-disassembler.docx`: Khảo sát nền tảng project Java cũ và khả năng kế thừa (bản trích xuất text: [research/evidence/source-audits/input_3.txt](../evidence/source-audits/input_3.txt)).
- `Báo cáo tổng hợp khảo sát và định hướng đề tài RISC-V.docx`: Tổng hợp định hướng đề tài (bản trích xuất text: [research/evidence/source-audits/input_4.txt](../evidence/source-audits/input_4.txt)).
- `Báo cáo tổng hợp khảo sát... bản diễn giải dễ hiểu.docx`: Bản diễn giải dễ đọc (bản trích xuất text: [research/evidence/source-audits/input_1.txt](../evidence/source-audits/input_1.txt)).
- `Nghien_cuu_edge_case_Ghidra_JumpTable_Analysis.docx`: Báo cáo khảo sát 10 edge case của Ghidra JumpTable (bản trích xuất text: [research/evidence/source-audits/input_2.txt](../evidence/source-audits/input_2.txt)).
- `Huong_dan_viet_bai_luan_luan_van_ky_thuat.docx`: Hướng dẫn kết cấu và phương pháp luận văn kỹ thuật chuẩn SoICT.
- `Ke_hoach_sua_chua_DoAn_RISCV_Ghidra.docx`: Kế hoạch tái cấu trúc nội dung đồ án ban đầu.
