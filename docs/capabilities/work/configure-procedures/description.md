As a user, I replace or extend the text of one of TCW's procedures in `.tcw/tcw-config.yaml` under `work.procedures`, keyed by procedure id, so a TCW skill follows my team's practice — my advisors, my review, how my changes are saved and shared — rather than one TCW chose for everyone. The ids are `unattended-work`, `triage-issues`, `documentation-sync`, `create-work`, `audit-backlog`, `search` and `pause-work`.

`work.procedures` sits beside `work.stages`, not inside it, and each id holds a plain list of bindings in the same grammar a stage's `prompt:` uses: `blob:`, `file:`, `generate:`, `inherit: true` and `skill:`, each optionally carrying `when: {tags, not-tags}` (the TCW 3.x spelling with an underscore is refused with a message saying to write `not-tags`; `tcw migrate` converts it). Every binding that applies is used, in the order I wrote them.

```yaml
work:
    procedures:
        unattended-work:
            - file: .tcw/prompts/procedures/unattended-work.md
        documentation-sync:
            - inherit: true
            - blob: "Also update docs/guide/ when a CLI flag changes."
```

A `generate:` script runs under the same `work.hooks.timeout` and `work.hooks.output-cap` as any other, and sees `TCW_HOOK_ROLE=procedure` and `TCW_HOOK_ID=<procedure id>` so one script can serve a stage and a procedure. `TCW_HOOK_AXIS` (and `axis` in the script's JSON payload) is `work` here, and `capabilities` or `taxonomy` when the same script serves `capabilities.procedures` or `taxonomy.procedures` (see [Give agents my project's own rules for writing a capability record](tcw://tcw.capabilities/capabilities/configure-writing-instructions)).

`tcw validate` rejects an unknown procedure id (naming the known ones), a value that is not a list, a bare string, a blank or duplicated reference, `command:` (naming `generate:` instead), a malformed `when:`, and a `file:` that resolves outside my project, and while one of those is present every command that reads the configuration, `tcw work list` included, stops with exit 1 naming the key. A `file:` naming a file that does not exist passes `tcw validate` and makes the procedure itself fail with exit 1, naming the file. An empty list makes the procedure print nothing, as `[{blob: ""}]` does.

I can replace a procedure's text, not add procedures of my own.
