## Fixed

- `tcw migrate` predicts the order of a related project's parents from the projects that its own run will see (`_keep_every_order` in `tcw/migrate/config.py`). It also looked at projects that the related one cannot see, and could report a load-order conflict (D8) that is gone once all are migrated (TCW-210).
