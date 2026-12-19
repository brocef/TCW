## Fixed

- An edit of a state file keeps a `tcw-version` line whose key is in quotes as it is written, as it keeps any other (TCW-153, `version_line_in` in `tcw/object_folders.py`).
- An edit of a state file whose version is not on a line of its own (its value on the next line, or JSON) leaves a file that can be read; with an unquoted key it did not.
