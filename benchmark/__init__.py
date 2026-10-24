"""Local benchmark suites and reproducible harness."""
"""Experimental instrument, independent of research documents."""
from pathlib import Path
import sys

# The project artifact also works with only project/src on PYTHONPATH.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'project/src'))
