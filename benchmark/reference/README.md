# Raw export tham chiếu

Hai thư mục `ghidra-12.0.4/` và `ghidra-12.1.4/` chứa dump và graph đã đo trước khi tổ chức lại workspace. Chúng là **đầu vào cho replay**, không phải output từ một fresh run vừa thực hiện.

[manifest.json](manifest.json) ghi version, revision và SHA-256 từng tệp. Harness kiểm hash, yêu cầu đủ cả sáu case và xác nhận đúng raw BRANCHIND trước khi dùng graph. Không ghi đè thư mục này bằng kết quả thử nghiệm mới.

Muốn kiểm chứng công cụ hiện tại, chạy `python scripts/benchmark.py run ...` rồi đọc `runs/<run>/raw/`. Muốn cập nhật reference cho một nghiên cứu mới, review binary, ground truth, tool identity và metric trước; giữ version tham chiếu cũ để vẫn tái lập được báo cáo cũ.
