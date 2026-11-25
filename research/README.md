# Hồ sơ Nghiên cứu & Luận văn (Research Record)

Thư mục `research/` sở hữu hồ sơ nghiên cứu dành cho con người: dự án báo cáo luận văn LaTeX, bằng chứng kỹ thuật sống, tài liệu ghi chú phân tích đơn chủ đề, tài liệu tham khảo gốc và kho lưu trữ lịch sử. Toàn bộ thư mục được tổ chức theo kiến trúc 5 nhánh tách bạch vai trò với tệp định tuyến thích ứng [layout.json](layout.json).

> [!NOTE]
> `research/` không phải dependency runtime của `project/` (thuật toán) hay `benchmark/` (hạ tầng kiểm thử). Lệnh thực thi hệ thống nằm tại [README.md toàn workspace](../README.md) và [benchmark/README.md](../benchmark/README.md).

---

## Kiến trúc 5 Nhánh Chức năng

```text
research/
├── layout.json            <-- Manifest cấu trúc, vai trò, packaging và legacy aliases
├── README.md              <-- Tài liệu này
├── CONTEXT.md             <-- Ngữ cảnh bền vững tổng thể miền research
├── WORKLOG.md             <-- Nhật ký lịch sử các mốc nghiên cứu (append-only)
├── reports/               <-- 2 dự án LaTeX cô lập (DoAn_Report/ và template/)
│   ├── DoAn_Report/       <-- Luận văn chính thức (106 trang DoAn.pdf, 6 chương)
│   ├── template/          <-- Mẫu chuẩn SOICT nguyên bản
│   ├── CONTEXT.md         <-- Ngữ cảnh riêng cho scope báo cáo
│   └── README.md          <-- Hướng dẫn biên dịch và quy chuẩn báo cáo
├── evidence/              <-- Bằng chứng sống phục vụ đối soát kỹ thuật
│   ├── source-audits/     <-- Audit Ghidra/legacy/prior-art, inputs.json, input_1..4
│   ├── evaluations/       <-- Baseline results, microbench oracle, wsl-toolchain, bảng điểm
│   └── README.md          <-- Bản đồ bằng chứng và cảnh báo trạng thái đồng bộ
├── notes/                 <-- Tài liệu ghi chú phân tích (mỗi tệp 1 chủ đề sạch)
│   ├── architecture/      <-- Tổng hợp đề tài & Kế hoạch khảo sát corpus (tách từ tóm tắt project.md)
│   ├── theory/            <-- Cơ sở Block Memory/BPA và Bảng nhảy/SJA chuẩn hóa
│   ├── defense/           <-- 2 báo cáo phản biện Viva Voce hiện hành (Theme 1 & Theme 2)
│   └── README.md          <-- Mục lục ghi chú
├── references/            <-- Tài liệu gốc bên ngoài
│   ├── papers/            <-- Các bài báo PDF (BPA NDSS'21 được trích dẫn, 2 PDF đọc nền)
│   ├── surveys-and-specs/ <-- Các báo cáo khảo sát và nghiên cứu edge-case DOCX
│   ├── writing-guides/    <-- Hướng dẫn viết luận văn kỹ thuật SoICT DOCX
│   └── README.md          <-- Danh mục trích dẫn và tài liệu nền
└── archive/               <-- Kho lưu trữ lịch sử có Git theo dõi (không dùng làm ground truth)
    ├── from-old-project/  <-- Tài liệu mang sang từ project cũ (wsl-general-cheatsheet.md)
    ├── superseded-notes/  <-- Bản nháp cũ, pre-migration docs, dự thảo luận văn 2026-10
    ├── validation-snapshots/ <-- Snapshot nghiệm thu 2026-10-18 và 2026-10-21
    └── README.md          <-- Quy tắc sử dụng kho lưu trữ
```

---

## Kỷ luật Chân lý Nghiên cứu

Khi tham chiếu và diễn giải số liệu trong `research/`:
1. **Source fact:** Được mã nguồn xác nhận trực tiếp (Ghidra 12.1.4 `JumpBasic`/`JumpBasic2` `jumptable.cc:1617`, `finite_set.py` tính toán số học chính xác trong ngưỡng $K=8$).
2. **Experiment fact:** Quan sát thấy qua thực nghiệm tái lập (Ghidra baseline phục hồi 2/3 trên `T3_nested`, prototype phục hồi 3/3; 10/10 project tests và 35/35 benchmark tests pass).
3. **Inference:** Suy luận kỹ thuật có căn cứ (BPA-Lite đóng vai trò complementary fallback pass khi decompiler trượt `jmodel == null`).
4. **Hypothesis:** Giả thuyết cần khảo sát thực nghiệm (tần suất xuất hiện ngoài mã nguồn C thực tế của các mẫu gãy, tỷ lệ tail-call — xem [notes/architecture/corpus-survey-and-cleanup-plan.md](notes/architecture/corpus-survey-and-cleanup-plan.md)).

---

## Điểm vào Quan trọng

- [layout.json](layout.json): Manifest định tuyến và ánh xạ đường dẫn cũ.
- [reports/DoAn_Report/DoAn.pdf](reports/DoAn_Report/DoAn.pdf): Bản in PDF 106 trang của đồ án tốt nghiệp.
- [notes/architecture/project-synthesis.md](notes/architecture/project-synthesis.md): Tổng hợp kiến trúc, ma trận 8 tổ hợp và chẩn đoán độ vênh lý thuyết–code.
- [notes/defense/defense_audit_theme1_testing_report.md](notes/defense/defense_audit_theme1_testing_report.md) & [notes/defense/defense_audit_theme2_design_report.md](notes/defense/defense_audit_theme2_design_report.md): Báo cáo phản biện đối kháng Viva Voce.
- [evidence/README.md](evidence/README.md): Bản đồ bằng chứng và kết quả đo.
