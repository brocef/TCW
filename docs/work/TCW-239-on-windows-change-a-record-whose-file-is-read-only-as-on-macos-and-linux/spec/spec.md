# Spec — On Windows, change a record whose file is read-only, as on macOS and Linux

## Capability changes

None: the records say what a change does, and it now does so on Windows too.

## Reproduction

On Windows 11 (the probe of TCW-236): `os.replace` onto a file with the read-only attribute fails with `PermissionError`, WinError 5. So `tcw taxonomy set` fails on a term whose `description.md` is read-only. Not run again at spec time: this machine is a Mac. The continuous checks have no Windows either.

## Problem

Every record is written by `_atomic_write_all` (`tcw/store/fs.py`), which moves a temporary file over the old one. On macOS and Linux that needs write access to the folder only. On Windows the read-only attribute of the old file stops it. The temporary file is given the old file's mode before the move, so it is read-only too, and the clean-up after a failure (`tmp.unlink`) is refused as well: the temporary file is left beside the record.

## Goals

- A record whose file is read-only is changed on Windows, and stays read-only, as on the other systems.
- No temporary file is left when a write fails.

## Non-goals

- The three places in `tcw/work/jira/backend.py` that write a document in place. Those fail on a read-only file on every system.
- A file that another program holds open.

## Design

1. `replace_file(source, target)` in `tcw/removal.py` moves as `os.replace` does. When that is refused on Windows, and the target is read-only and no link, the attribute is cleared and the move made again; if that fails too, the attribute is put back and the error raised. These are the rules of `retry_read_only`, which is used for it.
2. `_atomic_write_all` moves with `replace_file` and cleans up with `remove_file`. The temporary file already has the old file's mode, so the new file is read-only where the old one was.

## Abstraction litmus test

No operation is added or changed. This is how the filesystem store keeps the operation "change a record" on one system.

## Use cases

- **S-12:** the known gap that TCW-236 wrote down there is closed, and the line removed.

## Acceptance criteria

1. With the system taken as Windows and a move that is refused while the target is read-only: the record is changed, read-only afterwards, and no temporary file is left.
2. The same refusal when the target is writable: the error is raised, the target is unchanged, and no temporary file is left.
3. A second refusal after the attribute was cleared: the attribute is back, and the error raised.
4. A link is never made writable.
5. On Windows itself, marked as the tests of TCW-236 are: 1 without any stand-in.
6. On macOS and Linux nothing changes.

## Risks

- For a moment the target is writable. Only between two calls.
