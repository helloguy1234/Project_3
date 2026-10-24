from pathlib import Path


def workspace_root(start=None):
    path = Path(start or __file__).resolve()
    if path.is_file():
        path = path.parent
    for parent in (path, *path.parents):
        if (parent / 'AGENTS.md').is_file() and (parent / 'benchmark').is_dir():
            return parent
    raise ValueError('Cannot find workspace root (AGENTS.md + benchmark/)')


ROOT = workspace_root()
