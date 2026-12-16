"""`remove_tree`: `shutil.rmtree` for a folder holding a git repository. git
marks the files under `.git/objects` read-only, and on Windows a read-only
file cannot be removed, so each one refused is made writable and removed
again, as TCW's own `_remove_clone` does (TCW-230)."""

from __future__ import annotations

import os
import shutil
import stat
import sys


def _again(remove, name, error):
    if not isinstance(error, PermissionError):
        raise error
    os.chmod(name, stat.S_IWRITE)
    remove(name)


def remove_tree(path) -> None:
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_again)
    else:
        shutil.rmtree(path, onerror=lambda remove, name, info: _again(remove, name, info[1]))
