#!/bin/sh
# A `post` hook: after each move, add one line saying which stage the item
# left and which it entered to resources/moves.log in the item's folder.
# The project's .gitignore keeps that file out of git.
mkdir -p "$TCW_ITEM_PATH/resources"
printf '%s -> %s\n' "$TCW_FROM_STAGE" "$TCW_STAGE" >> "$TCW_ITEM_PATH/resources/moves.log"
