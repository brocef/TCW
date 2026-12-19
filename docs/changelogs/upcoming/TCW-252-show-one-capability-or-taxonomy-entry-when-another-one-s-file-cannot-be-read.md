## Fixed

- `tcw capabilities show` and `set` of one capability, and the web app's page of it, no longer fail when another capability's state file is malformed (TCW-252). `FsCapabilitiesStore._record` read every declaration of each project in the chain to date one object; it now reads that object's alone, with `_declaration_at`. `set` had already written the change when it failed. The web app reads the chosen taxonomy entry or capability also when its list could not be read; it read one only when the list held it.
