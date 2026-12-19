## Fixed

- `tcw project provision` says which part of the rule an entry breaks when another project's manifest places a clone where it may not: outside the folder, inside it but not directly, hidden, by an absolute path, or through a folder that is not there (TCW-140). It said "outside" for all of them.
