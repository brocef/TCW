## Added

- `tcw validate` warns about unknown keys of the shared configuration file, at the top level and directly under `taxonomy` and `capabilities` (TCW-146, `unknown_keys` in `tcw/config_keys.py`). Keys with an error of their own are left out.
