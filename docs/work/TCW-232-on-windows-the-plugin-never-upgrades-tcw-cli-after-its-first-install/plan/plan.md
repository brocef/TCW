# Plan — read the interpreter from a Windows launcher

1. **Edit `tcw_interpreter`** in `scripts/session_bootstrap.sh`, as the
   Design says.
2. **Test** `test_on_windows_the_launcher_names_the_interpreter_to_ask` in
   `tests/test_session_bootstrap.py`. It is parametrized over editable or
   plain, and a folder with or without a space, and runs on Windows only.
   - Mutation-check it: without the branch, the plain cases install
     nothing.
3. **Hand check** with this machine's real `tcw.exe`: `tcw_interpreter`
   prints `/c/Users/…/tcw-cli/Scripts/python.exe`.
4. **Documentation:**
   - the changelog and release-note entries;
   - S-12's new requirement;
   - the setup skill's install reference, if it says how the plugin
     decides.
