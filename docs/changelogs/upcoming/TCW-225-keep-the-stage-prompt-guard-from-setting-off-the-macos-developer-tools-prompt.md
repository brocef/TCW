## Fixed

- `scripts/stage_prompt_guard.sh`: a candidate Python in the same folder as
  `xcode-select` (on macOS, the `/usr/bin/python3` tool shim, which runs the
  `python3` of the active developer directory and can request a Command Line
  Tools install where there is none) is now probed only when the folder
  `xcode-select -p` prints holds an executable `usr/bin/python3` or
  `Contents/Developer/usr/bin/python3`; otherwise it is skipped like a Python
  that does not run. The folder is checked because `xcode-select -p` prints a
  `DEVELOPER_DIR` that does not exist and still exits 0. Applies to every
  candidate, including the interpreter on the installed `tcw`'s first line.
  Where there is no `xcode-select` (Linux, Windows) the check is one shell
  built-in; an input without `stage prompt` still exits before it.
  Raised by TCW-209's review (finding 8); not observed on an affected Mac.
