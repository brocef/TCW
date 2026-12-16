# Plan — fix the Windows bugs the suite exposed

1. **Apply the product hunks** of the triage patches for Goals 1–8.
   - Goals 1, 2, 3, 4 and 5 are from the stores patch.
   - Goals 6 and 7 are from the work and serve patch.
   - Goal 8 is from the scripts patch.
   - The serve probe's timeout of 10 is a test change and goes to TCW-231.
2. **One test per goal** that goes red without its fix, on the system where
   the bug shows:
   - AC2: a new parametrized test in `tests/test_store_addresses.py` for
     `/x`, `\x` and `C:/x`, which runs on every system;
   - AC5: off Windows, the advice's text is compared with `shlex.join`'s;
   - AC6: `_reader_gone` is tested with a closed pipe on Windows.
   - The rest are pinned by the failing tests the triage names, which turn
     green.
3. **Mutation-check each**: revert the fix, see the test go red, and
   restore it.
4. **Full suite on Windows**: no test fails that passed before.
5. **Documentation:**
   - the changelog and release-note entries;
   - S-12: two requirements and two known gaps.
