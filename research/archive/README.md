# Kho Lưu trữ Lịch sử Nghiên cứu (Research Archive)

Thư mục này lưu trữ toàn bộ các tài liệu lịch sử, snapshot nghiệm thu cũ, ghi chú nháp superseded và tài liệu từ project trước.

> [!CAUTION]
> **Quy tắc sử dụng:**
> - Tất cả các tệp trong `research/archive/` chỉ dùng cho mục đích **truy nguyên lịch sử (provenance)** hoặc kiểm tra hồi quy.
> - **Tuyệt đối không** sử dụng nội dung, đường dẫn hoặc kết quả trong thư mục này làm căn cứ ground truth, quy chuẩn thiết kế hay lệnh thực thi cho hệ thống hiện tại.
> - Tài liệu sống đang hoạt động nằm tại: [research/reports/](../reports/), [research/evidence/](../evidence/), [research/notes/](../notes/), và [research/references/](../references/).

---

## Cấu trúc các ngăn lưu trữ

| Ngăn | Mục đích & Trách nhiệm | Các tệp chính |
|---|---|---|
| `from-old-project/` | Tài liệu/cheatsheet mang sang từ project cũ (`helloguy1234/RISC-V-disassembler`) để tham khảo, không còn dùng trong quy trình hiện tại | [wsl-general-cheatsheet.md](from-old-project/wsl-general-cheatsheet.md) |
| `superseded-notes/` | Các ghi chú nháp ban đầu, hướng tiếp cận sơ khởi chưa triển khai, handoff ngữ cảnh dài hoặc tài liệu hướng dẫn trước khi tái cấu trúc ownership | `mô.txt`, `Jump Table Trong Phục Hồi Indirect Branch.md`, `defense_simulation_report.md`, `ghidra_vsa_context_handoff.md`, `WORKSPACE.md`, `REPRODUCING_TESTS.md`, `thesis-drafting-202610/` |
| `validation-snapshots/` | Hồ sơ kiểm chứng và biên bản nghiệm thu đóng băng của các lần di chuyển cấu trúc trước (`2026-10-18` và `2026-10-21`) | `benchmark-manager-v1.1/`, `thesis-ch2-20261021/`, `workspace-migration.json`, `reorganization.json`, `artifact_manifest.json`, `final_validation.json` |
