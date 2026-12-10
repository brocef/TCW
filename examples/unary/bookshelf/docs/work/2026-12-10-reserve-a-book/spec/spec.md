# Spec: reserve a book

## Problem

A member who wants a book that is out on loan has to keep checking whether it
is back.

## Design

A member reserves a book that is out. When it comes back, it is held for the
first member in line for three days.

## Acceptance criteria

1. A member can reserve a book that is out on loan.
2. A returned book with a reservation is held, not put back on its shelf.
3. A held book goes back on its shelf after three days.
