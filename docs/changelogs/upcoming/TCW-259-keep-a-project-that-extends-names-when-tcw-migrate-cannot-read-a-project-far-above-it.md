## Fixed

- `tcw migrate` keeps a project that `taxonomy.extends` or `capabilities.extends` names as a parent when a project above was not read, because it is reached only through a parent or an upstream of an `upstream` entry. It left the parent out and did not say so, whichever project was migrated first (TCW-259, `_classify` in `tcw/migrate/config.py`).
