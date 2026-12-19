# Implement round 1 — Make migrate's answer for a child's project the same whichever child it reads first

## What was done

On the branch `fix/TCW-264`.

- `Family._settle` in `tcw/migrate/family.py` compares what the search found with the manifests placed later, as TCW 4 does, and one function (`_clash`) decides for both places.
- The lookup (`_decide`) counts every project placed so far, without those that TCW 4 does not read in this run.
- No stop where the migrated project's own new entry is read first and agrees with the search.
- An answer is kept for each folder of the project that asks, and a project is read where it was placed.
- B20 names the same manifest in every order.

The code was explored before the spec and the plan were written, because the first versions had to be compared with TCW 4 to learn what it refuses. The spec states what came out of that.

## Test result

11,445 tests pass and 201 are skipped on Python 3.14 and on 3.12, on the four items merged together (TCW-193, TCW-205, TCW-137, TCW-264).

Each rule added after the second review was broken in turn, and a test fails for each.

On 600 random families (3,518 runs), `tcw migrate` names the load order that `tcw validate` reports at the end in every run.

## What the plan or the spec got wrong

The ticket says that TCW 4 accepts the result of the order that goes through. It does not in every command: `tcw project path` refuses in both orders, and so does `tcw validate` where the links name each other. So the run now stops in both. The first version stopped in places that TCW 4 does not read.

## Records

None declared, and none changed.

## Rejections answered

None.

## Autonomous decisions

- The item was moved out of request on Brian's word of 2026-12-18, "Work autonomously on the backlog".
- The run stops in every order where TCW 4 would refuse, which is the line of TCW-166 and TCW-221. The other choice, to go through in both, writes a project that TCW 4 refuses to read.
- TCW-166's rule for two manifests that disagree stays as it was, also where TCW 4 does not read both.
- The project's own parents are asked before its children, which is TCW 4's order.
- A project that TCW 4 does not ask for keeps the folder that the search found, also when the run needs it. TCW-261 stopped there, though TCW 4 accepts the result.
- There was no third review. Both reviews ended with `NOT DONE`. The corrections after the second were checked with the reviewer's own layouts, with random families and with a test for each rule.
- Where TCW 3's own order chooses between two copies of a project, the order still decides.
