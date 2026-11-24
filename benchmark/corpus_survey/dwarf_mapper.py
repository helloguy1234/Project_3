"""DWARF address-to-source mapper and libc/tail-call filter."""
from pathlib import Path
import posixpath
import re
import subprocess

from benchmark.core.config import tool_path
from benchmark.core.models import BenchmarkError
from benchmark.core.toolchain import backend, tool_command, wsl_path

from .builder import _DISCRIMINATOR_RE, _resolve_prefixed_tool, _safe_config

_ADDR_LINE_RE = re.compile(r"^0x[0-9a-fA-F]+$")
_TRAILING_LINE_COL_RE = re.compile(r":(\d+|\?)(?::(\d+|\?))?$")
_WSL_MNT_RE = re.compile(r"^/mnt/([A-Za-z])/(.+)$")

_COMPUTED_GOTO_RE = re.compile(r"\bgoto\s*\*")
_SWITCH_RE = re.compile(r"\bswitch\s*\(")
_CASE_RE = re.compile(r"\b(?:case\s+[^:]+|default)\s*:")
_MEMBER_OR_ARRAY_CALL_RE = re.compile(
    r"(?:[A-Za-z_]\w*(?:\s*\[[^\]]+\])*\s*(?:->|\.)\s*[A-Za-z_]\w*(?:\s*\[[^\]]+\])*\s*\(|"
    r"[A-Za-z_]\w*(?:\s*\[[^\]]+\])+\s*\()"
)
_DEREF_FP_CALL_RE = re.compile(r"\(\s*\*[^)]+\)\s*\(")
_RETURN_CALL_RE = re.compile(r"\breturn\s+[A-Za-z_]\w*\s*\(")
_TOP_CLOSE_BRACE_RE = re.compile(r"^\}")
_C_NONCODE_RE = re.compile(
    r'//[^\n]*|/\*[\s\S]*?\*/|"(?:\\[\s\S]|[^"\\\n])*"|\'(?:\\[\s\S]|[^\'\\\n])*\''
)
_CTRL_BEFORE_PAREN_RE = re.compile(r"\b(?:if|while|for|switch|return|else|do|sizeof|typeof|alignof)\b")
_STMT_KW_BEFORE_CALL = frozenset({"return", "else", "do", "case"})
_WORD_QUAL_BEFORE_FP_RE = re.compile(
    r"([A-Za-z_]\w*)\s*(?:(?:\*|\bconst\b|\bvolatile\b|\brestrict\b)\s*)*$"
)
_ATTR_KW_RE = re.compile(r"\b__attribute__\s*\(")


def _strip_c_noncode(line: str) -> str:
    return _C_NONCODE_RE.sub("", line)


def _strip_c_lines(lines: list[str]) -> list[str]:
    if not lines:
        return []
    text = "\n".join(lines)

    def _repl(match: re.Match[str]) -> str:
        tok = match.group(0)
        if tok.startswith("//"):
            return ""
        nl_count = tok.count("\n")
        if tok.startswith("/*"):
            return ("\n" * nl_count) if nl_count else " "
        if tok.startswith('"'):
            return '""' + ("\n" * nl_count)
        return "''" + ("\n" * nl_count)

    return _C_NONCODE_RE.sub(_repl, text).split("\n")


def _strip_c_attributes(text: str) -> str:
    out: list[str] = []
    pos = 0
    for match in _ATTR_KW_RE.finditer(text):
        if match.start() < pos:
            continue
        out.append(text[pos : match.start()])
        depth = 0
        end_pos = match.end() - 1
        found = False
        for i in range(match.end() - 1, len(text)):
            ch = text[i]
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    end_pos = i + 1
                    found = True
                    break
        if not found:
            out.append(text[match.start() :])
            return "".join(out)
        pos = end_pos
    out.append(text[pos:])
    return "".join(out)


def _is_func_def_header(clean_line: str) -> bool:
    brace_pos = clean_line.find("{")
    if brace_pos == -1:
        return False
    prefix = _strip_c_attributes(clean_line[:brace_pos]).strip()
    if not prefix.endswith(")") or any(ch in prefix for ch in ("=", ";", "?", ":")):
        return False
    paren_depth = 0
    open_pos = -1
    for i in range(len(prefix) - 1, -1, -1):
        ch = prefix[i]
        if ch == ")":
            paren_depth += 1
        elif ch == "(":
            paren_depth -= 1
            if paren_depth == 0:
                open_pos = i
                break
    if open_pos <= 0:
        return False
    before_params = prefix[:open_pos].strip()
    if not before_params or _CTRL_BEFORE_PAREN_RE.search(before_params):
        return False
    if clean_line[0].isspace() and len(before_params.split()) < 2:
        return False
    return True


def _starts_func_def_header(clean_lines: list[str], start_idx: int, max_lookahead: int = 8) -> bool:
    first = clean_lines[start_idx]
    stripped_first = first.strip()
    if not stripped_first or stripped_first.startswith(("}", "#")):
        return False
    brace_in_first = first.find("{")
    first_head = first if brace_in_first == -1 else first[:brace_in_first]
    if _CASE_RE.search(first_head):
        return False

    buf_parts: list[str] = []
    paren_depth = 0
    found_brace = False
    for j in range(start_idx, min(len(clean_lines), start_idx + max_lookahead)):
        ln = clean_lines[j]
        if j > start_idx and not ln.strip():
            continue
        for pos, ch in enumerate(ln):
            if ch == "(":
                paren_depth += 1
            elif ch == ")":
                paren_depth -= 1
                if paren_depth < 0:
                    return False
            elif paren_depth == 0:
                if ch in (";", "=", "?", ":"):
                    return False
                if ch == "{":
                    buf_parts.append(ln[:pos])
                    found_brace = True
                    break
        if found_brace:
            break
        buf_parts.append(ln)

    if not found_brace:
        return False

    prefix = _strip_c_attributes(" ".join(buf_parts)).strip()
    if not prefix.endswith(")"):
        return False

    p_depth = 0
    open_pos = -1
    for i in range(len(prefix) - 1, -1, -1):
        ch = prefix[i]
        if ch == ")":
            p_depth += 1
        elif ch == "(":
            p_depth -= 1
            if p_depth == 0:
                open_pos = i
                break
    if open_pos <= 0:
        return False

    before_params = prefix[:open_pos].strip()
    if not before_params or _CTRL_BEFORE_PAREN_RE.search(before_params):
        return False
    if first[0].isspace() and len(before_params.split()) < 2:
        return False
    return True


def _find_matching_paren(text: str, open_idx: int) -> int:
    depth = 0
    for i in range(open_idx, len(text)):
        ch = text[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
    return -1


def _has_cast_fp_call(text: str, prev_context: str = "") -> bool:
    for open_idx, ch in enumerate(text):
        if ch != "(":
            continue
        close_idx = _find_matching_paren(text, open_idx)
        if close_idx == -1:
            continue
        j = close_idx + 1
        while j < len(text) and text[j].isspace():
            j += 1
        if j >= len(text) or text[j] != "(":
            continue

        inner = text[open_idx + 1 : close_idx].strip()
        while inner.startswith("*"):
            inner = inner[1:].lstrip()
        while inner.startswith("("):
            m_close = _find_matching_paren(inner, 0)
            if m_close == len(inner) - 1:
                inner = inner[1:-1].strip()
            else:
                break
        if not inner.startswith("("):
            continue
        inner_close = _find_matching_paren(inner, 0)
        if inner_close == -1 or inner_close >= len(inner) - 1:
            continue
        if not inner[inner_close + 1 :].strip():
            continue

        prefix = text[:open_idx]
        if prev_context and not any(sep in prefix for sep in (";", "{", "}", "=", ",", "(")):
            before = prev_context + " " + prefix
        else:
            before = prefix
        tail_m = _WORD_QUAL_BEFORE_FP_RE.search(before)
        if tail_m and tail_m.group(1) not in _STMT_KW_BEFORE_CALL:
            continue
        return True
    return False


def _has_indirect_fp_call(text: str, prev_context: str = "") -> bool:
    if _MEMBER_OR_ARRAY_CALL_RE.search(text):
        return True
    for match in _DEREF_FP_CALL_RE.finditer(text):
        prefix = text[: match.start()]
        if prev_context and not any(sep in prefix for sep in (";", "{", "}", "=", ",", "(")):
            before = prev_context + " " + prefix
        else:
            before = prefix
        tail_m = _WORD_QUAL_BEFORE_FP_RE.search(before)
        if tail_m and tail_m.group(1) not in _STMT_KW_BEFORE_CALL:
            # Syntactically a C declaration/parameter: `<type> (*name)(...)`.
            continue
        return True
    if _has_cast_fp_call(text, prev_context=prev_context):
        return True
    return False


def _has_bounded_near_computed_goto(clean_lines: list[str], idx: int) -> bool:
    for k in range(idx - 1, max(-1, idx - 3), -1):
        ln = clean_lines[k]
        if _TOP_CLOSE_BRACE_RE.match(ln):
            break
        boundary_pos = -1
        for pos in range(len(ln) - 1, -1, -1):
            if ln[pos] in ("{", "}"):
                boundary_pos = pos
                break
        if boundary_pos != -1:
            if _COMPUTED_GOTO_RE.search(ln[boundary_pos + 1 :]):
                return True
            break
        if _COMPUTED_GOTO_RE.search(ln):
            return True

    if _is_func_def_header(clean_lines[idx]):
        d = 0
        saw = False
        for ch in clean_lines[idx]:
            if ch == "{":
                saw = True
                d += 1
            elif ch == "}":
                d -= 1
        if saw and d <= 0:
            return False

    down_depth = 0
    for k in range(idx + 1, min(len(clean_lines), idx + 3)):
        ln = clean_lines[k]
        if _TOP_CLOSE_BRACE_RE.match(ln) or _starts_func_def_header(clean_lines, k):
            break
        close_limit = len(ln)
        exited = False
        for pos, ch in enumerate(ln):
            if ch == "{":
                down_depth += 1
            elif ch == "}":
                down_depth -= 1
                if down_depth < 0:
                    close_limit = pos
                    exited = True
                    break
        if _COMPUTED_GOTO_RE.search(ln[:close_limit]):
            return True
        if exited:
            break
    return False


def _strip_loc_line_col(raw_loc: str) -> tuple[str, int | None]:
    cleaned = _DISCRIMINATOR_RE.sub("", raw_loc.strip())
    if not cleaned:
        return "", None
    match = _TRAILING_LINE_COL_RE.search(cleaned)
    line_num: int | None = None
    if match:
        if match.group(1).isdigit():
            line_num = int(match.group(1))
        path_part = cleaned[: match.start()]
    else:
        path_part = cleaned
    return path_part.strip(), line_num


def is_corpus_source_location(path_part: str, corpus_dir_wsl: str) -> bool:
    if not path_part or path_part in {"??", "<built-in>"}:
        return False
    norm_src = posixpath.normpath(path_part.replace("\\", "/"))
    norm_root = posixpath.normpath(corpus_dir_wsl.replace("\\", "/"))
    norm_prefix = "/" if norm_root == "/" else norm_root.rstrip("/") + "/"

    if norm_src != norm_root and not norm_src.startswith(norm_prefix):
        return False
    rel_parts = norm_src[len(norm_prefix) :].split("/") if norm_src.startswith(norm_prefix) else []
    if "_build" in rel_parts:
        return False
    if posixpath.basename(norm_src) == "entry_stub.c":
        return False
    return True


def _normalize_loc_path(path_part: str) -> str:
    if not path_part or path_part in {"??", "<built-in>"}:
        return path_part
    return posixpath.normpath(path_part.replace("\\", "/"))


def _resolve_local_source_path(
    norm_src: str | None,
    corpus_dir_wsl: str,
    local_corpus_dir: Path | None,
) -> Path | None:
    if not norm_src or norm_src in {"??", "<built-in>"}:
        return None
    norm_root = posixpath.normpath(corpus_dir_wsl.replace("\\", "/"))
    norm_prefix = "/" if norm_root == "/" else norm_root.rstrip("/") + "/"

    if local_corpus_dir is not None and norm_src.startswith(norm_prefix):
        rel = posixpath.relpath(norm_src, norm_root)
        cand = Path(local_corpus_dir) / Path(rel)
        if cand.is_file():
            return cand

    mnt_match = _WSL_MNT_RE.match(norm_src)
    if mnt_match:
        drive, rest = mnt_match.groups()
        cand = Path(f"{drive.upper()}:/{rest}")
        if cand.is_file():
            return cand

    direct = Path(norm_src)
    if direct.is_file():
        return direct
    return None


def _parse_addr2line_frames(output: str, corpus_dir_wsl: str) -> dict[int, list[dict]]:
    parsed: dict[int, list[dict]] = {}
    cur_addr: int | None = None
    chunk_lines: list[str] = []

    def flush() -> None:
        if cur_addr is None or not chunk_lines:
            return
        frames: list[dict] = []
        idx = 0
        while idx + 1 < len(chunk_lines):
            fn = chunk_lines[idx].strip()
            loc = chunk_lines[idx + 1].strip()
            path_part, line_num = _strip_loc_line_col(loc)
            norm_path = _normalize_loc_path(path_part)
            is_corpus = is_corpus_source_location(norm_path, corpus_dir_wsl)
            frames.append(
                {
                    "function": None if fn in {"", "??"} else fn,
                    "file": None if norm_path in {"", "??", "<built-in>"} else norm_path,
                    "line": line_num,
                    "is_corpus_source": is_corpus,
                }
            )
            idx += 2
        if not frames and len(chunk_lines) == 1:
            path_part, line_num = _strip_loc_line_col(chunk_lines[0])
            norm_path = _normalize_loc_path(path_part)
            frames.append(
                {
                    "function": None,
                    "file": None if norm_path in {"", "??", "<built-in>"} else norm_path,
                    "line": line_num,
                    "is_corpus_source": is_corpus_source_location(norm_path, corpus_dir_wsl),
                }
            )
        parsed[cur_addr] = frames

    for raw_line in output.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if _ADDR_LINE_RE.match(line):
            flush()
            cur_addr = int(line, 16)
            chunk_lines = []
        elif cur_addr is not None:
            chunk_lines.append(line)
    flush()
    return parsed


def _select_primary_frame(frames: list[dict]) -> dict | None:
    if not frames:
        return None
    first = frames[0]
    if first["is_corpus_source"]:
        return first
    if first["file"] is None:
        for frame in frames[1:]:
            if frame["is_corpus_source"]:
                return frame
    return first


def _is_preprocessor_line(clean_lines: list[str], line_idx: int) -> bool:
    m = line_idx
    while m > 0 and clean_lines[m - 1].rstrip().endswith("\\"):
        m -= 1
    return clean_lines[m].lstrip().startswith("#")


def _detect_source_construct(
    lines: list[str],
    source_line: int | None,
    is_corpus_source: bool,
    source_file: str | None,
    is_direct_auipc_jr: bool,
    source_func: str | None = None,
) -> str:
    if is_direct_auipc_jr:
        return "other"
    if not is_corpus_source:
        return "unresolved" if source_file is None else "other"
    if source_line is None or not lines or source_line < 1 or source_line > len(lines):
        return "unresolved"

    clean_lines = _strip_c_lines(lines)
    idx = source_line - 1
    clean_target = clean_lines[idx]
    if _COMPUTED_GOTO_RE.search(clean_target):
        return "computed_goto"
    if _SWITCH_RE.search(clean_target):
        return "switch"
    if _has_bounded_near_computed_goto(clean_lines, idx):
        return "computed_goto"

    if clean_target.rstrip().endswith((";", "}")):
        target_join = clean_target
    else:
        target_join = " ".join(clean_lines[idx : min(len(clean_lines), idx + 2)])
    call_check_text = target_join
    if _is_func_def_header(clean_target):
        call_check_text = clean_target[clean_target.find("{") + 1 :]
    prev_ctx = ""
    k = idx - 1
    while k >= 0 and (not clean_lines[k].strip() or _is_preprocessor_line(clean_lines, k)):
        k -= 1
    if k >= 0 and not clean_lines[k].rstrip().endswith((";", "{", "}", ":")):
        prev_ctx = clean_lines[k]
    if not _CASE_RE.search(clean_target) and _has_indirect_fp_call(call_check_text, prev_context=prev_ctx):
        return "tail_call_fp"

    # Upward search for enclosing switch, bounded by top-level closing brace '^}'.
    up_lines: list[str] = []
    for k in range(idx, max(-1, idx - 26), -1):
        if k < idx and _TOP_CLOSE_BRACE_RE.match(clean_lines[k]):
            break
        up_lines.append(clean_lines[k])
    up_lines.reverse()
    sw_candidates = [
        (i, m.start())
        for i, ln in enumerate(up_lines)
        for m in _SWITCH_RE.finditer(ln)
    ]
    if sw_candidates:
        near_case_window = "\n".join(clean_lines[max(0, idx - 2) : min(len(clean_lines), idx + 3)])
        last_rel_i = len(up_lines) - 1
        for sw_pos, sw_col in reversed(sw_candidates):
            depth = 0
            prev_depth = 0
            saw_brace = False
            closed_before_target = False
            exited_at_target = False
            for rel_i in range(sw_pos, len(up_lines)):
                ln = up_lines[rel_i]
                prev_depth = depth
                segment = ln[sw_col:] if rel_i == sw_pos else ln
                for pos, ch in enumerate(segment):
                    if ch == "{":
                        saw_brace = True
                        depth += 1
                    elif ch == "}":
                        depth -= 1
                        if saw_brace and depth <= 0:
                            if rel_i < last_rel_i:
                                closed_before_target = True
                                break
                            before_close = segment[:pos].strip()
                            after_close = segment[pos + 1 :].strip()
                            if not before_close and after_close not in {"", ";"}:
                                exited_at_target = True
                                break
                if closed_before_target or exited_at_target:
                    break
            if closed_before_target or exited_at_target:
                continue
            if saw_brace:
                if depth > 0 or prev_depth > 0:
                    return "switch"
            elif _CASE_RE.search(near_case_window):
                return "switch"

    # Downward scan for switch (handles Clang inlined helpers before switch in same function
    # or inside source_func body, e.g. picojpeg processMarkers line 885 -> 906).
    down_end = min(len(clean_lines), idx + 31)
    down_depth = 0
    in_top_fn_from_idx = _starts_func_def_header(clean_lines, idx)
    saw_fn_open = False
    for k in range(idx, down_end):
        clean_k = clean_lines[k]
        if k > idx and _TOP_CLOSE_BRACE_RE.match(clean_k):
            break
        if (
            k > idx
            and down_depth == 0
            and (not in_top_fn_from_idx or saw_fn_open)
            and _starts_func_def_header(clean_lines, k)
        ):
            break
        exited_block = False
        close_limit = len(clean_k)
        for pos, ch in enumerate(clean_k):
            if ch == "{":
                down_depth += 1
                if in_top_fn_from_idx:
                    saw_fn_open = True
            elif ch == "}":
                down_depth -= 1
                if down_depth < 0 or (in_top_fn_from_idx and saw_fn_open and down_depth <= 0):
                    exited_block = True
                    close_limit = pos
                    break
        if _SWITCH_RE.search(clean_k[:close_limit]):
            return "switch"
        if exited_block:
            break

    if source_func:
        fn_sig_re = re.compile(rf"\b{re.escape(source_func)}\s*\(")
        fn_search_end = min(len(clean_lines), idx + 25)
        fn_idx: int | None = None
        fn_open_line: int | None = None
        fn_open_col: int | None = None
        for k in range(idx, fn_search_end):
            clean_k = clean_lines[k]
            m = fn_sig_re.search(clean_k)
            if not m:
                continue
            before_fn = _strip_c_attributes(clean_k[: m.start()])
            if any(ch in before_fn for ch in ("=", "(", ";", ",", "?", ":", ".")) or "->" in before_fn:
                continue
            if _CTRL_BEFORE_PAREN_RE.search(before_fn):
                continue
            paren_depth = 0
            closed_parens = False
            found_brace: tuple[int, int] | None = None
            aborted_decl = False
            for j in range(k, min(len(clean_lines), k + 8)):
                seg = clean_lines[j]
                start_col = m.end() - 1 if j == k else 0
                for col in range(start_col, len(seg)):
                    ch = seg[col]
                    if not closed_parens:
                        if ch == "(":
                            paren_depth += 1
                        elif ch == ")":
                            paren_depth -= 1
                            if paren_depth == 0:
                                closed_parens = True
                    else:
                        if ch == ";":
                            aborted_decl = True
                            break
                        if ch == "{":
                            found_brace = (j, col)
                            break
                if aborted_decl or found_brace is not None:
                    break
            if found_brace is not None:
                fn_idx = k
                fn_open_line, fn_open_col = found_brace
                break

        if fn_idx is not None and fn_open_line is not None and fn_open_col is not None:
            fn_depth = 0
            fn_saw_open = False
            for k in range(fn_open_line, min(len(clean_lines), fn_idx + 35)):
                clean_k = clean_lines[k]
                start_col = fn_open_col if k == fn_open_line else 0
                sub = clean_k[start_col:]
                close_pos = len(sub)
                for pos, ch in enumerate(sub):
                    if ch == "{":
                        fn_saw_open = True
                        fn_depth += 1
                    elif ch == "}":
                        fn_depth -= 1
                        if fn_saw_open and fn_depth <= 0:
                            close_pos = pos
                            break
                if _SWITCH_RE.search(sub[:close_pos]):
                    return "switch"
                if fn_saw_open and fn_depth <= 0:
                    break

    if not _CASE_RE.search(clean_target) and _RETURN_CALL_RE.search(target_join):
        return "tail_call_fp"

    return "other"


def _format_snippet(lines: list[str], source_line: int | None) -> str:
    if source_line is None or not lines or source_line < 1 or source_line > len(lines):
        return ""
    start = max(1, source_line - 5)
    end = min(len(lines), source_line + 5)
    out = []
    for ln in range(start, end + 1):
        marker = ">" if ln == source_line else " "
        out.append(f"{marker} {ln:5d}: {lines[ln - 1]}")
    return "\n".join(out)


def map_sites_with_dwarf(
    config: dict,
    debug_elf: Path,
    sites: list[dict],
    corpus_dir_wsl: str,
    local_corpus_dir: Path | None = None,
) -> list[dict]:
    if not sites:
        return []

    cfg = _safe_config(config)
    debug_elf = Path(debug_elf)
    gcc_path = tool_path(cfg, "gcc")
    addr2line_bin = _resolve_prefixed_tool(
        cfg,
        "addr2line",
        gcc_path,
        ["riscv32-unknown-elf-addr2line", "riscv64-unknown-elf-addr2line", "llvm-addr2line", "addr2line"],
    )
    if not addr2line_bin:
        raise BenchmarkError("MISSING_TOOL", "addr2line unavailable; configure tools.addr2line or RISC-V toolchain")

    use_wsl = backend(cfg) == "wsl"
    debug_arg = wsl_path(cfg, debug_elf.resolve()) if use_wsl else str(debug_elf)

    addrs_hex: list[str] = []
    site_addrs: list[int | None] = []
    for site in sites:
        raw_site = site.get("site")
        if raw_site is None:
            site_addrs.append(None)
            continue
        try:
            addr_val = int(str(raw_site), 0)
        except ValueError:
            site_addrs.append(None)
            continue
        site_addrs.append(addr_val)
        addrs_hex.append(f"0x{addr_val:x}")

    frames_by_addr: dict[int, list[dict]] = {}
    if addrs_hex:
        cmd = tool_command(cfg, [addr2line_bin, "-e", debug_arg, "-f", "-i", "-a"])
        stdin_payload = "\n".join(addrs_hex) + "\n"
        try:
            proc = subprocess.run(
                cmd,
                input=stdin_payload,
                capture_output=True,
                text=True,
                errors="replace",
                timeout=60,
            )
        except subprocess.TimeoutExpired as exc:
            raise BenchmarkError("TIMEOUT", f"addr2line timed out after {exc.timeout}s", cmd) from exc
        except OSError as exc:
            raise BenchmarkError("MISSING_TOOL", f"addr2line invocation failed: {exc}", cmd) from exc

        if proc.returncode != 0:
            raise BenchmarkError(
                "INVALID_ELF",
                f"addr2line exited with status {proc.returncode}: {proc.stderr.strip()}",
                cmd,
                proc.stdout,
                proc.stderr,
            )
        frames_by_addr = _parse_addr2line_frames(proc.stdout, corpus_dir_wsl)

    file_cache: dict[Path, list[str]] = {}
    enriched: list[dict] = []
    for site, addr_val in zip(sites, site_addrs):
        frames = frames_by_addr.get(addr_val, []) if addr_val is not None else []
        primary = _select_primary_frame(frames)
        source_file = primary["file"] if primary else None
        source_line = primary["line"] if primary else None
        source_func = primary["function"] if primary else None
        is_corpus = bool(primary["is_corpus_source"]) if primary else False

        lines: list[str] = []
        if is_corpus and source_file:
            local_path = _resolve_local_source_path(source_file, corpus_dir_wsl, local_corpus_dir)
            if local_path is not None:
                if local_path not in file_cache:
                    try:
                        file_cache[local_path] = local_path.read_text(encoding="utf-8", errors="replace").splitlines()
                    except OSError:
                        file_cache[local_path] = []
                lines = file_cache[local_path]

        snippet = _format_snippet(lines, source_line) if (is_corpus and lines) else ""
        construct = _detect_source_construct(
            lines=lines,
            source_line=source_line,
            is_corpus_source=is_corpus,
            source_file=source_file,
            is_direct_auipc_jr=bool(site.get("is_direct_auipc_jr")),
            source_func=source_func,
        )

        enriched.append(
            {
                **site,
                "source_file": source_file,
                "source_line": source_line,
                "source_func": source_func,
                "inlined_frames": frames,
                "is_corpus_source": is_corpus,
                "source_snippet": snippet,
                "source_construct": construct,
            }
        )

    return enriched
