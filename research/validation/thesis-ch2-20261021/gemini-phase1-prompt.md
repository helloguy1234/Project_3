TASK
Thực hiện Phase 1 sửa cấu trúc luận văn theo kế hoạch. Bạn là cố vấn văn chương và người trực tiếp sửa LaTeX; Codex sẽ kiểm chứng kỹ thuật và build.

READ FIRST
- D:/BT/Project_3/AGENTS.md
- D:/BT/Project_3/research/docs/DoAn_Report/CONTEXT.md
- D:/BT/Project_3/research/docs/DoAn_Report/TASK.md
- D:/BT/Project_3/research/docs/DoAn_Report/WRITING_BRIEF.md
- D:/BT/Project_3/research/docs/inputs/Ke_hoach_sua_chua_DoAn_RISCV_Ghidra.docx
- D:/BT/Project_3/research/docs/inputs/Huong_dan_viet_bai_luan_luan_van_ky_thuat.docx
- active LaTeX sources under D:/BT/Project_3/research/docs/DoAn_Report/

SCOPE — EDIT ONLY
- research/docs/DoAn_Report/Chuong/1_Gioi_thieu.tex
- research/docs/DoAn_Report/Chuong/2_Khao_sat.tex (scaffold headings and chapter-opening intent only; do not write the full survey yet)
- research/docs/DoAn_Report/Chuong/3_Cong_nghe.tex
- research/docs/DoAn_Report/Chuong/4_Ket_qua_thuc_nghiem.tex
- research/docs/DoAn_Report/Chuong/5_Giai_phap_dong_gop.tex
- research/docs/DoAn_Report/Chuong/6_Ket_luan.tex
- research/docs/DoAn_Report/Tu_viet_tat.tex
- research/docs/DoAn_Report/Danh_sach_tai_lieu_tham_khao.bib
- research/docs/DoAn_Report/README.md
- create research/docs/DoAn_Report/CONTENT_BANK.md

CONTRACT
1. Preserve the good argument in Chapter 1 but enforce the plan's roles:
   - 1.1 problem/difficulty/significance only;
   - 1.2 prior work/gap/objectives/scope at overview level;
   - 1.3 high-level approach only;
   - 1.4 accurate prose description of Chapters 2–6.
2. Remove from Chapter 1 the detailed T3 2/3-vs-3/3 result, Ghidra version details, K=8, node budget, cycle/unknown mechanics, runtime/memory discussion, Java implementation plan and deep SJA comparison.
3. Preserve every useful removed passage in CONTENT_BANK.md under Banks A–F from WRITING_BRIEF, with destination chapter/section and truth category. Content bank is internal planning, not thesis prose.
4. Replace the application/use-case/template content in Chapters 2–6 with the exact research-oriented structure in the repair plan. Chapter 2 remains a concise scaffold for Phase 2. Chapters 3–6 should be clean outlines with brief chapter intro/end prose and explicit TODO comments, not invented results.
5. Replace sample acronyms with thesis-relevant entries: CFG, ISA, ELF, SSA, IR, VSA, RV32I and P-code where compatible with the glossary system.
6. Remove unrelated template references (WordNet, HTTP, IoT, SDN, networking textbooks). Keep relevant research entries. Do not invent metadata.
7. Update README so the authoritative path is research/docs/DoAn_Report and status accurately says Chapter 1 restructured, Chapter 2 scaffold pending Phase 2, Chapters 3–6 outlines, admin/front matter unfinished.
8. Scientific Vietnamese, cohesive paragraphs, no unsupported novelty claims. Follow all forbidden-claim rules in WRITING_BRIEF.

DO NOT
- Do not edit project/, benchmark/, research evidence, template, root docs/DoAn_Report, context/task/worklog, or generated PDFs.
- Do not fabricate experiments, compiler-corpus prevalence, plugin completion, runtime or memory results.
- Do not claim Ghidra lacks VSA or cannot handle MULTIEQUAL.
- Do not fill personal/admin placeholders.

ACCEPTANCE
- Chapter 1 contains no K=8, detailed budgets/rejection mechanics or 2/3-vs-3/3 result.
- Chapters 2–6 headings match the repair plan.
- CONTENT_BANK.md contains the moved technical material and source/evidence pointers.
- BibTeX contains no unrelated template entries and remains syntactically valid.
- LaTeX source remains structurally compilable; Codex will run latexmk.

RETURN
- concise status
- files changed
- major editorial decisions
- anything uncertain that Codex must verify
- do not restate this prompt
