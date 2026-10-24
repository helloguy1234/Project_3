from pathlib import Path
import sys


def add_local_packages():
    root = Path(__file__).resolve().parents[2]
    if (root / '.local/python').is_dir():
        sys.path.insert(0, str(root / '.local/python'))
