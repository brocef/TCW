## Changed

- `tcw taxonomy show` and `tcw capabilities show` of a record that overrides nothing and lacks a part of a complete one warn on standard error, in the words of `tcw validate`. The text prints `name: (none declared)` where no declaration gives a name, and `name: (not known: inherited content could not be read)` in a partial record. `--json` gains `missing`, a list, only for such a record; `name` is unchanged (TCW-133). `Combined.missing`, `Term.missing` and `Term.unnamed`, and the same on `Capability`, carry it, and the web app is not sent them.
