As a user, I put `<!-- tcw: known-missing -->` directly after a `tcw://` link
that can never resolve, so that `tcw validate` passes and a new dangling link
is seen. The comment marks that one link, in any Markdown file of the stores,
and is not shown where the text is displayed. A link by name, `[text][name]`,
cannot be marked.

The mark covers an object that does not exist in a store that was read. A
malformed address, a project nothing declares and a store that cannot be read
stay errors, and a project that is not on this machine stays `unresolved`.

`tcw validate` says how many links are known to be missing. It warns, with the
line, when a marked link resolves after all, when a mark follows no link that
is checked, and when a comment starts with `tcw:` and is not this mark.

To let every dangling link pass in one run instead, see
[Validate a TCW project](tcw://tcw.capabilities/cli/validate-a-project).
