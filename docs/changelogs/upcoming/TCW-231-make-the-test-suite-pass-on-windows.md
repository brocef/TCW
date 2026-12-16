## Changed

- The test suite passes on Windows. New helpers: `tests/_gitbash.py` (Git's
  `bash` and `sh`, MSYS paths, a file's mode as git records it),
  `tests/shell_support.py` (bindings quoted for `sh`, and commands for the
  system's own shell), and `tests/removal.py` (`remove_tree`, which clears
  read-only files). On Windows the stand-in `git` of
  `tests/provision_support.py` is setuptools' `cli-64.exe` launcher as
  `git.exe`, beside a Python port of the script.
