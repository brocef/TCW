## Improvements

- **A record you said you changed must have changed.** When a work item lists a capability or a taxonomy term under `changed:` in its `capabilities.yaml`, moving the item out of implementation now fails if that record is still what it was when the implementation started. Change the record, or remove the entry if it was listed by mistake. To know this, TCW writes a small file, `capabilities-start.yaml`, in the item's folder when the implementation starts; commit it with the rest. Items already being implemented are not refused: the move names what it could not compare.
