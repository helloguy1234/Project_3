# RV32I edge cases, phiên bản nghiên cứu 17/10/2026

Suite gồm sáu ELF32 little-endian, ET_EXEC, EM_RISCV=243, entry `0x10000`, e_flags=0. Không có section/symbol table; code và dữ liệu nạp bằng PT_LOAD. Các điểm đo đều là `jalr zero,t0,0`, encoding `0x00028067`, raw P-code BRANCHIND.

| ID | Tình huống | Site VA | Ground truth |
|---|---|---|---|
| T0_table | Jump table tuyệt đối, ba phần tử, có kiểm cận unsigned | `0x10020` | `0x10060, 0x10080, 0x100a0` |
| T1_phi2 | Hai nguồn hằng hội tụ | `0x10018` | `0x10060, 0x10080` |
| T2_phi3 | Ba nguồn hằng hội tụ phẳng | `0x10028` | Ba đích như T0 |
| T3_nested | Hội tụ lồng nhau, cộng 4 ở nhánh trong | `0x1002c` | Ba đích như T0; counterexample chính |
| T4_phi3_affine | Hợp ba offset rồi cộng code base | `0x10030` | Ba đích như T0 |
| T7_unknown | Đích phụ thuộc input a0 chưa bị chặn | `0x10004` | UNKNOWN, không chấm như tập rỗng |

Giữ ID cũ để nối với báo cáo. T5/T6 không phải ELF bị thất lạc: các phép kiểm vượt K, vượt budget và cycle thuộc negative checks ở mức đồ thị, không được tạo thành binary trong bộ này.

Mỗi ELF có SHA-256 trong `manifest.json`. `*.asm.txt` là listing được sinh từ generator, không phải oracle độc lập. Năm `*-cfr.json` đi kèm dùng file offset cho NEAT; T7 không có CFR chấm điểm.

Hai bản Ghidra đã khảo sát có cùng tập reference baseline. T3 thiếu `0x10060`; T1/T2/T4 đủ đích dù decompiler có thể warning/fallback. Đọc [hướng dẫn đo](../../docs/REPRODUCING_TESTS.md) trước khi diễn giải kết quả.

Suite này là tập phản ví dụ/đối chứng do dự án xây dựng, không phải corpus do GCC/Clang sinh và không đại diện cho tần suất lỗi trên chương trình thực. Finite-set prototype chưa ghi kết quả trở lại Ghidra.
