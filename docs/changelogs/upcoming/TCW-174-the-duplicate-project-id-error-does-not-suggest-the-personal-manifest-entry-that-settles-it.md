## Fixed

- "duplicate project id" says which personal manifest settles it when the two folders are copies of one project, and where the entry should place it (TCW-174, `_duplicate` in `tcw/store/project.py`). When a `TCW_PROJECT_<ID>` gave the second folder, it says to unset or change that variable, which is read before any manifest.
