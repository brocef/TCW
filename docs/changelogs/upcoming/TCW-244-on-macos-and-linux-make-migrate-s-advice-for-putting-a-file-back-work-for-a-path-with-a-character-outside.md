## Fixed

- On macOS and Linux, `tcw migrate`'s advice for putting a file back
  writes it for a path with a character outside the Basic Multilingual
  Plane, such as an emoji. Its program held the path as a `json.dumps`
  literal, whose surrogate pair Python reads as two characters, so the
  record was never found (`StopIteration`). `_json_text` in
  `tcw/migrate/execute.py` writes such a character as `\UXXXXXXXX`, and
  every other path exactly as before (TCW-244).
