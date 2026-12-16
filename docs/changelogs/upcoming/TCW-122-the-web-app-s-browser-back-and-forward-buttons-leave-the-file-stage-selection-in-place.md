## Fixed

- The web app's history moves (the browser's Back and Forward buttons, and a
  held move the user lets through) now clear the remembered stage-file tab,
  as in-app navigation already did, so returning to an item by history opens
  it on its own stage rather than on the tab of the file last edited
  (`web/client/src/ui/app.tsx`; the `fileStage` state declaration moves up
  to sit before the block that adopts a path from history). The committed
  bundle in `tcw/serve/dist` is rebuilt to match.
