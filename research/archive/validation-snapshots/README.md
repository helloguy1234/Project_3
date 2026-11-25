# Nghiệm thu việc tổ chức lại workspace

Các kiểm tra được thực hiện ngày 18/10/2026, trên Windows 11, Python 3.14.3 và JDK 21.0.8:

- Dựng lại sáu ELF khớp SHA-256; verifier bytes độc lập chạy lại đầy đủ.
- Replay export đã lưu của Ghidra 12.0.4 và 12.1.4.
- Fresh Ghidra headless 12.0.4 và 12.1.4 với project/settings/cache mới, khớp tập reference đã công bố.
- Audit source sản phẩm cũ: probe thành công, 110/110 JUnit thành công.
- Mười contract test của harness thành công, gồm từ chối thiếu export, sai hash và ghi đè output.
- Năm CFR qua validator upstream ở commit đã pin. Không chạy Docker evaluation upstream trong lượt này.

`neat-cfr-validation.json` ghi kết quả chạy validator chính chủ; `reorganization.json` ghi tổng hợp nghiệm thu, hash đầu vào và kiểm tra bảo toàn. Raw output của các lần chạy nằm trong `runs/reorganization-*` trên workspace hiện tại. Chúng không phải reference mới thay thế kết quả nghiên cứu cũ.

Để kiểm lại khả năng bảo toàn snapshot, chạy `python maintenance/verify_workspace.py` tại workspace đầy đủ. Lệnh này cần archive và không thuộc quickstart của gói ZIP tối giản.
