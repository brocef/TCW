## Fixed

- `tcw validate` reports a folder inside a store that the user may not read as an error, an item's stage folders and an object's `resources/` included, and says nothing else about what it holds; it warned that the folder "holds no TCW object" (TCW-256). `Walk.closed` lists those where an object may be, and `unread_folders` these and the others.
- `rename` and `move` of a term, capability or work item refuse while such a folder is in any of the three stores, or one of the stores is closed whole (`closed_stores`), before anything is changed. They left the references in it as they were without a word.
- `tcw project convert-records` refuses beside a folder where a record may be. It left the records there in the old layout and recorded the new one.
- `tcw taxonomy rm`, `tcw capabilities rm` and `tcw capabilities reset` refuse while a folder they would delete cannot be read; they stopped half way. `tcw taxonomy rm` also refuses when a capability that might name the term cannot be read.
- `tcw validate` says once why a closed taxonomy cannot be read also when `taxonomy.path` holds `..` or a symbolic link.
- On Python 3.11 and 3.12, showing a term or capability whose `resources/` can be listed and not entered no longer stops with "Permission denied" (`_resource_files`).
- `tcw validate` reports a store in a checkout of its declared `repository` whose folder the user may not read. It reported nothing.
- `tcw work tickets adopt` refuses while a folder that may hold one for the ticket cannot be read. It could make a second folder for the key.
