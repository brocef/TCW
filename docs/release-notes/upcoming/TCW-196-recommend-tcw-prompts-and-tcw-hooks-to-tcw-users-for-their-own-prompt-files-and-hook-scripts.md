## Improvements

- **Where to keep your own prompt files and hook scripts.** The
  configuration guide now recommends `.tcw/prompts/` for the text files your
  configuration adds to a stage or a procedure with `file:`, and `.tcw/hooks/`
  for the scripts TCW runs for you: the commands in a stage's `pre` and `post`
  lists, and `generate:` scripts. It suggests `.tcw/prompts/lifecycle/` for
  stage text and `.tcw/prompts/procedures/` for procedure text, explains why
  the layout works, how it applies to a parent and its children, and where
  personal files go instead. Every example in the guide now follows it, and
  so does the example project `examples/unary/bookshelf`. It is advice, not a
  rule: a project that keeps these files somewhere else needs no change, and
  TCW never warns about it.
