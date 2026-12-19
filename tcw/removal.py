"""Deleting a file or folder, or moving a file over another, the same way on
every system (TCW-236, TCW-239).

On macOS and Linux, both need write access to the folder that holds the
entry, not to the entry, so a read-only file is deleted or replaced like any
other. On Windows its read-only attribute stops both (`PermissionError`).
Here, on Windows only, an entry refused while it is read-only is made
writable and the step made again. One refused for any other reason, such as a file
another program holds open, is left as it was found, attribute included,
and the error is raised.
"""

from __future__ import annotations

import os
import shutil
import stat
import sys
from pathlib import Path
from typing import Callable


def retry_read_only(remove: Callable, name, error: BaseException) -> None:
    """Delete `name` with `remove` again after `error` refused it, when the
    read-only attribute is what refused it; otherwise raise `error`. A link is
    never made writable: `chmod` follows it on Windows, and would change its
    target. If the second delete fails too, the mode is put back and that
    failure is raised.

    On Windows the attribute belongs to the file, not to one of its names,
    so for a file with another hard link, the name left behind stays
    writable: the attribute is not put back, since the name deleted was the
    only one known here. (Windows 10 1809 and later can delete a read-only
    name without clearing the attribute, through `FileDispositionInfoEx`;
    that is not used here.) A clone made from a local path (`_remove_clone`) is
    one such case, since git hard-links its objects; skipping the retry for
    such a file would leave that clone undeletable (TCW-236 review round 2,
    finding 2)."""
    if remove not in (os.unlink, os.remove, os.rmdir):
        raise error
    _again_writable(lambda: remove(name), name, error)


def _again_writable(step: Callable[[], object], name, error: BaseException) -> None:
    """Make `step` again after `error` refused it, with `name` made writable,
    when the read-only attribute is what refused it: the rules of
    `retry_read_only`, for any step."""
    if sys.platform != "win32" or not isinstance(error, PermissionError):
        raise error
    try:
        mode = os.lstat(name).st_mode
    except OSError:
        raise error from None
    if stat.S_ISLNK(mode) or mode & stat.S_IWRITE:
        raise error
    os.chmod(name, stat.S_IWRITE)
    try:
        step()
    except BaseException:               # a Ctrl-C too leaves the file as it was
        try:
            os.chmod(name, stat.S_IMODE(mode))
        except OSError:
            pass
        raise


def remove_file(path: Path | str) -> None:
    """Delete one file or link, as `os.remove` does."""
    try:
        os.remove(path)
    except PermissionError as error:
        retry_read_only(os.remove, path, error)


def replace_file(source: Path | str, target: Path | str) -> None:
    """Move `source` over `target`, as `Path.replace` does. A target with the
    read-only attribute is replaced on Windows too; whether the file then at
    `target` has the attribute is `source`'s to say."""
    try:
        Path(source).replace(target)
    except PermissionError as error:
        _again_writable(lambda: Path(source).replace(target), target, error)


def remove_empty_folder(path: Path | str) -> None:
    """Delete one empty folder, as `os.rmdir` does."""
    try:
        os.rmdir(path)
    except PermissionError as error:
        retry_read_only(os.rmdir, path, error)


def remove_tree(path: Path | str,
                on_error: Callable[[BaseException], None] | None = None) -> None:
    """Delete a folder and everything in it, as `shutil.rmtree` does. Each
    entry it still cannot delete goes to `on_error`, and the rest are deleted;
    with no `on_error`, the first such error is raised. Only an `OSError` goes
    to `on_error`: anything else, such as a Ctrl-C, stops the removal."""
    def again(remove, name, error):
        try:
            retry_read_only(remove, name, error)
        except OSError as failed:
            if on_error is None:
                raise
            on_error(failed)
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=again)
    else:
        shutil.rmtree(path, onerror=lambda remove, name, info: again(remove, name, info[1]))
