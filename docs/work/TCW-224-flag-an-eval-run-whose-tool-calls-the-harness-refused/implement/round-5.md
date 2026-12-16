# Implement round 5

Review round 4 accepted the change with three low findings. Two were wrong
wording in a changelog entry that would otherwise ship, and one was missing
tests. They are answered here, before qa. No product code changed. The work
was done by hand on Windows 11, on `fix/TCW-224-windows`.

## Review round 4's findings

1. **Handling of output that is not UTF-8 is untested.** There are three new
   tests in `tests/test_child_output_encoding.py`, each on real git:
   - **`test_migrate_refuses_a_path_git_holds_that_is_not_utf8`:** an index
     entry `caf\xe9.md`, made with `update-index --index-info`; `_ask_git`
     on `ls-files -z` raises `_GitFailed` naming "not UTF-8".
   - **`test_migrate_names_git_s_reason_even_when_it_is_not_utf8`:** a git
     alias writes `caf\351 went wrong` to stderr and exits 3; the
     `_GitFailed` message holds `caf\ufffd went wrong`.
   - **`test_a_users_ssh_command_that_is_not_utf8_is_still_theirs`:** a
     global config whose `core.sshCommand` holds byte `\xe9`;
     `_no_prompt_env()` does not set `GIT_SSH_COMMAND`.

   Each of the reviewer's three surviving mutants now turns exactly its own
   test red:
   - stdout decoded with `replace`;
   - stderr decoded strictly;
   - `errors="replace"` removed from the `core.sshCommand` call.

   The two clone calls' `errors="replace"` stays untested. Their output is
   only ever shown.
2. **The changelog's hook bullet.** It says the dropped output came with a
   decoding traceback from `subprocess`'s reader thread, no longer
   "silently".
3. **The changelog's git bullet, rewritten:**
   - "both" replaces the unclear "they";
   - it names a clone's and checkout's messages and `core.sshCommand`,
     where the earlier text said "fetch";
   - it says why `core.sshCommand` must not fail to decode;
   - the 120-character line is gone.
4. **Info.** The release note says PowerShell 5.1 garbles only output it
   captures (in a pipe, a redirect or a variable).

## Checks

- **The touched test files:** `tests/test_child_output_encoding.py`,
  `tests/test_output_encoding.py` and `tests/test_static_guards.py` all
  pass.
- **The full suite:** not run again, since this round changes tests and
  Markdown only. Round 4's run was
  `669 failed, 9215 passed, 167 skipped`, with no failure that `main` lacks
  outside the two files `main` cannot load.
- `tcw validate` and Prettier are clean.
