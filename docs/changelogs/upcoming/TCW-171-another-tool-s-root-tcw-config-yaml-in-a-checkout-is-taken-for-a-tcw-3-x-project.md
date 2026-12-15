## Fixed

- A root `tcw-config.yaml` counts as a TCW 3.x project only when it is a 3.x
  configuration: valid UTF-8 YAML whose top level is a mapping with a
  non-empty string `id`. The test is `read_legacy_config` /
  `legacy_config` / `is_legacy_mapping` in `tcw/project_files.py`, and every
  place that asked "is this folder a 3.x project" by the file's existence now
  calls it: `FsProjectRegistry._probe_text` (a root file that is not a 3.x
  configuration, or cannot be read, is now `none`, not `legacy` or
  `unreadable`), `_declares_a_project` (so a relative path leaving a linked
  worktree that lands in another repository's checkout holding another tool's
  file is read beside the main checkout), `_read_config`, the
  `TCW_PROJECT_<ID>` check, `tcw validate`'s leftover-file warning, and
  provisioning's clone check. Before, another tool's file was reported as a
  3.x project, or, holding a list, as `whose .tcw/tcw-config.yaml cannot be
  read`, naming a file that did not exist.
- `find_marker` (the working folder's walk) takes three answers for a root
  file: a 3.x configuration is `V3` and refused as before; one that cannot be
  read or parsed is the new kind `UNREADABLE`, refused by
  `refuse_legacy_project` with `unreadable_message`, naming the file; one
  that parses but is not a 3.x configuration is passed over. `tcw migrate`
  passes `any_root_file=True` to keep 3.x's own test, so run in a folder whose
  root file has no `id` it still reports blocker B15.
- `_Probe` gains `file`, the file an `unreadable` probe failed on, and
  `_entry_answer`'s "cannot be read" message names it instead of the constant
  `.tcw/tcw-config.yaml`.
