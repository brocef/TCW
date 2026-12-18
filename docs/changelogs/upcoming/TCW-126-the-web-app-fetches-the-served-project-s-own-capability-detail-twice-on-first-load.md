## Fixed

- Web app: a taxonomy entry or capability is read again when the two lists were read again (`listsRead`), and no longer for every answer of the work board (TCW-126). The effect depended on `data`, which holds the board too, so a board that answered after the lists read the entry a second time on first load, and a failed entry was dropped and read again.
