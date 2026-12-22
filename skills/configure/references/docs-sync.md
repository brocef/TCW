# Declare which documents track which changes

Read this when a project declares no documentation entries and the user wants to add some, or when you need to create tracked files that don't exist yet.

## Two forms — prefer config in a TCW project

**Recommended, in a TCW project:** declare the entries in `.tcw/tcw-config.yaml` under `work.documentation`. `tcw validate` checks their shape, `tcw work docs` prints them, and `tcw work stage prompt plan` / `tcw work stage prompt implement` include them inline — so the check does not depend on an agent remembering to open a file and parse prose.

```yaml
# .tcw/tcw-config.yaml
work:
    documentation:
        - path: README.md
          trigger: Public-API
          description: >-
              Public-facing overview and CLI usage. Update when the public
              surface or user-facing behavior changes.
        - path: docs/changelogs/upcoming/<folder>.md
          trigger: Any-Code-Change
          description: >-
              Developer changelog; technical, grouped by category. One file
              per work item, named after the item's folder name, never the
              full identifier, whose `/` would make a path.
```

### `work.documentation`

Shared: personal configuration cannot set it.

A list of entries. Three required keys per entry, all non-empty strings. `path` is relative to the project and stays inside it: an absolute path, or one that leaves the project, is reported. It need not exist yet — an entry naming a file the project intends to create is correct, and a placeholder like `skills/<component>/SKILL.md` is legal. `trigger` may be any project-defined name; only whitespace in it is rejected.

The same `path` may appear in **several entries with different triggers** — an entry is identified by the `(path, trigger)` pair, not by the file alone. That is how a file large enough for its sections to answer to different changes is declared: one `README.md` entry under `Public-CLI-API`, another under `Validation-Rules`. Only two entries agreeing on _both_ path and trigger are rejected as duplicates.

### The fallback: a section in `CLAUDE.md`

**Fallback, and the only option outside a TCW project:** a `## Documentation Sync` section in the project's `CLAUDE.md`. Nothing validates it, and the entries are found by matching the heading — rename it and the gate silently stops working.

### Setting the entries up with the user

Ask the user: "Would you like to set up documentation entries?" and which form they want.

If they agree, help them fill it out by asking:

1. **Which files** should be kept in sync with code changes? (e.g., README.md, CHANGELOG.md, guides)
2. **What trigger** applies to each file? Offer the base triggers from the "Trigger Reference" table of the documentation-sync procedure, which `tcw work procedure documentation-sync` prints (`Public-API`, `Public-{Name}-API`, `Any-Code-Change`, `Only-Breaking`), and note that a project may define its own named trigger where none of those fit.
3. **What description** should guide how updates are written for each file?

Then write the entries in the chosen form. For the config form, add the `work.documentation` block and run `tcw validate` to confirm it parses. For the Markdown form, add the section to their CLAUDE.md in the format shown under "The Documentation Sync Section" in the `documentation-sync` skill's `SKILL.md`, and **always include the opening directive line** that tells the agent to invoke the `documentation-sync` skill — without it, future sessions may see the file list but skip the trigger-evaluation logic. (The config form needs no such directive: `tcw work stage` puts the entries in front of the agent itself.)

## Create Tracked Files (and Folders) That Don't Yet Exist

After adding the section, create any tracked files — **and their parent directories** — that don't already exist so the agent has somewhere to write on the first trigger fire. Use the conventional initial content for each:

- **`docs/release-notes/upcoming/` and `docs/changelogs/upcoming/` folders**, each holding a `README.md` — create them if they don't exist. The `README.md` says who the document is for and how to add an entry: one file per change named after the work item's folder name, never the full identifier, whose `/` would make a path (`<folder>.md`), `##` headings, no `#` title, never edit another change's file (the `documentation-sync` skill's `release-notes-and-changelogs.md` has the full convention). Entry files are added later, one per change; the version cut combines them into `v{version}.md`. Apply this only when the project's entries list the per-version structure (some projects use only GitHub Releases or a single root `CHANGELOG.md` — don't impose this layout if it isn't listed).
- **Other listed files** (e.g., guides, CLI docs) — only create stubs if the user explicitly asks; otherwise leave them for the user to author.

## Deferred follow-up work → track it as work items, not a doc

Some documentation-sync setups elsewhere include a standing `docs/FOLLOWUPS.md` log for code-related work deferred out of a task. **In a TCW project, don't add that file** — deferred follow-up work is tracked as first-class work items instead. When a task leaves code-related TODOs (post-migration cleanups, hardening skipped for scope, test-coverage gaps, deferred refactors), file them with the `work-create` skill, so work that is already tracked gets the new information instead of a duplicate.

This keeps deferred work in the same board the rest of the project's work lives in, subject to the same lifecycle, rather than in a parallel markdown log. (Things that depend on a person doing something out-of-band — smoke tests, manual QA, stakeholder sign-off — don't belong in either place; they go in a PR description or a message to the relevant person.)

## Common Mistakes

| Mistake                                             | Fix                                                                          |
| --------------------------------------------------- | ---------------------------------------------------------------------------- |
| Not creating the changelog file if it doesn't exist | If the file is listed in Documentation Sync, create it if missing            |
| Omitting the opening directive line                 | The skill must be reloaded each session; the directive is what triggers that |
| Adding a `docs/FOLLOWUPS.md` log in a TCW project   | Track deferred code work as work items instead                               |
