# Knapsack Blitz Solver

![make.fun](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)
![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/testheroku000012-hub/knapsack-blitz-frey-v2/rank.svg)
![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/testheroku000012-hub/knapsack-blitz-frey-v2/reward.svg)

Exact 0/1 knapsack solver for the [make.fun bounty](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313).

`main.py` reads the batch from the single file in `/input` and writes one
optimal value per case to the matching file in `/output`. It dispatches per
case: an all-fit sum, a packed-field (SWAR) DP over capacities or values with
field width fitted to the value/weight range, top-per-weight grouping for
many items at small capacity, and a Lagrangian reduced-cost core reduction
whose small core is finished by branch-and-bound (meet-in-the-middle
fallback) or the packed DP.
