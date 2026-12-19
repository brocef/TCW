## Fixed

- On Windows `_atomic_write_all` (`tcw/store/fs.py`) replaces a file that has the read-only attribute, through `replace_file` in `tcw/removal.py`, and the new file has the attribute too. A write that fails removes its temporary file when that one is read-only (TCW-239).
