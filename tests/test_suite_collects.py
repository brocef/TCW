"""The whole suite can be collected by the bare `pytest` program, which is
what CI runs (TCW-21). `python -m pytest` also puts the current folder on the
import path, so a test module that only imports with it passes on a
developer's machine and fails in CI."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def test_the_suite_is_collected_as_ci_runs_it():
    name = "pytest.exe" if os.name == "nt" else "pytest"
    program = Path(sys.executable).parent / name
    if not program.is_file():
        pytest.skip(f"no pytest program next to {sys.executable}")
    env = {k: v for k, v in os.environ.items()
           if k != "PYTHONPATH" and not k.startswith("PYTEST_")}
    # Collecting imports every test module and runs no test, this one included.
    ran = subprocess.run([str(program), "--collect-only", "-q", "-p", "no:cacheprovider"],
                         cwd=ROOT, env=env, capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    assert ran.returncode == 0, (ran.stdout + ran.stderr)[-3000:]
