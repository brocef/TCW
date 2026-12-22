## Improvements

- When a child project overrides a record and the parent's record is later moved or removed, `show` used to print a name made from the folder, as though the record had one. It now says `name: (none declared)` and warns that the record overrides nothing, as `tcw validate` does.
