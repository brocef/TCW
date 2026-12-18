## Added

- Web app: a capability whose Status comes from a project it overrides says so (TCW-128). `Capability` gains `status_from`, filled from `Combined.declared_by`; the server's records carry it as `statusFrom`, and the command line's `--json` is unchanged. The row adds "(inherited)", the page "inherited from `<project>`".
