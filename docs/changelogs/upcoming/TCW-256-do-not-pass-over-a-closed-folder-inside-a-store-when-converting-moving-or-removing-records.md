## Fixed

- `tcw validate` reports a folder inside a store that the user may not read as an error; it warned that the folder "holds no TCW object" (TCW-256). `Walk.closed` lists such folders.
- `tcw project convert-records`, and `rename`, `move` and `rm` of a term, capability or work item, refuse beside such a folder, before anything is changed. A conversion left its records in the old layout and recorded the new one, and `rm` stopped half way.
- `tcw validate` says once why a closed taxonomy cannot be read also when `taxonomy.path` holds `..` or a symbolic link.
