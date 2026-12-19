## Fixed

- `tcw migrate` keeps a project that `taxonomy.extends` or `capabilities.extends` names as a parent when it cannot read a project far above, reached only through the upstream of an upstream. It left the parent out and did not say so (TCW-259, `_classify` in `tcw/migrate/config.py`).
