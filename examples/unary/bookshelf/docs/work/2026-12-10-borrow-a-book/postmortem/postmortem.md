# Postmortem: borrow a book

## What went well

The spec's two acceptance criteria were each tested before review.

## What went wrong

The first test member was given a due date in the past, because the test
clock was not set. QA caught it; the review had not.

## What to change

Set the test clock in every test that reads a due date.
