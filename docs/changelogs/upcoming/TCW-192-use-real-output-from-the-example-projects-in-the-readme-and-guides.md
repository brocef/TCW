## Changed

- `README.md` and `docs/guide/{cli,configuration,multi-repo,taxonomy-and-capabilities,work}.md`:
  32 command samples (3, 7, 2, 6, 10 and 4) replaced by runs captured in a
  fresh copy of an example setup under `examples/`, as `console` blocks
  (`$ ` lines are commands, the rest standard output and standard error
  together), each marked `<!-- tcw-example: <folder> -->` naming the project
  folder under `examples/`. Absolute paths in the output are written
  `<clone>`. The sentences introducing each sample name and link the example.
  The Jira, hand-written-file, other-version, network, syntax-only and
  template samples are unchanged.
- `examples/README.md`: a section "Samples in the guides" stating how the
  marked samples were captured.

## Internal

- `tests/test_documented_cli_surface.py`: `_invocations` reads a fenced
  block that holds `$ ` lines as a terminal session: only its `$ ` lines are
  commands (with a leading `printf '...' |` dropped), and its output lines are
  no longer read as commands.
- `tests/test_doc_samples.py` (new): every `tcw-example` marker in the README
  and the guides names a project under `examples/`, is followed by a
  `console` fence, holds a `$ ` line that runs `tcw`, and holds no absolute
  folder of the machine it was captured on.
- `tests/doc_vocabulary.py`: the removed command names `capabilities check`,
  `taxonomy check` and the rest of their pattern match whole words only, so a
  real warning naming the path `checkout/pay` is not read as the old command.
