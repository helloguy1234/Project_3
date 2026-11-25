#!/usr/bin/env python
"""Deterministic integrity checker for research directory layout and routing manifest."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.stdout.reconfigure(encoding="utf-8")


def main():
    layout_file = ROOT / "research" / "layout.json"
    if not layout_file.is_file():
        raise FileNotFoundError(f"Missing layout manifest: {layout_file}")

    layout = json.loads(layout_file.read_text(encoding="utf-8"))

    # 1. Check roles
    for role_name, rel_path in layout.get("roles", {}).items():
        full_path = ROOT / rel_path
        if not full_path.exists():
            raise AssertionError(f"Role '{role_name}' path does not exist: {rel_path}")

    # 2. Check packaging targets
    for d in layout.get("packaging", {}).get("include_dirs", []):
        if not (ROOT / d).is_dir():
            raise AssertionError(f"Packaging include_dir does not exist: {d}")
    for f in layout.get("packaging", {}).get("include_files", []):
        if not (ROOT / f).is_file():
            raise AssertionError(f"Packaging include_file does not exist: {f}")

    # 3. Check legacy aliases destination existence
    broken_aliases = []
    for old_path, new_path in layout.get("legacy_aliases", {}).items():
        target = ROOT / new_path
        if not target.exists():
            broken_aliases.append(f"{old_path} -> {new_path} (MISSING)")
    if broken_aliases:
        raise AssertionError("Broken legacy aliases in layout.json:\n  " + "\n  ".join(broken_aliases))

    # 4. Check research root hygiene
    allowed_root_files = {"README.md", "CONTEXT.md", "WORKLOG.md", "layout.json"}
    allowed_root_dirs = {"reports", "evidence", "notes", "references", "archive"}
    stray_items = []
    for item in (ROOT / "research").iterdir():
        if item.name.startswith("."):
            continue
        if item.is_file() and item.name not in allowed_root_files:
            stray_items.append(f"Stray file in research root: {item.name}")
        elif item.is_dir() and item.name not in allowed_root_dirs:
            stray_items.append(f"Stray dir in research root: {item.name}")
    if stray_items:
        raise AssertionError("Research root hygiene violation:\n  " + "\n  ".join(stray_items))

    # 5. Check reports/DoAn_Report isolation
    doan_dir = ROOT / "research" / "reports" / "DoAn_Report"
    if (doan_dir / "build").exists():
        raise AssertionError(f"DoAn_Report contains build directory: {doan_dir / 'build'}")
    if (doan_dir / "Chuong" / "build").exists():
        raise AssertionError(f"DoAn_Report/Chuong contains build directory: {doan_dir / 'Chuong' / 'build'}")

    forbidden_names = {"TASK.md", "CONTENT_BANK.md", "WRITING_BRIEF.md", "Chuong_1.tex", "Chuong_1.pdf"}
    found_forbidden = [f.name for f in doan_dir.iterdir() if f.name in forbidden_names]
    if found_forbidden:
        raise AssertionError(f"DoAn_Report contains non-LaTeX planning/draft files: {found_forbidden}")

    # 6. Check template isolation
    template_dir = ROOT / "research" / "reports" / "template"
    if not (template_dir / "DoAn.tex").is_file():
        raise AssertionError(f"Template is missing master DoAn.tex: {template_dir}")

    print("OK: research layout manifest and directory structure verified successfully.")


if __name__ == "__main__":
    main()
