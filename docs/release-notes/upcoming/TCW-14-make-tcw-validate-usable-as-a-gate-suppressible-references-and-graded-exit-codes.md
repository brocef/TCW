## New

- You can mark a link that will never resolve, such as one to an item from an earlier tracker. Put `<!-- tcw: known-missing -->` directly after the link, and `tcw validate` no longer counts it as an error. It warns you if the link starts to work.
- `tcw validate --allow dangling-links` succeeds when the only errors are links to something that does not exist. A script can use it to tell such links from records that are broken.
- `tcw validate` now ends with a line for each check that says whether it passed, failed or was skipped, and why it was skipped. These lines go to standard error, so a script that reads the findings sees no change.
- A link into a folder that TCW may not read is now reported as unreadable. Until now the message said that the object did not exist.
