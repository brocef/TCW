# Bootstrap capabilities from an existing codebase

Seed `docs/capabilities/` for a project adopting TCW. Same four-beat shape as the
taxonomy bootstrap; **do not invoke `superpowers:brainstorming`**.

## 0. Taxonomy first

Capabilities reference terms (their **Subject**). If `docs/taxonomy/` is empty, seed it
first with `taxonomy.md`.

## 1. Ensure the tree exists

`tcw project new capabilities` in the project's folder if `tcw capabilities path` fails.

## 2. Deep-dive (draft)

Survey the codebase for **user stories — what a user can do**: routes, CLI commands,
request handlers, user-facing features and flows. Group candidates by namespace
(one per major surface/component). For each, draft a `## <Capability name>` with a
one-line "As a user, I …" body and a status: `Supported` for what already ships,
`Missing` / `Partial` otherwise.

## 3. Refine + write

Present the draft; run the lightweight add / cut / rename / regroup loop with the
user. Before writing, read the project's instructions for wording a capability
with `tcw capabilities procedure create` and follow them, within the rules of
the `capabilities-create` skill. Then write each agreed capability:
`tcw capabilities add <namespace/path> "<Name>" --status <Status>` (pipe the body;
the read is bounded, so a stalled producer is refused rather than stored half-written,
and nothing piped simply means no body; a `Partial` status needs its gap given
in the same command with `--field Gaps=<text>`, and `Blocked` needs
`--field "Blocked by=<capability>"`, or `add` refuses it),
and set status/fields with `tcw capabilities set` where needed. Each capability is
a folder at its path, holding `tcw-capability.yaml` (its name and status) and
`description.md` (its body), or, when the project sets
`record-layout: front-matter`, `description.md` alone with the name and status
as front matter at its top; later capabilities in the same namespace are folders
beside it (`<namespace>/<slug>`). `add` prints the new capability's full
identifier, `<project>.capabilities/<path>`. Finish with `tcw validate`.
