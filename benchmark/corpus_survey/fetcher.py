"""Idempotent shallow-clone fetcher and manifest.lock.json manager."""
from datetime import datetime, timezone
from pathlib import Path
import subprocess

from benchmark.core.models import BenchmarkError
from benchmark.core.storage import read_json, write_json
from benchmark.core.toolchain import backend, tool_command, wsl_path

from .registry import RepoSpec, resolve_tool


def _run_git(cfg: dict, git_bin: str, args: list[str]) -> subprocess.CompletedProcess[str]:
    command = tool_command(cfg, [git_bin, *args])
    try:
        proc = subprocess.run(command, capture_output=True, text=True, errors="replace", timeout=300)
    except subprocess.TimeoutExpired as exc:
        stdout = exc.stdout.decode("utf-8", errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
        stderr = exc.stderr.decode("utf-8", errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        raise BenchmarkError(
            "TIMEOUT",
            f"git {' '.join(args)} timed out after {exc.timeout}s",
            command,
            stdout,
            stderr,
        ) from exc
    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout).strip()
        raise BenchmarkError("INTERNAL_ERROR", f"git {' '.join(args)} failed: {detail}", command, proc.stdout, proc.stderr)
    return proc


def fetch_repos(
    specs: list[RepoSpec],
    corpus_root: Path,
    lock_path: Path,
    config: dict | None = None,
) -> dict:
    """Shallow-clone repos idempotently into corpus_root and record commit SHAs in lock_path."""
    from . import SCHEMA_VERSION

    cfg = config if config is not None else {"toolchain": {"backend": "native"}}
    corpus_root = Path(corpus_root)
    lock_path = Path(lock_path)
    corpus_root.mkdir(parents=True, exist_ok=True)

    if lock_path.is_file():
        lock_data = read_json(lock_path)
    else:
        lock_data = {"schema_version": SCHEMA_VERSION, "repos": {}}
    lock_data["schema_version"] = SCHEMA_VERSION
    repos_map = lock_data.get("repos") or {}
    if not isinstance(repos_map, dict):
        raise ValueError(f"Invalid lockfile 'repos' entry in {lock_path}: expected object")
    lock_data["repos"] = repos_map

    git_bin = resolve_tool(cfg, "git", ["git"]) or "git"
    use_wsl = backend(cfg) == "wsl"
    seen_dirs: dict[Path, tuple[str, str]] = {}

    for spec in specs:
        dest = spec.repo_dir(corpus_root)
        dest_arg = wsl_path(cfg, dest.resolve()) if use_wsl else str(dest)
        if dest not in seen_dirs:
            if not (dest / ".git").exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                _run_git(cfg, git_bin, ["clone", "--depth", "1", spec.url, dest_arg])
            proc = _run_git(cfg, git_bin, ["-C", dest_arg, "rev-parse", "HEAD"])
            seen_dirs[dest] = (spec.url, proc.stdout.strip())
        else:
            seen_url, _ = seen_dirs[dest]
            if seen_url != spec.url:
                raise ValueError(
                    f"Repo {spec.id!r} url {spec.url!r} conflicts with shared clone_subdir {dest} url {seen_url!r}"
                )

        _, commit_sha = seen_dirs[dest]
        lock_data["repos"][spec.id] = {
            "url": spec.url,
            "commit_sha": commit_sha,
            "dir": spec.repo_dir_name,
            "variant": spec.variant,
            "group": spec.group,
            "batch": spec.batch,
            "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }

    write_json(lock_path, lock_data)
    return lock_data
