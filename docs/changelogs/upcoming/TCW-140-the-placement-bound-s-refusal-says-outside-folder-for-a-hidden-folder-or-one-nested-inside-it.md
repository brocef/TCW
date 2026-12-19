## Fixed

- `tcw project provision` says which part of the rule an entry breaks when another project's manifest places a clone where it may not: outside the folder, inside it but not directly, hidden, by an absolute path, by one that does not end in a folder's name, or by one that cannot be followed (TCW-140). It said "outside" for all of them. Where the path ends in a symbolic link, the place named is the link, which is what breaks the rule, and not what it leads to.
