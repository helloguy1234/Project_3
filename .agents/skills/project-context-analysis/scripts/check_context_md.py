#!/usr/bin/env python3
"""Deterministic validator for repository context, handoff, and skill Markdown files."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

CONTEXT_FILES = [
    ".agents/memory/CONTEXT.md",
    ".agents/memory/domains/project/CONTEXT.md",
    ".agents/memory/domains/benchmark/CONTEXT.md",
    ".agents/memory/domains/research/CONTEXT.md",
    ".agents/memory/domains/research/reports/CONTEXT.md",
]

TASK_FILES = [
    ".agents/memory/TASK.md",
]

OTHER_MD_FILES = [
    "AGENTS.md",
    ".agents/memory/DEAD_ENDS.md",
    "README.md",
    "project/README.md",
    "benchmark/README.md",
    "research/README.md",
    "research/reports/README.md",
    "research/reports/DoAn_Report/README.md",
    "research/evidence/README.md",
    "research/notes/README.md",
    "research/references/README.md",
    "research/archive/README.md",
    "archive/README.md",
]

HISTORICAL_MD_FILES = [
    ".agents/memory/WORKLOG.md",
    ".agents/memory/CHAT_CONTEXT.md",
    ".agents/memory/domains/project/WORKLOG.md",
    ".agents/memory/domains/benchmark/WORKLOG.md",
    ".agents/memory/domains/research/WORKLOG.md",
    ".agents/memory/domains/research/reports/WORKLOG.md",
]

AGENTS_MAX_BYTES = 20000
TASK_MAX_LINES = 150
DEAD_ENDS_MAX_LINES = 150

VALID_STATUSES = ("PLANNED", "IN_PROGRESS", "PAUSED", "BLOCKED", "DONE", "CANCELLED")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
FENCE_RE = re.compile(r"^(`{3,}|~{3,})")
INLINE_CODE_RE = re.compile(r"`[^`]*`")
LAST_UPDATED_RE = re.compile(r"^Last updated:\s*\d{4}-\d{2}-\d{2}\b", re.MULTILINE)
TASK_HEADER_RE = re.compile(r"^#\s+Active Task\s+[—-]+\s+(T-\d{8}-\d{2})\b", re.MULTILINE)
TASK_STATUS_RE = re.compile(
    r"^Status:\s*(PLANNED|IN_PROGRESS|PAUSED|BLOCKED|DONE|CANCELLED)\b", re.MULTILINE
)


def strip_fences_keep_lines(text: str) -> list[tuple[int, str]]:
    """Return (1-based line_no, line_text) outside fenced code blocks."""
    kept: list[tuple[int, str]] = []
    fence_char: str | None = None
    fence_len = 0
    for idx, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip()
        m = FENCE_RE.match(stripped)
        if fence_char is None:
            if m:
                fence_char = m.group(1)[0]
                fence_len = len(m.group(1))
                continue
            kept.append((idx, line))
        else:
            if m and m.group(1)[0] == fence_char and len(m.group(1)) >= fence_len and stripped[len(m.group(1)):].strip() == "":
                fence_char = None
                fence_len = 0
    return kept


def extract_section(text: str, heading: str) -> str | None:
    """Return body of a level-2 Markdown section up to the next level-2 heading."""
    pattern = re.compile(rf"^##\s+{re.escape(heading)}\s*$", re.MULTILINE)
    m = pattern.search(text)
    if not m:
        return None
    start = m.end()
    next_h = re.compile(r"^##\s+", re.MULTILINE).search(text, start)
    end = next_h.start() if next_h else len(text)
    return text[start:end]


def extract_link_target(raw_value: str) -> str | None:
    """Extract target path from a Markdown link or bare value."""
    val = raw_value.strip()
    if not val or val.lower() == "none":
        return None
    m = LINK_RE.search(val)
    target = m.group(1).strip() if m else val
    if target.startswith("<") and target.endswith(">"):
        target = target[1:-1].strip()
    return target.split("#", 1)[0].strip() or None


def check_links(root: Path, md_files: list[Path], errors: list[str]) -> None:
    for path in md_files:
        if not path.exists():
            errors.append(f"MISSING_FILE: {path.relative_to(root).as_posix()}")
            continue
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        for line_no, line in strip_fences_keep_lines(text):
            cleaned = INLINE_CODE_RE.sub("", line)
            for m in LINK_RE.finditer(cleaned):
                target = m.group(1).strip()
                if target.startswith(("http://", "https://", "mailto:", "file://", "#")):
                    continue
                if target.startswith("<") and target.endswith(">"):
                    target = target[1:-1].strip()
                target_clean = target.split("#", 1)[0].strip()
                if not target_clean:
                    continue
                resolved = (path.parent / target_clean).resolve()
                if not resolved.exists():
                    errors.append(f"BROKEN_LINK: {rel}:{line_no} -> {target!r}")


def check_sizes_and_metadata(
    root: Path,
    skill_files: list[Path],
    errors: list[str],
    stats: dict[str, object],
) -> dict[Path, tuple[str, str]]:
    agents_path = root / "AGENTS.md"
    if agents_path.exists():
        agents_bytes = len(agents_path.read_bytes())
        stats["agents_bytes"] = agents_bytes
        if agents_bytes > AGENTS_MAX_BYTES:
            errors.append(
                f"SIZE_EXCEEDED: AGENTS.md is {agents_bytes} bytes (limit {AGENTS_MAX_BYTES} bytes)"
            )

    dead_ends_path = root / ".agents" / "memory" / "DEAD_ENDS.md"
    if dead_ends_path.exists():
        de_text = dead_ends_path.read_text(encoding="utf-8")
        de_lines = len(de_text.splitlines())
        stats["dead_ends_lines"] = de_lines
        if de_lines > DEAD_ENDS_MAX_LINES:
            errors.append(
                f"SIZE_EXCEEDED: .agents/memory/DEAD_ENDS.md is {de_lines} lines (limit {DEAD_ENDS_MAX_LINES} lines)"
            )
        if not LAST_UPDATED_RE.search(de_text):
            errors.append("MISSING_METADATA: .agents/memory/DEAD_ENDS.md missing 'Last updated: YYYY-MM-DD'")
    else:
        errors.append("MISSING_FILE: .agents/memory/DEAD_ENDS.md")

    for rel in CONTEXT_FILES:
        p = root / rel
        if p.exists():
            text = p.read_text(encoding="utf-8")
            if not LAST_UPDATED_RE.search(text):
                errors.append(f"MISSING_METADATA: {rel} missing 'Last updated: YYYY-MM-DD'")

    task_info: dict[Path, tuple[str, str]] = {}
    task_line_stats: dict[str, int] = {}
    for rel in TASK_FILES:
        p = root / rel
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        lines = len(text.splitlines())
        task_line_stats[rel] = lines
        if lines > TASK_MAX_LINES:
            errors.append(
                f"SIZE_EXCEEDED: {rel} is {lines} lines (limit {TASK_MAX_LINES} lines)"
            )
        if not LAST_UPDATED_RE.search(text):
            errors.append(f"MISSING_METADATA: {rel} missing 'Last updated: YYYY-MM-DD'")
        hm = TASK_HEADER_RE.search(text)
        sm = TASK_STATUS_RE.search(text)
        if not hm:
            errors.append(f"MISSING_METADATA: {rel} missing '# Active Task — T-YYYYMMDD-NN'")
        if not sm:
            errors.append(f"MISSING_METADATA: {rel} missing valid 'Status: ...'")
        if hm and sm:
            task_info[p.resolve()] = (hm.group(1), sm.group(1))
    stats["task_lines"] = task_line_stats

    for sp in skill_files:
        rel = sp.relative_to(root).as_posix()
        text = sp.read_text(encoding="utf-8")
        lines = text.splitlines()
        if not lines or lines[0].strip() != "---":
            errors.append(f"SKILL_FRONTMATTER: {rel} missing opening '---'")
            continue
        end_idx = None
        for idx in range(1, min(len(lines), 40)):
            if lines[idx].strip() == "---":
                end_idx = idx
                break
        if end_idx is None:
            errors.append(f"SKILL_FRONTMATTER: {rel} missing closing '---'")
            continue
        fm = "\n".join(lines[1:end_idx])
        if not re.search(r"^name:\s*\S+", fm, re.MULTILINE):
            errors.append(f"SKILL_FRONTMATTER: {rel} missing 'name:'")
        if not re.search(r"^description:\s*\S+", fm, re.MULTILINE):
            errors.append(f"SKILL_FRONTMATTER: {rel} missing 'description:'")

    return task_info


def check_task_sync(
    root: Path,
    task_info: dict[Path, tuple[str, str]],
    errors: list[str],
) -> None:
    for rel in CONTEXT_FILES:
        p = root / rel
        if not p.exists():
            continue
        text = p.read_text(encoding="utf-8")
        active_sec = extract_section(text, "Active work")
        if active_sec is not None:
            id_m = re.search(r"^-\s*(?:Task ID|Related task):\s*(.+)$", active_sec, re.MULTILINE)
            st_m = re.search(r"^-\s*Status:\s*(.+)$", active_sec, re.MULTILINE)
            ctx_m = re.search(r"^-\s*Authoritative task context:\s*(.+)$", active_sec, re.MULTILINE)

            raw_id = id_m.group(1).strip() if id_m else ""
            raw_st = st_m.group(1).strip() if st_m else ""
            raw_ctx = ctx_m.group(1).strip() if ctx_m else ""

            tid_match = re.search(r"\b(T-\d{8}-\d{2})\b", raw_id)
            target_clean = extract_link_target(raw_ctx) if raw_ctx else None

            if raw_id.lower() == "none" and (
                (raw_st and raw_st.lower() != "none")
                or (target_clean is not None)
            ):
                errors.append(
                    f"SYNC_ERROR: {rel} Active work has Task ID 'none' but Status={raw_st!r}, context={raw_ctx!r}"
                )
            elif tid_match and target_clean is None:
                errors.append(
                    f"SYNC_ERROR: {rel} Active work lists {tid_match.group(1)} without Authoritative task context"
                )
            elif tid_match and target_clean is not None:
                resolved = (p.parent / target_clean).resolve()
                if resolved not in task_info:
                    errors.append(
                        f"SYNC_ERROR: {rel} Authoritative task context {target_clean!r} is not a valid TASK.md"
                    )
                else:
                    expected_id, expected_status = task_info[resolved]
                    if tid_match.group(1) != expected_id:
                        errors.append(
                            f"SYNC_ERROR: {rel} references {tid_match.group(1)} but {target_clean} has {expected_id}"
                        )
                    if raw_st != expected_status:
                        errors.append(
                            f"SYNC_ERROR: {rel} Status is {raw_st!r} but {target_clean} has {expected_status!r}"
                        )

        if rel == ".agents/memory/CONTEXT.md":
            idx_sec = extract_section(text, "Active work index")
            if idx_sec is None:
                errors.append("MISSING_SECTION: .agents/memory/CONTEXT.md missing '## Active work index'")
                continue
            for line in idx_sec.splitlines():
                stripped = line.strip()
                if not stripped.startswith("|") or stripped.startswith("|---") or "Task ID" in stripped:
                    continue
                cols = [c.strip() for c in stripped.strip("|").split("|")]
                if len(cols) < 4:
                    continue
                row_id_m = re.search(r"\b(T-\d{8}-\d{2})\b", cols[1])
                row_status = cols[2]
                row_target = extract_link_target(cols[3])
                if not row_id_m or not row_target:
                    continue
                resolved = (p.parent / row_target).resolve()
                if resolved not in task_info:
                    errors.append(
                        f"SYNC_ERROR: .agents/memory/CONTEXT.md Active work index target {row_target!r} is not a valid TASK.md"
                    )
                    continue
                expected_id, expected_status = task_info[resolved]
                if row_id_m.group(1) != expected_id:
                    errors.append(
                        f"SYNC_ERROR: .agents/memory/CONTEXT.md index row has {row_id_m.group(1)} but {row_target} has {expected_id}"
                    )
                if row_status != expected_status:
                    errors.append(
                        f"SYNC_ERROR: .agents/memory/CONTEXT.md index row has Status {row_status!r} but {row_target} has {expected_status!r}"
                    )


def check_codex_mirror(root: Path, skill_files: list[Path], errors: list[str]) -> int:
    codex_dir = root / ".codex" / "skills"
    if not codex_dir.is_dir():
        return 0
    checked = 0
    for sp in skill_files:
        rel_sub = sp.relative_to(root / ".agents" / "skills")
        mirror = codex_dir / rel_sub
        checked += 1
        if not mirror.exists():
            errors.append(f"MIRROR_MISSING: .codex/skills/{rel_sub.as_posix()}")
            continue
        if sp.read_bytes() != mirror.read_bytes():
            errors.append(f"MIRROR_DRIFT: .codex/skills/{rel_sub.as_posix()} differs from .agents/skills/{rel_sub.as_posix()}")
    return checked


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate RV32I/Ghidra context and skill Markdown files.")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[4],
        help="Repository root directory",
    )
    parser.add_argument(
        "--skip-codex-mirror",
        action="store_true",
        help="Skip checking .codex/skills mirror parity",
    )
    args = parser.parse_args()
    root = args.root.resolve()

    skill_files = sorted((root / ".agents" / "skills").glob("*/SKILL.md"))
    ref_files = sorted((root / ".agents" / "skills").glob("*/references/*.md"))
    md_files = [root / rel for rel in (["AGENTS.md"] + CONTEXT_FILES + TASK_FILES + [f for f in OTHER_MD_FILES if f != "AGENTS.md"])]
    md_files.extend(skill_files)
    md_files.extend(ref_files)

    errors: list[str] = []
    stats: dict[str, object] = {}

    check_links(root, md_files, errors)
    for rel in HISTORICAL_MD_FILES:
        if not (root / rel).exists():
            errors.append(f"MISSING_FILE: {rel}")
    task_info = check_sizes_and_metadata(root, skill_files, errors, stats)
    check_task_sync(root, task_info, errors)
    mirrored = 0 if args.skip_codex_mirror else check_codex_mirror(root, skill_files, errors)

    if errors:
        print(f"FAIL ({len(errors)} issue(s) found):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    task_summary = ", ".join(f"{k}={v}L" for k, v in stats.get("task_lines", {}).items())
    print(
        f"OK: {len(md_files)} MD files checked, 0 broken links, "
        f"AGENTS.md={stats.get('agents_bytes', 0)}B (<= {AGENTS_MAX_BYTES}B), "
        f"DEAD_ENDS.md={stats.get('dead_ends_lines', 0)}L (<= {DEAD_ENDS_MAX_LINES}L), "
        f"TASK=[{task_summary}] (<= {TASK_MAX_LINES}L), "
        f"codex_mirror={mirrored} skill(s) synced."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
