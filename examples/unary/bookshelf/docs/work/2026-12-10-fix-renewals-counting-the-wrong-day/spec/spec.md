# Spec: fix renewals counting the wrong day

## Problem

When a member renews a loan, the new due date is counted from the day they
renew, not from the old due date. A member who renews early loses the days
that were left.

## Steps to reproduce

1. Borrow a book on the 1st; it is due on the 22nd.
2. Renew it on the 10th.
3. The new due date shows the 31st, not the 12th of the next month.

## Design

Count the three weeks of a renewal from the old due date.
