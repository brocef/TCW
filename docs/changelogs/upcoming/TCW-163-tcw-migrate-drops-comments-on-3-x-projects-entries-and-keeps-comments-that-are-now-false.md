## Changed

- `tcw migrate` keeps the comments on the entries of a 3.x `projects:` block, above the item that each entry becomes under `parents:` or `children:`. Where that list is in the file already and does not change, they are dropped and named. A comment directly above `projects:` goes to the first of `parents:` and `children:`, and the output asks to check it; it stayed, and stood above the next key. A comment on a relation's name is still dropped and named (TCW-163).
- `tcw/store/config_edit.py`: `block_comments` reads the comments of such a block; `SetTop` writes comment lines above its key and its items; `RemoveTop` can take the comment lines above its key and after its last entry. A `#` inside a comment no longer counts as a second comment.
