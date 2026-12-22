## Fixed

- `tcw validate`: a YAML file that is not the record of a term or a capability no longer stops the taxonomy and capabilities checks when it is broken (TCW-130). That includes a stray file in a record's folder and a work item's `capabilities.yaml`. When a broken record does stop them, the findings about the shape of the stores' folders are still reported. A YAML error in an inherited record is a finding on standard output, where it used to end the run. A record holding a character YAML forbids, or a description that is not UTF-8, is one finding at its own file.
