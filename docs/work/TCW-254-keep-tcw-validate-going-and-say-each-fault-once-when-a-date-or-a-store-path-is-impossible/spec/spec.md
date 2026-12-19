# Spec — Keep tcw validate going, and say each fault once, when a date or a store path is impossible

## Capability changes

Changed: `tcw.capabilities/cli/validate-a-project`, which will say that a value YAML cannot read, such as an impossible date, is reported with its file and stops no other finding.

## Reproduction

Each was run on 2026-12-18 with the `tcw` of `main` at `cd9f2478d`, in a project of its own.

1. Add `Gaps: 2026-13-45` to a capability's state file. `tcw validate` and `tcw capabilities list` print only `month must be in 1..12, not 13` and exit 1. No file is named.
2. Add `x: 2026-13-45` to `.tcw/tcw-config.yaml`. `tcw validate` prints the same line.
3. Add `due: 2026-13-45` to one work item's `tcw-work-item.yaml`. `tcw validate` and `tcw work list` print the same line, so one item's file takes the whole board away.
4. Set `taxonomy.path: ~nosuchuser/x`. `tcw validate` ends with a traceback, `RuntimeError: Could not determine home directory.`
5. Set `taxonomy.path: plain.txt`, a file. `tcw validate` reports it twice, under `taxonomy.path:` and under `taxonomy:`.
6. Set `taxonomy.path: tcw://nowhere.path/x`. `tcw validate` reports the unknown project under `taxonomy.path:` and again under `capabilities:`.

## Problem

- PyYAML builds a date while it loads a file and lets Python's plain `ValueError` through. The readers expect a `yaml.YAMLError`: `tcw/store/yaml_source.py` `load` passes the error on as it is, and so does each place that calls `yaml.safe_load` on a file's text. A number can do the same, such as `!!int x`.
- `passed_over_stores` (`tcw/store/fs.py:1151`) and `store_location` (`:4175`) call `Path.expanduser()`, which raises `RuntimeError` for a `~name` that names no user. `checkout_root` (`tcw/store/checkouts.py:107`) already guards against it.
- `_component_findings` in `tcw/validate.py` asks `_configured_path_problem` and then opens the store, which fails with the same words. The work checks already drop that repeat. `_config_message` is not used there either, so the line names the configuration file twice.
- The capabilities check opens the taxonomy, so a taxonomy that cannot be located fails again under the name of the capabilities.
- `init` (`tcw/store/fs.py:645`) catches every `ValueError` of `resolve_store` as "not fetched", though since TCW-208 that function says when the repository is here without the folder.

## Goals

- An impossible value in any YAML file is an error that names the file and the line, and is treated as any other YAML that cannot be read.
- `tcw validate` reports each of the faults above once and goes on.
- `tcw project new` does not advise a command that refuses.

## Non-goals

- Which broken files stop the other checks of a folder (TCW-130). A file with an impossible date stops what a file with a syntax error stops, no more.
- `tcw work list` beside a broken item does what it does today for one that is not valid YAML.
- Files that `tcw migrate` reads from a 3.x project. It reads them once, with a person present, and its own messages are separate work. Where it uses `yaml_source.load`, it gets the better error.

## Design

- **D1. One way to read YAML.** `yaml_source.load` turns a plain `ValueError` raised while a value is built into a `yaml.constructor.ConstructorError` holding the reason and the value's place, which prints the file and line as a syntax error does. A new `yaml_source.safe_load(text, path=None)` does the same for every other place outside `tcw/migrate` that calls `yaml.safe_load`, on a file's text or on one value typed on the command line (`_scalar` in `tcw/config_cli.py`, `_reads_as_text` in `tcw/rewrite.py`). A `ConstructorError` is a `MarkedYAMLError`, so `tcw validate` treats it as a syntax error.
- **D2. A path with an unknown user.** `store_location` raises `StoreDeclarationError`, as `checkout_root` does. `passed_over_stores` passes over such a path. `config_findings` already reports any `~` path.
- **D3. Said once.** In the component checks, the finding from opening a store is dropped when an error already says the same thing about that store's path, as the work checks do, and the configuration file is named once.
- **D4. The capabilities check without its taxonomy.** When the taxonomy cannot be opened, for any reason that is an error, the capabilities are checked except for their `Subject` and `Feature`, and what that check says of the taxonomy becomes a note: Subject and Feature not checked, because the taxonomy cannot be opened. Dropping it without a word would make them look checked. Only a run over the whole project does this: a check of one object, such as after a save in the web app, reports no location, so there the capability's own finding stays. (Corrected in review: the first version dropped it there too, and missed the reason when a capability names a Subject.)
- **D5. `tcw project new`.** A `StoreDeclarationError` from `resolve_store` is passed on in its own words. Only `StoreNotProvisioned` gets the advice to provision.

## Abstraction litmus test

No new operation. All of it is how the file store reads its files and how `tcw validate` words what it finds.

## Use cases

- **S-8 (partial failure):** one broken file no longer hides the state of the rest.
- **UC-4 and UC-6:** a store kept in another project or repository. What is unresolved and what is an error does not change (TCW-208).
- **S-12 (operating system):** Windows also raises `RuntimeError` for an unknown `~name`, so D2 holds there. No `~` path is accepted on any system.
- The other cases read the same files in the same way.

## Acceptance criteria

1. With an impossible date in a capability's state file, in `tcw-config.yaml`, or in an item's `tcw-work-item.yaml` or `capabilities.yaml`, `tcw validate` exits 1 and an error names that file.
2. With an impossible date in an item's `capabilities.yaml`, `tcw validate` also prints a finding about another item's file.
3. With an impossible date in one item's `tcw-work-item.yaml`, `tcw work list` does exactly what it does when that file holds `a: [`.
4. The error of a date names the line it is on.
5. With `taxonomy.path: ~nosuchuser/x`, `tcw validate` prints one error about `taxonomy.path`, also when a capability names a Subject, no traceback, and its other findings about the taxonomy and the capabilities. (Any error in the configuration leaves out the work checks, as before.)
6. With `taxonomy.path` or `capabilities.path` naming a file, `tcw validate` prints one error about it, also when a capability names a Subject, which names the configuration file once.
7. With `taxonomy.path` naming an unknown project, `tcw validate` prints one error; when a capability names a Subject or Feature, also a note that those were not checked and why. A check of that one capability still reports it.
8. With a declared repository that is here without the folder, `tcw project new taxonomy` says what `tcw project provision` would say, and does not advise it.
9. No code outside `tcw/migrate` and `tcw/store/yaml_source.py` calls `yaml.safe_load`. A test holds this.

## Risks

- A caller that catches `ValueError` and not `YAMLError` would now miss the error. Such a caller already misses a syntax error in the same file, so a date becomes what a syntax error is there, which is the aim.
- D4 takes away an error. The exit code stays 1, since the taxonomy's own error is still there.
