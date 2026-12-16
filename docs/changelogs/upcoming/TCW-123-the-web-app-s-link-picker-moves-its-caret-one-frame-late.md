## Fixed

- `MarkdownEditor` places the caret after an inserted `tcw://` link in a
  layout effect, in the same update as the text, instead of one animation
  frame later (`web/client/src/ui/shared-components.tsx`). `insert` records
  the wanted caret and the text it belongs to in a ref; the effect applies it
  only once the text box holds that text, and the box's own change handler
  drops it. The committed bundle in `tcw/serve/dist` is rebuilt to match.
